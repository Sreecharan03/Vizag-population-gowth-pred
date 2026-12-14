"""Offline package inventory of the cached decoder image (A1 environment step 1).

  MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run clay_env_inventory_job.py

Reads installed-distribution metadata only inside im-0HKeyu8VKFQxGQdRwkRQ2K (the
image whose rasterio/boto3/shapely stack passed the 114-test transport regression).
No B2/EE, secrets, weights, package installs or fitting; sockets denied while
reading metadata. Create-only receipt + durable job record.
"""
import hashlib
import json
import os
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
SOURCE_IMAGE = 'im-0HKeyu8VKFQxGQdRwkRQ2K'
OUT = ROOT/'results/scientific_design_review/clay-acceptance-1.0.0'
app = modal.App('vizag-clay-a1-env-inventory')


@app.function(image=modal.Image.from_id(SOURCE_IMAGE), cpu=1, memory=1024, timeout=120, retries=0)
def inventory():
    import importlib.metadata as metadata
    import platform
    import re
    import socket
    attempts = []
    original = socket.socket.connect, socket.socket.connect_ex, socket.create_connection
    def reject(*args, **kwargs):
        attempts.append('blocked'); raise PermissionError('offline inventory')
    socket.socket.connect = socket.socket.connect_ex = socket.create_connection = reject
    try:
        groups = {}
        for dist in metadata.distributions():
            name = re.sub(r'[-_.]+', '-', dist.metadata['Name']).lower()
            groups.setdefault(name, set()).add(dist.version)
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.create_connection = original
    selected = {name: sorted(versions) for name, versions in sorted(groups.items())}
    body = ''.join(f'{n}=={v[0]}\n' for n, v in selected.items() if len(v) == 1)
    return dict(status='inventory_recorded', source_image_id=SOURCE_IMAGE,
        python=platform.python_version(), distributions=selected,
        duplicate_metadata={n: v for n, v in selected.items() if len(v) > 1},
        requirements_sha256=hashlib.sha256(body.encode()).hexdigest(),
        outbound_attempts=len(attempts), b2_requests=0, secrets_attached=False,
        weights_downloaded=0, model_fits=0)


@app.local_entrypoint()
def main(action: str = 'run'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    if (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
        raise PermissionError('Run with MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main')
    target = OUT/'decoder-image-inventory-attempt-1.json'
    job = OUT/'decoder-image-inventory-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Existing inventory receipt; no overwrite')
    if action == 'run':
        record = submit_once(job, lambda: inventory.spawn(), dict(source_image_id=SOURCE_IMAGE,
            runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            profile='sankar132095', environment='main', b2_requests_authorized=0))
    elif action == 'collect':
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Unknown action')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, dict(record, **result), 262144)
    print(json.dumps({k: result[k] for k in ('status', 'python', 'outbound_attempts', 'duplicate_metadata')}), flush=True)
    if result['status'] != 'inventory_recorded' or result['outbound_attempts']:
        raise RuntimeError('Inventory failed; receipt saved; no retry')
