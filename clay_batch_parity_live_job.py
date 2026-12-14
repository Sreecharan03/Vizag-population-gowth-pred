"""One bounded real-pilot batch diagnostic. No full-cohort rerun, fitting or B2 writes."""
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
FILES=('src/models/clay_precision.py','src/models/clay_batch_parity.py','clay_batch_parity_live_job.py')
image=modal.Image.from_id('im-nNl2cmVVmSYtDbgzLZ6vFv')
for name in FILES:image=image.add_local_file(name,'/root/vizag/'+name,copy=True)
image=image.add_local_file('results/scientific_design_review/clay-acceptance-1.0.0/acceptance-attempt-1/patch_qc.json','/opt/vizag-parity/golden_qc.json',copy=True)
app=modal.App('vizag-clay-real-pilot-batch-diagnosis',image=image)


@app.function(cpu=2,memory=32768,gpu='L4',timeout=2400,retries=0,
 secrets=[modal.Secret.from_name('vizag-b2',environment_name='main',required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])])
def diagnose(pins:dict):
    import time
    import traceback
    import tempfile
    import rasterio
    import numpy as np
    import torch
    import yaml
    from src.models.clay_batch_parity import compare,chunks,seasonal,select_batch,CANDIDATES
    from src.models.clay_acceptance_process import download_once,Progress,load_encoder
    from src.models.clay_acceptance import configure_determinism,perturb_invalid
    from src.models.clay_acceptance_scope import build_scope,scope_sha256,AcceptanceStore,check_c2a_parity
    from src.models.clay_acceptance_executor import read_source,source_aoi
    from src.models.clay_adapter import prepare_patch,BANDS
    from src.models.clay_screening_features import aoi_patch
    from src.models.context_geometry import boundary_geometries
    from src.models.clay_environment import deny_outbound_requests
    from src.models.clay_precision import state,enforce_after_load,encode_strict
    from src.datasets.clay_screening_io import new_client
    started=time.monotonic();outputs={};events=[];store=None;client=None;progress=None
    result=dict(status='failed',gate='identity',b2_writes=0,model_fits=0,code_hashes=pins)
    def observe(event):
        if event.get('stage')=='checkpoint_progress' and event.get('weight_bytes_received',0)%(256*1024*1024):return
        events.append(event);print(json.dumps(event),flush=True)
    try:
        os.chdir('/root/vizag')
        for n,p in pins.items():
            if hashlib.sha256(Path(n).read_bytes()).hexdigest()!=p:raise ValueError('Diagnostic implementation drift')
        data={n:json.loads((Path('/opt/vizag-a1-scope')/(n+'.json')).read_bytes()) for n in ('lock','plans','review','prior','c2a')}
        scope=build_scope(data['lock'],data['plans'],data['review'],data['prior'])
        scope_sha=scope_sha256(scope)
        if scope_sha!='b23caec42d6a71aff066e98721774fb64ba82ad6802e4977c440190c0611b026':raise ValueError('Original pilot scope changed')
        golden_body=Path('/opt/vizag-screen/golden_receipt').read_bytes()
        vector_body=Path('/opt/vizag-screen/golden_vectors').read_bytes()
        if hashlib.sha256(golden_body).hexdigest()!='d5d0500f9c783433d659e961c6a54c87e7d0ee4bfd5517fce4531eb283b8e9be' or hashlib.sha256(vector_body).hexdigest()!='10a0dad8cce57e734d20da8d91c027a5a96af23d8dd1d2b113e6e581b3dc7276':raise ValueError('Historical reference identity mismatch')
        golden=json.loads(golden_body)
        old=dict(np.load('/opt/vizag-screen/golden_vectors',allow_pickle=False))
        expected={(golden['cells'][int(ci)],golden['scenes'][int(di)]):v
                  for ci,di,v in zip(old['date_cell_indices'],old['date_scene_indices'],old['date_vectors'])}
        qc_body=Path('/opt/vizag-parity/golden_qc.json').read_bytes()
        if hashlib.sha256(qc_body).hexdigest()!='06ac42a06a0d900eddec6f3a5e9521375c60d2a038096dc44488efa3363ccfa1':raise ValueError('Historical QC pin mismatch')
        records={(r['grid_id'],r['scene_id']):r for r in json.loads(qc_body)}
        if len(records)!=96:raise ValueError('Historical QC cardinality mismatch')
        geometries=boundary_geometries(json.loads(Path('/opt/vizag-a1-executor/boundary').read_bytes()))
        mask=yaml.safe_load(Path('configs/preprocessing.yaml').read_bytes())['mask']
        client=new_client();store=AcceptanceStore(client,scope,expected_scope_sha256=scope_sha)
        client.meta.events.register('before-parameter-build.s3',store.guard,unique_id='batch-parity')
        pixels=[];valids=[];reference=[];cell_indices=[];scene_indices=[];input_rows=[];perturbed_pixels=[]
        result['gate']='pinned_source_and_input_identity'
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_PAM_ENABLED=False,GDAL_HTTP_MAX_RETRY=0,VSI_CACHE=False):
            for di in range(8):
                r,s=scope['sources'][di*2:di*2+2]
                refl,rd=read_source(store,r);scl,sd=read_source(store,s)
                if di==0:result['c2a_parity']=check_c2a_parity(store.logs,rd+sd,data['c2a'])
                for ci,grid in enumerate(scope['cells']):
                    values,extent=refl[grid];classes,extent2=scl[grid]
                    aoi=source_aoi(r,grid,geometries);new_aoi=aoi_patch(grid,geometries)
                    if not np.array_equal(aoi,new_aoi) or not np.array_equal(extent,extent2):raise ValueError('AOI/extent implementation difference')
                    normalized,valid,qc=prepare_patch(values,classes[0],aoi,extent,bands=BANDS,mask_config=mask)
                    row=records[(grid,r['scene_id'])]
                    tensor_sha=hashlib.sha256(normalized.tobytes()).hexdigest();valid_sha=hashlib.sha256(valid.tobytes()).hexdigest()
                    if tensor_sha!=row['tensor_sha256'] or valid_sha!=row['valid_sha256'] or qc['accepted']!=row['qc']['accepted']:
                        raise ValueError('Exact pilot normalized input/mask/acceptance identity failed')
                    input_rows.append(dict(grid_id=grid,scene_id=r['scene_id'],accepted=qc['accepted'],tensor_sha256=tensor_sha,valid_sha256=valid_sha))
                    if qc['accepted']:
                        changed,touched=perturb_invalid(dict(reflectance=values,scl=classes[0],aoi=aoi,extent=extent),mask)
                        other,other_valid,_=prepare_patch(*(changed[k] for k in ('reflectance','scl','aoi','extent')),bands=BANDS,mask_config=mask)
                        if not np.array_equal(normalized,other) or not np.array_equal(valid,other_valid):raise ValueError('Raw invalid-value perturbation changes tensor/mask')
                        perturbed_pixels.append(other)
                        pixels.append(normalized);valids.append(valid);reference.append(expected[(grid,r['scene_id'])])
                        cell_indices.append(ci);scene_indices.append(golden['scenes'].index(r['scene_id']))
                observe(dict(stage='pilot_inputs_verified',scene=di,patches=len(input_rows)))
        store.check();client.close();client=None
        if len(pixels)!=79 or len(input_rows)!=96:raise ValueError('Original accepted pilot population drift')
        pixels=np.stack(pixels);valids=np.stack(valids);reference=np.stack(reference)
        stream=io.BytesIO();np.savez_compressed(stream,pixels=pixels,valid=valids,expected_vectors=reference,
            cell_indices=np.asarray(cell_indices,np.int16),scene_indices=np.asarray(scene_indices,np.int16))
        outputs['engineering_inputs.npz']=stream.getvalue()
        result['input_identity']=dict(all_96_normalized_hashes_match=True,all_96_mask_hashes_match=True,
            all_acceptance_decisions_match=True,old_new_aoi_equal=True,records=input_rows)
        configure_determinism(torch,'cuda');result['gate']='checkpoint_transfer'
        directory=Path(tempfile.mkdtemp(prefix='clay-parity-'));progress=Progress(observe)
        download_once(directory/'clay.ckpt',progress,observe)
        encoder,inventory=load_encoder(directory/'clay.ckpt',Path('/opt/vizag-a1-executor/schema').read_bytes(),
            Path('/opt/vizag-a1-executor/reviewed').read_bytes(),torch)
        result['checkpoint_inventory']=inventory
        result['effective_legacy_precision']=state(torch)
        if result['effective_legacy_precision']['matmul_precision']!='medium':raise ValueError('Legacy import-state reproduction failed')
        result['gate']='historical_reference_reproduction';reports=[];arrays={}
        with deny_outbound_requests() as attempts:
            legacy=chunks(pixels,valids,encoder,torch,1)
            result['legacy_reference_comparison']=compare(legacy,reference)
            legacy_means=seasonal(legacy,cell_indices,12)
            result['legacy_season_comparisons']={str(int(ci)):compare(legacy_means[int(ci)],old['cell_vectors'][j]) for j,ci in enumerate(old['cell_indices'])}
            if not result['legacy_reference_comparison']['passed'] or not all(r['passed'] for r in result['legacy_season_comparisons'].values()):
                raise ValueError('Historical effective-precision reproduction failed; stop before corrected reference')
            result['effective_corrected_precision']=enforce_after_load(torch)
            result['gate']='corrected_highest_reference'
            corrected=chunks(pixels,valids,encoder,torch,1,encode_function=encode_strict)
            repeat=chunks(pixels,valids,encoder,torch,1,encode_function=encode_strict)
            result['corrected_repeat_bitwise_equal']=bool(np.array_equal(corrected,repeat))
            changed=np.stack(perturbed_pixels)
            invariant=chunks(changed,valids,encoder,torch,1,encode_function=encode_strict)
            result['invalid_pixel_invariance']=compare(invariant,corrected)
            if not result['corrected_repeat_bitwise_equal'] or not result['invalid_pixel_invariance']['passed']:
                raise ValueError('Corrected determinism or invalid-pixel invariance gate failed')
            result['corrected_vs_legacy']=compare(corrected,reference)
            reference=corrected
            reference_seasons=seasonal(reference,cell_indices,12)
            arrays['legacy_single']=legacy;arrays['corrected_single']=corrected
            result['gate']='cross_batch_comparison'
            for size in CANDIDATES:
                begin=time.monotonic();values=chunks(pixels,valids,encoder,torch,size,encode_function=encode_strict)
                direct=compare(values,reference)
                means=seasonal(values,cell_indices,12)
                mean_checks={str(ci):compare(means[ci],v) for ci,v in reference_seasons.items()}
                order=np.random.default_rng(42).permutation(len(pixels))
                shuffled=chunks(pixels[order],valids[order],encoder,torch,size,encode_function=encode_strict)
                restored=np.empty_like(shuffled);restored[order]=shuffled
                perm=compare(restored,reference)
                shuffled_means=seasonal(restored,cell_indices,12)
                shuffled_pass=all(compare(shuffled_means[ci],v)['passed'] for ci,v in reference_seasons.items())
                row=dict(size=size,date_comparison=direct,season_comparisons=mean_checks,
                    permutation_comparison=perm,all_date_vectors_passed=direct['passed'],
                    all_season_means_passed=all(r['passed'] for r in mean_checks.values()),
                    permutation_passed=bool(perm['passed'] and shuffled_pass),elapsed_seconds=time.monotonic()-begin)
                reports.append(row);arrays['batch_'+str(size)]=values;arrays['permuted_'+str(size)]=restored
                observe(dict(stage='batch_candidate_measured',size=size,date_pass=direct['passed'],
                    max_absolute=direct['maximum_absolute_difference'],max_tolerance_ratio=direct['maximum_tolerance_ratio'],
                    season_pass=row['all_season_means_passed'],permutation_pass=row['permutation_passed']))
                if size==1 and not all((row['all_date_vectors_passed'],row['all_season_means_passed'],row['permutation_passed'])):
                    result['reports']=reports;raise ValueError('Canonical single-patch inference does not reproduce original pilot; no batch correction selected')
        if attempts:raise PermissionError('Unexpected inference network access')
        result.update(status='diagnostic_complete',gate='completed',reports=reports,selected_batch_size=select_batch(reports),
            device=torch.cuda.get_device_name(0),outbound_attempts=len(attempts))
        stream=io.BytesIO();np.savez_compressed(stream,**arrays);outputs['candidate_vectors.npz']=stream.getvalue()
        stream=io.BytesIO();np.savez_compressed(stream,date_vectors=corrected,
            date_cell_indices=np.asarray(cell_indices,np.int16),date_scene_indices=np.asarray(scene_indices,np.int16),
            cell_vectors=np.stack([reference_seasons[int(ci)] for ci in old['cell_indices']]),cell_indices=old['cell_indices'])
        outputs['corrected_highest_reference.npz']=stream.getvalue()
        result.update(reference_contract='clay-highest-reference-1.0.0',cells=golden['cells'],scenes=golden['scenes'],
            effective_final_precision=state(torch),accuracy_improvement_established=False)
    except Exception as exc:
        result.update(error_type=type(exc).__name__,message_sha256=hashlib.sha256(str(exc).encode()).hexdigest(),
            frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name) for f in traceback.extract_tb(exc.__traceback__)])
    finally:
        if client is not None:client.close()
        if store is not None:result['transport']=dict(completed_bytes=store.completed_bytes,reserved_bytes=store.reserved_bytes,
            gets=store.get_attempts,heads=store.head_attempts,first_error=store.first_error,unexpected_request=store.rejection)
        if progress is not None:result['checkpoint_progress']=dict(progress)
    result.update(events=events,elapsed_seconds=time.monotonic()-started)
    result['artifacts']={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in outputs.items()}
    outputs['receipt.json']=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    if sum(map(len,outputs.values()))>67108864:raise ValueError('Diagnostic output limit exceeded')
    return outputs


@app.local_entrypoint()
def main(approved:bool=False):
    if not approved:raise PermissionError('Explicit diagnostic authority required')
    from src.utils.durable_review import submit_once
    target=OUT/'real-pilot-attempt-1';job=OUT/'real-pilot-attempt-1-job.json'
    if target.exists():raise FileExistsError('Occupied real diagnostic; preserve it')
    pins={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    tests=json.loads((OUT/'tests-attempt-2/receipt.json').read_bytes())
    synthetic=json.loads((OUT/'synthetic-attempt-1/receipt.json').read_bytes())
    for result in (tests,synthetic):
        if result['code_hashes']['src/models/clay_batch_parity.py']!=pins['src/models/clay_batch_parity.py']:
            raise PermissionError('Matching diagnostic primitives required')
    if tests['status']!='passed' or synthetic['status']!='diagnostic_complete':raise PermissionError('Offline gates incomplete')
    if tests['code_hashes']['src/models/clay_precision.py']!=pins['src/models/clay_precision.py']:raise PermissionError('Precision guards must pass same-code tests')
    if not job.exists():record=submit_once(job,lambda:diagnose.spawn(pins),dict(profile='sankar132095',environment='main'))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    outputs=modal.FunctionCall.from_id(record['function_call_id']).get()
    target.mkdir(parents=True,exist_ok=False)
    for n,b in outputs.items():
        if Path(n).name!=n:raise ValueError('Unsafe diagnostic filename')
        with (target/n).open('xb') as stream:stream.write(b)
    result=json.loads(outputs['receipt.json'])
    print(json.dumps({k:v for k,v in result.items() if k in ('status','gate','selected_batch_size','transport','frames','error_type')}),flush=True)
    if result['status']!='diagnostic_complete':raise RuntimeError('Real-pilot diagnostic stopped; no automatic retry')
