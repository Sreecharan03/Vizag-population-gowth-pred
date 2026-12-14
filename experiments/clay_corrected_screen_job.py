"""Versioned corrected-reference screen. Never replace the legacy screen evidence.

Requires completed real-pilot precision diagnosis before this module can build.
Same frozen scientific design; effective numerical policy is now explicitly guarded.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag'); sys.path.insert(0, '/opt/clay-source')
ROOT = Path(__file__).resolve().parent
BASE = 'results/scientific_design_review/'
OUTPUT = ROOT / (BASE+'clay-screen-1.0.1')
PILOT = BASE+'clay-batch-parity-1.0.0/real-pilot-attempt-1/'
FILES = ('src/models/clay_precision.py', 'src/models/clay_batch_parity.py',
         'src/models/clay_screening_features.py', 'src/models/clay_screening_eval.py',
         'src/datasets/clay_screening_io.py', 'tests/unit/test_clay_precision.py',
         'tests/unit/test_clay_batch_parity.py', 'tests/unit/test_clay_screening.py',
         'configs/clay_screening.json', 'clay_corrected_screen_job.py')
ASSETS = dict(reference=PILOT+'receipt.json', inputs=PILOT+'engineering_inputs.npz',
              vectors=PILOT+'corrected_highest_reference.npz',
              metadata=BASE+'clay-screen-1.0.0/metadata-attempt-1/receipt.json',
              cohort=BASE+'clay-screen-1.0.0/metadata-attempt-1/cohort.parquet')
image = modal.Image.from_id('im-bIzofzJB5k7VyljaQk3cDm')
for name in FILES: image = image.add_local_file(name, '/root/vizag/'+name, copy=True)
for name, path in ASSETS.items(): image = image.add_local_file(path, '/opt/vizag-corrected/'+name, copy=True)
app = modal.App('vizag-clay-corrected-controlled-screen', image=image)


def rawjson(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def identity(pins, asset_pins):
    import platform
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python3.12 required')
    for path, digest in pins.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest: raise ValueError('Implementation drift')
    bodies = {n:Path('/opt/vizag-corrected', n).read_bytes() for n in ASSETS}
    for name, body in bodies.items():
        if hashlib.sha256(body).hexdigest() != asset_pins[name]: raise ValueError('Pinned evidence drift')
    if asset_pins['metadata'] != '8683cc27e324a3fb7535bb769d7cdd11b99ba26ac98e7fb944c8114ec736e429' or asset_pins['cohort'] != 'bc0caff927bd4591c8c17d716da1cd779625ef8ac03331bde4cd7cca103784f4':
        raise ValueError('Original frozen metadata/cohort changed')
    reference = json.loads(bodies['reference']); metadata = json.loads(bodies['metadata'])
    if reference.get('status') != 'diagnostic_complete' or reference.get('reference_contract') != 'clay-highest-reference-1.0.0':
        raise PermissionError('Completed corrected-reference diagnosis required')
    for name in ('src/models/clay_precision.py', 'src/models/clay_batch_parity.py'):
        if reference['code_hashes'][name] != pins[name]:raise PermissionError('Diagnosis and production numerical helpers differ')
    if not reference['legacy_reference_comparison']['passed'] or not all(r['passed'] for r in reference['legacy_season_comparisons'].values()):
        raise PermissionError('Historical reproduction did not pass')
    if not reference['corrected_repeat_bitwise_equal'] or reference['invalid_pixel_invariance']['maximum_absolute_difference'] != 0:
        raise PermissionError('Exact repeat/invariance required')
    for name, artifact in [('inputs','engineering_inputs.npz'), ('vectors','corrected_highest_reference.npz')]:
        if reference['artifacts'][artifact] != dict(bytes=len(bodies[name]), sha256=asset_pins[name]):
            raise ValueError('Corrected artifact not bound to diagnosis')
    if metadata['status'] != 'passed': raise PermissionError('Original metadata gate missing')
    for name in ('src/datasets/clay_screening_io.py', 'src/models/clay_screening_eval.py', 'configs/clay_screening.json'):
        if pins[name] != metadata['code_hashes'][name]: raise PermissionError('Frozen design/evaluation/transport changed')
    return json.loads(Path('configs/clay_screening.json').read_bytes()), bodies, reference, metadata


def failure(exc, stage):
    import traceback
    return dict(status='failed', stage=stage, error_type=type(exc).__name__,
        message_sha256=hashlib.sha256(str(exc).encode()).hexdigest(),
        frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name) for f in traceback.extract_tb(exc.__traceback__)],
        b2_writes=0, benchmark_archive_scored=False)


@app.function(cpu=2, memory=8192, timeout=900, retries=0)
def tests(pins:dict, asset_pins:dict):
    identity(pins, asset_pins)
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    class Outcomes:
        def __init__(self): self.rows=[]
        def pytest_runtest_logreport(self, report):
            if report.when=='call' or report.failed or report.skipped:
                self.rows.append(dict(nodeid=report.nodeid,phase=report.when,outcome=report.outcome))
    outcomes=Outcomes()
    with deny_outbound_requests() as attempts:
        code=int(pytest.main(['-q','-rfEs','-p','no:cacheprovider',
            *['tests/unit/'+n+'.py' for n in ('test_clay_precision','test_clay_batch_parity','test_clay_screening',
              'test_clay_adapter','test_clay_acceptance','test_clay_decoder_probe','test_clay_checkpoint',
              'test_clay_checkpoint_torch','test_preprocessing_scl_mask','test_transport_diagnostics','test_context_geometry')]],plugins=[outcomes]))
    passed=not code and outcomes.rows and all(r['outcome']=='passed' for r in outcomes.rows) and not attempts
    return {'receipt.json':rawjson(dict(status='passed' if passed else 'failed',pytest_exit_code=code,
        tests=outcomes.rows,outbound_attempts=len(attempts),b2_requests=0,model_fits=0,code_hashes=pins,asset_hashes=asset_pins))}


@app.function(cpu=2,memory=32768,gpu='L4',timeout=6600,retries=0,
    secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def embeddings(pins:dict, asset_pins:dict):
    spec,bodies,reference,metadata=identity(pins,asset_pins)
    result=dict(code_hashes=pins,asset_hashes=asset_pins,reference_contract=reference['reference_contract'],model_fits=0,b2_writes=0)
    outputs={};events=[];progress=None
    def observe(event):
        if event.get('stage')=='checkpoint_progress' and event.get('weight_bytes_received',0)%(256*1024*1024):return
        events.append(event);print(json.dumps(event),flush=True)
    try:
        import tempfile
        import rasterio
        import numpy as np
        import pandas as pd
        import torch
        import yaml
        from src.models.clay_acceptance_process import Progress,download_once,load_encoder
        from src.models.clay_precision import enforce_after_load,encode_strict,state
        from src.models.clay_batch_parity import chunks,compare,seasonal,select_batch
        from src.models.clay_environment import deny_outbound_requests
        from src.models.clay_screening_features import extract,verify_c2a_files,pack_embeddings
        from src.datasets.clay_screening_io import download_all
        size=select_batch(reference['reports'])
        if size!=reference['selected_batch_size'] or size>spec['limits']['batch_size']:raise ValueError('Unapproved engineering batch size')
        sources=metadata['sources']
        if len(sources)!=32 or sum(s['bytes'] for s in sources)!=5939793514:raise ValueError('Original full-source scope changed')
        directory=Path(tempfile.mkdtemp(prefix='clay-corrected-'))
        result['gate']='checkpoint';progress=Progress(observe)
        download_once(directory/'clay.ckpt',progress,observe)
        encoder,inventory=load_encoder(directory/'clay.ckpt',Path('/opt/vizag-a1-executor/schema').read_bytes(),Path('/opt/vizag-a1-executor/reviewed').read_bytes(),torch)
        result['effective_precision']=enforce_after_load(torch)
        result['checkpoint_inventory']=inventory
        with np.load(io.BytesIO(bodies['inputs']),allow_pickle=False) as archive: inputs=dict(archive)
        with np.load(io.BytesIO(bodies['vectors']),allow_pickle=False) as archive: vectors=dict(archive)
        result['gate']='pretransfer_corrected_pilot_parity'
        with deny_outbound_requests() as attempts:
            measured=chunks(inputs['pixels'],inputs['valid'],encoder,torch,size,encode_function=encode_strict)
        result['pretransfer_date_parity']=compare(measured,vectors['date_vectors'])
        means=seasonal(measured,inputs['cell_indices'],len(reference['cells']))
        result['pretransfer_season_parity']={str(int(ci)):compare(means[int(ci)],vectors['cell_vectors'][j]) for j,ci in enumerate(vectors['cell_indices'])}
        if attempts or not result['pretransfer_date_parity']['passed'] or not all(r['passed'] for r in result['pretransfer_season_parity'].values()):
            raise ValueError('Corrected engineering parity failed BEFORE full B2 acquisition')
        observe(dict(stage='pretransfer_corrected_pilot_parity_passed',batch_size=size))
        result['gate']='full_pinned_source_acquisition'
        paths,transfers=download_all(sources,directory,observe);result['source_transfers']=transfers
        result['c2a_parity']=verify_c2a_files(paths,sources,json.loads(Path('/opt/vizag-a1-scope/c2a.json').read_bytes()),None)
        cohort=pd.read_parquet(io.BytesIO(bodies['cohort']))
        golden=dict(cells=reference['cells'],indices=vectors['cell_indices'],vectors=vectors['cell_vectors'])
        boundary=json.loads(Path('/opt/vizag-a1-executor/boundary').read_bytes())
        masks=yaml.safe_load(Path('configs/preprocessing.yaml').read_bytes())['mask']
        result['gate']='full_extraction'
        with deny_outbound_requests() as attempts:
            years,qc,reports=extract(paths,sources,cohort,boundary,encoder,torch,masks,golden=golden,observe=observe,batch_size=size)
        if attempts:raise PermissionError('Unexpected inference outbound access')
        outputs=pack_embeddings(years);outputs['patch_qc.csv']=pd.DataFrame(qc).to_csv(index=False).encode()
        result.update(status='passed',gate='completed',reports=reports,batch_size=size,effective_final_precision=state(torch),
            golden_max_absolute_difference=years[2020]['golden_max_absolute_difference'],accuracy_improvement_established=False)
    except Exception as exc:result.update(failure(exc,result.get('gate','embeddings')))
    if progress is not None:result['checkpoint_progress']=dict(progress)
    result['events']=events
    result['artifacts']={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in outputs.items()}
    outputs['receipt.json']=rawjson(result)
    if sum(map(len,outputs.values()))>spec['limits']['local_output_bytes']:raise ValueError('Output cap exceeded')
    return outputs


@app.function(cpu=4,memory=16384,timeout=3000,retries=0)
def fit(pins:dict,asset_pins:dict,vector_bodies:dict):
    spec,bodies,reference,metadata=identity(pins,asset_pins)
    try:
        import numpy as np
        import pandas as pd
        import joblib
        from src.models.clay_screening_eval import evaluate
        from src.models.clay_environment import deny_outbound_requests
        data={y:dict(np.load(io.BytesIO(body),allow_pickle=False)) for y,body in vector_bodies.items()}
        with deny_outbound_requests() as attempts:
            result,predictions,models=evaluate(pd.read_parquet(io.BytesIO(bodies['cohort'])),data,spec,observe=lambda e:print(json.dumps(e),flush=True))
        if attempts:raise PermissionError('Unexpected fitting network access')
        result.update(code_hashes=pins,asset_hashes=asset_pins,b2_requests=0,checkpoint_requests=0,reference_contract=reference['reference_contract'])
        stream=io.BytesIO();joblib.dump(models,stream,compress=3)
        return {'receipt.json':rawjson(result),'development_predictions.csv':predictions.to_csv(index=False).encode(),'models.joblib':stream.getvalue()}
    except Exception as exc:return {'receipt.json':rawjson(failure(exc,'fit'))}


@app.local_entrypoint()
def main(action:str='tests',approved:bool=False):
    from src.utils.durable_review import submit_once
    if action not in ('tests','embeddings','fit'):raise ValueError('Unknown stage')
    if action!='tests' and not approved:raise PermissionError('Explicit execution authority required')
    pins={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    asset_pins={n:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for n,p in ASSETS.items()}
    target=OUTPUT/(action+'-attempt-1');job=OUTPUT/(action+'-attempt-1-job.json')
    if target.exists():raise FileExistsError('Occupied stage; preserve existing evidence')
    def passed(stage):
        directory=OUTPUT/(stage+'-attempt-1');receipt=json.loads((directory/'receipt.json').read_bytes())
        if receipt['status']!='passed' or receipt['code_hashes']!=pins or receipt['asset_hashes']!=asset_pins:
            raise PermissionError('Same-code/evidence passing gate required: '+stage)
        return directory,receipt
    if not job.exists():
        if action=='tests':spawn=lambda:tests.spawn(pins,asset_pins)
        elif action=='embeddings':passed('tests');spawn=lambda:embeddings.spawn(pins,asset_pins)
        else:
            passed('tests');directory,receipt=passed('embeddings')
            bodies={y:(directory/(str(y)+'.npz')).read_bytes() for y in (2018,2020)}
            for year,body in bodies.items():
                if receipt['artifacts'][str(year)+'.npz']!=dict(bytes=len(body),sha256=hashlib.sha256(body).hexdigest()):raise ValueError('Embedding artifact drift')
            spawn=lambda:fit.spawn(pins,asset_pins,bodies)
        record=submit_once(job,spawn,dict(profile='sankar132095',environment='main',stage=action,code_hashes=pins,asset_hashes=asset_pins))
    else:record=json.loads(job.read_bytes())
    if record['code_hashes']!=pins or record['asset_hashes']!=asset_pins:raise ValueError('Existing reservation belongs to different source/evidence')
    print(json.dumps(record),flush=True)
    outputs=modal.FunctionCall.from_id(record['function_call_id']).get()
    if sum(map(len,outputs.values()))>268435456:raise ValueError('Transport cap exceeded')
    target.mkdir(parents=True,exist_ok=False)
    for name,body in outputs.items():
        if Path(name).name!=name:raise ValueError('Unsafe output name')
        with (target/name).open('xb') as stream:stream.write(body)
    result=json.loads(outputs['receipt.json'])
    print(json.dumps({k:v for k,v in result.items() if k in ('status','gate','stage','error_type','frames','conclusion','metrics','coverage')}),flush=True)
    if result['status'] not in ('passed','controlled_clay_screen_complete'):raise RuntimeError('Stage failed; evidence retained, no retry')
