"""Offline fault injection for the explicit final-pair 503-only exception."""
import io
from datetime import datetime,timezone
import pytest
from botocore.exceptions import ClientError
from src.datasets.joint_support_inputs import load
from src.datasets.joint_support_retry import RetryFinalPairStore,retry_delay
from src.datasets.joint_support_resume import SCENE
from tests.unit.test_clay_decoder_probe import Client


def setup(failures):
    scope,_,_,_ = load()
    spec = next(s for s in scope['sources'] if s['scene_id'] == SCENE and s['role'] == 'reflectance')
    class Fake(Client):
        def get_object(self,**params):
            self.emit('GetObject',params)
            if failures:
                failure = failures.pop(0)
                if failure: raise failure
            start,end = map(int,params['Range'][6:].split('-'))
            return dict(Body=io.BytesIO(b'x'*(end-start+1)),ContentLength=end-start+1,
                ContentRange=f"bytes {start}-{end}/{spec['bytes']}",VersionId=spec['version_id'],
                ResponseMetadata={'HTTPStatusCode':206})
    client = Fake({}); sleeps = []; events = []
    store = RetryFinalPairStore(client,scope,events.append,sleep=sleeps.append)
    store.heads.add(spec['key']); client.meta.events.register('',store.guard,'')
    return store,client,spec['key'],sleeps,events


def error(status=503,headers=None):
    return ClientError(dict(Error={'Code':'ServiceUnavailable'},ResponseMetadata=dict(
        HTTPStatusCode=status,HTTPHeaders=headers or {})),'GetObject')


def test_transient503_exact_range_recovery_and_cache():
    store,client,key,sleeps,events = setup([error(),error(),None])
    assert store.block(key,481) == b'x'*262144
    assert store.block(key,481) == b'x'*262144
    assert store.get_attempts == 3 and store.extra_attempts == 2
    assert store.reserved_bytes == 3*262144 and store.completed_bytes == 262144
    assert not store.failed and store.first_error is None and sleeps == [1,2]
    assert [r['http_status'] for r in store.logs] == [503,503,206]
    assert len([e for e in events if e['stage'] == 'http503_attempt']) == 2
    assert all(call == client.calls[0] for call in client.calls)
    from src.datasets.joint_support_retry import verify_successful_ranges
    sources = list(store.specs.values())
    accounting = verify_successful_ranges(store.logs,sources)
    assert accounting['handled_http503_attempts'] == 2 and accounting['unique_ranges'] == 1
    assert accounting['reserved_bytes'] == 786432
    import copy
    for fault in ('version','count','status','incomplete','duplicate'):
        rows = copy.deepcopy(store.logs)
        if fault == 'version': rows[0]['version_id'] = 'wrong'
        elif fault == 'count': rows[0]['reserved_bytes'] = 0
        elif fault == 'status': rows[0]['http_status'] = 500
        elif fault == 'incomplete': rows.pop()
        else: rows.append(rows[-1])
        with pytest.raises(ValueError): verify_successful_ranges(rows,sources)


@pytest.mark.parametrize('failure',[error(500),error(403),TimeoutError('network'),ValueError('schema')])
def test_non503_is_immediately_fatal(failure):
    store,client,key,sleeps,_ = setup([failure])
    with pytest.raises(type(failure)): store.block(key,481)
    assert store.failed and len(client.calls) == 1 and not sleeps
    with pytest.raises(PermissionError): store.block(key,481)


def test_third503_is_terminal_without_fourth_attempt():
    store,client,key,sleeps,_ = setup([error(),error(),error()])
    with pytest.raises(ClientError): store.block(key,481)
    assert len(client.calls) == 3 and sleeps == [1,2] and store.failed
    assert store.first_error['http_status'] == 503


@pytest.mark.parametrize('cap',['extra','bytes','gets'])
def test_runwide_caps_stop_before_extra_get(cap):
    store,client,key,_,_ = setup([error()])
    if cap == 'extra': store.extra_attempts = 20
    elif cap == 'bytes': store.reserved_bytes = store.maximum_bytes-262144
    else: store.get_attempts = store.maximum_gets-1
    with pytest.raises((PermissionError,ClientError)): store.block(key,481)
    assert len(client.calls) == 1 and store.failed


@pytest.mark.parametrize('value',['31','invalid','-1'])
def test_unapproved_retry_after_is_terminal(value):
    store,client,key,sleeps,_ = setup([error(headers={'retry-after':value})])
    with pytest.raises(ValueError): store.block(key,481)
    assert store.failed and len(client.calls) == 1 and not sleeps


def test_retry_after_seconds_and_http_date():
    assert retry_delay({'Retry-After':'5'},1) == 5
    now = datetime(2026,12,12,12,0,0,tzinfo=timezone.utc)
    assert retry_delay({'retry-after':'Sat, 12 Dec 2026 12:00:07 GMT'},1,now) == 7
    assert retry_delay({'retry-after':'0'},2) == 2


def test_head503_still_no_retry():
    store,client,key,sleeps,_ = setup([])
    store.heads.clear()
    def head(**params):
        client.emit('HeadObject',params); raise error()
    client.head_object = head
    with pytest.raises(ClientError): store.head(key)
    assert store.failed and len(client.calls) == 1 and not sleeps
