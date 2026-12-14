"""Crash-contained, synthetic-only diagnosis of the unchanged C2a opener."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

BASE = 'im-kpRACSme11nW4i5kneCztP'
image = (modal.Image.from_id(BASE).add_local_dir('src', remote_path='/root/vizag/src', copy=True)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
app = modal.App('vizag-clay-decoder-isolated-diagnosis', image=image)
CASES = [
    'test_real_synthetic_tiff_custom_opener_decodes_24_windows_without_network',
    'test_decoder_schema_or_scope_fault_stops_not_partial_success[unknown_scl]',
    'test_decoder_schema_or_scope_fault_stops_not_partial_success[wrong_bands]',
    'test_decoder_schema_or_scope_fault_stops_not_partial_success[unknown_block]']
DRIVER = '''import resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import pytest
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-vv',sys.argv[1]])
sys.exit(int(code) if not attempts else 90)
'''


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def diagnose():
    import os
    import platform
    import subprocess
    import sys
    import tempfile
    import rasterio
    os.chdir('/root/vizag')
    records = []
    for case in CASES:
        node = 'tests/unit/test_clay_decoder_probe.py::'+case
        with tempfile.TemporaryFile() as log:
            process = subprocess.Popen([sys.executable, '-c', DRIVER, node], stdout=log, stderr=subprocess.STDOUT)
            timed_out = False
            try: process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                timed_out = True; process.kill(); process.wait()
            log.seek(0, 2); size = log.tell(); log.seek(max(0, size-24576))
            tail = log.read(24576).decode(errors='replace')
        records.append({'case': case, 'return_code': process.returncode,
                        'timed_out': timed_out, 'log_bytes': size, 'log_tail': tail})
    return {'status': 'synthetic_isolated_diagnostic_matrix_complete', 'cases': records,
        'python': platform.python_version(), 'rasterio': rasterio.__version__, 'gdal': rasterio.__gdal_version__,
        'b2_reads': 0, 'weight_bytes': 0, 'model_fits': 0, 'core_dumps_disabled': True,
        'implementation_sha256': hashlib.sha256(Path('src/datasets/clay_decoder_probe.py').read_bytes()).hexdigest()}


@app.local_entrypoint()
def main(action: str = 'diagnose'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent
    evidence = root/'results/scientific_design_review/clay-design-1.0.0'
    target, job = evidence/'decoder-isolated-diagnosis-attempt-1.json', evidence/'decoder-isolated-diagnosis-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing diagnosis; no rerun/overwrite')
    if action == 'diagnose':
        record = submit_once(job, lambda: diagnose.spawn(), {'image_id': image.object_id,
            'implementation_sha256': hashlib.sha256((root/'src/datasets/clay_decoder_probe.py').read_bytes()).hexdigest(),
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    elif action == 'collect': record = json.loads(job.read_text())
    else: raise ValueError('Unknown diagnosis action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['implementation_sha256'] != record['implementation_sha256']: raise ValueError('Diagnosis code mismatch')
    write_receipt(target, {**record, **result}, 262144)
    print(json.dumps({**{k: v for k, v in result.items() if k != 'cases'},
                      'cases': [{k: v for k, v in case.items() if k != 'log_tail'} for case in result['cases']]}), flush=True)
