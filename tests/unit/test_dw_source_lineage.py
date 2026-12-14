"""Offline synthetic faults plus pinned real candidate membership; Modal only."""
import copy
import json
from pathlib import Path
import pytest
import yaml

from tests.unit.test_dw_metadata import ee_api, Session
from src.labels import dw_source_lineage as lineage
from src.labels.dw_metadata import MetadataTransport, expression_functions
from src.utils.dw_metadata_control import pack, publish_bundle
from src.utils.source_snapshot import ignore_generated_source


def selected():
    return json.loads(Path('/opt/vizag-lineage/selected.json').read_bytes())


def source(entry):
    scene = entry['scene']; identity = lineage.product_identity(scene['product_id'], '2A')
    return dict(zip(lineage.PROPERTIES, [entry['candidates'][0]['system:index'],
        entry['candidates'][0]['system:time_start'], scene['product_id'].replace('MSIL2A', 'MSIL1C'),
        'synthetic-granule', 'synthetic-datatake', 'Sentinel-2'+identity['platform'][-1],
        int(identity['orbit']), 'DESCENDING', identity['tile'], None, None, None]))


def test_exact_policy_and_real_24_candidate_membership():
    data = selected(); lineage.validate_candidates(data)
    config = yaml.safe_load(Path('/opt/vizag-lineage/scope.yaml').read_bytes())
    lineage.validate_policy(config)
    config['collection'] = 'COPERNICUS/S2_HARMONIZED'
    with pytest.raises(ValueError): lineage.validate_policy(config)
    config['collection'] = lineage.COLLECTION; config['fits_authorized'] = True
    with pytest.raises(PermissionError): lineage.validate_policy(config)


def test_exact_metadata_graph_budget_and_no_pixel_operations(ee_api):
    planned = lineage.queries(ee_api, selected())
    transport = lineage.LineageTransport(Session(), maximum_queries=24); transport.register(planned)
    assert len(transport.allowed) == 24
    names = set.union(*(expression_functions(p['expression']) for p in planned))
    assert names <= lineage.LineageTransport.metadata_functions and 'Filter.equals' in names
    assert not {'Image.load', 'Image.reduceRegion', 'List.map'} & names
    encoded = json.dumps([p['expression'] for p in planned])
    assert 'COPERNICUS/S2' in encoded and 'S2_HARMONIZED' not in encoded
    assert 'numOptional' in encoded
    with pytest.raises(ValueError): MetadataTransport(Session(), maximum_queries=24)
    transport._token = 'synthetic'
    transport.session.body = b'{"result":[]}'
    assert transport.evaluate(planned[0]) == []
    assert transport.log[-1]['maximum_response_bytes'] == 65536
    with pytest.raises(PermissionError): transport.evaluate(planned[0])


def test_all24_synthetic_source_invariants_pass_without_pixel_or_training_claim(ee_api):
    planned = lineage.queries(ee_api, selected()); journal = []
    summary = lineage.collect(planned, lambda p: [source(p['entry'])], journal)
    assert len(journal) == 24 and summary['epochs'] == {'2020': 8, '2022': 8, '2024': 8}
    assert summary['acquisition_identity_verified']
    assert not summary['raw_pixels_provenance_verified']
    assert not summary['label_dip_cause_established'] and not summary['training_authorized']


@pytest.mark.parametrize('fault', ['missing', 'duplicate', 'schema', 'time', 'orbit', 'spacecraft',
    'tile', 'product_level', 'product_orbit', 'cloud', 'missing_identity', 'bool_orbit', 'nan', 'generation'])
def test_contradictory_source_metadata_fails_closed(fault):
    entry = selected()[0]; row = source(entry); raw = [row]
    if fault == 'missing': raw = []
    if fault == 'duplicate': raw = [row, row]
    if fault == 'schema': row['unrequested'] = 1
    if fault == 'time': row['system:time_start'] = 0
    if fault == 'orbit': row['SENSING_ORBIT_NUMBER'] += 1
    if fault == 'spacecraft': row['SPACECRAFT_NAME'] = 'unknown'
    if fault == 'tile': row['MGRS_TILE'] = '44QQF'
    if fault == 'product_level': row['PRODUCT_ID'] = entry['scene']['product_id']
    if fault == 'product_orbit': row['PRODUCT_ID'] = row['PRODUCT_ID'].replace('_R076_', '_R077_')
    if fault == 'cloud': row['CLOUDY_PIXEL_PERCENTAGE'] = 36
    if fault == 'missing_identity': row['PRODUCT_ID'] = None
    if fault == 'bool_orbit': row['SENSING_ORBIT_NUMBER'] = True
    if fault == 'nan': row['CLOUDY_PIXEL_PERCENTAGE'] = float('nan')
    if fault == 'generation': row['GENERATION_TIME'] = 'not-a-time'
    with pytest.raises(lineage.LineageValidationError): lineage.validate_source(entry, raw)


def test_processing_generation_differences_are_not_false_acquisition_mismatches():
    entry = selected()[0]; row = source(entry)
    identity = lineage.product_identity(row['PRODUCT_ID'], '1C')
    row['PRODUCT_ID'] = row['PRODUCT_ID'].replace('_N'+identity['baseline']+'_', '_N0209_')
    row['PROCESSING_BASELINE'] = '02.09'; row['GENERATION_TIME'] = 1580000000000
    checked = lineage.validate_source(entry, [[row[k] for k in lineage.PROPERTIES]])
    assert checked['acquisition_identity_verified'] and not checked['cloud_eligibility_verified']


def test_failure_preserves_progress_and_precise_metadata_not_credentials(ee_api):
    planned = lineage.queries(ee_api, selected()); journal = []; calls = []
    def evaluate(query):
        calls.append(query['id']); row = source(query['entry'])
        if len(calls) == 2: row['SENSING_ORBIT_NUMBER'] += 1
        return [row]
    with pytest.raises(lineage.LineageValidationError) as failure: lineage.collect(planned, evaluate, journal)
    assert len(journal) == 1 and len(calls) == 2
    diagnostic = failure.value.diagnostic
    assert diagnostic['clause'] == 'spacecraft_orbit_tile_fields'
    assert len(json.dumps(diagnostic)) < 4096
    assert set(diagnostic['rejected_metadata']) <= set(lineage.PROPERTIES)


def test_candidate_duplicates_and_mutated_plan_are_rejected_before_io(ee_api):
    data = selected(); data[-1] = copy.deepcopy(data[0])
    with pytest.raises(ValueError): lineage.validate_candidates(data)
    planned = lineage.queries(ee_api, selected()); planned[0]['source_asset_index'] = 'unapproved'
    calls = []
    with pytest.raises(ValueError): lineage.collect(planned, lambda p: calls.append(p), [])
    assert not calls


def test_lineage_output_contract_is_create_only(tmp_path):
    bundle = pack({'status': 'source_lineage_acquisitions_verified_pixel_gate_closed'},
        {'source-lock.json': b'{}', 'acquisition-lineage.json': b'[]'})
    publish_bundle(tmp_path/'new', bundle)
    with pytest.raises(FileExistsError): publish_bundle(tmp_path/'new', bundle)


@pytest.mark.parametrize('path,excluded', [
    ('utils/__pycache__/dw_metadata_control.cpython-311.pyc', True),
    ('utils\\__pycache__\\dw_metadata_control.cpython-312.pyc', True),
    ('__pycache__', True), ('old.pyo', True), ('utils/dw_metadata_control.py', False),
    ('fixtures/raw.json', False), ('source_snapshot.py', False)])
def test_snapshot_ignores_bytecode_only_and_keeps_source_evidence(path, excluded):
    assert ignore_generated_source(path) is excluded


def test_real_first_source_response_verifies_identity_but_reports_one_ms_difference():
    saved = json.loads(Path('/opt/vizag-lineage/first-source-receipt.json').read_bytes())
    row = saved['rejected_metadata_diagnostic']['rejected_metadata']
    checked = lineage.validate_source(selected()[0], [row])
    assert checked['acquisition_identity_verified']
    assert checked['source_minus_dw_time_milliseconds'] == 1
    assert checked['system_time_metadata_equal'] is False
    assert not checked['raw_pixels_provenance_verified'] and not checked['training_authorized']


@pytest.mark.parametrize('delta', [-1, 0, 1, 1000])
def test_clock_offsets_are_reported_not_tuned_to_accept_one_example(delta):
    entry = selected()[0]; row = source(entry); row['system:time_start'] += delta
    checked = lineage.validate_source(entry, [row])
    assert checked['source_minus_dw_time_milliseconds'] == delta
    assert checked['system_time_metadata_equal'] == (delta == 0)
    row['PRODUCT_ID'] = row['PRODUCT_ID'].replace('_R076_', '_R077_')
    with pytest.raises(lineage.LineageValidationError): lineage.validate_source(entry, [row])
