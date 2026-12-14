"""Offline synthetic D0 IO, scientific contracts and create-only transport."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from src.labels import diagnosis_d0 as d0
from src.labels.growth_labels import build_transition_labels
from src.labels.scientific_diagnosis import diagnose_labels
from src.utils import label_diagnosis_control as control


def fixture():
    config = yaml.safe_load(Path('/opt/vizag-d0/scope.yaml').read_bytes())
    lc = yaml.safe_load(Path('/opt/vizag-d0/label.yaml').read_bytes())
    lc['part5_2'].update(expected_cells=1, expected_rows=3)
    fractions = [.12, .36, .12, .36]
    e = pd.DataFrame([dict(grid_id='EPSG32644_E1402_N3996', epoch=y,
        evidence_available=True, aoi_pixel_count=2500, modal_built_pixel_count=int(f*2500),
        modal_built_fraction=f, mean_built_probability=f,
        spatial_stddev_built_probability=.1, mean_temporal_stddev=.03,
        minimum_valid_observation_count=4, mean_valid_observation_count=6.)
        for y, f in zip([2018, 2020, 2022, 2024], fractions)])
    water = e[['grid_id', 'epoch']].assign(water_evidence_available=True,
        water_valid_pixel_count=2500, water_pixel_count=0, water_fraction=0.)
    policy = dict(lc['part5_2'], already_built_exclusion_pct=90)
    t = build_transition_labels(e, e[['grid_id', 'epoch']].assign(model_eligible_cell=True), water, policy)
    old_config = dict(expected_cells=1, expected_evidence_rows=4, expected_transition_rows=3,
        epochs=[2018, 2020, 2022, 2024], transitions=[[2018, 2020], [2020, 2022], [2022, 2024]],
        maximum_observations=64, absolute_fraction_tolerance=1e-10, relative_fraction_tolerance=0)
    metrics = ['modal_built_fraction', 'mean_built_probability', 'spatial_stddev_built_probability',
        'mean_temporal_stddev', 'mean_valid_observation_count', 'minimum_valid_observation_count', 'aoi_pixel_count']
    prior = {'configuration': old_config, 'diagnostics': {'common_eligible_cells': 1,
        'epochs': {str(row.epoch): {'unsupported_cells': 0, 'supported': {'rows': 1,
            'metrics': {name: {'mean': float(getattr(row, name))} for name in metrics}}}
            for row in e.itertuples()},
        'transitions': [{'start_epoch': a, 'end_epoch': b,
            'groups': {name: {'rows': count} for name, count in [('all_supported', 1),
                ('eligible', 1), ('common_eligible', 1), ('mapped_growth', growth),
                ('large_decline', 1-growth), ('near_threshold', 0)]}}
            for (a, b), growth in zip([(2018, 2020), (2020, 2022), (2022, 2024)], [1, 0, 1])],
        'reversals': [{'years': years, 'groups': {'rise_drop': {'cells': rise},
            'drop_rebound': {'cells': 1-rise}}}
            for years, rise in [([2018, 2020, 2022], 1), ([2020, 2022, 2024], 0)]]}}
    bodies = {}
    for name, frame in [('evidence', e), ('labels', t)]:
        stream = io.BytesIO(); frame.to_parquet(stream, engine='pyarrow', index=False)
        bodies[name] = stream.getvalue()
    specs = {name: dict(key='fixture/'+name, bytes=len(body), sha256=control.digest(body), version_id='v1')
        for name, body in bodies.items()}
    for name, table in [('evidence_manifest', 'evidence'), ('label_manifest', 'labels')]:
        bodies[name] = control.encode({'outputs': [specs[table]]})
        specs[name] = dict(key='fixture/'+name, bytes=len(bodies[name]),
            sha256=control.digest(bodies[name]), version_id='v1')
    config['sources'] = specs
    config['maximum_source_bytes'] = sum(map(len, bodies.values()))
    cases = [{'grid_id': e.iloc[0].grid_id, 'group': 'drop_rebound'}]
    return config, lc, e, t, prior, cases, bodies


class Client:
    def __init__(self, config, bodies):
        self.objects = {s['key']: (s, bodies[role]) for role, s in config['sources'].items()}
        self.calls, self.streams = [], []
        self.fault = None

    def response(self, operation, params):
        self.calls.append((operation, params))
        spec, body = self.objects[params['Key']]
        if self.fault == 'network':
            raise ConnectionError('Synthetic transport failure')
        response = dict(ContentLength=spec['bytes'], VersionId='v1', ResponseMetadata={'HTTPStatusCode': 200})
        if self.fault == 'size': response['ContentLength'] += 1
        if self.fault == 'version': response['VersionId'] = 'wrong'
        if self.fault == 'status': response['ResponseMetadata']['HTTPStatusCode'] = 206
        if operation == 'GetObject':
            if self.fault == 'hash': body = bytes([body[0] ^ 1])+body[1:]
            if self.fault == 'short': body = body[:-1]
            stream = io.BytesIO(body); self.streams.append(stream); response['Body'] = stream
        return response

    def head_object(self, **params): return self.response('HeadObject', params)
    def get_object(self, **params): return self.response('GetObject', params)


def test_complete_synthetic_run_no_model_or_mutation():
    c, lc, e, t, prior, cases, bodies = fixture()
    client = Client(c, bodies); reader = d0.ExactReader(client, c)
    summary, outputs = d0.run(reader, c, lc, prior, cases)
    assert len(client.calls) == 8 and all(s.closed for s in client.streams)
    assert reader.accounting['verified_bytes'] == c['maximum_source_bytes']
    assert summary['prior_aggregate_checks_reproduced'] and summary['start_time_issued_counts'] is None
    assert summary['common_legacy_eligible_cells'] == 1 and len(summary['cohorts']) == 12
    bundle = control.pack({'status': 'd0_complete_scientific_gates_open'}, outputs)
    decoded = control.validate_bundle(bundle)
    assert set(decoded) == control.OUTPUTS | {'receipt.json'}
    assert len(pd.read_parquet(io.BytesIO(decoded['diagnosis-cells.parquet']))) == 3
    assert json.loads(decoded['diagnosis-summary.json'])['input_labels_changed'] is False


@pytest.mark.parametrize('fault', ['network', 'size', 'version', 'status', 'hash', 'short'])
def test_read_failure_is_not_retried_and_stream_closed(fault):
    c, _, _, _, _, _, bodies = fixture()
    client = Client(c, bodies); client.fault = fault
    reader = d0.ExactReader(client, c); spec = c['sources']['evidence_manifest']
    with pytest.raises((ConnectionError, ValueError)): reader.read(spec)
    previous = len(client.calls)
    with pytest.raises(PermissionError): reader.read(spec)
    assert len(client.calls) == previous and all(s.closed for s in client.streams)
    assert reader.accounting['verified_bytes'] == 0


@pytest.mark.parametrize('fault', ['PutObject', 'DeleteObject', 'ListObjectVersions', 'ListObjectsV2',
                                 'range', 'version', 'bucket', 'key', 'extra'])
def test_guard_refuses_scope_expansion(fault):
    c, _, _, _, _, _, bodies = fixture()
    reader = d0.ExactReader(Client(c, bodies), c)
    s = c['sources']['evidence']; params = dict(Bucket=c['bucket'], Key=s['key'], VersionId='v1')
    operation = fault if fault[0].isupper() else 'GetObject'
    if fault == 'range': params['Range'] = 'bytes=0-1'
    if fault == 'version': params['VersionId'] = 'wrong'
    if fault == 'bucket': params['Bucket'] = 'wrong'
    if fault == 'key': params['Key'] = 'wrong'
    if fault == 'extra': params['RequestPayer'] = 'requester'
    with pytest.raises(PermissionError): reader.guard(SimpleNamespace(name=operation), params)


def test_manifest_binding_rejected_before_table_download():
    c, lc, _, _, prior, cases, bodies = fixture()
    manifest = json.loads(bodies['evidence_manifest']); manifest['outputs'][0]['sha256'] = '0'*64
    bodies['evidence_manifest'] = control.encode(manifest)
    spec = c['sources']['evidence_manifest']; spec.update(bytes=len(bodies['evidence_manifest']), sha256=control.digest(bodies['evidence_manifest']))
    client = Client(c, bodies)
    with pytest.raises(ValueError, match='binding'): d0.run(d0.ExactReader(client, c), c, lc, prior, cases)
    assert len(client.calls) == 2 and client.calls[0][1]['Key'] == spec['key']


@pytest.mark.parametrize('fault', ['fraction_count', 'spatial_stddev', 'exclusion', 'water_count', 'null_bool'])
def test_existing_full_table_validation_reused(fault):
    c, lc, e, t, prior, _, _ = fixture()
    if fault == 'fraction_count': e.loc[0, 'modal_built_pixel_count'] = 1
    if fault == 'spatial_stddev': e.loc[0, 'spatial_stddev_built_probability'] = np.inf
    if fault == 'exclusion': t.loc[0, 'excluded_already_built'] = True
    if fault == 'water_count': t.loc[0, 'water_evidence_t1'] = False
    if fault == 'null_bool': t['label_eligible'] = t.label_eligible.astype(object); t.loc[0, 'label_eligible'] = None
    with pytest.raises((ValueError, RuntimeError)):
        d0.validate_frames(e, t, prior['configuration'], lc)


@pytest.mark.parametrize('column', ['built_evidence_t1', 'built_evidence_t2', 'water_evidence_t1',
    'model_eligible_cell', 'label_eligible', 'negative_delta_flag', 'excluded_missing_evidence',
    'excluded_analysis_ineligible', 'excluded_already_built', 'excluded_majority_water'])
@pytest.mark.parametrize('invalid', [None, 1, 'False'])
def test_all_invalid_transition_flags_rejected_before_arithmetic(column, invalid, monkeypatch):
    from src.datasets import sentinel_evidence_audit
    _, lc, e, t, prior, _, _ = fixture()
    t[column] = t[column].astype(object)
    t.loc[0, column] = invalid
    def no_arithmetic(*args, **kwargs):
        pytest.fail('Arithmetic helper must not receive invalid boolean flags')
    monkeypatch.setattr(sentinel_evidence_audit, 'validate_transition_labels', no_arithmetic)
    with pytest.raises(ValueError, match='Invalid boolean evidence: '+column):
        d0.validate_frames(e, t, prior['configuration'], lc)


@pytest.mark.parametrize('fault', ['common', 'epoch', 'mean', 'period', 'growth', 'trajectory'])
def test_prior_reproduction_mismatch_fails(fault):
    _, _, e, t, prior, cases, _ = fixture()
    epochs, rows, paths, _ = diagnose_labels(e, t, cases)
    old = prior['diagnostics']
    if fault == 'common': old['common_eligible_cells'] += 1
    if fault == 'epoch': old['epochs']['2018']['unsupported_cells'] = 1
    if fault == 'mean': old['epochs']['2018']['supported']['metrics']['modal_built_fraction']['mean'] += .01
    if fault == 'period': old['transitions'][0]['groups']['eligible']['rows'] = 0
    if fault == 'growth': old['transitions'][0]['groups']['mapped_growth']['rows'] = 0
    if fault == 'trajectory': old['reversals'][0]['groups']['rise_drop']['cells'] = 0
    with pytest.raises(ValueError): d0.compare_prior(epochs, rows, paths, prior)


def test_unsupported_cohort_rates_remain_unknown():
    _, _, e, t, _, cases, _ = fixture()
    t.loc[2, ['built_evidence_t2', 'label_eligible']] = False
    t.loc[2, ['built_fraction_t2', 'delta_built_fraction', 'growth_label_candidate']] = np.nan
    e.loc[3, 'evidence_available'] = False
    e.loc[3, ['modal_built_fraction', 'mean_built_probability', 'mean_temporal_stddev', 'mean_valid_observation_count']] = np.nan
    e.loc[3, ['minimum_valid_observation_count', 'aoi_pixel_count']] = 0
    _, rows, _, _ = diagnose_labels(e, t, cases)
    report, common = d0.cohort_report(rows)
    item = next(r for r in report if r['start_epoch'] == 2022 and r['cohort'] == 'all_cells')
    assert item['rows'] == item['unsupported_rows'] == 1 and common == 0
    assert item['flags']['diagnostic_growth']['fraction_of_known'] is None


def test_real_pinned_config_and_approval():
    c = yaml.safe_load(Path('/opt/vizag-d0/scope.yaml').read_bytes())
    prior = json.loads(Path('/opt/vizag-d0/prior.json').read_bytes())
    d0.validate_scope(c, prior, True)
    for key in ['b2_writes_authorized', 'version_listing_authorized', 'image_or_weight_downloads_authorized']:
        changed = copy.deepcopy(c); changed[key] = True
        with pytest.raises(PermissionError): d0.validate_scope(changed, prior, True)
    with pytest.raises(PermissionError): d0.validate_scope(c, prior, False)
    changed = copy.deepcopy(c); changed['sources']['evidence']['version_id'] = 'wrong'
    with pytest.raises(ValueError): d0.validate_scope(changed, prior, True)


def test_bundle_create_only_integrity_and_caps(tmp_path):
    bundle = control.pack({'status': 'd0_complete_scientific_gates_open'}, {name: b'x' for name in control.OUTPUTS})
    target = tmp_path/'new'
    control.publish_bundle(target, bundle)
    with pytest.raises(FileExistsError): control.publish_bundle(target, bundle)
    broken = copy.deepcopy(bundle); broken['files']['source-lock.json'] = 'eQ=='
    with pytest.raises(ValueError): control.publish_bundle(tmp_path/'bad', broken)
    assert not (tmp_path/'bad').exists()
    for bad in [{'wrong': b'x'}, {name: b'x'*(control.MAX_OUTPUT//5+1) for name in control.OUTPUTS}]:
        with pytest.raises(ValueError): control.pack({'status': 'd0_complete_scientific_gates_open'}, bad)
    with pytest.raises(ValueError): control.pack({'status': 'failed'}, {'source-lock.json': b'x'})
    with pytest.raises(ValueError): control.pack({'status': 'failed', 'detail': 'x'*control.MAX_RECEIPT}, {})


def test_real_sdk_parameters_no_listing_or_network():
    import boto3
    from botocore.config import Config
    from botocore.stub import Stubber
    c, _, _, _, _, _, bodies = fixture()
    client = boto3.client('s3', endpoint_url=d0.ENDPOINT, region_name='us-east-005',
        aws_access_key_id='synthetic', aws_secret_access_key='synthetic',
        config=Config(retries={'total_max_attempts': 1}, response_checksum_validation='when_required'))
    reader = d0.ExactReader(client, c); d0.attach_transport_guard(client, reader)
    spec = c['sources']['evidence_manifest']
    params = dict(Bucket=c['bucket'], Key=spec['key'], VersionId='v1')
    response = dict(ContentLength=spec['bytes'], VersionId='v1', ResponseMetadata={'HTTPStatusCode': 200})
    with Stubber(client) as stub:
        stub.add_response('head_object', response, params)
        stub.add_response('get_object', dict(response, Body=io.BytesIO(bodies['evidence_manifest'])), params)
        assert reader.read(spec) == bodies['evidence_manifest']
        stub.assert_no_pending_responses()
    # Exercise SDK event guards directly, including otherwise-valid unreserved requests.
    handlers = {}
    fake = SimpleNamespace(meta=SimpleNamespace(endpoint_url=d0.ENDPOINT,
        events=SimpleNamespace(register=lambda event, handler: handlers.update({event: handler}))))
    d0.attach_transport_guard(fake, reader)
    operation = handlers['before-parameter-build.s3']
    # This second guard has no sent tokens yet; first reserved operation is accepted once.
    operation(model=SimpleNamespace(name='GetObject'), params=params)
    with pytest.raises(PermissionError): operation(model=SimpleNamespace(name='GetObject'), params=params)
    with pytest.raises(PermissionError): operation(model=SimpleNamespace(name='ListObjectVersions'),
        params={'Bucket': c['bucket']})
    sending = handlers['before-send.s3']
    request = SimpleNamespace(url=d0.ENDPOINT+'/bucket/key?versionId=v1', method='GET')
    sending(request=request)
    with pytest.raises(PermissionError): sending(request=request)
    with pytest.raises(PermissionError): sending(request=SimpleNamespace(url='https://example.com/key', method='GET'))
    client.close()
