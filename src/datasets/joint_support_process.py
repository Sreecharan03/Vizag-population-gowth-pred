"""Single crash-contained audit child, no automatic retries."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def child_main(directory,input_pin):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    directory = Path(directory)
    body = (directory/'input.json').read_bytes()
    inputs = json.loads(body)
    if hashlib.sha256(body).hexdigest() != input_pin or inputs not in ({'approved':True},{'approved':True,'resume':True},
            {'approved':True,'resume':True,'retry_503':True}):
        raise PermissionError('Approved parent input required')
    from src.datasets.joint_support_inputs import load
    from src.datasets.joint_support_executor import execute
    from src.utils.joint_support_control import pack
    from src.datasets.joint_support_checkpoints import save,recover
    import boto3
    from botocore.config import Config
    from src.utils.clay_preflight_control import make_client
    client = None; files = {}
    receipt = dict(status='joint_support_audit_failed',gate='child_prechecks',b2_writes=0,
        model_fits=0,weights_downloaded=0,labels_changed=False,training_authorized=False)
    with (directory/'progress.jsonl').open('x',encoding='utf-8') as journal:
        def observe(event):
            journal.write(json.dumps(event,sort_keys=True)+'\n'); journal.flush(); os.fsync(journal.fileno())
        try:
            scope,data,boundary,dw_bodies = load()
            resume = None
            if inputs.get('resume') is True:
                from src.datasets.joint_support_resume import load_resume
                resume = load_resume(scope,data)
                resume['retry_503_approved'] = inputs.get('retry_503') is True
                save(directory,resume['lock'],resume['mask_body'])
            client = make_client(boto3.client,Config,key_id=os.environ['B2_KEY_ID'],application_key=os.environ['B2_APPLICATION_KEY'])
            receipt,files = execute(client,scope,data['plan.json'],data['preflight.json'],data['prior.json'],
                data['preprocessing.yaml'],boundary,dw_bodies,approved=True,observer=observe,
                checkpoint=lambda lock,mask:save(directory,lock,mask),resume=resume)
        except Exception as exc:
            receipt.update(error_type=type(exc).__name__,error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
            if isinstance(exc,(ValueError,PermissionError)): receipt['validation_error'] = str(exc)[:500]
        finally:
            if client is not None: client.close()
    if receipt['status'] != 'joint_support_audit_complete_scientific_gates_open':
        recovered,files = recover(directory)
        receipt['recovered_checkpoint'] = recovered
    bundle = pack(receipt,files)
    output = json.dumps(bundle,sort_keys=True,allow_nan=False).encode()
    if len(output) > 12582912: raise ValueError('Child bundle transport cap exceeded')
    with (directory/'result.json').open('xb') as stream:
        stream.write(output); stream.flush(); os.fsync(stream.fileno())


def supervise(*,cwd,resume=False,retry_503=False):
    from src.utils.isolated_process import run_process
    from src.utils.secrets import redact
    from src.utils.joint_support_control import pack,validate
    from src.datasets.joint_support_checkpoints import recover
    with tempfile.TemporaryDirectory(prefix='vizag-joint-') as work:
        if retry_503 and not resume: raise PermissionError('503 exception requires final-pair resume')
        directory = Path(work)
        body = json.dumps(dict(approved=True,**({'resume':True} if resume else {}),
            **({'retry_503':True} if retry_503 else {})),sort_keys=True).encode()
        with (directory/'input.json').open('xb') as stream: stream.write(body)
        process = run_process([sys.executable,'-m','src.datasets.joint_support_process',work,
            hashlib.sha256(body).hexdigest()],cwd=cwd,timeout_seconds=540 if resume else 1680)
        process['log_tail'] = redact(process['log_tail'])
        result = directory/'result.json'
        if process['return_code'] == 0 and not process['timed_out'] and result.exists() and result.stat().st_size <= 12582912:
            bundle = json.loads(result.read_bytes()); validate(bundle)
        else:
            latest = dict(reserved_bytes=0,completed_bytes=0,range_get_attempts=0,head_attempts=0)
            journal = directory/'progress.jsonl'
            if journal.exists() and journal.stat().st_size <= 8388608:
                for line in journal.read_bytes().split(b'\n')[:-1]: latest = json.loads(line)
            recovered,files = recover(directory)
            bundle = pack(dict(status='joint_support_audit_failed',gate='isolated_child',
                last_durable_progress=latest,transfer_accounting_final=False,
                first_transport_error=latest.get('first_transport_error'),recovered_checkpoint=recovered,
                reserved_payload_upper_bound=latest['reserved_bytes'],completed_payload_lower_bound=latest['completed_bytes'],
                b2_writes=0,model_fits=0,weights_downloaded=0,labels_changed=False,training_authorized=False),files)
        bundle['receipt']['child_process'] = process
        validate(bundle)
        return bundle


if __name__ == '__main__': child_main(sys.argv[1],sys.argv[2])
