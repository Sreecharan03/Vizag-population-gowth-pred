"""Complete the missing final 2024 joint-support date from pinned saved statistics.

No IO, network, fitting or relabelling. A 50x50 boolean validity mask is
uniquely determined by its recorded valid-pixel count only when that count is
0 or 2500. Any other count stops: this module never guesses pixel positions,
interpolates, or substitutes bounds for evidence.

The prior per-date statistics come from the earlier individual-date review
(review-1.4.1); the joint audit reproduced them exactly for all 276 decoded
cell-dates under the same frozen mask policy. Masks completed here are
therefore *derived from bound counts*, not independently re-decoded pixels.
"""
import numpy as np
from src.labels.dw_pixel_diagnosis import EPOCHS
from src.labels.sentinel_joint_support import compare_support

CORE_PIXELS = 2500
VALID_SCL = ('4', '5', '6', '7')
PRIMARY_MINIMUM = 4


def determined_final_masks(valid, cases, prior_rows, scene, year_index=2, date_index=7):
    """Return a completed copy of ``valid`` plus per-cell provenance.

    ``valid`` must hold empty placeholders at [:, year_index, date_index].
    """
    if (not isinstance(valid, np.ndarray) or valid.dtype != np.dtype('bool')
            or valid.shape != (len(cases), len(EPOCHS), 8, 50, 50)):
        raise ValueError('Unexpected validity array schema')
    if valid[:, year_index, date_index].any():
        raise ValueError('Missing-date slots are not empty placeholders')
    stats = {}
    for row in prior_rows:
        token = (row['grid_id'], row['scene_id'])
        if token in stats: raise ValueError('Duplicate prior cell-date statistics')
        stats[token] = row
    completed = valid.copy(); provenance = []
    for ci, case in enumerate(cases):
        row = stats.get((case['grid_id'], scene))
        if row is None: raise ValueError('Missing prior statistics for final date')
        count, nonfinite, scl = row['valid_pixels'], row['nonfinite_or_nodata_pixels'], row['scl_counts']
        if (row['cell_pixels'] != CORE_PIXELS or row['epoch'] != EPOCHS[year_index]
                or any(type(v) is not int or v < 0 for v in [count, nonfinite, *scl.values()])
                or set(scl) != {str(i) for i in range(12)} or sum(scl.values()) != CORE_PIXELS):
            raise ValueError('Prior statistics schema or identity mismatch')
        if count == CORE_PIXELS:
            # Every core pixel valid requires finite data and an accepted SCL class.
            if nonfinite != 0 or sum(scl[c] for c in VALID_SCL) != CORE_PIXELS:
                raise ValueError('All-valid count contradicts finiteness/SCL statistics')
            completed[ci, year_index, date_index] = True
        elif count != 0:
            raise ValueError('Final-date mask is not determined by its count; refusing to guess')
        provenance.append(dict(grid_id=case['grid_id'], scene_id=scene,
            array_index=[ci, year_index, date_index], valid_pixels=count,
            nonfinite_or_nodata_pixels=nonfinite, determined_mask_value=bool(count),
            source='review-1.4.1 cell_date_statistics (count-determined, not re-decoded)'))
    return completed, provenance


def _transition_rows(curve_row):
    return {f"{t['start_epoch']}-{t['end_epoch']}": t for t in curve_row['transitions']}


def support_report(cases, valid, cubes, aois, full_counts):
    """Joint support curves plus an all-valid DW-only reference on the same code path."""
    reports, aggregate = [], {}
    for ci, case in enumerate(cases):
        grid = case['grid_id']
        joint = compare_support(cubes[grid], {y: valid[ci, yi] for yi, y in enumerate(EPOCHS)},
                                aois[grid], full_counts)
        everywhere = {y: np.ones((8, 50, 50), dtype=bool) for y in EPOCHS}
        reference = compare_support(cubes[grid], everywhere, aois[grid], full_counts)['support_curve'][0]
        ref_rows = _transition_rows(reference)
        for row in joint['support_curve']:
            minimum = row['minimum_dates']
            bucket = aggregate.setdefault(minimum, {k: dict(scorable=0, full_vs_selected_differ=0,
                full_changed_vs_dw_only=0, selected_changed_vs_dw_only=0) for k in ref_rows})
            for key, transition in _transition_rows(row).items():
                if not row['common_all_epochs_pixels']: continue
                counts = bucket[key]; counts['scorable'] += 1
                counts['full_vs_selected_differ'] += int(
                    transition['full_growth_at_10pp'] != transition['selected_growth_at_10pp'])
                for subset in ('full', 'selected'):
                    counts[subset + '_changed_vs_dw_only'] += int(
                        transition[subset + '_growth_at_10pp'] != ref_rows[key][subset + '_growth_at_10pp'])
        primary = joint['support_curve'][PRIMARY_MINIMUM - 1]
        if primary['minimum_dates'] != PRIMARY_MINIMUM: raise ValueError('Support curve order drift')
        entry = dict(grid_id=grid, group=case['group'], support_curve=joint['support_curve'],
            dw_only_reference=reference, primary=primary,
            primary_scorable=primary['common_all_epochs_pixels'] > 0,
            sentinel_count_histogram_in_aoi={str(y): np.bincount(valid[ci, yi].sum(axis=0)[aois[grid]]
                .astype('int16'), minlength=9).tolist() for yi, y in enumerate(EPOCHS)})
        if case['group'] == 'drop_rebound':
            rows = primary['transitions']
            entry['drop_rebound_persists_in_both'] = (all(rows[0][s + '_fraction_change'] < 0
                and rows[1][s + '_fraction_change'] > 0 for s in ('full', 'selected'))
                if entry['primary_scorable'] else None)
        reports.append(entry)
    return dict(cases=reports, transition_counts_by_minimum_dates={str(k): v for k, v in sorted(aggregate.items())},
        primary_minimum_dates=PRIMARY_MINIMUM)


def check_reference(reports, saved_table):
    """Exact reproduction gate against the completed DW-only expansion review."""
    if [r['grid_id'] for r in reports] != [row['grid_id'] for row in saved_table]:
        raise ValueError('Case order differs from saved DW-only review')
    for report, saved in zip(reports, saved_table):
        reference = report['dw_only_reference']
        if reference['common_all_epochs_pixels'] != saved['common_pixels']:
            raise ValueError('DW-only common support not reproduced')
        rows = _transition_rows(reference)
        for transition in saved['transitions']:
            ours = rows[f"{transition['start_epoch']}-{transition['end_epoch']}"]
            built = {f['epoch']: f for f in reference['fractions']}
            for subset in ('full', 'selected'):
                pair = [built[transition['start_epoch']][subset + '_built_pixels'],
                        built[transition['end_epoch']][subset + '_built_pixels']]
                if (pair != transition[subset + '_built_counts']
                        or ours[subset + '_growth_at_10pp'] != transition[subset + '_growth_at_10pp']):
                    raise ValueError('DW-only built counts or predicates not reproduced')
    return True
