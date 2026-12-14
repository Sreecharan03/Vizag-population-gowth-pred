"""Synthetic/data-free protocol checks; execute only on Modal Python3.12."""
import copy
import json
from pathlib import Path
import pytest
from src.models.forecast_protocol_review import review_protocol,check_feature_timing,assert_disjoint_contexts


@pytest.fixture
def spec():
    return json.loads(Path('/opt/vizag-evaluation/protocol.json').read_bytes())


def test_current_contract_is_reviewable_but_authorizes_nothing(spec):
    report=review_protocol(spec)
    assert report['status']=='draft_reviewed_not_approved'
    assert len(report['unresolved_decisions'])==5
    assert report['training_authorized'] is False and report['b2_requests_authorized']==0


@pytest.mark.parametrize('group,key,value',[
    ('modal','profile','charanch53030'),('modal','python','3.11'),
    ('execution','b2_read',True),('execution','model_fit',True),('execution','weights_download',True),
    ('target','threshold_numerator',2),('target','physical_truth_validated',True),
    ('target','negative_changes_retained',False),('target','horizon_years',6),
    ('timing','endpoint_predictors_allowed',True),('timing','historical_publication_time_verified',True),
    ('timing','cutoff_exclusive_month_day','12-31'),('cohort','all_epoch_intersection_allowed',True),
    ('cohort','unscorable_is_negative',True),('cohort','issued_uses_start_evidence_only',False),
    ('selection','benchmark_tuning_allowed',True),('selection','primary_metric','accuracy'),
    ('spatial','strict_patch_footprint_nonoverlap_required',False),
    ('joint_support_evidence','count_determined_is_redecoded',True),
    ('reference_validation','diagnostic_cases_are_probability_sample',True),
    ('reference_validation','llm_is_independent_reference',True)])
def test_unsafe_claim_or_permission_change_is_rejected(spec,group,key,value):
    spec[group][key]=value
    with pytest.raises((ValueError,PermissionError)):review_protocol(spec)


@pytest.mark.parametrize('fault',['decision_removed','decision_duplicated','approve','fresh_benchmark','period_swap'])
def test_decisions_and_exposed_periods_cannot_be_reset(spec,fault):
    if fault=='decision_removed':spec['open_decisions'].pop()
    elif fault=='decision_duplicated':spec['open_decisions'][-1]=spec['open_decisions'][0]
    elif fault=='approve':spec['open_decisions'][0]['status']='approved'
    elif fault=='fresh_benchmark':spec['periods'][-1]['unexposed']=True
    else:spec['periods'][0],spec['periods'][1]=spec['periods'][1],spec['periods'][0]
    with pytest.raises((ValueError,PermissionError)):review_protocol(spec)


def feature(**updates):
    return dict(name='start_ndvi',role='predictor',uses_endpoint=False,
        pretraining_audit='not_applicable',release_qualification='acquisition_time_only',
        max_acquisition_time='2020-03-31T23:59:59Z',**updates)


def test_outcomes_do_not_authorize_future_predictors():
    row=feature()
    endpoint=dict(name='endpoint_built_fraction',role='outcome')
    report=check_feature_timing([row,endpoint],2020)
    assert report['issuance_inputs_checked']==1 and report['claim']=='retrospective_acquisition_time_only'
    row['max_acquisition_time']='2020-04-01T00:00:00Z'
    with pytest.raises(ValueError):check_feature_timing([row,endpoint],2020)


@pytest.mark.parametrize('key,value',[
    ('uses_endpoint',True),('uses_endpoint',None),('role','unknown'),
    ('max_acquisition_time','2020-12-31T00:00:00Z'),
    ('max_acquisition_time','2020-03-31T23:59:59'),
    ('pretraining_audit','unresolved'),('release_qualification','unknown')])
def test_bad_feature_time_or_provenance_is_rejected(key,value):
    row=feature();row[key]=value
    with pytest.raises(ValueError):check_feature_timing([row],2020)


def test_offset_time_is_compared_in_utc():
    row=feature();row['max_acquisition_time']='2020-04-01T05:30:00+05:30'
    with pytest.raises(ValueError):check_feature_timing([row],2020)
    row['max_acquisition_time']='2020-04-01T05:29:59+05:30'
    assert check_feature_timing([row],2020)['issuance_inputs_checked']==1


def test_acquisition_claim_is_not_publication_claim():
    row=feature()
    assert check_feature_timing([row],2020)
    with pytest.raises(ValueError):check_feature_timing([row],2020,strict_publication=True)
    row.update(release_qualification='historical_availability_verified',available_at='2020-03-31T23:59:59Z')
    assert check_feature_timing([row],2020,strict_publication=True)
    row['available_at']='2025-01-01T00:00:00Z'
    with pytest.raises(ValueError):check_feature_timing([row],2020,strict_publication=True)
    row.update(available_at='2020-03-31T23:59:59Z',pretraining_audit='qualified_retrospective')
    with pytest.raises(ValueError):check_feature_timing([row],2020,strict_publication=True)


def test_empty_duplicate_outcome_only_and_unsupported_year_rejected():
    for rows in ([],[feature(),feature()],[dict(name='endpoint',role='outcome')]):
        with pytest.raises(ValueError):check_feature_timing(rows,2020)
    with pytest.raises(ValueError):check_feature_timing([feature()],2024)


@pytest.mark.parametrize('box',[(1000,0,2280,1280),(1280,0,2560,1280),(1779,0,3059,1280)])
def test_full_context_overlap_touch_or_small_gap_rejected(box):
    with pytest.raises(ValueError):assert_disjoint_contexts([(0,0,1280,1280)],[box],500)


def test_full_context_gap_passes_at_exact_boundary():
    assert assert_disjoint_contexts([(0,0,1280,1280)],[(1780,0,3060,1280)],500)


@pytest.mark.parametrize('gap',[-1,float('nan'),float('inf')])
def test_invalid_gap_rejected(gap):
    with pytest.raises(ValueError):assert_disjoint_contexts([(0,0,1,1)],[(4,0,5,1)],gap)


def test_invalid_and_empty_footprints_rejected():
    for boxes in ([],[(0,0,0,1)],[(0,0,float('nan'),1)]):
        with pytest.raises(ValueError):assert_disjoint_contexts(boxes,[(2000,0,3280,1280)])
