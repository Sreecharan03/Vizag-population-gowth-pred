"""Saved-metadata inventory gates only. Run on Modal with pinned JSON fixtures."""
import copy
import json
import os
from pathlib import Path

import pytest

from src.datasets.clay_2018_inventory import (
    AUDIT_SHA, ARCHIVE_SHA, PREFIX, build_inventory, load_inventory, pinned_json,
)

GRID_SHA = 'e91a5e855a61b14c3d6a51affce5f908d2afc0a1df7252c84fa3816b57057ccd'


@pytest.fixture
def saved():
    root = Path(os.environ['CLAY_2018_INVENTORY_FIXTURES'])
    raw = {name: (root/name).read_bytes() for name in ('audit', 'archive', 'grid')}
    return raw, {n: json.loads(b) for n, b in raw.items()}


def build(saved):
    raw, data = saved
    return build_inventory(data['audit'], data['archive'], data['grid'], audit_bytes=len(raw['audit']))


def test_saved_inventory_complete_historical_not_fresh(saved):
    raw, _ = saved
    result = load_inventory(raw['audit'], raw['archive'], raw['grid'], grid_sha256=GRID_SHA)
    assert result['source_count'] == 16 and result['scene_count'] == 8
    assert len(result['acquired_dates']) == 8
    assert all(s['epoch'] == 2018 and s['key'].startswith(PREFIX) for s in result['sources'])
    assert all(not s['current_head_verified'] and not s['tiff_layout_verified'] and
               not s['whole_raster_hash_reverified'] for s in result['sources'])
    assert result['b2_requests'] == result['earthengine_requests'] == result['model_fits'] == 0


def test_proposed_budget_is_not_authority(saved):
    result = build(saved)
    scope = result['metadata_proposal']
    assert scope['execution_approved'] is False and scope['downstream_pixel_execution_approved'] is False
    assert scope['complete_decoder_budget'] is False and scope['scientific_cohort_selection'] is False
    assert scope['maximum_combined_payload_bytes'] == 7045029
    assert scope['maximum_total_heads'] == 18 and scope['maximum_total_gets'] == 1026
    assert scope['maximum_cell_date_candidates'] == 50968 and scope['maximum_source_windows'] == 101936
    assert scope['b2_writes'] == scope['checkpoint_bytes'] == scope['encoder_forwards'] == scope['raster_decode_calls'] == 0
    assert scope['outputs']['b2_paths'] == [] and scope['outputs']['create_only']


@pytest.mark.parametrize('which', ['audit', 'archive', 'grid'])
def test_payload_hash_drift_fails_closed(saved, which):
    raw, _ = saved
    raw[which] += b' '
    with pytest.raises(ValueError, match='hash'):
        load_inventory(raw['audit'], raw['archive'], raw['grid'], grid_sha256=GRID_SHA)


def test_duplicate_identity_rejected(saved):
    _, data = saved
    records = data['audit']['audit']['checked_identities']
    records.append(copy.deepcopy(records[0]))
    with pytest.raises(ValueError, match='Duplicate'):
        build(saved)


@pytest.mark.parametrize('mutation', ['remove_role', 'missing_version', 'missing_hash', 'invalid_size', 'outside_cutoff', 'wrong_tile'])
def test_2018_source_fault_rejected(saved, mutation):
    _, data = saved
    records = data['audit']['audit']['checked_identities']
    row = next(r for r in records if r['key'].startswith(PREFIX))
    if mutation == 'remove_role': records.remove(row)
    elif mutation == 'missing_version': row['version_id'] = 'null'
    elif mutation == 'missing_hash': row['sha256'] = 'bad'
    elif mutation == 'invalid_size': row['bytes'] = 0
    elif mutation == 'outside_cutoff': row['key'] = row['key'].replace('20180103', '20180403', 1)
    else: row['key'] = row['key'].replace('T44QQE', 'T44QQF')
    with pytest.raises(ValueError): build(saved)


@pytest.mark.parametrize('mutation', ['snapshot_hash', 'snapshot_size', 'readback', 'grid_crs', 'grid_hash', 'manifest_hash'])
def test_lineage_and_grid_fault_rejected(saved, mutation):
    _, data = saved
    snapshot = next(r for r in data['archive']['publication']['archived_snapshots']
                    if r['source_path'] == 'results/phase3/storage_audit.json')
    if mutation == 'snapshot_hash': snapshot['sha256'] = '0'*64
    elif mutation == 'snapshot_size': snapshot['bytes'] += 1
    elif mutation == 'readback': snapshot['exact_version_readback_verified'] = False
    elif mutation == 'grid_crs': data['grid']['metric_crs'] = 'EPSG:4326'
    elif mutation == 'grid_hash': data['grid']['outputs'][0]['sha256'] = '0'*64
    else:
        next(r for r in data['audit']['audit']['checked_identities'] if r['key'].endswith('/scene_extraction_manifest.jsonl'))['sha256'] = '0'*64
    with pytest.raises(ValueError): build(saved)


def test_completed_a1_scope_is_not_extended_to_2018():
    from src.models.clay_adapter import validate_acquisition
    with pytest.raises(ValueError, match='outside'):
        validate_acquisition('2018-01-03T04:52:01+00:00', 2018)
