"""Broader affected-label regression suite; offline Modal Python 3.12 only."""
import hashlib
import json
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
TESTS = ('tests/unit/test_dw_metadata.py', 'tests/unit/test_dw_monthly_metadata.py',
    'tests/unit/test_dw_inventory_review.py', 'tests/unit/test_dw_saved_metadata.py',
    'tests/unit/test_dynamic_world.py', 'tests/unit/test_durable_review.py')
FILES = TESTS+('dw_d2_regression_job.py', 'src/labels/dw_metadata.py',
    'src/labels/dw_monthly_metadata.py', 'src/labels/dw_inventory_review.py',
    'src/labels/dw_saved_metadata.py', 'src/labels/dynamic_world.py',
    'src/utils/dw_metadata_control.py', 'src/utils/durable_review.py')
image = (modal.Image.from_id('im-1aJa1shsgxTnZ18FBYnbg6')
    .add_local_file('dw_d2_regression_job.py', remote_path='/root/vizag/dw_d2_regression_job.py', copy=True)
    .add_local_file('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        remote_path='/opt/vizag-d2-saved/preflight.json', copy=True)
    .add_local_file('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        remote_path='/opt/vizag-d2-saved/plan.json', copy=True))
app = modal.App('vizag-d2-affected-label-regression', image=image)


def hashes(root):
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def regression():
    import os
    import sys
    import platform
    import importlib.metadata
    import pytest
    sys.path.insert(0, '/root/vizag'); os.chdir('/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python3.12 required')
    for name, pin in [('preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
            ('plan.json', 'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe')]:
        if hashlib.sha256((Path('/opt/vizag-d2-saved')/name).read_bytes()).hexdigest() != pin:
            raise ValueError('Saved evidence fixture hash mismatch')
    with deny_outbound_requests() as outbound:
        code = pytest.main(['-q', *TESTS])
    return dict(status='passed' if code == 0 and not outbound else 'failed',
        pytest_exit_code=int(code), python=platform.python_version(),
        dependencies={name: importlib.metadata.version(name) for name in ('earthengine-api', 'pytest', 'requests')},
        outbound_attempts=len(outbound), b2_reads=0, pixels_requested=0, model_fits=0,
        code_hashes=hashes(Path('/root/vizag')), test_modules=list(TESTS))


@app.local_entrypoint()
def main(action: str = 'test'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target, job = parent/'d2-label-regression-attempt-1.json', parent/'d2-label-regression-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing regression receipt; no overwrite')
    record = dict(image_id=image.object_id, code_hashes=hashes(ROOT))
    if action == 'test': record = submit_once(job, lambda: regression.spawn(), record)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown regression action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']: raise ValueError('Regression code snapshot mismatch')
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: v for k, v in result.items() if k != 'code_hashes'}), flush=True)
    if result['status'] != 'passed': raise RuntimeError('Regression failed; no automatic retry')
