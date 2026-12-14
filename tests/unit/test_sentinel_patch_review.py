import base64
import copy
import hashlib
import io
from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from src.datasets.sentinel_patch_review import RangeStore, pixel_window, measured_config, execute
from src.utils.io import load_config
from src.utils.review_receipt import write_panel_bundle


class Client:
    def __init__(self,body):
        self.body,self.calls,self.streams = body,[],[]
        self.status,self.version,self.truncate = 206,'v',False
    def get_object(self,**kw):
        self.calls.append(kw)
        start,end = map(int,kw['Range'].split('=')[1].split('-'))
        payload = self.body[start:end+1]
        stream = io.BytesIO(payload[:-1] if self.truncate else payload)
        self.streams.append(stream)
        return {'Body':stream,'ContentLength':len(payload),'VersionId':self.version,
                'ContentRange':f'bytes {start}-{end}/{len(self.body)}',
                'ResponseMetadata':{'HTTPStatusCode':self.status}}


def store(body):
    config = copy.deepcopy(load_config('sentinel_patch_review'))
    config['range_block_bytes'] = 1024
    client = Client(body)
    return RangeStore(client,'bucket',[{'key':'fixture.tif','version_id':'v','bytes':len(body)}],config)


def test_seek_read_cache_and_boundedness():
    data = bytes(range(256))*32
    s = store(data)
    with s.opener('fixture.tif') as f:
        f.seek(1000)
        assert f.read(1200) == data[1000:2200]
        count = len(s.logs)
        f.seek(1000)
        assert f.read(1200) == data[1000:2200] and len(s.logs) == count
        f.seek(-5,2)
        assert f.read(10) == data[-5:]
        with pytest.raises(PermissionError): f.read()
        with pytest.raises(ValueError): f.seek(-1)
    assert all(x.closed for x in s.client.streams)


@pytest.mark.parametrize('fault',['ignored_range','version','truncated','bytes','requests'])
def test_transport_rejects_faults_before_unsafe_read(fault):
    s = store(b'a'*3000)
    if fault == 'ignored_range': s.client.status=200
    if fault == 'version': s.client.version='wrong'
    if fault == 'truncated': s.client.truncate=True
    if fault == 'bytes': s.config['maximum_source_bytes']=10
    if fault == 'requests': s.config['maximum_requests']=0
    with pytest.raises((ValueError,RuntimeError)): s.block('fixture.tif',0)
    if fault in ('bytes','requests'): assert not s.client.calls
    assert all(x.closed for x in s.client.streams)


@pytest.mark.parametrize('op',['PutObject','DeleteObject','ListObjectsV2','ListObjectVersions'])
def test_guard_forbids_other_operations(op):
    s = store(b'abc')
    with pytest.raises(PermissionError): s.guard(SimpleNamespace(name=op),{'Bucket':'bucket','Key':'fixture.tif','VersionId':'v'})


def test_guard_rejects_unpinned_and_whole_reads():
    s = store(b'abc')
    for kw in ({'VersionId':'v'},{'VersionId':'bad','Range':'bytes=0-1'}):
        with pytest.raises(PermissionError): s.guard(SimpleNamespace(name='GetObject'),{'Bucket':'bucket','Key':'fixture.tif',**kw})


def test_real_rasterio_opener_reads_windows_not_whole_file():
    data = np.arange(1024*1024,dtype='float32').reshape(1024,1024)
    with MemoryFile() as mem:
        with mem.open(driver='GTiff',width=1024,height=1024,count=1,dtype='float32',
                      crs='EPSG:32644',transform=from_origin(700000,2000000,10,10),
                      tiled=True,blockxsize=256,blockysize=256) as dst:
            dst.write(data,1)
        s = store(mem.read())
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'), rasterio.open('fixture.tif',opener=s.opener) as src:
        actual = src.read(1,window=rasterio.windows.Window(10,10,20,20))
    np.testing.assert_equal(actual,data[10:30,10:30])
    assert s.total < len(s.client.body)//2
    assert all('Range' in c and c['VersionId']=='v' for c in s.client.calls)


def test_pixel_window_and_no_outside():
    t = from_origin(700000,2000000,10,10)
    w = pixel_window([700100,1999400,700600,1999900],t,1000,1000,100)
    assert (w.col_off,w.row_off,w.width,w.height) == (0,0,70,70)
    with pytest.raises(ValueError): pixel_window([0,0,1,1],t,1000,1000,0)


def test_bundle_is_checked_and_create_only(tmp_path):
    body=b'fake-panel'
    result={'receipt':{'cells':[{'panel':'cell.png','bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}]},
            'images':{'cell.png':base64.b64encode(body).decode()}}
    config={'expected_cells':1,'maximum_receipt_bytes':10000,'maximum_output_bytes':10000}
    target=tmp_path/'new'
    bad=copy.deepcopy(result); bad['receipt']['cells'][0]['sha256']='wrong'
    with pytest.raises(ValueError): write_panel_bundle(target,bad,config)
    assert not target.exists()
    write_panel_bundle(target,result,config)
    with pytest.raises(FileExistsError): write_panel_bundle(target,result,config)


def test_measured_block_limit_and_unknown_blocks():
    s=store(b'a'*5000)
    plan={'raster_identities_head_only':list(s.identities.values())}
    preflight={'status':'tile_preflight_complete_no_pixel_decode',
        'rasters':[{'key':'fixture.tif','version_id':'v','tile_ranges':[[1200,1800],[1600,1900]]}],
        'range_receipts':[{'key':'fixture.tif','start':0,'end':100}]}
    config=measured_config(plan,preflight,s.config)
    assert config['maximum_source_bytes']==2048 and config['maximum_requests']==2
    s.config=config
    with pytest.raises(PermissionError): s.block('fixture.tif',3)
    assert not s.client.calls
    preflight['rasters'][0]['version_id']='wrong'
    with pytest.raises(ValueError): measured_config(plan,preflight,s.config)


def test_execution_failure_is_json_not_remote_exception(monkeypatch):
    s=store(b'a'*5000)
    plan={'raster_identities_head_only':list(s.identities.values())}
    preflight={'status':'tile_preflight_complete_no_pixel_decode',
        'rasters':[{'key':'fixture.tif','version_id':'v','tile_ranges':[[1200,1800]]}],
        'range_receipts':[{'key':'fixture.tif','start':0,'end':100}]}
    def fail(*args): raise ValueError('synthetic decode failure')
    monkeypatch.setattr('src.datasets.sentinel_patch_review.run',fail)
    result=execute(s.client,'bucket',plan,preflight,s.config)
    assert result['failure']['error_type']=='ValueError'
    assert result['failure']['completed_range_bytes']==0
