"""Offline Modal audit of completed fixed-case expansion; no new data access."""
import hashlib
import json
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
image = modal.Image.from_id('im-7iUiZIPWOP30DnlufE2Toa')
app = modal.App('vizag-offline-dw-expansion-review',image=image)


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def review(receipt_body:bytes,summary_body:bytes,plan_body:bytes,pins:dict):
    import platform
    import sys
    sys.path.insert(0,'/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    if platform.python_version_tuple()[:2] != ('3','12'): raise ValueError('Python3.12 required')
    with deny_outbound_requests() as outbound:
        for name,body in (('receipt',receipt_body),('summary',summary_body),('plan',plan_body)):
            if len(body) > 2097152 or hashlib.sha256(body).hexdigest() != pins[name]:
                raise ValueError('Review input pin/cap mismatch')
        receipt,summary,plan = map(json.loads,(receipt_body,summary_body,plan_body))
        if (receipt['status'] != 'paired_dw_expansion_complete_scientific_gates_open'
                or receipt['steps_consumed'] != 72 or receipt['b2_reads'] != 0
                or receipt['model_fits'] != 0 or receipt['labels_changed'] is not False
                or receipt['metadata_agrees_with_canary'] is not True
                or receipt['metadata_stable_across_expansion'] is not True):
            raise ValueError('Incomplete expansion receipt')
        pin = receipt['artifacts']['summary.json']
        if pin != dict(bytes=len(summary_body),sha256=pins['summary']): raise ValueError('Summary receipt binding mismatch')
        log = receipt['transport_log']
        if any(r['status'] != 200 or r['response_bytes'] > r['maximum_response_bytes'] for r in log):
            raise ValueError('HTTP status/cap failed')
        counts = {kind:sum(r['kind'] == kind for r in log) for kind in ('value','thumbnail','pixels')}
        pixel_bytes = sum(r['response_bytes'] for r in log if r['kind'] == 'pixels')
        if counts != dict(value=6,thumbnail=33,pixels=33) or pixel_bytes > 1081344:
            raise ValueError('Request/byte scope mismatch')
        expected = plan['selection']['selected']; actual = summary['cases']
        if len(actual) != 12 or [c['grid_id'] for c in actual] != [c['grid_id'] for c in expected]:
            raise ValueError('Fixed case order/population mismatch')
        table = []; transitions = {'2020-2022':dict(scorable=0,differing=0),'2022-2024':dict(scorable=0,differing=0)}
        for source,case in zip(expected,actual):
            if (case['group'] != source['group'] or case['eligibility_aware_labels'] is not False
                    or any(source['endpoints'][str(y)]['aoi_pixel_count'] != case['aoi_pixels'] for y in (2020,2022,2024))):
                raise ValueError('Per-case stratum or AOI rasterization count mismatch')
            n = case['summary']['common_all_epochs_pixels']
            row = dict(grid_id=case['grid_id'],group=case['group'],aoi_pixels=case['aoi_pixels'],common_pixels=n,
                fractions=[dict(epoch=r['epoch'],full=r['full_built_fraction'],selected=r['selected_built_fraction'])
                    for r in case['summary']['rows'] if r['support'] == 'paired_all_epochs'],
                transitions=case['transitions'])
            for transition in case['transitions']:
                key = f"{transition['start_epoch']}-{transition['end_epoch']}"
                if transition['common_valid_pixels'] != n: raise ValueError('Transition support mismatch')
                for subset in ('full','selected'):
                    if n:
                        a,b = transition[subset+'_built_counts']
                        if not (type(a) is int and type(b) is int and 0 <= a <= n and 0 <= b <= n):
                            raise ValueError('Invalid built counts')
                        if transition[subset+'_growth_at_10pp'] != ((b-a)*10 >= n):
                            raise ValueError('Threshold arithmetic mismatch')
                        if abs(transition[subset+'_fraction_change']-(b-a)/n) > 1e-12:
                            raise ValueError('Fraction change mismatch')
                    elif transition[subset+'_growth_at_10pp'] is not None:
                        raise ValueError('Unsupported case assigned growth status')
                if n:
                    differs = transition['full_growth_at_10pp'] != transition['selected_growth_at_10pp']
                    if differs != transition['proxy_growth_status_differs']: raise ValueError('Disagreement flag mismatch')
                    transitions[key]['scorable'] += 1
                    transitions[key]['differing'] += int(differs)
            table.append(row)
    return dict(status='offline_expansion_review_complete',python=platform.python_version(),outbound_attempts=len(outbound),
        validation_checks=['input_hashes','receipt_summary_binding','all_http_200','request_caps','fixed_case_order',
            'all_twelve_aoi_counts_match_saved_plan','common_support','exact_integer_thresholds','unscorable_retention'],
        input_pins=pins,requests=counts,pixel_bytes=pixel_bytes,table=table,transition_counts=transitions,
        b2_reads=0,model_fits=0,labels_changed=False,training_authorized=False,
        citywide_accuracy_established=False,independent_truth_validated=False,label_dip_cause_established=False)


@app.local_entrypoint()
def main(action:str='review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT; target = parent/'paired-dw-expansion-review-attempt-1.json'
    job = parent/'paired-dw-expansion-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing review output; no overwrite')
    if action == 'review':
        receipt = (parent/'paired-dw-pixel-expansion-attempt-1/receipt.json').read_bytes()
        summary = (parent/'paired-dw-pixel-expansion-attempt-1/summary.json').read_bytes()
        plan = (ROOT/'results/scientific_design_review/review-1.2.0/image-review-plan.json').read_bytes()
        pins = {n:hashlib.sha256(b).hexdigest() for n,b in (('receipt',receipt),('summary',summary),('plan',plan))}
        if pins['plan'] != 'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe':
            raise ValueError('Original plan pin mismatch')
        record = submit_once(job,lambda:review.spawn(receipt,summary,plan,pins),dict(image_id=image.object_id,
            runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),input_pins=pins))
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline actions only')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),1048576)
    print(json.dumps(result),flush=True)
