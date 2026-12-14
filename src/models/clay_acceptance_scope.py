"""Immutable A1 acquisition scope and C2a parity gates; no IO or execution.

The engineering scope deliberately excludes label values from saved case records.
This module does not authorize a transfer: the live controller must additionally
bind an approved scope, passing same-code tests and an unused reservation.
"""
import copy
import hashlib
import json
from datetime import datetime, timezone

from src.datasets.clay_decoder_probe import BLOCK_BYTES, DecoderStore
from src.models.clay_adapter import patch_window, validate_acquisition

MAX_BYTES, MAX_GETS, MAX_HEADS = 750157348, 2864, 16
BUCKET = 'satilliate-images'


def unique(records, field):
    result = {}
    for record in records:
        key = record[field]
        if key in result:
            raise ValueError('Duplicate scope identity: '+field)
        result[key] = record
    return result


def scope_sha256(scope):
    return hashlib.sha256(json.dumps(scope, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def build_scope(lock, plans, review, prior):
    """Join hash-verified saved inputs into the one approved 2020 scope.

    Callers must check input byte hashes before JSON parsing. This function also
    independently checks the joined versions, geometry and range accounting.
    """
    if (lock['bucket'] != BUCKET or
            review['status'] != 'saved_p1_range_review_complete_no_pixel_execution'):
        raise ValueError('Unexpected saved scope lineage')
    identities = unique(lock['sources'], 'key')
    ranges = unique(review['sources'], 'key')
    windows = unique(plans, 'key')
    historical = unique(prior['rasters'], 'key')
    cells = list(unique(lock['cells'], 'grid_id'))
    if (len(cells) != 12 or len(identities) != 48 or len(ranges) != 48 or
            len(windows) != 48 or set(identities) != set(ranges) or
            set(identities) != set(windows)):
        raise ValueError('Fixed engineering population/source membership changed')
    selected = [s for s in lock['sources'] if s['epoch'] == 2020]
    if len(selected) != MAX_HEADS:
        raise ValueError('A1 requires exactly 16 sources from 2020')
    sources, scene_roles, dates = [], {}, {}
    for spec in selected:
        key, role, scene = spec['key'], spec['role'], spec['scene_id']
        envelope, plan, old = ranges[key], windows[key], historical[key]
        if role not in ('reflectance', 'scl') or not key.endswith('_'+role+'.tif'):
            raise ValueError('Unexpected source role/path')
        if '/2020/'+scene+'_' not in key or scene.split('_')[2] != spec['acquisition']:
            raise ValueError('Source acquisition/path mismatch')
        acquired = datetime.strptime(spec['acquisition'], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        validate_acquisition(acquired.isoformat(), 2020)
        dates[scene] = acquired.isoformat()
        roles = scene_roles.setdefault(scene, set())
        if role in roles:
            raise ValueError('Duplicate scene role')
        roles.add(role)
        if not spec['version_id'] or any(r['version_id'] != spec['version_id'] for r in (envelope, plan, old)):
            raise ValueError('Pinned VersionId drift')
        if any(envelope[k] != spec[k] for k in ('epoch', 'scene_id', 'role')):
            raise ValueError('Range envelope source mismatch')
        size = spec['bytes']
        if type(size) is not int or size <= 0:
            raise ValueError('Invalid object size')
        digest = spec['expected_sha256']
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Invalid manifest payload hash pin')
        blocks = envelope['allowed_block_indices']
        if (not blocks or any(type(i) is not int or i < 0 or i*BLOCK_BYTES >= size for i in blocks)
                or blocks != sorted(set(blocks))):
            raise ValueError('Invalid or duplicate allowed block')
        byte_count = sum(min(BLOCK_BYTES, size-i*BLOCK_BYTES) for i in blocks)
        if byte_count != envelope['candidate_payload_bytes'] or len(blocks) != envelope['candidate_range_gets']:
            raise ValueError('Per-object envelope accounting mismatch')
        planned = unique(plan['windows'], 'grid_id')
        if set(planned) != set(cells):
            raise ValueError('Missing/duplicate cell window')
        for grid_id, window in planned.items():
            expected = patch_window(grid_id, old['transform'])
            if window['source_window'] != [expected['col_off'], expected['row_off'], 132, 132]:
                raise ValueError('Source window differs from cell-centred 132px geometry')
        # Explicit allowlist: never pass endpoint labels/group selections to encoder.
        sources.append(dict(key=key, role=role, scene_id=scene, epoch=2020,
            acquisition=spec['acquisition'], acquired_at=acquired.isoformat(), bytes=size,
            version_id=spec['version_id'], expected_sha256=digest,
            allowed_block_indices=list(blocks), windows=copy.deepcopy(plan['windows']),
            historical={k: copy.deepcopy(old[k]) for k in ('transform', 'width', 'height')}))
    if (len(scene_roles) != 8 or any(roles != {'reflectance', 'scl'} for roles in scene_roles.values())
            or len({stamp[:10] for stamp in dates.values()}) != 8):
        raise ValueError('Eight uniquely dated paired scenes required')
    sources.sort(key=lambda s: (s['acquisition'], s['scene_id'], s['role']))
    if (sum(len(s['allowed_block_indices']) for s in sources) != MAX_GETS or
            sum(sum(min(BLOCK_BYTES, s['bytes']-i*BLOCK_BYTES) for i in s['allowed_block_indices'])
                for s in sources) != MAX_BYTES):
        raise ValueError('Approved A1 total transfer scope changed')
    probe = review['first_scene_probe']
    if (sources[0]['scene_id'] != probe['scene_id'] or probe['epoch'] != 2020
            or set(probe['source_keys']) != {s['key'] for s in sources[:2]}):
        raise ValueError('C2a first-scene lineage mismatch')
    return dict(contract='clay-acceptance-1.0.0', epoch=2020, bucket=BUCKET,
        cells=cells, sources=sources, maximum_bytes=MAX_BYTES, maximum_gets=MAX_GETS,
        maximum_heads=MAX_HEADS, cell_dates=96, b2_writes=0, model_fits=0,
        full_object_hash_reverified=False)


class AcceptanceStore(DecoderStore):
    """Same guarded reader as C2a, with the independently measured A1 ceilings."""
    maximum_bytes, maximum_gets, maximum_heads = MAX_BYTES, MAX_GETS, MAX_HEADS

    def __init__(self, client, scope, *, expected_scope_sha256, observer=None):
        if scope_sha256(scope) != expected_scope_sha256:
            raise PermissionError('Frozen A1 scope hash mismatch')
        if (scope.get('contract') != 'clay-acceptance-1.0.0' or scope.get('epoch') != 2020
                or len(scope.get('sources', [])) != MAX_HEADS
                or any(s['epoch'] != 2020 for s in scope['sources'])
                or (scope.get('maximum_bytes'), scope.get('maximum_gets'), scope.get('maximum_heads'))
                   != (MAX_BYTES, MAX_GETS, MAX_HEADS)):
            raise PermissionError('Reader requires the frozen approved A1 scope')
        super().__init__(client, scope, observer=observer)


def check_c2a_parity(ranges, decoded, reference):
    """Exact G3 block/window hashes, before progressing past the first pair.

    Ignore timing and request IDs; require all payload bytes and identities.
    Incomplete, duplicated or additional records never count as parity.
    """
    if reference['status'] != 'c2a_decoder_probe_passed_mask_and_embedding_gates_pending':
        raise ValueError('Passing pinned C2a receipt required')
    def blocks(records):
        values = {}
        for row in records:
            identity = tuple(row[k] for k in ('key', 'version_id', 'start', 'end'))
            if identity in values or row['completed_bytes'] != row['reserved_bytes']:
                raise ValueError('Duplicate or incomplete parity block')
            values[identity] = (row['sha256'], row['completed_bytes'])
        return values
    def patches(records):
        values = {}
        for row in records:
            identity = (row['key'], row['grid_id'])
            if identity in values:
                raise ValueError('Duplicate parity window')
            values[identity] = tuple(json.dumps(row[k], sort_keys=True) for k in
                ('role', 'shape', 'dtype', 'sha256_decoded_array', 'outside_source_pixels', 'nonfinite_values'))
        return values
    expected_blocks = blocks(reference['range_receipts'])
    expected_patches = patches(reference['diagnostics'])
    if len(expected_blocks) != 359 or len(expected_patches) != 24:
        raise ValueError('Incomplete C2a reference')
    if blocks(ranges) != expected_blocks or patches(decoded) != expected_patches:
        raise ValueError('C2a byte/window parity failed')
    return dict(passed=True, exact_block_hashes=359, exact_decoded_window_hashes=24)
