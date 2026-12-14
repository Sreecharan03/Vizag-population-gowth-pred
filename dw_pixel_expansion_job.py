"""Approved fixed remaining-eleven-cell batch; tests and science on Modal3.12."""
import hashlib
import json
from pathlib import Path
import modal
import dw_pixel_canary_job as old

ROOT, PARENT = old.ROOT, old.PARENT
CACHED = PARENT+'paired-dw-pixel-canary-attempt-2/'
EXTRA = {
    'receipt.json':'7323b342039a066fa6e7d8104eeac93d2acb05e2f05d5b1a057305584592baa8',
    '2020.npy':'0591152915ed15006543018116e281c287371f78cb3f70ad4fa5f1347edb8733',
    '2022.npy':'48c60280d189171fdf17f2fc3cee281590768c862595d412d906af74ce91993f',
    '2024.npy':'8c301c23c8073645a5fa0b147f4cb489cd47a2bdd6c3973360ba9e91fd4d1eb5'}
TESTS = old.TESTS + ('tests/unit/test_dw_pixel_expansion.py',)
FILES = old.FILES + ('dw_pixel_expansion_job.py','src/labels/dw_pixel_expansion.py',
    'src/utils/dw_expansion_control.py','tests/unit/test_dw_pixel_expansion.py')
image = old.image.add_local_file('dw_pixel_expansion_job.py',remote_path='/root/vizag/dw_pixel_expansion_job.py',copy=True)
for name in EXTRA:
    image = image.add_local_file(CACHED+name,remote_path='/opt/vizag-expansion/'+name,copy=True)
app = modal.App('vizag-fixed-dw-pixel-expansion',image=image)


def hashes(root):
    return {n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in FILES}


def prechecks():
    from src.labels.dw_pixel_expansion import fixed_cases
    sources,versions = old.prechecks()
    for name,pin in EXTRA.items():
        if hashlib.sha256((Path('/opt/vizag-expansion')/name).read_bytes()).hexdigest() != pin:
            raise ValueError('Cached canary pin mismatch')
    saved = json.loads(Path('/opt/vizag-expansion/receipt.json').read_bytes())
    if saved['status'] != 'paired_dw_pixel_canary_complete_scientific_gates_open' or not saved['metadata_stable_across_canary']:
        raise ValueError('Completed stable canary required')
    cases = fixed_cases(json.loads(Path('/opt/vizag-canary/plan.json').read_bytes()))
    return sources,versions,cases,saved


@app.function(cpu=2,memory=4096,timeout=300,retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        _,versions,_,_ = prechecks()
        code = pytest.main(['-q',*TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',pytest_exit_code=int(code),
        outbound_attempts=len(outbound),python=platform.python_version(),package_versions=versions,
        code_hashes=hashes(Path('/root/vizag')),b2_reads=0,model_fits=0)


@app.function(cpu=2,memory=4096,timeout=1800,retries=0,
    secrets=[modal.Secret.from_name('vizag-earthengine',environment_name='main',
        required_keys=['EE_PROJECT_ID','EE_SERVICE_ACCOUNT_JSON_B64'])])
def live(test_body:bytes,approved:bool=False):
    import base64
    import os
    import time
    import requests
    from requests.adapters import HTTPAdapter
    from unittest.mock import patch
    from src.models.clay_environment import deny_outbound_requests
    from src.labels.dw_metadata import PROJECT,sdk_bootstrap
    from src.labels.dw_pixel_canary import boundary_mask,decode_npy
    from src.labels.dw_pixel_expansion import case_grid,prepare_plans,review_case,ExpansionTransport
    from src.labels.dw_pixel_diagnosis import EPOCHS
    from src.utils.label_diagnosis_control import encode,digest
    from src.utils.dw_expansion_control import pack,SUCCESS
    current = hashes(Path('/root/vizag')); tested = json.loads(test_body)
    if (approved is not True or tested.get('status') != 'passed' or tested.get('code_hashes') != current
            or tested.get('outbound_attempts') != 0):
        raise PermissionError('Current passing offline tests and approval required')
    started = time.monotonic(); session = transport = None
    files = {}; before = {}; after = {}; reports = []
    result = dict(status='paired_dw_expansion_failed',gate='prechecks',code_hashes=current,
        test_receipt_sha256=digest(test_body),b2_reads=0,b2_writes=0,weights_downloaded=0,model_fits=0,
        labels_changed=False,training_authorized=False,phase8_paused=True,
        label_dip_cause_established=False,independent_truth_validated=False,
        reused_canary_receipt_sha256=EXTRA['receipt.json'],non_atomic_snapshots=True)
    try:
        with deny_outbound_requests(): sources,versions,cases,saved = prechecks()
        if versions != tested['package_versions'] or os.environ['EE_PROJECT_ID'] != PROJECT:
            raise ValueError('Dependency/project mismatch')
        boundary = Path('/opt/vizag-canary/saved-boundary.geojson').read_bytes()
        masks = {c['grid_id']:boundary_mask(boundary,case_grid(c)) for c in cases}
        counts = {y:len(sources[y]['full']) for y in EPOCHS}
        cached = {y:decode_npy((Path('/opt/vizag-expansion')/f'{y}.npy').read_bytes(),counts[y]) for y in EPOCHS}
        reports.append(review_case(cases[0],cached,masks[cases[0]['grid_id']],counts))
        session = requests.Session(); session.trust_env = False
        session.mount('https://',HTTPAdapter(max_retries=0)); transport = ExpansionTransport(session)
        original = requests.sessions.Session.request
        def owned(candidate,*args,**kwargs):
            if candidate is not session: raise PermissionError('Unguarded expansion HTTP session')
            return original(candidate,*args,**kwargs)
        def denied(*args,**kwargs): raise PermissionError('Unguarded urllib access')
        with patch('requests.sessions.Session.request',owned),patch('urllib.request.urlopen',denied):
            result['gate'] = 'authentication'
            credential = os.environ['EE_SERVICE_ACCOUNT_JSON_B64']
            if len(credential) > 87384: raise ValueError('Credential cap exceeded')
            transport.authenticate(json.loads(base64.b64decode(credential,validate=True))); del credential
            result['gate'] = 'bootstrap'
            with sdk_bootstrap(transport) as ee:
                plans = prepare_plans(ee,sources,cases); transport.bind_cases(plans)
                files['source-lock.json'] = encode(dict(sources=sources,cases=[dict(grid_id=c['grid_id'],
                    transform=case_grid(c),aoi_pixels=int(masks[c['grid_id']].sum())) for c in cases],
                    references=old.REFS,cached_pins=EXTRA,
                    query_hashes={str(k):{kind:digest(b) for kind,b in item.items()} for k,item in transport.planned.items()}))
                for year in EPOCHS:
                    result['gate'] = f'before_metadata_{year}'
                    indices = [i for group in sources[year]['full'].values() for i in group]
                    before[year] = transport.metadata(year,'before',indices)
                    if before[year] != saved['before_metadata'][str(year)]:
                        raise ValueError('Metadata differs from completed canary; cannot combine snapshots')
                for case in cases[1:]:
                    grid = case['grid_id']; cubes = {}
                    for year in EPOCHS:
                        result['gate'] = f'pixels_{grid}_{year}'
                        key = (grid,year); name = transport.thumbnail(key); body = transport.pixels(key,name)
                        files[f'{grid}_{year}.npy'] = body
                        cubes[year] = decode_npy(body,counts[year])
                    reports.append(review_case(case,cubes,masks[grid],counts))
                for year in EPOCHS:
                    result['gate'] = f'after_metadata_{year}'
                    indices = [i for group in sources[year]['full'].values() for i in group]
                    after[year] = transport.metadata(year,'after',indices)
                    if before[year] != after[year]: raise ValueError('Metadata drift across expansion')
        if transport.failed or transport.position != 72 or len(reports) != 12:
            raise ValueError('Expansion accounting/population mismatch')
        summary = dict(status='fixed_case_proxy_diagnostic_only',cases=reports,
            case_count=12,original_case_order_preserved=True,threshold_fraction=.10,
            threshold_tuned=False,production_labels_changed=False,eligibility_aware_labels=False,
            citywide_accuracy_established=False,independent_truth_validated=False,
            training_authorized=False,label_dip_cause_established=False)
        files['summary.json'] = encode(summary)
        result.update(status=SUCCESS,gate='complete',metadata_stable_across_expansion=True,
            metadata_agrees_with_canary=True,historical_pixel_equality_verified=False)
    except Exception as exc:
        result.update(error_type=type(exc).__name__,error_sha256=digest(str(exc).encode()),
            partial_evidence_is_not_stage_completion=True)
        if isinstance(exc,(ValueError,PermissionError)): result['validation_error'] = str(exc)[:500]
    finally:
        result.update(before_metadata=before,after_metadata=after,completed_case_reports=reports)
        if transport is not None: result.update(transport_log=transport.log,steps_consumed=transport.position)
        if session is not None: session.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return pack(result,files)


@app.local_entrypoint()
def main(action:str='test',approve_expansion:bool=False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.dw_expansion_control import publish,SUCCESS
    parent = ROOT/PARENT; testing = action in ('test','collect-test')
    test_target = parent/'paired-dw-pixel-expansion-tests-attempt-1.json'
    stem = 'paired-dw-pixel-expansion-tests-attempt-1' if testing else 'paired-dw-pixel-expansion-attempt-1'
    target = test_target if testing else parent/stem
    job = parent/(stem+'-job.json')
    if target.exists(): raise FileExistsError('Existing expansion output; no overwrite')
    metadata = dict(image_id=image.object_id,code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job,lambda:test_wrapper.spawn(),metadata)
    elif action == 'run':
        if not approve_expansion: raise PermissionError('Exact eleven-case expansion approval required')
        body = test_target.read_bytes(); tested = json.loads(body)
        if (tested.get('status') != 'passed' or tested.get('code_hashes') != metadata['code_hashes']
                or tested.get('image_id') != image.object_id): raise PermissionError('Same-image passing tests required')
        metadata.update(approval_basis='User: do all at a time; remaining fixed-case diagnosis',
            maximum_b2_bytes=0,maximum_pixel_response_bytes=1081344,maximum_value_attempts=6,
            maximum_thumbnail_creates=33,maximum_pixel_gets=33)
        record = submit_once(job,lambda:live.spawn(body,approved=True),metadata)
    elif action in ('collect','collect-test'): record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown expansion action')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('Remote expansion source mismatch')
    if testing: write_receipt(target,dict(record,**result),1048576)
    else:
        result['receipt'].update(record); publish(target,result)
    print(json.dumps({k:receipt.get(k) for k in ('status','steps_consumed','validation_error','error_type','elapsed_seconds')}),flush=True)
    if receipt['status'] not in ('passed',SUCCESS): raise RuntimeError('Expansion stopped; evidence saved; no automatic retry')
