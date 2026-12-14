"""Sankar-only, no-secret offline evaluation-contract acceptance on Modal."""
import hashlib
import json
import os
from pathlib import Path
import modal

ROOT=Path(__file__).resolve().parent
PROFILE='sankar132095'
ENVIRONMENT='main'
BASE='im-uTLsBXaKWg2vBp3xpBBlS7'
FILES=('forecast_protocol_review_job.py','configs/forecast_evaluation_review.json',
       'src/models/forecast_protocol_review.py','tests/unit/test_forecast_protocol_review.py')
REUSED=('src/models/clay_environment.py','src/utils/isolated_process.py')
COMPLETION='results/scientific_design_review/clay-design-1.0.0/joint-support-completion-attempt-1.json'
COMPLETION_SHA='8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a'

if modal.is_local():
    if os.environ.get('MODAL_PROFILE') != PROFILE or os.environ.get('MODAL_ENVIRONMENT') != ENVIRONMENT:
        raise PermissionError('Explicit MODAL_PROFILE=sankar132095 and MODAL_ENVIRONMENT=main required')
else:
    import sys
    sys.path.insert(0,'/root/vizag')


def hashes(root):return {n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in FILES}


SNAPSHOT=hashes(ROOT) if modal.is_local() else None
image=modal.Image.from_id(BASE)
for name in FILES:
    destination='/opt/vizag-evaluation/protocol.json' if name.startswith('configs/') else '/root/vizag/'+name
    image=image.add_local_file(name,remote_path=destination,copy=True)
app=modal.App('vizag-sankar-offline-forecast-protocol',image=image)


@app.function(cpu=2,memory=2048,timeout=300,retries=0)
def review(pins:dict,reused_pins:dict):
    import platform
    import re
    import sys
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3','12'):raise ValueError('Modal Python3.12 required')
    observed={}
    for name in FILES:
        path=Path('/opt/vizag-evaluation/protocol.json') if name.startswith('configs/') else Path('/root/vizag')/name
        observed[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    if observed != pins:raise ValueError('Remote source/config snapshot mismatch')
    for name in REUSED:
        if hashlib.sha256((Path('/root/vizag')/name).read_bytes()).hexdigest()!=reused_pins[name]:
            raise ValueError('Reused isolation helper differs from completed tested snapshot')
    from src.utils.isolated_process import run_process
    driver='''import sys,resource,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-p','no:cacheprovider','tests/unit/test_forecast_protocol_review.py'])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''
    process=run_process([sys.executable,'-c',driver],cwd='/root/vizag',timeout_seconds=180)
    print(process['log_tail'],flush=True)
    offline=re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail'])==['0']
    result=dict(status='protocol_tests_failed',tests=process,code_hashes=observed,
        profile=PROFILE,environment=ENVIRONMENT,python=platform.python_version(),
        b2_requests=0,weights_downloaded=0,model_fits=0,secrets_attached=False)
    if process['return_code']!=0 or process['timed_out'] or not offline:return result
    from src.models.clay_environment import deny_outbound_requests
    from src.models.forecast_protocol_review import review_protocol
    with deny_outbound_requests() as attempts:
        spec=json.loads(Path('/opt/vizag-evaluation/protocol.json').read_bytes())
        result['review']=review_protocol(spec)
    if attempts:raise PermissionError('Unexpected outbound review attempt')
    result.update(status='protocol_review_complete_not_training_approved',outbound_attempts=0)
    return result


@app.local_entrypoint()
def main(action:str='review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent=ROOT/'results/scientific_design_review/forecast-review-2.0.0'
    target=parent/'protocol-review-attempt-1.json';job=parent/'protocol-review-attempt-1-job.json'
    if target.exists():raise FileExistsError('Receipt exists; no overwrite or rerun')
    if action=='review':
        if hashes(ROOT)!=SNAPSHOT:raise ValueError('Source changed during image build; no submission')
        body=(ROOT/COMPLETION).read_bytes()
        if hashlib.sha256(body).hexdigest()!=COMPLETION_SHA:raise ValueError('Completion evidence changed')
        completion=json.loads(body)
        if completion['status']!='joint_support_completed_from_saved_evidence_scientific_gates_open':
            raise ValueError('Prior support diagnostic incomplete')
        reused_pins={n:completion['code_hashes'][n] for n in REUSED}
        for name,value in reused_pins.items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=value:raise ValueError('Reused local helper changed')
        record=submit_once(job,lambda:review.spawn(SNAPSHOT,reused_pins),dict(image_id=image.object_id,
            code_hashes=SNAPSHOT,profile=PROFILE,environment=ENVIRONMENT,
            joint_support_receipt_sha256=COMPLETION_SHA,b2_requests_authorized=0,model_fits_authorized=0))
    elif action=='collect':record=json.loads(job.read_bytes())
    else:raise ValueError('Offline review/collect only')
    print(json.dumps(record),flush=True)
    result=modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes']!=record['code_hashes']:raise ValueError('Returned source mismatch')
    write_receipt(target,dict(record,**result),1048576)
    print(json.dumps(dict(status=result['status'],review=result.get('review')),indent=2),flush=True)
    if result['status']!='protocol_review_complete_not_training_approved':
        raise RuntimeError('Offline acceptance stopped; failed receipt preserved; no retry')
