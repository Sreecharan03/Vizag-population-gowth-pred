"""Offline tests: allowlisted request-ID/Date/Retry-After/timing diagnostics."""
import pytest
from botocore.exceptions import ClientError
from src.datasets.transport_diagnostics import response_diagnostics, assert_no_sdk_retry
from tests.unit.test_clay_decoder_probe import transport_fixture
from tests.unit.test_joint_support_retry import setup, error

HEADERS = {'Date': 'Sat, 13 Dec 2026 10:00:00 GMT', 'x-amz-request-id': 'b2a1c3d4e5f60718',
           'x-amz-id-2': 'aMzE5Yj+ZDc2/YTE=', 'Retry-After': '1',
           'Set-Cookie': 'session=secret', 'Authorization': 'AWS4 secret', 'x-amz-meta-owner': 'private'}


def meta(status, headers=None, retries=0, **extra):
    return dict(HTTPStatusCode=status, HTTPHeaders=dict(headers or {}), RetryAttempts=retries, **extra)


def test_allowlist_only_and_unsafe_values_dropped():
    result = response_diagnostics({'ResponseMetadata': meta(206, HEADERS, RequestId='ignored-dup')})
    assert result == dict(response_date=HEADERS['Date'], retry_after='1', request_id='b2a1c3d4e5f60718',
                          host_id='aMzE5Yj+ZDc2/YTE=', sdk_retry_attempts=0)
    assert 'secret' not in repr(result) and 'private' not in repr(result)
    bad = response_diagnostics({'ResponseMetadata': meta(503, {'x-amz-request-id': 'x\ny', 'date': 'd'*300})})
    assert bad['request_id'] is None and bad['response_date'] is None and bad['unsafe_values_dropped'] == 2
    assert response_diagnostics(ValueError('no response')) == dict(sdk_retry_attempts=None)
    via_meta = response_diagnostics(ClientError(dict(Error={'Code': 'ServiceUnavailable'},
        ResponseMetadata=meta(503, RequestId='req1', HostId='host1')), 'GetObject'))
    assert via_meta['request_id'] == 'req1' and via_meta['host_id'] == 'host1'


@pytest.mark.parametrize('retries,ok', [(0, True), (None, True), (1, False), (3, False)])
def test_hidden_sdk_retry_detection(retries, ok):
    diagnostics = response_diagnostics({'ResponseMetadata': meta(206, retries=retries)})
    if ok: assert_no_sdk_retry(diagnostics)
    else:
        with pytest.raises(PermissionError): assert_no_sdk_retry(diagnostics)


def test_decoder_store_logs_ids_times_and_503_first_error():
    client, store = transport_fixture()
    original = client.get_object
    def with_headers(**params):
        result = original(**params); result['ResponseMetadata'].update(HTTPHeaders=HEADERS, RetryAttempts=0)
        return result
    client.get_object = with_headers
    store.head('synthetic.tif'); store.block('synthetic.tif', 0)
    row = store.logs[0]
    assert row['request_id'] == 'b2a1c3d4e5f60718' and row['response_date'] == HEADERS['Date']
    assert row['request_started_utc'].endswith('+00:00') and row['request_seconds'] >= 0
    assert store.head_diagnostics[0]['key'] == 'synthetic.tif'
    def unavailable(**params):
        client.emit('GetObject', params)
        raise ClientError(dict(Error={'Code': 'ServiceUnavailable'}, ResponseMetadata=meta(503, HEADERS)), 'GetObject')
    client.get_object = unavailable
    with pytest.raises(ClientError): store.block('synthetic.tif', 1)
    failed = store.logs[1]
    assert failed['completed_bytes'] == 0 and failed['retry_after'] == '1' and failed['request_id']
    assert store.first_error['http_status'] == 503
    assert store.first_error['diagnostics']['request_id'] == 'b2a1c3d4e5f60718'
    assert store.failed


def test_decoder_store_hidden_retry_is_fatal():
    client, store = transport_fixture()
    original = client.get_object
    def retried(**params):
        result = original(**params); result['ResponseMetadata']['RetryAttempts'] = 1; return result
    client.get_object = retried
    store.head('synthetic.tif')
    with pytest.raises(PermissionError): store.block('synthetic.tif', 0)
    assert store.failed and store.first_error['diagnostics']['sdk_retry_attempts'] == 1


def test_retry_store_records_each_503_attempt_with_ids():
    headers = [dict(HEADERS, **{'x-amz-request-id': f'req{i}'}) for i in range(3)]
    store, client, key, sleeps, events = setup([error(headers=headers[0]), error(headers=headers[1]),
                                                error(headers=headers[2])])
    with pytest.raises(ClientError): store.block(key, 481)
    assert [r['request_id'] for r in store.logs] == ['req0', 'req1', 'req2']
    assert all(r['retry_after'] == '1' and r['request_started_utc'] for r in store.logs)
    assert [e['range_receipt']['request_id'] for e in events if e['stage'] == 'http503_attempt'] == ['req0', 'req1', 'req2']
    assert store.first_error['diagnostics']['request_id'] == 'req2' and sleeps == [1, 2]
