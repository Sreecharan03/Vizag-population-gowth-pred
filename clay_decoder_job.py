"""C2a decoder-only Modal scope. Default tests are synthetic and offline."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Decoder must use baked current source')

ROOT = Path(__file__).resolve().parent
BASE = 'im-vDzBlCFHaeDjZprDTJrg3u'
REFS = {
    'lock.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/source-lock.json', '9d5489a0ce8622894f1cb46f222ffd728ae750848128ab16fdbbe244f38009bb'),
    'plans.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/range-plan.json', '78e4025f646eae361d9435a40c96f8aef56824e3d2e4484a0ad2be442662673c'),
    'review.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-range-review-attempt-1.json', 'a26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183'),
    'prior.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4')}
FILES = ('src/datasets/clay_decoder_probe.py', 'src/utils/clay_preflight_control.py',
         'src/datasets/clay_decoder_process.py', 'src/utils/isolated_process.py', 'src/utils/secrets.py',
         'src/utils/durable_review.py', 'src/utils/review_receipt.py', 'tests/unit/test_clay_decoder_probe.py',
         'tests/unit/test_clay_decoder_process.py', 'tests/unit/test_isolated_process.py')
image = (modal.Image.from_id(BASE).pip_install('rasterio==1.5.0')
         .env({'PROJ_NETWORK': 'OFF'})
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-c2a/'+name, copy=True)
app = modal.App('vizag-clay-c2a-decoder', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def load_scope():
    from src.datasets.clay_decoder_probe import approved_scope
    data = {}
    for name, (_, expected) in REFS.items():
        body = (Path('/opt/vizag-c2a')/name).read_bytes()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError('Pinned C2a reference hash mismatch')
        data[name] = json.loads(body)
    return approved_scope(data['lock.json'], data['plans.json'], data['review.json'], data['prior.json'])


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def test_decoder():
    import os
    import platform
    import importlib.metadata
    import sys
    import re
    from src.utils.isolated_process import run_process
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python 3.12 required')
    driver = '''import resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''
    process = run_process([sys.executable, '-c', driver,
        'tests/unit/test_clay_decoder_probe.py', 'tests/unit/test_clay_decoder_process.py',
        'tests/unit/test_isolated_process.py', 'tests/unit/test_clay_range_plan.py',
        'tests/unit/test_clay_metadata_reader.py', 'tests/unit/test_clay_preflight_control.py',
        'tests/unit/test_clay_range_review.py', 'tests/unit/test_clay_checkpoint.py',
        'tests/unit/test_clay_redirect_probe.py', 'tests/unit/test_durable_review.py'],
        cwd='/root/vizag', timeout_seconds=240)
    code = process['return_code']
    counts = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)', process['log_tail'])
    offline_passed = counts == ['0']
    scope = load_scope()
    import rasterio
    return {'status': 'passed' if code == 0 and offline_passed else 'failed', 'pytest_exit_code': int(code),
        'outbound_attempts': int(counts[0]) if len(counts) == 1 else None,
        'test_process': process, 'code_hashes': hashes(Path('/root/vizag')),
        'scope_sources': [s['key'] for s in scope['sources']], 'b2_reads': 0, 'weight_bytes': 0, 'model_fits': 0,
        'python': platform.python_version(), 'gdal': rasterio.__gdal_version__,
        'package_versions': {name: importlib.metadata.version(name) for name in ('rasterio', 'numpy', 'boto3', 'botocore')}}


@app.function(cpu=2, memory=4096, timeout=600, retries=0,
    secrets=[modal.Secret.from_name('vizag-b2', environment_name='main', required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])])
def live_decoder(test_body: bytes, approved: bool = False):
    if approved is not True: raise PermissionError('Explicit C2a decoder-only approval required')
    import os
    import platform
    import importlib.metadata
    from src.datasets.clay_decoder_process import supervise_decoder
    current = hashes(Path('/root/vizag'))
    test = json.loads(test_body)
    if test.get('status') != 'passed' or test.get('code_hashes') != current:
        raise PermissionError('Passing current-hash Modal decoder tests required')
    result = {'status': 'c2a_wrapper_failed', 'gate': 'runtime_prechecks', 'b2_writes': 0, 'model_fits': 0, 'weight_bytes': 0}
    try:
        if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python 3.12 required')
        scope = load_scope()
        result = supervise_decoder(scope, cwd='/root/vizag')
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    result.update(code_hashes=current, python=platform.python_version(),
        package_versions={name: importlib.metadata.version(name) for name in ('rasterio', 'numpy', 'boto3', 'botocore')},
        test_receipt_sha256=hashlib.sha256(test_body).hexdigest())
    return result


@app.local_entrypoint()
def main(action: str = 'test', approve_decoder_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    evidence = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    tests = evidence/'real-image-decoder-tests-attempt-2.json'
    testing = action in ('test', 'collect-test')
    target = tests if testing else evidence/'real-image-decoder-attempt-1'/'receipt.json'
    job = evidence/('real-image-decoder-tests-attempt-2-job.json' if testing else 'real-image-decoder-attempt-1-job.json')
    if target.exists() or (not testing and target.parent.exists()):
        raise FileExistsError('Existing C2a output; no overwrite or resubmission')
    metadata = {'image_id': image.object_id, 'base_image_id': BASE,
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'code_hashes': hashes(ROOT), 'references': {name: pin for name, (_, pin) in REFS.items()}}
    if action == 'test':
        record = submit_once(job, lambda: test_decoder.spawn(), metadata)
    elif action == 'run':
        if not approve_decoder_scope: raise PermissionError('Approve exact C2a scope before submission')
        body = tests.read_bytes(); test = json.loads(body)
        if test.get('status') != 'passed' or test.get('code_hashes') != metadata['code_hashes'] or test.get('runner_sha256') != metadata['runner_sha256']:
            raise ValueError('Failed/stale C2a wrapper tests')
        metadata.update(approval_basis='User approved the presented decoder-only scope',
            maximum_payload_bytes=93955576, maximum_range_gets=359, maximum_heads=2,
            timeout_seconds=600, retries=0, test_receipt_sha256=hashlib.sha256(body).hexdigest())
        record = submit_once(job, lambda: live_decoder.spawn(body, approved=True), metadata)
    elif action in ('collect', 'collect-test'): record = json.loads(job.read_text())
    else: raise ValueError('Unknown C2a action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']: raise ValueError('Remote C2a code mismatch')
    write_receipt(target, {**record, **result}, 2097152)
    print(json.dumps({k: v for k, v in result.items() if k not in ('diagnostics', 'range_receipts', 'code_hashes', 'headers')}), flush=True)
    if result['status'] != ('passed' if testing else 'c2a_decoder_probe_passed_mask_and_embedding_gates_pending'):
        raise RuntimeError('C2a stopped; receipt preserved; no automatic retry')
