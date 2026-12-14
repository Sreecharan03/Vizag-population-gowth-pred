import copy

import numpy as np
import pytest

from src.labels.dw_pixel_diagnosis import BANDS, EPOCHS, diagnose_case


def fixture():
    cubes = {y: np.zeros((50, 50), dtype=[(b, 'u1') for b in BANDS]) for y in EPOCHS}
    for cube in cubes.values():
        for prefix, count in (('full', 20), ('selected', 8)):
            cube[f'{prefix}_mode'] = 4
            cube[f'{prefix}_built_count'] = count
            cube[f'{prefix}_label_count'] = count
            cube[f'{prefix}_ties'] = 1
    return cubes, np.ones((50, 50), dtype=bool), {2020: 33, 2022: 32, 2024: 29}


def test_known_paired_difference_and_no_truth_claim():
    cubes, mask, counts = fixture()
    cubes[2022]['full_mode'][:10] = 6
    cubes[2022]['selected_mode'][:5] = 6
    cubes[2022]['selected_ties'][:2] = 2
    result = diagnose_case(cubes, mask, counts)
    row = next(r for r in result['rows'] if r['epoch'] == 2022 and r['support'] == 'paired_epoch')
    assert row['full_built_fraction'] == .20
    assert row['selected_built_fraction'] == .10
    assert row['selected_minus_full_fraction'] == -.10
    assert row['selected_tie_pixels'] == 100
    assert result['common_all_epochs_pixels'] == 2500
    assert result['independent_truth_validated'] is False
    assert result['label_dip_cause_established'] is False


def test_fixed_temporal_support_not_epoch_specific_denominators():
    cubes, mask, counts = fixture()
    for band, value in [('selected_mode', 255), ('selected_label_count', 0), ('selected_ties', 0)]:
        cubes[2022][band][:10] = value
    before = copy.deepcopy(cubes)
    result = diagnose_case(cubes, mask, counts)
    assert result['common_all_epochs_pixels'] == 2000
    assert {r['valid_pixels'] for r in result['rows'] if r['support'] == 'paired_all_epochs'} == {2000}
    assert all(np.array_equal(cubes[y], before[y]) for y in EPOCHS)


def test_zero_common_support_is_unscorable_not_zero_growth():
    cubes, mask, counts = fixture()
    cubes[2022]['selected_mode'] = 255
    cubes[2022]['selected_label_count'] = 0
    cubes[2022]['selected_ties'] = 0
    result = diagnose_case(cubes, mask, counts)
    assert result['common_all_epochs_pixels'] == 0
    assert all(r['full_built_fraction'] is None for r in result['rows'] if r['support'] == 'paired_all_epochs')


@pytest.mark.parametrize('band,value', [('full_mode', 255), ('selected_mode', 9),
    ('selected_label_count', 9), ('full_label_count', 34), ('full_ties', 0), ('selected_ties', 9)])
def test_bad_cube_rejected(band, value):
    cubes, mask, counts = fixture(); cubes[2020][band][0, 0] = value
    with pytest.raises(ValueError): diagnose_case(cubes, mask, counts)


def test_subset_count_violation_rejected():
    cubes, mask, counts = fixture(); cubes[2020]['full_label_count'][0, 0] = 7
    with pytest.raises(ValueError): diagnose_case(cubes, mask, counts)


def test_aoi_exclusion_and_count_mask_disagreement_reported():
    cubes, mask, counts = fixture(); mask[:10] = False
    cubes[2022]['full_mode'][:10] = 6
    cubes[2022]['selected_built_count'][10, 0] = 0
    row = diagnose_case(cubes, mask, counts)['rows'][2]
    assert row['full_built_fraction'] == 0
    assert row['selected_count_mask_disagreement_pixels'] == 1


@pytest.mark.parametrize('fault', ['missing', 'float_mask', 'empty_mask', 'shape', 'dtype'])
def test_schema_faults(fault):
    cubes, mask, counts = fixture()
    if fault == 'missing': cubes.pop(2020)
    if fault == 'float_mask': mask = mask.astype(float)
    if fault == 'empty_mask': mask[:] = False
    if fault == 'shape': cubes[2020] = cubes[2020][:49]
    if fault == 'dtype': cubes[2020] = np.zeros((50, 50), dtype=[(b, 'u2') for b in BANDS])
    with pytest.raises(ValueError): diagnose_case(cubes, mask, counts)
