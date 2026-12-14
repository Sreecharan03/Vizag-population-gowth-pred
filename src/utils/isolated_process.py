"""Bounded subprocess supervision; never restart a failed or timed-out child."""
import subprocess
import tempfile


def run_process(command, *, cwd, timeout_seconds, log_limit=24576):
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        timed_out = False
        try:
            process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
        log.seek(0, 2)
        size = log.tell()
        log.seek(max(0, size-log_limit))
        tail = log.read(log_limit).decode(errors='replace')
    return {'return_code': process.returncode, 'timed_out': timed_out,
            'log_bytes': size, 'log_tail': tail}
