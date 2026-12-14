"""Offline executor tests. Synthetic arrays and saved masks only, no live data."""
import copy
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from src.models import clay_acceptance_executor as module
from src.models.clay_acceptance_executor import (accept_patch, archive_embeddings,
    execute_pixels, read_source, reference_masks, SUCCESS)
from src.datasets.clay_decoder_probe import DecoderStore
from src.preprocessing.scl_mask import MaskPolicy
from src.labels.sentinel_joint_support import daily_masks
from src.utils.io import load_config
from tests.unit.test_clay_acceptance import PatchEncoder, patch
from tests.unit.test_clay_decoder_probe import tiff_scope, Events

MASK = load_config('preprocessing')['mask']


def reference(p):
    return daily_masks(p['reflectance'][:, 39:93, 39:93], p['scl'][39:93, 39:93],
                       MaskPolicy.from_mapping(MASK))['valid']


def test_accepted_patch_exact_three_forwards_and_finite_vector():
    p = patch(); p['scl'][5:8, 5:8] = 8
    row, vector = accept_patch(p, reference(p), PatchEncoder(), torch, 'cpu', MASK)
    assert row['encoded'] and row['forward_invocations'] == 3
    assert row['repeat_bitwise_equal'] and row['invalid_value_invariance']
    assert vector.shape == (2048,) and np.isfinite(vector).all()


def test_rejected_date_is_not_encoded():
    p = patch(); p['aoi'][:] = False
    row, vector = accept_patch(p, reference(p), None, None, 'cpu', MASK)
    assert vector is None and not row['encoded'] and row['forward_invocations'] == 0


def test_parity_failure_happens_before_forward():
    p = patch()
    with pytest.raises(ValueError, match='parity'):
        accept_patch(p, ~reference(p), None, None, 'cpu', MASK)


def test_nonrepeatable_encoder_rejected(monkeypatch):
    p = patch(); count = [0]
    def changed(*args):
        count[0] += 1
        return np.full((1, 257, 1024), count[0], np.float32)
    monkeypatch.setattr(module, 'encode', changed)
    with pytest.raises(ValueError, match='repeat'):
        accept_patch(p, reference(p), PatchEncoder(), torch, 'cpu', MASK)
    assert count[0] == 3


def test_real_synthetic_tiff_decoder_matches_c2a_hashes():
    import hashlib
    client, scope = tiff_scope()
    store = DecoderStore(client, scope)
    client.meta.events.register('', store.guard, '')
    with __import__('rasterio').Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_PAM_ENABLED=False,
                                 GDAL_HTTP_MAX_RETRY=0, VSI_CACHE=False):
        for spec in scope['sources']:
            spec['scene_id'] = scope['scene_id']
            arrays, diagnostics = read_source(store, spec)
            assert len(arrays) == len(diagnostics) == 12
            for row in diagnostics:
                a, extent = arrays[row['grid_id']]
                assert row['sha256_decoded_array'] == hashlib.sha256(a.tobytes()).hexdigest()
                assert extent.all()
    assert not store.cache and not store.failed and store.head_attempts == 2


@pytest.mark.parametrize('fault', ['connection', 'short', 'status', 'version'])
def test_native_read_failure_is_fatal_without_retry(fault):
    client, scope = tiff_scope(); client.fault = fault
    store = DecoderStore(client, scope)
    client.meta.events.register('', store.guard, '')
    spec = dict(scope['sources'][0], scene_id=scope['scene_id'])
    with pytest.raises(Exception):
        read_source(store, spec)
    assert store.failed and store.get_attempts == 1


def synthetic_pipeline(monkeypatch):
    cells = ['EPSG32644_E1415_N3920']+['synthetic_'+str(i) for i in range(11)]
    sources = []
    for di in range(8):
        for role in ('reflectance', 'scl'):
            sources.append(dict(key=f'{di}_{role}', role=role, scene_id=f'scene_{di}', epoch=2020,
                acquired_at=f'2020-01-{di+1:02d}T05:00:00+00:00', historical={}))
    scope = dict(cells=cells, sources=sources)
    class Store:
        def __init__(self, *a, **kw):
            self.logs, self.head_diagnostics = [], []
            self.reserved_bytes = self.completed_bytes = self.get_attempts = self.head_attempts = 0
            self.first_error = self.rejection = None
            self.failed = False
        def guard(self, *a, **kw): pass
        def check(self):
            if self.failed: raise PermissionError('stopped')
    def decode(store, spec):
        store.head_attempts += 1
        raw = np.full((6, 132, 132), .2, np.float32) if spec['role'] == 'reflectance' else np.full((1, 132, 132), 4, np.uint8)
        if spec['role'] == 'scl':
            raw[0, 8:10, 8:10] = 8  # Invalid interior context, not just discarded halo.
        return {grid: (raw.copy(), np.ones((132, 132), bool)) for grid in cells}, []
    monkeypatch.setattr(module, 'AcceptanceStore', Store)
    monkeypatch.setattr(module, 'read_source', decode)
    monkeypatch.setattr(module, 'check_c2a_parity', lambda *a: dict(passed=True))
    monkeypatch.setattr(module, 'source_aoi', lambda spec, grid, geom: np.full((132, 132), grid != cells[0], bool))
    refs = {(f'scene_{di}', grid): np.ones((50, 50), bool) for di in range(8) for grid in cells}
    client = SimpleNamespace(meta=SimpleNamespace(events=Events()))
    return client, scope, refs


def run_synthetic(monkeypatch, encoder=None, torch_module=None, device='cpu'):
    client, scope, refs = synthetic_pipeline(monkeypatch)
    result, arrays = execute_pixels(client, scope, 'synthetic', {}, refs, [],
        encoder or PatchEncoder(), torch_module or torch, device, MASK, approved=True)
    assert client.meta.events.active is None
    return result, arrays


def test_complete_pipeline_explicit_abstention_and_bindings(monkeypatch):
    result, arrays = run_synthetic(monkeypatch)
    assert result['status'] == SUCCESS, result
    assert len(result['patch_qc']) == 96 and result['forward_invocations'] == 88*3
    assert result['accepted_cell_years'] == 11 and result['abstained_cell_years'] == 1
    assert arrays['date_vectors'].shape == (88, 2048)
    assert arrays['cell_vectors'].shape == (11, 2048)
    assert 0 not in arrays['cell_indices'] and 0 not in arrays['date_cell_indices']
    assert result['cell_years'][0]['evidence_available'] is False


def test_full_pipeline_c2a_failure_stops_before_first_forward(monkeypatch):
    client, scope, refs = synthetic_pipeline(monkeypatch)
    def fail(*a): raise ValueError('parity')
    monkeypatch.setattr(module, 'check_c2a_parity', fail)
    result, arrays = execute_pixels(client, scope, 'synthetic', {}, refs, [], None, None, 'cpu', MASK, approved=True)
    assert result['status'] != SUCCESS and result['gate'] == 'G3_C2a_parity'
    assert arrays is None and result['head_attempts'] == 2 and not result['patch_qc']


def test_approval_required_before_client_use():
    with pytest.raises(PermissionError):
        execute_pixels(None, None, None, None, None, None, None, None, None, None)


def test_numeric_bounded_archives_only():
    with np.load(io.BytesIO(archive_embeddings(None)), allow_pickle=False) as archive:
        assert archive.files == []
    with pytest.raises(ValueError): archive_embeddings({'raw_pixels': np.zeros((1,), np.float32)})


def test_saved_mask_reference_bindings():
    from src.datasets.joint_support_executor import numeric_masks
    from src.models.clay_acceptance_scope import build_scope
    root = Path(os.environ['CLAY_A1_SCOPE_FIXTURES'])
    saved = {n: json.loads((root/(n+'.json')).read_bytes()) for n in ('lock', 'plans', 'review', 'prior')}
    scope = build_scope(saved['lock'], saved['plans'], saved['review'], saved['prior'])
    live = Path(os.environ['CLAY_A1_EXECUTOR_FIXTURES'])
    arrays = numeric_masks((live/'masks').read_bytes())
    lock, completion = [json.loads((live/n).read_bytes()) for n in ('joint_lock', 'completion')]
    refs = reference_masks(scope, arrays, lock, completion)
    assert len(refs) == 96 and all(a.dtype == bool and a.shape == (50, 50) for a in refs.values())
    lock['records'][0]['grid_id'] = 'bad'
    with pytest.raises(ValueError): reference_masks(scope, arrays, lock, completion)
