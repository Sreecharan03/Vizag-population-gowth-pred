"""Offline Modal regression for safe B2 response diagnostics. ZERO B2/EE requests.

Run only as:
  MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run transport_diagnostics_tests_job.py
Tested base image im-0HKeyu8VKFQxGQdRwkRQ2K plus changed/new transport files.
No secrets attached; sockets denied in the test child; create-only receipt.
"""
import hashlib
import json
import os
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
BASE_IMAGE = 'im-0HKeyu8VKFQxGQdRwkRQ2K'
OUT = 'results/scientific_design_review/transport-diagnostics-1.0.0/'
CHANGED = ('transport_diagnostics_tests_job.py','src/datasets/transport_diagnostics.py',
    'src/datasets/clay_decoder_probe.py','src/datasets/joint_support_retry.py',
    'tests/unit/test_transport_diagnostics.py')
TESTS = ('tests/unit/test_transport_diagnostics.py','tests/unit/test_sentinel_joint_support.py',
    'tests/unit/test_dw_pixel_diagnosis.py','tests/unit/test_preprocessing_scl_mask.py',
    'tests/unit/test_joint_support_executor.py','tests/unit/test_clay_decoder_probe.py',
    'tests/unit/test_clay_decoder_process.py','tests/unit/test_isolated_process.py',
    'tests/unit/test_joint_support_resume.py','tests/unit/test_joint_support_retry.py')
UNCHANGED = tuple(t for t in TESTS if t not in CHANGED) + ('src/datasets/joint_support_resume.py',
    'src/datasets/joint_support_executor.py','src/utils/isolated_process.py','src/models/clay_environment.py')
DRIVER = '''import resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-p','no:cacheprovider',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''

image = modal.Image.from_id(BASE_IMAGE)
for name in CHANGED:
    image = image.add_local_file(name,remote_path='/root/vizag/'+name,copy=True)
app = modal.App('vizag-offline-transport-diagnostics-tests',image=image)


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

SNAPSHOT = {n:digest(ROOT/n) for n in (*CHANGED,*UNCHANGED)} if modal.is_local() else None


@app.function(cpu=2,memory=4096,timeout=420,retries=0)
def tests(pins:dict):
    import re
    import sys
    import platform
    import importlib.metadata
    os.chdir('/root/vizag'); sys.path.insert(0,'/root/vizag')
    remote = {n:digest('/root/vizag/'+n) for n in pins}
    versions = {n:importlib.metadata.version(n) for n in ('numpy','rasterio','boto3','botocore','pytest')}
    result = dict(status='failed',gate='code_hashes',code_hashes=remote,python=platform.python_version(),
        package_versions=versions,b2_requests=0,secrets_attached=False,model_fits=0,weights_downloaded=0)
    if remote != pins or platform.python_version_tuple()[:2] != ('3','12'): return result
    from src.utils.isolated_process import run_process
    process = run_process([sys.executable,'-c',DRIVER,*TESTS],cwd='/root/vizag',timeout_seconds=300)
    offline = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail']) == ['0']
    summary = re.findall(r'(\d+ passed[^\n]*)',process['log_tail'])
    result.update(gate='tests',status='passed' if process['return_code'] == 0 and offline else 'failed',
        pytest_exit_code=process['return_code'],timed_out=process['timed_out'],
        outbound_attempts=0 if offline else None,summary=summary[-1] if summary else None,
        test_files=list(TESTS),log_tail=process['log_tail'][-8000:])
    return result


@app.local_entrypoint()
def main(action:str='test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    if (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095','main'):
        raise PermissionError('Run with MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main')
    target = ROOT/OUT/'transport-diagnostics-tests-attempt-1.json'
    job = ROOT/OUT/'transport-diagnostics-tests-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing receipt; no overwrite')
    if action == 'test':
        current = {n:digest(ROOT/n) for n in SNAPSHOT}
        if current != SNAPSHOT: raise ValueError('Source changed during image construction; no submission')
        record = submit_once(job,lambda:tests.spawn(SNAPSHOT),dict(base_image_id=BASE_IMAGE,
            image_id=image.object_id,code_hashes=SNAPSHOT,profile='sankar132095',environment='main',
            b2_requests_authorized=0,secrets_attached=False))
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline tests only')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),1048576)
    print(json.dumps({k:result.get(k) for k in ('status','gate','summary','outbound_attempts','python')},indent=1),flush=True)
    if result['status'] != 'passed': raise RuntimeError('Tests failed; evidence saved; no automatic retry')
