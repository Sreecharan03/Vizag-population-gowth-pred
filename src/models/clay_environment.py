"""Bounded Clay source build and offline synthetic C0 probe; never load weights."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import socket
import urllib.request

REVISION = 'f14e698f3c237cabf8d28dec669a362d66625381'
SOURCES = {
    'claymodel/model.py': (19577, 'ebf06103d64a8746509f8a4f900bbebf35eb4b54482bcaeecb953de0df81dcf1'),
    'claymodel/backbone.py': (2308, 'f9ef3e410be8736f60d55cb3a8ed6c2cdf3b4e7972fa4716d410618514d3a4bf'),
    'claymodel/factory.py': (4121, '11dd00918a88fa076bea4739ce889233c0444ea459ebb2d38bb8bec90e1294c7'),
    'claymodel/utils.py': (1757, '007e4b8eede28f96132e3d5a34735fcf1fdb03a1940f3fa550689404549e63ca'),
    'LICENSE': (11349, '27508a61f2f7bb6b49ea42a5ced81d3fcdb2b6707f3e76741c9f3886fd140d44'),
}
DIRECT_PINS = {'torch': '2.8.0', 'torchvision': '0.23.0', 'timm': '1.0.15',
               'einops': '0.7.0', 'numpy': '2.2.6', 'pytest': '8.4.2'}


def validate_source_payload(name, body):
    if name not in SOURCES:
        raise ValueError('Source outside allowlist')
    size, digest = SOURCES[name]
    if len(body) != size or hashlib.sha256(body).hexdigest() != digest:
        raise ValueError('Source size/hash mismatch: '+name)


def fetch_verified_sources(root):
    """Build-only: fetch five pinned small files, no redirect/retry or weights."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise PermissionError('Source redirect rejected')
    root = Path(root)
    if root.exists():
        raise FileExistsError('Source directory already exists')
    opener = urllib.request.build_opener(NoRedirect())
    payloads = {}
    for name, (size, _) in SOURCES.items():
        url = f'https://raw.githubusercontent.com/Clay-foundation/model/{REVISION}/{name}'
        with opener.open(url, timeout=30) as response:
            if response.status != 200 or response.geturl() != url:
                raise ValueError('Unexpected source response')
            body = response.read(size+1)
        validate_source_payload(name, body)
        payloads[name] = body
    root.mkdir(parents=True, exist_ok=False)
    for name, body in payloads.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(body)
    with (root / 'claymodel' / '__init__.py').open('xb'):
        pass


@contextmanager
def deny_outbound_requests():
    """Deny model-library socket requests; scope restores Modal control-plane IO."""
    original_connect, original_connect_ex = socket.socket.connect, socket.socket.connect_ex
    original_create = socket.create_connection
    attempts = []
    def reject(*args, **kwargs):
        attempts.append('blocked')
        raise PermissionError('C0 invocation is offline; outbound connection rejected')
    socket.socket.connect = socket.socket.connect_ex = reject
    socket.create_connection = reject
    try:
        yield attempts
    finally:
        socket.socket.connect, socket.socket.connect_ex = original_connect, original_connect_ex
        socket.create_connection = original_create


def probe_environment(source_root):
    """Randomly initialized architecture only; all scientific work runs on Modal."""
    import importlib.metadata
    import platform
    import time
    import traceback
    started = time.monotonic()
    receipt = {'status': 'c0_failed', 'stage': 'C0', 'model_fits': 0,
               'pretrained_weights_loaded': False, 'weight_bytes': 0,
               'b2_reads': 0, 'b2_writes': 0, 'project_data_bytes': 0,
               'source_revision': REVISION, 'source_bytes_in_build': 39112,
               'source_files': {name: {'bytes': spec[0], 'sha256': spec[1]}
                                for name, spec in SOURCES.items()},
               'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    lock, schema = '', {}
    try:
        if platform.python_version_tuple()[:2] != ('3', '12'):
            raise ValueError('Python 3.12 required')
        for name, version in DIRECT_PINS.items():
            if importlib.metadata.version(name).split('+')[0] != version:
                raise ValueError('Direct package version mismatch: '+name)
        source_root = Path(source_root)
        for name in SOURCES:
            validate_source_payload(name, (source_root/name).read_bytes())
        lock = '\n'.join(sorted({f'{dist.metadata["Name"]}=={dist.version}'
                                  for dist in importlib.metadata.distributions()}))+'\n'
        with deny_outbound_requests() as attempts:
            import torch
            from claymodel.model import Encoder
            torch.manual_seed(42)
            torch.set_num_threads(2)
            torch.set_num_interop_threads(1)
            torch.set_float32_matmul_precision('highest')
            encoder = Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024,
                              depth=24, heads=16, dim_head=64, mlp_ratio=4).eval()
            encoder.requires_grad_(False)
            schema = {name: {'shape': list(tensor.shape), 'dtype': str(tensor.dtype)}
                      for name, tensor in encoder.state_dict().items()}
            # Self-loading validates the local architecture's strict-load API only.
            encoder.load_state_dict(encoder.state_dict(), strict=True)
            cube = {'pixels': torch.zeros(1, 6, 128, 128),
                    'time': torch.zeros(1, 4), 'latlon': torch.zeros(1, 4),
                    'gsd': torch.tensor(10., dtype=torch.float32),
                    'waves': torch.tensor([.493, .560, .665, .842, 1.61, 2.19])}
            with torch.inference_mode():
                encoded, unmasked, masked, mask = encoder(cube)
            if (list(encoded.shape) != [1, 257, 1024] or not torch.isfinite(encoded).all()
                    or not torch.equal(unmasked, torch.arange(256).reshape(1, 256))
                    or masked.numel() != 0 or torch.count_nonzero(mask) != 0
                    or any(p.requires_grad for p in encoder.parameters())):
                raise ValueError('Encoder tensor/order/gradient gate failed')
            if attempts:
                raise PermissionError('A library attempted outbound access')
            receipt.update(status='c0_source_environment_passed_checkpoint_unverified',
                output_shape=list(encoded.shape), all_tokens_retained=True,
                finite_output=True, outbound_attempts=len(attempts),
                encoder_parameters=sum(p.numel() for p in encoder.parameters()),
                encoder_state_keys=len(schema), python=platform.python_version(),
                torch=torch.__version__, torch_cuda_build=torch.version.cuda,
                device='cpu', forward_invocations=1,
                claim='synthetic random architecture compatibility only')
    except Exception as exc:
        receipt.update(error_type=type(exc).__name__, error=str(exc)[:2000],
                       traceback=traceback.format_exc()[-6000:])
    receipt['elapsed_seconds'] = time.monotonic()-started
    files = {'dependency-lock.txt': lock.encode(),
             'encoder-state-schema.json': (json.dumps(schema, sort_keys=True, indent=2)+'\n').encode()}
    receipt['artifacts'] = {name: {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
                            for name, body in files.items()}
    return receipt, files
