"""Bounded diagnosis of existing batch parity failure; no model fitting or benchmark."""
import hashlib
import io
import json
import os
from pathlib import Path
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag');sys.path.insert(0,'/opt/clay-source')
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results/scientific_design_review/clay-batch-parity-1.0.0'
FILES=('src/models/clay_precision.py','src/models/clay_screening_features.py','tests/unit/test_clay_precision.py','src/models/clay_batch_parity.py','tests/unit/test_clay_batch_parity.py','clay_batch_parity_job.py')
image=modal.Image.from_id('im-TRBC5lG3PlJaDJSvAVQ7K9')
for name in FILES:image=image.add_local_file(name,'/root/vizag/'+name,copy=True)
app=modal.App('vizag-clay-batch-parity-diagnosis',image=image)


def packed(result,outputs=None):
    outputs={} if outputs is None else outputs
    result['artifacts']={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in outputs.items()}
    outputs['receipt.json']=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    if sum(map(len,outputs.values()))>67108864:raise ValueError('Diagnostic output limit exceeded')
    return outputs


def identity(pins):
    import platform
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2]!=('3','12'):raise ValueError('Python3.12 required')
    for n,p in pins.items():
        if hashlib.sha256(Path(n).read_bytes()).hexdigest()!=p:raise ValueError('Implementation drift')


@app.function(cpu=2,memory=8192,timeout=900,retries=0)
def tests(pins:dict):
    identity(pins)
    import pytest
    from src.models.clay_environment import deny_outbound_requests,SOURCES,validate_source_payload
    class Outcomes:
        rows=[]
        def pytest_runtest_logreport(self,report):
            if report.when=='call' or report.failed or report.skipped:
                self.rows.append(dict(nodeid=report.nodeid,outcome=report.outcome,phase=report.when))
    outcomes=Outcomes()
    with deny_outbound_requests() as attempts:
        code=int(pytest.main(['-q','-rfEs','-p','no:cacheprovider',
            *['tests/unit/'+n+'.py' for n in ('test_clay_precision','test_clay_batch_parity','test_clay_screening','test_clay_adapter',
              'test_clay_acceptance','test_clay_decoder_probe','test_clay_checkpoint','test_transport_diagnostics')]],plugins=[outcomes]))
        sources={n:(Path('/opt/clay-source')/n).read_bytes() for n in SOURCES if n.endswith('.py')}
        for n,b in sources.items():validate_source_payload(n,b)
    passed=not code and outcomes.rows and all(r['outcome']=='passed' for r in outcomes.rows) and not attempts
    return packed(dict(status='passed' if passed else 'failed',code_hashes=pins,pytest_exit_code=code,
        tests=outcomes.rows,outbound_attempts=len(attempts),b2_requests=0,model_fits=0),
        {'clay_'+Path(n).name:b for n,b in sources.items()})


@app.function(cpu=2,memory=16384,gpu='L4',timeout=600,retries=0)
def synthetic(pins:dict):
    identity(pins)
    import time
    import rasterio
    import torch
    import numpy as np
    from src.models.clay_environment import deny_outbound_requests
    from src.models.clay_acceptance import configure_determinism,encode
    from src.models.clay_adapter import pool_tokens
    from src.models.clay_batch_parity import compare,CANDIDATES
    from claymodel.model import Encoder
    started=time.monotonic()
    with deny_outbound_requests() as attempts:
        configure_determinism(torch,'cuda');torch.manual_seed(0)
        model=Encoder(mask_ratio=0.,patch_size=8,shuffle=False,dim=1024,depth=24,heads=16,dim_head=64,mlp_ratio=4).eval().requires_grad_(False).cuda()
        rng=np.random.default_rng(42);pixels=rng.normal(size=(64,6,128,128)).astype(np.float32)
        valid=rng.random((64,128,128))>.03
        for i in range(64):pixels[i,:,~valid[i]]=0
        refs=[pool_tokens(encode(model,pixels[i:i+1],torch,'cuda')[0],valid[i])[0] for i in range(4)]
        reports=[]
        for size in CANDIDATES:
            tokens=encode(model,pixels[:size],torch,'cuda')
            reports.append(dict(size=size,comparisons=[compare(pool_tokens(tokens[i],valid[i])[0],refs[i]) for i in range(min(size,4))]))
    if attempts:raise PermissionError('Offline probe attempted outbound access')
    return packed(dict(status='diagnostic_complete',reports=reports,code_hashes=pins,
        elapsed_seconds=time.monotonic()-started,device=torch.cuda.get_device_name(0),
        b2_requests=0,checkpoint_requests=0,model_fits=0,random_weights_only=True,outbound_attempts=len(attempts)))


@app.local_entrypoint()
def main(action:str='tests'):
    from src.utils.durable_review import submit_once
    if action not in ('tests','synthetic'):raise ValueError('Tests or synthetic only')
    pins={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    target=OUT/(action+'-attempt-3');job=OUT/(action+'-attempt-3-job.json')
    if target.exists():raise FileExistsError('Occupied diagnostic attempt; no overwrite')
    if not job.exists():
        if action=='synthetic':
            prior=json.loads((OUT/'tests-attempt-3/receipt.json').read_bytes())
            if prior['status']!='passed' or prior['code_hashes']!=pins:raise PermissionError('Same-code tests required')
        worker=tests if action=='tests' else synthetic
        record=submit_once(job,lambda:worker.spawn(pins),dict(profile='sankar132095',environment='main',action=action))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    outputs=modal.FunctionCall.from_id(record['function_call_id']).get()
    target.mkdir(parents=True,exist_ok=False)
    for n,b in outputs.items():
        if Path(n).name!=n:raise ValueError('Unsafe diagnostic filename')
        with (target/n).open('xb') as stream:stream.write(b)
    result=json.loads(outputs['receipt.json'])
    print(json.dumps({k:v for k,v in result.items() if k not in ('tests','artifacts','code_hashes')}),flush=True)
    if result['status'] not in ('passed','diagnostic_complete'):raise RuntimeError('Diagnostic gate failed; stop')
