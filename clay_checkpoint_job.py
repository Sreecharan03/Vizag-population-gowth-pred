"""C1 implementation/test control plane. Real transfer defaults to denied."""
import hashlib
import json
from pathlib import Path
import modal

# Modal automounts /root/src from imports captured in the original C0 image.
# Select the explicitly baked current package before any src import instead.
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('C1 code origin is not the baked verified package')

BASE_IMAGE = 'im-3C6XhG1n2xPXj7jdBiWgU4'

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT/'results/scientific_design_review/clay-design-1.0.0'
REVIEWED_LOCAL = EVIDENCE/'checkpoint-attempt-2/checkpoint-receipt.json'
REVIEWED_REMOTE = '/opt/clay-c1-policy/checkpoint-receipt.json'
# Bake code before worker import; live mounts arrive too late for module imports.
# No package/source/weight downloads in this derived image build.
image = (modal.Image.from_id(BASE_IMAGE)
    .env({'CUBLAS_WORKSPACE_CONFIG': ':4096:8', 'CLAY_C1_REVIEWED_RECEIPT': REVIEWED_REMOTE})
    .add_local_file(str(REVIEWED_LOCAL), remote_path=REVIEWED_REMOTE, copy=True)
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
app = modal.App('vizag-clay-checkpoint-c1', image=image)


@app.function(cpu=1, memory=1024, timeout=60, retries=0)
def inspect_import_paths():
    import sys
    import os
    import importlib.util
    spec = importlib.util.find_spec('src')
    return {'sys_path': sys.path, 'pythonpath': os.environ.get('PYTHONPATH'),
        'src_origin': spec.origin, 'src_locations': list(spec.submodule_search_locations),
        'baked_module_exists': Path('/root/vizag/src/models/clay_checkpoint.py').exists()}


@app.function(cpu=2, memory=8192, timeout=300, retries=0)
def synthetic_tests():
    import os
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as attempts:
        code = int(pytest.main(['tests/unit/test_clay_checkpoint.py',
                              'tests/unit/test_clay_checkpoint_torch.py', '-q']))
    from src.models import clay_checkpoint
    return {'status': 'c1_synthetic_tests_passed' if not code and not attempts else 'c1_synthetic_tests_failed',
        'pytest_exit_code': code,
        'implementation_sha256': hashlib.sha256(Path(clay_checkpoint.__file__).read_bytes()).hexdigest(),
        'module_origin': clay_checkpoint.__file__,
        'base_image_id': BASE_IMAGE, 'outbound_attempts': len(attempts),
        'weight_bytes': 0, 'b2_reads': 0, 'b2_writes': 0, 'model_fits': 0}


@app.function(gpu='L4', cpu=2, memory=32768, timeout=900, retries=0)
def run(schema_body: bytes, reviewed_receipt_body: bytes, approved: bool = False):
    from src.models.clay_checkpoint import probe_checkpoint
    return probe_checkpoint(schema_body, approved=approved, source_root='/opt/clay-source',
                            reviewed_receipt_body=reviewed_receipt_body)


@app.local_entrypoint()
def main(action: str = 'test', approve_checkpoint_transfer: bool = False):
    from src.models.clay_checkpoint import (SCHEMA_SHA, WEIGHT_BYTES, WEIGHT_SHA,
                                           REVIEWED_RECEIPT_SHA, read_reviewed_unused)
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    implementation = hashlib.sha256((ROOT/'src/models/clay_checkpoint.py').read_bytes()).hexdigest()
    metadata = {'base_image_id': BASE_IMAGE, 'image_id': image.object_id,
        'implementation_sha256': implementation,
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if action == 'inspect-paths':
        result = inspect_import_paths.remote()
        write_receipt(EVIDENCE/'checkpoint-import-paths.json', result, 65536)
        print(json.dumps(result), flush=True)
        return
    if action in ('test', 'collect-test'):
        target = EVIDENCE/'checkpoint-synthetic-tests-attempt-9.json'
        job = EVIDENCE/'checkpoint-synthetic-tests-attempt-9-job.json'
        if target.exists():
            raise FileExistsError('Existing test receipt; refusing repeat/overwrite')
        if action == 'test':
            record = submit_once(job, lambda: synthetic_tests.spawn(), metadata)
            print(json.dumps(record), flush=True)
        else:
            record = json.loads(job.read_text())
        result = modal.FunctionCall.from_id(record['function_call_id']).get()
        if result['implementation_sha256'] != record['implementation_sha256']:
            raise ValueError('Remote tests did not execute the submitted implementation')
        write_receipt(target, {**result, **record}, 1048576)
        print(json.dumps(result), flush=True)
        if result['status'] != 'c1_synthetic_tests_passed':
            raise RuntimeError('C1 synthetic tests failed; saved failure receipt, no transfer authorized')
        return
    if action not in ('run', 'collect'):
        raise ValueError('Unknown action')
    target, job = EVIDENCE/'checkpoint-attempt-4', EVIDENCE/'checkpoint-attempt-4-job.json'
    if target.exists():
        raise FileExistsError('Existing attempt; refusing repeat/overwrite')
    if action == 'run':
        if not approve_checkpoint_transfer:
            raise PermissionError('Separate exact checkpoint transfer approval required')
        tests = json.loads((EVIDENCE/'checkpoint-synthetic-tests-attempt-9.json').read_text())
        if (tests['status'] != 'c1_synthetic_tests_passed'
                or tests['implementation_sha256'] != implementation
                or tests['runner_sha256'] != metadata['runner_sha256']):
            raise ValueError('Current code must have a passing Modal test receipt')
        schema_body = (EVIDENCE/'environment-attempt-1/encoder-state-schema.json').read_bytes()
        if hashlib.sha256(schema_body).hexdigest() != SCHEMA_SHA:
            raise ValueError('C0 schema changed')
        reviewed_body = REVIEWED_LOCAL.read_bytes()
        read_reviewed_unused(reviewed_body)
        record = submit_once(job, lambda: run.spawn(schema_body, reviewed_body, approved=True),
            {**metadata, 'expected_weight_bytes': WEIGHT_BYTES, 'expected_weight_sha256': WEIGHT_SHA,
             'reviewed_inventory_sha256': REVIEWED_RECEIPT_SHA})
        print(json.dumps(record), flush=True)
    else:
        record = json.loads(job.read_text())
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    for key in ('base_image_id', 'implementation_sha256', 'expected_weight_bytes',
                'expected_weight_sha256', 'reviewed_inventory_sha256'):
        if result[key] != record[key]:
            raise ValueError('Returned C1 identity mismatch: '+key)
    if not 0 <= result['weight_bytes_received'] <= WEIGHT_BYTES:
        raise ValueError('Invalid consumed-byte receipt')
    # Cap BEFORE creating destination; all receipt writes are create-only.
    if len(json.dumps(result).encode()) > 1048576:
        raise ValueError('C1 returned output cap exceeded')
    target.mkdir(parents=True, exist_ok=False)
    write_receipt(target/'checkpoint-receipt.json', {**result, **record}, 1048576)
    print(json.dumps(result), flush=True)
    if result['status'] != 'c1_checkpoint_synthetic_compatibility_passed':
        raise RuntimeError('C1 stopped; receipt preserved. Review before any new execution.')
