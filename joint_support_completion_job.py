"""Offline completion of the joint seasonal-support diagnostic. ZERO B2/EE requests.

The final 20240330 pair could not be re-decoded (persistent B2 HTTP503). Its
twelve core validity masks are, however, uniquely determined by the hash-pinned
review-1.4.1 per-date counts (each 0 or 2500 of 2500). This runner completes
the support curves from saved evidence only, on the already tested image
im-0HKeyu8VKFQxGQdRwkRQ2K plus three new files. No secrets are attached, sockets
are denied during computation, and the single receipt is create-only.
"""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
BASE_IMAGE = 'im-0HKeyu8VKFQxGQdRwkRQ2K'
TESTED_RECEIPT = (PARENT+'joint-support-retry-tests-attempt-2.json',
    '421d295db1481e2c35aeb7051038eb47bb078d265429ba762e1917a51116ee90')
DW_REVIEW = (PARENT+'paired-dw-expansion-review-attempt-1.json',
    '0404715fa6daa93f394ca4f50cdcb576698fd6243d60555784a7dbf905932a4f')
NEW = ('joint_support_completion_job.py','src/labels/joint_support_completion.py',
    'tests/unit/test_joint_support_completion.py')
REUSED = ('src/labels/sentinel_joint_support.py','src/datasets/joint_support_inputs.py',
    'src/datasets/joint_support_resume.py','src/datasets/joint_support_executor.py',
    'src/datasets/clay_decoder_probe.py','src/labels/dw_pixel_canary.py','src/labels/dw_pixel_expansion.py',
    'src/labels/dw_pixel_diagnosis.py','src/models/clay_environment.py','src/utils/isolated_process.py',
    'src/preprocessing/scl_mask.py','src/datasets/clay_range_plan.py','src/datasets/sentinel_patch_review.py',
    'tests/unit/test_sentinel_joint_support.py','tests/unit/test_joint_support_resume.py',
    'tests/unit/test_dw_pixel_diagnosis.py','tests/unit/test_clay_decoder_probe.py')
TESTS = ('tests/unit/test_joint_support_completion.py','tests/unit/test_sentinel_joint_support.py',
    'tests/unit/test_joint_support_resume.py')
SUCCESS = 'joint_support_completed_from_saved_evidence_scientific_gates_open'
DRIVER = '''import resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-p','no:cacheprovider',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''

image = modal.Image.from_id(BASE_IMAGE)
for name in NEW:
    image = image.add_local_file(name,remote_path='/root/vizag/'+name,copy=True)
app = modal.App('vizag-offline-joint-support-completion',image=image)


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

SNAPSHOT = {n:digest(ROOT/n) for n in NEW} if modal.is_local() else None


@app.function(cpu=2,memory=4096,timeout=600,retries=0)
def complete(review_body:bytes,pins:dict):
    import os
    import re
    import sys
    import platform
    import importlib.metadata
    import time
    started = time.monotonic(); os.chdir('/root/vizag')
    result = dict(status='joint_support_completion_failed',gate='environment',b2_requests=0,
        earthengine_requests=0,secrets_attached=False,model_fits=0,labels_changed=False,
        weights_downloaded=0,training_authorized=False,independent_truth_validated=False,
        label_dip_cause_established=False,predictive_improvement_established=False)
    versions = {n:importlib.metadata.version(n) for n in ('numpy','rasterio','pytest')}
    result.update(python=platform.python_version(),package_versions=versions)
    if platform.python_version_tuple()[:2] != ('3','12') or versions['numpy'] != '2.2.6':
        return result
    result['gate'] = 'code_hashes'
    remote = {n:digest('/root/vizag/'+n) for n in (*REUSED,*NEW)}
    result['code_hashes'] = remote
    if any(remote[n] != pins['reused'][n] for n in REUSED) or any(remote[n] != pins['new'][n] for n in NEW):
        return result
    result['gate'] = 'tests'
    from src.utils.isolated_process import run_process
    process = run_process([sys.executable,'-c',DRIVER,*TESTS],cwd='/root/vizag',timeout_seconds=300)
    offline = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail']) == ['0']
    summary = re.findall(r'(\d+ passed[^\n]*)',process['log_tail'])
    result['tests'] = dict(files=list(TESTS),return_code=process['return_code'],timed_out=process['timed_out'],
        outbound_attempts=0 if offline else None,summary=summary[-1] if summary else None,
        log_tail=process['log_tail'][-6000:])
    if process['return_code'] != 0 or not offline: return result
    result['gate'] = 'completion'
    import numpy as np
    from src.models.clay_environment import deny_outbound_requests
    from src.datasets.joint_support_inputs import load
    from src.datasets.joint_support_resume import load_resume,SCENE
    from src.labels.dw_pixel_canary import boundary_mask,decode_npy
    from src.labels.dw_pixel_expansion import case_grid
    from src.labels.dw_pixel_diagnosis import EPOCHS
    from src.labels.joint_support_completion import determined_final_masks,support_report,check_reference
    try:
        with deny_outbound_requests() as outbound:
            if hashlib.sha256(review_body).hexdigest() != pins['dw_review']:
                raise ValueError('Saved DW-only review hash mismatch')
            saved = json.loads(review_body)
            if saved['transition_counts'] != {'2020-2022':dict(differing=0,scorable=12),
                    '2022-2024':dict(differing=2,scorable=12)}:
                raise ValueError('Saved DW-only review is not the completed reference')
            scope,data,boundary,dw = load(); seed = load_resume(scope,data)
            cases = data['plan.json']['selection']['selected']
            valid,provenance = determined_final_masks(seed['arrays']['valid'],cases,
                data['prior.json']['cell_date_statistics'],SCENE)
            if len(seed['records']) != 276 or len(provenance) != 12:
                raise ValueError('Expected 276 decoded plus 12 count-determined records')
            full_counts = {2020:33,2022:32,2024:29}
            cubes = {c['grid_id']:{y:decode_npy(dw[(c['grid_id'],y)],full_counts[y]) for y in EPOCHS} for c in cases}
            aois = {c['grid_id']:boundary_mask(boundary,case_grid(c)) for c in cases}
            report = support_report(cases,valid,cubes,aois,full_counts)
            check_reference(report['cases'],saved['table'])
            completed_valid_sha256 = hashlib.sha256(np.ascontiguousarray(valid).tobytes()).hexdigest()
        result.update(report,status=SUCCESS,gate='complete',outbound_attempts=len(outbound),
            decoded_mask_records=276,count_determined_mask_records=12,final_date_provenance=provenance,
            completed_valid_array_sha256=completed_valid_sha256,dw_only_reference_reproduced=True,
            resume_checkpoint_sha256=seed['receipt_sha256'],
            claim_boundary=('Joint seasonal support diagnostic on 12 outcome-selected cells. Final-date '
                'masks are count-determined from pinned prior statistics, not re-decoded. Not per-acquisition '
                'DW/Sentinel joint masks, not citywide label error, not prospective eligibility.'))
    except Exception as exc:
        result.update(error_type=type(exc).__name__,error=str(exc)[:500])
    result['elapsed_seconds'] = time.monotonic()-started
    if len(json.dumps(result,sort_keys=True,allow_nan=False)) > 1048576:
        return dict(status='joint_support_completion_failed',gate='output_cap',error='Receipt exceeds 1 MiB')
    return result


@app.local_entrypoint()
def main(action:str='run'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT
    target = parent/'joint-support-completion-attempt-1.json'
    job = parent/'joint-support-completion-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing completion receipt; no overwrite')
    if action == 'run':
        if {n:digest(ROOT/n) for n in NEW} != SNAPSHOT:
            raise ValueError('Source changed during image construction; no submission')
        tested = (ROOT/TESTED_RECEIPT[0]).read_bytes()
        if hashlib.sha256(tested).hexdigest() != TESTED_RECEIPT[1]: raise ValueError('Tested receipt hash mismatch')
        tested = json.loads(tested)
        if tested['status'] != 'passed' or tested['image_id'] != BASE_IMAGE: raise ValueError('Base image not tested')
        review_body = (ROOT/DW_REVIEW[0]).read_bytes()
        if hashlib.sha256(review_body).hexdigest() != DW_REVIEW[1]: raise ValueError('DW review hash mismatch')
        pins = dict(reused={n:tested['code_hashes'][n] for n in REUSED},new=SNAPSHOT,dw_review=DW_REVIEW[1])
        metadata = dict(base_image_id=BASE_IMAGE,image_id=image.object_id,tested_receipt_sha256=TESTED_RECEIPT[1],
            pins=pins,b2_requests_authorized=0,secrets_attached=False,
            runner_sha256=SNAPSHOT['joint_support_completion_job.py'])
        record = submit_once(job,lambda:complete.spawn(review_body,pins),metadata)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline completion only: run or collect')
    print(json.dumps({k:record[k] for k in ('function_call_id','image_id','submitted_at_utc')}),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),1048576)
    print(json.dumps({k:result.get(k) for k in ('status','gate','error_type','error','outbound_attempts',
        'elapsed_seconds')}|dict(tests=(result.get('tests') or {}).get('summary')),indent=1),flush=True)
    if result['status'] != SUCCESS: raise RuntimeError('Completion stopped; evidence saved; no automatic retry')
