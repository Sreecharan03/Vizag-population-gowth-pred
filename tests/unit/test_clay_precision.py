import pytest
import torch
from src.models import clay_precision as precision


@pytest.fixture(autouse=True)
def restore_policy():
    precision.enforce_after_load(torch, 'cpu')
    yield
    precision.enforce_after_load(torch, 'cpu')


def test_medium_rejected_before_forward(monkeypatch):
    torch.set_float32_matmul_precision('medium')
    monkeypatch.setattr(precision, 'encode', lambda *a: pytest.fail('Forward must not run'))
    with pytest.raises(RuntimeError, match='policy drift'):
        precision.encode_strict(None, None, torch, 'cpu')


def test_policy_drift_during_forward_rejected(monkeypatch):
    def drift(*args):
        torch.set_float32_matmul_precision('medium')
        return 'unsafe'
    monkeypatch.setattr(precision, 'encode', drift)
    with pytest.raises(RuntimeError, match='policy drift'):
        precision.encode_strict(None, None, torch, 'cpu')


def test_enforce_after_import_side_effect():
    torch.set_float32_matmul_precision('medium')
    measured = precision.enforce_after_load(torch, 'cpu')
    assert measured['matmul_precision'] == 'highest'
    assert measured['matmul_allow_tf32'] is False


def test_strict_forward_preserves_output(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(precision, 'encode', lambda *a: sentinel)
    assert precision.encode_strict(None, None, torch, 'cpu') is sentinel


def test_production_extraction_uses_effective_state_guard():
    from src.models import clay_screening_features
    assert clay_screening_features.encode is precision.encode_strict
