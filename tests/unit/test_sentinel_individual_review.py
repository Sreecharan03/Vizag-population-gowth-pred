import copy
import pytest
from src.datasets.sentinel_individual_review import select_sources


def fixture():
    rows=[]; provenance=[]
    for year in [2018,2020,2022,2024]:
        names=[]
        for day in range(1,9):
            name=f'S2A_MSIL2A_{year}01{day:02d}T050000_N0500_R076_T44QQE_20250101T000000'
            names.append(name)
            rows.append({'scene_id':name,'epoch':year,'remote_reopen_validated':True,
                'outputs':{role:{'key':f'vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/{year}/{name}_{role}.tif',
                    'bytes':100,'sha256':'a'*64} for role in ['reflectance','scl']}})
        if year!=2018: provenance.append({'year':year,'sentinel_scenes':names})
    return rows,{'provenance':provenance}


def test_exact_scene_selection_and_chronology():
    rows,plan=fixture()
    actual=select_sources(list(reversed(rows)),plan)
    assert len(actual)==48
    assert {s['epoch'] for s in actual}=={2020,2022,2024}
    assert [s['acquisition'] for s in actual]==sorted(s['acquisition'] for s in actual)


@pytest.mark.parametrize('fault',['duplicate','epoch','key','hash','validation','count'])
def test_scene_contract_rejects_faults(fault):
    rows,plan=fixture(); rows=copy.deepcopy(rows)
    if fault=='duplicate': rows[-1]=rows[-2]
    if fault=='epoch': rows[-1]['epoch']=2020
    if fault=='key': rows[-1]['outputs']['scl']['key']='unapproved'
    if fault=='hash': rows[-1]['outputs']['scl']['sha256']='bad'
    if fault=='validation': rows[-1]['remote_reopen_validated']=False
    if fault=='count': rows.pop()
    with pytest.raises(ValueError): select_sources(rows,plan)
