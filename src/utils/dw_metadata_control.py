"""Bounded create-only D2 transport; stdlib only, no local science or secrets."""
import base64
import os
from src.utils.label_diagnosis_control import encode, digest

FILES = {'source-lock.json', 'selected-date-matches.json', 'seasonal-acquisitions.json'}
MAXIMUM = 2097152
MAX_RECEIPT = 1048576
CONTRACTS = {
    'd2_metadata_collected_pixel_gate_closed': FILES,
    'source_lineage_acquisitions_verified_pixel_gate_closed': {'source-lock.json', 'acquisition-lineage.json'},
}


def pack(receipt, artifacts):
    expected = CONTRACTS.get(receipt['status'], set())
    if set(artifacts) != expected: raise ValueError('D2 artifact contract mismatch')
    receipt = dict(receipt, artifacts={name: {'bytes': len(body), 'sha256': digest(body)}
        for name, body in artifacts.items()})
    if len(encode(receipt)) > MAX_RECEIPT or len(encode(receipt))+sum(map(len, artifacts.values())) > MAXIMUM:
        raise ValueError('D2 output cap exceeded')
    return {'receipt': receipt, 'files': {name: base64.b64encode(body).decode() for name, body in artifacts.items()}}


def validate_bundle(bundle):
    receipt, files = bundle['receipt'], bundle['files']
    expected = CONTRACTS.get(receipt['status'], set())
    if set(files) != expected or set(receipt['artifacts']) != expected:
        raise ValueError('D2 bundle filenames mismatch')
    bodies = {}
    for name, value in files.items():
        if len(value) > ((MAXIMUM+2)//3)*4: raise ValueError('D2 encoded payload exceeds cap')
        body = base64.b64decode(value, validate=True); pin = receipt['artifacts'][name]
        if len(body) != pin['bytes'] or digest(body) != pin['sha256']:
            raise ValueError('D2 artifact integrity mismatch')
        bodies[name] = body
    bodies['receipt.json'] = encode(receipt)
    if len(bodies['receipt.json']) > MAX_RECEIPT or sum(map(len, bodies.values())) > MAXIMUM:
        raise ValueError('D2 output cap exceeded')
    return bodies


def publish_bundle(target, bundle):
    bodies = validate_bundle(bundle)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir(exist_ok=False)
    for name, body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
