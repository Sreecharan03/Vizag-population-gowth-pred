"""P0 synthetic tests only. No real-input or network execution entrypoint."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Tests must use baked current source')

BASE_IMAGE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
image = (modal.Image.from_id(BASE_IMAGE)
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
app = modal.App('vizag-clay-range-plan-synthetic', image=image)


@app.function(cpu=2, memory=2048, timeout=300, retries=0)
def synthetic_tests():
    import os
    import platform
    import time
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise RuntimeError('Python 3.12 required')
    start = time.monotonic()
    with deny_outbound_requests() as attempts:
        code = pytest.main(['-q', 'tests/unit/test_clay_range_plan.py',
                            'tests/unit/test_clay_metadata_reader.py',
                            'tests/unit/test_clay_checkpoint.py',
                            'tests/unit/test_clay_redirect_probe.py',
                            'tests/unit/test_durable_review.py'])
    return {'status': 'passed' if code == 0 and not attempts else 'failed',
            'pytest_exit_code': int(code), 'outbound_attempts': len(attempts),
            'elapsed_seconds': time.monotonic()-start, 'python': platform.python_version(),
            'implementation_sha256': hashlib.sha256(Path('src/datasets/clay_range_plan.py').read_bytes()).hexdigest(),
            'metadata_reader_sha256': hashlib.sha256(Path('src/datasets/clay_metadata_reader.py').read_bytes()).hexdigest(),
            'b2_reads': 0, 'weight_bytes': 0, 'project_data_bytes': 0, 'model_fits': 0}


@app.local_entrypoint()
def main(action: str = 'test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent
    evidence = root/'results/scientific_design_review/clay-design-1.0.0'
    target = evidence/'range-planner-synthetic-attempt-5.json'
    job = evidence/'range-planner-synthetic-attempt-5-job.json'
    if target.exists():
        raise FileExistsError('Existing P0 receipt; refusing overwrite or rerun')
    if action == 'test':
        record = submit_once(job, lambda: synthetic_tests.spawn(), {
            'base_image_id': BASE_IMAGE, 'image_id': image.object_id,
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'tests_sha256': hashlib.sha256((root/'tests/unit/test_clay_range_plan.py').read_bytes()).hexdigest(),
            'metadata_reader_sha256': hashlib.sha256((root/'src/datasets/clay_metadata_reader.py').read_bytes()).hexdigest(),
            'metadata_tests_sha256': hashlib.sha256((root/'tests/unit/test_clay_metadata_reader.py').read_bytes()).hexdigest(),
            'implementation_sha256': hashlib.sha256((root/'src/datasets/clay_range_plan.py').read_bytes()).hexdigest()})
        print(json.dumps(record), flush=True)
    elif action == 'collect':
        record = json.loads(job.read_text())
    else:
        raise ValueError('Only synthetic test/collect actions allowed')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['implementation_sha256'] != record['implementation_sha256']:
        raise ValueError('Remote implementation mismatch')
    if result['metadata_reader_sha256'] != record['metadata_reader_sha256']:
        raise ValueError('Remote metadata reader mismatch')
    write_receipt(target, {**record, **result}, 1048576)
    print(json.dumps(result), flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Tests failed; evidence saved; no automatic retry')
