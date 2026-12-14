import numpy as np
import pandas as pd
import pytest
from src.models.proxy_comparison import (PAIRS, PREDICTORS, SUPPORT, build_cohort,
                                        select_research_threshold, estimators)


def sources():
    features = pd.DataFrame([dict(grid_id=cell, epoch=epoch, aoi_fraction=1.,
        **{name: .2 for name in PREDICTORS}, **{name: 1. for name in SUPPORT})
        for cell in ['a', 'b'] for epoch in [2018, 2020, 2022, 2024]])
    labels = pd.DataFrame([dict(grid_id=cell, start_epoch=start, end_epoch=end,
        built_fraction_t1=.25, built_fraction_t2=.5, built_evidence_t1=True,
        built_evidence_t2=True, water_evidence_t1=True, water_fraction_t1=0.)
        for cell in ['a', 'b'] for start, end in PAIRS])
    return features, labels


def test_endpoint_absence_changes_scoring_not_issuance():
    f, l = sources()
    original = build_cohort(f, l)
    l.loc[0, 'built_evidence_t2'] = False
    l.loc[0, 'built_fraction_t2'] = np.nan
    changed = build_cohort(f, l)
    pd.testing.assert_series_equal(original.issued, changed.issued)
    assert changed.scorable.sum() == 5
    assert changed.growth_label.isna().sum() == 1


def test_future_support_and_legacy_flags_do_not_change_past_issuance():
    f, l = sources()
    original = build_cohort(f, l)
    f.loc[f.epoch.eq(2024), list(SUPPORT)] = 0.
    f['model_eligible_cell'] = False
    l['label_eligible'] = False
    changed = build_cohort(f, l)
    pd.testing.assert_frame_equal(original, changed)


def test_start_support_exclusion_and_negative_change_retained():
    f, l = sources()
    f.loc[(f.grid_id == 'a') & (f.epoch == 2018), SUPPORT[0]] = .49
    l.loc[(l.grid_id == 'b') & (l.start_epoch == 2018), 'built_fraction_t2'] = .1
    result = build_cohort(f, l)
    assert result.issued.sum() == 5
    assert result.loc[(result.grid_id == 'b') & (result.start_epoch == 2018), 'growth_label'].item() == 0


@pytest.mark.parametrize('fault', ['duplicate', 'fraction', 'missing_join', 'flag'])
def test_bad_inputs_fail_closed(fault):
    f, l = sources()
    if fault == 'duplicate': f = pd.concat([f, f.iloc[:1]])
    if fault == 'fraction': l.loc[0, 'built_fraction_t1'] = 1.1
    if fault == 'missing_join': f = f.iloc[1:]
    if fault == 'flag': l['built_evidence_t1'] = 1
    with pytest.raises(ValueError): build_cohort(f, l)


def test_threshold_is_deterministic_and_tree_has_no_random_validation():
    threshold, curve = select_research_threshold([0, 0, 1, 1], [.1, .2, .4, .8])
    assert .2 < threshold <= .4 and len(curve) == 19
    model = estimators()['hist_gradient_boosting']
    assert model.early_stopping is False and model.max_iter == 200


def test_development_comparison_ignores_benchmark_targets():
    from src.models.proxy_comparison import compare_development
    f, l = sources()
    l.loc[l.grid_id.eq('b'), 'built_fraction_t2'] = .1
    cohort = build_cohort(f, l)
    report, predictions = compare_development(cohort)
    cohort.loc[cohort.start_epoch.eq(2022), 'growth_label'] = 0
    repeated, repeated_predictions = compare_development(cohort)
    assert report == repeated and report['benchmark_scored'] is False
    pd.testing.assert_frame_equal(predictions, repeated_predictions)
    assert set(predictions.start_epoch) == {2020}


def test_saved_estimators_roundtrip_without_refitting():
    import pickle
    from src.models.proxy_comparison import compare_development
    f, l = sources()
    l.loc[l.grid_id.eq('b'), 'built_fraction_t2'] = .1
    cohort = build_cohort(f, l)
    report, predictions, fitted = compare_development(cohort, return_estimators=True)
    restored = pickle.loads(pickle.dumps(fitted, protocol=5))
    issued = cohort.loc[cohort.start_epoch.eq(2020) & cohort.issued]
    assert report['benchmark_scored'] is False
    for name, estimator in restored.items():
        np.testing.assert_array_equal(
            estimator.predict_proba(issued[list(PREDICTORS)])[:, 1],
            predictions.loc[predictions.model.eq(name), 'probability'].to_numpy())


def test_benchmark_never_fits_or_selects_threshold(monkeypatch):
    import src.models.proxy_comparison as module
    f, l = sources()
    l.loc[l.grid_id.eq('b'), 'built_fraction_t2'] = .1
    cohort = build_cohort(f, l)
    development, _, fitted = module.compare_development(cohort, return_estimators=True)
    def forbidden(*args, **kwargs):
        raise AssertionError('Benchmark must not fit or select')
    monkeypatch.setattr(module, 'select_research_threshold', forbidden)
    for estimator in fitted.values():
        monkeypatch.setattr(estimator, 'fit', forbidden)
    report, predictions = module.evaluate_frozen_benchmark(cohort, fitted, development)
    assert report['model_fits'] == 0
    assert report['selected_candidate'] == development['selected_candidate']
    assert set(predictions.start_epoch) == {2022}
    cohort.loc[cohort.start_epoch.eq(2022), 'growth_label'] = [0, 1]
    repeated, changed = module.evaluate_frozen_benchmark(cohort, fitted, development)
    np.testing.assert_array_equal(predictions.probability, changed.probability)
    np.testing.assert_array_equal(predictions.frozen_threshold, changed.frozen_threshold)
    assert repeated['selected_candidate'] == report['selected_candidate']
