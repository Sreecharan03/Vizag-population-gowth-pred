"""Create-only delegated Clay screen; explicit sankar132095/main, no benchmark access."""
import hashlib
import io
import json
import os
from pathlib import Path
import time
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag');sys.path.insert(0,'/opt/clay-source')
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/'results/scientific_design_review/clay-screen-1.0.0'
P='results/scientific_design_review/'
FILES=('src/datasets/clay_screening_io.py','src/models/clay_screening_features.py',
       'src/models/clay_screening_eval.py','tests/unit/test_clay_screening.py',
       'configs/clay_screening.json','clay_screening_job.py')
REFS={
 'audit':('results/phase3/storage_audit.json','d479185ce1f4204b71574f9aa8a9d3c679c81b38793a5e24fd8dc82a362e2f8e'),
 'golden_receipt':(P+'clay-acceptance-1.0.0/acceptance-attempt-1/receipt.json','d5d0500f9c783433d659e961c6a54c87e7d0ee4bfd5517fce4531eb283b8e9be'),
 'golden_vectors':(P+'clay-acceptance-1.0.0/acceptance-attempt-1/embeddings.npz','10a0dad8cce57e734d20da8d91c027a5a96af23d8dd1d2b113e6e581b3dc7276')}
image=modal.Image.from_id('im-TGlOJac6DqrJQP0fIcLfBn').pip_install(
 'pandas==2.3.3','scipy==1.16.3','scikit-learn==1.7.2','pyarrow==26.0.0',
 'joblib==1.5.2','threadpoolctl==3.6.0','pytz==2025.2','tzdata==2025.2',extra_options='--no-deps').env({
 'CUBLAS_WORKSPACE_CONFIG':':4096:8','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2',
 'CLAY_A1_EXECUTOR_FIXTURES':'/opt/vizag-a1-executor'})
for name,(local,pin) in REFS.items():
    if modal.is_local() and hashlib.sha256((ROOT/local).read_bytes()).hexdigest()!=pin:
        raise ValueError('Reference hash mismatch: '+name)
    image=image.add_local_file(local,remote_path='/opt/vizag-screen/'+name+('.json' if name=='audit' else ''),copy=True)
for name in FILES:
    image=image.add_local_file(name,remote_path='/root/vizag/'+name,copy=True)
app=modal.App('vizag-clay-controlled-screen',image=image)


def rawjson(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def identity(pins):
    import platform
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2]!=('3','12'):raise ValueError('Python3.12 required')
    for name,pin in pins.items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=pin:raise ValueError('Source hash drift')
    return json.loads(Path('configs/clay_screening.json').read_bytes())


def failure(exc,stage):
    import traceback
    return dict(status='failed',stage=stage,error_type=type(exc).__name__,
       message_sha256=hashlib.sha256(str(exc).encode()).hexdigest(),
       frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name)
               for f in traceback.extract_tb(exc.__traceback__)],b2_writes=0)


@app.function(cpu=2,memory=8192,timeout=900,retries=0)
def tests(pins:dict):
    import importlib.metadata as md
    import subprocess
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    identity(pins)
    expected={'torch':'2.8.0','numpy':'2.2.6','rasterio':'1.5.0','boto3':'1.43.0',
              'pandas':'2.3.3','scikit-learn':'1.7.2','scipy':'1.16.3','pyarrow':'26.0.0'}
    versions={k:md.version(k) for k in expected}
    if any(versions[k].split('+')[0]!=v for k,v in expected.items()):raise ValueError('Environment drift')
    check=subprocess.run(['python','-m','pip','check'],capture_output=True,text=True)
    if check.returncode:raise ValueError('Broken dependency requirements')
    class Outcomes:
        def __init__(self):self.rows=[]
        def pytest_runtest_logreport(self,report):
            if report.when=='call' or report.failed or report.skipped:
                self.rows.append(dict(nodeid=report.nodeid,phase=report.when,outcome=report.outcome))
    outcomes=Outcomes()
    with deny_outbound_requests() as attempts:
        code=int(pytest.main(['-q','-rfEs','-p','no:cacheprovider',
            *['tests/unit/'+n+'.py' for n in ('test_clay_screening','test_clay_adapter','test_clay_acceptance',
              'test_clay_decoder_probe','test_clay_checkpoint','test_clay_checkpoint_torch',
              'test_preprocessing_scl_mask','test_transport_diagnostics','test_context_geometry')]],plugins=[outcomes]))
    passed=not code and outcomes.rows and all(r['outcome']=='passed' for r in outcomes.rows) and not attempts
    return {'receipt.json':rawjson(dict(status='passed' if passed else 'failed',pytest_exit_code=code,
        versions=versions,pip_check=check.stdout.strip(),tests=outcomes.rows,outbound_attempts=len(attempts),
        code_hashes=pins,image_id=image.object_id))}


@app.function(cpu=2,memory=16384,gpu='L4',timeout=600,retries=0)
def gpu(pins:dict):
    identity(pins)
    try:
        import rasterio
        import torch
        import numpy as np
        from src.models.clay_environment import deny_outbound_requests
        from src.models.clay_acceptance import configure_determinism,encode
        from claymodel.model import Encoder
        with deny_outbound_requests() as attempts:
            configure_determinism(torch,'cuda')
            encoder=Encoder(mask_ratio=0.,patch_size=8,shuffle=False,dim=1024,depth=24,heads=16,dim_head=64,mlp_ratio=4).eval().requires_grad_(False).cuda()
            pixels=np.zeros((64,6,128,128),np.float32)
            a=encode(encoder,pixels,torch,'cuda');b=encode(encoder,pixels,torch,'cuda')
            if not np.array_equal(a,b) or a.shape!=(64,257,1024) or attempts:raise ValueError('GPU batch compatibility failed')
        result=dict(status='passed',batch_size=64,shape=list(a.shape),bitwise_repeat=True,
                    device=torch.cuda.get_device_name(0),outbound_attempts=len(attempts),code_hashes=pins)
    except Exception as exc:result=failure(exc,'gpu')
    return {'receipt.json':rawjson(result)}


@app.function(cpu=2,memory=8192,timeout=1800,retries=0,secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def metadata(pins:dict,controls:dict):
    identity(pins)
    try:
        from src.datasets.clay_screening_io import metadata_stage
        from src.models.clay_screening_features import cohort_and_context
        result=metadata_stage(json.loads(Path('/opt/vizag-screen/audit.json').read_bytes()),controls)
        frames=result.pop('frames');bodies=result.pop('controls')
        cohort=cohort_and_context(**frames)
        counts={str(y):dict(issued=int(part.issued.sum()),scorable=int(part.scorable.sum())) for y,part in cohort.groupby('start_epoch')}
        if counts!={'2018':{'issued':4566,'scorable':4566},'2020':{'issued':4504,'scorable':4504}}:
            raise ValueError('Issuance cohort differs from prior proxy protocol: '+str(counts))
        stream=io.BytesIO();cohort.to_parquet(stream,index=False)
        result.update(status='passed',cohort_counts=counts,controls={k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in bodies.items()},code_hashes=pins)
        outputs={'receipt.json':rawjson(result),'cohort.parquet':stream.getvalue()}
        for name in ('feature_manifest','index_manifest','aggregation_manifest'):
            outputs[name+'.json']=bodies[name]
        return outputs
    except Exception as exc:return {'receipt.json':rawjson(failure(exc,'metadata'))}


@app.function(cpu=2,memory=32768,gpu='L4',timeout=6600,retries=0,secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def embeddings(pins:dict,metadata_receipt:bytes,cohort_body:bytes):
    spec=identity(pins);events=[];progress=None;result={};outputs={}
    def observe(event):
        # Weight progress is recorded at 256MiB boundaries, not every chunk.
        if event.get('stage')=='checkpoint_progress':
            received=event.get('weight_bytes_received',0)
            if received and received%(256*1024*1024)!=0:return
        events.append(event);print(json.dumps(event),flush=True)
    try:
        import tempfile
        import rasterio
        import torch
        import numpy as np
        import pandas as pd
        import yaml
        from src.datasets.clay_screening_io import download_all
        from src.models.clay_acceptance_process import Progress,download_once,load_encoder
        from src.models.clay_screening_features import verify_c2a_files,extract,pack_embeddings
        from src.models.clay_environment import deny_outbound_requests
        sources=json.loads(metadata_receipt)['sources']
        cohort=pd.read_parquet(io.BytesIO(cohort_body))
        directory=Path(tempfile.mkdtemp(prefix='clay-screen-'))
        paths,transfers=download_all(sources,directory,observe)
        result['source_transfers']=transfers
        c2a=json.loads(Path('/opt/vizag-a1-scope/c2a.json').read_bytes())
        result['c2a_parity']=verify_c2a_files(paths,sources,c2a,None)
        observe(dict(stage='all_sources_verified',bytes=sum(r['bytes'] for r in transfers)))
        progress=Progress(observe);checkpoint=directory/'clay.ckpt'
        download_once(checkpoint,progress,observe)
        from src.models.clay_acceptance import configure_determinism
        configure_determinism(torch,'cuda')
        encoder,inventory=load_encoder(checkpoint,Path('/opt/vizag-a1-executor/schema').read_bytes(),Path('/opt/vizag-a1-executor/reviewed').read_bytes(),torch)
        receipt=json.loads(Path('/opt/vizag-screen/golden_receipt').read_bytes())
        with np.load('/opt/vizag-screen/golden_vectors',allow_pickle=False) as data:
            golden=dict(cells=receipt['cells'],indices=data['cell_indices'].copy(),vectors=data['cell_vectors'].copy())
        boundary=json.loads(Path('/opt/vizag-a1-executor/boundary').read_bytes())
        masks=yaml.safe_load(Path('configs/preprocessing.yaml').read_bytes())['mask']
        with deny_outbound_requests() as attempts:
            years,qc,reports=extract(paths,sources,cohort,boundary,encoder,torch,masks,golden=golden,observe=observe,batch_size=64)
        if attempts:raise PermissionError('Unexpected inference outbound access')
        outputs=pack_embeddings(years)
        outputs['patch_qc.csv']=pd.DataFrame(qc).to_csv(index=False).encode()
        result.update(status='passed',reports=reports,checkpoint_inventory=inventory,
            golden_max_absolute_difference=years[2020]['golden_max_absolute_difference'],
            model_fits=0,b2_writes=0,benchmark_archive_read=False,code_hashes=pins)
    except Exception as exc:result.update(failure(exc,'embeddings'))
    if progress is not None:result['checkpoint_progress']=dict(progress)
    result['events']=events
    result['artifacts']={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in outputs.items()}
    outputs['receipt.json']=rawjson(result)
    if sum(map(len,outputs.values()))>spec['limits']['local_output_bytes']:raise ValueError('Output limit exceeded')
    return outputs


@app.function(cpu=4,memory=16384,timeout=3000,retries=0)
def fit(pins:dict,cohort_body:bytes,vector_bodies:dict):
    spec=identity(pins)
    try:
        import numpy as np
        import pandas as pd
        import joblib
        from src.models.clay_screening_eval import evaluate
        from src.models.clay_environment import deny_outbound_requests
        data={y:dict(np.load(io.BytesIO(body),allow_pickle=False)) for y,body in vector_bodies.items()}
        with deny_outbound_requests() as attempts:
            result,predictions,models=evaluate(pd.read_parquet(io.BytesIO(cohort_body)),data,spec,
                observe=lambda e:print(json.dumps(e),flush=True))
        if attempts:raise PermissionError('Unexpected fit outbound access')
        result.update(code_hashes=pins,b2_requests=0,checkpoint_requests=0)
        stream=io.BytesIO();joblib.dump(models,stream,compress=3)
        return {'receipt.json':rawjson(result),'development_predictions.csv':predictions.to_csv(index=False).encode(),
                'models.joblib':stream.getvalue()}
    except Exception as exc:return {'receipt.json':rawjson(failure(exc,'fit'))}


def controls_local():
    import yaml
    data=yaml.safe_load((ROOT/'configs/dataset_assembly.yaml').read_bytes())['sources']
    controls={k:data[k] for k in ('features','labels','feature_manifest')}
    audit=json.loads((ROOT/REFS['audit'][0]).read_bytes())['audit']['checked_identities']
    for name,suffix in [('scene_manifest','scene_extraction_manifest.jsonl'),('index_manifest','indices_manifest.contract-3.6.0.jsonl')]:
        row=next(r for r in audit if r['key'].endswith('/'+suffix))
        controls[name]={k:row[k] for k in ('key','bytes','sha256','version_id')}
    controls['aggregation_manifest']=dict(key='vizag-geoai/v2/manifests/feature_aggregation_manifest.contract-4.2.0.json',bytes=2004,
       sha256='245afeb6c3abd25de3af4c216738e3e38606ed1aa47d4ffd2c62a4bf34693b25',
       version_id='4_z2250dbc1f968e033a7050713_f114bba10820cb232_d20261111_m152850_c005_v0501022_t0001_u01794410930347')
    return controls


@app.local_entrypoint()
def main(action:str='tests',approved:bool=False,attempt:int=1):
    from src.utils.durable_review import submit_once
    if action not in ('tests','gpu','metadata','embeddings','fit'):raise ValueError('Unknown stage')
    if action in ('metadata','embeddings','fit') and not approved:raise PermissionError('Delegated live authority required')
    pins={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    target=OUTPUT/(action+'-attempt-'+str(attempt));job=OUTPUT/(action+'-attempt-'+str(attempt)+'-job.json')
    if target.exists():raise FileExistsError('Occupied stage output; no overwrite')
    def passed(stage):
        paths=sorted(OUTPUT.glob(stage+'-attempt-*/receipt.json'))
        candidates=[p for p in paths if json.loads(p.read_bytes()).get('status')=='passed']
        if not candidates:raise PermissionError('Required passing stage missing: '+stage)
        p=candidates[-1]
        if json.loads(p.read_bytes())['code_hashes']!=pins:raise ValueError('Passing gate belongs to different implementation')
        return p.parent
    if not job.exists():
        if action=='embeddings':
            raise PermissionError('Legacy A1 reference has an import-time precision mismatch. Preserve this screen; use clay_corrected_screen_job.py only after the corrected-reference diagnosis passes.')
        if action=='tests':spawn=lambda:tests.spawn(pins)
        elif action=='gpu':passed('tests');spawn=lambda:gpu.spawn(pins)
        elif action=='metadata':passed('gpu');spawn=lambda:metadata.spawn(pins,controls_local())
        elif action=='embeddings':
            directory=passed('metadata');spawn=lambda:embeddings.spawn(pins,(directory/'receipt.json').read_bytes(),(directory/'cohort.parquet').read_bytes())
        else:
            m=passed('metadata');e=passed('embeddings')
            spawn=lambda:fit.spawn(pins,(m/'cohort.parquet').read_bytes(),{y:(e/(str(y)+'.npz')).read_bytes() for y in (2018,2020)})
        record=submit_once(job,spawn,dict(profile='sankar132095',environment='main',stage=action,code_hashes=pins))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    outputs=modal.FunctionCall.from_id(record['function_call_id']).get()
    if sum(map(len,outputs.values()))>268435456:raise ValueError('Transport output cap')
    target.mkdir(parents=True,exist_ok=False)
    for name,body in outputs.items():
        if Path(name).name!=name:raise ValueError('Unsafe output path')
        with (target/name).open('xb') as stream:stream.write(body)
    result=json.loads(outputs['receipt.json'])
    print(json.dumps({k:v for k,v in result.items() if k in ('status','stage','error_type','frames','conclusion','metrics','coverage','reports')}),flush=True)
    if result['status'] not in ('passed','controlled_clay_screen_complete'):raise RuntimeError('Stage failed; preserved receipt, no automatic retry')
