"""Offline process/transport/publication fault injection; never real downloads."""
import copy
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import urllib.request

import pytest

from src.models import clay_acceptance_process as module
from src.models.clay_acceptance_process import Progress, TransferTrace, download_once, supervise
from src.utils.clay_acceptance_control import pack, publish, validate


def test_checkpoint_download_one_body_and_safe_journal(monkeypatch, tmp_path):
    body = b'bounded synthetic bytes'
    monkeypatch.setattr(module, 'WEIGHT_BYTES', len(body))
    monkeypatch.setattr(module, 'WEIGHT_SHA', hashlib.sha256(body).hexdigest())
    calls, records = [], []
    class Response(io.BytesIO):
        status = 200
        headers = {'Content-Length': str(len(body))}
        def geturl(self): return module.WEIGHT_URL
    class Opener:
        def open(self, request, timeout):
            calls.append(timeout)
            return Response(body)
    monkeypatch.setattr(urllib.request, 'build_opener', lambda *a: Opener())
    progress = Progress(records.append)
    path = tmp_path/'weight'
    download_once(path, progress, records.append)
    assert path.read_bytes() == body and calls == [60] and progress['weight_verified']
    assert records[0]['stage'] == 'checkpoint_reserved'
    assert progress['weight_bytes_received'] == len(body)
    with pytest.raises(FileExistsError):
        download_once(path, Progress(records.append), records.append)
    assert path.read_bytes() == body and calls == [60]


def test_checkpoint_error_does_not_retry(monkeypatch, tmp_path):
    calls, records = [], []
    def failed(*a, **kw):
        calls.append(1)
        raise ConnectionError('signed-secret-must-not-be-logged')
    monkeypatch.setattr(urllib.request, 'build_opener', lambda *a: SimpleNamespace(open=failed))
    with pytest.raises(ConnectionError): download_once(tmp_path/'weight', Progress(records.append), records.append)
    assert len(calls) == 1 and 'signed-secret' not in json.dumps(records)


def test_safe_http_metadata_no_url_or_credentials():
    records = []
    trace = TransferTrace(records.append)
    request = urllib.request.Request(module.WEIGHT_URL+'?signed=do-not-log')
    trace.https_request(request)
    trace.https_response(request, SimpleNamespace(code=503, headers={'Date': 'Sun, 13 Dec 2026 10:00:00 GMT',
        'Retry-After': '60', 'Set-Cookie': 'do-not-log', 'x-amz-request-id': 'request-123'}))
    text = json.dumps(records)
    assert 'signed=' not in text and 'Set-Cookie' not in text and 'do-not-log' not in text
    assert trace.records[0]['http_status'] == 503 and trace.records[0]['retry_after'] == '60'
    assert trace.records[0]['request_id'] == 'request-123'
    with pytest.raises(PermissionError):
        trace.https_request(urllib.request.Request('https://unapproved.invalid/weight'))


def test_crashed_child_keeps_durable_transfer_bounds_without_restart(monkeypatch, tmp_path):
    import src.utils.isolated_process
    calls = []
    def crashed(command, **kwargs):
        calls.append(command)
        directory = Path(command[-2])
        (directory/'progress.jsonl').write_text(json.dumps(dict(stage='checkpoint_reserved', weight_reserved_bytes=5158764629))+'\n'+
            json.dumps(dict(stage='range_reserved', reserved_bytes=262144, completed_bytes=0))+'\n'+ '{partial')
        return dict(return_code=-6, timed_out=False, log_tail='secret signed-url', log_bytes=17)
    monkeypatch.setattr(src.utils.isolated_process, 'run_process', crashed)
    result, bodies = supervise({'approved': True}, cwd=str(tmp_path))
    assert len(calls) == 1 and result['status'] == 'a1_child_failed'
    assert result['transfer_accounting_final'] is False
    assert result['last_durable_progress']['reserved_bytes'] == 262144
    assert result['last_durable_progress']['weight_reserved_bytes'] == 5158764629
    assert 'log_tail' not in result['child_process']
    assert set(bodies) == {'patch_qc.json', 'embeddings.npz'}


def test_real_child_refuses_unapproved_inputs_before_network():
    result, _ = supervise({'approved': False}, cwd='/root/vizag')
    assert result['status'] == 'a1_child_failed' and result['child_process']['return_code'] != 0
    assert not result['last_durable_progress']


def bundle():
    return pack({'status': 'test'}, {'patch_qc.json': b'[]', 'embeddings.npz': b'test-only'})


def test_create_only_bundle(tmp_path):
    target = tmp_path/'out'
    publish(target, bundle())
    prior = (target/'receipt.json').read_bytes()
    with pytest.raises(FileExistsError): publish(target, bundle())
    assert (target/'receipt.json').read_bytes() == prior


@pytest.mark.parametrize('fault', ['hash', 'filename', 'oversize', 'not_base64'])
def test_bundle_transport_rejected_before_creation(tmp_path, fault):
    b = bundle()
    if fault == 'hash': b['receipt']['artifacts']['patch_qc.json']['sha256'] = '0'*64
    elif fault == 'filename': b['files']['../escape'] = b['files'].pop('patch_qc.json')
    elif fault == 'oversize': b['files']['patch_qc.json'] = 'x'*(((module.MAX_BUNDLE+2)//3)*4+1)
    else: b['files']['patch_qc.json'] = '!invalid!'
    with pytest.raises((ValueError, KeyError)): publish(tmp_path/'out', b)
    assert not (tmp_path/'out').exists()
