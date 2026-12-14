"""Create-only bounded expansion transport; standard library only."""
import base64
import os
import re
from src.utils.label_diagnosis_control import encode, digest

MAXIMUM = 2097152
SUCCESS = 'paired_dw_expansion_complete_scientific_gates_open'


def allowed(name):
    return name in ('summary.json','source-lock.json') or bool(re.fullmatch(
        r'EPSG32644_E\d+_N\d+_(2020|2022|2024)\.npy', name))


def validate(bundle):
    receipt, files = bundle['receipt'], bundle['files']
    if set(files) != set(receipt['artifacts']) or any(not allowed(n) for n in files):
        raise ValueError('Expansion artifact names mismatch')
    if receipt['status'] == SUCCESS and (len(files) != 35 or 'summary.json' not in files or 'source-lock.json' not in files):
        raise ValueError('Expansion success output contract mismatch')
    bodies = {}
    for name, value in files.items():
        if len(value) > ((MAXIMUM+2)//3)*4: raise ValueError('Expansion encoded cap exceeded')
        body = base64.b64decode(value, validate=True)
        if receipt['artifacts'][name] != dict(bytes=len(body), sha256=digest(body)):
            raise ValueError('Expansion artifact integrity mismatch')
        if name.endswith('.npy') and len(body) > 32768: raise ValueError('Pixel cap exceeded')
        bodies[name] = body
    bodies['receipt.json'] = encode(receipt)
    if sum(map(len,bodies.values())) > MAXIMUM: raise ValueError('Expansion output cap exceeded')
    return bodies


def pack(receipt, files):
    receipt = dict(receipt, artifacts={n: dict(bytes=len(b),sha256=digest(b)) for n,b in files.items()})
    bundle = dict(receipt=receipt, files={n:base64.b64encode(b).decode() for n,b in files.items()})
    validate(bundle)
    return bundle


def publish(target, bundle):
    bodies = validate(bundle)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.mkdir(exist_ok=False)
    for name,body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
