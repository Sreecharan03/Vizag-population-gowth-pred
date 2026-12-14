"""Approved four-object D0 audit. Default offline tests; one create-only live job."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('D0 must use baked current source')

ROOT = Path(__file__).resolve().parent
BASE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
REFERENCES = {
    'prior.json': ('results/scientific_design_review/audit-1.1.0/cell-evidence-audit.json',
        '9dfc3e408f2c4e633fcf5000f19bafd36497a93c3d368af0deca59fc1cdeec4c'),
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'),
    'd1.json': ('results/scientific_design_review/clay-design-1.0.0/label-observation-diagnosis-attempt-1.json',
        'ff231e2e839070d492f41290e398968c5da3576a8ce00a42cdc2ebd4b90f5da7')}
FILES = ('label_diagnosis_d0_job.py', 'configs/label_diagnosis_d0.yaml', 'configs/label.yaml',
    'src/labels/diagnosis_d0.py', 'src/labels/reconciliation.py', 'src/labels/scientific_diagnosis.py',
    'src/labels/growth_labels.py', 'src/datasets/sentinel_evidence_audit.py',
    'src/storage/archive_publish.py', 'src/utils/label_diagnosis_control.py',
    'src/utils/clay_preflight_control.py', 'src/utils/durable_review.py',
    'src/models/clay_environment.py', 'src/utils/review_receipt.py',
    'tests/unit/test_label_diagnosis_d0.py', 'tests/unit/test_label_reconciliation.py',
    'tests/unit/test_scientific_diagnosis.py', 'tests/unit/test_durable_review.py',
    'tests/unit/test_clay_preflight_control.py')
PINS = {'numpy': '2.2.6', 'pandas': '2.3.3', 'pyarrow': '26.0.0',
    'boto3': '1.43.0', 'botocore': '1.43.0', 'PyYAML': '6.0.3', 'pytest': '8.4.2'}
image = (modal.Image.from_id(BASE)
    .pip_install('pandas==2.3.3', 'pyarrow==26.0.0', 'boto3==1.43.0',
                 'botocore==1.43.0', 'PyYAML==6.0.3')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True)
    .add_local_file('label_diagnosis_d0_job.py', remote_path='/root/vizag/label_diagnosis_d0_job.py', copy=True)
    .add_local_file('configs/label_diagnosis_d0.yaml', remote_path='/root/vizag/configs/label_diagnosis_d0.yaml', copy=True)
    .add_local_file('configs/label.yaml', remote_path='/root/vizag/configs/label.yaml', copy=True)
    .add_local_file('configs/label_diagnosis_d0.yaml', remote_path='/opt/vizag-d0/scope.yaml', copy=True)
    .add_local_file('configs/label.yaml', remote_path='/opt/vizag-d0/label.yaml', copy=True))
for name, (path, _) in REFERENCES.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-d0/'+name, copy=True)
app = modal.App('vizag-label-diagnosis-d0', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def prechecks():
    import platform
    import importlib.metadata
    import yaml
    from src.labels.diagnosis_d0 import validate_scope
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('D0 requires Python 3.12')
    versions = {name: importlib.metadata.version(name) for name in PINS}
    if versions != PINS:
        raise ValueError('D0 package pin mismatch')
    loaded = {}
    for name, (_, expected) in REFERENCES.items():
        body = (Path('/opt/vizag-d0')/name).read_bytes()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError('D0 saved-reference SHA mismatch')
        loaded[name] = json.loads(body)
    config = yaml.safe_load(Path('/opt/vizag-d0/scope.yaml').read_bytes())
    lc = yaml.safe_load(Path('/opt/vizag-d0/label.yaml').read_bytes())
    validate_scope(config, loaded['prior.json'], approved=True)
    cases = loaded['plan.json']['selection']['selected']
    if len(cases) != 12 or len({c['grid_id'] for c in cases}) != 12:
        raise ValueError('D0 fixed case membership changed')
    return config, lc, loaded['prior.json'], cases, versions


@app.function(cpu=2, memory=4096, timeout=600, retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as attempts:
        _, _, _, _, versions = prechecks()
        exit_code = pytest.main(['-q', *[name for name in FILES if name.startswith('tests/')]])
    return dict(status='passed' if exit_code == 0 and not attempts else 'failed',
        pytest_exit_code=int(exit_code), outbound_attempts=len(attempts),
        python=platform.python_version(), package_versions=versions,
        code_hashes=hashes(Path('/root/vizag')), b2_reads=0, b2_writes=0, model_fits=0)


@app.function(cpu=2, memory=4096, timeout=600, retries=0,
    secrets=[modal.Secret.from_name('vizag-b2', environment_name='main',
        required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])])
def live(test_body: bytes, approved: bool = False):
    import os
    import platform
    import time
    from src.labels.diagnosis_d0 import ExactReader, attach_transport_guard, run
    from src.utils.clay_preflight_control import make_client
    from src.utils.label_diagnosis_control import pack
    from src.models.clay_environment import deny_outbound_requests
    started = time.monotonic()
    current = hashes(Path('/root/vizag'))
    test = json.loads(test_body)
    if (approved is not True or test.get('status') != 'passed' or test.get('code_hashes') != current
            or test.get('outbound_attempts') != 0):
        raise PermissionError('Passing current-code offline tests and exact approval required')
    client, reader, bodies = None, None, {}
    result = dict(status='d0_failed', gate='prechecks', code_hashes=current,
        b2_writes=0, model_fits=0, raster_payloads_read=0, weight_bytes=0,
        labels_changed=False, phase8_paused=True, independent_ground_truth_validated=False,
        python=platform.python_version(), test_receipt_sha256=hashlib.sha256(test_body).hexdigest())
    try:
        with deny_outbound_requests():
            config, lc, prior, cases, versions = prechecks()
        result.update(package_versions=versions, contract_version=config['contract_version'])
        import boto3
        from botocore.config import Config
        def scoped_config(**kwargs):
            return Config(**kwargs, response_checksum_validation='when_required',
                          request_checksum_calculation='when_required')
        client = make_client(boto3.client, scoped_config,
            key_id=os.environ['B2_KEY_ID'], application_key=os.environ['B2_APPLICATION_KEY'])
        reader = ExactReader(client, config)
        attach_transport_guard(client, reader)
        result['gate'] = 'read_and_reconcile'
        summary, bodies = run(reader, config, lc, prior, cases)
        if reader.accounting != {'head_attempts': 4, 'get_attempts': 4,
                'reserved_get_bytes': 1125075, 'verified_bytes': 1125075,
                'operation_errors': 0, 'denied_operations': 0}:
            raise ValueError('D0 final IO accounting mismatch')
        result.update(status='d0_complete_scientific_gates_open', gate='complete',
            cells=summary['cells'], cell_year_rows=summary['cell_year_rows'],
            transition_rows=summary['transition_rows'], trajectory_rows=summary['trajectory_rows'],
            periods=summary['periods'], trajectory_periods=summary['trajectory_periods'],
            cohorts=summary['cohorts'], common_legacy_eligible_cells=summary['common_legacy_eligible_cells'],
            prior_aggregate_checks_reproduced=True, start_time_issued_counts=None,
            issuance_limitation=summary['issuance_limitation'], references={k: v[1] for k, v in REFERENCES.items()})
    except Exception as exc:
        bodies = {}
        result.update(status='d0_failed', error_type=type(exc).__name__,
            error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        if isinstance(exc, (ValueError, PermissionError)):
            result['validation_error'] = str(exc)[:500]
    finally:
        if reader is not None: result['accounting'] = reader.accounting
        if client is not None: client.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return pack(result, bodies)


@app.local_entrypoint()
def main(action: str = 'test', approve_d0_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    from src.utils.label_diagnosis_control import publish_bundle
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    test_target = parent/'label-diagnosis-d0-tests-attempt-2.json'
    testing = action in ('test', 'collect-test')
    target = test_target if testing else parent/'label-diagnosis-d0-attempt-1'
    job = parent/('label-diagnosis-d0-tests-attempt-2-job.json' if testing else 'label-diagnosis-d0-attempt-1-job.json')
    if target.exists(): raise FileExistsError('D0 output exists; no overwrite or resubmission')
    metadata = dict(image_id=image.object_id, base_image_id=BASE, code_hashes=hashes(ROOT),
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if action == 'test':
        record = submit_once(job, lambda: test_wrapper.spawn(), metadata)
    elif action == 'run':
        if not approve_d0_scope: raise PermissionError('Exact D0 approval flag required')
        test_body = test_target.read_bytes(); test = json.loads(test_body)
        if (test.get('status') != 'passed' or test.get('code_hashes') != metadata['code_hashes']
                or test.get('runner_sha256') != metadata['runner_sha256']
                or test.get('image_id') != image.object_id):
            raise PermissionError('Stale or failed D0 Modal tests')
        metadata.update(approval_basis='User approved exact D0 scope, 11 December 2026',
            maximum_source_bytes=1125075, maximum_get_attempts=4, maximum_head_attempts=4)
        record = submit_once(job, lambda: live.spawn(test_body, approved=True), metadata)
    elif action in ('collect', 'collect-test'):
        record = json.loads(job.read_bytes())
        if record['code_hashes'] != metadata['code_hashes']:
            raise ValueError('D0 code changed since submission; no resubmission')
    else:
        raise ValueError('Unknown D0 action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result if testing else result['receipt']
    if receipt['code_hashes'] != record['code_hashes']:
        raise ValueError('D0 remote source hash mismatch')
    if testing:
        write_receipt(target, dict(record, **result), 1048576)
        passed = receipt['status'] == 'passed'
    else:
        result['receipt'].update(record)
        publish_bundle(target, result)
        passed = receipt['status'] == 'd0_complete_scientific_gates_open'
    print(json.dumps(dict(status=receipt['status'], output=str(target),
        accounting=receipt.get('accounting'), error_type=receipt.get('error_type'),
        validation_error=receipt.get('validation_error'), elapsed_seconds=receipt.get('elapsed_seconds'))), flush=True)
    if not passed: raise RuntimeError('D0 stopped; evidence saved; no automatic retry')
