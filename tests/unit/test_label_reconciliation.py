import numpy as np
import pandas as pd
import pytest
from src.labels.reconciliation import EPOCHS, PAIRS, reconcile


def fixture():
    fractions = {'a': [.125, .375, .125, .375], 'b': [.25, .25, .25, .25]}
    e = pd.DataFrame([dict(grid_id=cell, epoch=epoch, evidence_available=True,
        modal_built_fraction=fractions[cell][i], mean_built_probability=.2,
        mean_temporal_stddev=.03, aoi_pixel_count=2500,
        minimum_valid_observation_count=4, mean_valid_observation_count=6.)
        for cell in fractions for i, epoch in enumerate(EPOCHS)])
    t = pd.DataFrame([dict(grid_id=cell, start_epoch=a, end_epoch=b,
        built_fraction_t1=fractions[cell][i], built_fraction_t2=fractions[cell][i+1],
        built_evidence_t1=True, built_evidence_t2=True, label_eligible=True,
        delta_built_fraction=fractions[cell][i+1]-fractions[cell][i],
        growth_label_candidate=int(fractions[cell][i+1]-fractions[cell][i]>=.1),
        candidate_threshold_fraction=.1) for cell in fractions for i, (a,b) in enumerate(PAIRS)])
    return e, t


def test_reconcile_preserves_inputs_negative_labels_and_population():
    e,t = fixture()
    originals = e.copy(deep=True), t.copy(deep=True)
    epochs, rows, report = reconcile(e,t)
    pd.testing.assert_frame_equal(e, originals[0])
    pd.testing.assert_frame_equal(t, originals[1])
    assert len(epochs)==8 and len(rows)==6 and report['input_labels_changed'] is False
    drop = rows.loc[(rows.grid_id=='a') & (rows.start_epoch==2020)].iloc[0]
    assert drop.diagnostic_drop and drop.growth_label_candidate==0
    assert report['periods'][1]['diagnostic_drop']==1


@pytest.mark.parametrize('fault', ['duplicate', 'missing', 'endpoint', 'delta', 'label', 'flag', 'fraction', 'count'])
def test_bad_source_evidence_fails_closed(fault):
    e,t = fixture()
    if fault=='duplicate': e=pd.concat([e,e.iloc[:1]])
    if fault=='missing': e=e.iloc[1:]
    if fault=='endpoint': t.loc[0,'built_fraction_t1']+=.001
    if fault=='delta': t.loc[0,'delta_built_fraction']+=.001
    if fault=='label': t.loc[0,'growth_label_candidate']=0
    if fault=='flag': e['evidence_available']=1
    if fault=='fraction': e.loc[0,'mean_built_probability']=1.1
    if fault=='count': e.loc[0,'minimum_valid_observation_count']=-1
    with pytest.raises(ValueError): reconcile(e,t)


def test_missing_endpoints_stay_unknown_without_losing_candidates():
    e,t=fixture()
    unavailable=(e.grid_id=='a') & (e.epoch==2024)
    e.loc[unavailable,'evidence_available']=False
    e.loc[unavailable,['modal_built_fraction','mean_built_probability','mean_temporal_stddev',
                       'mean_valid_observation_count']]=np.nan
    e.loc[unavailable,['aoi_pixel_count','minimum_valid_observation_count']]=0
    target=(t.grid_id=='a') & (t.end_epoch==2024)
    t.loc[target,'built_evidence_t2']=False
    t.loc[target,'label_eligible']=False
    t.loc[target,['built_fraction_t2','delta_built_fraction','growth_label_candidate']]=np.nan
    _, rows, report=reconcile(e,t)
    assert len(rows)==6 and rows.loc[target,'diagnostic_growth'].isna().all()
    assert report['periods'][-1]['supported']==1


def test_builtin_probability_cannot_replace_modal_fraction():
    e,t=fixture()
    e['mean_built_probability']=.99
    _, rows, _=reconcile(e,t)
    assert rows.diagnostic_growth.sum()==2


def test_ineligible_labels_cannot_be_fabricated():
    e,t=fixture()
    t.loc[0,'label_eligible']=False
    with pytest.raises(ValueError): reconcile(e,t)
