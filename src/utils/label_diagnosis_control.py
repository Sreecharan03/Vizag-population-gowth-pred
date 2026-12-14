"""D0 create-only transport; stdlib only, safe on the local control plane."""
import base64
import hashlib
import json
import os

OUTPUTS = {'source-lock.json', 'diagnosis-epochs.parquet', 'diagnosis-cells.parquet',
           'diagnosis-trajectories.parquet', 'diagnosis-summary.json'}
MAX_OUTPUT = 16777216
MAX_RECEIPT = 2097152


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def digest(body):
    return hashlib.sha256(body).hexdigest()


def pack(receipt, bodies):
    if receipt['status'] == 'd0_complete_scientific_gates_open':
        if set(bodies) != OUTPUTS:
            raise ValueError('D0 output contract mismatch')
    elif bodies:
        raise ValueError('Failed D0 must not expose partial successful artifacts')
    receipt = dict(receipt, artifacts={name: {'bytes': len(body), 'sha256': digest(body)}
        for name, body in bodies.items()})
    if len(encode(receipt)) > MAX_RECEIPT or len(encode(receipt))+sum(map(len, bodies.values())) > MAX_OUTPUT:
        raise ValueError('D0 output size cap exceeded')
    return {'receipt': receipt, 'files': {name: base64.b64encode(body).decode() for name, body in bodies.items()}}


def validate_bundle(bundle):
    receipt, encoded = bundle['receipt'], bundle['files']
    expected = OUTPUTS if receipt['status'] == 'd0_complete_scientific_gates_open' else set()
    if set(encoded) != expected or set(receipt['artifacts']) != expected:
        raise ValueError('D0 bundle filename mismatch')
    bodies = {}
    for name, value in encoded.items():
        if len(value) > ((MAX_OUTPUT+2)//3)*4:
            raise ValueError('D0 encoded artifact too large')
        body = base64.b64decode(value, validate=True)
        pin = receipt['artifacts'][name]
        if len(body) != pin['bytes'] or digest(body) != pin['sha256']:
            raise ValueError('D0 transport integrity mismatch')
        bodies[name] = body
    bodies['receipt.json'] = encode(receipt)
    if len(bodies['receipt.json']) > MAX_RECEIPT or sum(map(len, bodies.values())) > MAX_OUTPUT:
        raise ValueError('D0 bundle size cap exceeded')
    return bodies


def publish_bundle(target, bundle):
    bodies = validate_bundle(bundle)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir(exist_ok=False)
    for name, body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
