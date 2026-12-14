import json
from pathlib import Path
import pytest

from src.datasets.clay_decoder_process import supervise_decoder


@pytest.mark.parametrize('crash', [False, True])
def test_parent_preserves_receipt_or_fsynced_conservative_accounting(monkeypatch, tmp_path, crash):
    from src.utils import isolated_process
    def fake(command, *, cwd, timeout_seconds):
        directory = Path(command[-2])
        assert json.loads((directory/'input.json').read_bytes())['approved'] is True
        assert timeout_seconds == 540
        progress = {'reserved_bytes': 262144, 'completed_bytes': 100,
                    'range_get_attempts': 1, 'head_attempts': 1}
        (directory/'progress.jsonl').write_text(json.dumps(progress)+'\n'+('{partial' if crash else ''))
        if not crash:
            (directory/'result.json').write_text(json.dumps({'status': 'synthetic_success', 'transfer_accounting_final': True}))
        return {'return_code': -6 if crash else 0, 'timed_out': False, 'log_bytes': 0, 'log_tail': ''}
    monkeypatch.setattr(isolated_process, 'run_process', fake)
    result = supervise_decoder({'sources': []}, cwd=tmp_path)
    if crash:
        assert result['status'] == 'c2a_child_failed' and not result['transfer_accounting_final']
        assert result['reserved_payload_upper_bound'] == 262144
        assert result['completed_payload_lower_bound'] == 100
    else:
        assert result['status'] == 'synthetic_success' and result['transfer_accounting_final']
