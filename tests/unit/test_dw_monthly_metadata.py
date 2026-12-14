"""Offline Modal-only monthly partition and fault checks."""
import json
from pathlib import Path
from datetime import datetime, timezone

import pytest

from tests.unit.test_dw_metadata import ee_api, Session
from src.labels.dw_metadata import MetadataTransport, MetadataValidationError, validate_records, PROPERTIES, selected_scenes
from src.labels.dw_monthly_metadata import monthly_queries, collect_monthly, reconcile_inventory


def test_real_pinned_selected_evidence_is_valid_before_any_new_request():
    from src.labels.dw_saved_metadata import review_saved
    root = Path('/opt/vizag-d2')
    data = {name: json.loads((root/name).read_bytes()) for name in
        ('selected-receipt.json', 'preflight.json', 'plan.json')}
    reviewed = review_saved(data['selected-receipt.json'], data['preflight.json'], data['plan.json'])
    assert reviewed['completed_selected_queries'] == 24
    assert reviewed['cross_inventory_verified'] is False


def row(query, day=2):
    token = query['id'].replace('-', '')+f'{day:02d}T050000'
    return [token+'_20260101T000000_T44QQE',
        int(datetime.fromisoformat(query['start']).replace(tzinfo=timezone.utc).timestamp()*1000)
            +(day-1)*86400000+18000000, None, None]


def test_exact_nine_metadata_graphs_and_transport_budget(ee_api):
    plan = monthly_queries(ee_api)
    transport = MetadataTransport(Session(), maximum_queries=9)
    transport.register(plan)
    assert len(transport.allowed) == 9
    assert [(p['start'], p['end_exclusive']) for p in plan[:3]] == [
        ('2020-01-01', '2020-02-01'), ('2020-02-01', '2020-03-01'), ('2020-03-01', '2020-04-01')]
    with pytest.raises(PermissionError): MetadataTransport(Session()).register(plan)
    with pytest.raises(ValueError): MetadataTransport(Session(), maximum_queries=10)


def test_union_retains_each_month_without_changing_optional_fields(ee_api):
    plan = monthly_queries(ee_api); journal = []
    merged = collect_monthly(plan, lambda q: [row(q)], journal)
    assert len(journal) == 9 and all(len(v) == 3 for v in merged.values())
    assert all(not j['cross_inventory_verified'] for j in journal)
    assert merged[2020][0]['qa_algorithm_version'] is None


@pytest.mark.parametrize('fault', ['order', 'bounds', 'overflow', 'wrong_month', 'timeout'])
def test_partition_failure_stops_without_retry_or_success_journal(ee_api, fault):
    plan = monthly_queries(ee_api); calls = []; journal = []
    if fault == 'order': plan.reverse()
    if fault == 'bounds': plan[0]['end_exclusive'] = '2020-04-01'
    def evaluate(query):
        calls.append(query['id']); value = row(query)
        if fault == 'overflow': return [value]*129
        if fault == 'wrong_month': value = row(dict(query, id='2020-02', start='2020-02-01'))
        if fault == 'timeout': raise TimeoutError('synthetic')
        return [value]
    with pytest.raises((ValueError, TimeoutError)): collect_monthly(plan, evaluate, journal)
    assert len(calls) <= 1 and not journal


def test_monthly_window_error_preserves_prior_progress(ee_api):
    plan = monthly_queries(ee_api); journal = []
    def evaluate(query):
        value = row(query)
        if query['id'] == '2020-02': value[1] = 0
        return [value]
    with pytest.raises(MetadataValidationError) as error: collect_monthly(plan, evaluate, journal)
    assert error.value.diagnostic['query_id'] == '2020-02'
    assert error.value.diagnostic['clause'] == 'epoch_mismatch'
    assert [j['query_id'] for j in journal] == ['2020-01']


def test_epoch_union_cannot_expand_original_128_asset_budget(ee_api):
    plan = monthly_queries(ee_api); journal = []
    def evaluate(query):
        values = []
        for i in range(65):
            value = row(query); value[0] = value[0].replace('20260101T000000', f'20260101T{i//60:02d}{i%60:02d}00')
            values.append(value)
        return values
    with pytest.raises(ValueError, match='epoch asset budget'): collect_monthly(plan, evaluate, journal)
    assert len(journal) == 1


def test_real_902_second_counterexample_is_inventory_not_identity_acceptance():
    rejected = json.loads(Path('/opt/vizag-d2/rejected-receipt.json').read_bytes())
    diagnostic = rejected['rejected_metadata_diagnostic']
    row = diagnostic['rejected_row']
    with pytest.raises(MetadataValidationError): validate_records([row], 2020)
    checked = validate_records([row], 2020, time_policy='catalog_window_v1')[0]
    assert checked['sensing_time_offset_seconds'] == 902.154
    assert checked['legacy_offset_rule_passed'] is False
    assert checked['canonical_identity_verified'] is False


@pytest.mark.parametrize('offset', [-1, 900, 901, 3600])
def test_offset_not_turned_into_a_new_fitted_tolerance(ee_api, offset):
    query = monthly_queries(ee_api)[0]; value = row(query)
    value[1] += offset*1000
    checked = validate_records([value], 2020, time_policy='catalog_window_v1')[0]
    assert checked['sensing_time_offset_seconds'] == offset
    assert checked['legacy_offset_rule_passed'] == (0 <= offset <= 900)
    assert not checked['canonical_identity_verified']


def evidence():
    root = Path('/opt/vizag-d2')
    saved = json.loads((root/'selected-receipt.json').read_bytes())
    scenes, _ = selected_scenes(json.loads((root/'preflight.json').read_bytes()),
        json.loads((root/'plan.json').read_bytes()))
    merged = {year: [] for year in (2020, 2022, 2024)}
    for entry in saved['partial_queries']:
        merged[entry['epoch']].extend({k: v for k, v in r.items() if k in PROPERTIES}
            for r in entry['records'])
    return scenes, merged, saved


def test_new_token_candidate_is_not_canonical_match_or_prediction_gain():
    scenes, merged, saved = evidence()
    diagnostic = json.loads(Path('/opt/vizag-d2/rejected-receipt.json').read_bytes())['rejected_metadata_diagnostic']
    merged[2020].append(diagnostic['rejected_row'])
    selected, _, summary = reconcile_inventory(scenes, merged, saved)
    assert summary['newly_observed_token_candidates'] == 1
    assert not summary['canonical_identity_verified'] and not summary['matching_gate_passed']
    assert summary['pixel_work_blocked'] and not summary['label_dip_cause_established']
    found = [s for s in selected if s['scene']['sensing_timestamp'] == '20200217T044849'][0]
    assert found['previous_narrow_query_state'] == 'missing'
    assert found['match_state'] == 'unique' and not found['canonical_identity_verified']


def test_changed_prior_positive_metadata_fails_reconciliation():
    scenes, merged, saved = evidence()
    merged[2020][0]['qa_algorithm_version'] = 'unexpected-change'
    with pytest.raises(ValueError, match='differs'): reconcile_inventory(scenes, merged, saved)
