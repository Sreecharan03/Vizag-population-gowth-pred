import json
from types import SimpleNamespace
import pytest
from src.utils.durable_review import submit_once


def test_submission_receipt_and_duplicate_guard(tmp_path):
    path = tmp_path / 'job.json'
    calls = []
    def spawn():
        calls.append(1)
        return SimpleNamespace(object_id='fc-test')
    result = submit_once(path, spawn, {'preflight_sha256': 'pinned'})
    assert result['function_call_id'] == 'fc-test'
    assert json.loads(path.read_text()) == result
    with pytest.raises(FileExistsError):
        submit_once(path, spawn, {})
    assert len(calls) == 1


def test_ambiguous_submission_cannot_be_retried(tmp_path):
    path = tmp_path / 'job.json'
    def lost_connection():
        raise ConnectionError('Accepted status unknown')
    with pytest.raises(ConnectionError):
        submit_once(path, lost_connection, {})
    assert not path.exists()
    assert path.with_suffix('.reserved.json').exists()
    with pytest.raises(FileExistsError):
        submit_once(path, lambda: pytest.fail('Must not submit again'), {})
