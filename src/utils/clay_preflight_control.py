"""P1 job transport helpers: no credentials, scientific imports or source IO."""
import base64
import hashlib
import json

MAX_OUTPUT = 16777216
MAX_RECEIPT = 2097152
NAMES = {'source-lock.json', 'range-plan.json'}


def encode_json(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def pack_preflight(result, metadata):
    """Bound raw returned artifacts, then bind each to the receipt."""
    receipt = {key: value for key, value in result.items() if key not in ('source_lock', 'range_plan')}
    receipt.update(metadata)
    bodies = {'source-lock.json': encode_json(result.get('source_lock', {})),
              'range-plan.json': encode_json(result.get('range_plan', []))}
    receipt['artifacts'] = {name: {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
                            for name, body in bodies.items()}
    receipt_body = encode_json(receipt)
    if len(receipt_body) > MAX_RECEIPT or sum(map(len, bodies.values()))+len(receipt_body) > MAX_OUTPUT:
        raise ValueError('P1 output cap exceeded')
    return {'receipt': receipt, 'files': {name: base64.b64encode(body).decode() for name, body in bodies.items()}}


def validate_bundle(bundle):
    receipt, files = bundle['receipt'], bundle['files']
    if set(files) != NAMES or set(receipt['artifacts']) != NAMES:
        raise ValueError('Unexpected P1 output file names')
    bodies = {}
    for name, value in files.items():
        # Bound encoding before allocating decoded data.
        if len(value) > ((MAX_OUTPUT+2)//3)*4:
            raise ValueError('Oversized encoded P1 artifact')
        body = base64.b64decode(value, validate=True)
        expected = receipt['artifacts'][name]
        if len(body) != expected['bytes'] or hashlib.sha256(body).hexdigest() != expected['sha256']:
            raise ValueError('P1 artifact transport hash/size mismatch')
        bodies[name] = body
    bodies['receipt.json'] = encode_json(receipt)
    if len(bodies['receipt.json']) > MAX_RECEIPT or sum(map(len, bodies.values())) > MAX_OUTPUT:
        raise ValueError('P1 output cap exceeded')
    return bodies


def publish_bundle(target, bundle):
    """Validate all bytes before exclusive directory/file creation; no overwrite."""
    bodies = validate_bundle(bundle)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.mkdir(exist_ok=False)
    for name, body in bodies.items():
        with (target/name).open('xb') as stream:
            stream.write(body)


def make_client(factory, config_class, *, key_id, application_key):
    if not key_id or not application_key:
        raise PermissionError('Modal B2 credentials required')
    return factory('s3', endpoint_url='https://s3.us-east-005.backblazeb2.com',
        region_name='us-east-005', aws_access_key_id=key_id,
        aws_secret_access_key=application_key,
        config=config_class(signature_version='s3v4', retries={'total_max_attempts': 1, 'mode': 'standard'},
            connect_timeout=15, read_timeout=30, proxies={}, s3={'addressing_style': 'path'}))
