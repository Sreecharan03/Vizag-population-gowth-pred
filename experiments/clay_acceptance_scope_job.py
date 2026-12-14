"""A1 scope/parity regression only. No secrets, B2, weights or inference.

This deliberately exposes no live entrypoint: scope tests alone cannot authorise
the unfinished end-to-end executor. Use sankar132095/main explicitly.
"""
import hashlib
import json
import os
from pathlib import Path

import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
BASE = 'im-irROhttpLKKBhSo2Llfe69'
PREFIX = 'results/scientific_design_review/'
DESIGN = PREFIX+'clay-design-1.0.0/'
REFS = {
    'lock': (DESIGN+'real-image-preflight-attempt-1/source-lock.json', '9d5489a0ce8622894f1cb46f222ffd728ae750848128ab16fdbbe244f38009bb'),
    'plans': (DESIGN+'real-image-preflight-attempt-1/range-plan.json', '78e4025f646eae361d9435a40c96f8aef56824e3d2e4484a0ad2be442662673c'),
    'review': (DESIGN+'real-image-range-review-attempt-1.json', 'a26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183'),
    'prior': (PREFIX+'review-1.4.0/individual-date-preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'c2a': (DESIGN+'real-image-decoder-attempt-1/receipt.json', '1220d755e56e263e1868722697448669467092ff2fe1775c7ac4c720630fc0d1'),
}
TESTS = ('test_clay_acceptance_scope', 'test_clay_acceptance', 'test_clay_adapter',
    'test_clay_checkpoint', 'test_clay_checkpoint_torch', 'test_clay_environment',
    'test_clay_decoder_probe', 'test_clay_decoder_process', 'test_isolated_process',
    'test_transport_diagnostics', 'test_preprocessing_scl_mask', 'test_sentinel_joint_support',
    'test_dw_pixel_diagnosis', 'test_joint_support_completion', 'test_joint_support_executor',
    'test_joint_support_resume', 'test_joint_support_retry', 'test_context_geometry')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(root):
    names = ['clay_acceptance_scope_job.py', 'pyproject.toml']
    for top in ('src', 'tests', 'configs'):
        names.extend(p.relative_to(root).as_posix() for p in sorted((root/top).rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo'))
    return {name: digest(root/name) for name in names}


image = modal.Image.from_id(BASE).env({'CLAY_A1_SCOPE_FIXTURES': '/opt/vizag-a1-scope'})
for name, (path, expected) in REFS.items():
    if modal.is_local() and digest(ROOT/path) != expected:
        raise ValueError('Saved input hash mismatch: '+name)
    image = image.add_local_file(path, remote_path='/opt/vizag-a1-scope/'+name+'.json', copy=True)
for directory in ('src', 'tests', 'configs'):
    image = image.add_local_dir(directory, remote_path='/root/vizag/'+directory, copy=True,
        ignore=['**/__pycache__/**', '**/*.pyc', '**/*.pyo'])
image = image.add_local_file('pyproject.toml', '/root/vizag/pyproject.toml', copy=True)
image = image.add_local_file('clay_acceptance_scope_job.py', '/root/vizag/clay_acceptance_scope_job.py', copy=True)
app = modal.App('vizag-clay-a1-scope-regression', image=image)


@app.function(cpu=2, memory=8192, timeout=900, retries=0)
def regression(pins: dict):
    import platform
    import sys
    import tempfile
    import xml.etree.ElementTree as ET
    from src.utils.isolated_process import run_process
    from src.models.clay_acceptance_scope import build_scope, scope_sha256
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12') or snapshot(Path('/root/vizag')) != pins:
        raise ValueError('Python/source snapshot mismatch')
    with deny_outbound_requests() as attempts:
        data = {}
        for name, (_, expected) in REFS.items():
            path = Path('/opt/vizag-a1-scope')/(name+'.json')
            if digest(path) != expected:
                raise ValueError('Baked scope input hash mismatch')
            data[name] = json.loads(path.read_bytes())
        scope = build_scope(data['lock'], data['plans'], data['review'], data['prior'])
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
    scratch = Path(tempfile.mkdtemp(prefix='clay-a1-scope-tests-'))
    junit = scratch/'results.xml'
    process = run_process([sys.executable, '-c', driver, str(junit),
        *['tests/unit/'+name+'.py' for name in TESTS]], cwd='/root/vizag', timeout_seconds=780, log_limit=65536)
    individual = []
    if junit.is_file():
        for test in ET.parse(junit).getroot().iter('testcase'):
            status = next((tag for tag in ('failure', 'error', 'skipped') if test.find(tag) is not None), 'passed')
            individual.append(dict(name=test.get('name'), classname=test.get('classname'), status=status))
    counts = {status: sum(row['status'] == status for row in individual)
              for status in ('passed', 'failure', 'error', 'skipped')}
    scope_tests = [row for row in individual if row['classname'].endswith('test_clay_acceptance_scope')]
    offline_ok = (len(attempts) == 0 and process['log_tail'].count('OUTBOUND_ATTEMPTS=0') == 1)
    passed = (process['return_code'] == 0 and not process['timed_out'] and offline_ok and
              bool(scope_tests) and all(row['status'] == 'passed' for row in individual))
    return dict(status='passed' if passed else 'failed', scope_sha256=scope_sha256(scope),
        scope_summary={k: scope[k] for k in ('epoch', 'maximum_bytes', 'maximum_gets', 'maximum_heads', 'cell_dates')},
        code_hashes=pins, references={name: pin for name, (_, pin) in REFS.items()},
        individual_tests=individual, test_counts=counts, scope_test_count=len(scope_tests),
        process=process, network_gate_passed=offline_ok, python=platform.python_version(),
        b2_requests=0, earthengine_requests=0, secrets_attached=False, weight_bytes=0,
        model_fits=0, live_a1_gates_satisfied=False, live_executor_implemented=False)


@app.local_entrypoint()
def main(action: str = 'test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    output = ROOT/(PREFIX+'clay-acceptance-1.0.0')
    target = output/'scope-tests-attempt-1.json'
    job = output/'scope-tests-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Occupied test receipt; no rerun/overwrite')
    if action == 'test':
        pins = snapshot(ROOT)
        record = submit_once(job, lambda: regression.spawn(pins),
            dict(image_id=image.object_id, base_image_id=BASE, profile='sankar132095', environment='main',
                 runner_sha256=digest(ROOT/'clay_acceptance_scope_job.py')))
    elif action == 'collect':
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Only test/collect actions; no live execution in this runner')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, {**record, **result}, 2097152)
    print(json.dumps({k: v for k, v in result.items() if k not in ('code_hashes', 'individual_tests')}), flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Scope regression failed; receipt preserved; stopped without retry')
