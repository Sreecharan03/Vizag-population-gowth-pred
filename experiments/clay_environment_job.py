"""C0 only: isolated source/package environment, no pretrained weights/data."""
import base64
import hashlib
import json
from pathlib import Path
import modal
from src.models.clay_environment import fetch_verified_sources, DIRECT_PINS

SOURCE_ROOT = '/opt/clay-source'
environment_image = (modal.Image.debian_slim(python_version='3.12')
    .uv_pip_install(*[f'{name}=={version}' for name, version in DIRECT_PINS.items()])
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .env({'PYTHONPATH': '/root/vizag:/opt/clay-source', 'HF_HUB_OFFLINE': '1',
          'TRANSFORMERS_OFFLINE': '1', 'HF_HUB_DISABLE_TELEMETRY': '1'})
    .run_function(fetch_verified_sources, args=(SOURCE_ROOT,), timeout=300, cpu=2, memory=8192))
app = modal.App('vizag-clay-environment-c0', image=environment_image)


@app.function(cpu=2, memory=8192, timeout=300, retries=0)
def run():
    from src.models.clay_environment import probe_environment
    receipt, files = probe_environment(SOURCE_ROOT)
    return {'receipt': receipt,
            'files': {name: base64.b64encode(body).decode() for name, body in files.items()}}


@app.local_entrypoint()
def main(action: str = 'run'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent / 'results/scientific_design_review/clay-design-1.0.0'
    target, job = root/'environment-attempt-1', root/'environment-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Existing attempt output; refusing overwrite/repeat')
    if action=='run':
        record = submit_once(job, lambda: run.spawn(), {'image_id': environment_image.object_id,
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
        print(json.dumps(record), flush=True)
    elif action=='collect':
        record = json.loads(job.read_text())
    else:
        raise ValueError('Unknown action')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    receipt = result['receipt']
    receipt.update(image_id=record['image_id'], function_call_id=record['function_call_id'])
    if set(result['files']) != {'dependency-lock.txt', 'encoder-state-schema.json'}:
        raise ValueError('Unexpected artifacts')
    files = {}
    for name, value in result['files'].items():
        body = base64.b64decode(value, validate=True)
        spec = receipt['artifacts'][name]
        if len(body)!=spec['bytes'] or hashlib.sha256(body).hexdigest()!=spec['sha256']:
            raise ValueError('Artifact transport mismatch')
        files[name] = body
    if sum(map(len, files.values()))+len(json.dumps(receipt, indent=2).encode()) > 1048576:
        raise ValueError('Output cap exceeded')
    target.mkdir(parents=True, exist_ok=False)
    for name, body in files.items():
        with (target/name).open('xb') as stream: stream.write(body)
    write_receipt(target/'environment-receipt.json', receipt, 524288)
    print(json.dumps(receipt), flush=True)
    if receipt['status']!='c0_source_environment_passed_checkpoint_unverified':
        raise RuntimeError('C0 failed; saved receipt contains cause; do not resubmit')
