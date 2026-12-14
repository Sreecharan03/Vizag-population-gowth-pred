"""Offline review of pinned successful inventories and old narrow-query evidence."""
from src.labels.dw_metadata import PROPERTIES, validate_records
from src.labels.dw_monthly_metadata import reconcile_inventory
from src.labels.dw_saved_metadata import review_saved


def review_inventory(data):
    receipt, lock = data['receipt.json'], data['source-lock.json']
    if (receipt.get('status') != 'd2_metadata_collected_pixel_gate_closed'
            or receipt.get('value_attempts') != 9 or receipt.get('gate') != 'complete'):
        raise ValueError('Inventory receipt is incomplete')
    if any(receipt.get(k) != 0 for k in ('b2_reads', 'b2_writes', 'pixels_requested',
            'weights_downloaded', 'model_fits', 'exports_started')) or receipt.get('labels_changed') is not False:
        raise ValueError('Inventory execution exceeded metadata scope')
    logs = [r for r in receipt['transport_log'] if r['kind'] == 'value']
    expected = [f'{year}-{month:02d}' for year in (2020, 2022, 2024) for month in (1, 2, 3)]
    if ([r['query_id'] for r in logs] != expected or set(lock['query_hashes']) != set(expected)
            or any(r.get('status') != 200 or r.get('failed') or r['response_bytes'] > 262144 for r in logs)):
        raise ValueError('Inventory query accounting mismatch')
    saved = data['selected-receipt.json']
    old_review = review_saved(saved, data['preflight.json'], data['plan.json'])
    merged = {}
    for season in data['seasonal-acquisitions.json']:
        year = season['epoch']
        if year in merged or year not in (2020, 2022, 2024):
            raise ValueError('Seasonal epoch population mismatch')
        raw = [{k: v for k, v in r.items() if k in PROPERTIES} for r in season['assets']]
        if not raw or len(raw) > 128: raise ValueError('Seasonal row budget mismatch')
        if validate_records(raw, year, time_policy='catalog_window_v1') != season['assets']:
            raise ValueError('Normalized catalog metadata differs from saved evidence')
        merged[year] = raw
    if set(merged) != {2020, 2022, 2024}: raise ValueError('Missing seasonal inventory')
    scenes = lock['selected_scenes']
    selected, seasons, summary = reconcile_inventory(scenes, merged, saved)
    if (selected != data['selected-date-matches.json'] or seasons != data['seasonal-acquisitions.json']
            or summary != receipt['summary']):
        raise ValueError('Inventory outputs do not reproduce from pinned evidence')
    old_by_id = {entry['query_id']: entry['records'] for entry in saved['partial_queries']}
    details = []
    for item in selected:
        scene, candidates = item['scene'], item['candidates']
        # Reproduce the old query EXACTLY: lower inclusive / upper exclusive.
        old_raw = [{k: v for k, v in row.items() if k in PROPERTIES} for row in candidates
            if scene['sensing_time_ms'] <= row['system:time_start'] < scene['sensing_time_ms']+900000]
        reproduced = validate_records(old_raw, scene['epoch'])
        if reproduced != old_by_id[scene['product_id']]:
            raise ValueError('Old narrow-query results are not explained by inventory/time predicate')
        details.append(dict(scene_id=scene['product_id'], epoch=scene['epoch'],
            previous_query_candidates=len(reproduced), catalog_token_candidates=len(candidates),
            excluded_by_old_time_filter=len(candidates)-len(reproduced),
            offsets_seconds=[r['sensing_time_offset_seconds'] for r in candidates],
            canonical_identity_verified=False))
    return dict(status='saved_catalog_inventory_review_complete_identity_gate_closed',
        selected_scenes=len(details), catalog_assets=sum(len(v) for v in merged.values()),
        previous_query_metadata_reproduced=True,
        previously_missing_selected_queries=sum(d['previous_query_candidates'] == 0 for d in details),
        missing_queries_with_candidate_excluded_by_time_filter=sum(
            d['previous_query_candidates'] == 0 and d['excluded_by_old_time_filter'] > 0 for d in details),
        excluded_candidate_count=sum(d['excluded_by_old_time_filter'] for d in details),
        epochs=summary['epochs'], previous_epochs=old_review['epochs'], scene_details=details,
        canonical_identity_verified=False, historical_provenance_verified=False,
        label_dip_cause_established=False, training_authorized=False,
        b2_reads=0, b2_writes=0, pixels_requested=0, model_fits=0)
