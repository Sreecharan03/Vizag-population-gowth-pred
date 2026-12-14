"""Pinned baked inputs for the approved joint-support audit; no network."""
import hashlib
import json
from pathlib import Path
import yaml
from src.labels.sentinel_joint_support import scope_plan
from src.labels.dw_pixel_canary import BOUNDARY

PINS = {'plan.json':'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe',
    'preflight.json':'26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4',
    'prior.json':'9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1',
    'preprocessing.yaml':'9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423'}


def verified(path,pin,maximum=4194304):
    if path.stat().st_size > maximum: raise ValueError('Pinned input size cap exceeded')
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != pin: raise ValueError('Pinned input hash mismatch')
    return body


def load():
    root = Path('/opt/vizag-joint')
    data = {n:(yaml.safe_load(body) if n.endswith('.yaml') else json.loads(body))
        for n,pin in PINS.items() for body in [verified(root/n,pin)]}
    boundary = verified(Path('/opt/vizag-joint-cache/boundary.geojson'),BOUNDARY['sha256'],32768)
    if len(boundary) != BOUNDARY['bytes']: raise ValueError('Boundary byte count mismatch')
    roots = [Path('/opt/vizag-joint-cache/canary'),Path('/opt/vizag-joint-cache/expansion')]
    receipts = [json.loads(verified(roots[0]/'receipt.json',
        '7323b342039a066fa6e7d8104eeac93d2acb05e2f05d5b1a057305584592baa8')),
        json.loads(verified(roots[1]/'receipt.json',
        '5858c87613e16cc59bae4215b2755ae83955ca73190012d2b8e152dd263b9e61'))]
    if (receipts[0]['status'] != 'paired_dw_pixel_canary_complete_scientific_gates_open'
            or receipts[1]['status'] != 'paired_dw_expansion_complete_scientific_gates_open'
            or receipts[1]['metadata_agrees_with_canary'] is not True):
        raise ValueError('Completed compatible DW snapshots required')
    bodies = {}
    for index,case in enumerate(data['plan.json']['selection']['selected']):
        ri = 0 if index == 0 else 1
        for year in (2020,2022,2024):
            name = f'{year}.npy' if ri == 0 else f"{case['grid_id']}_{year}.npy"
            pin = receipts[ri]['artifacts'][name]
            body = verified(roots[ri]/name,pin['sha256'],32768)
            if len(body) != pin['bytes']: raise ValueError('DW cached byte count mismatch')
            bodies[(case['grid_id'],year)] = body
    scope = scope_plan(data['plan.json'],data['preflight.json'],data['prior.json'],data['preprocessing.yaml'])
    return scope,data,boundary,bodies
