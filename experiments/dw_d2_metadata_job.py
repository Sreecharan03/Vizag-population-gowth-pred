"""D2 calendar-month metadata job; reuse pinned selected-query evidence."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('D2 must use current baked source')

ROOT = Path(__file__).resolve().parent
BASE = 'im-3yiyE3hVO8Y06Z4HeQMNSl'
REFERENCES = {
    'rejected-receipt.json': ('results/scientific_design_review/clay-design-1.0.0/d2-monthly-metadata-attempt-1/receipt.json',
        'c99303b111257fdb23d3cba8fb41f427d0261e822a1b1ad5fc778f6cad357e9b'),
    'selected-receipt.json': ('results/scientific_design_review/clay-design-1.0.0/d2-metadata-attempt-5/receipt.json',
        '88091ce8febc95c283c06a9630f61de63151f00072d5ccb144838229f3c554a7'),
    'preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe')}
FILES = ('dw_d2_metadata_job.py', 'configs/dw_d2_metadata.yaml', 'src/labels/dw_metadata.py',
    'src/labels/dw_monthly_metadata.py', 'src/labels/dw_saved_metadata.py',
    'tests/unit/test_dw_monthly_metadata.py',
    'src/labels/dynamic_world.py', 'src/utils/dw_metadata_control.py',
    'src/utils/label_diagnosis_control.py', 'src/utils/durable_review.py',
    'src/utils/review_receipt.py', 'src/models/clay_environment.py',
    'tests/unit/test_dw_metadata.py', 'tests/unit/test_durable_review.py')
image = (modal.Image.from_id(BASE).pip_install('earthengine-api==1.7.56', 'requests==2.32.5')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True)
    .add_local_file('dw_d2_metadata_job.py', remote_path='/root/vizag/dw_d2_metadata_job.py', copy=True)
    .add_local_file('configs/dw_d2_metadata.yaml', remote_path='/root/vizag/configs/dw_d2_metadata.yaml', copy=True)
    .add_local_file('configs/dw_d2_metadata.yaml', remote_path='/opt/vizag-d2/scope.yaml', copy=True))
for name, (path, _) in REFERENCES.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-d2/'+name, copy=True)
app = modal.App('vizag-d2-dynamic-world-metadata', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def prechecks():
    import platform
    import importlib.metadata
    import yaml
    from src.labels.dw_metadata import selected_scenes, validate_policy
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('D2 requires Python 3.12')
    for name, expected in [('earthengine-api', '1.7.56'), ('requests', '2.32.5')]:
        if importlib.metadata.version(name) != expected:
            raise ValueError('D2 package pin mismatch')
    data = {}
    for name, (_, expected) in REFERENCES.items():
        body = (Path('/opt/vizag-d2')/name).read_bytes()
        if hashlib.sha256(body).hexdigest() != expected: raise ValueError('D2 reference hash mismatch')
        data[name] = json.loads(body)
    config = yaml.safe_load(Path('/opt/vizag-d2/scope.yaml').read_bytes())
    validate_policy(config, True)
    if config.get('partition_mode') != 'calendar_month':
        raise ValueError('Monthly wrapper requires its exact partition scope')
    if config.get('time_validation_policy') != 'catalog_window_v1':
        raise ValueError('Catalog-window inventory policy must be explicit')
    from src.labels.dw_saved_metadata import review_saved
    review_saved(data['selected-receipt.json'], data['preflight.json'], data['plan.json'])
    scenes, cases = selected_scenes(data['preflight.json'], data['plan.json'])
    versions = {dist.metadata['Name']: dist.version for dist in importlib.metadata.distributions()}
    return config, scenes, cases, versions


@app.function(cpu=2, memory=4096, timeout=600, retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        _, _, _, versions = prechecks()
        code = pytest.main(['-q', 'tests/unit/test_dw_metadata.py',
            'tests/unit/test_dw_monthly_metadata.py', 'tests/unit/test_durable_review.py'])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
        pytest_exit_code=int(code), outbound_attempts=len(outbound), b2_reads=0, pixels_requested=0,
        model_fits=0, code_hashes=hashes(Path('/root/vizag')), python=platform.python_version(),
        dependency_versions=versions)


@app.function(cpu=2, memory=4096, timeout=600, retries=0,
    secrets=[modal.Secret.from_name('vizag-earthengine', environment_name='main',
        required_keys=['EE_PROJECT_ID', 'EE_SERVICE_ACCOUNT_JSON_B64'])])
def live(test_body: bytes, approved: bool = False):
    import base64
    import os
    import platform
    import time
    from unittest.mock import patch
    import requests
    from requests.adapters import HTTPAdapter
    from src.labels.dw_metadata import MetadataTransport, queries, collect, sdk_bootstrap, PROJECT
    from src.labels.dw_monthly_metadata import monthly_queries, collect_monthly, reconcile_inventory
    from src.utils.label_diagnosis_control import encode, digest
    from src.utils.dw_metadata_control import pack
    current = hashes(Path('/root/vizag')); test = json.loads(test_body)
    if (approved is not True or test.get('status') != 'passed' or test.get('code_hashes') != current
            or test.get('outbound_attempts') != 0):
        raise PermissionError('D2 exact approval/current-code offline tests required')
    result = dict(status='d2_metadata_failed', gate='prechecks', code_hashes=current,
        python=platform.python_version(), b2_reads=0, b2_writes=0, pixels_requested=0,
        weights_downloaded=0, model_fits=0, exports_started=0, labels_changed=False,
        test_receipt_sha256=digest(test_body), optional_stac_warning_fetch_disabled=True)
    started = time.monotonic(); artifacts = {}; session = None; transport = None; progress = []
    try:
        config, scenes, cases, versions = prechecks()
        if versions != test['dependency_versions']: raise ValueError('D2 dependency snapshot differs from tests')
        if os.environ['EE_PROJECT_ID'] != PROJECT: raise ValueError('D2 wrong EE secret project')
        encoded = os.environ['EE_SERVICE_ACCOUNT_JSON_B64']
        if len(encoded) > 87384: raise ValueError('D2 credential payload cap exceeded')
        info = json.loads(base64.b64decode(encoded, validate=True))
        session = requests.Session(); session.trust_env = False
        session.mount('https://', HTTPAdapter(max_retries=0))
        transport = MetadataTransport(session, maximum_queries=9)
        original_request = requests.sessions.Session.request
        def only_owned_session(candidate, *args, **kwargs):
            if candidate is not session:
                raise PermissionError('D2 unguarded requests session refused')
            return original_request(candidate, *args, **kwargs)
        def refuse_urlopen(*args, **kwargs):
            raise PermissionError('D2 unguarded urllib transport refused')
        with patch('requests.sessions.Session.request', only_owned_session), \
                patch('urllib.request.urlopen', refuse_urlopen):
            result['gate'] = 'authentication'
            transport.authenticate(info)
            del info, encoded
            result['gate'] = 'sdk_metadata_bootstrap'
            with sdk_bootstrap(transport) as ee:
                planned = monthly_queries(ee)
                transport.register(planned)
                result['gate'] = 'metadata_queries'
                merged = collect_monthly(planned, transport.evaluate, progress)
                # These selected results are from a separately pinned earlier
                # retrieval, NOT a fresh snapshot or newly issued queries.
                saved = json.loads(Path('/opt/vizag-d2/selected-receipt.json').read_bytes())
                selected, seasons, summary = reconcile_inventory(scenes, merged, saved)
        if len(transport.used) != 9 or transport.failed:
            raise ValueError('D2 final request accounting mismatch')
        result.update(status='d2_metadata_collected_pixel_gate_closed', gate='complete',
            summary=summary, project=PROJECT, collection=config['collection'],
            dependency_versions=versions, value_attempts=len(transport.used))
        source_lock = dict(references={name: pin for name, (_, pin) in REFERENCES.items()},
            selected_scenes=scenes, cases=cases, configuration=config,
            query_hashes={q['id']: digest(encode({'expression': q['expression']})) for q in planned},
            bootstrap={k: {'bytes': len(v), 'sha256': digest(v)} for k, v in transport.cache.items()})
        artifacts = {'source-lock.json': encode(source_lock),
            'selected-date-matches.json': encode(selected), 'seasonal-acquisitions.json': encode(seasons)}
    except Exception as exc:
        artifacts = {}
        result.update(status='d2_metadata_failed', error_type=type(exc).__name__,
            error_sha256=digest(str(exc).encode()), partial_queries=progress,
            partial_evidence_is_not_stage_completion=True)
        if isinstance(exc, (ValueError, PermissionError)): result['validation_error'] = str(exc)[:500]
        from src.labels.dw_metadata import MetadataValidationError
        if isinstance(exc, MetadataValidationError):
            diagnostic = encode(exc.diagnostic)
            if len(diagnostic) <= 4096:
                result['rejected_metadata_diagnostic'] = exc.diagnostic
    finally:
        if transport is not None:
            result.update(transport_log=transport.log, value_attempts=len(transport.used), transport_stopped=transport.failed)
        if session is not None: session.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return pack(result, artifacts)


@app.local_entrypoint()
def main(action: str = 'test', approve_metadata_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.dw_metadata_control import publish_bundle
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    testing = action in ('test', 'collect-test')
    test_target = parent/'d2-monthly-metadata-tests-attempt-2.json'
    target = test_target if testing else parent/'d2-monthly-metadata-attempt-2'
    job = parent/('d2-monthly-metadata-tests-attempt-2-job.json' if testing else 'd2-monthly-metadata-attempt-2-job.json')
    if target.exists(): raise FileExistsError('D2 existing output; no rerun/overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT),
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if action == 'test':
        record = submit_once(job, lambda: test_wrapper.spawn(), record)
    elif action == 'run':
        if not approve_metadata_scope: raise PermissionError('Exact D2 metadata scope approval required')
        body = test_target.read_bytes(); test = json.loads(body)
        if (test.get('status') != 'passed' or test.get('code_hashes') != record['code_hashes']
                or test.get('image_id') != image.object_id
                or test.get('runner_sha256') != record['runner_sha256']):
            raise PermissionError('D2 stale/failed Modal tests')
        record.update(approval_basis='User requested continuing with monthly metadata partitions and saved selected evidence',
            maximum_value_attempts=9, maximum_output_bytes=2097152, b2_bytes=0, pixels=0, fits=0)
        record = submit_once(job, lambda: live.spawn(body, approved=True), record)
    elif action in ('collect', 'collect-test'):
        record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown D2 action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']: raise ValueError('D2 returned source hash mismatch')
    if testing:
        write_receipt(target, dict(record, **result), 1048576)
        passed = result['status'] == 'passed'
    else:
        result['receipt'].update(record); publish_bundle(target, result)
        passed = receipt['status'] == 'd2_metadata_collected_pixel_gate_closed'
    print(json.dumps(dict(status=receipt['status'], output=str(target), summary=receipt.get('summary'),
        gate=receipt.get('gate'), error_type=receipt.get('error_type'),
        validation_error=receipt.get('validation_error'))), flush=True)
    if not passed: raise RuntimeError('D2 stopped; evidence saved; no automatic retry')
