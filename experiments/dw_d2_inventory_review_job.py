"""Offline Modal-only verification of the pinned successful monthly inventory."""
import hashlib
import json
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
REFS = {
    'receipt.json': (PARENT+'d2-monthly-metadata-attempt-2/receipt.json',
        'daec09b19bcde38fd00656bb5faafc9fb753446a564f4f22998846c15b8112f9'),
    'seasonal-acquisitions.json': (PARENT+'d2-monthly-metadata-attempt-2/seasonal-acquisitions.json',
        'b94b6806a73592093bacbdc0ecb7b4dbb41cac9f290efe62c578297778df742c'),
    'selected-date-matches.json': (PARENT+'d2-monthly-metadata-attempt-2/selected-date-matches.json',
        '3119caf7b7163b160d240faa4065be5764e15b368f6238819562e216160c3f70'),
    'source-lock.json': (PARENT+'d2-monthly-metadata-attempt-2/source-lock.json',
        'ced73c7fc7fb312b10c0ce98289cc668c75712b65d47a69d118584b454c2b849'),
    'selected-receipt.json': (PARENT+'d2-metadata-attempt-5/receipt.json',
        '88091ce8febc95c283c06a9630f61de63151f00072d5ccb144838229f3c554a7'),
    'preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe')}
FILES = ('dw_d2_inventory_review_job.py', 'src/labels/dw_inventory_review.py',
    'tests/unit/test_dw_inventory_review.py', 'src/labels/dw_metadata.py',
    'src/labels/dw_monthly_metadata.py', 'src/labels/dw_saved_metadata.py')
image = (modal.Image.from_id('im-ehiXsARU9rC4THnmMVy1VU')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True)
    .add_local_file('dw_d2_inventory_review_job.py', remote_path='/root/vizag/dw_d2_inventory_review_job.py', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-d2-inventory/'+name, copy=True)
app = modal.App('vizag-d2-inventory-evidence-review', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def review():
    import os
    import sys
    import platform
    import pytest
    sys.path.insert(0, '/root/vizag'); os.chdir('/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    from src.labels.dw_inventory_review import review_inventory
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python3.12 required')
    with deny_outbound_requests() as outbound:
        data = {}
        for name, (_, expected) in REFS.items():
            body = (Path('/opt/vizag-d2-inventory')/name).read_bytes()
            if hashlib.sha256(body).hexdigest() != expected: raise ValueError('Inventory evidence hash mismatch')
            data[name] = json.loads(body)
        for name, pin in data['receipt.json']['artifacts'].items():
            if pin['sha256'] != REFS[name][1]: raise ValueError('Inventory artifact binding mismatch')
        code = pytest.main(['-q', 'tests/unit/test_dw_inventory_review.py'])
        result = {'status': 'inventory_review_tests_failed'}
        if code == 0: result = review_inventory(data)
    result.update(pytest_exit_code=int(code), outbound_attempts=len(outbound),
        python=platform.python_version(), code_hashes=hashes(Path('/root/vizag')),
        references={name: pin for name, (_, pin) in REFS.items()})
    if outbound: raise PermissionError('Offline inventory review attempted network IO')
    return result


@app.local_entrypoint()
def main(action: str = 'review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT
    target, job = parent/'d2-inventory-review-attempt-1.json', parent/'d2-inventory-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing review output; no overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'review': record = submit_once(job, lambda: review.spawn(), record)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown inventory review action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']: raise ValueError('Inventory review source mismatch')
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: v for k, v in result.items() if k not in ('scene_details', 'code_hashes', 'references')}), flush=True)
    if result['status'] != 'saved_catalog_inventory_review_complete_identity_gate_closed':
        raise RuntimeError('Inventory review stopped; evidence preserved')
