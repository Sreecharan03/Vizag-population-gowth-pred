"""User-approved one-cell/three-epoch paired DW canary. Modal3.12 only."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Current baked source required')
from src.utils.source_snapshot import ignore_generated_source

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
REFS = {
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'),
    'inventory.json': (PARENT+'d2-monthly-metadata-attempt-2/seasonal-acquisitions.json',
        'b94b6806a73592093bacbdc0ecb7b4dbb41cac9f290efe62c578297778df742c'),
    'selected.json': (PARENT+'d2-monthly-metadata-attempt-2/selected-date-matches.json',
        '3119caf7b7163b160d240faa4065be5764e15b368f6238819562e216160c3f70'),
    'lineage.json': (PARENT+'source-lineage-attempt-2/acquisition-lineage.json',
        '8c25062e6bdadd3337e63b1d0af0498526ff63f5478fae140b5c86d93293c9f0'),
    'lineage-receipt.json': (PARENT+'source-lineage-attempt-2/receipt.json',
        'cfabc0952bc4f8ab13c773ffb1be112fb759a441251d9423f7504ddc229f1ea4'),
    'manifest-review.json': (PARENT+'historical-dw-manifest-review-attempt-1/receipt.json',
        '3f2e1ed9d13f3e75e8d509e87c3ee576fffaafe9878d31a52068dd0ba4d18bc3'),
    'preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'scope.yaml': ('configs/dw_d2_metadata.yaml',
        '09c6588cf9e256351ef7043623f2831d70c92e6fcd831ae153a89cc512d1c249'),
    'saved-boundary.geojson': (PARENT+'paired-dw-pixel-canary-attempt-1/boundary.geojson',
        'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
    'boundary-receipt.json': (PARENT+'paired-dw-pixel-canary-attempt-1/receipt.json',
        '847bb4bbc93441c6e9b422380338eaf9967fbbb58a440859f7148fd685ec50d2')}
TESTS = ('tests/unit/test_dw_pixel_canary.py', 'tests/unit/test_dw_pixel_diagnosis.py',
         'tests/unit/test_dw_metadata.py')
FILES = TESTS + ('dw_pixel_canary_job.py', 'src/labels/dw_pixel_canary.py',
    'src/labels/dw_pixel_diagnosis.py', 'src/labels/dw_metadata.py', 'src/labels/dynamic_world.py',
    'src/labels/diagnosis_d0.py', 'src/labels/scientific_diagnosis.py',
    'src/labels/growth_labels.py', 'src/datasets/sentinel_evidence_audit.py',
    'src/utils/dw_canary_control.py', 'src/utils/dw_metadata_control.py',
    'src/utils/label_diagnosis_control.py', 'src/utils/clay_preflight_control.py',
    'src/utils/source_snapshot.py', 'src/utils/durable_review.py', 'src/utils/review_receipt.py',
    'src/models/clay_environment.py')
PINS = {'numpy': '2.2.6', 'rasterio': '1.5.0', 'shapely': '2.1.2', 'boto3': '1.43.0',
    'botocore': '1.43.0', 'earthengine-api': '1.7.56', 'requests': '2.32.5', 'pytest': '8.4.2'}
image = (modal.Image.from_id('im-nMzVCat5cluwVPGct5XqQd')
    .pip_install('rasterio==1.5.0', 'shapely==2.1.2')
    .env({'PROJ_NETWORK': 'OFF'})
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True, ignore=ignore_generated_source)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True, ignore=ignore_generated_source)
    .add_local_file('dw_pixel_canary_job.py', remote_path='/root/vizag/dw_pixel_canary_job.py', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-canary/'+name, copy=True)
for name in ('plan.json', 'preflight.json', 'scope.yaml'):
    image = image.add_local_file(REFS[name][0], remote_path='/opt/vizag-d2/'+name, copy=True)
app = modal.App('vizag-paired-dw-pixel-canary', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def prechecks():
    import importlib.metadata
    import platform
    import numpy as np
    from src.labels.dw_pixel_canary import GRID_ID, source_groups
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python3.12 required')
    versions = {name: importlib.metadata.version(name) for name in PINS}
    if versions != PINS: raise ValueError('Canary dependency pins differ')
    data = {}
    for name, (_, pin) in REFS.items():
        body = (Path('/opt/vizag-canary')/name).read_bytes()
        if hashlib.sha256(body).hexdigest() != pin: raise ValueError('Canary reference hash mismatch')
        if name.endswith('.json'): data[name] = json.loads(body)
    for name in ('plan.json', 'preflight.json', 'scope.yaml'):
        if hashlib.sha256((Path('/opt/vizag-d2')/name).read_bytes()).hexdigest() != REFS[name][1]:
            raise ValueError('Legacy regression fixture hash mismatch')
    proof = data['lineage-receipt.json']
    if (proof['status'] != 'source_lineage_acquisitions_verified_pixel_gate_closed'
            or proof['artifacts']['acquisition-lineage.json']['sha256'] != REFS['lineage.json'][1]):
        raise ValueError('Source acquisition receipt binding mismatch')
    review = data['manifest-review.json']
    if (review['status'] != 'historical_manifest_review_complete_scientific_gates_open'
            or len(review['epochs']) != 3 or any(r['source_lists_equal'] is not True for r in review['epochs'])):
        raise ValueError('Historical membership review not complete')
    boundary_receipt = data['boundary-receipt.json']
    if (boundary_receipt['status'] != 'paired_dw_pixel_canary_failed'
            or boundary_receipt['validation_error'] != 'Unexpected boundary CRS'
            or boundary_receipt['gate'] != 'boundary'
            or boundary_receipt['artifacts']['boundary.geojson'] != dict(bytes=32768,
                sha256=REFS['saved-boundary.geojson'][1])
            or boundary_receipt['b2_accounting'] != dict(head_attempts=1,get_attempts=1,
                reserved_get_bytes=32768,verified_bytes=32768,operation_errors=0,denied_operations=0)):
        raise ValueError('Saved boundary response/receipt binding mismatch')
    case = data['plan.json']['selection']['selected'][0]
    if (case['grid_id'] != GRID_ID or case['aoi_fraction'] != 1
            or not np.allclose(case['footprint_bounds_m'], [721000,1949000,721500,1949500], atol=1e-6, rtol=0)
            or any(case['endpoints'][str(y)]['aoi_pixel_count'] != 2500 for y in (2020,2022,2024))):
        raise ValueError('Fixed canary geometry/AOI identity mismatch')
    sources = source_groups(data['inventory.json'], data['selected.json'], data['lineage.json'])
    return sources, versions


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        _, versions = prechecks()
        code = pytest.main(['-q', *TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
        pytest_exit_code=int(code), outbound_attempts=len(outbound), python=platform.python_version(),
        package_versions=versions, code_hashes=hashes(Path('/root/vizag')), b2_reads=0, pixels_requested=0,
        model_fits=0, references={n: p for n, (_, p) in REFS.items()})


@app.function(cpu=2, memory=4096, timeout=900, retries=0,
    secrets=[modal.Secret.from_name('vizag-earthengine', environment_name='main',
                 required_keys=['EE_PROJECT_ID','EE_SERVICE_ACCOUNT_JSON_B64'])])
def live(test_body: bytes, approved: bool = False):
    import base64
    import os
    import time
    import requests
    from requests.adapters import HTTPAdapter
    from unittest.mock import patch
    from src.labels.dw_pixel_canary import (BOUNDARY, GRID_ID, TRANSFORM, CanaryTransport,
        build_plan, decode_npy, boundary_mask)
    from src.labels.dw_pixel_diagnosis import EPOCHS, diagnose_case
    from src.labels.dw_metadata import PROJECT, sdk_bootstrap
    from src.utils.label_diagnosis_control import encode, digest
    from src.utils.dw_canary_control import pack, SUCCESS
    from src.models.clay_environment import deny_outbound_requests
    current = hashes(Path('/root/vizag')); test = json.loads(test_body)
    if (approved is not True or test.get('status') != 'passed' or test.get('code_hashes') != current
            or test.get('outbound_attempts') != 0):
        raise PermissionError('Passing current-code tests and exact canary approval required')
    started = time.monotonic(); session = transport = None
    files = {}; before = {}; after = {}; cubes = {}
    result = dict(status='paired_dw_pixel_canary_failed', gate='prechecks', code_hashes=current,
        test_receipt_sha256=digest(test_body), b2_writes=0, weights_downloaded=0, model_fits=0,
        labels_changed=False, training_authorized=False, label_dip_cause_established=False,
        independent_truth_validated=False, phase8_paused=True,
        b2_accounting=dict(head_attempts=0,get_attempts=0,reserved_get_bytes=0,
                          verified_bytes=0,operation_errors=0,denied_operations=0),
        reused_boundary_response=True,
        references={n: p for n, (_, p) in REFS.items()})
    try:
        with deny_outbound_requests(): sources, versions = prechecks()
        if versions != test['package_versions']: raise ValueError('Tested dependency versions changed')
        if os.environ['EE_PROJECT_ID'] != PROJECT: raise ValueError('Wrong EE project')
        result.update(package_versions=versions, grid_id=GRID_ID, transform=TRANSFORM)
        result['gate'] = 'boundary'
        files['boundary.geojson'] = Path('/opt/vizag-canary/saved-boundary.geojson').read_bytes()
        mask = boundary_mask(files['boundary.geojson'])
        if int(mask.sum()) != 2500: raise ValueError('Canary AOI does not reproduce saved2500pixels')
        session = requests.Session(); session.trust_env = False
        session.mount('https://', HTTPAdapter(max_retries=0))
        transport = CanaryTransport(session)
        original_request = requests.sessions.Session.request
        def owned(candidate, *args, **kwargs):
            if candidate is not session: raise PermissionError('Unguarded canary HTTP session')
            return original_request(candidate, *args, **kwargs)
        def no_urlopen(*args, **kwargs): raise PermissionError('Unguarded urllib access')
        with patch('requests.sessions.Session.request', owned), patch('urllib.request.urlopen', no_urlopen):
            result['gate'] = 'authentication'
            encoded = os.environ['EE_SERVICE_ACCOUNT_JSON_B64']
            if len(encoded) > 87384: raise ValueError('Credential encoding cap exceeded')
            transport.authenticate(json.loads(base64.b64decode(encoded, validate=True)))
            del encoded
            result['gate'] = 'sdk_bootstrap'
            with sdk_bootstrap(transport) as ee:
                planned = build_plan(ee, sources); transport.bind(planned)
                files['source-lock.json'] = encode(dict(sources=sources, boundary=BOUNDARY,
                    grid_id=GRID_ID, transform=TRANSFORM, shape=[50,50],
                    query_hashes={y: {kind: digest(body) for kind, body in item.items()}
                                  for y, item in transport.planned.items()}, references=result['references']))
                for year in EPOCHS:
                    result['gate'] = f'before_metadata_{year}'
                    indices = [i for group in sources[year]['full'].values() for i in group]
                    before[year] = transport.metadata(year, 'before', indices)
                for year in EPOCHS:
                    result['gate'] = f'pixels_{year}'
                    name = transport.thumbnail(year)
                    body = transport.pixels(year, name)
                    files[f'{year}.npy'] = body
                    cubes[year] = decode_npy(body, len(sources[year]['full']))
                for year in EPOCHS:
                    result['gate'] = f'after_metadata_{year}'
                    indices = [i for group in sources[year]['full'].values() for i in group]
                    after[year] = transport.metadata(year, 'after', indices)
                    if after[year] != before[year]: raise ValueError('DW metadata drift across canary')
        result['gate'] = 'diagnosis'
        summary = diagnose_case(cubes, mask, {y: len(sources[y]['full']) for y in EPOCHS})
        files['summary.json'] = encode(summary)
        if transport.failed or transport.position != 12:
            raise ValueError('Final canary request accounting mismatch')
        result.update(status=SUCCESS, gate='complete', summary=summary,
                      metadata_stable_across_canary=True, historical_pixel_equality_verified=False)
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error_sha256=digest(str(exc).encode()),
                      partial_evidence_is_not_stage_completion=True)
        if isinstance(exc, (ValueError, PermissionError)): result['validation_error'] = str(exc)[:500]
    finally:
        result.update(before_metadata=before, after_metadata=after)
        if transport is not None: result.update(transport_log=transport.log, canary_steps_consumed=transport.position)
        if session is not None: session.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return pack(result, files)


@app.local_entrypoint()
def main(action: str = 'test', approve_pixel_canary: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.dw_canary_control import publish, SUCCESS
    parent = ROOT/PARENT
    test_target = parent/'paired-dw-pixel-canary-tests-attempt-3.json'
    testing = action in ('test','collect-test')
    target = test_target if testing else parent/'paired-dw-pixel-canary-attempt-2'
    job = parent/('paired-dw-pixel-canary-tests-attempt-3-job.json' if testing else 'paired-dw-pixel-canary-attempt-2-job.json')
    if target.exists(): raise FileExistsError('Existing canary output; no overwrite')
    metadata = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job, lambda: test_wrapper.spawn(), metadata)
    elif action == 'run':
        if not approve_pixel_canary: raise PermissionError('Exact canary approval required')
        test_body = test_target.read_bytes(); test = json.loads(test_body)
        if (test.get('status') != 'passed' or test.get('code_hashes') != metadata['code_hashes']
                or test.get('image_id') != image.object_id): raise PermissionError('Same-image passing tests required')
        metadata.update(approval_basis='User approved one-cell three-epoch canary11December2026',
                        maximum_b2_bytes=0, reused_pinned_boundary=True, maximum_pixel_response_bytes=98304,
                        maximum_value_attempts=6, maximum_thumbnail_creates=3, maximum_pixel_gets=3)
        record = submit_once(job, lambda: live.spawn(test_body, approved=True), metadata)
    elif action in ('collect','collect-test'): record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown canary action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('Canary remote source mismatch')
    if testing: write_receipt(target, dict(record, **result), 1048576)
    else:
        result['receipt'].update(record)
        publish(target, result)
    print(json.dumps({k: receipt.get(k) for k in ('status','b2_accounting','canary_steps_consumed',
        'summary','validation_error','error_type','elapsed_seconds')}), flush=True)
    if receipt['status'] not in ('passed', SUCCESS): raise RuntimeError('Canary stopped; saved evidence; no automatic retry')
