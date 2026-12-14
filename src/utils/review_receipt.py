"""Small JSON control-plane helpers; no dataset or scientific imports."""
import hashlib
import json
import base64


def receipt_target(root, config):
    root = root.resolve()
    target = (root / config['receipt']).resolve()
    if not target.is_relative_to(root) or target.exists():
        raise FileExistsError('Unsafe or existing receipt: refusing remote execution')
    return target


def write_receipt(target, result, maximum_bytes):
    body = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if len(body) > maximum_bytes:
        raise ValueError('Receipt exceeds approved size')
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(body)


def load_references(root, config):
    documents = []
    for name in ('prior_receipt', 'storage_receipt'):
        path = (root / config[name]).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError('Unsafe reference path')
        body = path.read_bytes()
        if hashlib.sha256(body).hexdigest() != config[name + '_sha256']:
            raise ValueError('Local historical receipt hash mismatch')
        documents.append(json.loads(body))
    historical = {}
    def walk(node):
        if isinstance(node, dict):
            if all(k in node for k in ('key', 'bytes', 'sha256', 'version_id')):
                identity = {k: node[k] for k in ('key', 'bytes', 'sha256', 'version_id')}
                if node['key'] in historical and historical[node['key']] != identity:
                    raise ValueError('Conflicting historical identities')
                historical[node['key']] = identity
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(documents[1])
    return documents[0]['sources'], historical


def write_panel_bundle(target, result, config):
    if target.exists(): raise FileExistsError('Panel output already exists')
    entries = result['receipt']['cells']
    expected = {item['panel']:item for item in entries}
    if len(entries) != config['expected_cells'] or len(expected) != len(entries) or set(expected) != set(result['images']):
        raise ValueError('Panel output schema mismatch')
    payloads = {}
    for name, value in result['images'].items():
        if not name.endswith('.png') or any(c in name for c in ('/', '\\', ':')):
            raise ValueError('Unsafe panel filename')
        body = base64.b64decode(value,validate=True)
        if len(body) != expected[name]['bytes'] or hashlib.sha256(body).hexdigest() != expected[name]['sha256']:
            raise ValueError('Panel transport integrity mismatch')
        payloads[name] = body
    receipt = (json.dumps(result['receipt'],indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    if (len(receipt) > config['maximum_receipt_bytes']
            or len(receipt)+sum(map(len,payloads.values())) > config['maximum_output_bytes']):
        raise ValueError('Output bundle exceeds cap')
    target.mkdir(parents=True,exist_ok=False)
    for name,body in payloads.items():
        with (target/name).open('xb') as stream: stream.write(body)
    with (target/'patch-review-receipt.json').open('xb') as stream: stream.write(receipt)
