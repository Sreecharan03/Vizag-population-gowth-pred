"""Explicitly approved 503-only exception, restricted to the final pinned pair.

The original DecoderStore and FinalPairStore remain fail-on-first-error.
"""
import hashlib
import math
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from src.datasets.clay_decoder_probe import BLOCK_BYTES
from src.datasets.joint_support_resume import FinalPairStore
from src.datasets.transport_diagnostics import utc_now, attempt_diagnostics, assert_no_sdk_retry


def verify_successful_ranges(rows,sources):
    """Independent receipt accounting: every failed attempt remains charged."""
    from src.datasets.joint_support_resume import SCENE
    specs = {s['key']:s for s in sources if s['scene_id'] == SCENE}
    if len(specs) != 2: raise ValueError('Expected exact final source pair')
    groups = {}; reserved = completed = failures = 0
    for row in rows:
        if row['key'] not in specs: raise ValueError('Read outside final pair')
        spec = specs[row['key']]; index = row['start']//BLOCK_BYTES
        length = min(BLOCK_BYTES,spec['bytes']-row['start'])
        token = (row['key'],index); group = groups.setdefault(token,[])
        if (index not in spec['allowed_block_indices'] or row['start'] != index*BLOCK_BYTES
                or row['end'] != row['start']+length-1 or length <= 0
                or row['version_id'] != spec['version_id'] or row['reserved_bytes'] != length
                or row.get('range_attempt') != len(group)+1 or len(group) >= 3
                or (group and group[-1]['http_status'] != 503)):
            raise ValueError('Attempt outside approved exact-range sequence')
        status = row.get('http_status')
        if status == 503:
            if row['completed_bytes'] != 0 or not 1 <= row.get('retry_delay_seconds',0) <= 30:
                raise ValueError('Invalid handled503 receipt')
            failures += 1
        elif status == 206:
            if row['completed_bytes'] != length or len(row.get('sha256','')) != 64:
                raise ValueError('Incomplete successful range receipt')
            completed += length
        else: raise ValueError('Non503 error in success receipt')
        reserved += length; group.append(row)
    if (any(g[-1]['http_status'] != 206 for g in groups.values()) or failures > 20
            or len(rows) > 214 or reserved > 55889211 or len(groups) > 194 or completed > 50646331):
        raise ValueError('Unresolved range or approved accounting ceiling exceeded')
    return dict(reserved_bytes=reserved,completed_bytes=completed,range_get_attempts=len(rows),
        unique_ranges=len(groups),handled_http503_attempts=failures)


def retry_delay(headers, attempt, now=None):
    value = next((v for k,v in headers.items() if k.lower() == 'retry-after'),None)
    delay = 2**(attempt-1)
    if value is not None:
        try:
            text = str(value).strip()
            if text.isdigit(): requested = float(text)
            else:
                date = parsedate_to_datetime(text)
                if date.tzinfo is None: raise ValueError('Retry-After must include timezone')
                requested = max(0,(date-(now or datetime.now(timezone.utc))).total_seconds())
            if not math.isfinite(requested) or requested > 30:
                raise ValueError('Retry-After outside approved 30second ceiling')
            delay = max(delay,requested)
        except (TypeError,OverflowError) as exc:
            raise ValueError('Invalid Retry-After') from exc
    return delay


class RetryFinalPairStore(FinalPairStore):
    maximum_bytes = 55889211
    maximum_gets = 214

    def __init__(self,client,scope,observer=None,*,sleep=time.sleep):
        # Validate the original unique-range envelope before enlarging only
        # the explicitly approved failed-attempt allowance.
        self.maximum_bytes,self.maximum_gets = 50646331,194
        super().__init__(client,scope,observer)
        self.maximum_bytes,self.maximum_gets = 55889211,214
        self.extra_attempts = 0
        self.sleep = sleep

    def block(self,key,index):
        self.check()
        if key not in self.heads or index not in self.allowed.get(key,set()):
            return super().block(key,index)  # unchanged sticky denial
        token = (key,index)
        if token in self.cache: return self.cache[token]
        spec = self.specs[key]
        start,end = index*BLOCK_BYTES,min((index+1)*BLOCK_BYTES,spec['bytes'])-1
        length = end-start+1
        for attempt in range(1,4):
            response = None
            try:
                if (length <= 0 or self.reserved_bytes+length > self.maximum_bytes
                        or self.get_attempts >= self.maximum_gets
                        or (attempt > 1 and self.extra_attempts >= 20)):
                    raise PermissionError('Approved 503 byte/request/retry ceiling reached')
                if attempt > 1: self.extra_attempts += 1
                self.reserved_bytes += length; self.get_attempts += 1
                log = dict(key=key,version_id=spec['version_id'],start=start,end=end,
                    reserved_bytes=length,completed_bytes=0,range_attempt=attempt)
                self.logs.append(log); self.observe('range_reserved')
                params = dict(Bucket=self.scope['bucket'],Key=key,VersionId=spec['version_id'],
                    Range=f'bytes={start}-{end}')
                # Do not use the default sticky-error request for an eligible
                # service response. No fatal latch is ever cleared here.
                self.pending = ('GetObject',params)
                started,clock = utc_now(),time.monotonic()
                self.last_diagnostics = None
                try:
                    response = self.client.get_object(**params)
                    self.last_diagnostics = attempt_diagnostics(response,started,clock)
                    log.update(self.last_diagnostics)
                    assert_no_sdk_retry(self.last_diagnostics)
                except Exception as exc:
                    if self.last_diagnostics is None:
                        self.last_diagnostics = attempt_diagnostics(exc,started,clock)
                        log.update(self.last_diagnostics)
                    details = getattr(exc,'response',{})
                    meta = details.get('ResponseMetadata',{}) if isinstance(details,dict) else {}
                    status = meta.get('HTTPStatusCode')
                    if status != 503 or self.failed: raise
                    log.update(http_status=503,error_type=type(exc).__name__,
                        message_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
                    # Persist even the terminal 503 before limit/header checks.
                    if self.observer is not None:
                        self.observer(dict(stage='http503_attempt',range_receipt=dict(log),
                            reserved_bytes=self.reserved_bytes,completed_bytes=self.completed_bytes,
                            range_get_attempts=self.get_attempts,head_attempts=self.head_attempts))
                    if attempt == 3 or self.extra_attempts >= 20: raise
                    delay = retry_delay(meta.get('HTTPHeaders',{}),attempt)
                    log['retry_delay_seconds'] = delay
                    self.sleep(delay)
                    continue
                finally:
                    self.pending = None
                log['http_status'] = response.get('ResponseMetadata',{}).get('HTTPStatusCode')
                if (log['http_status'] != 206 or response.get('VersionId') != spec['version_id']
                        or response.get('ContentLength') != length
                        or response.get('ContentRange') != f"bytes {start}-{end}/{spec['bytes']}"):
                    raise ValueError('Decoder range response mismatch')
                body = response['Body'].read(length)
                log['completed_bytes'] = len(body); self.completed_bytes += len(body)
                self.observe('range_completed')
                if len(body) != length: raise ValueError('Truncated decoder block')
                log['sha256'] = hashlib.sha256(body).hexdigest()
                self.cache[token] = body
                return body
            except Exception as exc:
                self.capture_error(exc,'GetObject_or_range_validation')
                self.failed = True; self.observe('transport_failed')
                raise
            finally:
                if response is not None:
                    try: response['Body'].close()
                    except Exception as exc:
                        self.capture_error(exc,'response_close'); self.failed = True
                        self.observe('transport_failed'); raise
