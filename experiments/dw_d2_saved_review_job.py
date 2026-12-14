"""Offline Modal review of immutable retained D2 metadata; no EE/B2 secrets."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
REFS = {
    'failed.json': ('results/scientific_design_review/clay-design-1.0.0/d2-metadata-attempt-3/receipt.json',
        'c55b6661ba9e76c4ec694007ced0f8828b9c2351555e629d4027772f10475e48'),
    'preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe')}
image = (modal.Image.from_id('im-Qm95to60R1RVvdHPY8WWJd')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-d2-saved/'+name, copy=True)
app = modal.App('vizag-d2-retained-metadata-review', image=image)


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def review():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    from src.labels.dw_saved_metadata import review_saved
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python 3.12 required')
    os.chdir('/root/vizag')
    with deny_outbound_requests() as requests:
        data = {}
        for name, (_, expected) in REFS.items():
            body = (Path('/opt/vizag-d2-saved')/name).read_bytes()
            if hashlib.sha256(body).hexdigest() != expected: raise ValueError('Saved D2 reference hash mismatch')
            data[name] = json.loads(body)
        code = pytest.main(['-q', 'tests/unit/test_dw_saved_metadata.py'])
        result = {'status': 'saved_metadata_review_tests_failed'}
        if code == 0: result = review_saved(data['failed.json'], data['preflight.json'], data['plan.json'])
    result.update(pytest_exit_code=int(code), outbound_attempts=len(requests),
        python=platform.python_version(), references={k: pin for k, (_, pin) in REFS.items()},
        implementation_sha256=hashlib.sha256(Path('src/labels/dw_saved_metadata.py').read_bytes()).hexdigest())
    if requests: raise PermissionError('Saved metadata review attempted outbound request')
    return result


@app.local_entrypoint()
def main(action: str = 'review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target, job = parent/'d2-saved-metadata-review-attempt-1.json', parent/'d2-saved-metadata-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing saved review; no overwrite')
    metadata = dict(image_id=image.object_id, runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if action == 'review': record = submit_once(job, lambda: review.spawn(), metadata)
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Unknown saved review action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, dict(record, **result), 1048576)
    print(json.dumps({k: v for k, v in result.items() if k not in ('scene_results', 'cases_retained')}), flush=True)
    if result['status'] != 'saved_d2_selected_metadata_review_complete_seasonal_gate_open':
        raise RuntimeError('Saved review stopped; evidence preserved')
