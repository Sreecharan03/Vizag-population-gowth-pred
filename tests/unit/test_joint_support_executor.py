"""Offline executor integration, caps, archive safety and process recovery."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import pytest
from src.datasets.joint_support_inputs import load
from src.datasets.joint_support_executor import JointStore,execute,numeric_masks,SUCCESS
from src.utils.joint_support_control import pack,publish
from tests.unit.test_clay_decoder_probe import Client


def test_pinned_inputs_complete_no_network():
    scope,data,boundary,bodies = load()
    assert len(scope['sources']) == 48 and len(bodies) == 36 and len(boundary) == 32768


@pytest.mark.parametrize('fault',['bytes','gets','heads','unplanned','whole','write','status','version','short'])
def test_exact_transport_denial_and_failure_latch(fault):
    scope,_,_,_ = load(); scope = copy.deepcopy(scope)
    spec = scope['sources'][0]; payload = b'x'*300000; key = spec['key']
    import hashlib
    spec.update(bytes=len(payload),version_id='v1',expected_sha256=hashlib.sha256(payload).hexdigest(),allowed_block_indices=[0,1])
    client = Client({key:payload}); store = JointStore(client,scope)
    client.meta.events.register('',store.guard,'')
    if fault == 'heads': store.head_attempts = 48
    if fault == 'heads':
        with pytest.raises(PermissionError): store.head(key)
        assert len(client.calls) == 0
        return
    store.head(key)
    if fault == 'bytes': store.reserved_bytes = store.maximum_bytes-262144+1
    if fault == 'gets': store.get_attempts = store.maximum_gets
    if fault == 'unplanned': store.allowed[key] = {1}
    if fault in ('whole','write'):
        with pytest.raises(PermissionError): store.guard(SimpleNamespace(name='GetObject' if fault == 'whole' else 'PutObject'),{'Key':key})
    else:
        if fault in ('status','version','short'): client.fault = fault
        with pytest.raises((PermissionError,ValueError)): store.block(key,0)
    count = len(client.calls)
    with pytest.raises(PermissionError): store.block(key,0)
    assert len(client.calls) == count and store.failed


def test_scope_limits_not_arbitrarily_increased():
    scope,_,_,_ = load(); scope['maximum_source_bytes'] += 1
    with pytest.raises(PermissionError): JointStore(Client({}),scope)


@pytest.mark.parametrize('late_failure',[False,True])
def test_full_executor_synthetic_masks_and_cached_real_dw(late_failure):
    scope,data,boundary,bodies = load(); prior = copy.deepcopy(data['prior.json'])
    for row in prior['cell_date_statistics']:
        row.update(valid_pixels=2500,nonfinite_or_nodata_pixels=0,
            scl_counts={str(i):2500 if i == 4 else 0 for i in range(12)})
    if late_failure: prior['cell_date_statistics'][-1]['valid_pixels'] = 2499
    checkpoints = []
    class Store:
        def __init__(self,*args):
            self.cache = {}; self.logs = []; self.reserved_bytes = self.completed_bytes = self.get_attempts = 0
            self.head_attempts = 0; self.rejection = None; self.failed = False
        def guard(self,*args,**kwargs): pass
        def head(self,key): self.head_attempts += 1
        def check(self): pass
        def opener(self,*args): pass
    historical = {r['key']:r for r in data['preflight.json']['rasters']}
    specs = {r['key']:r for r in scope['sources']}
    class Source:
        def __init__(self,key):
            spec = specs[key]; old = historical[key]; self.spec = spec
            self.crs = SimpleNamespace(to_epsg=lambda:32644); self.transform = tuple(old['transform'])
            self.width,self.height = old['width'],old['height']
            self.count = 6 if spec['role'] == 'reflectance' else 1
            self.dtypes = ('float32',)*6 if self.count == 6 else ('uint8',)
            self.nodata = -9999 if self.count == 6 else 0
            self.descriptions = ('B02','B03','B04','B08','B11','B12') if self.count == 6 else ('SCL',)
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def tags(self): return dict(scene_id=self.spec['scene_id'],contract_version='3.3.2')
        def read(self,**kwargs): return np.full((self.count,54,54),.2 if self.count == 6 else 4,dtype=self.dtypes[0])
    with patch('src.datasets.joint_support_executor.JointStore',Store),patch('rasterio.open',lambda key,**kwargs:Source(key)):
        receipt,files = execute(Client({}),scope,data['plan.json'],data['preflight.json'],prior,
            data['preprocessing.yaml'],boundary,bodies,approved=True,
            checkpoint=lambda lock,mask:checkpoints.append((lock,mask)))
    if late_failure:
        assert receipt['status'] != SUCCESS and checkpoints[-1][0]['completed_scenes'] == 23
        assert len(checkpoints[-1][0]['records']) == 276 and checkpoints[-1][0]['partial'] is True
        return
    assert len(checkpoints) == 24
    assert receipt['status'] == SUCCESS and receipt['mask_records'] == 288
    arrays = numeric_masks(files['sentinel_support_masks.npz'])
    assert arrays['valid'].all()
    summary = json.loads(files['summary.json'])
    assert len(summary['cases']) == 12
    assert all(c['support_curve'][3]['common_all_epochs_pixels'] == 2500 for c in summary['cases'])


def test_numeric_archive_guards():
    arrays = {n:np.zeros((12,3,8,50,50),dtype='uint8' if n == 'scl' else 'bool') for n in ('valid','finite','scl')}
    stream = io.BytesIO(); np.savez_compressed(stream,**arrays)
    assert numeric_masks(stream.getvalue())['valid'].shape == (12,3,8,50,50)
    arrays['valid'] = np.zeros((1,),dtype=object)
    stream = io.BytesIO(); np.savez_compressed(stream,**arrays)
    with pytest.raises(ValueError): numeric_masks(stream.getvalue())


def test_create_only_output_and_corruption(tmp_path):
    bundle = pack(dict(status='failed'),{})
    publish(tmp_path/'output',bundle)
    with pytest.raises(FileExistsError): publish(tmp_path/'output',bundle)
    with pytest.raises(ValueError): pack(dict(status='failed'),{'../bad':b'x'})
    with pytest.raises(ValueError): pack(dict(status=SUCCESS),{})


def test_malicious_npy_shape_refused_before_numpy_allocation(monkeypatch):
    import zipfile
    archive = io.BytesIO()
    with zipfile.ZipFile(archive,'w') as target:
        for name in ('valid','finite','scl'):
            payload = io.BytesIO()
            np.lib.format.write_array_header_1_0(payload,dict(descr='|u1',fortran_order=False,shape=(2**60,)))
            target.writestr(name+'.npy',payload.getvalue())
    def forbidden(*args,**kwargs): raise AssertionError('Allocation must not happen')
    monkeypatch.setattr(np,'load',forbidden)
    with pytest.raises(ValueError,match='header/length'): numeric_masks(archive.getvalue())


def test_checkpoint_recovery_ignores_uncommitted_files_and_detects_corruption(tmp_path):
    from src.datasets.joint_support_checkpoints import save,recover
    arrays = {n:np.zeros((12,3,8,50,50),dtype='uint8' if n == 'scl' else 'bool') for n in ('valid','finite','scl')}
    stream = io.BytesIO(); np.savez_compressed(stream,**arrays)
    lock = dict(completed_scenes=1,expected_scenes=24,records=[{}]*12,partial=True)
    save(tmp_path,lock,stream.getvalue())
    (tmp_path/'scene-02.npz').write_bytes(b'incomplete-uncommitted')
    result,files = recover(tmp_path)
    assert result == dict(completed_scenes=1,scientific_completion=False)
    assert len(json.loads(files['source-lock.json'])['records']) == 12
    with pytest.raises(FileExistsError): save(tmp_path,lock,stream.getvalue())
    (tmp_path/'scene-01.npz').write_bytes(b'corrupted')
    with pytest.raises(ValueError,match='hash'): recover(tmp_path)


def test_first_transport_cause_survives_native_eof_and_does_not_leak_message():
    from tests.unit.test_clay_decoder_probe import transport_fixture
    client,store = transport_fixture(); store.head('synthetic.tif'); client.fault = 'connection'
    with store.opener('synthetic.tif') as source:
        assert source.read(10) == b''
    assert store.first_error['error_type'] == 'ConnectionError'
    assert store.first_error['stage'] == 'GetObject'
    assert 'message' not in store.first_error and 'message_sha256' in store.first_error
    first = copy.deepcopy(store.first_error)
    store.capture_error(RuntimeError('not the first failure'),'native')
    assert store.first_error == first


@pytest.mark.parametrize('crash',[False,True])
def test_supervisor_preserves_failure_receipt_and_crash_accounting(monkeypatch,tmp_path,crash):
    from src.utils import isolated_process
    from src.datasets.joint_support_process import supervise
    def fake(command,*,cwd,timeout_seconds):
        directory = Path(command[-2]); assert timeout_seconds == 1680
        latest = dict(reserved_bytes=262144,completed_bytes=100,range_get_attempts=1,head_attempts=1)
        (directory/'progress.jsonl').write_text(json.dumps(latest)+'\n'+'{partial')
        if not crash: (directory/'result.json').write_text(json.dumps(pack(dict(status='failed'),{})))
        return dict(return_code=-6 if crash else 0,timed_out=False,log_bytes=0,log_tail='')
    monkeypatch.setattr(isolated_process,'run_process',fake)
    result = supervise(cwd=tmp_path)
    assert result['receipt']['status'] != SUCCESS
    if crash:
        assert result['receipt']['reserved_payload_upper_bound'] == 262144
        assert result['receipt']['completed_payload_lower_bound'] == 100
        assert result['receipt']['transfer_accounting_final'] is False
