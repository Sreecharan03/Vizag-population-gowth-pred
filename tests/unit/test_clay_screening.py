"""Offline gates for the delegated controlled screen, using synthetic examples."""
import copy
import io
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.datasets.clay_screening_io import specs_from_audit, check_header, get_small, store_for
from src.models.clay_screening_features import cutout, aggregate_year, cohort_and_context, MEANS, SUPPORT
from src.models.clay_screening_eval import operating_metrics, bootstrap, memberships, select
from tests.unit.test_clay_decoder_probe import Client, tiff_scope


def spec(): return json.loads(Path('configs/clay_screening.json').read_bytes())


def test_audit_pins_two_predictor_epochs_only():
    audit=json.loads(Path('/opt/vizag-screen/audit.json').read_bytes())
    sources,composites=specs_from_audit(audit)
    assert len(sources)==32 and len(composites)==2
    assert {s['epoch'] for s in sources}=={2018,2020}
    assert all('2024/' not in s['key'] for s in sources)


def test_source_role_and_missing_identity_fail_closed():
    audit=json.loads(Path('/opt/vizag-screen/audit.json').read_bytes())
    row=next(r for r in audit['audit']['checked_identities'] if '/scene_stacks/contract-3.3.2/2018/' in r['key'])
    row['version_id']=''
    with pytest.raises(ValueError): specs_from_audit(audit)


def test_array_padding_cannot_wrap_negative_offsets():
    data=np.ones((6,100,100),np.float32)
    out,extent=cutout(data,dict(col_off=-20,row_off=-10),-9999.)
    assert out.shape==(6,132,132) and extent.sum()==10000
    assert (out[:,:10]==-9999.).all() and (out[:,:,:20]==-9999.).all()


def test_season_mean_uses_only_accepted_dates_and_abstains():
    a=np.zeros((2,8,2048),np.float32);a[0,:4]=np.arange(4)[:,None]
    accepted=np.zeros((2,8),bool);accepted[0,:4]=True;accepted[1,:3]=True
    valid,means=aggregate_year(a,accepted)
    assert valid.tolist()==[True,False] and means.shape==(1,2048)
    assert np.array_equal(means[0],np.full(2048,1.5,np.float32))


def test_research_operating_rule_is_rank_based_not_accuracy():
    y=np.array([1,0,0,0,0,0,0,0,0,1]);p=np.linspace(1,0,10)
    result=operating_metrics(y,p)
    assert result['flagged']==1 and result['tp']==1 and result['recall']==.5


def synthetic_cohort():
    f=[];l=[]
    for epoch in (2018,2020):
        for e in range(6):
            for n in range(6):
                grid=f'EPSG32644_E{1400+e}_N{3900+n}'
                f.append(dict(grid_id=grid,epoch=epoch,aoi_fraction=1.,elevation_mean_m=20.,slope_mean_degrees=3.,
                              **{c:.2 for c in MEANS},**{c:1. for c in SUPPORT}))
                l.append(dict(grid_id=grid,start_epoch=epoch,end_epoch=epoch+2,built_fraction_t1=.2,
                              built_fraction_t2=.4 if (e+n)%2 else .2,built_evidence_t1=True,built_evidence_t2=True,
                              water_evidence_t1=True,water_fraction_t1=0.))
    return pd.DataFrame(f),pd.DataFrame(l)


def test_issuance_and_spatial_features_do_not_use_endpoint_values():
    f,l=synthetic_cohort();before=cohort_and_context(f,l)
    l.built_fraction_t2=1.;l.built_evidence_t2=False
    after=cohort_and_context(f,l)
    assert np.array_equal(before.issued,after.issued)
    assert np.allclose(before.neighbour_built_mean,after.neighbour_built_mean)
    assert not after.scorable.any() and after.growth_label.isna().all()


def test_predictor_epoch_validation_rejects_archive():
    f,l=synthetic_cohort();f.loc[0,'epoch']=2024
    with pytest.raises(ValueError):cohort_and_context(f,l)


def test_weighted_block_bootstrap_zero_difference_for_identical_predictions():
    grids=[f'EPSG32644_E{1400+i%40}_N{3900+i//40}' for i in range(1600)]
    y=np.arange(1600)%2;p=np.linspace(0,1,1600)
    s=spec();s['bootstrap']['replicates']=20
    result=bootstrap(y,{k:p.copy() for k in ('A','B','B_tree','C')},grids,s)
    assert all(r['contrasts']['C_minus_A']['interval_95']==[0.,0.] for r in result)


def test_buffered_folds_have_at_least_500m_patch_gap():
    grids=[f'EPSG32644_E{1400+e}_N{3800+n}' for e in range(8) for n in range(80)]
    frame=pd.DataFrame(dict(grid_id=grids,growth_label=np.arange(len(grids))%2))
    folds,assigned=memberships(frame,grids,spec())
    xy=np.array([int(g.split('_N')[1])*500+250 for g in grids])
    for train,val in folds:
        # Full 1500m square inputs: centres >=2000m => >=500m input gap.
        assert np.min(np.abs(xy[train,None]-xy[val][None,:]))>=2000


def test_metadata_guard_caps_before_unapproved_native_requests():
    client,scope=tiff_scope()
    source=dict(scope['sources'][0],epoch=2018,scene_id=scope['scene_id'])
    store=store_for(client,source,metadata=True)
    store.head(source['key'])
    with pytest.raises(PermissionError):store.block(source['key'],4)
    assert store.get_attempts==0


def test_small_object_pinned_sha_and_sdk_guard():
    import hashlib
    raw=b'{}';client=Client({'control.json':raw})
    # Existing synthetic client supports only ranged GETs; substitute exact GET.
    def get(**params):
        client.emit('GetObject',params)
        return dict(Body=io.BytesIO(raw),ContentLength=2,VersionId='v1',ResponseMetadata={'HTTPStatusCode':200})
    client.get_object=get
    b,diag=get_small(client,dict(key='control.json',bytes=2,version_id='v1',sha256=hashlib.sha256(raw).hexdigest()))
    assert b==raw and diag['bytes']==2


def test_full_extraction_glue_on_synthetic_local_rasters(tmp_path,monkeypatch):
    import rasterio
    import yaml
    import src.models.clay_screening_features as module
    from src.models.clay_adapter import BANDS
    from rasterio.transform import from_origin
    grid='EPSG32644_E1403_N3996'
    transform=from_origin(700000,2000000,10,10)
    sources=[];paths={}
    for year in (2018,2020):
        for date in range(8):
            scene=f'S2A_MSIL2A_{year}01{date+1:02}T050000_N0000_R000_T44QQE'
            for role in ('reflectance','scl'):
                key=scene+'_'+role+'.tif';path=tmp_path/key
                count,dtype,nodata=(6,'float32',-9999) if role=='reflectance' else (1,'uint8',0)
                with rasterio.open(path,'w',driver='GTiff',width=400,height=400,count=count,dtype=dtype,
                    nodata=nodata,crs='EPSG:32644',transform=transform,compress='deflate') as dst:
                    dst.write(np.full((count,400,400),.2 if role=='reflectance' else 4,dtype=dtype))
                    dst.descriptions=BANDS if role=='reflectance' else ('SCL',)
                    dst.update_tags(scene_id=scene,contract_version='3.3.2')
                sources.append(dict(key=key,epoch=year,role=role,scene_id=scene,acquired_at=f'{year}01{date+1:02}T050000'))
                paths[key]=str(path)
    boundary=dict(type='FeatureCollection',crs={'properties':{'name':'EPSG:32644'}},features=[dict(type='Feature',
        geometry=dict(type='Polygon',coordinates=[[[700000,1990000],[710000,1990000],[710000,2000000],[700000,2000000],[700000,1990000]]]))])
    cohort=pd.DataFrame(dict(grid_id=[grid,grid],start_epoch=[2018,2020],issued=[True,True]))
    monkeypatch.setattr(module,'configure_determinism',lambda *a:None)
    monkeypatch.setattr(module,'encode',lambda encoder,pixels,*a:np.ones((len(pixels),257,1024),np.float32))
    golden=dict(cells=[grid],indices=[0],vectors=np.ones((1,2048),np.float32))
    years,qc,reports=module.extract(paths,sources,cohort,boundary,None,None,
        yaml.safe_load(Path('configs/preprocessing.yaml').read_bytes())['mask'],golden=golden)
    assert len(qc)==16 and all(row['accepted'] for row in qc)
    assert all(years[y]['accepted_dates'].tolist()==[8] for y in (2018,2020))
    assert years[2020]['golden_max_absolute_difference']==0
    assert all(np.array_equal(years[y]['vectors'],np.ones((1,2048),np.float32)) for y in (2018,2020))


def test_regularized_selection_and_forward_prediction_are_finite():
    rng=np.random.default_rng(42);x=rng.normal(size=(100,4));y=(x[:,0]+rng.normal(size=100)>.2).astype(int)
    folds=[(np.arange(50,100),np.arange(50)),(np.arange(50),np.arange(50,100))]
    s=spec();s['logistic_C_grid']=[.001,.01]
    model,best,curve=select('A',x,y,folds,s)
    assert len(curve)==2 and np.isfinite(best['oof']).all()
    assert np.isfinite(model.predict_proba(x)).all()
