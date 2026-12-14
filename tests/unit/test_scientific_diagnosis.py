import numpy as np
import pandas as pd
import pytest
from src.labels.reconciliation import EPOCHS, PAIRS
from src.labels.scientific_diagnosis import diagnose_labels, _block


def fixture():
    cell = 'EPSG32644_E1402_N3996'
    fractions = [.125, .375, .125, .375]
    evidence = pd.DataFrame([{'grid_id': cell, 'epoch': year, 'evidence_available': True,
        'modal_built_fraction': fractions[i], 'mean_built_probability': fractions[i],
        'mean_temporal_stddev': .03, 'aoi_pixel_count': 2500,
        'minimum_valid_observation_count': 4, 'mean_valid_observation_count': 6.}
        for i, year in enumerate(EPOCHS)])
    labels = pd.DataFrame([{'grid_id': cell, 'start_epoch': a, 'end_epoch': b,
        'built_fraction_t1': fractions[i], 'built_fraction_t2': fractions[i+1],
        'built_evidence_t1': True, 'built_evidence_t2': True, 'label_eligible': True,
        'delta_built_fraction': fractions[i+1]-fractions[i],
        'growth_label_candidate': int(fractions[i+1]-fractions[i] >= .1),
        'candidate_threshold_fraction': .1} for i, (a, b) in enumerate(PAIRS)])
    return evidence, labels, [{'grid_id': cell, 'group': 'drop_rebound'}]


def test_d0_fixed_strata_trajectories_and_no_invented_issuance():
    e, t, cases = fixture(); originals = e.copy(deep=True), t.copy(deep=True)
    epochs, transitions, paths, report = diagnose_labels(e, t, cases)
    assert _block(cases[0]['grid_id']) == '350:999'
    assert len(epochs) == 4 and len(transitions) == 3 and len(paths) == 2
    assert paths.iloc[0].rise_drop and paths.iloc[1].drop_rebound
    assert report['start_time_issued_counts'] is None
    assert len(report['fixed_strata']) == 9 and not report['independent_ground_truth_validated']
    pd.testing.assert_frame_equal(e, originals[0]); pd.testing.assert_frame_equal(t, originals[1])


def test_missing_trajectory_stays_unknown_not_stable():
    e, t, cases = fixture()
    e.loc[3, 'evidence_available'] = False
    e.loc[3, ['modal_built_fraction', 'mean_built_probability', 'mean_temporal_stddev', 'mean_valid_observation_count']] = np.nan
    e.loc[3, ['minimum_valid_observation_count', 'aoi_pixel_count']] = 0
    t.loc[2, ['built_fraction_t2', 'delta_built_fraction', 'growth_label_candidate']] = np.nan
    t.loc[2, ['built_evidence_t2', 'label_eligible']] = False
    _, _, paths, _ = diagnose_labels(e, t, cases)
    assert not paths.iloc[1].supported and pd.isna(paths.iloc[1].drop_rebound)


@pytest.mark.parametrize('fault', ['count', 'grid', 'case_duplicate', 'case_missing'])
def test_d0_additional_contract_gates(fault):
    e, t, cases = fixture()
    if fault == 'count': e.loc[0, 'mean_valid_observation_count'] = 65
    if fault == 'grid': e['grid_id'] = t['grid_id'] = 'bad'; cases[0]['grid_id'] = 'bad'
    if fault == 'case_duplicate': cases += cases
    if fault == 'case_missing': cases[0]['grid_id'] = 'missing'
    with pytest.raises(ValueError): diagnose_labels(e, t, cases)
