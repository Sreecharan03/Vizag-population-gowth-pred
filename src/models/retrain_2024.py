"""Retraining on three periods, compared on 2024→2026. See docs/retrain-2024.md."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.labels import forecast_2026 as f

STARTS = (2018, 2020, 2022)
ARMS = ('saved', 'refit_2018', 'retrain_all')
MINIMUM_GAIN = 0.01


def training_rows(features, labels, start):
    """Issued, scorable cells of one two-year period with their growth label."""
    part = labels.loc[labels.start_epoch.eq(start)].set_index('grid_id')
    rows = f.build_features(features.loc[features.epoch.eq(start)],
                            part.built_fraction_t1.where(part.built_evidence_t1),
                            part.water_fraction_t1.where(part.water_evidence_t1))
    end = part.built_fraction_t2.where(part.built_evidence_t2).reindex(rows.index)
    keep = rows.issued & end.notna()
    out = rows.loc[keep].copy()
    out['growth'] = (end[keep] - out.built_fraction_t1).ge(f.CHANGE).astype(int)
    return out


def measures(y, probability):
    flagged = f.top_flags(probability)
    hits = int(y[flagged].sum())
    return dict(flagged=int(flagged.sum()), flagged_growth=hits,
                precision=hits / int(flagged.sum()), recall=hits / int(y.sum()),
                lift=f.lift(y, flagged, np.ones(len(y))),
                average_precision=float(average_precision_score(y, probability)))


def gain_interval(y, new, old, grid_ids, size_m, replicates=f.REPLICATES):
    """Paired block bootstrap of the average-precision difference."""
    xy = (np.array([f.grid_indices(g) for g in grid_ids]) + 0.5) * 500
    blocks, inverse = np.unique(np.floor(xy / size_m).astype(int), axis=0, return_inverse=True)
    inverse = np.ravel(inverse)
    rng = np.random.default_rng(f.SEED)
    draws = []
    for _ in range(replicates):
        weight = np.bincount(rng.integers(len(blocks), size=len(blocks)),
                             minlength=len(blocks))[inverse]
        if not np.sum(weight * y):
            continue
        draws.append(average_precision_score(y, new, sample_weight=weight)
                     - average_precision_score(y, old, sample_weight=weight))
    if len(draws) < 0.95 * replicates:
        raise ValueError('Too many undefined resamples')
    return dict(block_m=size_m, blocks=len(blocks),
                interval_95=np.quantile(draws, [0.025, 0.975]).tolist())


def compare(table, replicates=f.REPLICATES):
    """table: grid_id, built_2024, built_2026 and one <arm>_probability per arm."""
    part = table.sort_values('grid_id').dropna(subset=['built_2026'])
    y = (part.built_2026 - part.built_2024).ge(f.CHANGE).to_numpy(int)
    arms = {a: measures(y, part[a + '_probability'].to_numpy()) for a in ARMS}
    gain = arms['retrain_all']['average_precision'] - arms['saved']['average_precision']
    intervals = [gain_interval(y, part.retrain_all_probability.to_numpy(),
                               part.saved_probability.to_numpy(), part.grid_id, s, replicates)
                 for s in f.BLOCKS_M]
    better = gain >= MINIMUM_GAIN and all(i['interval_95'][0] > 0 for i in intervals)
    return dict(scored_cells=len(part), positives=int(y.sum()), arms=arms,
                average_precision_gain=float(gain), gain_intervals=intervals,
                decision='better' if better else 'improvement_not_established')
