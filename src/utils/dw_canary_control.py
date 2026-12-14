"""Create-only, <=1MiB canary result transport; no scientific imports."""
import base64
import os
from src.utils.label_diagnosis_control import encode, digest

MAXIMUM = 1048576
NAMES = {'boundary.geojson', '2020.npy', '2022.npy', '2024.npy', 'source-lock.json', 'summary.json'}
SUCCESS = 'paired_dw_pixel_canary_complete_scientific_gates_open'


def pack(receipt, files):
    if not set(files) <= NAMES or (receipt['status'] == SUCCESS and set(files) != NAMES):
        raise ValueError('Canary output contract mismatch')
    receipt = dict(receipt, artifacts={n: dict(bytes=len(b), sha256=digest(b)) for n, b in files.items()})
    if len(encode(receipt))+sum(map(len, files.values())) > MAXIMUM:
        raise ValueError('Canary output cap exceeded')
    return dict(receipt=receipt, files={n: base64.b64encode(b).decode() for n, b in files.items()})


def validate(bundle):
    receipt, encoded = bundle['receipt'], bundle['files']
    if (not set(encoded) <= NAMES or set(encoded) != set(receipt['artifacts'])
            or (receipt['status'] == SUCCESS and set(encoded) != NAMES)):
        raise ValueError('Canary filenames mismatch')
    bodies = {}
    for name, value in encoded.items():
        if len(value) > ((MAXIMUM+2)//3)*4: raise ValueError('Encoded canary artifact too large')
        body = base64.b64decode(value, validate=True); pin = receipt['artifacts'][name]
        if len(body) != pin['bytes'] or digest(body) != pin['sha256']:
            raise ValueError('Canary artifact integrity mismatch')
        bodies[name] = body
    bodies['receipt.json'] = encode(receipt)
    if sum(map(len, bodies.values())) > MAXIMUM: raise ValueError('Canary combined cap exceeded')
    return bodies


def publish(target, bundle):
    bodies = validate(bundle)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir(exist_ok=False)
    for name, body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
