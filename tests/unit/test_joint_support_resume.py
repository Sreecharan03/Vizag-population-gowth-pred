"""Offline final-pair identity, probe-first, cache and checkpoint-merging tests."""
import copy
import io
import json
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import pytest
from botocore.exceptions import ClientError
from src.datasets.joint_support_inputs import load
from src.datasets.joint_support_resume import load_resume,validate_partial,FinalPairStore,SCENE
from src.datasets.joint_support_executor import execute,numeric_masks,SUCCESS
from tests.unit.test_clay_decoder_probe import Client


def test_real_checkpoint_reuses_exact276_bound_records():
    scope,data,_,_ = load(); seed = load_resume(scope,data)
    assert len(seed['records']) == 276 and len(seed['dates'][2024]) == 7
    assert not seed['arrays']['valid'][:,2,7].any()


@pytest.mark.parametrize('fault',['date','index','duplicate','scope','policy','incomplete','mask','placeholder'])
def test_partial_identity_drift_rejected(fault):
    scope,data,_,_ = load(); seed = load_resume(scope,data)
    from pathlib import Path
    receipt = json.loads(Path('/opt/vizag-joint-resume/receipt.json').read_bytes())
    lock = copy.deepcopy(seed['lock']); body = seed['mask_body']
    if fault == 'date': lock['dates']['2024'][0] = 'wrong'
    if fault == 'index': lock['records'][0]['array_index'] = [1,0,0]
    if fault == 'duplicate': lock['records'][1] = lock['records'][0]
    if fault == 'scope': lock['scope']['sources'][0]['version_id'] = 'wrong'
    if fault == 'policy': lock['mask_configuration']['dilation_radius_pixels'] = 0
    if fault == 'incomplete': lock['completed_scenes'] = 22
    if fault in ('mask','placeholder'):
        arrays = {n:a.copy() for n,a in seed['arrays'].items()}
        if fault == 'placeholder': arrays['scl'][0,2,7,0,0] = 4
        else: arrays['scl'][0,0,0,0,0] = (int(arrays['scl'][0,0,0,0,0])+1)%12
        stream = io.BytesIO(); np.savez_compressed(stream,**arrays); body = stream.getvalue()
    with pytest.raises(ValueError): validate_partial(scope,data,receipt,lock,body)


@pytest.mark.parametrize('service_failure',[False,True])
def test_probe_is_first_get_and_no_repeat_or_extra_cached_download(service_failure):
    scope,_,_,_ = load(); spec = next(s for s in scope['sources'] if s['scene_id'] == SCENE and s['role'] == 'reflectance')
    class ProbeClient(Client):
        def head_object(self,**params):
            self.emit('HeadObject',params)
            return dict(ContentLength=spec['bytes'],VersionId=spec['version_id'],
                Metadata={'sha256':spec['expected_sha256']},ResponseMetadata={'HTTPStatusCode':200})
        def get_object(self,**params):
            self.emit('GetObject',params)
            if service_failure: raise ClientError({'Error':{'Code':'ServiceUnavailable'},'ResponseMetadata':{'HTTPStatusCode':503}},'GetObject')
            start,end = map(int,params['Range'][6:].split('-'))
            return dict(Body=io.BytesIO(b'x'*(end-start+1)),ContentLength=end-start+1,
                ContentRange=f"bytes {start}-{end}/{spec['bytes']}",VersionId=spec['version_id'],ResponseMetadata={'HTTPStatusCode':206})
    client = ProbeClient({}); store = FinalPairStore(client,scope)
    client.meta.events.register('',store.guard,'')
    assert set(store.specs) == {s['key'] for s in scope['sources'] if s['scene_id'] == SCENE}
    if service_failure:
        with pytest.raises(ClientError): store.probe()
        assert store.first_error['http_status'] == 503 and store.get_attempts == 1
        with pytest.raises(PermissionError): store.block(spec['key'],481)
    else:
        store.probe(); assert store.block(spec['key'],481) == b'x'*262144
        with pytest.raises(PermissionError): store.probe()
    assert len(client.calls) == 2 and client.calls[1][1]['Range'] == 'bytes=126091264-126353407'
    assert store.maximum_bytes == 50646331 and store.maximum_gets == 194 and store.maximum_heads == 2


def test_resume_synthetic_final_pair_preserves_all_previous_masks():
    scope,data,boundary,bodies = load(); seed = load_resume(scope,data); prior = copy.deepcopy(data['prior.json'])
    for row in prior['cell_date_statistics']:
        if row['scene_id'] == SCENE:
            row.update(valid_pixels=2500,nonfinite_or_nodata_pixels=0,scl_counts={str(i):2500 if i == 4 else 0 for i in range(12)})
    operations = []
    class Store:
        def __init__(self,*args):
            self.cache = {}; self.logs = []; self.reserved_bytes = self.completed_bytes = self.get_attempts = 0
            self.head_attempts = 0; self.rejection = None; self.failed = False; self.heads = set()
        def guard(self,*args,**kwargs): pass
        def probe(self): operations.append('probe')
        def head(self,key): self.heads.add(key); self.head_attempts = len(self.heads)
        def check(self): pass
        def opener(self,*args): pass
    historical = {r['key']:r for r in data['preflight.json']['rasters']}
    specs = {r['key']:r for r in scope['sources']}
    class Source:
        def __init__(self,key):
            assert specs[key]['scene_id'] == SCENE; operations.append(key); self.spec = specs[key]
            old = historical[key]; self.transform = tuple(old['transform']); self.width,self.height = old['width'],old['height']
            self.crs = SimpleNamespace(to_epsg=lambda:32644); self.count = 6 if self.spec['role'] == 'reflectance' else 1
            self.dtypes = ('float32',)*6 if self.count == 6 else ('uint8',); self.nodata = -9999 if self.count == 6 else 0
            self.descriptions = ('B02','B03','B04','B08','B11','B12') if self.count == 6 else ('SCL',)
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def tags(self): return dict(scene_id=SCENE,contract_version='3.3.2')
        def read(self,**kwargs): return np.full((self.count,54,54),.2 if self.count == 6 else 4,dtype=self.dtypes[0])
    with patch('src.datasets.joint_support_resume.FinalPairStore',Store),patch('rasterio.open',lambda key,**kwargs:Source(key)):
        receipt,files = execute(Client({}),scope,data['plan.json'],data['preflight.json'],prior,
            data['preprocessing.yaml'],boundary,bodies,approved=True,resume=seed)
    assert receipt['status'] == SUCCESS and receipt['mask_records'] == 288
    assert operations[0] == 'probe' and len(operations) == 3 and receipt['head_attempts'] == 2
    merged = numeric_masks(files['sentinel_support_masks.npz'])
    for n in merged:
        assert np.array_equal(merged[n][:,:2],seed['arrays'][n][:,:2])
        assert np.array_equal(merged[n][:,2,:7],seed['arrays'][n][:,2,:7])
    assert len(json.loads(files['source-lock.json'])['records']) == 288
