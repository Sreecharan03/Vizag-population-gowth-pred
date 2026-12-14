"""A1 pipeline glue: footprints, mask provenance, encoder interface, determinism.

No IO, network, weights, labels or fitting. ``torch`` is passed in so numpy-only
callers never import it. Synthetic tests of this module do NOT satisfy the
real-image A1 gates G1-G7; they only show the code path is ready for them.

Footprints (both cell-centred, 10 m pixels):
  source read  132 x 132 px = 1,320 m  (tensor + 2 px SCL-dilation halo per side)
  encoder input 128 x 128 px = 1,280 m  (core [39:89] = the 500 m cell)
"""
import hashlib
import os

import numpy as np

from src.models.clay_adapter import WAVES, aggregate_dates, pool_tokens, prepare_patch
from src.preprocessing.scl_mask import MaskPolicy, build_valid_mask

SOURCE_SHAPE = (132, 132)
TENSOR_SHAPE = (128, 128)
HALO = 2
TENSOR_CORE = slice(39, 89)
SOURCE_CORE = slice(41, 91)
DECODED, COUNT_DETERMINED = 'decoded', 'count_determined'
DETERMINISTIC_CUBLAS = (':4096:8', ':16:8')


def footprints(window):
    """Describe the two footprints for one read window from ``patch_window``."""
    if (window.get('height'), window.get('width')) != SOURCE_SHAPE:
        raise ValueError('Source read must be 132x132 (tensor plus 2 px halo)')
    return dict(source_shape_hw=list(SOURCE_SHAPE), source_side_m=1320,
                source_beyond_cell_edge_m=410, tensor_shape_hw=list(TENSOR_SHAPE),
                tensor_side_m=1280, tensor_beyond_cell_edge_m=390, halo_pixels=HALO,
                tensor_core=[39, 89], source_core=[41, 91])


def mask_provenance(shape, count_determined):
    """Label every (case, year, date) mask slot as decoded or count-determined.

    ``count_determined`` is the completion receipt's ``final_date_provenance``;
    every other slot of the joint-support archive was decoded from pixels.
    """
    if len(shape) != 3 or min(shape) < 1:
        raise ValueError('Expected (cases, years, dates) slot shape')
    labels = np.full(shape, DECODED, dtype=object)
    for record in count_determined:
        index = tuple(record['array_index'])
        if len(index) != 3 or any(not 0 <= i < n for i, n in zip(index, shape)):
            raise ValueError('Count-determined index outside archive')
        if labels[index] != DECODED:
            raise ValueError('Duplicate count-determined record')
        if 'count-determined' not in record.get('source', ''):
            raise ValueError('Record is not marked count-determined')
        labels[index] = COUNT_DETERMINED
    counts = {DECODED: int((labels == DECODED).sum()),
              COUNT_DETERMINED: int((labels == COUNT_DETERMINED).sum())}
    return labels, counts


def parity_reference(valid, labels, index):
    """Return a decoded 50x50 core mask; count-determined masks are refused."""
    valid = np.asarray(valid)
    if valid.dtype != bool or valid.shape[:3] != labels.shape or valid.shape[3:] != (50, 50):
        raise ValueError('Unexpected joint-support validity archive')
    if labels[tuple(index)] != DECODED:
        raise PermissionError('Count-determined mask cannot serve as a decoded parity reference')
    return valid[tuple(index)]


def check_mask_parity(tensor_valid, reference_core, aoi, extent):
    """G4 form: adapter core validity == decoded joint mask AND AOI AND extent."""
    tensor_valid, reference_core = np.asarray(tensor_valid), np.asarray(reference_core)
    aoi, extent = np.asarray(aoi), np.asarray(extent)
    if (tensor_valid.shape != TENSOR_SHAPE or reference_core.shape != (50, 50)
            or aoi.shape != SOURCE_SHAPE or extent.shape != SOURCE_SHAPE
            or any(a.dtype != bool for a in (tensor_valid, reference_core, aoi, extent))):
        raise ValueError('Parity inputs must be boolean tensor/core/source masks')
    expected = (reference_core & aoi[SOURCE_CORE, SOURCE_CORE]
                & extent[SOURCE_CORE, SOURCE_CORE])
    mismatches = int((tensor_valid[TENSOR_CORE, TENSOR_CORE] != expected).sum())
    return dict(equal=mismatches == 0, mismatched_pixels=mismatches)


def configure_determinism(torch, device='cpu', threads=2):
    """Apply the C1 deterministic settings; CUDA needs the cuBLAS workspace env."""
    if device != 'cpu' and os.environ.get('CUBLAS_WORKSPACE_CONFIG') not in DETERMINISTIC_CUBLAS:
        raise RuntimeError('CUBLAS_WORKSPACE_CONFIG must be set before CUDA use')
    torch.set_num_threads(threads)
    torch.set_float32_matmul_precision('highest')
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True)
    return dict(threads=threads, matmul_precision='highest', tf32=False,
                cudnn_benchmark=False, deterministic_algorithms=True,
                cublas_workspace=os.environ.get('CUBLAS_WORKSPACE_CONFIG'))


def build_cube(normalized, torch, device):
    """Clay datacube for (n, 6, 128, 128) normalised tensors; metadata zeroed."""
    pixels = np.asarray(normalized)
    if pixels.ndim != 4 or pixels.shape[1:] != (6, *TENSOR_SHAPE):
        raise ValueError('Encoder input must be (n, 6, 128, 128); a 132x132 source read '
                         'must pass through prepare_patch first')
    if pixels.dtype != np.float32 or not np.isfinite(pixels).all() or len(pixels) < 1:
        raise ValueError('Encoder input must be finite float32')
    n = len(pixels)
    return {'pixels': torch.from_numpy(np.ascontiguousarray(pixels)).to(device),
            'time': torch.zeros(n, 4, device=device),
            'latlon': torch.zeros(n, 4, device=device),
            'waves': torch.tensor(WAVES, device=device),
            'gsd': torch.tensor(10., device=device)}


def encode(encoder, normalized, torch, device):
    """Frozen forward; returns validated (n, 257, 1024) float32 tokens on CPU."""
    from src.models.clay_checkpoint import validate_output
    if encoder.training or any(p.requires_grad for p in encoder.parameters()):
        raise ValueError('Encoder must be frozen and in eval mode')
    cube = build_cube(normalized, torch, device)
    with torch.inference_mode():
        tokens = validate_output(encoder(cube), len(cube['pixels']), torch)
    return tokens.cpu().numpy()


def embed_dates(encoder, patches, epoch, torch, device, mask_config, bands):
    """Per-date QC, accepted-only encoding/pooling and season aggregation."""
    per_date, vectors, accepted_at = [], [], []
    for patch in patches:
        normalized, valid, qc = prepare_patch(patch['reflectance'], patch['scl'], patch['aoi'],
                                              patch['extent'], bands=bands, mask_config=mask_config)
        row = dict(acquired_at=patch['acquired_at'], qc=qc, encoded=False)
        if qc['accepted']:
            tokens = encode(encoder, normalized[None], torch, device)
            vector, denominators = pool_tokens(tokens[0], valid)
            row.update(encoded=True, pooled_valid_pixels=denominators,
                       vector_sha256=hashlib.sha256(vector.tobytes()).hexdigest())
            vectors.append(vector); accepted_at.append(patch['acquired_at'])
        per_date.append(row)
    stack = np.asarray(vectors, dtype=np.float32).reshape(len(vectors), 2048)
    cell_vector, aggregation = aggregate_dates(stack, accepted_at, epoch)
    return dict(per_date=per_date, vectors=stack, cell_vector=cell_vector,
                aggregation=aggregation)


def perturb_invalid(patch, mask_config, offset=0.37):
    """Change raw reflectance only where validity cannot depend on that value.

    Halo pixels never enter the tensor; core pixels excluded by extent, AOI or SCL
    stay excluded whatever their reflectance. Value-dependent exclusions
    (non-finite/nodata) are left untouched so the perturbation cannot validate them.
    """
    policy = MaskPolicy.from_mapping(mask_config)
    scl_valid, _ = build_valid_mask(np.asarray(patch['scl']), policy)
    fixed_invalid = ~(np.asarray(patch['extent']) & np.asarray(patch['aoi']) & scl_valid)
    target = fixed_invalid.copy()
    target[:HALO], target[-HALO:], target[:, :HALO], target[:, -HALO:] = True, True, True, True
    raw = np.array(patch['reflectance'], copy=True)
    finite = np.isfinite(raw) & (raw != -9999.)
    change = target[None] & finite
    raw[change] = raw[change] + np.float32(offset)
    return dict(patch, reflectance=raw), int(target.sum())


def masked_value_invariance(encoder, patch, torch, device, mask_config, bands):
    """G7 form: invalid-pixel values change neither tensor, mask nor tokens."""
    before = prepare_patch(patch['reflectance'], patch['scl'], patch['aoi'], patch['extent'],
                           bands=bands, mask_config=mask_config)
    perturbed, touched = perturb_invalid(patch, mask_config)
    after = prepare_patch(perturbed['reflectance'], perturbed['scl'], perturbed['aoi'],
                          perturbed['extent'], bands=bands, mask_config=mask_config)
    result = dict(perturbed_pixels=touched,
                  normalized_identical=bool(np.array_equal(before[0], after[0])),
                  valid_identical=bool(np.array_equal(before[1], after[1])))
    tokens = [encode(encoder, item[0][None], torch, device) for item in (before, after)]
    result['tokens_identical'] = bool(np.array_equal(tokens[0], tokens[1]))
    result['passed'] = all(result[k] for k in ('normalized_identical', 'valid_identical',
                                               'tokens_identical'))
    return result
