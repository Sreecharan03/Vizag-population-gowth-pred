"""Review saved P1 metadata only. No acquisition, raster decoding or inference."""
import math


def summarize_ranges(lock, plans, receipt, prior):
    if receipt['status'] != 'p1_metadata_complete_primary_ranges_only' or receipt['gate'] != 'completed':
        raise ValueError('Complete P1 receipt required')
    sources = {s['key']: s for s in lock['sources']}
    old = {s['key']: s for s in prior['rasters']}
    cells = {c['grid_id'] for c in lock['cells']}
    if len(sources) != 48 or len(plans) != 48 or len(cells) != 12 or {p['key'] for p in plans} != set(sources):
        raise ValueError('P1 source/case membership mismatch')
    metadata = {key: [] for key in sources}
    for log in receipt['transport']['ranges']:
        if log['key'] not in sources or log['version_id'] != sources[log['key']]['version_id']:
            raise ValueError('Metadata interval outside pinned source')
        if log['completed_bytes'] != log['reserved_bytes'] or log['end']-log['start']+1 != log['completed_bytes']:
            raise ValueError('Incomplete metadata interval')
        metadata[log['key']].append((log['start'], log['end']))
    records = []
    for plan in plans:
        spec, historical = sources[plan['key']], old[plan['key']]
        if plan['version_id'] != spec['version_id'] or historical['version_id'] != spec['version_id']:
            raise ValueError('Source version drift')
        if (plan['execution_authorized'] is not False or plan['complete_decoder_budget'] is not False
                or plan['whole_raster_hash_reverified'] is not False):
            raise ValueError('Primary plan cannot authorize extraction')
        windows = plan['windows']
        if len(windows) != 12 or {w['grid_id'] for w in windows} != cells:
            raise ValueError('Missing/duplicate planned case')
        a, b, x0, d, e, y0 = historical['transform'][:6]
        if (a, b, d, e) != (10, 0, 0, -10):
            raise ValueError('Historical transform mismatch')
        for window in windows:
            east, north = [int(part[1:]) for part in window['grid_id'].split('_')[1:]]
            col, row = (east*500+250-660-x0)/10, (y0-north*500-250-660)/10
            if not col.is_integer() or not row.is_integer() or window['source_window'] != [int(col), int(row), 132, 132]:
                raise ValueError('New window/historical georeference mismatch')
        ranges = plan['tile_ranges']
        blocksize = plan['block_bytes']
        if blocksize != 262144:
            raise ValueError('Unexpected candidate cache block size')
        blocks = set()
        previous = -1
        for start, end in ranges:
            if start < 0 or end < start or end >= spec['bytes'] or start <= previous:
                raise ValueError('Invalid or overlapping compressed intervals')
            previous = end
            blocks.update(range(start//blocksize, end//blocksize+1))
        if sorted(blocks) != plan['block_indices'] or sum(b-a+1 for a, b in ranges) != plan['compressed_bytes']:
            raise ValueError('Primary range accounting mismatch')
        primary_bytes = sum(min(blocksize, spec['bytes']-i*blocksize) for i in blocks)
        if primary_bytes != plan['aligned_bytes'] or len(blocks) != plan['range_requests']:
            raise ValueError('Primary block accounting mismatch')
        for start, end in metadata[plan['key']]:
            blocks.update(range(start//blocksize, end//blocksize+1))
        records.append({'key': spec['key'], 'version_id': spec['version_id'],
            'epoch': spec['epoch'], 'scene_id': spec['scene_id'], 'role': spec['role'],
            'primary_compressed_bytes': plan['compressed_bytes'],
            'candidate_range_gets': len(blocks),
            'candidate_payload_bytes': sum(min(blocksize, spec['bytes']-i*blocksize) for i in blocks),
            'allowed_block_indices': sorted(blocks),
            'outside_source_windows': sum(w['outside_source_pixels'] > 0 for w in windows),
            'sparse_tiles': len(plan['sparse_tile_indices'])})
    scenes = {(r['epoch'], r['scene_id']) for r in records}
    if len(scenes) != 24:
        raise ValueError('Expected 24 paired scenes')
    first = min(scenes, key=lambda item: (item[0], item[1].split('_')[2], item[1]))
    probe = [r for r in records if (r['epoch'], r['scene_id']) == first]
    if {r['role'] for r in probe} != {'reflectance', 'scl'}:
        raise ValueError('Missing first-scene source pair')
    return {'status': 'saved_p1_range_review_complete_no_pixel_execution', 'sources': records,
        'physical_cell_date_records': len(scenes)*len(cells), 'raster_windows': len(plans)*len(cells),
        'cell_years': 3*len(cells),
        'full_candidate_payload_bytes': sum(r['candidate_payload_bytes'] for r in records),
        'full_candidate_range_gets': sum(r['candidate_range_gets'] for r in records),
        'primary_compressed_bytes': sum(r['primary_compressed_bytes'] for r in records),
        'first_scene_probe': {'epoch': first[0], 'scene_id': first[1], 'source_keys': [r['key'] for r in probe],
            'physical_cell_date_records': len(cells), 'raster_windows': 2*len(cells),
            'candidate_payload_bytes': sum(r['candidate_payload_bytes'] for r in probe),
            'candidate_range_gets': sum(r['candidate_range_gets'] for r in probe), 'heads': 2},
        'decoder_request_coverage_proven': False, 'pixel_execution_approved': False,
        'b2_reads': 0, 'b2_writes': 0, 'weight_bytes': 0, 'model_fits': 0,
        'limitation': 'Candidate envelope includes primary tiles and observed metadata only; unknown decoder requests must fail closed. No pixel or weight acquisition approved.'}
