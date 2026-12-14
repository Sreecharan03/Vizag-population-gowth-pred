"""Bounded 24-source acquisition-metadata check. No pixels/B2/weights/fits."""
import hashlib
import json
from pathlib import Path
import modal
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Lineage requires current baked source before module imports')
from src.utils.source_snapshot import ignore_generated_source

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
REFS = {
    'first-source-receipt.json': (PARENT+'source-lineage-attempt-1/receipt.json',
        '35d386e83aded322428043ba036edff5036f1f299355a554ec63182a350ff4b4'),
    'selected.json': (PARENT+'d2-monthly-metadata-attempt-2/selected-date-matches.json',
        '3119caf7b7163b160d240faa4065be5764e15b368f6238819562e216160c3f70'),
    'inventory-receipt.json': (PARENT+'d2-monthly-metadata-attempt-2/receipt.json',
        'daec09b19bcde38fd00656bb5faafc9fb753446a564f4f22998846c15b8112f9')}
TESTS = ('tests/unit/test_dw_source_lineage.py', 'tests/unit/test_dw_metadata.py',
    'tests/unit/test_dw_monthly_metadata.py', 'tests/unit/test_dw_inventory_review.py',
    'tests/unit/test_dw_saved_metadata.py', 'tests/unit/test_dynamic_world.py',
    'tests/unit/test_durable_review.py')
FILES = TESTS+('dw_source_lineage_job.py', 'configs/dw_source_lineage.yaml',
    'src/labels/dw_source_lineage.py', 'src/labels/dw_metadata.py',
    'src/labels/dw_monthly_metadata.py', 'src/labels/dw_inventory_review.py',
    'src/labels/dw_saved_metadata.py', 'src/labels/dynamic_world.py',
    'src/utils/dw_metadata_control.py', 'src/utils/durable_review.py',
    'src/utils/review_receipt.py', 'src/utils/label_diagnosis_control.py')
FILES += ('src/utils/source_snapshot.py',)
image = (modal.Image.from_id('im-IQG4z5TOQbloytryxRTTql')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True, ignore=ignore_generated_source)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True, ignore=ignore_generated_source)
    .add_local_file('dw_source_lineage_job.py', remote_path='/root/vizag/dw_source_lineage_job.py', copy=True)
    .add_local_file('configs/dw_source_lineage.yaml', remote_path='/root/vizag/configs/dw_source_lineage.yaml', copy=True)
    .add_local_file('configs/dw_source_lineage.yaml', remote_path='/opt/vizag-lineage/scope.yaml', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-lineage/'+name, copy=True)
app = modal.App('vizag-source-acquisition-lineage', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def prechecks():
    import platform
    import importlib.metadata
    import yaml
    from src.labels.dw_source_lineage import validate_policy, validate_candidates
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python3.12 required')
    for name, pin in [('earthengine-api', '1.7.56'), ('requests', '2.32.5')]:
        if importlib.metadata.version(name) != pin: raise ValueError('Lineage dependency mismatch')
    data = {}
    for name, (_, pin) in REFS.items():
        body = (Path('/opt/vizag-lineage')/name).read_bytes()
        if hashlib.sha256(body).hexdigest() != pin: raise ValueError('Lineage input hash mismatch')
        data[name] = json.loads(body)
    receipt = data['inventory-receipt.json']
    if (receipt['status'] != 'd2_metadata_collected_pixel_gate_closed'
            or receipt['summary']['match_states'] != {'unique': 24, 'missing': 0, 'ambiguous': 0}
            or receipt['artifacts']['selected-date-matches.json']['sha256'] != REFS['selected.json'][1]):
        raise ValueError('Lineage input receipt binding mismatch')
    config = yaml.safe_load(Path('/opt/vizag-lineage/scope.yaml').read_bytes())
    validate_policy(config); validate_candidates(data['selected.json'])
    first = data['first-source-receipt.json']
    if (first.get('status') != 'source_lineage_failed' or first.get('value_attempts') != 1
            or first.get('error_type') != 'LineageValidationError'
            or first['rejected_metadata_diagnostic']['clause'] != 'source_dw_system_time_disagreement'
            or first['transport_log'][-1].get('status') != 200
            or first['rejected_metadata_diagnostic']['scene_id'] != data['selected.json'][0]['scene']['product_id']):
        raise ValueError('Pinned first-source response binding mismatch')
    from src.labels.dw_source_lineage import validate_source
    validate_source(data['selected.json'][0], [first['rejected_metadata_diagnostic']['rejected_metadata']])
    versions = {d.metadata['Name']: d.version for d in importlib.metadata.distributions()}
    return config, data['selected.json'], versions


@app.function(cpu=2, memory=4096, timeout=600, retries=0)
def test_wrapper():
    import os
    import sys
    import platform
    import pytest
    sys.path.insert(0, '/root/vizag'); os.chdir('/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    with deny_outbound_requests() as outbound:
        _, _, versions = prechecks()
        code = pytest.main(['-q', *TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
        pytest_exit_code=int(code), outbound_attempts=len(outbound), python=platform.python_version(),
        dependency_versions=versions, code_hashes=hashes(Path('/root/vizag')),
        b2_reads=0, pixels_requested=0, model_fits=0)


@app.function(cpu=2, memory=4096, timeout=600, retries=0,
    secrets=[modal.Secret.from_name('vizag-earthengine', environment_name='main',
        required_keys=['EE_PROJECT_ID', 'EE_SERVICE_ACCOUNT_JSON_B64'])])
def live(test_body: bytes, approved: bool = False):
    import base64
    import os
    import sys
    import time
    from unittest.mock import patch
    import requests
    from requests.adapters import HTTPAdapter
    sys.path.insert(0, '/root/vizag')
    from src.labels.dw_source_lineage import LineageTransport, LineageValidationError, queries, collect
    from src.labels.dw_metadata import PROJECT, sdk_bootstrap
    from src.utils.label_diagnosis_control import encode, digest
    from src.utils.dw_metadata_control import pack
    current = hashes(Path('/root/vizag')); test = json.loads(test_body)
    if (not approved or test.get('status') != 'passed' or test.get('outbound_attempts') != 0
            or test.get('code_hashes') != current):
        raise PermissionError('Current-code passing Modal tests and lineage approval required')
    started = time.monotonic(); transport = session = None; progress = []; artifacts = {}
    result = dict(status='source_lineage_failed', gate='prechecks', code_hashes=current,
        test_receipt_sha256=digest(test_body), b2_reads=0, b2_writes=0, pixels_requested=0,
        weights_downloaded=0, model_fits=0, exports_started=0, labels_changed=False,
        training_authorized=False, optional_stac_warning_fetch_disabled=True)
    try:
        config, selected, versions = prechecks()
        if versions != test['dependency_versions']: raise ValueError('Lineage tested dependencies changed')
        if os.environ['EE_PROJECT_ID'] != PROJECT: raise ValueError('Wrong EE project')
        encoded = os.environ['EE_SERVICE_ACCOUNT_JSON_B64']
        if len(encoded) > 87384: raise ValueError('Credential size cap exceeded')
        info = json.loads(base64.b64decode(encoded, validate=True))
        session = requests.Session(); session.trust_env = False
        session.mount('https://', HTTPAdapter(max_retries=0))
        transport = LineageTransport(session, maximum_queries=24)
        original_request = requests.sessions.Session.request
        def only_owned(candidate, *args, **kwargs):
            if candidate is not session: raise PermissionError('Unguarded lineage HTTP session refused')
            return original_request(candidate, *args, **kwargs)
        def refuse_urlopen(*args, **kwargs): raise PermissionError('Unguarded urllib refused')
        with patch('requests.sessions.Session.request', only_owned), patch('urllib.request.urlopen', refuse_urlopen):
            result['gate'] = 'authentication'; transport.authenticate(info)
            del info, encoded
            result['gate'] = 'sdk_bootstrap'
            with sdk_bootstrap(transport) as ee:
                planned = queries(ee, selected); transport.register(planned)
                result['gate'] = 'source_metadata'
                saved = json.loads(Path('/opt/vizag-lineage/first-source-receipt.json').read_bytes())
                first = saved['rejected_metadata_diagnostic']
                def evaluate(item):
                    if item['id'] == first['scene_id']:
                        return [first['rejected_metadata']]
                    return transport.evaluate(item)
                summary = collect(planned, evaluate, progress)
        if len(transport.used) != 23 or transport.failed: raise ValueError('Lineage request accounting mismatch')
        summary.update(reused_source_responses=1, fresh_source_queries=23,
            source_snapshot_not_atomic=True)
        result.update(status='source_lineage_acquisitions_verified_pixel_gate_closed', gate='complete',
            summary=summary, dependency_versions=versions)
        lock = dict(configuration=config, references={name: pin for name, (_, pin) in REFS.items()},
            query_hashes={q['id']: digest(encode({'expression': q['expression']})) for q in planned},
            source_asset_ids=[q['source_asset_index'] for q in planned],
            query_execution={q['id']: 'reused_pinned_response' if q['id'] == first['scene_id'] else 'fresh'
                for q in planned},
            bootstrap={name: {'bytes': len(body), 'sha256': digest(body)} for name, body in transport.cache.items()})
        artifacts = {'source-lock.json': encode(lock), 'acquisition-lineage.json': encode(progress)}
    except Exception as exc:
        artifacts = {}
        result.update(error_type=type(exc).__name__, error_sha256=digest(str(exc).encode()),
            partial_acquisitions=progress, partial_evidence_is_not_stage_completion=True)
        if isinstance(exc, (ValueError, PermissionError)): result['validation_error'] = str(exc)[:500]
        if isinstance(exc, LineageValidationError) and len(encode(exc.diagnostic)) <= 4096:
            result['rejected_metadata_diagnostic'] = exc.diagnostic
    finally:
        if transport is not None:
            result.update(value_attempts=len(transport.used), transport_log=transport.log,
                transport_stopped=transport.failed)
        if session is not None: session.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return pack(result, artifacts)


@app.local_entrypoint()
def main(action: str = 'test', approve_lineage_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.dw_metadata_control import publish_bundle
    parent = ROOT/PARENT
    testing = action in ('test', 'collect-test')
    test_target = parent/'source-lineage-tests-attempt-4.json'
    target = test_target if testing else parent/'source-lineage-attempt-2'
    job = parent/('source-lineage-tests-attempt-4-job.json' if testing else 'source-lineage-attempt-2-job.json')
    if target.exists(): raise FileExistsError('Existing lineage output; no overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job, lambda: test_wrapper.spawn(), record)
    elif action == 'run':
        if not approve_lineage_scope: raise PermissionError('Lineage scope approval required')
        body = test_target.read_bytes(); test = json.loads(body)
        if (test.get('status') != 'passed' or test.get('image_id') != image.object_id
                or test.get('code_hashes') != record['code_hashes']):
            raise PermissionError('Stale or failed lineage Modal tests')
        record.update(approval_basis='User requested remaining steps after exact 24-source read-only proposal',
            maximum_value_attempts=24, maximum_output_bytes=2097152, b2_bytes=0, pixels=0, fits=0)
        record = submit_once(job, lambda: live.spawn(body, approved=True), record)
    elif action in ('collect', 'collect-test'): record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown lineage action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('Lineage returned source mismatch')
    if testing: write_receipt(target, dict(record, **result), 1048576)
    else: result['receipt'].update(record); publish_bundle(target, result)
    print(json.dumps({k: receipt.get(k) for k in ('status', 'summary', 'gate', 'error_type', 'validation_error')}), flush=True)
    if receipt['status'] not in ('passed', 'source_lineage_acquisitions_verified_pixel_gate_closed'):
        raise RuntimeError('Lineage stopped; evidence saved; no automatic retry')
