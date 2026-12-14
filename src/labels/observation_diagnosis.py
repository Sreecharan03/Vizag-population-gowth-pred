"""D1: reuse saved individual-date evidence; no pixels, IO, models or relabelling."""
from collections import defaultdict
from datetime import datetime, timezone
import math


def _count(value, maximum=2500):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Malformed saved pixel count')
    return value


def diagnose_observations(plan, preflight, saved):
    selected = plan['selection']['selected']
    cells = {c['grid_id']: c['group'] for c in selected}
    if len(selected) != 12 or len(cells) != 12:
        raise ValueError('Expected exact 12 selected diagnostic cases')
    identities = {s['key']: s for s in preflight['scene_sources']}
    observed = {s['key']: s for s in saved['source_identities']}
    if (len(preflight['scene_sources']) != 48 or len(saved['source_identities']) != 48
            or len(identities) != 48 or len(observed) != 48 or set(identities) != set(observed)):
        raise ValueError('D1 source membership mismatch')
    scenes = {}
    for key, item in identities.items():
        if any(item[name] != observed[key][name] for name in ('version_id', 'bytes')):
            raise ValueError('D1 source version/size differs from preflight')
        scene = item['scene_id']; epoch = item['epoch']
        timestamp = datetime.strptime(scene.split('_')[2], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        if epoch not in (2020, 2022, 2024) or not datetime(epoch, 1, 1, tzinfo=timezone.utc) <= timestamp < datetime(epoch, 4, 1, tzinfo=timezone.utc):
            raise ValueError('D1 acquisition outside fixed epoch window')
        entry = scenes.setdefault(scene, {'epoch': epoch, 'timestamp': timestamp, 'roles': set()})
        if entry['epoch'] != epoch or item['role'] in entry['roles']:
            raise ValueError('D1 repeated/inconsistent scene role')
        entry['roles'].add(item['role'])
    if len(scenes) != 24 or any(s['roles'] != {'reflectance', 'scl'} for s in scenes.values()):
        raise ValueError('Expected 24 paired selected scenes')
    for epoch in (2020, 2022, 2024):
        dates = [s['timestamp'].date() for s in scenes.values() if s['epoch'] == epoch]
        if len(dates) != 8 or len(set(dates)) != 8:
            raise ValueError('Expected eight unique sensing dates per epoch')
    panels = saved['cells']
    expected_panels = {(cell, epoch) for cell in cells for epoch in (2020, 2022, 2024)}
    if len(panels) != 36 or {(p['grid_id'], p['epoch']) for p in panels} != expected_panels or any(
            p['group'] != cells[p['grid_id']] for p in panels):
        raise ValueError('D1 panel/case assignments differ')
    statistics = saved['cell_date_statistics']
    expected_rows = {(cell, scene) for cell in cells for scene in scenes}
    if len(statistics) != 288 or {(r['grid_id'], r['scene_id']) for r in statistics} != expected_rows:
        raise ValueError('D1 missing/duplicate cell-date records')
    groups = defaultdict(list)
    for row in statistics:
        source = scenes[row['scene_id']]
        if row['epoch'] != source['epoch'] or row['acquisition'] != source['timestamp'].strftime('%Y%m%dT%H%M%S'):
            raise ValueError('D1 statistic acquisition differs from pinned scene')
        total = _count(row['cell_pixels'])
        if total != 2500: raise ValueError('D1 requires full 500m square denominator')
        valid, missing = _count(row['valid_pixels']), _count(row['nonfinite_or_nodata_pixels'])
        fraction = row['valid_fraction']
        if (valid+missing > total or not math.isfinite(fraction)
                or not math.isclose(fraction, valid/total, rel_tol=0, abs_tol=1e-12)):
            raise ValueError('D1 saved validity denominators inconsistent')
        classes = row['scl_counts']
        if set(classes) != {str(i) for i in range(12)} or sum(_count(v) for v in classes.values()) != total:
            raise ValueError('D1 SCL histogram mismatch')
        groups[(row['grid_id'], row['epoch'])].append(row)
    result = []
    for (cell, epoch), rows in sorted(groups.items()):
        by_date = sorted(rows, key=lambda r: r['acquisition'])
        total = 8*2500
        source_missing = sum(r['nonfinite_or_nodata_pixels'] for r in rows)
        valid = sum(r['valid_pixels'] for r in rows)
        result.append({'grid_id': cell, 'epoch': epoch, 'case_group': cells[cell], 'selected_dates': 8,
            'any_source_finite_dates': sum(r['nonfinite_or_nodata_pixels'] < 2500 for r in rows),
            'any_mask_valid_dates': sum(r['valid_pixels'] > 0 for r in rows),
            'fully_mask_valid_dates': sum(r['valid_pixels'] == 2500 for r in rows),
            'fully_source_missing_dates': [r['acquisition'] for r in by_date if r['nonfinite_or_nodata_pixels'] == 2500],
            'pixel_date_denominator': total, 'source_missing_pixel_dates': source_missing,
            'source_finite_mask_rejected_pixel_dates': total-source_missing-valid,
            'mask_valid_pixel_dates': valid,
            'sensor_scene_counts': {sensor: sum(r['scene_id'].startswith(sensor+'_') for r in rows) for sensor in ('S2A', 'S2B')},
            'scene_ids': [r['scene_id'] for r in by_date]})
    epochs = []
    for epoch in (2020, 2022, 2024):
        rows = [r for r in result if r['epoch'] == epoch]
        epochs.append({'epoch': epoch, 'case_years': len(rows), 'case_date_records': len(rows)*8,
            **{name: sum(r[name] for r in rows) for name in (
                'pixel_date_denominator', 'source_missing_pixel_dates',
                'source_finite_mask_rejected_pixel_dates', 'mask_valid_pixel_dates')},
            'case_years_with_empty_source_dates': sum(bool(r['fully_source_missing_dates']) for r in rows)})
    return {'status': 'd1_saved_observation_diagnosis_complete_not_label_validation',
        'cell_date_rows_validated': 288, 'cell_year_rows': result, 'epochs': epochs,
        'source_versions_validated': 48, 'panel_references_reused': 36,
        'panel_images_reopened': False, 'panels_rerendered': False,
        'b2_reads': 0, 'b2_writes': 0, 'model_fits': 0, 'labels_changed': False,
        'independent_ground_truth_validated': False,
        'limitations': [
            'Diagnostic cases are not a probability sample; no citywide accuracy estimate.',
            'Source missing combines nonfinite and nodata and does not establish their cause.',
            'Mask residual is source-finite rejection, including existing dilation; raw SCL counts overlap missing support and must not be added to it.',
            'Existing 50x50 cell statistics do not certify 128x128 Clay patch acceptance.',
            'Physical reversal remains unresolved; no new visual interpretation is inferred from aggregate counts.']}
