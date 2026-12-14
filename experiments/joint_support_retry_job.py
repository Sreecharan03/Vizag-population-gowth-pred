"""Approved final-pair-only resume; 55,889,211 new B2 bytes maximum."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')
import joint_support_audit_job as audit

ROOT,PARENT = audit.ROOT,audit.PARENT
TESTS = audit.TESTS + ('tests/unit/test_joint_support_resume.py','tests/unit/test_joint_support_retry.py')
FILES = audit.FILES + ('joint_support_retry_job.py','src/datasets/joint_support_resume.py','tests/unit/test_joint_support_resume.py','src/datasets/joint_support_retry.py','tests/unit/test_joint_support_retry.py')
image = (audit.image.add_local_file('joint_support_retry_job.py',remote_path='/root/vizag/joint_support_retry_job.py',copy=True)
    .add_local_dir(PARENT+'joint-support-audit-attempt-2',remote_path='/opt/vizag-joint-resume',copy=True))
app = modal.App('vizag-final-pair-503-bounded-retry',image=image)


def hashes(root): return {n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in FILES}

SNAPSHOT_HASHES = hashes(ROOT) if modal.is_local() else None


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def tests():
    import os
    import sys
    import re
    from src.utils.isolated_process import run_process
    os.chdir('/root/vizag'); versions = audit.environment()
    driver = '''import resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''
    process = run_process([sys.executable,'-c',driver,*TESTS],cwd='/root/vizag',timeout_seconds=240)
    offline = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail']) == ['0']
    print(process['log_tail'],flush=True)
    return dict(status='passed' if process['return_code'] == 0 and offline else 'failed',
        pytest_exit_code=process['return_code'],outbound_attempts=0 if offline else None,
        code_hashes=hashes(Path('/root/vizag')),package_versions=versions,test_process=process,b2_reads=0,model_fits=0)


@app.function(cpu=2,memory=4096,timeout=600,retries=0,
    secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def live(test_body:bytes,approved:bool=False):
    from src.datasets.joint_support_process import supervise
    from src.utils.joint_support_control import validate
    tested = json.loads(test_body); current = hashes(Path('/root/vizag'))
    if (approved is not True or tested.get('status') != 'passed' or tested.get('code_hashes') != current
            or tested.get('outbound_attempts') != 0 or tested.get('package_versions') != audit.environment()):
        raise PermissionError('Same-code passing tests and exact final-pair approval required')
    result = supervise(cwd='/root/vizag',resume=True,retry_503=True)
    result['receipt'].update(code_hashes=current,test_receipt_sha256=hashlib.sha256(test_body).hexdigest(),
        package_versions=audit.environment())
    validate(result)
    return result


@app.local_entrypoint()
def main(action:str='test',approve_resume:bool=False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.joint_support_control import publish,SUCCESS
    parent = ROOT/PARENT; testing = action in ('test','collect-test')
    test_target = parent/'joint-support-retry-tests-attempt-2.json'
    stem = 'joint-support-retry-tests-attempt-2' if testing else 'joint-support-retry-attempt-1'
    target = test_target if testing else parent/stem; job = parent/(stem+'-job.json')
    if target.exists(): raise FileExistsError('Existing resume output; no overwrite')
    if hashes(ROOT) != SNAPSHOT_HASHES:
        raise ValueError('Source changed during image construction; no submission')
    metadata = dict(image_id=image.object_id,code_hashes=SNAPSHOT_HASHES)
    if action == 'test': record = submit_once(job,lambda:tests.spawn(),metadata)
    elif action == 'run':
        if not approve_resume: raise PermissionError('Exact final-pair scope approval required')
        body = test_target.read_bytes(); tested = json.loads(body)
        if (tested.get('status') != 'passed' or tested.get('code_hashes') != metadata['code_hashes']
                or tested.get('image_id') != image.object_id): raise PermissionError('Passing same-image resume tests required')
        metadata.update(approval_basis='User: yes do; approved bounded503-only final-pair exception',
            maximum_source_bytes=55889211,maximum_gets=214,maximum_heads=2,maximum_output_bytes=8388608,
            reused_scene_pairs=23,b2_writes=0,model_fits=0,labels_changed=False)
        record = submit_once(job,lambda:live.spawn(body,approved=True),metadata)
    elif action in ('collect','collect-test'): record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown resume action')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('Remote source mismatch')
    if testing: write_receipt(target,dict(record,**result),1048576)
    else:
        result['receipt'].update(record); publish(target,result)
    print(json.dumps({k:receipt.get(k) for k in ('status','gate','first_transport_error','validation_error',
        'recovered_checkpoint','completed_bytes','range_get_attempts','head_attempts','elapsed_seconds')}),flush=True)
    if receipt['status'] not in ('passed',SUCCESS): raise RuntimeError('Resume stopped; evidence saved; no automatic retry')
