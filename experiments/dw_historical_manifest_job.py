"""Approved three-manifest review. Default offline tests; no pixel or fitting IO."""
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
    'inventory-receipt.json': (PARENT+'d2-monthly-metadata-attempt-2/receipt.json',
                              'daec09b19bcde38fd00656bb5faafc9fb753446a564f4f22998846c15b8112f9'),
    'preprocessing.yaml': ('configs/preprocessing.yaml',
                           '9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423'),
    'policy.yaml': ('configs/built_up_preflight.yaml',
                    '1dda1c0be24c5fbd45370f70ffffcf208000304d51e9070016a06801340d05a2')}
# Every regression input is explicit; no dependency on inherited /opt contents.
FIXTURES = {
    '/opt/vizag-lineage/selected.json': (PARENT+'d2-monthly-metadata-attempt-2/selected-date-matches.json',
        '3119caf7b7163b160d240faa4065be5764e15b368f6238819562e216160c3f70'),
    '/opt/vizag-lineage/scope.yaml': ('configs/dw_source_lineage.yaml',
        '5dcb6f304ea60faaa261dea063d0eb4cc05d4a125e8051439632ac23e5a938a8'),
    '/opt/vizag-lineage/first-source-receipt.json': (PARENT+'source-lineage-attempt-1/receipt.json',
        '35d386e83aded322428043ba036edff5036f1f299355a554ec63182a350ff4b4'),
    '/opt/vizag-d2-inventory/receipt.json': REFS['inventory-receipt.json'],
    '/opt/vizag-d2-inventory/seasonal-acquisitions.json': REFS['inventory.json'],
    '/opt/vizag-d2-inventory/selected-date-matches.json': (PARENT+'d2-monthly-metadata-attempt-2/selected-date-matches.json',
        '3119caf7b7163b160d240faa4065be5764e15b368f6238819562e216160c3f70'),
    '/opt/vizag-d2-inventory/source-lock.json': (PARENT+'d2-monthly-metadata-attempt-2/source-lock.json',
        'ced73c7fc7fb312b10c0ce98289cc668c75712b65d47a69d118584b454c2b849'),
    '/opt/vizag-d2-inventory/selected-receipt.json': (PARENT+'d2-metadata-attempt-5/receipt.json',
        '88091ce8febc95c283c06a9630f61de63151f00072d5ccb144838229f3c554a7'),
    '/opt/vizag-d2-inventory/preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    '/opt/vizag-d2-inventory/plan.json': REFS['plan.json']}
TESTS = ('tests/unit/test_dw_historical_manifest.py', 'tests/unit/test_dw_manifest_reader.py',
         'tests/unit/test_dw_source_lineage.py', 'tests/unit/test_dw_inventory_review.py')
FILES = TESTS + ('dw_historical_manifest_job.py', 'src/labels/dw_historical_manifest.py',
                 'src/labels/dw_manifest_reader.py', 'src/labels/dw_source_lineage.py',
                 'src/labels/dw_inventory_review.py', 'src/labels/dw_metadata.py',
                 'src/labels/dw_monthly_metadata.py', 'src/labels/dw_saved_metadata.py',
                 'src/utils/clay_preflight_control.py', 'src/utils/durable_review.py',
                 'src/utils/source_snapshot.py', 'src/utils/review_receipt.py',
                 'src/models/clay_environment.py', 'tests/unit/test_dw_metadata.py',
                 'src/utils/dw_metadata_control.py', 'src/utils/label_diagnosis_control.py')
image = (modal.Image.from_id('im-3yiyE3hVO8Y06Z4HeQMNSl')
         .pip_install('earthengine-api==1.7.56', 'requests==2.32.5')
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True, ignore=ignore_generated_source)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True, ignore=ignore_generated_source)
         .add_local_file('dw_historical_manifest_job.py', remote_path='/root/vizag/dw_historical_manifest_job.py', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-manifests/'+name, copy=True)
for remote, (path, _) in FIXTURES.items():
    image = image.add_local_file(path, remote_path=remote, copy=True)
app = modal.App('vizag-historical-manifest-review', image=image)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def hashes(root):
    return {name: digest((root/name).read_bytes()) for name in FILES}


def prechecks():
    import importlib.metadata
    import platform
    import yaml
    from src.labels.dw_historical_manifest import PREFIX, ROLES, identity
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('Python3.12 required')
    pins = {'boto3': '1.43.0', 'botocore': '1.43.0', 'PyYAML': '6.0.3', 'pytest': '8.4.2',
            'earthengine-api': '1.7.56', 'requests': '2.32.5'}
    versions = {k: importlib.metadata.version(k) for k in pins}
    if versions != pins:
        raise ValueError('Manifest dependency pin mismatch')
    import ee  # Importability is required, not only package metadata.
    for remote, (_, expected) in FIXTURES.items():
        if digest(Path(remote).read_bytes()) != expected:
            raise ValueError('Pinned regression fixture missing or modified: '+remote)
    if {p.name for p in Path('/opt/vizag-d2-inventory').glob('*.json')} != {
            Path(p).name for p in FIXTURES if p.startswith('/opt/vizag-d2-inventory/')}:
        raise ValueError('Unexpected inherited inventory fixture population')
    data = {}
    for name, (_, expected) in REFS.items():
        body = (Path('/opt/vizag-manifests')/name).read_bytes()
        if digest(body) != expected:
            raise ValueError('Manifest reference hash mismatch')
        data[name] = yaml.safe_load(body) if name.endswith('.yaml') else json.loads(body)
    receipt = data['inventory-receipt.json']
    if (receipt['status'] != 'd2_metadata_collected_pixel_gate_closed'
            or receipt['artifacts']['seasonal-acquisitions.json']['sha256'] != REFS['inventory.json'][1]):
        raise ValueError('Catalog receipt binding mismatch')
    inventory = {r['epoch']: [a['system:index'] for a in r['assets']] for r in data['inventory.json']}
    if len(data['inventory.json']) != 3 or set(inventory) != {2020, 2022, 2024}:
        raise ValueError('Inventory epoch population mismatch')
    plan = data['plan.json']; policy = data['policy.yaml']['dynamic_world']
    extraction = data['preprocessing.yaml']['extraction']
    bounds = extraction['output_bounds']
    grid = dict(crs=extraction['output_crs'], width=extraction['output_width'],
                height=extraction['output_height'], transform=[10, 0, bounds[0], 0, -10, bounds[3]])
    boundary = dict(policy['boundary'], aoi_pixels=policy['expected_aoi_pixels'])
    raster_list = plan['raster_identities_head_only']
    rasters = {r['key']: r for r in raster_list}
    if len(rasters) != len(raster_list):
        raise ValueError('Duplicate observed raster identity')
    specs, outputs = [], {}
    for year, size in ((2020, 3994), (2022, 3948), (2024, 3902)):
        key = f'{PREFIX}{year}/dynamic_world_{year}_pilot_manifest.json'
        observed = plan['sources'][key]
        spec = {k: observed[k] for k in ('key', 'bytes', 'sha256', 'version_id')}
        identity(spec)
        if (spec['bytes'] != size or not spec['version_id']
                or observed['payload_hash_verified'] is not False
                or observed['expected_sha256'] is not None):
            raise ValueError('Manifest observed-pin basis changed')
        specs.append(spec); outputs[year] = {}
        for role in ROLES:
            key = f'{PREFIX}{year}/dynamic_world_{year}_{role}.tif'
            entry = rasters[key]
            outputs[year][role] = dict(key=key, bytes=entry['bytes'], sha256=entry['expected_sha256'])
            identity(outputs[year][role])
    if sum(s['bytes'] for s in specs) != 11844:
        raise ValueError('Manifest exact byte scope mismatch')
    return specs, grid, boundary, outputs, inventory, versions


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def test_wrapper():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    os.chdir('/root/vizag')
    with deny_outbound_requests() as outbound:
        *_, versions = prechecks()
        code = pytest.main(['-q', *TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
                pytest_exit_code=int(code), outbound_attempts=len(outbound),
                python=platform.python_version(), package_versions=versions,
                fixture_hashes={remote: pin for remote, (_, pin) in FIXTURES.items()},
                code_hashes=hashes(Path('/root/vizag')), b2_reads=0, model_fits=0)


@app.function(cpu=2, memory=4096, timeout=300, retries=0,
              secrets=[modal.Secret.from_name('vizag-b2', environment_name='main',
                       required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])])
def live(test_body: bytes, approved: bool = False):
    import base64
    import os
    import time
    import boto3
    from botocore.config import Config
    from src.labels.dw_manifest_reader import ManifestReader
    from src.labels.dw_historical_manifest import verify_manifest
    from src.utils.clay_preflight_control import make_client
    from src.models.clay_environment import deny_outbound_requests
    current = hashes(Path('/root/vizag')); test = json.loads(test_body)
    if (approved is not True or test.get('status') != 'passed'
            or test.get('code_hashes') != current or test.get('outbound_attempts') != 0):
        raise PermissionError('Current-code passing tests and exact approval required')
    result = dict(status='historical_manifest_review_failed', code_hashes=current,
                  test_receipt_sha256=digest(test_body), phase8_paused=True,
                  b2_writes=0, pixels_requested=0, weights_downloaded=0, model_fits=0,
                  labels_changed=False, training_authorized=False,
                  historical_pixel_equality_verified=False, label_dip_cause_established=False,
                  verified_manifest_payloads_b64={}, epochs=[], gate='prechecks')
    reader = client = None; started = time.monotonic()
    try:
        with deny_outbound_requests():
            specs, grid, boundary, outputs, inventory, versions = prechecks()
        if versions != test['package_versions']:
            raise ValueError('Tested packages changed')
        result.update(references={name: pin for name, (_, pin) in REFS.items()},
                      source_pins=specs, expected_grid=grid, expected_boundary=boundary,
                      package_versions=versions)
        def scoped_config(**kwargs):
            return Config(**kwargs, response_checksum_validation='when_required',
                          request_checksum_calculation='when_required')
        client = make_client(boto3.client, scoped_config, key_id=os.environ['B2_KEY_ID'],
                             application_key=os.environ['B2_APPLICATION_KEY'])
        reader = ManifestReader(client, specs); reader.attach()
        for spec, year in zip(specs, (2020, 2022, 2024)):
            result['gate'] = f'manifest_{year}'
            body = reader.read(spec)
            # Retain already verified bytes even if later schema validation fails.
            result['verified_manifest_payloads_b64'][str(year)] = base64.b64encode(body).decode()
            result['epochs'].append(verify_manifest(body, spec, year, grid, boundary,
                                                    outputs[year], inventory[year]))
        expected = dict(head_attempts=3, get_attempts=3, reserved_get_bytes=11844,
                        verified_bytes=11844, operation_errors=0, denied_operations=0)
        if reader.accounting != expected or len(reader.wire_sent) != 6:
            raise ValueError('Final manifest IO accounting mismatch')
        result.update(status='historical_manifest_review_complete_scientific_gates_open', gate='complete')
    except Exception as exc:
        result.update(error_type=type(exc).__name__, error_sha256=digest(str(exc).encode()),
                      partial_evidence_is_not_stage_completion=True)
        if isinstance(exc, (ValueError, PermissionError)):
            result['validation_error'] = str(exc)[:500]
    finally:
        if reader is not None: result['accounting'] = reader.accounting
        if client is not None: client.close()
    result['elapsed_seconds'] = time.monotonic()-started
    return result


@app.local_entrypoint()
def main(action: str = 'test', approve_manifest_scope: bool = False):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT
    test_target = parent/'historical-manifest-execution-tests-attempt-2.json'
    testing = action in ('test', 'collect-test')
    target = test_target if testing else parent/'historical-dw-manifest-review-attempt-1'/'receipt.json'
    job = parent/('historical-manifest-execution-tests-attempt-2-job.json' if testing
                  else 'historical-dw-manifest-review-attempt-1-job.json')
    if target.exists() or (not testing and target.parent.exists()):
        raise FileExistsError('Existing historical manifest output; no overwrite')
    metadata = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test':
        record = submit_once(job, lambda: test_wrapper.spawn(), metadata)
    elif action == 'run':
        if not approve_manifest_scope:
            raise PermissionError('Explicit three-manifest approval required')
        test_body = test_target.read_bytes(); test = json.loads(test_body)
        if (test.get('status') != 'passed' or test.get('code_hashes') != metadata['code_hashes']
                or test.get('image_id') != image.object_id):
            raise PermissionError('Current-image passing Modal tests required')
        metadata.update(approval_basis='User approved proposed three-manifest scope, 11 December2026',
                        maximum_source_bytes=11844, maximum_head_attempts=3, maximum_get_attempts=3)
        record = submit_once(job, lambda: live.spawn(test_body, approved=True), metadata)
    elif action in ('collect', 'collect-test'):
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Unknown historical manifest action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']:
        raise ValueError('Historical manifest remote source mismatch')
    if not testing:
        target.parent.mkdir(parents=True, exist_ok=False)
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: result.get(k) for k in ('status', 'accounting', 'epochs', 'error_type',
                                               'validation_error', 'elapsed_seconds')}), flush=True)
    if result['status'] not in ('passed', 'historical_manifest_review_complete_scientific_gates_open'):
        raise RuntimeError('Manifest review stopped; evidence saved; no automatic retry')
