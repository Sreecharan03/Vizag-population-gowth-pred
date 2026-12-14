"""Offline Modal tests: count-determined final-date masks and support report gates."""
import copy
import numpy as np
import pytest
from src.labels.joint_support_completion import (determined_final_masks, support_report,
    check_reference, CORE_PIXELS)
from tests.unit.test_dw_pixel_diagnosis import fixture

SCENE = 'S2B_MSIL2A_20240330T045659_N0510_R119_T44QQE_20240330T072508'


def scl(**counts):
    base = {str(i): 0 for i in range(12)}; base.update({k[1:]: v for k, v in counts.items()}); return base


def prior(grid, valid, nonfinite, classes, scene=SCENE, epoch=2024):
    return dict(grid_id=grid, scene_id=scene, epoch=epoch, cell_pixels=2500, valid_pixels=valid,
        nonfinite_or_nodata_pixels=nonfinite, scl_counts=classes, valid_fraction=valid/2500, acquisition='x')


def synthetic():
    cases = [dict(grid_id='A', group='drop_rebound'), dict(grid_id='B', group='control')]
    valid = np.ones((2, 3, 8, 50, 50), dtype=bool); valid[:, 2, 7] = False
    rows = [prior('A', 2500, 0, scl(s4=1000, s5=1500)), prior('B', 0, 2500, scl(s0=2500)),
            prior('A', 7, 0, scl(s4=2500), scene='other')]
    return cases, valid, rows


def test_degenerate_counts_fill_exactly_without_mutating_input():
    cases, valid, rows = synthetic(); before = valid.copy()
    completed, provenance = determined_final_masks(valid, cases, rows, SCENE)
    assert np.array_equal(valid, before)
    assert completed[0, 2, 7].all() and not completed[1, 2, 7].any()
    assert np.array_equal(np.delete(completed.reshape(2, 24, 50, 50), 23, axis=1),
                          np.delete(before.reshape(2, 24, 50, 50), 23, axis=1))
    assert [p['determined_mask_value'] for p in provenance] == [True, False]
    assert all('not re-decoded' in p['source'] for p in provenance)


@pytest.mark.parametrize('fault', ['partial_count', 'placeholder', 'missing', 'duplicate', 'nonfinite',
    'scl_class', 'scl_sum', 'epoch', 'cell_pixels', 'negative', 'bool_count', 'dtype', 'shape'])
def test_undetermined_or_inconsistent_evidence_stops(fault):
    cases, valid, rows = synthetic(); rows = copy.deepcopy(rows)
    if fault == 'partial_count': rows[0]['valid_pixels'] = 2499
    if fault == 'placeholder': valid[1, 2, 7, 0, 0] = True
    if fault == 'missing': rows = rows[1:]
    if fault == 'duplicate': rows.append(copy.deepcopy(rows[0]))
    if fault == 'nonfinite': rows[0]['nonfinite_or_nodata_pixels'] = 1
    if fault == 'scl_class': rows[0]['scl_counts'] = scl(s4=2499, s8=1)
    if fault == 'scl_sum': rows[1]['scl_counts'] = scl(s0=2499)
    if fault == 'epoch': rows[0]['epoch'] = 2022
    if fault == 'cell_pixels': rows[0]['cell_pixels'] = 2704
    if fault == 'negative': rows[1]['scl_counts'] = scl(s0=2501, s1=-1)
    if fault == 'bool_count': rows[1]['valid_pixels'] = False
    if fault == 'dtype': valid = valid.astype('uint8')
    if fault == 'shape': valid = valid[:, :, :7]
    with pytest.raises(ValueError): determined_final_masks(valid, cases, rows, SCENE)


def test_report_counts_joint_vs_dw_only_and_unscorable_not_negative():
    cubes, aoi, counts = fixture()
    for cube in cubes.values(): cube['full_mode'][:] = 0; cube['selected_mode'][:] = 0
    cubes[2024]['full_mode'][:5] = 6; cubes[2024]['selected_mode'][:5] = 6   # 250 px = +10pp DW-only
    cases = [dict(grid_id='A', group='drop_rebound'), dict(grid_id='B', group='control')]
    valid = np.ones((2, 3, 8, 50, 50), dtype=bool)
    valid[0, 2, 4:, 25:] = False    # A: bottom half has only four 2024 dates
    valid[0, 2, 3, 25:] = False     # ... now three: unsupported at minimum 4
    valid[1] = False                # B: no Sentinel support anywhere
    report = support_report(cases, valid, {'A': cubes, 'B': cubes}, {'A': aoi, 'B': aoi}, counts)
    a, b = report['cases']
    assert a['dw_only_reference']['common_all_epochs_pixels'] == CORE_PIXELS
    ref = {f"{t['start_epoch']}-{t['end_epoch']}": t for t in a['dw_only_reference']['transitions']}
    assert ref['2022-2024']['full_growth_at_10pp'] is True and ref['2022-2024']['full_fraction_change'] == .1
    assert a['primary']['common_all_epochs_pixels'] == 1250
    assert a['primary']['transitions'][1]['full_fraction_change'] == .2
    assert a['primary']['transitions'][1]['full_growth_at_10pp'] is True
    assert a['drop_rebound_persists_in_both'] is False
    assert b['primary_scorable'] is False and b['primary']['transitions'][0]['full_growth_at_10pp'] is None
    primary = report['transition_counts_by_minimum_dates']['4']
    assert primary['2022-2024'] == dict(scorable=1, full_vs_selected_differ=0,
        full_changed_vs_dw_only=0, selected_changed_vs_dw_only=0)
    assert a['sentinel_count_histogram_in_aoi']['2024'][3] == 1250


def test_reference_gate_detects_drift():
    cubes, aoi, counts = fixture()
    cases = [dict(grid_id='A', group='control')]
    report = support_report(cases, np.ones((1, 3, 8, 50, 50), dtype=bool), {'A': cubes}, {'A': aoi}, counts)
    f = {x['epoch']: x for x in report['cases'][0]['dw_only_reference']['fractions']}
    table = [dict(grid_id='A', common_pixels=2500, transitions=[dict(start_epoch=a, end_epoch=b,
        full_built_counts=[f[a]['full_built_pixels'], f[b]['full_built_pixels']],
        selected_built_counts=[f[a]['selected_built_pixels'], f[b]['selected_built_pixels']],
        full_growth_at_10pp=False, selected_growth_at_10pp=False) for a, b in ((2020, 2022), (2022, 2024))])]
    assert check_reference(report['cases'], table) is True
    for mutate in ('count', 'pixels', 'predicate', 'order'):
        bad = copy.deepcopy(table)
        if mutate == 'count': bad[0]['transitions'][1]['full_built_counts'][1] += 1
        if mutate == 'pixels': bad[0]['common_pixels'] = 2499
        if mutate == 'predicate': bad[0]['transitions'][0]['selected_growth_at_10pp'] = True
        if mutate == 'order': bad[0]['grid_id'] = 'Z'
        with pytest.raises(ValueError): check_reference(report['cases'], bad)


def test_real_pinned_inputs_determine_every_final_mask():
    from src.datasets.joint_support_inputs import load
    from src.datasets.joint_support_resume import load_resume, SCENE as REAL
    scope, data, _, _ = load(); seed = load_resume(scope, data)
    cases = data['plan.json']['selection']['selected']
    completed, provenance = determined_final_masks(seed['arrays']['valid'], cases,
        data['prior.json']['cell_date_statistics'], REAL)
    assert len(provenance) == 12 and sum(p['determined_mask_value'] for p in provenance) == 8
    assert np.array_equal(completed[:, :2], seed['arrays']['valid'][:, :2])
    assert np.array_equal(completed[:, 2, :7], seed['arrays']['valid'][:, 2, :7])
