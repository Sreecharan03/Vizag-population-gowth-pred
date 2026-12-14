"""Offline measurement of Clay import-time global precision mutation; no weights or IO."""
import json
import os
from pathlib import Path
import modal
if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
    raise PermissionError('sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag');sys.path.insert(0,'/opt/clay-source')
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results/scientific_design_review/clay-batch-parity-1.0.0'
app=modal.App('vizag-clay-import-precision-state',image=modal.Image.from_id('im-nNl2cmVVmSYtDbgzLZ6vFv'))


@app.function(cpu=2,memory=8192,timeout=180,retries=0)
def inspect_state():
    import torch
    import hashlib
    from src.models.clay_acceptance import configure_determinism
    from src.models.clay_environment import deny_outbound_requests,validate_source_payload
    def state():return dict(matmul_precision=torch.get_float32_matmul_precision(),
        matmul_allow_tf32=torch.backends.cuda.matmul.allow_tf32,cudnn_allow_tf32=torch.backends.cudnn.allow_tf32)
    with deny_outbound_requests() as attempts:
        configure_determinism(torch,'cpu');before=state()
        from claymodel.model import Encoder
        after=state()
        configure_determinism(torch,'cpu');restored=state()
        body=Path('/opt/clay-source/claymodel/model.py').read_bytes();validate_source_payload('claymodel/model.py',body)
    return dict(status='measured',before_import=before,after_import=after,after_reapply=restored,
        source_sha256=hashlib.sha256(body).hexdigest(),outbound_attempts=len(attempts),b2_requests=0,
        checkpoint_requests=0,model_fits=0,weights_loaded=False)


@app.local_entrypoint()
def main():
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    target=OUT/'import-state-attempt-1.json';job=OUT/'import-state-attempt-1-job.json'
    if target.exists():raise FileExistsError('Occupied state diagnostic')
    if not job.exists():record=submit_once(job,lambda:inspect_state.spawn(),dict(profile='sankar132095',environment='main'))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    result=modal.FunctionCall.from_id(record['function_call_id']).get();write_receipt(target,result,1048576)
    print(json.dumps(result),flush=True)
