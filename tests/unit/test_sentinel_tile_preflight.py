import copy
import io
import struct
from types import SimpleNamespace

import numpy as np
import pytest
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from src.datasets.sentinel_tile_preflight import primary_tags,tile_plan,merge_ranges,run
from src.utils.io import load_config


def fixture():
    config=copy.deepcopy(load_config('sentinel_tile_preflight'))
    with MemoryFile() as mem:
        with mem.open(driver='GTiff',width=1024,height=1024,count=1,dtype='uint8',
                crs='EPSG:32644',transform=from_origin(700000,2000000,10,10),
                tiled=True,blockxsize=256,blockysize=256) as dst:
            dst.write(np.zeros((1,1024,1024),dtype='uint8'))
        body=mem.read()
    return config,body,{'key':'fixture.tif','bytes':len(body),'version_id':'v'}


def test_real_tiff_metadata_and_deduplicated_tiles():
    config,body,spec=fixture()
    tags=primary_tags(io.BytesIO(body),config)
    assert tags[322]==[256] and tags[256]==[1024]
    cells=[{'grid_id':'one','footprint_bounds_m':[700100,1999400,700600,1999900]},
           {'grid_id':'two','footprint_bounds_m':[700200,1999300,700700,1999800]}]
    result=tile_plan(tags,cells,spec,config)
    assert result['unique_required_tiles']==1
    assert result['required_compressed_tile_bytes']==256*256
    assert result['aligned_block_bytes']>=result['required_compressed_tile_bytes']


@pytest.mark.parametrize('fault',['order','version','truncated','entry_limit'])
def test_bad_headers_fail(fault):
    c,b,s=fixture()
    if fault=='order': b=b'XX'+b[2:]
    if fault=='version': b=b[:2]+struct.pack('<H',99)+b[4:]
    if fault=='truncated': b=b[:12]
    if fault=='entry_limit': c['maximum_ifd_entries']=1
    with pytest.raises(ValueError): primary_tags(io.BytesIO(b),c)


@pytest.mark.parametrize('fault',['count','crs','extent','missing','planar'])
def test_tile_contract_rejected(fault):
    c,b,s=fixture(); t=primary_tags(io.BytesIO(b),c)
    if fault=='count': t[325]=[]
    if fault=='crs': t[34735]=[1,1,0,0]
    if fault=='extent': s['bytes']=1
    if fault=='missing': del t[322]
    if fault=='planar': t[284]=[3]
    with pytest.raises(ValueError): tile_plan(t,[{'grid_id':'one','footprint_bounds_m':[700100,1999400,700600,1999900]}],s,c)


def test_ranges_are_merged_without_double_count():
    assert merge_ranges([[5,10],[1,6],[20,21],[22,23]])==[[1,10],[20,23]]


def test_failure_returns_plain_json_evidence():
    c,b,s=fixture(); c.update(expected_sources=1,expected_cells=1)
    class Client:
        meta=SimpleNamespace(events=SimpleNamespace(register=lambda *a:None))
        def head_object(self,**kwargs): raise ConnectionError('synthetic HEAD failure')
    result=run(Client(),'bucket',{'raster_identities_head_only':[s],'selection':{'selected':[{}]}},c)
    assert result['status']=='tile_preflight_failed'
    assert result['source_bytes_read']==result['completed_range_bytes']==0
    assert result['error_type']=='ConnectionError' and result['last_source']=='fixture.tif'
