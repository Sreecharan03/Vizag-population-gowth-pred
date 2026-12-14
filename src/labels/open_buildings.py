"""Compare Open Buildings Temporal with the Dynamic World proxy. Diagnosis only.

Open Buildings annual layers are centred on 30 June and use imagery from both
sides of that date, so they are never predictors for a 31 March cutoff.
No labels are changed and nothing is fitted here.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

COLLECTION = 'GOOGLE/Research/open-buildings-temporal/v1'
YEARS = (2018, 2020, 2022)
THRESHOLDS = {'p20': 0.20, 'p35': 0.35, 'p50': 0.50}
SCALE_M = 4
EXPECTED_CELLS = 6371
CHANGE = 0.10
# Research conventions, fixed before any Open Buildings value was seen.
MINIMUM_PIXEL_COVERAGE = 0.90
MINIMUM_COMMON_CELL_FRACTION = 0.90
MAXIMUM_LOSS_TO_GAIN = 0.50
MINIMUM_AGREEMENT_AUC = 0.65
_GRID = re.compile(r'EPSG32644_E(\d+)_N(\d+)')


def cell_square(grid_id, size_m=500):
    """Closed EPSG:32644 ring of the zero-anchored grid cell."""
    match = _GRID.fullmatch(grid_id)
    if not match:
        raise ValueError('Invalid grid ID')
    x, y = int(match[1]) * size_m, int(match[2]) * size_m
    return [(x, y), (x + size_m, y), (x + size_m, y + size_m), (x, y + size_m), (x, y)]


def dynamic_world_table(cohort):
    """One row per cell: 2018/2020/2022 modal built fraction and growth labels."""
    first = cohort.loc[cohort.start_epoch.eq(2018)].set_index('grid_id').sort_index()
    second = cohort.loc[cohort.start_epoch.eq(2020)].set_index('grid_id').sort_index()
    if (len(first) != EXPECTED_CELLS or not first.index.is_unique
            or not first.index.equals(second.index)):
        raise ValueError('Cohort cell membership differs from the contract')
    if not np.allclose(first.built_fraction_t2, second.built_fraction_t1,
                       rtol=0, atol=1e-12, equal_nan=True):
        raise ValueError('Shared 2020 built fraction differs')
    table = pd.DataFrame(index=first.index)
    table['dw_2018'] = first.built_fraction_t1.where(first.built_evidence_t1)
    table['dw_2020'] = first.built_fraction_t2.where(first.built_evidence_t2)
    table['dw_2022'] = second.built_fraction_t2.where(second.built_evidence_t2)
    table['growth_2018_2020'] = first.growth_label.where(first.scorable)
    return table


def open_buildings_table(records, expected_pixels, grid_ids):
    """Turn per-cell/year reducer records into fractions; unsupported stays NaN."""
    frame = pd.DataFrame.from_records(records)
    if (frame.duplicated(['grid_id', 'year']).any() or set(frame.year) != set(YEARS)
            or set(frame.grid_id) != set(grid_ids) or len(frame) != len(grid_ids) * len(YEARS)):
        raise ValueError('Open Buildings records are incomplete or duplicated')
    table = pd.DataFrame(index=pd.Index(sorted(grid_ids), name='grid_id'))
    for year in YEARS:
        part = frame.loc[frame.year.eq(year)].set_index('grid_id').loc[table.index]
        coverage = part['count'].fillna(0).to_numpy(float) / np.array(
            [expected_pixels[g] for g in table.index], float)
        for name in THRESHOLDS:
            values = part[name].to_numpy(float)
            finite = values[np.isfinite(values)]
            if ((finite < 0) | (finite > 1)).any():
                raise ValueError('Fraction outside [0, 1]')
            table[f'ob_{name}_{year}'] = np.where(coverage >= MINIMUM_PIXEL_COVERAGE, values, np.nan)
    return table


def rank_auc(score, positive):
    """Probability that a positive outranks a negative; ties count half."""
    score, positive = np.asarray(score, float), np.asarray(positive, bool)
    n1, n0 = int(positive.sum()), int((~positive).sum())
    if not n1 or not n0:
        return None
    ranks = pd.Series(score).rank(method='average').to_numpy()
    return float((ranks[positive].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def change_summary(start, end):
    delta = np.asarray(end, float) - np.asarray(start, float)
    gain = float(delta[delta > 0].sum())
    loss = float(-delta[delta < 0].sum())
    return dict(cells=len(delta), mean_change=float(delta.mean()),
                rose_10pp=int((delta >= CHANGE).sum()), fell_10pp=int((delta <= -CHANGE).sum()),
                loss_to_gain=loss / gain if gain > 0 else None)


def compare(dw, ob):
    """Descriptive comparison plus the fixed decision on using a second source."""
    table = dw.join(ob, how='inner', validate='one_to_one')
    if len(table) != len(dw):
        raise ValueError('Cell join lost rows')
    values = [f'dw_{y}' for y in YEARS] + [f'ob_{n}_{y}' for n in THRESHOLDS for y in YEARS]
    common = table.dropna(subset=values)
    if common.empty:
        raise ValueError('No cell is supported in every source and year')
    measures = ['dw'] + [f'ob_{n}' for n in THRESHOLDS]
    means = {m: {str(y): float(common[f'{m}_{y}'].mean()) for y in YEARS} for m in measures}
    changes = {m: {f'{a}_{b}': change_summary(common[f'{m}_{a}'], common[f'{m}_{b}'])
                   for a, b in ((2018, 2020), (2020, 2022))} for m in measures}
    reversing = common.loc[(common.dw_2020 - common.dw_2018 >= CHANGE)
                           & (common.dw_2022 - common.dw_2020 <= -CHANGE)]
    labelled = common.loc[common.growth_2018_2020.notna()]
    reversal, agreement, checks = {}, {}, {}
    checks['common_cell_coverage'] = len(common) >= MINIMUM_COMMON_CELL_FRACTION * len(table)
    for name in THRESHOLDS:
        key = 'ob_' + name
        delta = reversing[f'{key}_2022'] - reversing[f'{key}_2020']
        reversal[key] = dict(cells=len(reversing),
                             mean_change_2020_2022=float(delta.mean()) if len(delta) else None,
                             also_fell=int((delta < 0).sum()))
        auc = rank_auc(labelled[f'{key}_2020'] - labelled[f'{key}_2018'],
                       labelled.growth_2018_2020.astype(int) == 1)
        agreement[key] = auc
        ratio = changes[key]['2020_2022']['loss_to_gain']
        checks[f'{key}_no_mean_dip'] = changes[key]['2020_2022']['mean_change'] >= 0
        checks[f'{key}_losses_small'] = ratio is not None and ratio < MAXIMUM_LOSS_TO_GAIN
        checks[f'{key}_agrees_on_growth'] = auc is not None and auc >= MINIMUM_AGREEMENT_AUC
    return dict(
        candidate_cells=len(table), common_cells=len(common), mean_built=means, changes=changes,
        dynamic_world_rise_then_drop=reversal, growth_2018_2020_auc=agreement, checks=checks,
        decision=('usable_as_candidate_second_source' if all(checks.values())
                  else 'second_source_not_supported'),
        limits=['Buildings only; roads and cleared land are not counted',
                'Also derived from Sentinel-2; not independent physical truth',
                'A steadier series can come from temporal smoothing in the producer model',
                'Annual layers use imagery after 31 March: labels only, never predictors'])
