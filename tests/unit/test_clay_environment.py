import socket
import pytest
from src.models.clay_environment import SOURCES, validate_source_payload, deny_outbound_requests


def test_source_scope_has_no_model_artifact_and_exact_byte_limit():
    assert len(SOURCES)==5 and sum(size for size, _ in SOURCES.values())==39112
    assert all(name.endswith('.py') or name=='LICENSE' for name in SOURCES)
    with pytest.raises(ValueError): validate_source_payload('weights.ckpt', b'')
    with pytest.raises(ValueError): validate_source_payload('claymodel/model.py', b'tampered')


def test_invocation_network_guard_blocks_and_restores():
    original = socket.socket.connect
    with deny_outbound_requests() as attempts:
        with socket.socket() as client:
            with pytest.raises(PermissionError): client.connect(('127.0.0.1', 9))
        assert attempts==['blocked']
    assert socket.socket.connect is original
