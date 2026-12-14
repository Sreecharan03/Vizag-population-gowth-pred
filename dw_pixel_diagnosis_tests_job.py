"""Offline-only Modal tests; no credentials, science-data reads or live executor."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Current baked source required')
from src.utils.source_snapshot import ignore_generated_source

ROOT = Path(__file__).resolve().parent
FILES = ('dw_pixel_diagnosis_tests_job.py', 'src/labels/dw_pixel_diagnosis.py',
         'tests/unit/test_dw_pixel_diagnosis.py', 'src/models/clay_environment.py',
         'src/utils/source_snapshot.py', 'src/utils/durable_review.py', 'src/utils/review_receipt.py')
image = (modal.Image.from_id('im-nMzVCat5cluwVPGct5XqQd')
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True, ignore=ignore_generated_source)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True, ignore=ignore_generated_source)
         .add_local_file('dw_pixel_diagnosis_tests_job.py', remote_path='/root/vizag/dw_pixel_diagnosis_tests_job.py', copy=True))
app = modal.App('vizag-paired-dw-diagnosis-offline', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def tests():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('Python3.12 required')
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        code = pytest.main(['-q', 'tests/unit/test_dw_pixel_diagnosis.py'])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
                pytest_exit_code=int(code), outbound_attempts=len(outbound),
                python=platform.python_version(), code_hashes=hashes(Path('/root/vizag')),
                b2_reads=0, pixels_requested=0, model_fits=0)


@app.local_entrypoint()
def main(action: str = 'test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target = parent/'paired-dw-diagnosis-tests-attempt-1.json'
    job = parent/'paired-dw-diagnosis-tests-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing receipt; no overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job, lambda: tests.spawn(), record)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline actions only')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']: raise ValueError('Source hash mismatch')
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: v for k, v in result.items() if k != 'code_hashes'}), flush=True)
    if result['status'] != 'passed': raise RuntimeError('Tests failed; stop, no automatic retry')
