"""Approved single A1 engineering check, gated by same-image CPU/GPU tests.

Default action tests only. Live execution requires --action live --approved true.
Only sankar132095/main. No fits, B2 writes, retries, volume or overwrite.
"""
import hashlib
import json
import os
from pathlib import Path

import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required before image construction')
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
BASE = 'im-8zgpAX6rwXcfkSdCiCB3Sx'
P = 'results/scientific_design_review/'
D = P+'clay-design-1.0.0/'
OUTPUT = ROOT/(P+'clay-acceptance-1.0.0')
FROZEN_SCOPE_SHA = 'b23caec42d6a71aff066e98721774fb64ba82ad6802e4977c440190c0611b026'
SCOPE_REFS = {
    'lock': (D+'real-image-preflight-attempt-1/source-lock.json', '9d5489a0ce8622894f1cb46f222ffd728ae750848128ab16fdbbe244f38009bb'),
    'plans': (D+'real-image-preflight-attempt-1/range-plan.json', '78e4025f646eae361d9435a40c96f8aef56824e3d2e4484a0ad2be442662673c'),
    'review': (D+'real-image-range-review-attempt-1.json', 'a26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183'),
    'prior': (P+'review-1.4.0/individual-date-preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'c2a': (D+'real-image-decoder-attempt-1/receipt.json', '1220d755e56e263e1868722697448669467092ff2fe1775c7ac4c720630fc0d1'),
}
EVIDENCE = {
    'joint_lock': (D+'joint-support-retry-attempt-1/source-lock.json', '882308558dd483faaca6771e42a15025a90d7a7774bc829ae6a9befd68561c54'),
    'completion': (D+'joint-support-completion-attempt-1.json', '8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a'),
    'masks': (D+'joint-support-retry-attempt-1/sentinel_support_masks.npz', 'da3e66a0c1fff4c10da4860fd37954f0df1fc7ed7c3fccfec0b934a417a4de31'),
    'schema': (D+'environment-attempt-1/encoder-state-schema.json', 'bf1d0846a8feff6c8443719c2bc919e2308263ac6bf11a786558d93a76f5cb79'),
    'reviewed': (D+'checkpoint-attempt-2/checkpoint-receipt.json', 'f97e5dde24bf8375e436a80285480672431b122c0719c2b3f79b47912220dbb1'),
    'boundary': (D+'paired-dw-pixel-canary-attempt-1/boundary.geojson', 'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
    'preprocessing': ('configs/preprocessing.yaml', '9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423'),
    'c2a': SCOPE_REFS['c2a'],
}
TESTS = ('test_clay_acceptance_executor', 'test_clay_acceptance_process', 'test_clay_acceptance_scope',
    'test_clay_acceptance', 'test_clay_adapter', 'test_clay_checkpoint', 'test_clay_checkpoint_torch',
    'test_clay_environment', 'test_clay_decoder_probe', 'test_clay_decoder_process', 'test_isolated_process',
    'test_transport_diagnostics', 'test_preprocessing_scl_mask', 'test_sentinel_joint_support',
    'test_dw_pixel_diagnosis', 'test_joint_support_completion', 'test_joint_support_executor',
    'test_joint_support_resume', 'test_joint_support_retry', 'test_context_geometry', 'test_durable_review')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(root):
    names = ['clay_acceptance_live_job.py', 'pyproject.toml']
    for top in ('src', 'tests', 'configs'):
        names += [p.relative_to(root).as_posix() for p in sorted((root/top).rglob('*'))
                  if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')]
    return {name: digest(root/name) for name in names}


image = modal.Image.from_id(BASE).env({'CLAY_A1_EXECUTOR_FIXTURES': '/opt/vizag-a1-executor'})
for name, (local, expected) in EVIDENCE.items():
    if modal.is_local() and digest(ROOT/local) != expected:
        raise ValueError('Local evidence hash mismatch: '+name)
    image = image.add_local_file(local, remote_path='/opt/vizag-a1-executor/'+name, copy=True)
for directory in ('src', 'tests', 'configs'):
    image = image.add_local_dir(directory, remote_path='/root/vizag/'+directory, copy=True,
                                ignore=['**/__pycache__/**', '**/*.pyc', '**/*.pyo'])
image = image.add_local_file('pyproject.toml', '/root/vizag/pyproject.toml', copy=True)
image = image.add_local_file('clay_acceptance_live_job.py', '/root/vizag/clay_acceptance_live_job.py', copy=True)
app = modal.App('vizag-clay-a1-real-image-acceptance', image=image)


def identity(pins):
    import platform
    import sys
    os.chdir('/root/vizag')
    import src
    if (Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py') or
            snapshot(Path('/root/vizag')) != pins or platform.python_version_tuple()[:2] != ('3', '12')):
        raise ValueError('Current baked source/Python identity mismatch')
    for name, (_, pin) in EVIDENCE.items():
        if digest('/opt/vizag-a1-executor/'+name) != pin:
            raise ValueError('Baked A1 evidence mismatch')
    data = {}
    for name, (_, pin) in SCOPE_REFS.items():
        path = Path('/opt/vizag-a1-scope')/(name+'.json')
        if digest(path) != pin:
            raise ValueError('Baked scope reference mismatch')
        data[name] = json.loads(path.read_bytes())
    from src.models.clay_acceptance_scope import build_scope, scope_sha256
    scope = build_scope(data['lock'], data['plans'], data['review'], data['prior'])
    if scope_sha256(scope) != FROZEN_SCOPE_SHA:
        raise ValueError('Frozen 2020 scope differs from passing component review')
    return scope


@app.function(cpu=2, memory=8192, timeout=900, retries=0)
def regression(pins: dict):
    import sys
    import tempfile
    import xml.etree.ElementTree as ET
    from src.utils.isolated_process import run_process
    from src.models.clay_environment import deny_outbound_requests
    with deny_outbound_requests() as attempts:
        identity(pins)
    driver = '''import os,resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import src
assert os.path.realpath(src.__file__)=='/root/vizag/src/__init__.py'
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-rfEs','-p','no:cacheprovider','--junitxml='+sys.argv[1],*sys.argv[2:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''
    directory = Path(tempfile.mkdtemp(prefix='clay-a1-executor-regression-'))
    junit = directory/'junit.xml'
    process = run_process([sys.executable, '-c', driver, str(junit),
        *['tests/unit/'+name+'.py' for name in TESTS]], cwd='/root/vizag', timeout_seconds=780, log_limit=65536)
    rows = []
    if junit.is_file():
        for case in ET.parse(junit).getroot().iter('testcase'):
            status = next((tag for tag in ('failure', 'error', 'skipped') if case.find(tag) is not None), 'passed')
            rows.append(dict(name=case.get('name'), classname=case.get('classname'), status=status))
    counts = {s: sum(row['status'] == s for row in rows) for s in ('passed', 'failure', 'error', 'skipped')}
    offline = len(attempts) == 0 and process['log_tail'].count('OUTBOUND_ATTEMPTS=0') == 1
    passed = (process['return_code'] == 0 and not process['timed_out'] and offline and rows
              and all(row['status'] == 'passed' for row in rows))
    return dict(status='passed' if passed else 'failed', image_id=image.object_id,
        code_hashes=pins, evidence_pins={n: p for n, (_, p) in EVIDENCE.items()}, scope_sha256=FROZEN_SCOPE_SHA,
        test_counts=counts, individual_tests=rows, process=process, network_gate_passed=offline,
        b2_requests=0, earthengine_requests=0, weights_downloaded=0, model_fits=0, secrets_attached=False)


def require_test(receipt, pins):
    if (receipt.get('status') != 'passed' or receipt.get('image_id') != image.object_id
            or receipt.get('code_hashes') != pins or receipt.get('scope_sha256') != FROZEN_SCOPE_SHA
            or receipt.get('evidence_pins') != {n: p for n, (_, p) in EVIDENCE.items()}):
        raise PermissionError('Matching passing A1 executor test receipt required')


@app.function(gpu='L4', cpu=2, memory=32768, timeout=600, retries=0)
def gpu_smoke(pins: dict, test_body: bytes):
    import time
    started = time.monotonic()
    identity(pins)
    require_test(json.loads(test_body), pins)
    from src.models.clay_environment import deny_outbound_requests
    with deny_outbound_requests() as attempts:
        import rasterio
        import torch
        import pytest
        from claymodel.model import Encoder
        from src.models.clay_acceptance import configure_determinism
        from tests.unit.test_clay_acceptance_executor import run_synthetic
        from src.models.clay_acceptance_executor import SUCCESS
        if not torch.cuda.is_available() or 'L4' not in torch.cuda.get_device_name(0):
            raise ValueError('L4 required')
        configure_determinism(torch, 'cuda')
        torch.manual_seed(0)
        encoder = Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024,
            depth=24, heads=16, dim_head=64, mlp_ratio=4).eval().requires_grad_(False).cuda()
        with pytest.MonkeyPatch.context() as patches:
            result, arrays = run_synthetic(patches, encoder=encoder, torch_module=torch, device='cuda')
        if result['status'] != SUCCESS or attempts:
            raise ValueError('Exact synthetic GPU pipeline failed')
    return dict(status='passed', image_id=image.object_id, code_hashes=pins,
        scope_sha256=FROZEN_SCOPE_SHA, evidence_pins={n: p for n, (_, p) in EVIDENCE.items()},
        cpu_receipt_sha256=hashlib.sha256(test_body).hexdigest(), elapsed_seconds=time.monotonic()-started,
        accepted_dates=result['accepted_dates'], accepted_cell_years=result['accepted_cell_years'],
        forward_invocations=result['forward_invocations'], outbound_attempts=len(attempts),
        b2_requests=0, earthengine_requests=0, weights_downloaded=0, model_fits=0,
        encoder_initialisation='random; architecture compatibility only', secrets_attached=False)


@app.function(gpu='L4', cpu=2, memory=32768, timeout=1800, retries=0,
    secrets=[modal.Secret.from_name('vizag-b2', environment_name='main',
                                  required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])])
def live(pins: dict, cpu_body: bytes, gpu_body: bytes, approved: bool = False):
    if approved is not True:
        raise PermissionError('Explicit one-run A1 approval required')
    scope = identity(pins)
    cpu, gpu = json.loads(cpu_body), json.loads(gpu_body)
    require_test(cpu, pins); require_test(gpu, pins)
    if gpu.get('cpu_receipt_sha256') != hashlib.sha256(cpu_body).hexdigest():
        raise PermissionError('GPU receipt not bound to this CPU receipt')
    from src.models.clay_acceptance_process import supervise
    from src.utils.clay_acceptance_control import pack
    evidence = {name: dict(path='/opt/vizag-a1-executor/'+name, sha256=pin)
                for name, (_, pin) in EVIDENCE.items()}
    receipt, bodies = supervise(dict(approved=True, scope=scope, scope_sha256=FROZEN_SCOPE_SHA,
                                    evidence=evidence), cwd='/root/vizag')
    receipt.update(image_id=image.object_id, code_hashes=pins, evidence_pins={n: p for n, (_, p) in EVIDENCE.items()},
        cpu_receipt_sha256=hashlib.sha256(cpu_body).hexdigest(), gpu_receipt_sha256=hashlib.sha256(gpu_body).hexdigest())
    return pack(receipt, bodies)


def collect_stage(function, stem, arguments, pins, *, collect=False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    target, job = OUTPUT/(stem+'.json'), OUTPUT/(stem+'-job.json')
    if target.exists():
        # Read a completed matching stage, never rerun it or overwrite evidence.
        result = json.loads(target.read_bytes())
        require_test(result, pins)
        return target.read_bytes()
    if collect and job.exists():
        record = json.loads(job.read_bytes())
    else:
        if collect and job.with_suffix('.reserved.json').exists():
            raise PermissionError('Ambiguous prior submission; never automatically resubmit')
        record = submit_once(job, lambda: function.spawn(*arguments),
            dict(image_id=image.object_id, profile='sankar132095', environment='main'))
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, {**record, **result}, 2097152)
    print(json.dumps({k: v for k, v in result.items() if k not in ('code_hashes', 'individual_tests')}), flush=True)
    require_test(result, pins)
    return target.read_bytes()


@app.local_entrypoint()
def main(action: str = 'test', approved: bool = False):
    pins = snapshot(ROOT)
    if action in ('test', 'collect-tests'):
        cpu = collect_stage(regression, 'executor-tests-attempt-1', (pins,), pins, collect=action == 'collect-tests')
        collect_stage(gpu_smoke, 'executor-gpu-attempt-1', (pins, cpu), pins, collect=action == 'collect-tests')
        return
    if action not in ('live', 'collect-live') or (action == 'live' and not approved):
        raise PermissionError('Use test/collect-tests or explicitly approved live/collect-live')
    from src.utils.durable_review import submit_once
    from src.utils.clay_acceptance_control import publish
    target, job = OUTPUT/'acceptance-attempt-1', OUTPUT/'acceptance-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('A1 output exists; no rerun or overwrite')
    cpu = (OUTPUT/'executor-tests-attempt-1.json').read_bytes()
    gpu = (OUTPUT/'executor-gpu-attempt-1.json').read_bytes()
    require_test(json.loads(cpu), pins); require_test(json.loads(gpu), pins)
    if action == 'live':
        record = submit_once(job, lambda: live.spawn(pins, cpu, gpu, True),
            dict(image_id=image.object_id, profile='sankar132095', environment='main', scope_sha256=FROZEN_SCOPE_SHA,
                 timeout_seconds=1800, retries=0, maximum_b2_bytes=750157348,
                 maximum_range_gets=2864, maximum_heads=16, maximum_checkpoint_bytes=5158764629))
    else:
        record = json.loads(job.read_bytes())
    print(json.dumps(record), flush=True)
    bundle = modal.FunctionCall.from_id(record['function_call_id']).get()
    bundle['receipt'].update(record)
    publish(target, bundle)
    result = bundle['receipt']
    print(json.dumps({k: v for k, v in result.items() if k not in ('code_hashes', 'range_receipts', 'head_diagnostics', 'checkpoint_inventory')}), flush=True)
    if result['status'] != 'a1_engineering_acceptance_passed_no_accuracy_claim':
        raise RuntimeError('A1 failed; evidence saved; stop without retry')
