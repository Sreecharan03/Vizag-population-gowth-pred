from copy import deepcopy
import numpy as np
import pytest
from src.models.clay_adapter import (BANDS, MEAN, STD, validate_contract,
    require_execution_approval, validate_acquisition, patch_window,
    prepare_patch, pool_tokens, aggregate_dates)
from src.utils.io import load_config


def inputs():
    raw = np.broadcast_to((MEAN/10000.)[:, None, None], (6, 132, 132)).copy()
    return raw, np.full((132, 132), 4, dtype=np.uint8), np.ones((132, 132), bool), np.ones((132, 132), bool)


def prepare(items, bands=BANDS):
    return prepare_patch(*items, bands=bands, mask_config=load_config('preprocessing')['mask'])


def test_design_is_valid_but_cannot_authorize_execution():
    config = load_config('clay_redesign_spec')
    validate_contract(config)
    with pytest.raises(PermissionError):
        require_execution_approval(config)


@pytest.mark.parametrize('section,key,value', [
    ('execution', 'approved', True), ('execution', 'read_b2', 0),
    ('inputs', 'bands', list(reversed(BANDS))), ('inputs', 'clip', True),
    ('checkpoint', 'revision', 'main'), ('patch', 'tensor_shape_chw', [6, 224, 224]),
    ('encoder', 'mask_ratio', .75), ('temporal', 'horizon_years', 6)])
def test_changed_contract_fails_closed(section, key, value):
    config = deepcopy(load_config('clay_redesign_spec'))
    config[section][key] = value
    with pytest.raises(ValueError): validate_contract(config)


def test_normalization_uses_scaled_reflectance_and_preserves_extremes():
    data = inputs()
    data[0][:, 10, 10] = (MEAN+STD)/10000.
    data[0][0, 11, 11] = -.2
    z, valid, qc = prepare(data)
    np.testing.assert_allclose(z[:, 8, 8], 1., atol=1e-6)
    np.testing.assert_allclose(z[:, 0, 0], 0., atol=1e-6)
    assert z[0, 9, 9] < -MEAN[0]/STD[0]
    assert qc['accepted'] and qc['valid_out_of_range_values'] == 1 and valid.all()


def test_invalid_source_values_cannot_change_filled_tensor():
    data = inputs()
    data[1][50, 50] = 9
    first = prepare(data)
    data[0][:, 50, 50] = np.nan
    second = prepare(data)
    np.testing.assert_array_equal(first[0], second[0])
    assert np.all(second[0][:, ~second[1]] == 0)
    data[0][:] = -9999.
    assert prepare(data)[2]['accepted'] is False


def test_cloud_halo_masks_display_edge_and_unknown_scl_rejected():
    data = inputs()
    data[1][1, 50] = 9
    _, valid, _ = prepare(data)
    assert not valid[0, 48] and not valid[1, 48] and valid[2, 48]
    data[1][0, 0] = 255
    with pytest.raises(ValueError, match='SCL'): prepare(data)


def test_masks_count_exclusive_reasons_and_keep_core_denominator():
    data = inputs()
    data[2][41:91, 41:91] = False
    data[3][:] = False
    _, _, qc = prepare(data)
    assert qc['core']['pixels'] == 2500 and qc['context']['pixels'] == 13884
    assert sum(qc['core']['exclusions'].values()) == 2500
    assert qc['core']['exclusions']['1'] == 2500 and not qc['accepted']


def test_exact_five_percent_core_support_boundary():
    data = inputs()
    data[1][41:46, 41:66] = 2  # 125 of 2500 core pixels; class 2 is not dilated.
    assert prepare(data)[2]['accepted']
    data[1][46, 41] = 2
    assert not prepare(data)[2]['accepted']


def test_wrong_band_order_is_rejected():
    with pytest.raises(ValueError): prepare(inputs(), tuple(reversed(BANDS)))


def test_patch_window_geometry_and_misalignment():
    w = patch_window('EPSG32644_E1413_N3907', (10, 0, 706610, 0, -10, 1990390))
    # Core bounds reconstructed from halo offsets match the full 500m cell.
    assert 706610+(w['col_off']+41)*10 == 1413*500
    assert 1990390-(w['row_off']+41)*10 == (3907+1)*500
    with pytest.raises(ValueError):
        patch_window('EPSG32644_E1413_N3907', (10, 0, 706611, 0, -10, 1990390))


def test_pooling_retains_partial_tokens_and_excludes_cls():
    tokens = np.ones((257, 1024), np.float32)
    tokens[0] = 1e6
    vector, denominators = pool_tokens(tokens, np.ones((128, 128), bool))
    np.testing.assert_array_equal(vector, np.ones(2048))
    assert denominators == [2500, 13884]
    tokens[1:] = np.arange(256)[:, None]
    vector, _ = pool_tokens(tokens, np.ones((128, 128), bool))
    assert vector[0] == pytest.approx(127.5)  # symmetric partial-edge overlap
    with pytest.raises(ValueError): pool_tokens(tokens, np.zeros((128, 128), bool))


def test_cutoff_and_unique_date_aggregation():
    dates = ['2022-01-01T00:00:00Z', '2022-02-01T00:00:00Z',
             '2022-03-01T00:00:00Z', '2022-03-31T23:59:59Z']
    vectors = np.repeat(np.arange(4)[:, None], 2048, axis=1)
    mean, qc = aggregate_dates(vectors, dates, 2022)
    assert qc['evidence_available'] and np.all(mean == 1.5)
    assert aggregate_dates(vectors[:3], dates[:3], 2022)[0] is None
    with pytest.raises(ValueError): aggregate_dates(vectors, [dates[0]]*4, 2022)
    with pytest.raises(ValueError): validate_acquisition('2022-04-01T00:00:00Z', 2022)
    with pytest.raises(ValueError): validate_acquisition('2024-01-01T00:00:00Z', 2022)
    with pytest.raises(ValueError): validate_acquisition('2022-03-01T00:00:00', 2022)
