"""Score a frozen 2024 ranking on the 2026 Dynamic World proxy. No fitting."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

INDEX_NAMES = ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')
MEANS = [n + '_filtered_mean' for n in INDEX_NAMES]
SUPPORT = [n + '_usable_fraction_of_aoi_pixels' for n in INDEX_NAMES]
STATE = ['built_fraction_t1', 'water_fraction_t1', 'elevation_mean_m', 'slope_mean_degrees',
         'neighbour_built_mean', 'neighbour_built_std']
CHANGE = 0.10
TOP_FRACTION = 0.10
MINIMUM_LIFT = 2.0
MINIMUM_POSITIVES = 30
BLOCKS_M = (2000, 5000)
REPLICATES = 2000
SEED = 42
BUILT_CLASS, WATER_CLASS, LABEL_NODATA = 6, 0, 255
_GRID = re.compile(r'EPSG32644_E(\d+)_N(\d+)')


def grid_indices(grid_id):
    match = _GRID.fullmatch(grid_id)
    if not match:
        raise ValueError('Invalid grid ID')
    return int(match[1]), int(match[2])


def cell_raster(grid_ids, width, height, left, top, pixel=10, cell=500):
    """1-based position in grid_ids for each pixel centre; 0 where unknown."""
    lookup = {grid_indices(g): i + 1 for i, g in enumerate(grid_ids)}
    east = ((left + pixel * (np.arange(width) + 0.5)) // cell).astype('int64')
    north = ((top - pixel * (np.arange(height) + 0.5)) // cell).astype('int64')
    ue, ce = np.unique(east, return_inverse=True)
    un, cn = np.unique(north, return_inverse=True)
    table = np.array([[lookup.get((int(e), int(n)), 0) for e in ue] for n in un], 'int32')
    return table[cn[:, None], ce[None, :]]


def aggregate(label_mode, inside, ids, grid_ids):
    """Per-cell built and water modal fractions inside the AOI."""
    if not (label_mode.shape == inside.shape == ids.shape):
        raise ValueError('Raster shapes differ')
    if (inside & (ids == 0)).any():
        raise ValueError('An AOI pixel has no grid cell')
    valid = inside & (label_mode != LABEL_NODATA)
    cells, classes = ids[valid], label_mode[valid]
    size = len(grid_ids) + 1
    count = np.bincount(cells, minlength=size)[1:]
    out = pd.DataFrame(index=pd.Index(grid_ids, name='grid_id'))
    out['valid_pixels'] = count
    for name, value in (('built', BUILT_CLASS), ('water', WATER_CLASS)):
        hits = np.bincount(cells[classes == value], minlength=size)[1:]
        out[name] = np.divide(hits, count, out=np.full(len(grid_ids), np.nan), where=count > 0)
    return out


def reproduction(computed, stored):
    """Fixed gate comparing recomputed fractions with the stored ones."""
    a, b = computed.to_numpy(float), stored.loc[computed.index].to_numpy(float)
    if not np.array_equal(np.isfinite(a), np.isfinite(b)):
        raise ValueError('Cell support differs from the stored labels')
    difference = np.abs(a - b)[np.isfinite(a)]
    report = dict(cells=int(len(difference)), mean_absolute=float(difference.mean()),
                  within_0p01=float((difference <= 0.01).mean()), maximum=float(difference.max()))
    report['passed'] = report['within_0p01'] >= 0.99 and report['mean_absolute'] <= 0.002
    return report


def build_features(rows, built, water):
    """Start-year features and issuance flags using the Clay screen's rules."""
    frame = rows.set_index('grid_id').sort_index().copy()
    frame['built_fraction_t1'] = built.reindex(frame.index)
    frame['water_fraction_t1'] = water.reindex(frame.index)
    values = {grid_indices(g): v for g, v in frame.built_fraction_t1.items() if np.isfinite(v)}
    means, spreads = [], []
    for grid in frame.index:
        e, n = grid_indices(grid)
        nearby = [values[(e + x, n + y)] for x in (-1, 0, 1) for y in (-1, 0, 1)
                  if (x or y) and (e + x, n + y) in values]
        means.append(np.mean(nearby) if nearby else np.nan)
        spreads.append(np.std(nearby) if nearby else np.nan)
    frame['neighbour_built_mean'], frame['neighbour_built_std'] = means, spreads
    frame['issued'] = (frame.aoi_fraction.gt(0) & frame[SUPPORT].ge(0.5).all(axis=1)
                       & np.isfinite(frame[MEANS]).all(axis=1)
                       & frame.built_fraction_t1.lt(0.9) & frame.water_fraction_t1.lt(0.5))
    return frame


def top_flags(probability):
    """Top tenth; input must already be in grid-ID order for stable ties."""
    flagged = np.zeros(len(probability), bool)
    order = np.argsort(-np.asarray(probability, float), kind='stable')
    flagged[order[:int(np.ceil(TOP_FRACTION * len(probability)))]] = True
    return flagged


def lift(y, flagged, weight):
    base = np.sum(weight * y) / np.sum(weight)
    chosen = np.sum(weight * flagged)
    if not chosen or not base:
        return None
    return float(np.sum(weight * flagged * y) / chosen / base)


def block_interval(y, flagged, grid_ids, size_m, replicates=REPLICATES):
    xy = (np.array([grid_indices(g) for g in grid_ids]) + 0.5) * 500
    blocks, inverse = np.unique(np.floor(xy / size_m).astype(int), axis=0, return_inverse=True)
    inverse = np.ravel(inverse)
    if len(blocks) < 5:
        raise ValueError('Too few spatial blocks')
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(replicates):
        counts = np.bincount(rng.integers(len(blocks), size=len(blocks)), minlength=len(blocks))
        value = lift(y, flagged, counts[inverse])
        if value is not None:
            draws.append(value)
    if len(draws) < 0.95 * replicates:
        raise ValueError('Too many undefined resamples')
    return dict(block_m=size_m, blocks=len(blocks),
                interval_95=np.quantile(draws, [0.025, 0.975]).tolist())


def score(ranking, built_2026, replicates=REPLICATES):
    """Apply the pass rule written in docs/forecast-2026-test.md."""
    frame = ranking.sort_values('grid_id').reset_index(drop=True).copy()
    if frame.grid_id.duplicated().any():
        raise ValueError('Duplicate ranking rows')
    frame['built_2026'] = built_2026.reindex(frame.grid_id).to_numpy()
    flags = {arm: top_flags(frame[arm + '_probability']) for arm in ('B_tree', 'A')}
    scorable = np.isfinite(frame.built_2026.to_numpy())
    part = frame.loc[scorable]
    y = (part.built_2026 - part.built_2024).ge(CHANGE).to_numpy(int)
    positives = int(y.sum())
    arms = {}
    for arm, flagged in flags.items():
        chosen = flagged[scorable]
        hits, total = int(y[chosen].sum()), int(chosen.sum())
        arms[arm] = dict(flagged=total, flagged_growth=hits,
                         precision=hits / total if total else None,
                         recall=hits / positives if positives else None,
                         lift=lift(y, chosen, np.ones(len(y))),
                         average_precision=(float(average_precision_score(
                             y, part[arm + '_probability'])) if positives else None))
    result = dict(issued_cells=len(frame), scored_cells=len(part), positives=positives,
                  prevalence=positives / len(part), arms=arms)
    if positives < MINIMUM_POSITIVES:
        result['decision'] = 'inconclusive'
        return result, frame
    chosen = flags['B_tree'][scorable]
    result['intervals'] = [block_interval(y, chosen, part.grid_id, s, replicates) for s in BLOCKS_M]
    passed = (arms['B_tree']['lift'] >= MINIMUM_LIFT
              and all(i['interval_95'][0] > 1 for i in result['intervals']))
    result['decision'] = 'pass' if passed else 'fail'
    return result, frame
