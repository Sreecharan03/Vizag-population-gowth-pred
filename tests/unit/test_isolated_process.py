import sys
from src.utils.isolated_process import run_process


def test_native_abort_is_contained_and_no_second_child(tmp_path):
    result = run_process([sys.executable, '-c',
        'import resource,os;resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.abort()'],
        cwd=tmp_path, timeout_seconds=5)
    assert result['return_code'] == -6 and not result['timed_out']
    assert list(tmp_path.iterdir()) == []


def test_timeout_terminates_child_and_caps_returned_log(tmp_path):
    result = run_process([sys.executable, '-c',
        'import time;print("x"*10000,flush=True);time.sleep(5)'], cwd=tmp_path,
        timeout_seconds=.5, log_limit=128)
    assert result['timed_out'] and result['return_code'] != 0
    assert len(result['log_tail']) <= 128 and result['log_bytes'] > 128
