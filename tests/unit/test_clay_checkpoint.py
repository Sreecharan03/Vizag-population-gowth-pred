import hashlib
from io import BytesIO
from pathlib import Path
import urllib.request
import pytest
from src.models.clay_checkpoint import (BASE_IMAGE, WEIGHT_BYTES, WEIGHT_SHA,
    WEIGHT_URL, APPROVED_UNUSED_PREFIXES, validate_transfer_url, BoundedRedirect,
    stream_verified, read_pinned_schema, probe_checkpoint, driver_version, STORAGE_HOSTS,
    read_reviewed_unused, assess_transfer_url, RedirectPolicyError)


@pytest.mark.parametrize('url,reason', [
    ('https://unapproved.example.test/private?signature=HIDDEN', 'host_not_allowed'),
    ('http://us.gcp.cdn.hf.co/path?token=HIDDEN', 'scheme_not_https'),
    ('https://user:HIDDEN@us.gcp.cdn.hf.co/private', 'credentials_present'),
    ('https://us.gcp.cdn.hf.co:444/private?token=HIDDEN', 'port_not_443'),
    ('https://us.gcp.cdn.hf.co:invalid/private?token=HIDDEN', 'invalid_port'),
    ('https://us.gcp.cdn.hf.co/private#HIDDEN', 'fragment_present'),
    ('https://[broken/HIDDEN', 'url_parse_error')])
def test_redirect_rejection_reason_is_precise_and_never_leaks_url(url, reason):
    details = assess_transfer_url(url)
    assert not details['allowed'] and details['reason'] == reason
    with pytest.raises(RedirectPolicyError) as captured:
        validate_transfer_url(url)
    assert captured.value.details == details
    assert 'HIDDEN' not in str(captured.value)
    import json
    assert 'HIDDEN' not in json.dumps(details) and '/private' not in json.dumps(details)


@pytest.mark.parametrize('host', ['us.gcp.cdn.hf.co', 'us.aws.cdn.hf.co'])
def test_safe_redirect_assessment_accepts_only_reviewed_cdns(host):
    details = assess_transfer_url(f'https://{host}:443/private?signature=HIDDEN')
    assert details['allowed'] and details['reason'] == 'allowed'
    assert details['hostname'] == host and details['port'] == 443


def test_only_two_evidence_verified_cdns_added_to_original_hosts():
    original_hosts = {'huggingface.co', 'cdn-lfs.huggingface.co',
        'cdn-lfs-us-1.huggingface.co', 'cdn-lfs-eu-1.huggingface.co',
        'cas-bridge.xethub.hf.co'}
    assert STORAGE_HOSTS == original_hosts | {'us.gcp.cdn.hf.co', 'us.aws.cdn.hf.co'}


@pytest.mark.parametrize('authority', ['us.gcp.cdn.hf.co', 'us.gcp.cdn.hf.co:443',
                                      'us.aws.cdn.hf.co', 'us.aws.cdn.hf.co:443'])
def test_verified_cdn_https_accepted_without_network(authority):
    url = f'https://{authority}/synthetic-checkpoint?signature=synthetic'
    assert validate_transfer_url(url) == url


@pytest.mark.parametrize('url', [
    'http://us.gcp.cdn.hf.co/model',
    'https://us.gcp.cdn.hf.co.evil.test/model',
    'https://evil.us.gcp.cdn.hf.co/model',
    'https://us-gcp.cdn.hf.co/model',
    'https://us.azure.cdn.hf.co/model',
    'https://user:synthetic@us.gcp.cdn.hf.co/model',
    'https://us.gcp.cdn.hf.co:444/model',
    'https://us.gcp.cdn.hf.co/model#fragment'])
def test_verified_cdn_does_not_weaken_existing_security_rules(url):
    with pytest.raises(PermissionError): validate_transfer_url(url)


@pytest.mark.parametrize('host', ['us.gcp.cdn.hf.co', 'us.aws.cdn.hf.co'])
def test_verified_cdn_redirect_still_counts_against_bound(host):
    redirect = BoundedRedirect()
    request = urllib.request.Request(WEIGHT_URL)
    target = f'https://{host}/synthetic-checkpoint?signature=synthetic'
    redirected = redirect.redirect_request(request, None, 302, '', {}, target)
    assert redirected.full_url == target and redirect.count == 1
    with pytest.raises(PermissionError):
        redirect.redirect_request(request, None, 302, '', {}, target)


@pytest.mark.parametrize('url', [
    'http://us.aws.cdn.hf.co/model',
    'https://us.aws.cdn.hf.co.evil.test/model',
    'https://evil.us.aws.cdn.hf.co/model',
    'https://user:synthetic@us.aws.cdn.hf.co/model',
    'https://us.aws.cdn.hf.co:444/model',
    'https://us.aws.cdn.hf.co/model#fragment',
    'https://us-aws.cdn.hf.co/model'])
def test_aws_addition_does_not_authorize_unsafe_or_lookalike_endpoints(url):
    with pytest.raises(RedirectPolicyError): validate_transfer_url(url)


def test_scope_remains_unapproved_without_io():
    assert WEIGHT_BYTES == 5158764629 and len(WEIGHT_SHA) == 64
    assert BASE_IMAGE == 'im-3C6XhG1n2xPXj7jdBiWgU4'
    assert APPROVED_UNUSED_PREFIXES == ()
    with pytest.raises(PermissionError):
        probe_checkpoint(b'', approved=False)


@pytest.mark.parametrize('url', ['http://huggingface.co/x', 'https://huggingface.co.evil/x',
    'https://evil.test/x', 'https://user@huggingface.co/x',
    'https://huggingface.co:444/x', 'https://huggingface.co/x#fragment'])
def test_redirect_host_gate(url):
    with pytest.raises(PermissionError):
        validate_transfer_url(url)


def test_redirect_loop_and_bound():
    redirect = BoundedRedirect()
    request = urllib.request.Request(WEIGHT_URL)
    with pytest.raises(PermissionError):
        redirect.redirect_request(request, None, 302, '', {}, WEIGHT_URL)
    for index in range(4):
        assert redirect.redirect_request(request, None, 302, '', {},
            f'https://cas-bridge.xethub.hf.co/{index}')
    with pytest.raises(PermissionError):
        redirect.redirect_request(request, None, 302, '', {}, 'https://huggingface.co/fifth')


class Response(BytesIO):
    status = 200
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = {'Content-Length': str(len(body) if length is None else length)}


def test_stream_exact_hash_and_create_only(tmp_path):
    target = tmp_path/'checkpoint'
    progress = {}
    stream_verified(Response(b'abc'), target, 3, hashlib.sha256(b'abc').hexdigest(), progress)
    assert progress['weight_verified'] and progress['weight_bytes_received'] == 3
    with pytest.raises(FileExistsError):
        stream_verified(Response(b'xyz'), target, 3, hashlib.sha256(b'xyz').hexdigest(), {})
    assert target.read_bytes() == b'abc'


@pytest.mark.parametrize('body,length,sha', [(b'a', 3, 'x'), (b'abc', 3, 'x'), (b'abc', 4, 'x')])
def test_stream_failures_never_mark_verified(tmp_path, body, length, sha):
    progress = {}
    with pytest.raises(ValueError):
        stream_verified(Response(body, length), tmp_path/'checkpoint', 3, sha, progress)
    assert not progress.get('weight_verified', False)


def test_schema_tampering_rejected():
    with pytest.raises(ValueError):
        read_pinned_schema(b'{}')


def test_reviewed_unused_receipt_rejects_unpinned_inventory():
    with pytest.raises(ValueError, match='hash mismatch'):
        read_reviewed_unused(b'{"unused_keys": ["model.teacher.anything"]}')


def test_driver_evidence_is_local_bounded_and_strict():
    from types import SimpleNamespace
    def fake_run(command, **kwargs):
        assert command == ['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader']
        assert kwargs == {'check': True, 'capture_output': True, 'text': True, 'timeout': 10}
        return SimpleNamespace(stdout='550.54.15\n')
    assert driver_version(fake_run) == '550.54.15'
    with pytest.raises(ValueError):
        driver_version(lambda *a, **k: SimpleNamespace(stdout='550.1\n550.2\n'))


def test_runner_scope_is_bounded_and_no_secrets():
    source = (Path(__file__).resolve().parents[2]/'clay_checkpoint_job.py')
    # The main production image mounts src/tests only; runner source may be absent.
    if source.exists():
        text = source.read_text()
        assert "gpu='L4', cpu=2, memory=32768, timeout=900, retries=0" in text
        assert 'Secret.from_name' not in text and 'Volume.from_name' not in text
