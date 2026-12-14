"""Offline Modal3.12 tests only. No B2 credentials or live executor."""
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
TESTS = ('tests/unit/test_dw_historical_manifest.py',
         'tests/unit/test_dw_source_lineage.py', 'tests/unit/test_dw_inventory_review.py')
FILES = TESTS + ('dw_historical_manifest_tests_job.py', 'src/labels/dw_historical_manifest.py',
                 'src/labels/dw_source_lineage.py', 'src/labels/dw_inventory_review.py',
                 'src/labels/dw_metadata.py', 'src/labels/dw_monthly_metadata.py',
                 'src/labels/dw_saved_metadata.py', 'src/models/clay_environment.py',
                 'src/utils/source_snapshot.py', 'src/utils/durable_review.py',
                 'src/utils/review_receipt.py')
image = (modal.Image.from_id('im-HToO8wdGGPhmEMCHWIyuRC')
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True, ignore=ignore_generated_source)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True, ignore=ignore_generated_source)
         .add_local_file('dw_historical_manifest_tests_job.py',
                         remote_path='/root/vizag/dw_historical_manifest_tests_job.py', copy=True))
app = modal.App('vizag-historical-manifest-offline-tests', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def tests():
    import os
    import platform
    import pytest
    os.chdir('/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('Python3.12 required')
    with deny_outbound_requests() as outbound:
        code = pytest.main(['-q', *TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
                pytest_exit_code=int(code), outbound_attempts=len(outbound),
                python=platform.python_version(), code_hashes=hashes(Path('/root/vizag')),
                b2_reads=0, b2_writes=0, pixels_requested=0, weights_downloaded=0,
                model_fits=0, scientific_result='synthetic validation only')


@app.local_entrypoint()
def main(action: str = 'test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target = parent/'historical-manifest-tests-attempt-1.json'
    job = parent/'historical-manifest-tests-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Existing test output; no overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test':
        record = submit_once(job, lambda: tests.spawn(), record)
    elif action == 'collect':
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Offline actions only')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']:
        raise ValueError('Tested source hash mismatch')
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: v for k, v in result.items() if k != 'code_hashes'}), flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Offline tests failed; stop and preserve evidence')
