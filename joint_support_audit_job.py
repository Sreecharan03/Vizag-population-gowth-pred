"""Approved 1.84GB joint-support audit. No fitting, relabelling or B2 writes."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')
import joint_support_plan_job as planning
from src.utils.source_snapshot import ignore_generated_source

ROOT,PARENT = planning.ROOT,planning.PARENT
TESTS = planning.TESTS + ('tests/unit/test_joint_support_executor.py','tests/unit/test_clay_decoder_probe.py',
    'tests/unit/test_clay_decoder_process.py','tests/unit/test_isolated_process.py')
FILES = planning.FILES + ('joint_support_audit_job.py','src/datasets/joint_support_inputs.py',
    'src/datasets/joint_support_executor.py','src/datasets/joint_support_process.py',
    'src/datasets/joint_support_checkpoints.py',
    'src/datasets/clay_decoder_probe.py','src/datasets/clay_decoder_process.py','src/utils/isolated_process.py',
    'src/utils/clay_preflight_control.py','src/utils/joint_support_control.py','src/utils/secrets.py',
    'tests/unit/test_joint_support_executor.py','tests/unit/test_clay_decoder_probe.py',
    'tests/unit/test_clay_decoder_process.py','tests/unit/test_isolated_process.py')
image = (planning.image
    .add_local_file('joint_support_audit_job.py',remote_path='/root/vizag/joint_support_audit_job.py',copy=True)
    .add_local_file('joint_support_plan_job.py',remote_path='/root/vizag/joint_support_plan_job.py',copy=True)
    .add_local_dir(PARENT+'paired-dw-pixel-canary-attempt-2',remote_path='/opt/vizag-joint-cache/canary',copy=True)
    .add_local_dir(PARENT+'paired-dw-pixel-expansion-attempt-1',remote_path='/opt/vizag-joint-cache/expansion',copy=True)
    .add_local_file(PARENT+'paired-dw-pixel-canary-attempt-1/boundary.geojson',
        remote_path='/opt/vizag-joint-cache/boundary.geojson',copy=True))
app = modal.App('vizag-approved-joint-support-audit',image=image)


def hashes(root):
    return {n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in FILES}


def environment():
    import platform
    import importlib.metadata
    if platform.python_version_tuple()[:2] != ('3','12'): raise ValueError('Python3.12 required')
    versions = {n:importlib.metadata.version(n) for n in ('numpy','rasterio','boto3','botocore','pytest')}
    if versions != dict(numpy='2.2.6',rasterio='1.5.0',boto3='1.43.0',botocore='1.43.0',pytest='8.4.2'):
        raise ValueError('Pinned scientific environment changed')
    return versions


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def test_wrapper():
    import os
    import sys
    import re
    import platform
    from src.utils.isolated_process import run_process
    os.chdir('/root/vizag'); versions = environment()
    driver = '''import sys,resource,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as outbound:
    code=pytest.main(['-q',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(outbound)),flush=True)
sys.exit(int(code) if not outbound else 90)
'''
    process = run_process([sys.executable,'-c',driver,*TESTS],cwd='/root/vizag',timeout_seconds=240)
    matches = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail'])
    print(process['log_tail'],flush=True)
    return dict(status='passed' if process['return_code'] == 0 and matches == ['0'] else 'failed',
        pytest_exit_code=process['return_code'],outbound_attempts=0 if matches == ['0'] else None,
        test_process=process,code_hashes=hashes(Path('/root/vizag')),package_versions=versions,
        python=platform.python_version(),b2_reads=0,model_fits=0)


@app.function(cpu=2,memory=4096,timeout=1800,retries=0,
    secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def live(test_body:bytes,approved:bool=False):
    from src.datasets.joint_support_process import supervise
    from src.utils.label_diagnosis_control import digest
    from src.utils.joint_support_control import validate
    tested = json.loads(test_body); current = hashes(Path('/root/vizag'))
    if (approved is not True or tested.get('status') != 'passed' or tested.get('code_hashes') != current
            or tested.get('outbound_attempts') != 0 or tested.get('package_versions') != environment()):
        raise PermissionError('Passing same-code environment and exact read approval required')
    bundle = supervise(cwd='/root/vizag')
    bundle['receipt'].update(code_hashes=current,test_receipt_sha256=digest(test_body),package_versions=environment())
    validate(bundle)
    return bundle


@app.local_entrypoint()
def main(action:str='test',approve_joint_audit:bool=False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.joint_support_control import publish,SUCCESS
    parent = ROOT/PARENT; testing = action in ('test','collect-test')
    test_target = parent/'joint-support-audit-tests-attempt-3.json'
    stem = 'joint-support-audit-tests-attempt-3' if testing else 'joint-support-audit-attempt-2'
    target = test_target if testing else parent/stem; job = parent/(stem+'-job.json')
    if target.exists(): raise FileExistsError('Existing joint audit output; no overwrite')
    metadata = dict(image_id=image.object_id,code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job,lambda:test_wrapper.spawn(),metadata)
    elif action == 'run':
        if not approve_joint_audit: raise PermissionError('Exact joint read scope approval required')
        body = test_target.read_bytes(); tested = json.loads(body)
        if (tested.get('status') != 'passed' or tested.get('code_hashes') != metadata['code_hashes']
                or tested.get('image_id') != image.object_id): raise PermissionError('Passing same-image tests required')
        metadata.update(approval_basis='User: plese resolve and run; fresh bounded rerun after attempt1 failure',
            prior_attempt_reserved_bytes=1799464973,prior_attempt_completed_bytes=1799202829,
            maximum_source_bytes=1837790536,maximum_gets=7019,maximum_heads=48,
            maximum_output_bytes=8388608,b2_writes=0,model_fits=0,labels_changed=False)
        record = submit_once(job,lambda:live.spawn(body,approved=True),metadata)
    elif action in ('collect','collect-test'): record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown audit action')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('Remote source mismatch')
    if testing: write_receipt(target,dict(record,**result),1048576)
    else:
        result['receipt'].update(record); publish(target,result)
    print(json.dumps({k:receipt.get(k) for k in ('status','validation_error','gate','range_get_attempts',
        'head_attempts','completed_bytes','elapsed_seconds')}),flush=True)
    if receipt['status'] not in ('passed',SUCCESS): raise RuntimeError('Audit stopped; evidence saved; no automatic retry')
