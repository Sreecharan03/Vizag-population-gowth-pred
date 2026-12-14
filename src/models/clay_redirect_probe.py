"""One approved HEAD or ranged GET to pinned origin; never follow/read a body."""
import hashlib
import http.client
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit
from src.models.clay_checkpoint import WEIGHT_URL, assess_transfer_url

MAX_RECEIPT_BYTES = 16384
MAX_ACCEPTED_HEADER_BYTES = 32768
TIMEOUT_SECONDS = 20


def summarize_headers(status, headers, include_policy=False):
    """Do not serialize paths, query strings, raw headers or exception details."""
    if not isinstance(status, int) or not 100 <= status <= 599:
        raise ValueError('invalid_http_status')
    if sum(len(k.encode())+len(v.encode())+4 for k,v in headers) > MAX_ACCEPTED_HEADER_BYTES:
        raise ValueError('accepted_header_budget_exceeded')
    locations = [v for k,v in headers if k.lower() == 'location']
    result = {'http_status': status, 'location_present': bool(locations)}
    if len(locations) > 1:
        raise ValueError('ambiguous_location_headers')
    if status not in (301, 302, 303, 307, 308):
        raise ValueError('expected_redirect_not_returned')
    if not locations:
        raise ValueError('redirect_location_missing')
    location = locations[0]
    result['location_sha256'] = hashlib.sha256(location.encode()).hexdigest()
    if include_policy:
        try:
            target = urljoin(WEIGHT_URL, location)
        except ValueError:
            target = location
        result['redirect_policy'] = assess_transfer_url(target)
        return result
    parsed = urlsplit(urljoin(WEIGHT_URL, location))
    host = parsed.hostname
    if (parsed.scheme != 'https' or not host or len(host) > 253
            or not re.fullmatch(r'[a-z0-9]+(?:[a-z0-9.-]*[a-z0-9])?', host)
            or '..' in host or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.fragment):
        raise ValueError('invalid_redirect_endpoint')
    result.update(redirect_scheme=parsed.scheme, redirect_hostname=host,
                  redirect_port=parsed.port or 443)
    return result


def probe_redirect(approved=False, connection_factory=None, method='HEAD'):
    """Injected connection is for Modal synthetic tests, not alternative origins."""
    if approved is not True:
        raise PermissionError('Separate metadata-only network scope approval required')
    if method not in ('HEAD', 'GET'):
        raise ValueError('Only HEAD or ranged GET metadata supported')
    receipt = {'status': 'redirect_probe_failed', 'method': method,
        'origin_url': WEIGHT_URL, 'requests_attempted': 0, 'redirects_followed': 0,
        'response_body_read_calls': 0, 'checkpoint_body_bytes_read': 0,
        'b2_reads': 0, 'b2_writes': 0, 'model_fits': 0, 'gpu_requested': False,
        'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    started = time.monotonic()
    connection = None
    gate = 'origin_connection'
    try:
        factory = connection_factory or http.client.HTTPSConnection
        connection = factory('huggingface.co', timeout=TIMEOUT_SECONDS)
        origin = urlsplit(WEIGHT_URL)
        gate = 'single_'+method.lower()+'_request'
        receipt['requests_attempted'] = 1
        # stdlib HTTPSConnection: TLS validation, no ambient proxy, no retries,
        # redirects, credentials, GET fallback or response.read calls.
        headers = {'Accept-Encoding': 'identity'}
        if method == 'GET':
            headers['Range'] = 'bytes=0-0'
            receipt['range_header'] = 'bytes=0-0'
        connection.request(method, origin.path, headers=headers)
        gate = 'bounded_header_summary'
        response = connection.getresponse()
        receipt['http_status'] = response.status
        try:
            receipt.update(summarize_headers(response.status, response.getheaders(),
                                              include_policy=method == 'GET'))
        finally:
            response.close()
        receipt['status'] = 'redirect_metadata_observed_endpoint_unverified'
    except Exception as exc:
        # Even parser errors may contain signed URLs: never print exception text.
        receipt.update(gate=gate, error_type=type(exc).__name__,
            error_detail_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception as exc:
                receipt.update(status='redirect_probe_failed', gate='connection_close',
                    error_type=type(exc).__name__,
                    error_detail_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    receipt['elapsed_seconds'] = time.monotonic()-started
    receipt['limitation'] = ('Current '+method+
        ' destination only; Range may affect routing; not proof of prior GET destination or ownership')
    if len(json.dumps(receipt).encode()) > MAX_RECEIPT_BYTES:
        raise ValueError('Receipt cap exceeded')
    return receipt
