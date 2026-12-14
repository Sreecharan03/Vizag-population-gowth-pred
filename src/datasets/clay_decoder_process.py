"""One crash-contained decoder child; fsync request reservations before IO."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def child_main(directory, expected_input_sha):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    directory = Path(directory)
    body = (directory/'input.json').read_bytes()
    if hashlib.sha256(body).hexdigest() != expected_input_sha:
        raise ValueError('Decoder child input hash mismatch')
    inputs = json.loads(body)
    if inputs.get('approved') is not True:
        raise PermissionError('Approved parent scope required')
    result = {'status': 'c2a_child_failed', 'gate': 'child_prechecks',
              'b2_writes': 0, 'model_fits': 0, 'weight_bytes': 0}
    client = None
    with (directory/'progress.jsonl').open('x', encoding='utf-8') as journal:
        def observe(event):
            journal.write(json.dumps(event, sort_keys=True)+'\n')
            journal.flush()
            os.fsync(journal.fileno())
        try:
            import platform
            if platform.python_version_tuple()[:2] != ('3', '12'):
                raise ValueError('Python 3.12 required')
            import boto3
            from botocore.config import Config
            from src.utils.clay_preflight_control import make_client
            from src.datasets.clay_decoder_probe import execute_decoder
            client = make_client(boto3.client, Config, key_id=os.environ['B2_KEY_ID'],
                                 application_key=os.environ['B2_APPLICATION_KEY'])
            result = execute_decoder(client, inputs['scope'], approved=True, observer=observe)
        except Exception as exc:
            result.update(error_type=type(exc).__name__, error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        finally:
            if client is not None:
                client.close()
    import rasterio
    result.update(gdal=rasterio.__gdal_version__, transfer_accounting_final=True)
    output = (json.dumps(result, sort_keys=True, allow_nan=False)+'\n').encode()
    if len(output) > 1900000: raise ValueError('Child receipt cap exceeded')
    with (directory/'result.json').open('xb') as stream:
        stream.write(output); stream.flush(); os.fsync(stream.fileno())


def supervise_decoder(scope, *, cwd):
    from src.utils.isolated_process import run_process
    from src.utils.secrets import redact
    with tempfile.TemporaryDirectory(prefix='vizag-c2a-') as work:
        directory = Path(work)
        body = json.dumps({'approved': True, 'scope': scope}, sort_keys=True, allow_nan=False).encode()
        with (directory/'input.json').open('xb') as stream: stream.write(body)
        process = run_process([sys.executable, '-m', 'src.datasets.clay_decoder_process',
                               work, hashlib.sha256(body).hexdigest()], cwd=cwd, timeout_seconds=540)
        process['log_tail'] = redact(process['log_tail'])
        output = directory/'result.json'
        if process['return_code'] == 0 and not process['timed_out'] and output.exists() and output.stat().st_size <= 1900000:
            result = json.loads(output.read_bytes())
        else:
            latest = {'reserved_bytes': 0, 'completed_bytes': 0, 'range_get_attempts': 0, 'head_attempts': 0}
            progress = directory/'progress.jsonl'
            if progress.exists() and progress.stat().st_size <= 1900000:
                raw = progress.read_bytes()
                # A killed process may leave a partial last line. Reservations
                # are fsynced BEFORE issuing requests; completed lines bound IO.
                for line in raw.split(b'\n')[:-1]:
                    latest = json.loads(line)
            result = {'status': 'c2a_child_failed', 'gate': 'isolated_decoder_process',
                'transfer_accounting_final': False, 'last_durable_progress': latest,
                'reserved_payload_upper_bound': latest['reserved_bytes'],
                'completed_payload_lower_bound': latest['completed_bytes'],
                'b2_writes': 0, 'model_fits': 0, 'weight_bytes': 0}
        result['child_process'] = process
        return result


if __name__ == '__main__':
    child_main(sys.argv[1], sys.argv[2])
