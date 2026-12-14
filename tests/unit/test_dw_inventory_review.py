import copy
import json
from pathlib import Path
import pytest

from src.labels.dw_inventory_review import review_inventory


def fixture():
    return {p.name: json.loads(p.read_bytes()) for p in Path('/opt/vizag-d2-inventory').glob('*.json')}


def test_real_inventory_review_explains_narrow_query_misses_not_label_dip():
    data = fixture(); before = copy.deepcopy(data)
    result = review_inventory(data)
    assert result['selected_scenes'] == 24 and result['catalog_assets'] == 96
    assert result['previously_missing_selected_queries'] == 12
    assert result['missing_queries_with_candidate_excluded_by_time_filter'] == 12
    assert result['excluded_candidate_count'] == 12
    assert not result['canonical_identity_verified'] and not result['label_dip_cause_established']
    assert not result['training_authorized'] and data == before


@pytest.mark.parametrize('fault', ['status', 'count', 'scope', 'log', 'missing_season',
    'normalization', 'summary', 'selection', 'prior_positive'])
def test_mutated_inventory_evidence_is_rejected(fault):
    data = fixture()
    if fault == 'status': data['receipt.json']['status'] = 'incomplete'
    if fault == 'count': data['receipt.json']['value_attempts'] = 8
    if fault == 'scope': data['receipt.json']['model_fits'] = 1
    if fault == 'log': data['receipt.json']['transport_log'][-1]['status'] = 500
    if fault == 'missing_season': data['seasonal-acquisitions.json'].pop()
    if fault == 'normalization': data['seasonal-acquisitions.json'][0]['assets'][0]['canonical_identity_verified'] = True
    if fault == 'summary': data['receipt.json']['summary']['matching_gate_passed'] = True
    if fault == 'selection': data['selected-date-matches.json'][0]['canonical_identity_verified'] = True
    if fault == 'prior_positive':
        entries = data['selected-receipt.json']['partial_queries']
        next(e for e in entries if e['records'])['records'][0]['qa_algorithm_version'] = 'unexpected'
    with pytest.raises(ValueError): review_inventory(data)
