"""Bounded, injectable P1 metadata transport; no credentials or client creation.

Adapted from sentinel_tile_preflight.primary_tags. This stdlib-only variant
never imports GDAL, opens a raster decoder, resolves versions or retries.
"""
import hashlib
import json
import struct
import time

MAX_BYTES = 16777216
MAX_GETS = 4096
MAX_HEADS = 48
BLOCK_BYTES = 4096
MAX_TAG_BYTES = 262144
PLAN_SHA256 = 'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'
PREFLIGHT_SHA256 = '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'


class MetadataReader:
    """One approved object's metadata stream within a shared attempt budget.

    Caller supplies a no-retry client scoped to an approved pinned source set.
    Identity/hash binding is checked before constructing this transport. Tests
    inject a fake client; constructing this class grants no execution approval.
    """
    def __init__(self, client, bucket, source, budget):
        self.client, self.bucket, self.source, self.budget = client, bucket, source, budget
        self.cache, self.head_checked, self.failed = {}, False, False
        retries = client.meta.config.retries
        if retries.get('total_max_attempts') != 1:
            raise PermissionError('Client must disable SDK retries explicitly')

    def _check(self):
        if self.failed or self.budget.get('failed'):
            raise PermissionError('Attempt stopped; no retry permitted')

    def head(self):
        self._check()
        if self.head_checked:
            return
        if self.budget['head_attempts'] >= MAX_HEADS:
            raise PermissionError('HEAD ceiling reached before request')
        self.budget['head_attempts'] += 1
        spec = self.source
        try:
            result = self.client.head_object(Bucket=self.bucket, Key=spec['key'], VersionId=spec['version_id'])
            if (result.get('VersionId') != spec['version_id'] or result.get('ContentLength') != spec['bytes']
                    or result.get('ResponseMetadata', {}).get('HTTPStatusCode') != 200):
                raise ValueError('HEAD identity mismatch')
            observed = result.get('Metadata', {}).get('sha256')
            if observed is not None and observed != spec['expected_sha256']:
                raise ValueError('HEAD hash metadata mismatch')
            self.head_checked = True
        except Exception:
            self.failed = self.budget['failed'] = True
            raise

    def _block(self, index):
        self._check()
        if index in self.cache:
            return self.cache[index]
        spec = self.source
        start, end = index*BLOCK_BYTES, min((index+1)*BLOCK_BYTES, spec['bytes'])-1
        length = end-start+1
        if length <= 0:
            raise ValueError('Metadata request outside source')
        if self.budget['reserved_bytes']+length > MAX_BYTES or self.budget['get_attempts'] >= MAX_GETS:
            raise PermissionError('Metadata ceiling reached before GET')
        self.budget['reserved_bytes'] += length
        self.budget['get_attempts'] += 1
        log = {'key': spec['key'], 'version_id': spec['version_id'],
               'start': start, 'end': end, 'reserved_bytes': length, 'completed_bytes': 0}
        self.budget['ranges'].append(log)
        response = None
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=spec['key'],
                VersionId=spec['version_id'], Range=f'bytes={start}-{end}')
            if (response.get('VersionId') != spec['version_id'] or response.get('ContentLength') != length
                    or response.get('ContentRange') != f"bytes {start}-{end}/{spec['bytes']}"
                    or response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 206):
                raise ValueError('Range response identity/status mismatch')
            body = response['Body'].read(length)
            self.budget['completed_bytes'] += len(body)
            log['completed_bytes'] = len(body)
            if len(body) != length:
                raise ValueError('Truncated metadata range')
            log['sha256'] = hashlib.sha256(body).hexdigest()
            self.cache[index] = body
            return body
        except Exception:
            self.failed = self.budget['failed'] = True
            raise
        finally:
            if response is not None:
                try:
                    response['Body'].close()
                except Exception:
                    self.failed = self.budget['failed'] = True
                    raise

    def read_at(self, offset, size):
        self._check()
        if not self.head_checked:
            raise PermissionError('Pinned HEAD validation required before ranges')
        if (type(offset) is not int or type(size) is not int or offset < 0 or size < 0
                or size > MAX_TAG_BYTES or offset+size > self.source['bytes']):
            raise ValueError('Unsafe metadata extent')
        chunks = []
        while size:
            index, inner = divmod(offset, BLOCK_BYTES)
            block = self._block(index)
            count = min(size, len(block)-inner)
            if count <= 0:
                raise ValueError('No metadata progress')
            chunks.append(block[inner:inner+count])
            offset, size = offset+count, size-count
        return b''.join(chunks)


def new_budget():
    return {'reserved_bytes': 0, 'completed_bytes': 0, 'get_attempts': 0,
            'head_attempts': 0, 'ranges': [], 'failed': False}


def primary_tags(reader):
    """Only primary TIFF directory tags, classic/BigTIFF, either byte order."""
    header = reader.read_at(0, 16)
    endian = '<' if header[:2] == b'II' else '>' if header[:2] == b'MM' else None
    if endian is None:
        raise ValueError('Invalid TIFF byte order')
    version = struct.unpack(endian+'H', header[2:4])[0]
    if version == 42:
        offset = struct.unpack(endian+'I', header[4:8])[0]
        count_size, entry_size, inline, count_fmt, entry_fmt, offset_fmt = 2, 12, 4, 'H', 'HHI', 'I'
    elif version == 43:
        if struct.unpack(endian+'HH', header[4:8]) != (8, 0):
            raise ValueError('Unsupported BigTIFF header')
        offset = struct.unpack(endian+'Q', header[8:16])[0]
        count_size, entry_size, inline, count_fmt, entry_fmt, offset_fmt = 8, 20, 8, 'Q', 'HHQ', 'Q'
    else:
        raise ValueError('Unsupported TIFF version')
    count = struct.unpack(endian+count_fmt, reader.read_at(offset, count_size))[0]
    if count < 1 or count > 1024:
        raise ValueError('IFD entry ceiling')
    entries = reader.read_at(offset+count_size, count*entry_size)
    wanted = {256, 257, 277, 284, 322, 323, 324, 325, 33550, 33922, 34735}
    kinds = {3: ('H', 2), 4: ('I', 4), 12: ('d', 8), 16: ('Q', 8)}
    result = {}
    for pos in range(count):
        entry = entries[pos*entry_size:(pos+1)*entry_size]
        tag, kind, n = struct.unpack(endian+entry_fmt, entry[:-inline])
        if tag not in wanted:
            continue
        if tag in result or kind not in kinds or n == 0:
            raise ValueError('Duplicate or unsupported TIFF tag')
        fmt, size = kinds[kind]
        if n*size > MAX_TAG_BYTES:
            raise ValueError('TIFF tag ceiling')
        raw = entry[-inline:][:n*size] if n*size <= inline else reader.read_at(
            struct.unpack(endian+offset_fmt, entry[-inline:])[0], n*size)
        result[tag] = list(struct.unpack(endian+fmt*n, raw))
    return result


def run_preflight(client, bucket, plan_body, preflight_body, *, approved=False):
    """Approved P1 only. Inputs are raw pinned receipts, never arbitrary keys.

    Returns bounded evidence, not raster data. No client credentials or network
    configuration are created here. No fit, decoder or filesystem calls.
    """
    from src.datasets.clay_range_plan import validate_sources, plan_primary_ranges
    if approved is not True:
        raise PermissionError('Explicit P1 metadata-only approval required')
    if bucket != 'satilliate-images':
        raise PermissionError('Wrong P1 bucket')
    if (hashlib.sha256(plan_body).hexdigest() != PLAN_SHA256
            or hashlib.sha256(preflight_body).hexdigest() != PREFLIGHT_SHA256):
        raise ValueError('Pinned reference receipt hash mismatch')
    plan, prior = json.loads(plan_body), json.loads(preflight_body)
    sources = prior['scene_sources']
    validate_sources(sources)
    cells = plan['selection']['selected']
    if len(cells) != 12 or len({c['grid_id'] for c in cells}) != 12:
        raise ValueError('Exactly 12 unique pinned cases required')
    if prior['parent_plan_sha256'] != PLAN_SHA256:
        raise ValueError('Preflight/plan parent mismatch')
    identities = {item['key']: item for item in sources}
    counters = {'heads': 0, 'gets': 0, 'bytes': 0}
    def guard(model, params, **kwargs):
        item = identities.get(params.get('Key'))
        if (model.name not in ('HeadObject', 'GetObject') or item is None
                or params.get('Bucket') != bucket or params.get('VersionId') != item['version_id']):
            raise PermissionError('Operation outside exact P1 scope')
        if model.name == 'HeadObject':
            if counters['heads'] >= MAX_HEADS:
                raise PermissionError('HEAD attempt ceiling')
            counters['heads'] += 1
        else:
            import re
            match = re.fullmatch(r'bytes=(\d+)-(\d+)', params.get('Range', ''))
            if not match:
                raise PermissionError('Unbounded or malformed metadata GET')
            start, end = map(int, match.groups())
            length = end-start+1
            if (start % BLOCK_BYTES or end != min(start+BLOCK_BYTES, item['bytes'])-1
                    or length <= 0 or counters['gets'] >= MAX_GETS
                    or counters['bytes']+length > MAX_BYTES):
                raise PermissionError('Range outside bounded P1 scope')
            counters['gets'] += 1
            counters['bytes'] += length
    events = client.meta.events
    hook = 'before-parameter-build.s3'
    identifier = 'clay-p1-metadata-only-guard'
    budget = new_budget()
    result = {'status': 'p1_metadata_failed', 'gate': 'register_guard',
              'b2_writes': 0, 'model_fits': 0, 'pixels_decoded': 0, 'weight_bytes': 0,
              'source_lock': {'bucket': bucket, 'sources': sources, 'cells': cells,
                  'plan_sha256': PLAN_SHA256, 'preflight_sha256': PREFLIGHT_SHA256},
              'range_plan': [], 'complete_decoder_budget': False, 'c2_execution_authorized': False}
    started = time.monotonic()
    events.register(hook, guard, unique_id=identifier)
    try:
        for source in sources:
            result['gate'] = 'metadata_head_and_primary_directory'
            reader = MetadataReader(client, bucket, source, budget)
            reader.head()
            tags = primary_tags(reader)
            result['gate'] = 'primary_tile_plan'
            result['range_plan'].append(plan_primary_ranges(tags, cells, source))
        if (counters['heads'] != budget['head_attempts'] or counters['gets'] != budget['get_attempts']
                or counters['bytes'] != budget['reserved_bytes']):
            raise ValueError('Guard/transport accounting mismatch')
        result.update(status='p1_metadata_complete_primary_ranges_only', gate='completed')
    except Exception as exc:
        result.update(error_type=type(exc).__name__,
                      error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    finally:
        events.unregister(hook, unique_id=identifier)
    result.update(transport=budget, guarded_attempts=counters,
                  elapsed_seconds=time.monotonic()-started)
    if len(json.dumps(result, allow_nan=False).encode()) > 16777216:
        # Preserve accounting, not a too-large partial range plan.
        result.update(status='p1_metadata_failed', gate='output_cap', range_plan=[])
    return result
