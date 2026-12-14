"""Create-only joint-support bundle; no scientific imports on the local client."""
import base64
import os
from src.utils.label_diagnosis_control import encode,digest

MAXIMUM = 8388608
NAMES = {'source-lock.json','summary.json','sentinel_support_masks.npz'}
SUCCESS = 'joint_support_audit_complete_scientific_gates_open'


def validate(bundle):
    receipt,files = bundle['receipt'],bundle['files']
    if (not set(files) <= NAMES or set(files) != set(receipt['artifacts'])
            or (receipt['status'] == SUCCESS and set(files) != NAMES)):
        raise ValueError('Joint-support output contract mismatch')
    bodies = {}
    for name,value in files.items():
        if len(value) > ((MAXIMUM+2)//3)*4: raise ValueError('Encoded joint output cap exceeded')
        body = base64.b64decode(value,validate=True)
        if dict(bytes=len(body),sha256=digest(body)) != receipt['artifacts'][name]:
            raise ValueError('Joint-support artifact integrity mismatch')
        if name.endswith('.npz') and len(body) > 3145728: raise ValueError('Mask NPZ cap exceeded')
        bodies[name] = body
    bodies['receipt.json'] = encode(receipt)
    if len(bodies['receipt.json']) > 4194304 or sum(map(len,bodies.values())) > MAXIMUM:
        raise ValueError('Joint-support combined output cap exceeded')
    return bodies


def pack(receipt,files):
    receipt = dict(receipt,artifacts={n:dict(bytes=len(b),sha256=digest(b)) for n,b in files.items()})
    bundle = dict(receipt=receipt,files={n:base64.b64encode(b).decode() for n,b in files.items()})
    validate(bundle)
    return bundle


def publish(target,bundle):
    bodies = validate(bundle)
    target.parent.mkdir(parents=True,exist_ok=True); target.mkdir(exist_ok=False)
    for name,body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
