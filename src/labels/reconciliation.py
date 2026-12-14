"""Read-only table reconciliation for the redesign; no IO, labels changed or fits."""
import numpy as np
import pandas as pd

EPOCHS = (2018, 2020, 2022, 2024)
PAIRS = ((2018, 2020), (2020, 2022), (2022, 2024))


def _keys(frame, columns):
    if (frame.columns.duplicated().any() or frame[columns].isna().any().any()
            or frame.duplicated(columns).any()):
        raise ValueError('Missing or duplicate evidence keys')


def reconcile(evidence, transitions):
    """Validate stored endpoints and legacy labels; add nullable diagnostic flags.

    Does not infer prospective issuance from the old all-epoch eligibility.
    All input frames are preserved and all transition candidates retained.
    """
    e, t = evidence.copy(deep=True), transitions.copy(deep=True)
    _keys(e, ['grid_id', 'epoch'])
    _keys(t, ['grid_id', 'start_epoch', 'end_epoch'])
    if set(e.epoch.unique()) != set(EPOCHS):
        raise ValueError('Unexpected evidence epochs')
    cells = set(e.grid_id)
    if len(e) != len(cells)*4 or set(t.grid_id) != cells or len(t) != len(cells)*3:
        raise ValueError('Incomplete cell-year or transition population')
    if set(map(tuple, t[['start_epoch', 'end_epoch']].drop_duplicates().to_numpy())) != set(PAIRS):
        raise ValueError('Unexpected transition periods')
    # Require every cell to have every epoch and transition, not only total counts.
    if any(set(g.epoch) != set(EPOCHS) for _, g in e.groupby('grid_id')):
        raise ValueError('Missing cell-year')
    for name in ['evidence_available']:
        if e[name].isna().any() or not pd.api.types.is_bool_dtype(e[name]):
            raise ValueError('Evidence flags must be nonnull booleans')
    for name in ['label_eligible', 'built_evidence_t1', 'built_evidence_t2']:
        if t[name].isna().any() or not pd.api.types.is_bool_dtype(t[name]):
            raise ValueError('Transition flags must be nonnull booleans')
    metrics = ['modal_built_fraction', 'mean_built_probability', 'mean_temporal_stddev']
    for name in metrics:
        values = e[name].dropna()
        if not np.isfinite(values).all() or not values.between(0, 1).all():
            raise ValueError('Invalid evidence fraction or variation')
    for name in ['aoi_pixel_count', 'minimum_valid_observation_count']:
        values = e[name]
        if (values.isna().any() or not np.isfinite(values).all()
                or not values.ge(0).all() or not values.eq(np.floor(values)).all()):
            raise ValueError('Invalid evidence counts')
    mean_count = e.mean_valid_observation_count
    available = e.evidence_available
    if (not e.aoi_pixel_count.gt(0).eq(available).all()
            or e.loc[available, metrics].isna().any().any()
            or e.loc[~available, metrics].notna().any().any()
            or not e.loc[available, 'minimum_valid_observation_count'].ge(1).all()
            or not e.loc[~available, 'minimum_valid_observation_count'].eq(0).all()
            or mean_count[available].isna().any()
            or not np.isfinite(mean_count[available]).all()
            or not mean_count[available].ge(e.loc[available, 'minimum_valid_observation_count']).all()
            or mean_count[~available].notna().any()):
        raise ValueError('Evidence availability/count consistency failed')
    e['start_built_stratum'] = pd.cut(e.modal_built_fraction,
        [0, .1, .5, .9, np.nextafter(1., 2.)], right=False,
        labels=['0_to_0.1', '0.1_to_0.5', '0.5_to_0.9', '0.9_to_1']).astype('string')
    e['support_stratum'] = pd.cut(e.minimum_valid_observation_count,
        [-1, 0, 3, 7, np.inf], labels=['zero', 'one_to_three', 'four_to_seven', 'eight_plus']).astype('string')
    for epoch_col, suffix in [('start_epoch', 't1'), ('end_epoch', 't2')]:
        endpoints = e[['grid_id', 'epoch', 'modal_built_fraction', 'evidence_available']].rename(
            columns={'epoch': epoch_col, 'modal_built_fraction': 'source_fraction_'+suffix,
                     'evidence_available': 'source_evidence_'+suffix})
        t = t.merge(endpoints, on=['grid_id', epoch_col], how='left',
                    validate='many_to_one', indicator=True)
        if not t['_merge'].eq('both').all():
            raise ValueError('Missing endpoint join')
        t = t.drop(columns='_merge')
        if (not np.allclose(t['built_fraction_'+suffix], t['source_fraction_'+suffix],
                            atol=1e-10, rtol=0, equal_nan=True)
                or not t['built_evidence_'+suffix].eq(t['source_evidence_'+suffix]).all()):
            raise ValueError('Published endpoint differs from cell evidence')
    delta = t.built_fraction_t2-t.built_fraction_t1
    if not np.allclose(t.delta_built_fraction, delta, atol=1e-10, rtol=0, equal_nan=True):
        raise ValueError('Published delta differs from endpoints')
    supported = t.built_evidence_t1 & t.built_evidence_t2
    if (t.loc[~t.label_eligible, 'growth_label_candidate'].notna().any()
            or not t.loc[t.label_eligible, 'growth_label_candidate'].isin([0, 1]).all()
            or not supported[t.label_eligible].all()
            or not t.loc[t.label_eligible, 'growth_label_candidate'].astype(int).eq(
                delta[t.label_eligible].ge(.10).astype(int)).all()
            or not t.candidate_threshold_fraction.eq(.10).all()):
        raise ValueError('Published eligibility/threshold label mismatch')
    rules = {'diagnostic_growth': delta.ge(.10), 'diagnostic_drop': delta.le(-.10),
             'diagnostic_negative': delta.lt(0), 'diagnostic_stable': delta.abs().le(.02),
             'diagnostic_near_threshold': (delta-.10).abs().le(.01)}
    for name, values in rules.items():
        t[name] = pd.array(values.where(supported, None), dtype='boolean')
    summary = {'status': 'reconciled_diagnostic_not_physical_validation',
               'cell_year_rows': len(e), 'transition_rows': len(t),
               'cells': len(cells), 'model_fits': 0, 'input_labels_changed': False,
               'prospective_issuance': 'not_supplied_not_inferred_from_legacy_flags',
               'periods': []}
    for (start, end), rows in t.groupby(['start_epoch', 'end_epoch']):
        summary['periods'].append({'start_epoch': int(start), 'end_epoch': int(end),
            'candidates': len(rows), 'supported': int((rows.built_evidence_t1 & rows.built_evidence_t2).sum()),
            'legacy_eligible': int(rows.label_eligible.sum()),
            **{name: int(rows[name].sum()) for name in rules}})
    return e, t, summary
