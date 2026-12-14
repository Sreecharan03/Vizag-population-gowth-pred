import numpy as np
import pytest
from src.models.clay_batch_parity import compare,chunks,seasonal,select_batch,ATOL,RTOL


def test_original_tolerance_is_fixed_and_failure_is_quantified():
    assert ATOL==RTOL==1e-5
    result=compare(np.array([0.,.001]),np.zeros(2))
    assert not result['passed'] and result['exceeding_values']==1
    assert result['maximum_tolerance_ratio']==100


@pytest.mark.parametrize('actual,reference',[(np.zeros(2),np.zeros(3)),(np.array([np.nan]),np.zeros(1)),(np.array([]),np.array([]))])
def test_invalid_parity_inputs_fail(actual,reference):
    with pytest.raises(ValueError):compare(actual,reference)


def test_relative_tolerance_has_same_reference_direction_as_numpy():
    a=np.array([1.,1000.,0.]);b=np.array([1.00001,1000.001,.000001])
    assert compare(a,b)['passed']==bool(np.allclose(a,b,atol=1e-5,rtol=1e-5))


def test_chunk_boundaries_do_not_reorder_or_omit_patches():
    p=np.stack([np.full((6,128,128),i,np.float32) for i in range(7)])
    v=np.ones((7,128,128),bool)
    def encode(encoder,pixels,torch,device):
        return np.stack([np.full((257,1024),a[0,0,0],np.float32) for a in pixels])
    for size in (1,2,4,8,16,32,64):
        result=chunks(p,v,None,None,size,encode_function=encode)
        assert result.shape==(7,2048) and np.array_equal(result[:,0],np.arange(7))


def test_season_mean_uses_only_the_matching_cell_and_four_dates():
    x=np.arange(7,dtype=np.float32)[:,None]*np.ones((7,2048),np.float32)
    result=seasonal(x,[0,1,0,1,0,1,0],2)
    assert set(result)=={0} and np.array_equal(result[0],np.full(2048,3.,np.float32))


def test_selection_uses_all_engineering_gates_not_model_scores():
    rows=[dict(size=1,all_date_vectors_passed=True,all_season_means_passed=True,permutation_passed=True),
          dict(size=8,all_date_vectors_passed=True,all_season_means_passed=False,permutation_passed=True),
          dict(size=4,all_date_vectors_passed=True,all_season_means_passed=True,permutation_passed=True)]
    assert select_batch(rows)==4
    with pytest.raises(ValueError):select_batch(rows[1:2])
