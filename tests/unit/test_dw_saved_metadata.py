import copy
import json
from pathlib import Path
import pytest
from src.labels.dw_metadata import selected_scenes, validate_records
from src.labels.dw_saved_metadata import review_saved


def fixture():
    preflight = json.loads(Path('/opt/vizag-d2-saved/preflight.json').read_bytes())
    plan = json.loads(Path('/opt/vizag-d2-saved/plan.json').read_bytes())
    scenes, _ = selected_scenes(preflight, plan)
    journal = []
    for scene in scenes:
        raw = {'system:index': scene['sensing_timestamp']+'_20260101T000000_T44QQE',
            'system:time_start': scene['sensing_time_ms']+1000}
        journal.append({'query_id': scene['product_id'], 'kind': 'selected', 'epoch': scene['epoch'],
            'records': validate_records([raw], scene['epoch']), 'cross_inventory_verified': False})
    receipt = dict(status='d2_metadata_failed', error_type='ReadTimeout', value_attempts=25,
        gate='metadata_queries', partial_evidence_is_not_stage_completion=True, partial_queries=journal,
        transport_log=[dict(kind='value', query_id=j['query_id'], status=200) for j in journal]
            + [dict(kind='value', query_id='2020', failed=True, response_bytes=0)])
    return receipt, preflight, plan


def test_saved_partial_review_is_not_seasonal_or_physical_validation():
    r, p, plan = fixture(); original = copy.deepcopy(r)
    result = review_saved(r, p, plan)
    assert result['completed_selected_queries'] == 24 and result['seasonal_inventories_completed'] == 0
    assert all(e['query_states'] == {'unique': 8, 'missing': 0, 'ambiguous': 0} for e in result['epochs'])
    assert not result['cross_inventory_verified'] and not result['label_dip_cause_established']
    assert r == original


@pytest.mark.parametrize('fault', ['status', 'count', 'duplicate', 'missing', 'verified', 'epoch', 'token', 'log', 'scope'])
def test_retained_evidence_rejects_inconsistency(fault):
    r, p, plan = fixture()
    if fault == 'status': r['status'] = 'success'
    if fault == 'count': r['value_attempts'] = 24
    if fault == 'duplicate': r['partial_queries'][1] = r['partial_queries'][0]
    if fault == 'missing': r['partial_queries'].pop()
    if fault == 'verified': r['partial_queries'][0]['cross_inventory_verified'] = True
    if fault == 'epoch': r['partial_queries'][0]['epoch'] = 2024
    if fault == 'token': r['partial_queries'][0]['records'][0]['sensing_token'] = 'wrong'
    if fault == 'log': r['transport_log'][-1]['query_id'] = '2022'
    if fault == 'scope': r['partial_queries'][0]['records'][0]['pixels'] = [1]
    with pytest.raises(ValueError): review_saved(r, p, plan)
