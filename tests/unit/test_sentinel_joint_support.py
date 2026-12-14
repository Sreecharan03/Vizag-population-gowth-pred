"""Offline Modal tests: unchanged policy, halo masks and joint-support planning."""
import copy
import json
from pathlib import Path
import numpy as np
import pytest
import yaml
from src.labels.sentinel_joint_support import frozen_policy,scope_plan,daily_masks,compare_support
from tests.unit.test_dw_pixel_diagnosis import fixture


def references():
    root = Path('/opt/vizag-joint')
    return (json.loads((root/'plan.json').read_bytes()),json.loads((root/'preflight.json').read_bytes()),
        json.loads((root/'prior.json').read_bytes()),yaml.safe_load((root/'preprocessing.yaml').read_bytes()))


def test_real_saved_envelope_is_bound_and_not_authorized():
    result = scope_plan(*references())
    assert result['maximum_source_bytes'] == 1837790536
    assert result['maximum_range_gets'] == 7019 and result['maximum_head_attempts'] == 48
    assert len(result['sources']) == 48 and result['execution_authorized'] is False
    assert all(len(r['windows']) == 12 for r in result['sources'])
    assert all(w['source_window'][2:] == [54,54] for r in result['sources'] for w in r['windows'])


@pytest.mark.parametrize('fault',['version','bounds','old_ranges','policy','minimum','grid'])
def test_scope_drift_rejected(fault):
    plan,preflight,prior,config = copy.deepcopy(references())
    if fault == 'version': preflight['scene_sources'][0]['version_id'] = 'wrong'
    if fault == 'bounds': plan['selection']['selected'][0]['footprint_bounds_m'][0] += 1
    if fault == 'old_ranges': prior['range_receipts'] = []
    if fault == 'policy': config['mask']['dilation_radius_pixels'] = 0
    if fault == 'minimum': config['composite']['min_valid_observations'] = 1
    if fault == 'grid': preflight['rasters'][0]['transform'][0] = 20
    with pytest.raises(ValueError): scope_plan(plan,preflight,prior,config)


def test_halo_cloud_dilation_precedes_crop_and_nodata_intersection():
    policy = frozen_policy(references()[3])
    ref = np.ones((6,54,54),dtype='float32')*.2; scl = np.full((54,54),4,dtype='uint8')
    scl[1,3] = 9  # cloud outside core still invalidates neighboring core pixels
    ref[5,10,10] = -9999
    result = daily_masks(ref,scl,policy)
    assert result['valid'].shape == (50,50)
    assert not result['valid'][0,1] and result['finite'][0,1]
    assert not result['valid'][8,8] and not result['finite'][8,8]
    assert result['valid'][20,20] and result['scl'][20,20] == 4


@pytest.mark.parametrize('fault',['unknown_scl','nan','bands','shape'])
def test_daily_schema_or_finiteness(fault):
    policy = frozen_policy(references()[3]); ref = np.ones((6,54,54),dtype='float32')
    scl = np.full((54,54),4,dtype='uint8')
    if fault == 'unknown_scl':
        scl[3,3] = 12
        with pytest.raises(ValueError): daily_masks(ref,scl,policy)
    elif fault == 'nan':
        ref[0,3,3] = np.nan
        assert not daily_masks(ref,scl,policy)['valid'][1,1]
    else:
        ref = ref[:5] if fault == 'bands' else ref[:,:53]
        with pytest.raises(ValueError): daily_masks(ref,scl,policy)


def test_temporal_shared_support_and_unscorable_not_negative():
    cubes,aoi,counts = fixture(); valid = {y:np.ones((8,50,50),dtype=bool) for y in cubes}
    valid[2022][3:,:10] = False  # first ten rows have only three observations
    for cube in cubes.values():
        cube['full_mode'][:] = 0; cube['selected_mode'][:] = 0
    cubes[2024]['full_mode'][10:15] = 6
    result = compare_support(cubes,valid,aoi,counts)
    primary = result['support_curve'][3]
    assert primary['common_all_epochs_pixels'] == 2000
    assert primary['transitions'][1]['full_fraction_change'] == .125
    assert primary['transitions'][1]['full_growth_at_10pp'] is True
    assert result['primary_minimum_dates'] == 4 and result['training_authorized'] is False
    for masks in valid.values(): masks[:] = False
    empty = compare_support(cubes,valid,aoi,counts)
    assert all(r['common_all_epochs_pixels'] == 0 for r in empty['support_curve'])
    assert all(r['transitions'][0]['full_growth_at_10pp'] is None for r in empty['support_curve'])
