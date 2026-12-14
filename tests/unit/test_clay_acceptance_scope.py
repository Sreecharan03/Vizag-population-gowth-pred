"""Offline A1 scope gates, including the real saved measured scope (no pixels)."""
import copy
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.models.clay_acceptance_scope import (
    AcceptanceStore, MAX_BYTES, MAX_GETS, MAX_HEADS,
    build_scope, check_c2a_parity, scope_sha256,
)


@pytest.fixture
def evidence():
    root = Path(os.environ['CLAY_A1_SCOPE_FIXTURES'])
    return {name: json.loads((root/(name+'.json')).read_bytes())
            for name in ('lock', 'plans', 'review', 'prior', 'c2a')}


def assemble(e):
    return build_scope(e['lock'], e['plans'], e['review'], e['prior'])


def test_exact_saved_2020_scope(evidence):
    scope = assemble(evidence)
    assert (scope['maximum_bytes'], scope['maximum_gets'], scope['maximum_heads']) == (MAX_BYTES, MAX_GETS, MAX_HEADS)
    assert len(scope['cells']) == 12 and scope['cell_dates'] == 96
    assert {s['epoch'] for s in scope['sources']} == {2020}
    assert len({s['scene_id'] for s in scope['sources']}) == 8
    assert all(len(s['windows']) == 12 for s in scope['sources'])
    assert scope['full_object_hash_reverified'] is False
    assert scope['model_fits'] == scope['b2_writes'] == 0
    assert scope_sha256(scope) == scope_sha256(copy.deepcopy(scope))


def test_no_endpoint_labels_or_case_groups_in_scope(evidence):
    scope = assemble(evidence)
    assert all(isinstance(c, str) for c in scope['cells'])
    for field in ('endpoints', 'modal_built_fraction', 'drop_rebound', 'matched_reversal'):
        assert field not in json.dumps(scope)


@pytest.mark.parametrize('field', ['version_id', 'epoch', 'scene_id', 'role'])
def test_envelope_identity_drift_rejected(evidence, field):
    evidence['review']['sources'][0][field] = 'changed'
    with pytest.raises((ValueError, KeyError)):
        assemble(evidence)


@pytest.mark.parametrize('name', ['lock', 'plans', 'review'])
def test_duplicate_source_rejected(evidence, name):
    rows = evidence[name] if name == 'plans' else evidence[name]['sources']
    rows.append(copy.deepcopy(rows[0]))
    with pytest.raises(ValueError, match='Duplicate'):
        assemble(evidence)


@pytest.mark.parametrize('mutation', ['block', 'bytes', 'get_count', 'window', 'missing_cell', 'duplicate_window'])
def test_scope_budget_and_geometry_drift_rejected(evidence, mutation):
    if mutation == 'block':
        evidence['review']['sources'][0]['allowed_block_indices'].append(-1)
    elif mutation == 'bytes':
        evidence['review']['sources'][0]['candidate_payload_bytes'] += 1
    elif mutation == 'get_count':
        evidence['review']['sources'][0]['candidate_range_gets'] += 1
    elif mutation == 'window':
        evidence['plans'][0]['windows'][0]['source_window'][0] += 1
    elif mutation == 'missing_cell':
        evidence['plans'][0]['windows'].pop()
    else:
        evidence['plans'][0]['windows'].append(copy.deepcopy(evidence['plans'][0]['windows'][0]))
    with pytest.raises(ValueError):
        assemble(evidence)


def test_scope_missing_scene_or_epoch_rejected(evidence):
    evidence['lock']['sources'][0]['epoch'] = 2022
    with pytest.raises(ValueError):
        assemble(evidence)


def test_store_caps_and_hash_bound_before_client_use(evidence):
    scope = assemble(evidence)
    client = SimpleNamespace(meta=SimpleNamespace(config=SimpleNamespace(retries={'total_max_attempts': 1})))
    store = AcceptanceStore(client, scope, expected_scope_sha256=scope_sha256(scope))
    assert (store.maximum_bytes, store.maximum_gets, store.maximum_heads) == (MAX_BYTES, MAX_GETS, MAX_HEADS)
    assert store.get_attempts == store.head_attempts == store.reserved_bytes == 0
    with pytest.raises(PermissionError, match='hash'):
        AcceptanceStore(None, scope, expected_scope_sha256='0'*64)
    with pytest.raises(PermissionError, match='retries'):
        AcceptanceStore(SimpleNamespace(meta=SimpleNamespace(config=SimpleNamespace(retries={}))),
                        scope, expected_scope_sha256=scope_sha256(scope))


def test_saved_c2a_reference_parity(evidence):
    reference = evidence['c2a']
    result = check_c2a_parity(reference['range_receipts'], reference['diagnostics'], reference)
    assert result == dict(passed=True, exact_block_hashes=359, exact_decoded_window_hashes=24)


@pytest.mark.parametrize('mutation', ['range_hash', 'range_short', 'range_duplicate',
    'range_missing', 'window_hash', 'window_duplicate', 'window_missing', 'version'])
def test_c2a_parity_fails_closed(evidence, mutation):
    reference = evidence['c2a']
    ranges, decoded = copy.deepcopy(reference['range_receipts']), copy.deepcopy(reference['diagnostics'])
    if mutation == 'range_hash': ranges[0]['sha256'] = '0'*64
    elif mutation == 'range_short': ranges[0]['completed_bytes'] -= 1
    elif mutation == 'range_duplicate': ranges.append(copy.deepcopy(ranges[0]))
    elif mutation == 'range_missing': ranges.pop()
    elif mutation == 'version': ranges[0]['version_id'] = 'different'
    elif mutation == 'window_hash': decoded[0]['sha256_decoded_array'] = '0'*64
    elif mutation == 'window_duplicate': decoded.append(copy.deepcopy(decoded[0]))
    else: decoded.pop()
    with pytest.raises(ValueError):
        check_c2a_parity(ranges, decoded, reference)
