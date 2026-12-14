"""P1 metadata-only live wrapper; default action is offline Modal testing."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('P1 must use current baked source')

ROOT = Path(__file__).resolve().parent
BASE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
PLAN = 'results/scientific_design_review/review-1.2.0/image-review-plan.json'
PRIOR = 'results/scientific_design_review/review-1.4.0/individual-date-preflight.json'
FILES = ('src/datasets/clay_range_plan.py', 'src/datasets/clay_metadata_reader.py',
         'src/utils/clay_preflight_control.py', 'tests/unit/test_clay_range_plan.py',
         'tests/unit/test_clay_metadata_reader.py', 'tests/unit/test_clay_preflight_control.py')
image = (modal.Image.from_id(BASE).pip_install('boto3==1.43.0', 'botocore==1.43.0')
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True)
         .add_local_file(PLAN, remote_path='/opt/vizag-p1/plan.json', copy=True)
         .add_local_file(PRIOR, remote_path='/opt/vizag-p1/preflight.json', copy=True))
app = modal.App('vizag-clay-p1-metadata', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    from src.datasets.clay_range_plan import validate_sources
    from src.datasets.clay_metadata_reader import PLAN_SHA256, PREFLIGHT_SHA256
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise RuntimeError('Python 3.12 required')
    with deny_outbound_requests() as attempts:
        code = pytest.main(['-q', *[name for name in FILES if name.startswith('tests/')],
                            'tests/unit/test_clay_checkpoint.py',
                            'tests/unit/test_clay_redirect_probe.py', 'tests/unit/test_durable_review.py'])
        plan_body = Path('/opt/vizag-p1/plan.json').read_bytes()
        prior_body = Path('/opt/vizag-p1/preflight.json').read_bytes()
        if hashlib.sha256(plan_body).hexdigest() != PLAN_SHA256 or hashlib.sha256(prior_body).hexdigest() != PREFLIGHT_SHA256:
            raise ValueError('Uploaded pinned references do not match')
        prior, plan = json.loads(prior_body), json.loads(plan_body)
        validate_sources(prior['scene_sources'])
        import math
        for cell in plan['selection']['selected']:
            east, north = [int(part[1:]) for part in cell['grid_id'].split('_')[1:]]
            expected = (east*500, north*500, (east+1)*500, (north+1)*500)
            if not all(math.isclose(a, b, rel_tol=0, abs_tol=1e-6) for a, b in zip(cell['footprint_bounds_m'], expected)):
                raise ValueError('Pinned case bounds mismatch')
    return {'status': 'passed' if code == 0 and not attempts else 'failed', 'pytest_exit_code': int(code),
            'code_hashes': hashes(Path('/root/vizag')), 'outbound_attempts': len(attempts),
            'python': platform.python_version(), 'pinned_sources_validated': 48,
            'b2_reads': 0, 'weight_bytes': 0, 'model_fits': 0}


@app.function(cpu=2, memory=4096, timeout=600, retries=0,
              secrets=[modal.Secret.from_name('vizag-b2', environment_name='main',
                  required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])])
def live_preflight(test_body: bytes, approved: bool = False):
    import os
    import platform
    import importlib.metadata
    from src.utils.clay_preflight_control import make_client, pack_preflight
    from src.datasets.clay_metadata_reader import run_preflight
    if approved is not True:
        raise PermissionError('Explicit approved P1 scope required')
    current = hashes(Path('/root/vizag'))
    test_receipt = json.loads(test_body)
    if test_receipt.get('status') != 'passed' or test_receipt.get('code_hashes') != current:
        raise PermissionError('Passing current-hash Modal wrapper tests required')
    client = None
    result = {'status': 'p1_wrapper_failed', 'gate': 'runtime_prechecks',
              'source_lock': {}, 'range_plan': [], 'b2_writes': 0, 'model_fits': 0, 'pixels_decoded': 0}
    try:
        if platform.python_version_tuple()[:2] != ('3', '12'):
            raise ValueError('Python 3.12 required')
        import boto3
        from botocore.config import Config
        client = make_client(boto3.client, Config, key_id=os.environ['B2_KEY_ID'],
                             application_key=os.environ['B2_APPLICATION_KEY'])
        result = run_preflight(client, 'satilliate-images',
            Path('/opt/vizag-p1/plan.json').read_bytes(),
            Path('/opt/vizag-p1/preflight.json').read_bytes(), approved=True)
    except Exception as exc:
        result.update(status='p1_wrapper_failed', error_type=type(exc).__name__,
                      error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    finally:
        if client is not None:
            client.close()
    return pack_preflight(result, {'code_hashes': current, 'python': platform.python_version(),
        'test_receipt_sha256': hashlib.sha256(test_body).hexdigest(),
        'package_versions': {name: importlib.metadata.version(name) for name in ('boto3', 'botocore')},
        'maximum_source_bytes': 16777216, 'maximum_range_gets': 4096, 'maximum_heads': 48,
        'timeout_seconds': 600, 'retries': 0})


@app.local_entrypoint()
def main(action: str = 'test', approve_metadata_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.clay_preflight_control import publish_bundle
    evidence = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    test_target = evidence/'real-image-wrapper-tests-attempt-1.json'
    real_target = evidence/'real-image-preflight-attempt-1'
    testing = action in ('test', 'collect-test')
    target = test_target if testing else real_target
    job = evidence/('real-image-wrapper-tests-attempt-1-job.json' if testing else 'real-image-preflight-attempt-1-job.json')
    if target.exists():
        raise FileExistsError('Existing P1 output; refusing overwrite or resubmission')
    metadata = {'base_image_id': BASE, 'image_id': image.object_id,
                'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'code_hashes': hashes(ROOT)}
    if action == 'test':
        record = submit_once(job, lambda: test_wrapper.spawn(), metadata)
    elif action == 'run':
        if not approve_metadata_scope:
            raise PermissionError('Approve exact P1 metadata scope before submission')
        test_body = test_target.read_bytes()
        test = json.loads(test_body)
        if test.get('status') != 'passed' or test.get('code_hashes') != metadata['code_hashes'] or test.get('runner_sha256') != metadata['runner_sha256']:
            raise ValueError('Stale or failed wrapper tests')
        metadata.update(approval_basis='User requested completion after exact bounded P1 scope was presented',
                        test_receipt_sha256=hashlib.sha256(test_body).hexdigest(),
                        maximum_source_bytes=16777216, maximum_gets=4096, maximum_heads=48)
        record = submit_once(job, lambda: live_preflight.spawn(test_body, approved=True), metadata)
    elif action in ('collect', 'collect-test'):
        record = json.loads(job.read_text())
    else:
        raise ValueError('Unknown P1 action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']:
        raise ValueError('Remote source hash mismatch')
    if testing:
        write_receipt(target, {**record, **result}, 1048576)
        success = result['status'] == 'passed'
    else:
        result['receipt'].update(record)
        publish_bundle(target, result)
        success = receipt['status'] == 'p1_metadata_complete_primary_ranges_only'
    print(json.dumps({'status': receipt['status'], 'output': str(target),
                      'transport': receipt.get('transport'), 'gate': receipt.get('gate')}), flush=True)
    if not success:
        raise RuntimeError('P1 stopped; immutable evidence saved; no automatic retry')
