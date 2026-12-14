"""Review retained D2 query evidence only; never issue network requests."""
from src.labels.dw_metadata import selected_scenes, validate_records, PROPERTIES


def review_saved(receipt, preflight, plan):
    scenes, cases = selected_scenes(preflight, plan)
    if (receipt.get('status') != 'd2_metadata_failed' or receipt.get('error_type') != 'ReadTimeout'
            or receipt.get('value_attempts') != 25 or receipt.get('gate') != 'metadata_queries'
            or receipt.get('partial_evidence_is_not_stage_completion') is not True):
        raise ValueError('Unexpected retained D2 checkpoint')
    journal = receipt['partial_queries']
    by_id = {s['product_id']: s for s in scenes}
    if len(journal) != 24 or len({j['query_id'] for j in journal}) != 24 or {j['query_id'] for j in journal} != set(by_id):
        raise ValueError('Partial checkpoint does not bind all selected scenes')
    logs = [r for r in receipt['transport_log'] if r['kind'] == 'value']
    if (len(logs) != 25 or [r.get('query_id') for r in logs[:24]] != [j['query_id'] for j in journal]
            or any(r.get('status') != 200 for r in logs[:24]) or logs[-1].get('query_id') != '2020'
            or not logs[-1].get('failed') or logs[-1].get('response_bytes') != 0):
        raise ValueError('Retained metadata does not match request accounting')
    rows = []
    for entry in journal:
        scene = by_id[entry['query_id']]
        if (entry['kind'] != 'selected' or entry['epoch'] != scene['epoch']
                or entry['cross_inventory_verified'] is not False or len(entry['records']) > 8):
            raise ValueError('Retained query scope mismatch')
        originals = entry['records']
        if any(set(r)-set(PROPERTIES)-{'sensing_token', 'sensing_time_offset_seconds'} for r in originals):
            raise ValueError('Unexpected retained metadata fields')
        checked = validate_records([{k: v for k, v in r.items() if k in PROPERTIES} for r in originals], scene['epoch'])
        if checked != originals or any(r['sensing_token'] != scene['sensing_timestamp'] for r in checked):
            raise ValueError('Retained source/time metadata mismatch')
        rows.append({'scene_id': scene['product_id'], 'epoch': scene['epoch'],
            'query_state': 'missing' if not checked else 'unique' if len(checked) == 1 else 'ambiguous',
            'candidates': checked})
    periods = []
    for year in (2020, 2022, 2024):
        selected = [r for r in rows if r['epoch'] == year]
        periods.append({'epoch': year, 'selected_scenes': len(selected),
            'query_states': {state: sum(r['query_state'] == state for r in selected)
                for state in ('unique', 'missing', 'ambiguous')},
            'algorithm_versions': sorted({str(c['dynamicworld_algorithm_version'])
                for r in selected for c in r['candidates'] if c.get('dynamicworld_algorithm_version') is not None}),
            'qa_versions': sorted({str(c['qa_algorithm_version'])
                for r in selected for c in r['candidates'] if c.get('qa_algorithm_version') is not None})})
    return {'status': 'saved_d2_selected_metadata_review_complete_seasonal_gate_open',
        'epochs': periods, 'scene_results': rows, 'cases_retained': cases,
        'completed_selected_queries': 24, 'seasonal_inventories_completed': 0,
        'failed_inventory_epoch': 2020, 'unattempted_inventory_epochs': [2022, 2024],
        'outbound_requests': 0, 'b2_reads': 0, 'pixels_requested': 0, 'model_fits': 0,
        'cross_inventory_verified': False, 'label_dip_cause_established': False,
        'limitations': [
            'Missing means no result under the exact sensing-token/time/tile query, not proof imagery is absent.',
            'No seasonal acquisition inventory or historical-raster provenance has been verified.',
            'Current metadata versions do not prove versions used in the stored seasonal products.',
            'No physical-label correctness or model improvement follows from metadata matching.']}
