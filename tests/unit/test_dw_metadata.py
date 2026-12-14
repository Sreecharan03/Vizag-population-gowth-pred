"""All scientific and HTTP fault tests run offline on Modal."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import yaml
from src.labels import dw_metadata as dw
from src.utils import dw_metadata_control as control
from src.utils.label_diagnosis_control import encode


def references():
    return (json.loads(Path('/opt/vizag-d2/preflight.json').read_bytes()),
            json.loads(Path('/opt/vizag-d2/plan.json').read_bytes()))


@pytest.fixture
def ee_api():
    import ee
    from ee import apitestcase
    # Official bundled schema for expression serialization; no remote initialization.
    with patch.object(ee.data, '_install_cloud_api_resource', return_value=None), \
            patch.object(ee.data, 'getAlgorithms', side_effect=apitestcase.GetAlgorithms), \
            patch('ee.deprecation._FetchDataCatalogStac', return_value={}):
        ee.Reset(); ee.Initialize(credentials=None, project=dw.PROJECT)
        yield ee
        ee.Reset()


def planned(ee_api):
    scenes, _ = dw.selected_scenes(*references())
    return dw.queries(ee_api, scenes)


def asset(identity, processing='20200101T000000'):
    return {'system:index': identity['sensing_timestamp']+'_'+processing+'_T44QQE',
        'system:time_start': identity['sensing_time_ms']+60000,
        'dynamicworld_algorithm_version': 'test-1'}


class Response:
    def __init__(self, body, status=200): self.body, self.status_code, self.closed = body, status, False
    def iter_content(self, chunk_size):
        for i in range(0, len(self.body), chunk_size): yield self.body[i:i+chunk_size]
    def close(self): self.closed = True


class Session:
    def __init__(self): self.calls, self.responses = [], []; self.status = 200; self.body = b'{}'; self.error = False
    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if self.error: raise ConnectionError('Synthetic network failure')
        response = Response(self.body, self.status); self.responses.append(response); return response


def test_real_reference_membership_and_scope():
    scenes, cases = dw.selected_scenes(*references())
    assert len(scenes) == 24 and len(cases) == 12
    config = yaml.safe_load(Path('/opt/vizag-d2/scope.yaml').read_bytes())
    dw.validate_policy(config, True)
    with pytest.raises(PermissionError): dw.validate_policy(config, False)
    bad = copy.deepcopy(config); bad['pixels_authorized'] = True
    with pytest.raises(PermissionError): dw.validate_policy(bad, True)


@pytest.mark.parametrize('fault', ['duplicate', 'epoch', 'role', 'tile', 'case'])
def test_reference_mismatch_refused(fault):
    prior, plan = references()
    if fault == 'duplicate': prior['scene_sources'][1] = prior['scene_sources'][0]
    if fault == 'epoch': prior['scene_sources'][0]['epoch'] = 2018
    if fault == 'role': prior['scene_sources'][0]['role'] = 'unknown'
    if fault == 'tile': prior['scene_sources'][0]['scene_id'] = prior['scene_sources'][0]['scene_id'].replace('44QQE', '44QWE')
    if fault == 'case': plan['selection']['selected'] += plan['selection']['selected'][:1]
    with pytest.raises(ValueError): dw.selected_scenes(prior, plan)


def test_sdk_expressions_are_bounded_metadata_only(ee_api):
    queries = planned(ee_api)
    assert len(queries) == 27
    assert [q['maximum_rows'] for q in queries].count(9) == 24
    assert [q['maximum_rows'] for q in queries].count(129) == 3
    names = set.union(*(dw.expression_functions(q['expression']) for q in queries))
    assert names <= dw.METADATA_FUNCTIONS
    assert 'Filter.not' not in names and 'Filter.greaterThanOrEquals' in names
    assert {'Collection.reduceColumns', 'Reducer.toList', 'Dictionary.get'} <= names
    assert not {'List.map', 'Collection.toList', 'Image.reduceRegion'} & names
    def invocations(value):
        if isinstance(value, dict):
            if 'functionInvocationValue' in value: yield value['functionInvocationValue']
            for child in value.values(): yield from invocations(child)
        elif isinstance(value, list):
            for child in value: yield from invocations(child)
    for query in queries:
        reducers = [node for node in invocations(query['expression']) if node['functionName'] == 'Reducer.toList']
        assert len(reducers) == 1
        assert reducers[0]['arguments']['tupleSize'] == {'constantValue': 4}
        assert reducers[0]['arguments']['numOptional'] == {'constantValue': 2}
    transport = dw.MetadataTransport(Session()); transport.register(queries)
    assert len(transport.allowed) == 27
    bad = copy.deepcopy(queries); bad[0]['expression'] = {'functionInvocationValue': {'functionName': 'Image.reduceRegion'}}
    with pytest.raises(PermissionError): dw.MetadataTransport(Session()).register(bad)


@pytest.mark.parametrize('state', ['unique', 'missing', 'ambiguous'])
def test_metadata_matches_preserve_missing_and_duplicates(ee_api, state):
    queries = planned(ee_api)
    selected = queries[:24]
    rows = {q['id']: [asset(q['identity'])] for q in selected}
    if state == 'missing': rows[selected[0]['id']] = []
    if state == 'ambiguous': rows[selected[0]['id']].append(asset(selected[0]['identity'], '20210101T000000'))
    def evaluate(q):
        if q['kind'] == 'selected': return rows[q['id']]
        return [r for s in selected if s['identity']['epoch'] == q['epoch'] for r in rows[s['id']]]
    matches, seasons, summary = dw.collect(queries, evaluate)
    assert len(matches) == 24 and len(seasons) == 3 and summary['pixel_work_blocked']
    assert summary['matching_gate_passed'] == (state == 'unique')
    assert summary['match_states'][state] == (24 if state == 'unique' else 1)
    if state == 'ambiguous': assert seasons[0]['duplicate_acquisition_groups']
    assert not summary['label_dip_cause_established'] and not summary['historical_seasonal_provenance_verified']


@pytest.mark.parametrize('fault', ['index', 'duplicate', 'future', 'time', 'wrong_property', 'nan_version'])
def test_invalid_metadata_rejected(ee_api, fault):
    identity = planned(ee_api)[0]['identity']; row = asset(identity); rows = [row]
    if fault == 'index': row['system:index'] = 'bad'
    if fault == 'duplicate': rows += [row]
    if fault == 'future': row['system:time_start'] = datetime(2024, 6, 1, tzinfo=timezone.utc).timestamp()*1000
    if fault == 'time': row['system:time_start'] = identity['sensing_time_ms']-1
    if fault == 'wrong_property': row['pixel_values'] = [1]
    if fault == 'nan_version': row['qa_algorithm_version'] = float('nan')
    with pytest.raises(ValueError): dw.validate_records(rows, 2020)


def test_optional_version_tuple_keeps_asset_and_missing_versions(ee_api):
    identity = planned(ee_api)[0]['identity']; row = asset(identity)
    normalized = dw.validate_records([[row['system:index'], row['system:time_start'], None, None]], 2020)
    assert len(normalized) == 1 and normalized[0]['system:index'] == row['system:index']
    assert normalized[0]['dynamicworld_algorithm_version'] is None
    assert normalized[0]['qa_algorithm_version'] is None
    with pytest.raises(ValueError): dw.validate_records([[row['system:index'], row['system:time_start']]], 2020)


@pytest.mark.parametrize('offset', [-1, 901])
def test_rejected_timestamp_diagnostic_preserves_exact_row_and_closes_gate(ee_api, offset):
    query = planned(ee_api)[0]; row = asset(query['identity'])
    row['system:time_start'] = query['identity']['sensing_time_ms']+offset*1000
    original = copy.deepcopy(row); journal = []; calls = []
    def evaluate(item):
        calls.append(item['id'])
        return [row]
    with pytest.raises(dw.MetadataValidationError) as failure:
        dw.collect(planned(ee_api), evaluate, journal)
    diagnostic = failure.value.diagnostic
    assert diagnostic['clause'] == 'sensing_offset_outside_0_900_seconds'
    assert diagnostic['sensing_time_offset_seconds'] == offset
    assert diagnostic['rejected_row']['system:index'] == row['system:index']
    assert diagnostic['query_id'] == query['id']
    assert diagnostic['validation_passed'] is False
    assert diagnostic['cross_inventory_verified'] is False
    assert len(calls) == 1 and journal == [] and row == original


@pytest.mark.parametrize('date,clause', [('2021-01-01', 'epoch_mismatch'),
    ('2020-04-01', 'outside_january_march')])
def test_timestamp_diagnostic_distinguishes_epoch_from_season(ee_api, date, clause):
    row = asset(planned(ee_api)[0]['identity'])
    row['system:time_start'] = datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000
    with pytest.raises(dw.MetadataValidationError) as failure: dw.validate_records([row], 2020)
    assert failure.value.diagnostic['clause'] == clause


def test_rejected_diagnostic_is_bounded_and_metadata_only():
    row = {'system:index': 'a'*10000, 'system:time_start': 0,
        'dynamicworld_algorithm_version': float('nan'), 'qa_algorithm_version': ['nested'],
        'unrequested': 'must-not-retain'}
    diagnostic = dw.MetadataValidationError('synthetic', row, 2020).diagnostic
    assert len(encode(diagnostic)) < 4096
    assert set(diagnostic['rejected_row']) <= set(dw.PROPERTIES)
    assert len(diagnostic['rejected_row']['system:index']) == 256
    assert 'unrequested' not in diagnostic['rejected_row']
    assert 'qa_algorithm_version' not in diagnostic['rejected_row']
    assert diagnostic['rejected_row']['dynamicworld_algorithm_version'] is None


def test_collection_overflow_and_inventory_disagreement(ee_api):
    queries = planned(ee_api); first = queries[0]
    with pytest.raises(ValueError, match='overflow'):
        dw.collect(queries, lambda q: [asset(first['identity'])]*9)
    def changed(q):
        if q['kind'] == 'selected': return [asset(q['identity'])]
        return [dict(asset(x['identity']), qa_algorithm_version='different')
            for x in queries[:24] if x['identity']['epoch'] == q['epoch']]
    with pytest.raises(ValueError, match='disagreement'): dw.collect(queries, changed)


def test_successful_metadata_journal_survives_later_timeout(ee_api):
    queries = planned(ee_api); journal = []
    def timeout_on_inventory(query):
        if query['kind'] == 'seasonal': raise TimeoutError('Synthetic inventory timeout')
        return [asset(query['identity'])]
    with pytest.raises(TimeoutError): dw.collect(queries, timeout_on_inventory, journal)
    assert len(journal) == 24
    assert [j['query_id'] for j in journal] == [q['id'] for q in queries[:24]]
    assert all(not j['cross_inventory_verified'] and len(j['records']) == 1 for j in journal)
    bundle = control.pack({'status': 'd2_metadata_failed', 'partial_queries': journal,
        'partial_evidence_is_not_stage_completion': True}, {})
    assert set(control.validate_bundle(bundle)) == {'receipt.json'}


def test_malformed_value_response_stops_later_requests(ee_api):
    queries = planned(ee_api); session = Session(); session.body = b'{"result": "wrong"}'
    transport = dw.MetadataTransport(session); transport._token = 'synthetic'; transport.register(queries)
    with pytest.raises(ValueError): transport.evaluate(queries[0])
    with pytest.raises(PermissionError): transport.evaluate(queries[1])
    assert len(session.calls) == 1 and transport.log[0]['query_id'] == queries[0]['id']


def test_direct_http_no_retry_redirect_and_stream_closure():
    for status in (301, 401, 429, 500, 503):
        session = Session(); session.status = status
        transport = dw.MetadataTransport(session); transport._token = 'synthetic'
        with pytest.raises(ValueError): transport.request(dw.BASE+dw.ALGORITHMS_PATH)
        with pytest.raises(PermissionError): transport.request(dw.BASE+dw.ALGORITHMS_PATH)
        assert len(session.calls) == 1 and session.responses[0].closed
        assert session.calls[0][2]['allow_redirects'] is False


def test_transport_failure_and_response_cap_are_latched():
    session = Session(); session.error = True
    transport = dw.MetadataTransport(session); transport._token = 'synthetic'
    with pytest.raises(ConnectionError): transport.request(dw.BASE+dw.ALGORITHMS_PATH)
    with pytest.raises(PermissionError): transport.request(dw.BASE+dw.ALGORITHMS_PATH)
    assert len(session.calls) == 1
    session = Session(); session.body = b'x'*100
    transport = dw.MetadataTransport(session); transport._token = 'synthetic'
    with pytest.raises(ValueError): transport._send('test', 'GET', dw.BASE, maximum_bytes=10)
    assert session.responses[0].closed and transport.failed


@pytest.mark.parametrize('url,method', [(dw.BASE+'/v1/projects/x/image:export', 'POST'),
    ('https://example.com/a', 'GET'), (dw.BASE+'/v1/projects/x/thumbnails', 'GET'),
    ('http://earthengine.googleapis.com'+dw.ALGORITHMS_PATH, 'GET')])
def test_other_sdk_endpoints_refused_before_io(url, method):
    session = Session(); transport = dw.MetadataTransport(session)
    with pytest.raises(PermissionError): transport.request(url, method=method)
    assert not session.calls


def test_successful_schema_is_cached_not_reread():
    session = Session(); transport = dw.MetadataTransport(session); transport._token = 'synthetic'
    url = dw.BASE+'/$discovery/rest?version=v1&prettyPrint=false'
    transport.request(url); transport.request(url)
    assert len(session.calls) == 1 and session.responses[0].closed
    assert session.calls[0][2]['headers']['Authorization'] == 'Bearer synthetic'
    assert 'x-goog-user-project' not in session.calls[0][2]['headers']
    transport.request(dw.BASE+dw.ALGORITHMS_PATH)
    assert session.calls[1][2]['headers']['x-goog-user-project'] == dw.PROJECT


def test_http_error_diagnostic_redacts_token_and_is_bounded():
    session = Session(); session.status = 403
    session.body = encode({'error': {'status': 'PERMISSION_DENIED', 'message': 'denied synthetic-secret'}})
    transport = dw.MetadataTransport(session); transport._token = 'synthetic-secret'
    with pytest.raises(ValueError): transport.request(dw.BASE+dw.ALGORITHMS_PATH)
    assert transport.log[0]['server_status'] == 'PERMISSION_DENIED'
    assert transport.log[0]['server_message'] == 'denied [REDACTED]'
    assert 'synthetic-secret' not in json.dumps(transport.log)
    assert session.responses[0].closed and transport.failed


def test_authentication_is_one_shot_and_no_secrets_logged(monkeypatch):
    from google.auth import crypt, jwt
    monkeypatch.setattr(crypt.RSASigner, 'from_service_account_info', lambda info: object())
    monkeypatch.setattr(jwt, 'encode', lambda signer, payload: b'synthetic-assertion')
    info = dict(type='service_account', project_id=dw.PROJECT,
        client_email='vizag-modal-ee@'+dw.PROJECT+'.iam.gserviceaccount.com', token_uri=dw.TOKEN_URL)
    session = Session(); session.body = b'{"access_token":"synthetic-secret","token_type":"Bearer","expires_in":3600}'
    transport = dw.MetadataTransport(session); transport.authenticate(info)
    assert len(session.calls) == 1 and transport._token == 'synthetic-secret'
    assert 'synthetic-secret' not in json.dumps(transport.log)
    assert 'synthetic-assertion' not in json.dumps(transport.log)
    with pytest.raises(PermissionError): transport.authenticate(info)
    assert len(session.calls) == 1
    info['token_uri'] = 'https://example.com/token'
    with pytest.raises(PermissionError): dw.MetadataTransport(Session()).authenticate(info)


def test_only_exact_planned_expression_evaluated_once(ee_api):
    queries = planned(ee_api); session = Session(); session.body = b'{"result": []}'
    transport = dw.MetadataTransport(session); transport._token = 'synthetic'; transport.register(queries)
    assert transport.evaluate(queries[0]) == []
    assert session.calls[0][2]['timeout'] == (15, 120)
    assert transport.log[0]['read_timeout_seconds'] == 120
    with pytest.raises(PermissionError): transport.evaluate(queries[0])
    assert len(session.calls) == 1
    transport = dw.MetadataTransport(Session()); transport.register(queries)
    bad = copy.deepcopy(queries[0]); bad['expression'] = {'constantValue': [1]}
    with pytest.raises(PermissionError): transport.evaluate(bad)
    assert not transport.session.calls


def test_timeout_change_keeps_bootstrap_bounded_and_value_failure_latched(ee_api):
    session = Session(); transport = dw.MetadataTransport(session); transport._token = 'synthetic'
    transport.request(dw.BASE+dw.ALGORITHMS_PATH)
    assert session.calls[0][2]['timeout'] == (15, 45)
    queries = planned(ee_api); transport.register(queries)
    session.error = True
    with pytest.raises(ConnectionError): transport.evaluate(queries[0])
    with pytest.raises(PermissionError): transport.evaluate(queries[1])
    assert len(session.calls) == 2
    assert session.calls[1][2]['timeout'] == (15, 120)
    assert session.calls[1][2]['allow_redirects'] is False
    assert transport.failed


def test_bounded_bundle_integrity_and_create_only(tmp_path):
    artifacts = {name: b'{}' for name in control.FILES}
    bundle = control.pack({'status': 'd2_metadata_collected_pixel_gate_closed'}, artifacts)
    target = tmp_path/'new'; control.publish_bundle(target, bundle)
    with pytest.raises(FileExistsError): control.publish_bundle(target, bundle)
    bad = copy.deepcopy(bundle); bad['files']['source-lock.json'] = 'eA=='
    with pytest.raises(ValueError): control.publish_bundle(tmp_path/'bad', bad)
    assert not (tmp_path/'bad').exists()
    with pytest.raises(ValueError): control.pack({'status': 'failed'}, artifacts)
    with pytest.raises(ValueError): control.pack({'status': 'failed', 'oversize': 'x'*1048576}, {})
