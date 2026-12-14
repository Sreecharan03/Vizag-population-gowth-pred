import io
import struct
from types import SimpleNamespace
import pytest

from src.datasets.clay_metadata_reader import MetadataReader, new_budget, primary_tags, MAX_BYTES


class Body(io.BytesIO):
    reads = 0
    def read(self, size=-1):
        assert size >= 0
        self.reads += 1
        return super().read(size)


class Client:
    def __init__(self, payload=b'x'*9000):
        self.payload = payload
        self.meta = SimpleNamespace(config=SimpleNamespace(retries={'total_max_attempts': 1}))
        self.calls, self.bodies, self.fault = [], [], None

    def head_object(self, **kwargs):
        assert kwargs == {'Bucket': 'synthetic', 'Key': 'fixture', 'VersionId': 'v1'}
        self.calls.append(('HEAD', kwargs))
        return {'VersionId': 'v1', 'ContentLength': len(self.payload),
                'ResponseMetadata': {'HTTPStatusCode': 200}}

    def get_object(self, **kwargs):
        assert kwargs['Bucket'] == 'synthetic' and kwargs['Key'] == 'fixture' and kwargs['VersionId'] == 'v1'
        self.calls.append(('GET', kwargs))
        if self.fault == 'connection': raise ConnectionError('synthetic')
        start, end = map(int, kwargs['Range'][6:].split('-'))
        body = Body(self.payload[start:end+1] if self.fault != 'short' else b'x')
        self.bodies.append(body)
        result = {'Body': body, 'VersionId': 'v1', 'ContentLength': end-start+1,
                  'ContentRange': f'bytes {start}-{end}/{len(self.payload)}',
                  'ResponseMetadata': {'HTTPStatusCode': 206}}
        if self.fault == 'status': result['ResponseMetadata']['HTTPStatusCode'] = 200
        if self.fault == 'version': result['VersionId'] = 'wrong'
        if self.fault == 'length': result['ContentLength'] += 1
        if self.fault == 'range': result['ContentRange'] = 'wrong'
        return result


def fixture(payload=None):
    client = Client() if payload is None else Client(payload)
    source = {'key': 'fixture', 'version_id': 'v1', 'bytes': len(client.payload), 'expected_sha256': 'a'*64}
    budget = new_budget()
    return client, MetadataReader(client, 'synthetic', source, budget), budget


def test_cached_cross_block_reads_and_last_block():
    client, reader, budget = fixture()
    with pytest.raises(PermissionError, match='HEAD'): reader.read_at(0, 1)
    reader.head(); reader.head()
    assert reader.read_at(4000, 200) == b'x'*200
    assert reader.read_at(4010, 100) == b'x'*100
    assert reader.read_at(8990, 10) == b'x'*10
    assert budget['get_attempts'] == 3 and budget['head_attempts'] == 1
    assert budget['completed_bytes'] == budget['reserved_bytes'] == 9000
    assert all(body.closed for body in client.bodies)


@pytest.mark.parametrize('fault', ['status', 'version', 'length', 'range', 'short', 'connection'])
def test_transport_failure_halts_attempt_and_never_retries(fault):
    client, reader, budget = fixture(); reader.head(); client.fault = fault
    with pytest.raises((ValueError, ConnectionError)): reader.read_at(0, 16)
    assert budget['get_attempts'] == 1 and budget['reserved_bytes'] == 4096
    with pytest.raises(PermissionError, match='stopped'): reader.read_at(0, 16)
    assert len(client.calls) == 2
    assert all(b.closed for b in client.bodies)
    if fault in ('status', 'version', 'length', 'range'):
        assert client.bodies[0].reads == 0


@pytest.mark.parametrize('kind', ['bytes', 'gets', 'heads'])
def test_caps_are_charged_before_request(kind):
    client, reader, budget = fixture()
    if kind == 'heads':
        budget['head_attempts'] = 48
        with pytest.raises(PermissionError): reader.head()
        assert not client.calls
        return
    reader.head()
    if kind == 'bytes': budget['reserved_bytes'] = MAX_BYTES-4095
    if kind == 'gets': budget['get_attempts'] = 4096
    with pytest.raises(PermissionError): reader.read_at(0, 1)
    assert len(client.calls) == 1


def test_no_sdk_retries():
    client, reader, budget = fixture()
    client.meta.config.retries = {'total_max_attempts': 2}
    with pytest.raises(PermissionError, match='retries'):
        MetadataReader(client, 'synthetic', reader.source, budget)


@pytest.mark.parametrize('offset,size', [(-1, 1), (0, -1), (8999, 2), (0, 262145), (True, 1)])
def test_invalid_extent_no_get(offset, size):
    client, reader, _ = fixture(); reader.head()
    with pytest.raises(ValueError): reader.read_at(offset, size)
    assert len(client.calls) == 1


@pytest.mark.parametrize('endian', ['<', '>'])
@pytest.mark.parametrize('big', [False, True])
def test_synthetic_tiff_primary_directory(endian, big):
    order = b'II' if endian == '<' else b'MM'
    if big:
        header = order+struct.pack(endian+'HHHQ', 43, 8, 0, 16)
        entries = struct.pack(endian+'Q', 1)+struct.pack(endian+'HHQQ', 256, 4, 1, 1024)
    else:
        header = order+struct.pack(endian+'HI', 42, 16)+b'\0'*8
        entries = struct.pack(endian+'H', 1)+struct.pack(endian+'HHII', 256, 4, 1, 1024)
    # Big-endian inline LONG occupies first4 bytes of8, not uint64 numeric layout.
    if big and endian == '>':
        entries = struct.pack('>QHHQ', 1, 256, 4, 1)+struct.pack('>I', 1024)+b'\0'*4
    client, reader, budget = fixture(header+entries+b'\0'*100)
    reader.head()
    assert primary_tags(reader) == {256: [1024]}
    assert budget['get_attempts'] == 1


def full_tiff_payload(bands=6):
    tags = {256: [1024], 257: [1024], 277: [bands], 322: [128], 323: [128],
            33550: [10., 10., 0.], 33922: [0., 0., 0., 700000., 2000000., 0.],
            34735: [1, 1, 0, 1, 3072, 0, 1, 32644],
            324: [4096+i*100 for i in range(64)], 325: [100]*64}
    # Build a classic TIFF primary directory without a raster library/decoder.
    data = bytearray(11000)
    data[:8] = b'II'+struct.pack('<HI', 42, 16)
    data[16:18] = struct.pack('<H', len(tags))
    cursor = 18+len(tags)*12+4
    for i, (tag, values) in enumerate(sorted(tags.items())):
        fmt, kind = ('d', 12) if tag in (33550, 33922) else ('I', 4)
        raw = struct.pack('<'+fmt*len(values), *values)
        if len(raw) <= 4:
            inline = raw.ljust(4, b'\0')
        else:
            inline = struct.pack('<I', cursor)
            data[cursor:cursor+len(raw)] = raw
            cursor += len(raw)
        pos = 18+i*12
        data[pos:pos+12] = struct.pack('<HHI', tag, kind, len(values))+inline
    return bytes(data), tags


def test_full_synthetic_tiff_parser_to_patch_range_plan():
    from src.datasets.clay_range_plan import plan_primary_ranges
    data, tags = full_tiff_payload()
    client, reader, budget = fixture(data); reader.head()
    parsed = primary_tags(reader)
    assert parsed == tags
    source = {**reader.source, 'role': 'reflectance'}
    result = plan_primary_ranges(parsed, [{'grid_id': 'EPSG32644_E1402_N3996',
        'footprint_bounds_m': [701000, 1998000, 701500, 1998500]}], source)
    assert result['windows'][0]['source_window'] == [59, 109, 132, 132]
    assert result['tile_indices'] == [0, 1, 8, 9]
    assert result['compressed_bytes'] == 400
    assert budget['get_attempts'] == 1 and budget['completed_bytes'] == 4096


@pytest.mark.parametrize('fault', ['order', 'version', 'ifd_count', 'extent'])
def test_malformed_tiff_stops_at_metadata_validation(fault):
    data = bytearray(100)
    data[:8] = b'II'+struct.pack('<HI', 42, 16)
    data[16:18] = struct.pack('<H', 1)
    data[18:30] = struct.pack('<HHII', 256, 4, 1, 1024)
    if fault == 'order': data[:2] = b'XX'
    if fault == 'version': data[2:4] = struct.pack('<H', 99)
    if fault == 'ifd_count': data[16:18] = struct.pack('<H', 1025)
    if fault == 'extent': data[4:8] = struct.pack('<I', 10000)
    _, reader, _ = fixture(bytes(data)); reader.head()
    with pytest.raises(ValueError): primary_tags(reader)


def test_preflight_approval_and_reference_pins_fail_before_client_calls():
    from src.datasets.clay_metadata_reader import run_preflight
    client, _, _ = fixture()
    with pytest.raises(PermissionError, match='approval'):
        run_preflight(client, 'satilliate-images', b'{}', b'{}')
    with pytest.raises(PermissionError, match='bucket'):
        run_preflight(client, 'wrong', b'{}', b'{}', approved=True)
    with pytest.raises(ValueError, match='hash'):
        run_preflight(client, 'satilliate-images', b'{}', b'{}', approved=True)
    assert client.calls == []


@pytest.mark.parametrize('fail_third_head', [False, True])
def test_synthetic_48_source_preflight_and_exact_operation_guard(monkeypatch, fail_third_head):
    import hashlib
    import json
    from src.datasets import clay_metadata_reader as module
    sources = []
    for year in (2020, 2022, 2024):
        for day in range(1, 9):
            scene = f'S2A_MSIL2A_{year}010{day}T050000_N0500_R001_T44QQE_x'
            for role in ('reflectance', 'scl'):
                sources.append({'key': f'vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/{year}/{scene}_{role}.tif',
                    'scene_id': scene, 'role': role, 'epoch': year, 'version_id': 'v1',
                    'bytes': 11000, 'expected_sha256': 'a'*64})
    cells = [{'grid_id': f'EPSG32644_E{east}_N3996',
              'footprint_bounds_m': [east*500, 1998000, (east+1)*500, 1998500]}
             for east in range(1400, 1412)]
    plan_body = json.dumps({'selection': {'selected': cells}}).encode()
    plan_hash = hashlib.sha256(plan_body).hexdigest()
    prior_body = json.dumps({'scene_sources': sources, 'parent_plan_sha256': plan_hash}).encode()
    # Synthetic-only reference hashes. Production constants stay pinned.
    monkeypatch.setattr(module, 'PLAN_SHA256', plan_hash)
    monkeypatch.setattr(module, 'PREFLIGHT_SHA256', hashlib.sha256(prior_body).hexdigest())
    class Events:
        active = None
        last = None
        def register(self, name, guard, unique_id): self.active = self.last = guard
        def unregister(self, name, unique_id): self.active = None
    class ScopedClient:
        def __init__(self):
            self.meta = SimpleNamespace(config=SimpleNamespace(retries={'total_max_attempts': 1}), events=Events())
            self.heads, self.gets = 0, 0
        def head_object(self, **params):
            self.meta.events.active(SimpleNamespace(name='HeadObject'), params)
            self.heads += 1
            if fail_third_head and self.heads == 3: raise ConnectionError('synthetic')
            return {'ContentLength': 11000, 'VersionId': 'v1', 'ResponseMetadata': {'HTTPStatusCode': 200}}
        def get_object(self, **params):
            self.meta.events.active(SimpleNamespace(name='GetObject'), params)
            self.gets += 1
            start, end = map(int, params['Range'][6:].split('-'))
            data, _ = full_tiff_payload(1 if params['Key'].endswith('_scl.tif') else 6)
            return {'Body': Body(data[start:end+1]), 'VersionId': 'v1', 'ContentLength': end-start+1,
                    'ContentRange': f'bytes {start}-{end}/11000', 'ResponseMetadata': {'HTTPStatusCode': 206}}
    client = ScopedClient()
    result = module.run_preflight(client, 'satilliate-images', plan_body, prior_body, approved=True)
    assert client.meta.events.active is None
    assert not result['complete_decoder_budget'] and not result['c2_execution_authorized']
    if fail_third_head:
        assert result['status'] == 'p1_metadata_failed' and result['error_type'] == 'ConnectionError'
        assert len(result['range_plan']) == 2 and client.heads == 3 and client.gets == 2
    else:
        assert result['status'] == 'p1_metadata_complete_primary_ranges_only'
        assert len(result['range_plan']) == 48 and client.heads == client.gets == 48
        assert result['transport']['completed_bytes'] == 48*4096
    guard = client.meta.events.last
    for operation, params in [
        ('PutObject', {'Bucket': 'satilliate-images', 'Key': sources[0]['key'], 'VersionId': 'v1'}),
        ('ListObjectVersions', {'Bucket': 'satilliate-images'}),
        ('GetObject', {'Bucket': 'satilliate-images', 'Key': sources[0]['key'], 'VersionId': 'latest'}),
        ('GetObject', {'Bucket': 'satilliate-images', 'Key': sources[0]['key'], 'VersionId': 'v1'}),
        ('GetObject', {'Bucket': 'satilliate-images', 'Key': sources[0]['key'], 'VersionId': 'v1', 'Range': 'bytes=1-4096'})]:
        with pytest.raises(PermissionError): guard(SimpleNamespace(name=operation), params)
