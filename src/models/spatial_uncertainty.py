"""Paired fixed-model block bootstrap; no fitting, IO or threshold selection."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

NAMES = ('logistic', 'hist_gradient_boosting')
METRICS = ('average_precision', 'recall', 'precision', 'brier')


def paired_rows(predictions):
    if set(predictions.model) != set(NAMES):
        raise ValueError('Expected exactly two candidates')
    parts = []
    for name in NAMES:
        rows = predictions.loc[predictions.model.eq(name)].sort_values('grid_id').reset_index(drop=True)
        if (rows.grid_id.duplicated().any() or rows.isna().any().any()
                or not rows.start_epoch.eq(2022).all() or not rows.end_epoch.eq(2024).all()
                or not rows.scorable.eq(True).all()
                or not rows.growth_label.isin([0, 1]).all()
                or not rows.frozen_threshold.eq(.15).all()
                or not rows.probability.between(0, 1).all()
                or not rows.predicted_growth.eq(rows.probability.ge(.15)).all()):
            raise ValueError('Invalid benchmark predictions')
        parts.append(rows)
    metadata = ['row_id', 'grid_id', 'growth_label', 'start_epoch', 'end_epoch', 'scorable']
    if not parts[0][metadata].equals(parts[1][metadata]):
        raise ValueError('Unpaired benchmark rows')
    bins = parts[0].grid_id.str.extract(r'^EPSG32644_E(\d+)_N(\d+)$')
    if bins.isna().any().any():
        raise ValueError('Invalid grid identifier')
    return parts, (bins.astype(int).to_numpy() + .5) * 500


def statistics(y, p, weights):
    positive = np.sum(weights * y)
    negative = np.sum(weights * (1-y))
    if positive == 0 or negative == 0:
        return None
    predicted = p >= .15
    tp = np.sum(weights * y * predicted)
    flagged = np.sum(weights * predicted)
    return np.array([average_precision_score(y, p, sample_weight=weights),
                     tp / positive, tp / flagged if flagged else np.nan,
                     np.sum(weights * (p-y)**2) / weights.sum()])


def analyze(predictions, sizes=(2000, 5000), replicates=2000, seed=42):
    if replicates < 20 or any(s < 500 or s % 500 for s in sizes):
        raise ValueError('Invalid resampling protocol')
    parts, xy = paired_rows(predictions)
    y = parts[0].growth_label.to_numpy(dtype=int)
    ps = [part.probability.to_numpy() for part in parts]
    point = [statistics(y, p, np.ones(len(y))) for p in ps]
    if any(x is None for x in point):
        raise ValueError('Both classes required')
    report = {'rows': len(y), 'positives': int(y.sum()), 'replicates': replicates,
              'seed': seed, 'method': 'paired_nonoverlapping_block_percentile_bootstrap',
              'confidence_level': .95, 'delta_direction': 'tree_minus_logistic',
              'model_fits': 0, 'threshold': .15, 'scales': []}
    block_records = []
    for size in sizes:
        blocks, inverse = np.unique(np.floor(xy / size).astype(int), axis=0, return_inverse=True)
        count = len(blocks)
        if count < 5:
            raise ValueError('Too few occupied blocks')
        rng = np.random.default_rng(seed)
        draws = []
        for _ in range(replicates):
            weights = np.bincount(rng.integers(count, size=count), minlength=count)[inverse]
            values = [statistics(y, p, weights) for p in ps]
            if any(v is None for v in values):
                draws.append(np.full((3, 4), np.nan))
            else:
                draws.append(np.array([values[0], values[1], values[1]-values[0]]))
        draws = np.array(draws)
        summaries = {}
        for j, name in enumerate((*NAMES, 'difference')):
            summaries[name] = {}
            for k, metric in enumerate(METRICS):
                valid = draws[:, j, k][np.isfinite(draws[:, j, k])]
                if len(valid) < .95 * replicates:
                    raise ValueError('Too many undefined bootstrap statistics')
                estimate = point[j][k] if j < 2 else point[1][k]-point[0][k]
                summaries[name][metric] = {'estimate': float(estimate),
                    'interval_95': np.quantile(valid, [.025, .975]).tolist(),
                    'valid_replicates': len(valid)}
        for i, (east, north) in enumerate(blocks):
            mask = inverse == i
            record = {'block_size_m': size, 'block': f'{east}:{north}',
                      'west_m': int(east * size), 'south_m': int(north * size),
                      'rows': int(mask.sum()), 'positives': int(y[mask].sum())}
            for name, p in zip(NAMES, ps):
                record[name+'_tp'] = int(((p >= .15) & (y == 1) & mask).sum())
                record[name+'_fp'] = int(((p >= .15) & (y == 0) & mask).sum())
                record[name+'_fn'] = int(((p < .15) & (y == 1) & mask).sum())
            block_records.append(record)
        report['scales'].append({'block_size_m': size, 'occupied_blocks': count,
                                'summary': summaries})
    return report, pd.DataFrame(block_records)
