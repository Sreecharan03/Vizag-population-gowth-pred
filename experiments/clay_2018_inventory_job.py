"""Offline 2018 metadata inventory on Modal; no live/B2/weight entrypoint."""
import hashlib
import json
import os
from pathlib import Path

import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT/'results/scientific_design_review/clay-2018-admission-1.0.0'
REFS = {
    'audit': ('results/phase3/storage_audit.json', 'd479185ce1f4204b71574f9aa8a9d3c679c81b38793a5e24fd8dc82a362e2f8e'),
    'archive': ('results/phase3/archive_completion.json', 'c5bff3ce9f5c9eda92bf0e7f01f310f1e65b19443e3876662bbb2f078d8df7a8'),
    'grid': ('results/phase4/grid/contract-4.1.0/analysis_grid_manifest.contract-4.1.0.json', 'e91a5e855a61b14c3d6a51affce5f908d2afc0a1df7252c84fa3816b57057ccd')}
FILES = ('src/datasets/clay_2018_inventory.py', 'tests/unit/test_clay_2018_inventory.py', 'clay_2018_inventory_job.py')
image = modal.Image.from_id('im-TGlOJac6DqrJQP0fIcLfBn').env({'CLAY_2018_INVENTORY_FIXTURES': '/opt/vizag-2018-inventory'})
for name, (local, pin) in REFS.items():
    if modal.is_local() and hashlib.sha256((ROOT/local).read_bytes()).hexdigest() != pin:
        raise ValueError('Local saved-metadata reference drift')
    image = image.add_local_file(local, remote_path='/opt/vizag-2018-inventory/'+name, copy=True)
for name in FILES:
    image = image.add_local_file(name, remote_path='/root/vizag/'+name, copy=True)
app = modal.App('vizag-clay-2018-saved-inventory', image=image)


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def inventory(pins: dict):
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    from src.datasets.clay_2018_inventory import load_inventory
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'):
        raise ValueError('Python3.12 required')
    for name, pin in pins.items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != pin:
            raise ValueError('Baked implementation mismatch')
    class Outcomes:
        def __init__(self): self.rows = []
        def pytest_runtest_logreport(self, report):
            if report.when == 'call' or report.failed or report.skipped:
                self.rows.append(dict(nodeid=report.nodeid, phase=report.when, outcome=report.outcome))
    outcomes = Outcomes()
    with deny_outbound_requests() as attempts:
        code = int(pytest.main(['-q', '-rfEs', '-p', 'no:cacheprovider',
            'tests/unit/test_clay_2018_inventory.py', 'tests/unit/test_clay_range_plan.py',
            'tests/unit/test_clay_adapter.py'], plugins=[outcomes]))
        if code or not outcomes.rows or any(row['outcome'] != 'passed' for row in outcomes.rows):
            return dict(status='tests_failed', pytest_exit_code=code, b2_requests=0, model_fits=0,
                        code_hashes=pins, outbound_attempts=len(attempts), tests=outcomes.rows)
        raw = {name: (Path('/opt/vizag-2018-inventory')/name).read_bytes() for name in REFS}
        result = load_inventory(raw['audit'], raw['archive'], raw['grid'], grid_sha256=REFS['grid'][1])
    if attempts:
        raise PermissionError('Offline inventory attempted outbound access')
    result.update(code_hashes=pins, reference_pins={n: p for n, (_, p) in REFS.items()},
                  pytest_exit_code=code, outbound_attempts=len(attempts), image_id=image.object_id,
                  python=platform.python_version(), secrets_attached=False,
                  tests=outcomes.rows, passed_tests=len(outcomes.rows))
    return result


@app.local_entrypoint()
def main(action: str = 'inventory'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    target, job = OUTPUT/'saved-inventory-attempt-1.json', OUTPUT/'saved-inventory-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Occupied 2018 inventory receipt; no rerun/overwrite')
    if action == 'inventory':
        pins = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES}
        record = submit_once(job, lambda: inventory.spawn(pins), dict(profile='sankar132095', environment='main'))
    elif action == 'collect':
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Inventory/collect only; no live execution entrypoint')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, {**record, **result}, 1048576)
    print(json.dumps({k: v for k, v in result.items() if k not in ('sources', 'code_hashes')}), flush=True)
    if result['status'] != 'saved_2018_identity_inventory_complete_no_live_admission':
        raise RuntimeError('Offline inventory failed; saved evidence; no automatic retry')
