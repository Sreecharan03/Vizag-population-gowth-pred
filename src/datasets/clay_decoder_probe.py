"""C2a: exact-range decoding diagnostics only; no masks, embeddings or fitting."""
import hashlib
import io
import json
import time

from src.datasets.transport_diagnostics import utc_now, attempt_diagnostics, assert_no_sdk_retry

MAX_BYTES = 93955576
MAX_GETS = 359
MAX_HEADS = 2
BLOCK_BYTES = 262144
BANDS = ('B02', 'B03', 'B04', 'B08', 'B11', 'B12')


class DecoderStore:
    maximum_bytes = MAX_BYTES
    maximum_gets = MAX_GETS
    maximum_heads = MAX_HEADS
    def __init__(self, client, scope, observer=None):
        if client.meta.config.retries.get('total_max_attempts') != 1:
            raise PermissionError('SDK retries must be disabled')
        self.client, self.scope = client, scope
        self.specs = {s['key']: s for s in scope['sources']}
        self.allowed = {s['key']: set(s['allowed_block_indices']) for s in scope['sources']}
        self.cache, self.logs, self.heads = {}, [], set()
        self.reserved_bytes = self.completed_bytes = self.get_attempts = self.head_attempts = 0
        self.failed, self.pending, self.rejection = False, None, None
        self.observer = observer
        self.first_error = None
        self.last_diagnostics = None
        self.head_diagnostics = []

    def capture_error(self, exc, stage, status=None):
        if self.first_error is not None: return
        # Retain useful classification, never raw URLs, messages or credentials.
        response = getattr(exc, 'response', {})
        code = response.get('Error', {}).get('Code') if isinstance(response, dict) else None
        import re
        self.first_error = dict(error_type=type(exc).__name__,stage=stage,
            message_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        if isinstance(code,str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',code):
            self.first_error['service_error_code'] = code
        if status is None and isinstance(response,dict): status = response.get('ResponseMetadata',{}).get('HTTPStatusCode')
        if type(status) is int and 100 <= status <= 599: self.first_error['http_status'] = status
        if self.last_diagnostics is not None: self.first_error['diagnostics'] = dict(self.last_diagnostics)

    def observe(self, stage):
        if self.observer is not None:
            self.observer({'stage': stage, 'reserved_bytes': self.reserved_bytes,
                'completed_bytes': self.completed_bytes, 'range_get_attempts': self.get_attempts,
                'head_attempts': self.head_attempts, 'unexpected_request': self.rejection,
                'first_transport_error': self.first_error})

    def check(self):
        if self.failed:
            raise PermissionError('Decoder transport stopped; no retry permitted')

    def guard(self, model, params, **kwargs):
        if self.pending is None or model.name != self.pending[0] or any(
                params.get(key) != value for key, value in self.pending[1].items()):
            self.failed = True
            raise PermissionError('SDK operation outside pending exact decoder request')

    def request(self, operation, params):
        self.check()
        self.pending = (operation, params)
        started, clock = utc_now(), time.monotonic()
        self.last_diagnostics = None
        try:
            method = self.client.head_object if operation == 'HeadObject' else self.client.get_object
            result = method(**params)
            self.last_diagnostics = attempt_diagnostics(result, started, clock)
            assert_no_sdk_retry(self.last_diagnostics)
            return result
        except Exception as exc:
            if self.last_diagnostics is None:
                self.last_diagnostics = attempt_diagnostics(exc, started, clock)
            self.capture_error(exc, operation)
            self.failed = True
            raise
        finally:
            self.pending = None

    def head(self, key):
        self.check()
        if key in self.heads:
            return
        if key not in self.specs or self.head_attempts >= self.maximum_heads:
            self.failed = True
            raise PermissionError('Unapproved source or HEAD ceiling')
        spec = self.specs[key]
        self.head_attempts += 1
        self.observe('head_reserved')
        self.last_diagnostics = None
        try:
            result = self.request('HeadObject', {'Bucket': self.scope['bucket'], 'Key': key, 'VersionId': spec['version_id']})
            self.head_diagnostics.append(dict(key=key, **self.last_diagnostics))
            if (result.get('VersionId') != spec['version_id'] or result.get('ContentLength') != spec['bytes']
                    or result.get('ResponseMetadata', {}).get('HTTPStatusCode') != 200):
                raise ValueError('Pinned decoder HEAD identity mismatch')
            observed = result.get('Metadata', {}).get('sha256')
            if observed is not None and observed != spec['expected_sha256']:
                raise ValueError('Decoder HEAD hash metadata mismatch')
            self.heads.add(key)
        except Exception as exc:
            self.capture_error(exc, 'head_validation')
            self.failed = True
            self.observe('transport_failed')
            raise

    def block(self, key, index):
        self.check()
        if key not in self.heads or index not in self.allowed.get(key, set()):
            self.failed = True
            self.rejection = {'key': key, 'block_index': index, 'reason': 'unapproved_block_or_unvalidated_source'}
            self.observe('block_rejected')
            raise PermissionError('Unexpected decoder block; stopped before GET')
        token = (key, index)
        if token in self.cache:
            return self.cache[token]
        spec = self.specs[key]
        start, end = index*BLOCK_BYTES, min((index+1)*BLOCK_BYTES, spec['bytes'])-1
        length = end-start+1
        if length <= 0 or self.reserved_bytes+length > self.maximum_bytes or self.get_attempts >= self.maximum_gets:
            self.failed = True
            raise PermissionError('Decoder byte/request cap reached before GET')
        self.reserved_bytes += length
        self.get_attempts += 1
        log = {'key': key, 'version_id': spec['version_id'], 'start': start, 'end': end,
               'reserved_bytes': length, 'completed_bytes': 0}
        self.logs.append(log)
        self.observe('range_reserved')
        response = None
        self.last_diagnostics = None
        try:
            response = self.request('GetObject', {'Bucket': self.scope['bucket'], 'Key': key,
                'VersionId': spec['version_id'], 'Range': f'bytes={start}-{end}'})
            log.update(self.last_diagnostics)
            log['http_status'] = response.get('ResponseMetadata', {}).get('HTTPStatusCode')
            if (response.get('VersionId') != spec['version_id'] or response.get('ContentLength') != length
                    or response.get('ContentRange') != f"bytes {start}-{end}/{spec['bytes']}"
                    or response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 206):
                raise ValueError('Decoder range response mismatch')
            body = response['Body'].read(length)
            log['completed_bytes'] = len(body)
            self.completed_bytes += len(body)
            self.observe('range_completed')
            if len(body) != length:
                raise ValueError('Truncated decoder block')
            log['sha256'] = hashlib.sha256(body).hexdigest()
            self.cache[token] = body
            return body
        except Exception as exc:
            if self.last_diagnostics is not None: log.update(self.last_diagnostics)
            self.capture_error(exc, 'range_response_or_body', log.get('http_status'))
            self.failed = True
            self.observe('transport_failed')
            raise
        finally:
            if response is not None:
                try:
                    response['Body'].close()
                except Exception as exc:
                    self.capture_error(exc, 'response_close')
                    self.failed = True
                    raise

    def opener(self, key, mode='rb'):
        if key not in self.specs or mode not in ('r', 'rb'):
            # GDAL may probe absent sidecars. No opener exists for those paths.
            raise FileNotFoundError('Only exact pinned TIFF paths are available')
        return NativeDecoderFile(self, key)


class DecoderFile(io.RawIOBase):
    def __init__(self, store, key):
        super().__init__()
        self.store, self.key, self.position = store, key, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.position
    def seek(self, offset, whence=0):
        if self.closed or whence not in (0, 1, 2): raise ValueError('Invalid decoder seek')
        position = offset+(0 if whence == 0 else self.position if whence == 1 else self.store.specs[self.key]['bytes'])
        if position < 0: raise ValueError('Negative decoder seek')
        self.position = position
        return position
    def read(self, size=-1):
        self.store.check()
        if self.closed or size is None or size < 0:
            raise PermissionError('Closed/unbounded decoder read forbidden')
        remaining = min(size, max(0, self.store.specs[self.key]['bytes']-self.position))
        chunks = []
        while remaining:
            index, inner = divmod(self.position, BLOCK_BYTES)
            block = self.store.block(self.key, index)
            n = min(remaining, len(block)-inner)
            if n <= 0: raise ValueError('Decoder stream made no progress')
            chunks.append(block[inner:inner+n]); self.position += n; remaining -= n
        return b''.join(chunks)
    def readinto(self, buffer):
        body = self.read(len(buffer)); buffer[:len(body)] = body; return len(body)


class NativeDecoderFile(DecoderFile):
    """Never propagate Python errors through GDAL's C read/seek callbacks.

    Rasterio1.5.0 pyopener_read calls file.read without a try/except. Return
    zero bytes on failure, never fabricated pixels; the sticky transport failure
    is checked after EVERY native open/read and prevents any success result.
    Direct DecoderStore.block calls continue to raise on denied requests.
    """
    def read(self, size=-1):
        try:
            return super().read(size)
        except Exception as exc:
            self.store.capture_error(exc, 'native_read')
            self.store.failed = True
            return b''

    def seek(self, offset, whence=0):
        try:
            return super().seek(offset, whence)
        except Exception as exc:
            self.store.capture_error(exc, 'native_seek')
            self.store.failed = True
            return self.position


def approved_scope(lock, plans, review, prior):
    probe = review['first_scene_probe']
    if (review['status'] != 'saved_p1_range_review_complete_no_pixel_execution'
            or probe['candidate_payload_bytes'] != MAX_BYTES or probe['candidate_range_gets'] != MAX_GETS
            or probe['heads'] != MAX_HEADS or probe['epoch'] != 2020):
        raise ValueError('Decoder scope differs from approved measured pair')
    identities = {s['key']: s for s in lock['sources']}
    windows = {s['key']: s['windows'] for s in plans}
    ranges = {s['key']: s for s in review['sources']}
    metadata = {s['key']: s for s in prior['rasters']}
    sources = []
    for key in probe['source_keys']:
        spec = identities[key]
        if spec['scene_id'] != probe['scene_id'] or spec['version_id'] != ranges[key]['version_id'] or spec['version_id'] != metadata[key]['version_id']:
            raise ValueError('Pinned decoder source mismatch')
        sources.append({**spec, 'allowed_block_indices': ranges[key]['allowed_block_indices'],
                        'windows': windows[key], 'historical': metadata[key]})
    if len(sources) != 2 or {s['role'] for s in sources} != {'reflectance', 'scl'} or len(lock['cells']) != 12:
        raise ValueError('Expected paired source and 12 fixed cases')
    return {'bucket': 'satilliate-images', 'scene_id': probe['scene_id'], 'sources': sources}


def execute_decoder(client, scope, *, approved=False, observer=None):
    if approved is not True:
        raise PermissionError('Separate exact C2a decoder-only approval required')
    import numpy as np
    import rasterio
    from rasterio.windows import Window
    store = DecoderStore(client, scope, observer=observer)
    result = {'status': 'c2a_decoder_failed', 'gate': 'register_guard', 'diagnostics': [],
              'headers': [], 'b2_writes': 0, 'model_fits': 0, 'weight_bytes': 0,
              'final_mask_acceptance_assessed': False, 'embeddings_generated': 0}
    events, hook, identifier = client.meta.events, 'before-parameter-build.s3', 'clay-c2a-exact-decoder-guard'
    events.register(hook, store.guard, unique_id=identifier)
    started = time.monotonic()
    try:
        reference = None
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_PAM_ENABLED=False,
                          GDAL_HTTP_MAX_RETRY=0, VSI_CACHE=False):
            for spec in scope['sources']:
                result['gate'] = 'head_and_open'
                key, role = spec['key'], spec['role']
                store.head(key)
                with rasterio.open(key, opener=store.opener) as src:
                    store.check()
                    old = spec['historical']
                    signature = (src.crs.to_epsg(), tuple(src.transform), src.width, src.height)
                    if signature != (32644, tuple(old['transform']), old['width'], old['height']):
                        raise ValueError('Decoder georeference differs from pinned metadata')
                    if reference is not None and signature != reference:
                        raise ValueError('Reflectance/SCL grids differ')
                    reference = signature
                    count, dtype, nodata, names = (6, 'float32', -9999, BANDS) if role == 'reflectance' else (1, 'uint8', 0, ('SCL',))
                    if (src.count != count or src.dtypes != (dtype,)*count or src.nodata != nodata
                            or src.descriptions != names or src.tags().get('scene_id') != scope['scene_id']
                            or src.tags().get('contract_version') != '3.3.2'):
                        raise ValueError('Decoder band/type/nodata/provenance mismatch')
                    result['headers'].append({'key': key, 'width': src.width, 'height': src.height,
                        'transform': list(src.transform), 'crs': 32644, 'bands': list(names), 'dtype': dtype, 'nodata': nodata})
                    result['gate'] = 'decode_windows'
                    for window in spec['windows']:
                        col, row, width, height = window['source_window']
                        if (width, height) != (132, 132): raise ValueError('Wrong approved halo dimensions')
                        left, top, right, bottom = max(0, col), max(0, row), min(src.width, col+132), min(src.height, row+132)
                        array = np.full((count, 132, 132), nodata, dtype=dtype)
                        if right > left and bottom > top:
                            data = src.read(window=Window(left, top, right-left, bottom-top), masked=False)
                            store.check()
                            if data.shape != (count, bottom-top, right-left): raise ValueError('Decoded window shape mismatch')
                            array[:, top-row:bottom-row, left-col:right-col] = data
                        if role == 'scl' and not np.isin(array, range(12)).all():
                            raise ValueError('Unknown decoded SCL class')
                        diagnostic = {'key': key, 'grid_id': window['grid_id'], 'role': role,
                            'shape': list(array.shape), 'dtype': str(array.dtype),
                            'sha256_decoded_array': hashlib.sha256(array.tobytes(order='C')).hexdigest(),
                            'outside_source_pixels': window['outside_source_pixels'],
                            'nonfinite_values': int((~np.isfinite(array)).sum()),
                            'nodata_values': int((array == nodata).sum())}
                        if diagnostic['nonfinite_values']:
                            raise ValueError('Nonfinite decoded source values')
                        if role == 'scl':
                            diagnostic['scl_counts'] = {str(i): int((array == i).sum()) for i in range(12)}
                        result['diagnostics'].append(diagnostic)
                store.cache.clear()
        if len(result['diagnostics']) != 24 or len({(d['key'], d['grid_id']) for d in result['diagnostics']}) != 24:
            raise ValueError('Expected 24 unique decoded raster windows')
        store.check()
        result.update(status='c2a_decoder_probe_passed_mask_and_embedding_gates_pending', gate='completed')
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    finally:
        events.unregister(hook, unique_id=identifier)
    result.update(elapsed_seconds=time.monotonic()-started, range_receipts=store.logs,
        reserved_bytes=store.reserved_bytes, completed_bytes=store.completed_bytes,
        range_get_attempts=store.get_attempts, head_attempts=store.head_attempts,
        unexpected_request=store.rejection, transport_failed=store.failed)
    if len(json.dumps(result, allow_nan=False).encode()) > 1900000:
        raise ValueError('Decoder receipt exceeds safe output envelope')
    return result
