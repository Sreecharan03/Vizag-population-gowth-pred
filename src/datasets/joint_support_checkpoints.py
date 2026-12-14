"""Exclusive per-scene checkpoints; fsynced manifest commits only complete pairs."""
import hashlib
import json
import os
from pathlib import Path


def save(directory,lock,mask):
    from src.datasets.joint_support_executor import numeric_masks
    numeric_masks(mask)
    count = lock['completed_scenes']
    if type(count) is not int or not 1 <= count <= 24 or len(lock['records']) != count*12 or lock['partial'] is not True:
        raise ValueError('Checkpoint completeness contract mismatch')
    directory = Path(directory)
    files = {f'scene-{count:02d}.npz':mask,
        f'scene-{count:02d}.json':json.dumps(lock,sort_keys=True,allow_nan=False).encode()}
    manifest = dict(completed_scenes=count,files={})
    for name,body in files.items():
        with (directory/name).open('xb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
        manifest['files'][name] = dict(bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
    # Exclusive manifest is the commit marker; interrupted data files are ignored.
    with (directory/f'committed-{count:02d}.json').open('xb') as stream:
        stream.write(json.dumps(manifest,sort_keys=True).encode()); stream.flush(); os.fsync(stream.fileno())
    descriptor = os.open(str(directory),os.O_RDONLY)
    try: os.fsync(descriptor)
    finally: os.close(descriptor)


def recover(directory):
    from src.datasets.joint_support_executor import numeric_masks
    directory = Path(directory)
    for count in range(24,0,-1):
        marker = directory/f'committed-{count:02d}.json'
        if not marker.exists(): continue
        if marker.stat().st_size > 4096: raise ValueError('Checkpoint marker cap exceeded')
        manifest = json.loads(marker.read_bytes())
        expected = {f'scene-{count:02d}.npz',f'scene-{count:02d}.json'}
        if manifest['completed_scenes'] != count or set(manifest['files']) != expected:
            raise ValueError('Checkpoint manifest identity mismatch')
        bodies = {}
        for name,pin in manifest['files'].items():
            target = directory/name
            if target.stat().st_size > 3145728: raise ValueError('Checkpoint file cap exceeded')
            body = target.read_bytes()
            if dict(bytes=len(body),sha256=hashlib.sha256(body).hexdigest()) != pin:
                raise ValueError('Checkpoint hash mismatch')
            bodies[name] = body
        numeric_masks(bodies[f'scene-{count:02d}.npz'])
        lock = json.loads(bodies[f'scene-{count:02d}.json'])
        if lock['completed_scenes'] != count or len(lock['records']) != count*12 or lock['partial'] is not True:
            raise ValueError('Checkpoint lock completeness mismatch')
        return dict(completed_scenes=count,scientific_completion=False), {
            'source-lock.json':bodies[f'scene-{count:02d}.json'],
            'sentinel_support_masks.npz':bodies[f'scene-{count:02d}.npz']}
    return dict(completed_scenes=0,scientific_completion=False),{}
