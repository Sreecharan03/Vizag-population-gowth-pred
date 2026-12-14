"""C1 guards. No network, torch import or execution at module import time."""
from collections.abc import Mapping
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
import urllib.request

BASE_IMAGE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
WEIGHT_BYTES = 5158764629
WEIGHT_SHA = '21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0'
WEIGHT_URL = ('https://huggingface.co/made-with-clay/Clay/resolve/'
              '70200ebcccdf67bf2a0cb9984c77ddee26c10ed2/v1.5/clay-v1.5.ckpt')
SCHEMA_SHA = 'bf1d0846a8feff6c8443719c2bc919e2308263ac6bf11a786558d93a76f5cb79'
PREFIX = 'model.encoder.'
# No prefix-wide exception: reviewed permission is an exact pinned key set.
APPROVED_UNUSED_PREFIXES = ()
REVIEWED_RECEIPT_SHA = 'f97e5dde24bf8375e436a80285480672431b122c0719c2b3f79b47912220dbb1'
STORAGE_HOSTS = frozenset({'huggingface.co', 'cdn-lfs.huggingface.co',
    'cdn-lfs-us-1.huggingface.co', 'cdn-lfs-eu-1.huggingface.co',
    'cas-bridge.xethub.hf.co', 'us.gcp.cdn.hf.co', 'us.aws.cdn.hf.co'})


class RedirectPolicyError(PermissionError):
    """Only a safe reason code and endpoint metadata, never signed URL text."""
    def __init__(self, details):
        self.details = details
        super().__init__('Checkpoint redirect policy rejected: '+details['reason'])


def assess_transfer_url(url):
    """Same endpoint rules, with sanitized diagnostic evidence for every result."""
    result = {'allowed': False, 'reason': 'url_parse_error',
              'url_sha256': hashlib.sha256(url.encode()).hexdigest()}
    try:
        parts = urlsplit(url)
        host = parts.hostname
        safe_host = (host if host and len(host) <= 253 and
                     re.fullmatch(r'[a-z0-9]+(?:[a-z0-9.-]*[a-z0-9])?', host) else None)
        result.update(scheme=parts.scheme if parts.scheme in ('https', 'http') else 'other',
            hostname=safe_host, credentials_present=parts.username is not None or parts.password is not None,
            fragment_present=bool(parts.fragment))
        try:
            port = parts.port
        except ValueError:
            result.update(port=None, reason='invalid_port')
            return result
        result['port'] = port
        if parts.scheme != 'https': result['reason'] = 'scheme_not_https'
        elif host not in STORAGE_HOSTS: result['reason'] = 'host_not_allowed'
        elif result['credentials_present']: result['reason'] = 'credentials_present'
        elif port not in (None, 443): result['reason'] = 'port_not_443'
        elif parts.fragment: result['reason'] = 'fragment_present'
        else: result.update(allowed=True, reason='allowed')
    except ValueError:
        pass
    return result


def validate_transfer_url(url):
    details = assess_transfer_url(url)
    if not details['allowed']:
        raise RedirectPolicyError(details)
    return url


class BoundedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        super().__init__()
        self.visited = {WEIGHT_URL}
        self.count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_transfer_url(newurl)
        if code not in (301, 302, 303, 307, 308) or newurl in self.visited or self.count >= 4:
            raise PermissionError('Checkpoint redirect loop/count/status rejected')
        self.count += 1
        self.visited.add(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def stream_verified(response, target, expected_bytes, expected_sha, progress):
    """One body, no retry/resume, create-only; retain partial files on failure."""
    if response.status != 200:
        raise ValueError('Checkpoint response must be 200')
    length = response.headers.get('Content-Length')
    if length is None or int(length) != expected_bytes:
        raise ValueError('Checkpoint Content-Length missing or mismatched')
    if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
        raise ValueError('Encoded checkpoint body rejected')
    digest = hashlib.sha256()
    progress['weight_bytes_received'] = 0
    with Path(target).open('xb') as output:
        while progress['weight_bytes_received'] < expected_bytes:
            chunk = response.read(min(1048576, expected_bytes-progress['weight_bytes_received']))
            if not chunk:
                raise ValueError('Truncated checkpoint body')
            progress['weight_bytes_received'] += len(chunk)
            if progress['weight_bytes_received'] > expected_bytes:
                raise ValueError('Checkpoint payload ceiling exceeded')
            digest.update(chunk)
            output.write(chunk)
    # No extra byte is requested beyond the approved payload ceiling.
    progress['weight_sha256'] = digest.hexdigest()
    if digest.hexdigest() != expected_sha:
        raise ValueError('Checkpoint SHA256 mismatch; loading prohibited')
    progress['weight_verified'] = True


def download_checkpoint(target, progress):
    redirect = BoundedRedirect()
    # Disable ambient HTTP proxies: a proxy is not an approved storage endpoint.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), redirect)
    request = urllib.request.Request(WEIGHT_URL, headers={'Accept-Encoding': 'identity'})
    with opener.open(request, timeout=60) as response:
        validate_transfer_url(response.geturl())
        stream_verified(response, target, WEIGHT_BYTES, WEIGHT_SHA, progress)
    progress['redirect_count'] = redirect.count


def read_pinned_schema(body):
    if hashlib.sha256(body).hexdigest() != SCHEMA_SHA:
        raise ValueError('C0 schema hash mismatch')
    schema = json.loads(body)
    if not isinstance(schema, dict) or len(schema) != 265:
        raise ValueError('C0 schema key count mismatch')
    return schema


def tensor_schema(state):
    return {key: {'shape': list(value.shape), 'dtype': str(value.dtype)}
            for key, value in state.items()}


def read_reviewed_unused(body):
    """Bind an encoder-only exception to the already measured exact checkpoint."""
    if hashlib.sha256(body).hexdigest() != REVIEWED_RECEIPT_SHA:
        raise ValueError('Reviewed checkpoint inventory receipt hash mismatch')
    receipt = json.loads(body)
    if (receipt['status'] != 'c1_restricted_inventory_requires_review'
            or receipt['weight_verified'] is not True
            or receipt['weight_sha256'] != WEIGHT_SHA
            or receipt['weight_bytes_received'] != WEIGHT_BYTES
            or receipt['schema_sha256'] != SCHEMA_SHA
            or receipt['encoder_state_keys'] != 265):
        raise ValueError('Reviewed inventory identities do not match checkpoint contract')
    keys = receipt['unused_keys']
    if (len(keys) != 410 or len(set(keys)) != 410 or keys != sorted(keys)
            or {prefix: sum(k.startswith(prefix+'.') for k in keys)
                for prefix in ('model.decoder', 'model.proj', 'model.teacher')}
                != {'model.decoder': 65, 'model.proj': 2, 'model.teacher': 343}):
        raise ValueError('Reviewed inventory membership/count mismatch')
    return frozenset(keys)


def inspect_state(checkpoint, expected, torch, reviewed_unused=None):
    """Restricted object already loaded; inspect all tensors before strict load."""
    if not isinstance(checkpoint, Mapping) or not isinstance(checkpoint.get('state_dict'), Mapping):
        raise ValueError('Exactly one top-level state_dict mapping required')
    state = checkpoint['state_dict']
    if not state or any(not isinstance(k, str) or not isinstance(v, torch.Tensor)
                        for k, v in state.items()):
        raise ValueError('State dict must contain only named tensors')
    encoder = {k[len(PREFIX):]: v for k, v in state.items() if k.startswith(PREFIX)}
    if tensor_schema(encoder) != expected:
        raise ValueError('Encoder keys/shapes/dtypes do not match pinned schema')
    if any(not torch.isfinite(v).all().item() for v in encoder.values()):
        raise ValueError('Nonfinite encoder parameters rejected')
    unused = sorted(k for k in state if not k.startswith(PREFIX))
    allowed = frozenset() if reviewed_unused is None else reviewed_unused
    inventory = {'checkpoint_top_level_keys': sorted(str(k) for k in checkpoint),
        'encoder_state_keys': len(encoder), 'unused_keys': unused,
        'unused_prefixes': sorted({'.'.join(k.split('.')[:2]) for k in unused}),
        'unapproved_unused_keys': sorted(set(unused)-allowed),
        'missing_reviewed_unused_keys': sorted(allowed-set(unused))}
    # Bound inventory before a remote result can become unbounded.
    if len(json.dumps(inventory).encode()) > 524288:
        raise ValueError('Checkpoint inventory exceeds receipt cap')
    return encoder, inventory


def strict_load(encoder, checkpoint, expected, torch, reviewed_unused=None):
    state, inventory = inspect_state(checkpoint, expected, torch, reviewed_unused)
    if inventory['unapproved_unused_keys'] or inventory['missing_reviewed_unused_keys']:
        return inventory, False
    if tensor_schema(encoder.state_dict()) != expected:
        raise ValueError('Constructed encoder differs from pinned C0 schema')
    encoder.load_state_dict(state, strict=True)
    return inventory, True


def restricted_load(path, torch):
    # Intentionally no exception fallback or torch.serialization.add_safe_globals.
    return torch.load(path, weights_only=True, map_location='cpu')


def driver_version(run=None):
    """Worker-local driver evidence, no network or CUDA allocation."""
    import re
    import subprocess
    if run is None:
        run = subprocess.run
    result = run(['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader'],
                 check=True, capture_output=True, text=True, timeout=10)
    version = result.stdout.strip()
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)+', version):
        raise ValueError('Exactly one numeric GPU driver version required')
    return version


def validate_output(result, count, torch):
    encoded, unmasked, masked, mask = result
    identity = torch.arange(256, device=encoded.device).expand(count, 256)
    if (list(encoded.shape) != [count, 257, 1024]
            or encoded.dtype != torch.float32 or not torch.isfinite(encoded).all()
            or not torch.equal(unmasked, identity) or masked.numel() != 0
            or list(mask.shape) != [count, 256] or torch.count_nonzero(mask) != 0):
        raise ValueError('Output shape/dtype/finiteness/token/mask gate failed')
    return encoded


def check_equivalence(outputs, torch):
    if len(outputs) != 6:
        raise ValueError('Exactly six forward outputs required')
    for index, output in enumerate(outputs):
        count = 1 if index < 4 else 2
        if (list(output.shape) != [count, 257, 1024]
                or output.dtype != torch.float32 or not torch.isfinite(output).all()):
            raise ValueError('Equivalence inputs have invalid shape/dtype/values')
    pairs = [(0, 1), (2, 3), (4, 5)]
    differences = {}
    for a, b in pairs:
        differences[f'repeat_{a}_{b}'] = (outputs[a]-outputs[b]).abs().max().item()
        if not torch.allclose(outputs[a], outputs[b], atol=1e-5, rtol=1e-5):
            raise ValueError('Repeated output disagreement')
    for single, index in ((0, 0), (2, 1)):
        for batch in (4, 5):
            candidate = outputs[batch][index:index+1]
            differences[f'single_{single}_batch_{batch}'] = (outputs[single]-candidate).abs().max().item()
            if not torch.allclose(outputs[single], candidate, atol=1e-5, rtol=1e-5):
                raise ValueError('Single/batch output disagreement')
    differences['zero_ramp'] = (outputs[0]-outputs[2]).abs().max().item()
    if differences['zero_ramp'] <= 1e-6:
        raise ValueError('Input sensitivity gate failed')
    return differences


def probe_checkpoint(schema_body, approved=False, source_root=None, reviewed_receipt_body=None):
    """Real execution ONLY after explicit scope approval; no project inputs."""
    if approved is not True:
        raise PermissionError('C1 weight transfer approval is required')
    import platform
    import tempfile
    import time
    from src.models.clay_environment import (DIRECT_PINS, SOURCES,
        deny_outbound_requests, validate_source_payload)
    import importlib.metadata
    receipt = {'status': 'c1_failed', 'stage': 'C1', 'weight_bytes_received': 0,
        'weight_verified': False, 'b2_reads': 0, 'b2_writes': 0, 'model_fits': 0,
        'project_data_bytes': 0, 'forward_invocations': 0, 'base_image_id': BASE_IMAGE,
        'weight_url': WEIGHT_URL, 'expected_weight_bytes': WEIGHT_BYTES,
        'expected_weight_sha256': WEIGHT_SHA, 'schema_sha256': SCHEMA_SHA,
        'reviewed_inventory_sha256': (None if reviewed_receipt_body is None else
            hashlib.sha256(reviewed_receipt_body).hexdigest()),
        'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    started = time.monotonic()
    try:
        receipt['gate'] = 'pinned_schema_environment_sources'
        schema = read_pinned_schema(schema_body)
        reviewed_unused = (None if reviewed_receipt_body is None
                           else read_reviewed_unused(reviewed_receipt_body))
        receipt['reviewed_inventory_sha256'] = (None if reviewed_unused is None else REVIEWED_RECEIPT_SHA)
        receipt['reviewed_unused_key_count'] = 0 if reviewed_unused is None else len(reviewed_unused)
        if platform.python_version_tuple()[:2] != ('3', '12'):
            raise ValueError('Python 3.12 required')
        for name, version in DIRECT_PINS.items():
            if importlib.metadata.version(name).split('+')[0] != version:
                raise ValueError('Direct dependency mismatch: '+name)
        for name in SOURCES:
            validate_source_payload(name, (Path(source_root)/name).read_bytes())
        import torch
        receipt['gate'] = 'approved_cuda_device'
        if not torch.cuda.is_available() or 'L4' not in torch.cuda.get_device_name(0):
            raise ValueError('Approved L4 CUDA device unavailable')
        receipt.update(python=platform.python_version(), torch=torch.__version__,
            cuda_build=torch.version.cuda, gpu=torch.cuda.get_device_name(0),
            cudnn=torch.backends.cudnn.version(), cuda_driver=driver_version())
        # Lifetime-scoped worker scratch; no explicit deletion or persistent Volume.
        scratch = Path(tempfile.mkdtemp(prefix='clay-c1-'))
        path = scratch/'clay-v1.5.ckpt'
        receipt['gate'] = 'bounded_checkpoint_transfer_and_hash'
        download_checkpoint(path, receipt)
        with deny_outbound_requests() as attempts:
            receipt['gate'] = 'restricted_weights_only_load'
            checkpoint = restricted_load(path, torch)
            receipt['gate'] = 'encoder_schema_and_unused_key_inventory'
            state, inventory = inspect_state(checkpoint, schema, torch, reviewed_unused)
            receipt.update(inventory)
            if inventory['unapproved_unused_keys'] or inventory['missing_reviewed_unused_keys']:
                receipt['status'] = 'c1_restricted_inventory_requires_review'
            else:
                receipt['gate'] = 'strict_encoder_load'
                from claymodel.model import Encoder
                torch.set_num_threads(2)
                torch.set_float32_matmul_precision('highest')
                torch.backends.cuda.matmul.allow_tf32 = False
                torch.backends.cudnn.allow_tf32 = False
                torch.use_deterministic_algorithms(True)
                encoder = Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024,
                    depth=24, heads=16, dim_head=64, mlp_ratio=4).eval()
                encoder.requires_grad_(False)
                _, loaded = strict_load(encoder, checkpoint, schema, torch, reviewed_unused)
                if not loaded:
                    raise ValueError('Exact inventory permission gate refused strict encoder load')
                receipt['strict_encoder_load_passed'] = True
                del state, checkpoint
                encoder = encoder.cuda()
                zero = torch.zeros(1, 6, 128, 128, device='cuda')
                ramp = torch.linspace(-1., 1., 6*128*128, device='cuda').reshape_as(zero)
                outputs = []
                receipt['gate'] = 'six_synthetic_forwards'
                with torch.inference_mode():
                    for pixels in (zero, zero, ramp, ramp,
                                   torch.cat((zero, ramp)), torch.cat((zero, ramp))):
                        n = len(pixels)
                        cube = {'pixels': pixels, 'time': torch.zeros(n, 4, device='cuda'),
                            'latlon': torch.zeros(n, 4, device='cuda'),
                            'waves': torch.tensor([.493,.560,.665,.842,1.61,2.19], device='cuda'),
                            'gsd': torch.tensor(10., device='cuda')}
                        receipt['forward_invocations'] += 1
                        outputs.append(validate_output(encoder(cube), n, torch).cpu())
                    receipt['gate'] = 'repeat_batch_and_sensitivity_equivalence'
                    receipt['differences'] = check_equivalence(outputs, torch)
                if any(p.requires_grad or p.grad is not None for p in encoder.parameters()):
                    raise ValueError('Gradient gate failed')
                receipt['status'] = 'c1_checkpoint_synthetic_compatibility_passed'
                receipt['gate'] = 'completed'
            receipt['outbound_attempts'] = len(attempts)
            if attempts:
                raise PermissionError('Model code attempted outbound request')
    except Exception as exc:
        # Do not return URL-bearing exception text: storage redirects can be signed.
        receipt.update(status='c1_failed', error_type=type(exc).__name__,
            error='C1 gate failed; no retry/fallback. Exception detail SHA256 recorded.',
            error_detail_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        if isinstance(exc, RedirectPolicyError):
            receipt['redirect_rejection'] = exc.details
    receipt['elapsed_seconds'] = time.monotonic()-started
    receipt['claim'] = 'compatibility only, not predictive evaluation'
    return receipt
