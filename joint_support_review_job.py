"""Offline Modal recheck of saved joint masks and support statistics. No new IO."""
import hashlib
import json
from pathlib import Path
import modal
ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
image = modal.Image.from_id('im-0HKeyu8VKFQxGQdRwkRQ2K')
app = modal.App('vizag-offline-joint-support-review',image=image)


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def review(bodies:dict,pins:dict):
    import platform
    import sys
    sys.path.insert(0,'/root/vizag')
    import numpy as np
    from src.models.clay_environment import deny_outbound_requests
    from src.datasets.joint_support_inputs import load
    from src.datasets.joint_support_executor import numeric_masks,SUCCESS
    from src.labels.sentinel_joint_support import compare_support
    from src.labels.dw_pixel_canary import boundary_mask,decode_npy
    from src.labels.dw_pixel_expansion import case_grid
    from src.labels.dw_pixel_diagnosis import EPOCHS
    from src.datasets.joint_support_resume import load_resume,SCENE,RECEIPT_PIN
    if platform.python_version_tuple()[:2] != ('3','12'): raise ValueError('Python3.12 required')
    with deny_outbound_requests() as outbound:
        if set(bodies) != {'receipt.json','summary.json','source-lock.json','sentinel_support_masks.npz'}:
            raise ValueError('Saved audit file set mismatch')
        if sum(map(len,bodies.values())) > 8388608: raise ValueError('Saved audit size exceeds approval')
        if {n:hashlib.sha256(b).hexdigest() for n,b in bodies.items()} != pins:
            raise ValueError('Saved audit hash mismatch')
        receipt = json.loads(bodies['receipt.json']); summary = json.loads(bodies['summary.json'])
        lock = json.loads(bodies['source-lock.json'])
        if (receipt['status'] != SUCCESS or receipt['child_process']['return_code'] != 0
                or receipt['child_process']['timed_out'] or receipt['transport_failed']
                or receipt['unexpected_request'] is not None or not receipt['transfer_accounting_final']
                or receipt['labels_changed'] or receipt['model_fits'] or receipt['b2_writes']):
            raise ValueError('Audit completion/security gate failed')
        for name,body in bodies.items():
            if name != 'receipt.json' and receipt['artifacts'][name] != dict(bytes=len(body),sha256=pins[name]):
                raise ValueError('Audit artifact receipt binding failed')
        scope,data,boundary,dw = load()
        if lock['scope'] != scope: raise ValueError('Saved scope differs from approved pinned inputs')
        seed = load_resume(scope,data)
        if (receipt.get('resumed_from_checkpoint') != RECEIPT_PIN or receipt.get('reused_scene_pairs') != 23
                or receipt.get('reused_mask_records') != 276 or receipt.get('first_transport_error') is not None):
            raise ValueError('Final-pair reuse provenance mismatch')
        from src.datasets.joint_support_retry import verify_successful_ranges
        accounting = verify_successful_ranges(receipt['range_receipts'],scope['sources'])
        if (any(accounting[k] != receipt[k] for k in ('reserved_bytes','completed_bytes','range_get_attempts'))
                or receipt['head_attempts'] != 2 or receipt.get('http503_retry_exception') is not True):
            raise ValueError('Approved retry accounting mismatch')
        total = accounting['completed_bytes']
        arrays = numeric_masks(bodies['sentinel_support_masks.npz'])
        for name in arrays:
            if (not np.array_equal(arrays[name][:,:2],seed['arrays'][name][:,:2])
                    or not np.array_equal(arrays[name][:,2,:7],seed['arrays'][name][:,2,:7])):
                raise ValueError('Completed-scene masks changed during resume')
        if lock['records'][:276] != seed['records']: raise ValueError('Reused record identities changed')
        expected_dates = {str(y):sorted({s['scene_id'] for s in scope['sources'] if s['epoch'] == y},
            key=lambda scene:scene.split('_')[2]) for y in EPOCHS}
        if lock['dates'] != expected_dates: raise ValueError('Completed dates not the bound eight per year')
        for ci,row in enumerate(lock['records'][276:]):
            if (row['grid_id'] != data['plan.json']['selection']['selected'][ci]['grid_id']
                    or row['scene_id'] != SCENE or row['epoch'] != 2024 or row['date_index'] != 7
                    or row['array_index'] != [ci,2,7]):
                raise ValueError('Final twelve mask records misbound')
        if len(lock['records']) != 288: raise ValueError('Mask record count mismatch')
        for record in lock['records']:
            index = tuple(record['array_index'])
            if (int(arrays['valid'][index].sum()) != record['valid_pixels']
                    or int(arrays['finite'][index].sum()) != record['finite_pixels']):
                raise ValueError('Saved mask/statistics mismatch')
        cases = data['plan.json']['selection']['selected']; reports = []
        transition_counts = {'2020-2022':dict(scorable=0,differing=0),'2022-2024':dict(scorable=0,differing=0)}
        full_counts = {2020:33,2022:32,2024:29}
        for ci,case in enumerate(cases):
            grid = case['grid_id']; aoi = boundary_mask(boundary,case_grid(case))
            cubes = {y:decode_npy(dw[(grid,y)],full_counts[y]) for y in EPOCHS}
            computed = compare_support(cubes,{y:arrays['valid'][ci,yi] for yi,y in enumerate(EPOCHS)},aoi,full_counts)
            if dict(grid_id=grid,group=case['group'],**computed) != summary['cases'][ci]:
                raise ValueError('Recomputed support curves differ from saved summary')
            primary = computed['support_curve'][3]
            row = dict(grid_id=grid,group=case['group'],primary=primary,
                scorable=primary['common_all_epochs_pixels'] > 0,
                support_counts_by_year={y:np.bincount(arrays['valid'][ci,yi].sum(axis=0)[aoi].astype('int16'),minlength=9).tolist()
                    for yi,y in enumerate(EPOCHS)})
            for transition in primary['transitions']:
                key = f"{transition['start_epoch']}-{transition['end_epoch']}"
                if primary['common_all_epochs_pixels']:
                    transition_counts[key]['scorable'] += 1
                    transition_counts[key]['differing'] += int(transition['full_growth_at_10pp'] != transition['selected_growth_at_10pp'])
            if case['group'] == 'drop_rebound':
                row['drop_rebound_persists_in_both'] = (all(primary['transitions'][0][s+'_fraction_change'] < 0
                    and primary['transitions'][1][s+'_fraction_change'] > 0 for s in ('full','selected')) if row['scorable'] else None)
            reports.append(row)
    result = dict(status='offline_joint_support_review_complete',python=platform.python_version(),outbound_attempts=len(outbound),
        input_pins=pins,range_gets=accounting['range_get_attempts'],head_attempts=2,pixel_source_bytes=total,
        retry_accounting=accounting,
        reused_scene_pairs=23,all_reused_masks_unchanged=True,
        all_288_masks_checked=True,all_twelve_support_curves_recomputed=True,primary_minimum_dates=4,
        case_count=12,cases=reports,transition_counts=transition_counts,additional_b2_requests=0,
        labels_changed=False,model_fits=0,training_authorized=False,
        daily_dw_sentinel_joint_masks_established=False,independent_truth_validated=False,
        label_dip_cause_established=False,predictive_improvement_established=False)
    encoded = json.dumps(result,sort_keys=True,allow_nan=False).encode()
    if len(encoded) > 524288 or sum(map(len,bodies.values()))+len(encoded) > 8388608:
        raise ValueError('Combined audit and review output cap exceeded')
    return result


@app.local_entrypoint()
def main(action:str='review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT; target = parent/'joint-support-review-attempt-1.json'
    job = parent/'joint-support-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing joint review; no overwrite')
    if action == 'review':
        bodies = {n:(parent/'joint-support-retry-attempt-1'/n).read_bytes()
            for n in ('receipt.json','summary.json','source-lock.json','sentinel_support_masks.npz')}
        pins = {n:hashlib.sha256(b).hexdigest() for n,b in bodies.items()}
        record = submit_once(job,lambda:review.spawn(bodies,pins),dict(image_id=image.object_id,input_pins=pins,
            runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline review only')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),524288)
    print(json.dumps(result),flush=True)
