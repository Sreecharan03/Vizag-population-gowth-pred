import numpy as np
import pytest
from src.datasets.sentinel_individual_panels import mask_patch,render,execute
from src.preprocessing.scl_mask import MaskPolicy,build_valid_mask
from src.utils.io import load_config


def policy(): return MaskPolicy.from_mapping(load_config('preprocessing')['mask'])


def test_mask_matches_production_policy_and_keeps_inputs():
    ref=np.full((6,12,12),.2,dtype='float32');scl=np.full((12,12),4,dtype='uint8')
    scl[5,5]=9;scl[0,0]=6;scl[11,11]=0;ref[:,8,8]=-9999
    original=ref.copy();classes=scl.copy()
    valid,finite=mask_patch(ref,scl,policy())
    expected,_=build_valid_mask(scl,policy(),reflectance_valid=finite)
    np.testing.assert_array_equal(valid,expected)
    assert not valid[5,7] and valid[5,8] and not valid[8,8]
    np.testing.assert_array_equal(ref,original);np.testing.assert_array_equal(scl,classes)


def test_halo_retains_cloud_dilation_into_display_edge():
    ref=np.full((6,12,12),.2,dtype='float32');scl=np.full((12,12),4,dtype='uint8')
    scl[5,1]=9
    valid,_=mask_patch(ref,scl,policy())
    assert not valid[5,2] and not valid[5,3] and valid[5,4]


@pytest.mark.parametrize('fault',['shape','class'])
def test_bad_scene_patch_rejected(fault):
    ref=np.ones((6,4,4),dtype='float32');scl=np.full((4,4),4,dtype='uint8')
    if fault=='shape': ref=ref[:3]
    else: scl[0,0]=255
    with pytest.raises(ValueError): mask_patch(ref,scl,policy())


def test_render_produces_png_without_changing_observations():
    scene={'reflectance':np.full((6,12,12),.2,dtype='float32'),'scl':np.full((12,12),4,dtype='uint8'),
        'valid':np.ones((12,12),dtype=bool),'finite':np.ones((12,12),dtype=bool),
        'inner_box':[2,2,8,8],'date':'2020-01-01','valid_fraction':1.0}
    body=render({'grid_id':'fixture','group':'stable'},2020,[scene]*8)
    assert body.startswith(b'\x89PNG') and len(body)>10000
    np.testing.assert_array_equal(scene['reflectance'],np.full((6,12,12),.2,dtype='float32'))


def test_failure_stays_plain_json_before_io():
    result=execute(None,'bucket',{}, {'execution_approved':False}, {})
    assert result['failure']['error_type']=='PermissionError'
    assert result['failure']['reserved_bytes']==0
