"""Small, retrospective satellite-proxy comparison; no IO or publication.

Start-year eligibility is independent of every endpoint and future feature row.
This module deliberately does not reuse the all-epoch production cohort flag.
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.models.base_trainer import probability_metrics

ROLES = ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')
PREDICTORS = tuple(f'{role}_filtered_mean' for role in ROLES)
SUPPORT = tuple(f'{role}_usable_fraction_of_aoi_pixels' for role in ROLES)
PAIRS = ((2018, 2020), (2020, 2022), (2022, 2024))


def build_cohort(features, labels):
    """Return every candidate with separate issued and scorable flags."""
    feature_columns = ['grid_id', 'epoch', 'aoi_fraction', *PREDICTORS, *SUPPORT]
    label_columns = ['grid_id', 'start_epoch', 'end_epoch', 'built_fraction_t1',
                     'built_fraction_t2', 'built_evidence_t1', 'built_evidence_t2',
                     'water_evidence_t1', 'water_fraction_t1']
    f, l = features[feature_columns].copy(), labels[label_columns].copy()
    if (f.columns.duplicated().any() or l.columns.duplicated().any()
            or f[['grid_id', 'epoch']].isna().any().any()
            or l[['grid_id', 'start_epoch', 'end_epoch']].isna().any().any()
            or f.duplicated(['grid_id', 'epoch']).any()
            or l.duplicated(['grid_id', 'start_epoch', 'end_epoch']).any()):
        raise ValueError('Invalid or duplicate source keys')
    if set(map(tuple, l[['start_epoch', 'end_epoch']].drop_duplicates().to_numpy())) != set(PAIRS):
        raise ValueError('Unexpected temporal transitions')
    for column in ['built_evidence_t1', 'built_evidence_t2', 'water_evidence_t1']:
        if l[column].isna().any() or not pd.api.types.is_bool_dtype(l[column]):
            raise ValueError('Evidence flags must be nonnull booleans')
    for frame, columns in [(f, ['aoi_fraction', *SUPPORT]),
                           (l, ['built_fraction_t1', 'built_fraction_t2', 'water_fraction_t1'])]:
        for column in columns:
            values = frame[column].dropna()
            if not np.isfinite(values).all() or not values.between(0, 1).all():
                raise ValueError('Invalid fraction: ' + column)
    for column in PREDICTORS:
        values = f[column].dropna()
        if not np.isfinite(values).all() or not values.between(-1, 1).all():
            raise ValueError('Invalid satellite index: ' + column)
    result = l.merge(f.rename(columns={'epoch': 'start_epoch'}),
                     on=['grid_id', 'start_epoch'], how='left', validate='many_to_one', indicator=True)
    if not result['_merge'].eq('both').all():
        raise ValueError('Missing start-year feature row')
    result = result.drop(columns='_merge')
    # No end-year column or all-epoch eligibility flag participates here.
    result['issued'] = (result.aoi_fraction.gt(0)
        & result[list(SUPPORT)].ge(.5).all(axis=1)
        & np.isfinite(result[list(PREDICTORS)]).all(axis=1)
        & result.built_evidence_t1 & result.built_fraction_t1.notna()
        & result.built_fraction_t1.lt(.90)
        & result.water_evidence_t1 & result.water_fraction_t1.notna()
        & result.water_fraction_t1.lt(.50))
    result['scorable'] = (result.issued & result.built_evidence_t2
                          & result.built_fraction_t2.notna())
    delta = result.built_fraction_t2 - result.built_fraction_t1
    result['growth_label'] = pd.array(
        np.where(result.scorable, delta.ge(.10), None), dtype='Int8')
    result['row_id'] = (result.grid_id.astype(str) + '_' + result.start_epoch.astype(str)
                        + '_' + result.end_epoch.astype(str))
    return result.sort_values(['start_epoch', 'grid_id']).reset_index(drop=True)


def select_research_threshold(y, probabilities):
    """Development-only F1 threshold; not a business-approved operating point."""
    y, p = np.asarray(y), np.asarray(probabilities, dtype=float)
    if (len(np.unique(y)) != 2 or not np.isin(y, [0, 1]).all()
            or y.shape != p.shape or not np.isfinite(p).all()
            or np.any((p < 0) | (p > 1))):
        raise ValueError('Invalid development labels/probabilities')
    curve = [{'threshold': float(t), 'f1': float(f1_score(y, p >= t, zero_division=0))}
             for t in np.linspace(.05, .95, 19)]
    best = max(curve, key=lambda point: (point['f1'], point['threshold']))
    return best['threshold'], curve


def estimators():
    return {
        'logistic': make_pipeline(StandardScaler(), LogisticRegression(
            C=1.0, solver='lbfgs', max_iter=2000, random_state=42)),
        'hist_gradient_boosting': HistGradientBoostingClassifier(
            max_iter=200, learning_rate=.05, max_leaf_nodes=15,
            min_samples_leaf=30, l2_regularization=1.0,
            early_stopping=False, random_state=42),
    }


def compare_development(cohort, *, return_estimators=False):
    """Two fixed fits; 2022-24 benchmark labels are never scored here.

    Deliberately separate benchmark evaluation from development selection. No
    random row split, hyperparameter sweep, class balancing or final refit.
    """
    training = cohort.loc[cohort.start_epoch.eq(2018) & cohort.scorable]
    development = cohort.loc[cohort.start_epoch.eq(2020) & cohort.scorable]
    for frame in [training, development]:
        if frame.empty or set(frame.growth_label.dropna().astype(int)) != {0, 1}:
            raise ValueError('Both classes required in training and development')
    x, y = training[list(PREDICTORS)], training.growth_label.astype(int)
    xd, yd = development[list(PREDICTORS)], development.growth_label.astype(int)
    report = {'predictors': list(PREDICTORS), 'training_rows': len(training),
              'development_rows': len(development), 'model_fits': 2,
              'benchmark_scored': False, 'candidates': {}}
    prediction_parts = []
    fitted = estimators()
    for name, model in fitted.items():
        with warnings.catch_warnings():
            warnings.simplefilter('error', ConvergenceWarning)
            model.fit(x, y)
        # Include issued but unscorable development rows in the prediction file.
        issued = cohort.loc[cohort.start_epoch.eq(2020) & cohort.issued]
        predictions = issued[['row_id', 'grid_id', 'start_epoch', 'end_epoch',
                              'scorable', 'growth_label']].copy()
        predictions['model'] = name
        predictions['probability'] = model.predict_proba(issued[list(PREDICTORS)])[:, 1]
        p = model.predict_proba(xd)[:, 1]
        threshold, curve = select_research_threshold(yd, p)
        report['candidates'][name] = {
            'fixed_0_5': probability_metrics(yd, p),
            'development_selected': probability_metrics(yd, p, threshold=threshold),
            'research_threshold': threshold, 'threshold_curve': curve,
            'selection_optimistic': True,
        }
        prediction_parts.append(predictions)
    reference = np.full(len(yd), y.mean())
    report['training_prevalence_reference'] = probability_metrics(yd, reference)
    report['selected_candidate'] = max(report['candidates'], key=lambda name: (
        report['candidates'][name]['fixed_0_5']['average_precision'], name == 'logistic'))
    predictions = pd.concat(prediction_parts, ignore_index=True)
    if return_estimators:
        return report, predictions, fitted
    return report, predictions


def evaluate_frozen_benchmark(cohort, fitted, development_report):
    """Inference only: use saved development choices, never select on benchmark."""
    names = {'logistic', 'hist_gradient_boosting'}
    if (set(fitted) != names or set(development_report['candidates']) != names
            or development_report['benchmark_scored'] is not False
            or development_report['predictors'] != list(PREDICTORS)
            or development_report['selected_candidate'] not in names):
        raise ValueError('Invalid frozen development selection')
    issued = cohort.loc[cohort.start_epoch.eq(2022) & cohort.issued].copy()
    scored = issued.scorable.to_numpy(dtype=bool)
    y = issued.loc[issued.scorable, 'growth_label'].astype(int)
    report = {'model_fits': 0, 'benchmark_scored': True,
              'previously_exposed_benchmark': True,
              'selected_candidate': development_report['selected_candidate'],
              'issued_rows': len(issued), 'scorable_rows': int(scored.sum()),
              'candidates': {}}
    parts = []
    for name in sorted(names):
        model = fitted[name]
        if list(model.classes_) != [0, 1] or list(model.feature_names_in_) != list(PREDICTORS):
            raise ValueError('Saved estimator schema mismatch')
        threshold = development_report['candidates'][name]['research_threshold']
        p = model.predict_proba(issued[list(PREDICTORS)])[:, 1]
        report['candidates'][name] = {
            'fixed_0_5': probability_metrics(y, p[scored]),
            'frozen_development_threshold': probability_metrics(y, p[scored], threshold=threshold)}
        part = issued[['row_id', 'grid_id', 'start_epoch', 'end_epoch',
                       'scorable', 'growth_label']].copy()
        part['model'], part['probability'] = name, p
        part['frozen_threshold'] = threshold
        part['predicted_growth'] = p >= threshold
        parts.append(part)
    # The constant was frozen using training prevalence, not benchmark outcomes.
    bins = development_report['training_prevalence_reference']['calibration']
    reference = next(item['mean_probability'] for item in bins if item['count'])
    report['training_prevalence_reference'] = probability_metrics(y, np.full(len(y), reference))
    return report, pd.concat(parts, ignore_index=True)
