"""Review already saved P1 metadata on Modal; no secret or B2 client."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
BASE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
REFERENCES = {
    'range-plan.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/range-plan.json', '78e4025f646eae361d9435a40c96f8aef56824e3d2e4484a0ad2be442662673c'),
    'receipt.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/receipt.json', 'b4fad6ee9cd4328303ed2ce70a204c903364a9aedbca99d411017fe2b004c4e2'),
    'source-lock.json': ('results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/source-lock.json', '9d5489a0ce8622894f1cb46f222ffd728ae750848128ab16fdbbe244f38009bb'),
    'prior.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4')}
image = (modal.Image.from_id(BASE).add_local_dir('src', remote_path='/root/vizag/src', copy=True)
         .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
for name, (path, _) in REFERENCES.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-p2/'+name, copy=True)
app = modal.App('vizag-clay-saved-range-review', image=image)


@app.function(cpu=2, memory=2048, timeout=300, retries=0)
def review():
    import os
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    from src.datasets.clay_range_review import summarize_ranges
    os.chdir('/root/vizag')
    with deny_outbound_requests() as attempts:
        code = pytest.main(['-q', 'tests/unit/test_clay_range_review.py'])
        if code:
            return {'status': 'synthetic_tests_failed', 'pytest_exit_code': int(code)}
        loaded = {}
        for name, (_, expected) in REFERENCES.items():
            body = (Path('/opt/vizag-p2')/name).read_bytes()
            if hashlib.sha256(body).hexdigest() != expected:
                raise ValueError('Saved P1 metadata hash mismatch')
            loaded[name] = json.loads(body)
        result = summarize_ranges(loaded['source-lock.json'], loaded['range-plan.json'],
                                  loaded['receipt.json'], loaded['prior.json'])
    result.update(outbound_attempts=len(attempts),
                  implementation_sha256=hashlib.sha256(Path('src/datasets/clay_range_review.py').read_bytes()).hexdigest())
    return result


@app.local_entrypoint()
def main(action: str = 'review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target, job = root/'real-image-range-review-attempt-1.json', root/'real-image-range-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing range review; refusing rerun')
    if action == 'review':
        record = submit_once(job, lambda: review.spawn(), {'image_id': image.object_id,
            'implementation_sha256': hashlib.sha256((ROOT/'src/datasets/clay_range_review.py').read_bytes()).hexdigest(),
            'references': {name: pin for name, (_, pin) in REFERENCES.items()}})
    elif action == 'collect': record = json.loads(job.read_text())
    else: raise ValueError('Unknown action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, {**record, **result}, 2097152)
    print(json.dumps({key: value for key, value in result.items() if key != 'sources'}), flush=True)
    if result['status'] != 'saved_p1_range_review_complete_no_pixel_execution':
        raise RuntimeError('Range review stopped; evidence saved; no retry')
