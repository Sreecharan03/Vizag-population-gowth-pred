import hashlib
import io
from types import SimpleNamespace
import numpy as np
import pytest
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from src.datasets.clay_decoder_probe import DecoderStore, DecoderFile, execute_decoder, MAX_BYTES, MAX_GETS, BLOCK_BYTES, BANDS


class Events:
    active = None
    def register(self, hook, callback, unique_id): self.active = callback
    def unregister(self, hook, unique_id): self.active = None


class Client:
    def __init__(self, payloads):
        self.payloads, self.calls, self.bodies = payloads, [], []
        self.meta = SimpleNamespace(config=SimpleNamespace(retries={'total_max_attempts': 1}), events=Events())
        self.fault = None
    def emit(self, name, params):
        if self.meta.events.active: self.meta.events.active(SimpleNamespace(name=name), params)
        self.calls.append((name, params))
    def head_object(self, **params):
        self.emit('HeadObject', params)
        body = self.payloads[params['Key']]
        return {'ContentLength': len(body), 'VersionId': 'v1', 'Metadata': {'sha256': hashlib.sha256(body).hexdigest()},
                'ResponseMetadata': {'HTTPStatusCode': 200}}
    def get_object(self, **params):
        self.emit('GetObject', params)
        if self.fault == 'connection': raise ConnectionError('synthetic')
        payload = self.payloads[params['Key']]
        start, end = map(int, params['Range'][6:].split('-'))
        stream = io.BytesIO(payload[start:end+1] if self.fault != 'short' else b'x')
        self.bodies.append(stream)
        result = {'Body': stream, 'ContentLength': end-start+1, 'ContentRange': f'bytes {start}-{end}/{len(payload)}',
                  'VersionId': 'v1', 'ResponseMetadata': {'HTTPStatusCode': 206}}
        if self.fault == 'status': result['ResponseMetadata']['HTTPStatusCode'] = 200
        if self.fault == 'version': result['VersionId'] = 'v2'
        return result


def transport_fixture():
    payload = b'x'*300000
    spec = {'key': 'synthetic.tif', 'version_id': 'v1', 'bytes': len(payload),
            'expected_sha256': hashlib.sha256(payload).hexdigest(), 'allowed_block_indices': [0, 1]}
    client = Client({'synthetic.tif': payload})
    store = DecoderStore(client, {'bucket': 'synthetic', 'sources': [spec]})
    client.meta.events.register('', store.guard, '')
    return client, store


def test_cached_read_cross_block_and_no_unbounded_get():
    client, store = transport_fixture(); store.head('synthetic.tif')
    with store.opener('synthetic.tif') as stream:
        stream.seek(BLOCK_BYTES-5)
        assert stream.read(10) == b'x'*10
        stream.seek(BLOCK_BYTES-5); assert stream.read(10) == b'x'*10
    # Strict Python interface still raises; the native boundary returns EOF
    # and latches failure instead of throwing across a C callback.
    with DecoderFile(store, 'synthetic.tif') as stream:
        with pytest.raises(PermissionError): stream.read()
    assert store.get_attempts == 2 and store.completed_bytes == 300000
    assert all(body.closed for body in client.bodies)


def test_unknown_block_fails_before_request_and_blocks_further_calls():
    client, store = transport_fixture(); store.head('synthetic.tif')
    store.allowed['synthetic.tif'] = {0}
    with pytest.raises(PermissionError, match='Unexpected'): store.block('synthetic.tif', 1)
    assert store.get_attempts == 0 and len(client.calls) == 1
    with pytest.raises(PermissionError, match='stopped'): store.block('synthetic.tif', 0)
    assert store.rejection['block_index'] == 1


def test_native_boundary_returns_no_bytes_and_sticky_failure_not_pixels():
    client, store = transport_fixture(); store.head('synthetic.tif')
    store.allowed['synthetic.tif'] = {0}
    with store.opener('synthetic.tif') as stream:
        stream.seek(BLOCK_BYTES)
        assert stream.read(16) == b''
        assert stream.read(16) == b''
    assert store.failed and store.get_attempts == 0
    with pytest.raises(PermissionError, match='stopped'): store.check()


def test_budget_observer_reserves_before_sdk_and_records_completion():
    client, store = transport_fixture()
    observations = []
    def observe(event):
        observations.append((event.copy(), len(client.calls)))
    store.observer = observe
    store.head('synthetic.tif'); store.block('synthetic.tif', 0)
    assert observations[0][0]['stage'] == 'head_reserved' and observations[0][1] == 0
    assert observations[1][0]['stage'] == 'range_reserved' and observations[1][1] == 1
    assert observations[2][0]['completed_bytes'] == BLOCK_BYTES


@pytest.mark.parametrize('fault', ['connection', 'short', 'status', 'version'])
def test_transport_fault_never_retries(fault):
    client, store = transport_fixture(); store.head('synthetic.tif'); client.fault = fault
    with pytest.raises((ValueError, ConnectionError)): store.block('synthetic.tif', 0)
    with pytest.raises(PermissionError): store.block('synthetic.tif', 0)
    assert store.get_attempts == 1 and store.reserved_bytes == BLOCK_BYTES
    assert all(body.closed for body in client.bodies)


@pytest.mark.parametrize('fault', ['bytes', 'gets', 'sdk_write', 'sdk_unbounded'])
def test_pre_request_caps_and_sdk_operation_guard(fault):
    client, store = transport_fixture(); store.head('synthetic.tif')
    if fault == 'bytes': store.reserved_bytes = MAX_BYTES-BLOCK_BYTES+1
    if fault == 'gets': store.get_attempts = MAX_GETS
    if fault in ('bytes', 'gets'):
        with pytest.raises(PermissionError): store.block('synthetic.tif', 0)
    else:
        with pytest.raises(PermissionError):
            store.guard(SimpleNamespace(name='PutObject' if fault == 'sdk_write' else 'GetObject'), {'Key': 'synthetic.tif'})
    assert len(client.calls) == 1


def tiff_scope(*, unknown_scl=False, wrong_bands=False):
    scene = 'synthetic_scene'
    sources, payloads = [], {}
    transform = from_origin(700000, 2000000, 10, 10)
    for role in ('reflectance', 'scl'):
        count, dtype, nodata = (6, 'float32', -9999) if role == 'reflectance' else (1, 'uint8', 0)
        values = np.full((count, 1024, 1024), .2 if role == 'reflectance' else 99 if unknown_scl else 4, dtype=dtype)
        key = role+'.tif'
        with MemoryFile() as memory:
            with memory.open(driver='GTiff', width=1024, height=1024, count=count, dtype=dtype,
                nodata=nodata, transform=transform, crs='EPSG:32644', tiled=True,
                blockxsize=128, blockysize=128, compress='deflate') as dst:
                dst.write(values)
                dst.descriptions = ('wrong',)*6 if wrong_bands and role == 'reflectance' else BANDS if role == 'reflectance' else ('SCL',)
                dst.update_tags(scene_id=scene, contract_version='3.3.2')
            payload = memory.read()
        payloads[key] = payload
        windows = [{'grid_id': f'case_{i}', 'source_window': [40+i*20, 109, 132, 132],
                    'outside_source_pixels': 0} for i in range(12)]
        sources.append({'key': key, 'version_id': 'v1', 'bytes': len(payload),
            'expected_sha256': hashlib.sha256(payload).hexdigest(), 'role': role,
            'allowed_block_indices': list(range((len(payload)+BLOCK_BYTES-1)//BLOCK_BYTES)),
            'windows': windows, 'historical': {'transform': list(transform), 'width': 1024, 'height': 1024}})
    return Client(payloads), {'bucket': 'synthetic', 'scene_id': scene, 'sources': sources}


def test_real_synthetic_tiff_custom_opener_decodes_24_windows_without_network():
    client, scope = tiff_scope()
    result = execute_decoder(client, scope, approved=True)
    assert result['status'] == 'c2a_decoder_probe_passed_mask_and_embedding_gates_pending', result
    assert len(result['diagnostics']) == 24 and len(result['headers']) == 2
    assert result['head_attempts'] == 2 and result['range_get_attempts'] <= 359
    assert not result['final_mask_acceptance_assessed'] and result['embeddings_generated'] == 0
    assert all(d['shape'] == ([6, 132, 132] if d['role'] == 'reflectance' else [1, 132, 132]) for d in result['diagnostics'])
    assert client.meta.events.active is None


@pytest.mark.parametrize('fault', ['unknown_scl', 'wrong_bands', 'unknown_block'])
def test_decoder_schema_or_scope_fault_stops_not_partial_success(fault):
    client, scope = tiff_scope(unknown_scl=fault == 'unknown_scl', wrong_bands=fault == 'wrong_bands')
    if fault == 'unknown_block': scope['sources'][0]['allowed_block_indices'] = []
    result = execute_decoder(client, scope, approved=True)
    assert result['status'] == 'c2a_decoder_failed' and result['gate'] != 'completed'
    if fault == 'unknown_block': assert result['range_get_attempts'] == 0 and result['unexpected_request'] is not None


@pytest.mark.parametrize('fault', ['connection', 'short', 'status', 'version'])
def test_native_callback_transport_fault_is_a_failure_receipt_not_abort(fault):
    client, scope = tiff_scope(); client.fault = fault
    result = execute_decoder(client, scope, approved=True)
    assert result['status'] == 'c2a_decoder_failed' and result['transport_failed']
    assert result['range_get_attempts'] == 1
    assert all(body.closed for body in client.bodies)


def test_approval_required_before_imports_or_client_calls():
    client, scope = tiff_scope()
    with pytest.raises(PermissionError, match='approval'): execute_decoder(client, scope)
    assert client.calls == []
