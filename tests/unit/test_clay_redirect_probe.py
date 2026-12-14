import hashlib
import json
import pytest
from src.models.clay_checkpoint import WEIGHT_URL, STORAGE_HOSTS
from src.models.clay_redirect_probe import probe_redirect, summarize_headers


def test_unapproved_probe_never_constructs_connection():
    with pytest.raises(PermissionError):
        probe_redirect(connection_factory=lambda *a, **k: pytest.fail('No connection allowed'))


def test_head_once_without_following_or_body_read():
    events = []
    location = 'https://unlisted.example.test/blob?signature=DO_NOT_EXPOSE'
    class Response:
        status = 302
        def getheaders(self): return [('Location', location)]
        def read(self, *args): pytest.fail('Response body read prohibited')
        def close(self): events.append('response_closed')
    class Connection:
        def __init__(self, host, timeout):
            assert host == 'huggingface.co' and timeout == 20
            events.append('connected')
        def request(self, method, path, headers):
            assert method == 'HEAD' and path.endswith('/v1.5/clay-v1.5.ckpt')
            assert headers == {'Accept-Encoding': 'identity'}
            events.append('HEAD')
        def getresponse(self): return Response()
        def close(self): events.append('connection_closed')
    old_hosts = STORAGE_HOSTS.copy()
    receipt = probe_redirect(approved=True, connection_factory=Connection)
    assert receipt['status'] == 'redirect_metadata_observed_endpoint_unverified'
    assert receipt['redirect_hostname'] == 'unlisted.example.test'
    assert receipt['location_sha256'] == hashlib.sha256(location.encode()).hexdigest()
    assert receipt['requests_attempted'] == 1 and receipt['redirects_followed'] == 0
    assert receipt['response_body_read_calls'] == 0
    assert 'DO_NOT_EXPOSE' not in json.dumps(receipt) and '/blob' not in json.dumps(receipt)
    assert STORAGE_HOSTS == old_hosts  # observing a host never approves it
    assert events == ['connected', 'HEAD', 'response_closed', 'connection_closed']


@pytest.mark.parametrize('location', ['http://example.test/x',
    'https://user:password@example.test/x', 'https://example.test:444/x',
    'https://example.test/x#secret', 'https://bad..host/x', 'https://[broken/x'])
def test_bad_location_is_not_accepted(location):
    with pytest.raises(ValueError): summarize_headers(302, [('Location',location)])


@pytest.mark.parametrize('status,headers', [(200, []), (405, []), (302, []),
    (302, [('Location','https://one.test'),('location','https://two.test')]),
    (302, [('Location','https://one.test'),('X-Large', 'x'*32768)])])
def test_fail_closed_status_headers_and_no_get_fallback(status, headers):
    with pytest.raises(ValueError): summarize_headers(status, headers)


def test_relative_location_stays_on_origin():
    result = summarize_headers(307, [('Location', '/same-origin?secret=not-logged')])
    assert result['redirect_hostname'] == 'huggingface.co'
    assert 'not-logged' not in json.dumps(result)


def test_network_exception_does_not_leak_signed_details():
    class Connection:
        def __init__(self, *args, **kwargs): pass
        def request(self, *args, **kwargs): raise OSError('https://host.test/path?signature=HIDDEN')
        def close(self): pass
    result = probe_redirect(approved=True, connection_factory=Connection)
    assert result['status'] == 'redirect_probe_failed'
    assert result['requests_attempted'] == 1
    assert 'HIDDEN' not in json.dumps(result)
    assert result['error_type'] == 'OSError'


def test_ranged_get_inspects_same_guard_without_following_or_reading_body():
    calls = []
    class Response:
        status = 302
        def getheaders(self):
            return [('Location', 'https://unapproved.example.test/private?signature=HIDDEN')]
        def read(self, *args): pytest.fail('Body reads prohibited')
        def close(self): calls.append('response_closed')
    class Connection:
        def __init__(self, host, timeout):
            assert host == 'huggingface.co' and timeout == 20
        def request(self, method, path, headers):
            assert method == 'GET' and headers == {'Accept-Encoding':'identity', 'Range':'bytes=0-0'}
            calls.append('GET')
        def getresponse(self): return Response()
        def close(self): calls.append('connection_closed')
    result = probe_redirect(approved=True, connection_factory=Connection, method='GET')
    assert result['status'] == 'redirect_metadata_observed_endpoint_unverified'
    assert result['redirect_policy']['reason'] == 'host_not_allowed'
    assert result['redirect_policy']['hostname'] == 'unapproved.example.test'
    assert result['requests_attempted'] == 1 and result['redirects_followed'] == 0
    assert result['response_body_read_calls'] == 0
    assert 'HIDDEN' not in json.dumps(result) and '/private' not in json.dumps(result)
    assert calls == ['GET', 'response_closed', 'connection_closed']


@pytest.mark.parametrize('location,reason', [
    ('https://us.gcp.cdn.hf.co:444/private?secret=HIDDEN', 'port_not_443'),
    ('https://user:HIDDEN@us.gcp.cdn.hf.co/path', 'credentials_present'),
    ('https://[broken/HIDDEN', 'url_parse_error')])
def test_get_header_summary_retains_rejected_url_diagnosis_safely(location, reason):
    result = summarize_headers(302, [('Location',location)], include_policy=True)
    assert result['redirect_policy']['reason'] == reason
    assert 'HIDDEN' not in json.dumps(result)


def test_no_method_fallback_or_unapproved_get():
    forbidden = lambda *a, **k: pytest.fail('No network allowed')
    with pytest.raises(PermissionError):
        probe_redirect(method='GET', connection_factory=forbidden)
    with pytest.raises(ValueError):
        probe_redirect(approved=True, method='POST', connection_factory=forbidden)


def test_connection_close_error_is_saved_without_secret():
    class Connection:
        def __init__(self, *args, **kwargs): pass
        def request(self, *args, **kwargs): raise OSError('request?token=HIDDEN')
        def close(self): raise OSError('close?token=HIDDEN')
    result = probe_redirect(approved=True, connection_factory=Connection, method='GET')
    assert result['status'] == 'redirect_probe_failed' and result['gate'] == 'connection_close'
    assert 'HIDDEN' not in json.dumps(result)
