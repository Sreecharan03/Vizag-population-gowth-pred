"""Create-only, bounded A1 output transport. No scientific imports or execution."""
import base64
import hashlib
import json

MAXIMUM = 8*1024*1024
NAMES = {'patch_qc.json', 'embeddings.npz'}


def pack(receipt, bodies):
    if set(bodies) != NAMES or any(not isinstance(raw, bytes) for raw in bodies.values()):
        raise ValueError('Unexpected A1 output artifacts')
    metadata = {name: dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                for name, raw in bodies.items()}
    receipt = dict(receipt, artifacts=metadata)
    bundle = dict(receipt=receipt, files={name: base64.b64encode(raw).decode() for name, raw in bodies.items()})
    validate(bundle)
    return bundle


def validate(bundle):
    receipt, files = bundle['receipt'], bundle['files']
    if set(files) != NAMES or set(receipt['artifacts']) != NAMES:
        raise ValueError('Unapproved A1 output filename')
    bodies = {}
    for name, encoded in files.items():
        if len(encoded) > ((MAXIMUM+2)//3)*4:
            raise ValueError('A1 encoded output cap exceeded')
        raw = base64.b64decode(encoded, validate=True)
        pin = receipt['artifacts'][name]
        if len(raw) != pin['bytes'] or hashlib.sha256(raw).hexdigest() != pin['sha256']:
            raise ValueError('A1 output hash/length mismatch')
        bodies[name] = raw
    bodies['receipt.json'] = (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    if sum(map(len, bodies.values())) > MAXIMUM:
        raise ValueError('A1 combined output exceeds 8 MiB')
    return bodies


def publish(target, bundle):
    import os
    bodies = validate(bundle)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir(exist_ok=False)
    for name, raw in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
