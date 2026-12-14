"""No network. Fault injection for the exact manifest reader."""
import hashlib
import io
from types import SimpleNamespace

import pytest

from src.labels.dw_manifest_reader import BUCKET, ENDPOINT, ManifestReader


def fixture():
    sizes = [3994, 3948, 3902]
    bodies = {f'key-{i}': b'x'*n for i, n in enumerate(sizes)}
    specs = [dict(key=k, bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), version_id='v'+k)
             for k, b in bodies.items()]

    class Client:
        def __init__(self):
            self.calls, self.streams = [], []
            self.fault = None
        def response(self, operation, params):
            self.calls.append((operation, params))
            if self.fault == 'network':
                raise ConnectionError('Synthetic network fault')
            spec = next(s for s in specs if s['key'] == params['Key'])
            result = dict(ContentLength=spec['bytes'], VersionId=spec['version_id'],
                          ResponseMetadata={'HTTPStatusCode': 200})
            if self.fault == 'version': result['VersionId'] = 'wrong'
            if self.fault == 'size': result['ContentLength'] += 1
            if self.fault == 'status': result['ResponseMetadata']['HTTPStatusCode'] = 206
            if self.fault == 'metadata': result['Metadata'] = {'sha256': '0'*64}
            if operation == 'GET':
                body = bodies[spec['key']]
                if self.fault == 'hash': body = b'y'+body[1:]
                if self.fault == 'short': body = body[:-1]
                stream = io.BytesIO(body)
                self.streams.append(stream); result['Body'] = stream
            return result
        def head_object(self, **params): return self.response('HEAD', params)
        def get_object(self, **params): return self.response('GET', params)
    client = Client()
    return client, specs, ManifestReader(client, specs)


def test_complete_exact_budget():
    client, specs, reader = fixture()
    assert sum(len(reader.read(s)) for s in specs) == 11844
    assert len(client.calls) == 6 and all(s.closed for s in client.streams)
    assert reader.accounting == dict(head_attempts=3, get_attempts=3, reserved_get_bytes=11844,
                                     verified_bytes=11844, operation_errors=0, denied_operations=0)


@pytest.mark.parametrize('fault', ['network', 'size', 'version', 'status', 'metadata', 'hash', 'short'])
def test_failure_latches_before_next_object(fault):
    client, specs, reader = fixture()
    client.fault = fault
    with pytest.raises((ValueError, ConnectionError)): reader.read(specs[0])
    count = len(client.calls)
    with pytest.raises(PermissionError): reader.read(specs[1])
    assert len(client.calls) == count and reader.failed
    assert all(s.closed for s in client.streams)


def test_reread_refused():
    client, specs, reader = fixture()
    reader.read(specs[0])
    with pytest.raises(PermissionError): reader.read(specs[0])
    assert len(client.calls) == 2


@pytest.mark.parametrize('operation', ['PutObject', 'ListObjectsV2', 'DeleteObject', 'GetObject'])
def test_operation_or_unheaded_get_denied(operation):
    _, specs, reader = fixture()
    with pytest.raises(PermissionError):
        reader.reserve(operation, dict(Bucket=BUCKET, Key=specs[0]['key'], VersionId=specs[0]['version_id']))


@pytest.mark.parametrize('field,value', [('Bucket', 'wrong'), ('VersionId', 'latest'), ('Key', 'other')])
def test_parameter_pins(field, value):
    _, specs, reader = fixture()
    params = dict(Bucket=BUCKET, Key=specs[0]['key'], VersionId=specs[0]['version_id'])
    params[field] = value
    with pytest.raises(PermissionError): reader.reserve('HeadObject', params)


@pytest.mark.parametrize('fault', ['repeat', 'host', 'path', 'version', 'extraquery', 'method'])
def test_sdk_and_wire_guards(fault):
    _, specs, reader = fixture()
    spec = specs[0]
    params = dict(Bucket=BUCKET, Key=spec['key'], VersionId=spec['version_id'])
    reader.reserve('HeadObject', params)
    reader.sdk_guard(SimpleNamespace(name='HeadObject'), params)
    request = SimpleNamespace(method='HEAD', url=f'{ENDPOINT}/{BUCKET}/{spec["key"]}?versionId={spec["version_id"]}')
    if fault == 'repeat': reader.wire_guard(request)
    if fault == 'host': request.url = request.url.replace('s3.us-east-005.backblazeb2.com', 'example.com')
    if fault == 'path': request.url = request.url.replace(spec['key'], 'other')
    if fault == 'version': request.url = request.url.replace(spec['version_id'], 'wrong')
    if fault == 'extraquery': request.url += '&other=1'
    if fault == 'method': request.method = 'PUT'
    with pytest.raises(PermissionError): reader.wire_guard(request)


def test_unreserved_sdk_denied():
    _, specs, reader = fixture()
    with pytest.raises(PermissionError):
        reader.sdk_guard(SimpleNamespace(name='PutObject'), {'Key': specs[0]['key']})


def test_wrong_total_scope_denied():
    client, specs, _ = fixture()
    specs[0]['bytes'] += 1
    with pytest.raises(ValueError): ManifestReader(client, specs)


@pytest.mark.parametrize('operation', ['HEAD', 'GET'])
def test_actual_sdk_serialization_stops_before_network(operation):
    """Exercise real botocore event ordering and URL serialization, offline."""
    import boto3
    from botocore.config import Config
    from unittest.mock import patch
    from src.utils.clay_preflight_control import make_client
    _, specs, _ = fixture()
    client = make_client(boto3.client, Config, key_id='synthetic-key', application_key='synthetic-secret')
    reader = ManifestReader(client, specs); reader.attach()
    class Intercepted(Exception):
        pass
    def stop(request, **kwargs):
        raise Intercepted('Offline SDK serialization verified')
    client.meta.events.register_last('before-send.s3', stop)
    spec = specs[0]
    head = dict(ContentLength=spec['bytes'], VersionId=spec['version_id'],
                ResponseMetadata={'HTTPStatusCode': 200})
    try:
        if operation == 'HEAD':
            with pytest.raises(Intercepted): reader.read(spec)
        else:
            with patch.object(client, 'head_object', return_value=head):
                with pytest.raises(Intercepted): reader.read(spec)
        assert reader.accounting['denied_operations'] == 0
        assert len(reader.wire_sent) == 1
        assert reader.active == ('HeadObject' if operation == 'HEAD' else 'GetObject', spec['key'])
    finally:
        client.close()
