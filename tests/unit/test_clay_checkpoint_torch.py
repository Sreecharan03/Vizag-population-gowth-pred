"""Executed on frozen C0 Modal image; production image need not install torch."""
import pickle
import pytest
torch = pytest.importorskip('torch')
from src.models.clay_checkpoint import (PREFIX, inspect_state, tensor_schema,
    strict_load, restricted_load, validate_output, check_equivalence, read_reviewed_unused)


def reviewed_keys():
    import os
    from pathlib import Path
    return read_reviewed_unused(Path(os.environ['CLAY_C1_REVIEWED_RECEIPT']).read_bytes())


def test_exact_measured_inventory_strict_load_without_teacher_or_decoder():
    model, expected, checkpoint = fixture()
    allowed = reviewed_keys()
    assert len(allowed) == 410
    checkpoint['state_dict'].update({key: torch.zeros(1) for key in allowed})
    inventory, loaded = strict_load(model, checkpoint, expected, torch, allowed)
    assert loaded and inventory['unapproved_unused_keys'] == []
    assert inventory['missing_reviewed_unused_keys'] == []


@pytest.mark.parametrize('fault', ['unknown_teacher', 'unknown_decoder', 'missing', 'renamed', 'encoder_missing'])
def test_exact_inventory_gate_rejects_drift_before_load(fault, monkeypatch):
    model, expected, checkpoint = fixture()
    allowed = reviewed_keys()
    checkpoint['state_dict'].update({key: torch.zeros(1) for key in allowed})
    if fault == 'unknown_teacher': checkpoint['state_dict']['model.teacher.unreviewed'] = torch.zeros(1)
    if fault == 'unknown_decoder': checkpoint['state_dict']['model.decoder.unreviewed'] = torch.zeros(1)
    if fault == 'missing': del checkpoint['state_dict'][sorted(allowed)[0]]
    if fault == 'renamed':
        value = checkpoint['state_dict'].pop(sorted(allowed)[0])
        checkpoint['state_dict']['model.proj.unreviewed'] = value
    if fault == 'encoder_missing': del checkpoint['state_dict'][PREFIX+'weight']
    monkeypatch.setattr(model, 'load_state_dict', lambda *a, **k: pytest.fail('Must stop before load'))
    if fault == 'encoder_missing':
        with pytest.raises(ValueError): strict_load(model, checkpoint, expected, torch, allowed)
    else:
        inventory, loaded = strict_load(model, checkpoint, expected, torch, allowed)
        assert not loaded
        assert inventory['unapproved_unused_keys'] or inventory['missing_reviewed_unused_keys']


class UnapprovedCheckpointObject:
    pass


def fixture():
    model = torch.nn.Linear(2, 2)
    expected = tensor_schema(model.state_dict())
    checkpoint = {'state_dict': {PREFIX+k: v.clone() for k,v in model.state_dict().items()}}
    return model, expected, checkpoint


def test_actual_restricted_load_and_strict_state(tmp_path):
    model, expected, checkpoint = fixture()
    path = tmp_path/'small.ckpt'
    torch.save(checkpoint, path)
    loaded = restricted_load(path, torch)
    inventory, passed = strict_load(model, loaded, expected, torch)
    assert passed and inventory['unused_keys'] == []


def test_unrestricted_object_rejected_without_fallback(tmp_path):
    path = tmp_path/'unsafe.ckpt'
    torch.save({'state_dict': {}, 'object': UnapprovedCheckpointObject()}, path)
    with pytest.raises(pickle.UnpicklingError):
        restricted_load(path, torch)


@pytest.mark.parametrize('fault', ['missing', 'shape', 'dtype', 'nan', 'nontensor', 'wrong_prefix'])
def test_encoder_state_faults(fault):
    model, expected, checkpoint = fixture()
    state = checkpoint['state_dict']
    key = PREFIX+'weight'
    if fault == 'missing': del state[key]
    if fault == 'shape': state[key] = torch.zeros(1)
    if fault == 'dtype': state[key] = state[key].double()
    if fault == 'nan': state[key][0,0] = float('nan')
    if fault == 'nontensor': state[key] = 'bad'
    if fault == 'wrong_prefix': state['encoder.weight'] = state.pop(key)
    with pytest.raises(ValueError):
        strict_load(model, checkpoint, expected, torch)


def test_unknown_unused_keys_stop_before_load(monkeypatch):
    model, expected, checkpoint = fixture()
    checkpoint['state_dict']['teacher.weight'] = torch.zeros(1)
    monkeypatch.setattr(model, 'load_state_dict', lambda *a, **k: pytest.fail('Must not load'))
    inventory, passed = strict_load(model, checkpoint, expected, torch)
    assert not passed and inventory['unapproved_unused_keys'] == ['teacher.weight']


def test_output_order_mask_and_finite_gates():
    encoded = torch.zeros(1,257,1024)
    order = torch.arange(256).reshape(1,256)
    empty = torch.empty(1,0, dtype=torch.int64)
    mask = torch.zeros(1,256)
    assert validate_output((encoded, order, empty, mask), 1, torch) is encoded
    with pytest.raises(ValueError):
        validate_output((encoded, order.flip(1), empty, mask), 1, torch)
    with pytest.raises(ValueError):
        validate_output((encoded, order, empty, mask+1), 1, torch)
    encoded[0,0,0] = float('nan')
    with pytest.raises(ValueError):
        validate_output((encoded, order, empty, mask), 1, torch)


def test_six_forward_equivalence_and_sensitivity():
    zero, ramp = torch.zeros(1,257,1024), torch.ones(1,257,1024)
    batch = torch.cat((zero,ramp))
    outputs = [zero, zero.clone(), ramp, ramp.clone(), batch, batch.clone()]
    assert check_equivalence(outputs, torch)['zero_ramp'] == 1.
    outputs[5] = batch+0.1
    with pytest.raises(ValueError): check_equivalence(outputs, torch)
    with pytest.raises(ValueError): check_equivalence([zero]*6, torch)
    zero_batch = torch.cat((zero, zero))
    with pytest.raises(ValueError, match='sensitivity'):
        check_equivalence([zero, zero, zero, zero, zero_batch, zero_batch], torch)
