"""Offline Modal-only joint-support specification and saved-range planner."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')
from src.utils.source_snapshot import ignore_generated_source

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
REFS = {
    'plan.json':('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'),
    'preflight.json':('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'prior.json':('results/scientific_design_review/review-1.4.1/patch-review-receipt.json',
        '9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1'),
    'preprocessing.yaml':('configs/preprocessing.yaml',
        '9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423')}
TESTS = ('tests/unit/test_sentinel_joint_support.py','tests/unit/test_dw_pixel_diagnosis.py',
    'tests/unit/test_preprocessing_scl_mask.py')
FILES = ('joint_support_plan_job.py','src/labels/sentinel_joint_support.py',
    'tests/unit/test_sentinel_joint_support.py','src/preprocessing/scl_mask.py',
    'src/labels/dw_pixel_expansion.py','src/labels/dw_pixel_canary.py',
    'src/labels/dw_pixel_diagnosis.py','src/datasets/clay_range_plan.py',
    'src/datasets/sentinel_patch_review.py','src/models/clay_environment.py',
    'src/utils/source_snapshot.py','src/utils/durable_review.py','src/utils/review_receipt.py',
    'tests/unit/test_dw_pixel_diagnosis.py','tests/unit/test_preprocessing_scl_mask.py')
image = (modal.Image.from_id('im-7iUiZIPWOP30DnlufE2Toa')
    .add_local_dir('src',remote_path='/root/vizag/src',copy=True,ignore=ignore_generated_source)
    .add_local_dir('tests',remote_path='/root/vizag/tests',copy=True,ignore=ignore_generated_source)
    .add_local_file('joint_support_plan_job.py',remote_path='/root/vizag/joint_support_plan_job.py',copy=True))
for name,(path,_) in REFS.items():
    image = image.add_local_file(path,remote_path='/opt/vizag-joint/'+name,copy=True)
app = modal.App('vizag-offline-joint-support-plan',image=image)


def hashes(root):
    return {n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in FILES}


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def prepare():
    import os
    import platform
    import sys
    sys.path.insert(0,'/root/vizag')
    import src
    import pytest
    import yaml
    from src.models.clay_environment import deny_outbound_requests
    from src.labels.sentinel_joint_support import scope_plan
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise ValueError('Current baked source required')
    if platform.python_version_tuple()[:2] != ('3','12'): raise ValueError('Python3.12 required')
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        data = {}
        for name,(_,pin) in REFS.items():
            body = (Path('/opt/vizag-joint')/name).read_bytes()
            if hashlib.sha256(body).hexdigest() != pin: raise ValueError('Reference pin mismatch')
            data[name] = yaml.safe_load(body) if name.endswith('.yaml') else json.loads(body)
        code = pytest.main(['-q',*TESTS])
        result = dict(status='joint_support_plan_tests_failed',pytest_exit_code=int(code),
            outbound_attempts=len(outbound),code_hashes=hashes(Path('/root/vizag')),
            python=platform.python_version(),b2_reads=0,pixels_requested=0,model_fits=0,
            references={name:pin for name,(_,pin) in REFS.items()})
        if code == 0 and not outbound:
            result.update(status='joint_support_plan_ready_not_executed',scope=scope_plan(
                data['plan.json'],data['preflight.json'],data['prior.json'],data['preprocessing.yaml']))
    return result


@app.local_entrypoint()
def main(action:str='plan'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    target = ROOT/PARENT/'joint-support-plan-attempt-1.json'
    job = ROOT/PARENT/'joint-support-plan-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing joint-support plan; no overwrite')
    metadata = dict(image_id=image.object_id,code_hashes=hashes(ROOT))
    if action == 'plan': record = submit_once(job,lambda:prepare.spawn(),metadata)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline planning only')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if record['code_hashes'] != result['code_hashes']: raise ValueError('Remote source mismatch')
    write_receipt(target,dict(record,**result),2097152)
    scope = result.get('scope',{})
    print(json.dumps({k:result.get(k) for k in ('status','pytest_exit_code','outbound_attempts')}
        | {k:scope.get(k) for k in ('maximum_source_bytes','maximum_range_gets','maximum_head_attempts')}),flush=True)
    if result['status'] != 'joint_support_plan_ready_not_executed':
        raise RuntimeError('Planning tests failed; saved receipt; no automatic retry')
