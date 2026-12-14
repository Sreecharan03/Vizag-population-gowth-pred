"""D0 descriptive additions to reconciliation; no IO, training or new labels."""
import re
import pandas as pd
from src.labels.reconciliation import reconcile


def _block(grid):
    match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', grid)
    if not match: raise ValueError('Grid ID must bind established 500m bins')
    east, north = map(int, match.groups())
    # Same full-cell-centre 2km bins as spatial_block_cv.assign_blocks.
    return f'{(2*east+1)//8}:{(2*north+1)//8}'


def diagnose_labels(evidence, transitions, cases):
    epochs, rows, summary = reconcile(evidence, transitions)
    if epochs.mean_valid_observation_count.dropna().gt(64).any():
        raise ValueError('Observation counts exceed stored contract')
    if epochs.minimum_valid_observation_count.gt(64).any():
        raise ValueError('Minimum observation count exceeds contract')
    if len({c['grid_id'] for c in cases}) != len(cases) or any(c['grid_id'] not in set(epochs.grid_id) for c in cases):
        raise ValueError('Missing or duplicate diagnostic case assignment')
    epochs['geographic_block_2km'] = epochs.grid_id.map(_block)
    for epoch_col, prefix in [('start_epoch', 'start'), ('end_epoch', 'end')]:
        metrics = ['mean_built_probability', 'mean_temporal_stddev', 'minimum_valid_observation_count',
                   'mean_valid_observation_count', 'aoi_pixel_count', 'start_built_stratum',
                   'support_stratum', 'geographic_block_2km']
        endpoint = epochs[['grid_id', 'epoch', *metrics]].rename(columns={
            'epoch': epoch_col, **{name: prefix+'_'+name for name in metrics}})
        rows = rows.merge(endpoint, on=['grid_id', epoch_col], validate='many_to_one', how='left')
    rows['diagnostic_probability_delta'] = rows.end_mean_built_probability-rows.start_mean_built_probability
    groups = []
    flags = ['diagnostic_growth', 'diagnostic_drop', 'diagnostic_negative', 'diagnostic_stable', 'diagnostic_near_threshold']
    for dimension in ('start_start_built_stratum', 'start_support_stratum', 'start_geographic_block_2km'):
        grouped = rows.assign(_stratum=rows[dimension].astype('string').fillna('missing'))
        for (start, end, value), part in grouped.groupby(['start_epoch', 'end_epoch', '_stratum'], observed=True):
            supported = part.built_evidence_t1 & part.built_evidence_t2
            groups.append({'start_epoch': int(start), 'end_epoch': int(end),
                'dimension': dimension, 'stratum': str(value), 'rows': len(part),
                'supported': int(supported.sum()), 'missing_endpoint_rows': int((~supported).sum()),
                'legacy_eligible': int(part.label_eligible.sum()),
                **{name: int(part[name].sum()) for name in flags}})
    fractions = epochs.pivot(index='grid_id', columns='epoch', values='modal_built_fraction')
    supported = epochs.pivot(index='grid_id', columns='epoch', values='evidence_available')
    trajectories = []
    for grid in sorted(fractions.index):
        for a, b, c in ((2018, 2020, 2022), (2020, 2022, 2024)):
            available = bool(supported.loc[grid, [a, b, c]].all())
            first, second = fractions.loc[grid, b]-fractions.loc[grid, a], fractions.loc[grid, c]-fractions.loc[grid, b]
            trajectories.append({'grid_id': grid, 'first_epoch': a, 'middle_epoch': b, 'last_epoch': c,
                'supported': available, 'first_delta': float(first) if available else None,
                'second_delta': float(second) if available else None,
                'rise_drop': bool(first >= .10 and second <= -.10) if available else None,
                'drop_rebound': bool(first <= -.10 and second >= .10) if available else None})
    trajectories = pd.DataFrame(trajectories)
    case_map = {c['grid_id']: c['group'] for c in cases}
    trajectories['case_group'] = trajectories.grid_id.map(case_map).astype('string')
    summary.update(status='d0_reconciliation_and_fixed_strata_complete_issuance_and_reference_gates_open',
        fixed_strata=groups, trajectory_rows=len(trajectories),
        trajectory_periods=[], start_time_issued_counts=None,
        issuance_limitation='No approved start-time issuance membership supplied; legacy all-epoch eligibility is not substituted.',
        independent_ground_truth_validated=False, input_frames_preserved=True)
    for (a, b, c), part in trajectories.groupby(['first_epoch', 'middle_epoch', 'last_epoch']):
        summary['trajectory_periods'].append({'epochs': [int(a), int(b), int(c)], 'cells': len(part),
            'supported': int(part.supported.sum()), 'rise_drop': int(part.rise_drop.astype('boolean').sum()),
            'drop_rebound': int(part.drop_rebound.astype('boolean').sum())})
    return epochs, rows, trajectories, summary
