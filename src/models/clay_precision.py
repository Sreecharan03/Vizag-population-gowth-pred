"""Effective precision guards; preserve the legacy loader for historical evidence."""
from src.models.clay_acceptance import configure_determinism, encode


def state(torch):
    return dict(matmul_precision=torch.get_float32_matmul_precision(),
                matmul_allow_tf32=torch.backends.cuda.matmul.allow_tf32,
                cudnn_allow_tf32=torch.backends.cudnn.allow_tf32,
                cudnn_benchmark=torch.backends.cudnn.benchmark,
                deterministic=torch.are_deterministic_algorithms_enabled())


def require_highest(torch):
    current = state(torch)
    if current != dict(matmul_precision='highest', matmul_allow_tf32=False,
                       cudnn_allow_tf32=False, cudnn_benchmark=False, deterministic=True):
        raise RuntimeError('Effective Clay precision/determinism policy drift: '+str(current))
    return current


def enforce_after_load(torch, device='cuda'):
    configure_determinism(torch, device)
    return require_highest(torch)


def encode_strict(encoder, normalized, torch, device):
    require_highest(torch)
    output = encode(encoder, normalized, torch, device)
    require_highest(torch)
    return output
