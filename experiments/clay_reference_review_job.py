"""Offline independent review of corrected numeric artifacts; no fitting or IO to B2."""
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
    sys.path.insert(0,'/root/vizag')
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results/scientific_design_review/clay-batch-parity-1.0.0'
NAMES=('receipt.json','engineering_inputs.npz','corrected_highest_reference.npz','candidate_vectors.npz')
image=modal.Image.from_id('im-bIzofzJB5k7VyljaQk3cDm')
for name in NAMES:image=image.add_local_file(str(OUT/'real-pilot-attempt-1'/name),'/opt/vizag-numeric-review/'+name,copy=True)
app=modal.App('vizag-clay-corrected-reference-review',image=image)


@app.function(cpu=2,memory=8192,timeout=300,retries=0)
def review(pins:dict):
    import numpy as np
    from src.models.clay_environment import deny_outbound_requests
    from src.models.clay_batch_parity import compare,seasonal,select_batch
    with deny_outbound_requests() as attempts:
        bodies={n:Path('/opt/vizag-numeric-review',n).read_bytes() for n in NAMES}
        if any(hashlib.sha256(b).hexdigest()!=pins[n] for n,b in bodies.items()):raise ValueError('Numeric evidence drift')
        receipt=json.loads(bodies['receipt.json'])
        data={n:dict(np.load(io.BytesIO(bodies[n+'.npz']),allow_pickle=False)) for n in ('engineering_inputs','corrected_highest_reference','candidate_vectors')}
        inputs,corrected,candidates=(data[n] for n in ('engineering_inputs','corrected_highest_reference','candidate_vectors'))
        old=dict(np.load('/opt/vizag-screen/golden_vectors',allow_pickle=False))
        assert receipt['status']=='diagnostic_complete'
        assert corrected['date_vectors'].shape==(79,2048) and corrected['cell_vectors'].shape==(11,2048)
        assert np.array_equal(corrected['date_cell_indices'],inputs['cell_indices'])
        assert np.array_equal(corrected['date_scene_indices'],inputs['scene_indices'])
        assert np.array_equal(corrected['cell_indices'],old['cell_indices'])
        assert np.array_equal(candidates['legacy_single'],inputs['expected_vectors'])
        assert np.array_equal(candidates['corrected_single'],corrected['date_vectors'])
        means=seasonal(corrected['date_vectors'],corrected['date_cell_indices'],12)
        assert all(np.array_equal(means[int(ci)],corrected['cell_vectors'][j]) for j,ci in enumerate(corrected['cell_indices']))
        old_comparison=compare(corrected['cell_vectors'],old['cell_vectors'])
        batch_means=seasonal(candidates['batch_64'],inputs['cell_indices'],12)
        batch_vs_old=compare(np.stack([batch_means[int(ci)] for ci in old['cell_indices']]),old['cell_vectors'])
        assert not old_comparison['passed'] and not batch_vs_old['passed']
        assert select_batch(receipt['reports'])==64
        assert all(r['all_date_vectors_passed'] and r['all_season_means_passed'] and r['permutation_passed'] for r in receipt['reports'])
        assert receipt['corrected_repeat_bitwise_equal'] and receipt['invalid_pixel_invariance']['maximum_absolute_difference']==0
    if attempts:raise PermissionError('Offline review attempted network access')
    return dict(status='passed',corrected_seasons_vs_legacy=old_comparison,batch64_seasons_vs_legacy=batch_vs_old,
        date_rows=79,cell_rows=11,exact_mapping_and_means=True,selected_batch_size=64,
        outbound_attempts=0,b2_requests=0,checkpoint_requests=0,model_fits=0,evidence_hashes=pins)


@app.local_entrypoint()
def main():
    from src.utils.durable_review import submit_once
    destination=OUT/'corrected-reference-review-attempt-1.json'
    if destination.exists():raise FileExistsError('Occupied review; preserve evidence')
    pins={n:hashlib.sha256((OUT/'real-pilot-attempt-1'/n).read_bytes()).hexdigest() for n in NAMES}
    job=OUT/'corrected-reference-review-attempt-1-job.json'
    if not job.exists():record=submit_once(job,lambda:review.spawn(pins),dict(profile='sankar132095',environment='main'))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    result=modal.FunctionCall.from_id(record['function_call_id']).get()
    with destination.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,sort_keys=True)
    print(json.dumps(result),flush=True)
