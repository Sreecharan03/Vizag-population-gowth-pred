"""Resolve Modal's overlaid package metadata in the existing C0 image, no encoder."""
import hashlib
import json
from pathlib import Path
import modal

IMAGE_ID = 'im-3C6XhG1n2xPXj7jdBiWgU4'
app = modal.App('vizag-clay-c0-package-resolution')


@app.function(image=modal.Image.from_id(IMAGE_ID), cpu=2, memory=8192,
              timeout=300, retries=0)
def resolve():
    import importlib.metadata as metadata
    import re
    import idna
    import typing_extensions
    from src.models.clay_environment import DIRECT_PINS, deny_outbound_requests
    with deny_outbound_requests() as attempts:
        groups = {}
        for dist in metadata.distributions():
            name = re.sub(r'[-_.]+', '-', dist.metadata['Name']).lower()
            groups.setdefault(name, []).append({'version': dist.version,
                                                'location': str(dist.locate_file(''))})
        selected = {name: metadata.version(name) for name in sorted(groups)}
        for name, expected in DIRECT_PINS.items():
            if metadata.version(name).split('+')[0] != expected:
                raise ValueError('Direct package changed')
        if idna.__version__ != selected['idna']:
            raise ValueError('idna module and selected metadata disagree')
        if attempts:
            raise PermissionError('Unexpected connection attempt')
    body = ''.join(f'{name}=={version}\n' for name, version in selected.items())
    return {'status': 'c0_package_resolution_recorded', 'image_id': IMAGE_ID,
            'model_fits': 0, 'encoder_invocations': 0, 'weight_bytes': 0,
            'b2_reads': 0, 'b2_writes': 0, 'selected_versions': selected,
            'duplicate_metadata': {k:v for k,v in groups.items() if len(v)>1},
            'runtime_modules': {'idna': idna.__file__, 'typing_extensions': typing_extensions.__file__},
            'requirements': body,
            'requirements_sha256': hashlib.sha256(body.encode()).hexdigest(),
            'limitation': 'Resolved version inventory; image ID is the tested environment, not a wheel-hash lock'}


@app.local_entrypoint()
def main():
    from src.utils.review_receipt import write_receipt
    output = Path(__file__).resolve().parent / 'results/scientific_design_review/clay-design-1.0.0/environment-resolution.json'
    if output.exists():
        raise FileExistsError('Resolution receipt exists; refusing repeat')
    result = resolve.remote()
    write_receipt(output, result, 1048576)
    print(json.dumps(result), flush=True)
