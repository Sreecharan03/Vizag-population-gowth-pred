"""Fixed-case DW observation sensitivity. No model fitting or label replacement."""
import re
import numpy as np
from src.labels.dw_pixel_canary import CanaryTransport, GRID_ID, build_plan
from src.labels.dw_pixel_diagnosis import EPOCHS, diagnose_case, validate_cube


def case_grid(case):
    match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', case['grid_id'])
    if match is None: raise ValueError('Unexpected cell identity')
    east, north = map(int, match.groups())
    bounds = [east*500, north*500, (east+1)*500, (north+1)*500]
    saved = np.asarray(case['footprint_bounds_m'])
    if saved.shape != (4,) or not np.allclose(saved, bounds, rtol=0, atol=1e-6):
        raise ValueError('Cell identity/bounds mismatch')
    return [10, 0, bounds[0], 0, -10, bounds[3]]


def fixed_cases(plan):
    cases = plan['selection']['selected']
    if len(cases) != 12 or len({c['grid_id'] for c in cases}) != 12 or cases[0]['grid_id'] != GRID_ID:
        raise ValueError('Fixed twelve-case population changed')
    for case in cases: case_grid(case)
    return cases


class ExpansionTransport(CanaryTransport):
    def bind_cases(self, plans):
        if self.planned is not None or len(plans) != 11 or GRID_ID in plans:
            raise PermissionError('Exactly eleven new cases required')
        frozen = {}
        for grid_id, plan in plans.items():
            checker = CanaryTransport(self.session)
            checker.bind(plan)
            if not frozen:
                frozen.update({y: {'metadata': checker.planned[y]['metadata']} for y in EPOCHS})
            if any(frozen[y]['metadata'] != checker.planned[y]['metadata'] for y in EPOCHS):
                raise PermissionError('Cell metadata queries differ')
            for year in EPOCHS: frozen[(grid_id, year)] = checker.planned[year]
        self.planned = frozen
        self.sequence = ([('before', y) for y in EPOCHS]
            + [step for grid_id in plans for y in EPOCHS
               for step in (('thumbnail', (grid_id,y)), ('pixels', (grid_id,y)))]
            + [('after', y) for y in EPOCHS])


def prepare_plans(ee, sources, cases):
    return {c['grid_id']: build_plan(ee, sources, case_grid(c)) for c in cases[1:]}


def review_case(case, cubes, mask, counts):
    """All-epoch support is diagnostic only, not prospective eligibility."""
    for year in EPOCHS: validate_cube(cubes[year], counts[year])
    if mask.dtype != np.dtype('bool') or mask.shape != (50,50):
        raise ValueError('Invalid per-cell mask')
    if mask.any():
        summary = diagnose_case(cubes, mask, counts)
    else:
        summary = dict(status='unscorable_empty_aoi', rows=[], common_all_epochs_pixels=0)
    support = mask.copy()
    for year in EPOCHS:
        support &= (cubes[year]['full_label_count'] > 0) & (cubes[year]['selected_label_count'] > 0)
    denominator = int(support.sum())
    transitions = []
    for start, end in ((2020,2022),(2022,2024)):
        row = dict(start_epoch=start, end_epoch=end, common_valid_pixels=denominator)
        for subset in ('full','selected'):
            a = int(np.count_nonzero(support & (cubes[start][subset+'_mode'] == 6)))
            b = int(np.count_nonzero(support & (cubes[end][subset+'_mode'] == 6)))
            row[subset+'_built_counts'] = [a,b] if denominator else None
            row[subset+'_fraction_change'] = (b-a)/denominator if denominator else None
            row[subset+'_growth_at_10pp'] = (b-a)*10 >= denominator if denominator else None
        row['proxy_growth_status_differs'] = (row['full_growth_at_10pp'] != row['selected_growth_at_10pp']
            if denominator else None)
        transitions.append(row)
    return dict(grid_id=case['grid_id'], group=case['group'], transform=case_grid(case),
        aoi_pixels=int(mask.sum()), summary=summary, transitions=transitions,
        production_labels_changed=False, eligibility_aware_labels=False,
        independent_truth_validated=False, training_authorized=False)
