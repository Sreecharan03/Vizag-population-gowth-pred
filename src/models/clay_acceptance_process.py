"""Crash-contained A1 worker with durable transfer accounting, no auto-restart."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import urllib.request

from src.models.clay_checkpoint import (
    BoundedRedirect, WEIGHT_BYTES, WEIGHT_SHA, WEIGHT_URL,
    stream_verified, validate_transfer_url,
)
from src.datasets.transport_diagnostics import attempt_diagnostics, utc_now

MAX_BUNDLE = 8*1024*1024


def encode_json(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


class TransferTrace(urllib.request.BaseHandler):
    """Safe response evidence, including allowed redirects, without signed URLs."""
    handler_order = 100

    def __init__(self, observe):
        self.observe, self.pending, self.records = observe, None, []

    def https_request(self, request):
        validate_transfer_url(request.full_url)
        self.pending = dict(request_started_utc=utc_now(), clock=time.monotonic(),
                            endpoint=hashlib.sha256(request.full_url.encode()).hexdigest())
        self.observe(dict(stage='checkpoint_request_started',
            **{k: v for k, v in self.pending.items() if k != 'clock'}))
        return request

    def https_response(self, request, response):
        source = {'ResponseMetadata': {'HTTPHeaders': dict(response.headers), 'RetryAttempts': 0}}
        row = attempt_diagnostics(source, self.pending['request_started_utc'], self.pending['clock'])
        row.update(http_status=response.code, endpoint_sha256=self.pending['endpoint'])
        self.records.append(row)
        self.observe(dict(stage='checkpoint_response', **row))
        self.pending = None
        return response


class Progress(dict):
    """Journal weight accounting whenever the bounded streaming loader updates it."""
    def __init__(self, observe):
        super().__init__()
        self.observe = observe

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self.observe(dict(stage='checkpoint_progress', **self))


def download_once(path, progress, observe):
    if Path(path).exists():
        raise FileExistsError('Occupied checkpoint scratch; no request or retry')
    redirect, trace = BoundedRedirect(), TransferTrace(observe)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), redirect, trace)
    observe(dict(stage='checkpoint_reserved', weight_reserved_bytes=WEIGHT_BYTES))
    try:
        with opener.open(urllib.request.Request(WEIGHT_URL, headers={'Accept-Encoding': 'identity'}), timeout=60) as response:
            validate_transfer_url(response.geturl())
            stream_verified(response, path, WEIGHT_BYTES, WEIGHT_SHA, progress)
    finally:
        # Never copy an exception message or request URL to the evidence bundle.
        if trace.pending is not None:
            row = attempt_diagnostics({}, trace.pending['request_started_utc'], trace.pending['clock'])
            row.update(endpoint_sha256=trace.pending['endpoint'], response_received=False)
            trace.records.append(row)
        progress['checkpoint_request_diagnostics'] = trace.records
    progress['redirect_count'] = redirect.count


def load_encoder(path, schema_body, reviewed_body, torch):
    from src.models.clay_checkpoint import read_pinned_schema, read_reviewed_unused, restricted_load, strict_load
    from src.models.clay_environment import deny_outbound_requests
    schema = read_pinned_schema(schema_body)
    reviewed = read_reviewed_unused(reviewed_body)
    with deny_outbound_requests() as attempts:
        checkpoint = restricted_load(path, torch)
        from claymodel.model import Encoder
        encoder = Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024,
            depth=24, heads=16, dim_head=64, mlp_ratio=4).eval().requires_grad_(False)
        inventory, loaded = strict_load(encoder, checkpoint, schema, torch, reviewed)
        if not loaded or attempts:
            raise ValueError('Strict checkpoint inventory/load/outbound gate failed')
    del checkpoint
    return encoder.cuda(), inventory


def child_main(directory, expected_input_sha):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    directory = Path(directory)
    body = (directory/'input.json').read_bytes()
    if hashlib.sha256(body).hexdigest() != expected_input_sha:
        raise ValueError('A1 child input hash mismatch')
    inputs = json.loads(body)
    if inputs.get('approved') is not True:
        raise PermissionError('Explicit A1 approval required')
    result = dict(status='a1_failed', gate='G0_prechecks', b2_writes=0, model_fits=0,
                  weight_bytes_received=0, training_authorized=False,
                  accuracy_improvement_established=False)
    arrays, client, progress = None, None, None
    with (directory/'progress.jsonl').open('x', encoding='utf-8') as journal:
        def observe(event):
            journal.write(json.dumps(event, sort_keys=True, allow_nan=False)+'\n')
            journal.flush(); os.fsync(journal.fileno())
        try:
            import importlib.metadata
            import platform
            # Load GDAL before torch, as in the passing combined-image check.
            import rasterio
            import torch
            from src.models.clay_environment import DIRECT_PINS, SOURCES, validate_source_payload
            from src.models.clay_acceptance import configure_determinism
            from src.models.clay_acceptance_executor import execute_pixels, reference_masks
            from src.models.context_geometry import boundary_geometries
            from src.datasets.joint_support_executor import numeric_masks
            from src.models.clay_acceptance_scope import scope_sha256
            if (platform.python_version_tuple()[:2] != ('3', '12') or
                    scope_sha256(inputs['scope']) != inputs['scope_sha256']):
                raise ValueError('Child Python/scope identity mismatch')
            for name, version in DIRECT_PINS.items():
                if importlib.metadata.version(name).split('+')[0] != version:
                    raise ValueError('Pinned package version mismatch')
            for name in SOURCES:
                validate_source_payload(name, (Path('/opt/clay-source')/name).read_bytes())
            evidence = {}
            for name, spec in inputs['evidence'].items():
                raw = Path(spec['path']).read_bytes()
                if hashlib.sha256(raw).hexdigest() != spec['sha256']:
                    raise ValueError('Child evidence hash mismatch: '+name)
                evidence[name] = raw
            refs = reference_masks(inputs['scope'], numeric_masks(evidence['masks']),
                json.loads(evidence['joint_lock']), json.loads(evidence['completion']))
            geometries = boundary_geometries(json.loads(evidence['boundary']))
            import yaml
            config = yaml.safe_load(evidence['preprocessing'])['mask']
            if not torch.cuda.is_available() or 'L4' not in torch.cuda.get_device_name(0):
                raise ValueError('Approved L4 CUDA device unavailable')
            result['determinism'] = configure_determinism(torch, device='cuda')
            result['gate'] = 'G1_checkpoint_transfer_and_strict_load'
            progress = Progress(observe)
            download_once(directory/'clay-v1.5.ckpt', progress, observe)
            encoder, inventory = load_encoder(directory/'clay-v1.5.ckpt', evidence['schema'], evidence['reviewed'], torch)
            result.update(checkpoint_inventory=inventory, strict_encoder_load=True,
                checkpoint_sha256=WEIGHT_SHA, schema_sha256=hashlib.sha256(evidence['schema']).hexdigest())
            observe(dict(stage='G1_passed'))
            import boto3
            from botocore.config import Config
            from src.utils.clay_preflight_control import make_client
            client = make_client(boto3.client, Config, key_id=os.environ['B2_KEY_ID'],
                                 application_key=os.environ['B2_APPLICATION_KEY'])
            pixels, arrays = execute_pixels(client, inputs['scope'], inputs['scope_sha256'],
                json.loads(evidence['c2a']), refs, geometries, encoder, torch, 'cuda', config,
                approved=True, observe=observe)
            result.update(pixels)
        except Exception as exc:
            result.update(status='a1_failed', error_type=type(exc).__name__,
                error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        finally:
            if progress is not None:
                result.update(progress)
            if client is not None:
                client.close()
    from src.models.clay_acceptance_executor import archive_embeddings
    patches = result.pop('patch_qc', [])
    outputs = {'patch_qc.json': encode_json(patches), 'embeddings.npz': archive_embeddings(arrays)}
    result['artifacts'] = {name: dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                           for name, raw in outputs.items()}
    result.update(transfer_accounting_final=True, claim='engineering compatibility only, not prediction accuracy')
    outputs['receipt.json'] = encode_json(result)
    if sum(map(len, outputs.values())) > MAX_BUNDLE:
        raise ValueError('A1 output bundle exceeds approved 8 MiB cap')
    for name, raw in outputs.items():
        with (directory/name).open('xb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def supervise(inputs, *, cwd):
    """Single child, bounded timeout, no automatic retry and no explicit deletion."""
    from src.utils.isolated_process import run_process
    directory = Path(tempfile.mkdtemp(prefix='vizag-a1-'))
    body = encode_json(inputs)
    with (directory/'input.json').open('xb') as stream:
        stream.write(body); stream.flush(); os.fsync(stream.fileno())
    process = run_process([sys.executable, '-m', 'src.models.clay_acceptance_process',
        str(directory), hashlib.sha256(body).hexdigest()], cwd=cwd, timeout_seconds=1740)
    # A traceback may contain a signed URL; do not transport unfiltered log text.
    process['log_tail_sha256'] = hashlib.sha256(process.pop('log_tail').encode()).hexdigest()
    names = ('receipt.json', 'patch_qc.json', 'embeddings.npz')
    if (process['return_code'] == 0 and not process['timed_out']
            and all((directory/name).is_file() for name in names)
            and sum((directory/name).stat().st_size for name in names) <= MAX_BUNDLE):
        receipt = json.loads((directory/'receipt.json').read_bytes())
        receipt['child_process'] = process
        return receipt, {name: (directory/name).read_bytes() for name in names if name != 'receipt.json'}
    latest = {}
    journal = directory/'progress.jsonl'
    if journal.is_file():
        with journal.open('rb') as stream:
            consumed = 0
            for line in stream:
                consumed += len(line)
                if consumed > 16*1024*1024 or len(line) > 262144:
                    break
                if line.endswith(b'\n'):
                    latest.update(json.loads(line))
    receipt = dict(status='a1_child_failed', gate='isolated_process', transfer_accounting_final=False,
        last_durable_progress=latest, child_process=process, b2_writes=0, model_fits=0,
        accuracy_improvement_established=False,
        claim='failed/partial engineering attempt; no retry or success claim')
    return receipt, {'patch_qc.json': b'[]\n', 'embeddings.npz': empty_archive()}


def empty_archive():
    from src.models.clay_acceptance_executor import archive_embeddings
    return archive_embeddings(None)


if __name__ == '__main__':
    child_main(sys.argv[1], sys.argv[2])
