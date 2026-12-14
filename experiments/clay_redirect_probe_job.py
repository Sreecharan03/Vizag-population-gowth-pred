"""CPU-only, approval-gated single ranged-GET metadata diagnostic; never follow."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Probe must use baked current source')

BASE_IMAGE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
image = modal.Image.from_id(BASE_IMAGE).add_local_dir('src', remote_path='/root/vizag/src', copy=True)
app = modal.App('vizag-clay-redirect-metadata', image=image)


@app.function(cpu=0.25, memory=256, timeout=60, retries=0)
def run(approved: bool = False):
    from src.models.clay_redirect_probe import probe_redirect
    return probe_redirect(approved=approved, method='GET')


@app.local_entrypoint()
def main(action: str = 'dry-run', approve_metadata_request: bool = False):
    from src.models.clay_checkpoint import WEIGHT_URL
    from src.models.clay_redirect_probe import MAX_RECEIPT_BYTES
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent
    evidence = root/'results/scientific_design_review/clay-design-1.0.0'
    target = evidence/'get-redirect-metadata-attempt-1.json'
    job = evidence/'get-redirect-metadata-attempt-1-job.json'
    metadata = {'base_image_id': BASE_IMAGE, 'image_id': image.object_id,
        'implementation_sha256': hashlib.sha256((root/'src/models/clay_redirect_probe.py').read_bytes()).hexdigest(),
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if action == 'dry-run':
        print(json.dumps({'url': WEIGHT_URL, 'method': 'GET', 'range': 'bytes=0-0', 'requests': 1,
            'redirects_followed': 0, 'body_reads': 0, 'cpu': 0.25, 'memory_mib': 256,
            'timeout_seconds': 60, 'retries': 0, 'output': str(target)}))
        return
    if target.exists():
        raise FileExistsError('Existing metadata receipt; no repeat/overwrite')
    if action == 'run':
        if not approve_metadata_request:
            raise PermissionError('Separate metadata-only execution approval required')
        record = submit_once(job, lambda: run.spawn(approved=True), metadata)
        print(json.dumps(record), flush=True)
    elif action == 'collect':
        record = json.loads(job.read_text())
    else:
        raise ValueError('Unknown action')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['implementation_sha256'] != record['implementation_sha256']:
        raise ValueError('Remote implementation mismatch')
    write_receipt(target, {**result, **record}, MAX_RECEIPT_BYTES)
    print(json.dumps(result), flush=True)
    if result['status'] != 'redirect_metadata_observed_endpoint_unverified':
        raise RuntimeError('Probe stopped; receipt saved. No automatic retry.')
