"""Safe per-request B2/S3 diagnostics: allowlisted response metadata only.

Records what is needed to diagnose or escalate a service error (server request
IDs, server Date, Retry-After, local UTC start time and duration, SDK retry
count) and nothing else. No request headers, URLs, messages, cookies, user
metadata or credentials are read. Values failing a strict length/charset check
are dropped and counted, never truncated into the receipt.
"""
import re
import time
from datetime import datetime, timezone

SAFE_VALUE = re.compile(r'[A-Za-z0-9+/=:,._ -]{1,256}')
HEADERS = {'date': 'response_date', 'retry-after': 'retry_after',
           'x-amz-request-id': 'request_id', 'x-amz-id-2': 'host_id'}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def response_diagnostics(source):
    """Extract allowlisted fields from a boto3 response dict or ClientError."""
    response = source if isinstance(source, dict) else getattr(source, 'response', None)
    meta = response.get('ResponseMetadata') if isinstance(response, dict) else None
    meta = meta if isinstance(meta, dict) else {}
    headers = meta.get('HTTPHeaders')
    headers = {str(k).lower(): v for k, v in headers.items()} if isinstance(headers, dict) else {}
    values = {out: headers[name] for name, out in HEADERS.items() if name in headers}
    # botocore copies x-amz-request-id/x-amz-id-2 into RequestId/HostId.
    for key, out in (('RequestId', 'request_id'), ('HostId', 'host_id')):
        if key in meta: values.setdefault(out, meta[key])
    result, dropped = {}, 0
    for out, value in values.items():
        safe = value if isinstance(value, str) and SAFE_VALUE.fullmatch(value) else None
        dropped += safe is None
        result[out] = safe
    retries = meta.get('RetryAttempts')
    result['sdk_retry_attempts'] = retries if type(retries) is int and retries >= 0 else None
    if dropped: result['unsafe_values_dropped'] = dropped
    return result


def attempt_diagnostics(source, started_utc, started_clock):
    return dict(response_diagnostics(source), request_started_utc=started_utc,
                request_seconds=round(time.monotonic()-started_clock, 6))


def assert_no_sdk_retry(diagnostics):
    """SDK retries are configured off; a reported retry is a hidden extra request."""
    if diagnostics.get('sdk_retry_attempts') not in (None, 0):
        raise PermissionError('SDK reported a hidden retry; request accounting invalid')
