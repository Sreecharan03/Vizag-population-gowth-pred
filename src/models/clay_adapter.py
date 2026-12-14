"""Pure synthetic-testable Clay input adapter. No IO, torch, weights or fitting."""
from datetime import datetime, timezone
import re

import numpy as np

from src.preprocessing.scl_mask import MaskPolicy, build_valid_mask

BANDS = ('B02', 'B03', 'B04', 'B08', 'B11', 'B12')
NAMES = ('blue', 'green', 'red', 'nir', 'swir16', 'swir22')
MEAN = np.array([1105., 1355., 1552., 2743., 2388., 1835.])
STD = np.array([1809., 1757., 1888., 1742., 1470., 1379.])
WAVES = [0.493, 0.560, 0.665, 0.842, 1.610, 2.190]


def validate_contract(config):
    """Validate this design version only; never authorize real execution."""
    checks = {
        'contract_version': 'clay-design-1.0.0',
        'status': 'specified_execution_blocked',
        'execution': {'approved': False, 'runtime': 'modal', 'python': '3.12',
                      'train': False, 'download_weights': False, 'read_b2': False,
                      'write_b2': False, 'overwrite': False},
        'checkpoint': {
            'repository': 'made-with-clay/Clay',
            'revision': '70200ebcccdf67bf2a0cb9984c77ddee26c10ed2',
            'filename': 'v1.5/clay-v1.5.ckpt', 'published_bytes': 5158764629,
            'published_sha256': '21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0',
            'code_revision': 'f14e698f3c237cabf8d28dec669a362d66625381',
            'payload_verified': False, 'code_checkpoint_compatibility_verified': False,
            'dependency_lock': None, 'token_patch_size_pixels': 8,
            'embedding_dimension_expected': 1024},
        'inputs': {'bands': list(BANDS), 'clay_names': list(NAMES),
                   'wavelengths_micrometres': WAVES,
                   'clay_mean_scaled_reflectance': MEAN.tolist(),
                   'clay_std_scaled_reflectance': STD.tolist(),
                   'stored_units': 'unit_surface_reflectance',
                   'scaled_reflectance_multiplier': 10000.,
                   'apply_boa_offset_again': False, 'clip': False, 'nodata': -9999.},
        'patch': {'crs': 'EPSG:32644', 'pixel_size_m': 10, 'cell_size_m': 500,
                  'tensor_shape_chw': [6, 128, 128], 'footprint_side_m': 1280,
                  'cell_centered': True, 'core_slice_start_inclusive': 39,
                  'core_slice_stop_exclusive': 89, 'context_per_side_m': 390,
                  'mask_halo_pixels': 2, 'source_read_shape_hw': [132, 132],
                  'resample_or_resize': False, 'token_grid_shape_hw': [16, 16],
                  'fill_invalid_normalized_value': 0., 'mask_as_extra_band': False,
                  'maximum_invalid_fraction_core': .05,
                  'maximum_invalid_fraction_context': .05, 'minimum_accepted_dates': 4},
        'encoder': {'mask_ratio': 0., 'shuffle': False, 'eval': True,
                    'gradients': False, 'precision': 'float32', 'gsd_m': 10.,
                    'metadata_policy': 'zero_time_and_latlon_for_first_compatibility_probe',
                    'pooling': 'geometric_core_and_context_token_overlap_weighted_means',
                    'features_per_date_expected': 2048,
                    'season_aggregation': 'unweighted_mean_over_accepted_unique_dates'},
        'temporal': {'window_start': '01-01T00:00:00Z',
                     'window_end_exclusive': '04-01T00:00:00Z',
                     'compatibility_epochs': [2020, 2022, 2024],
                     'target_fraction_change': .10, 'horizon_years': 2,
                     'physical_ground_truth_validated': False},
        'outputs': {'b2_paths': [], 'create_only': True,
                    'maximum_combined_bytes': 16777216, 'maximum_receipt_bytes': 2097152},
    }
    def walk(actual, expected, path=''):
        if not isinstance(actual, dict):
            raise ValueError('Missing contract section: '+path)
        for key, value in expected.items():
            if key not in actual:
                raise ValueError('Missing contract field: '+path+key)
            if isinstance(value, dict):
                walk(actual[key], value, path+key+'.')
            elif (isinstance(value, bool) and actual[key] is not value) or actual[key] != value:
                raise ValueError('Design contract changed: '+path+key)
    walk(config, checks)
    return config


def require_execution_approval(config):
    validate_contract(config)
    raise PermissionError('Design-only contract: real execution requires a separate approved scope')


def validate_acquisition(acquired_at, epoch):
    if epoch not in (2020, 2022, 2024):
        raise ValueError('Epoch outside compatibility pilot')
    timestamp = datetime.fromisoformat(acquired_at.replace('Z', '+00:00'))
    if timestamp.tzinfo is None:
        raise ValueError('Acquisition timezone required')
    timestamp = timestamp.astimezone(timezone.utc)
    if not datetime(epoch, 1, 1, tzinfo=timezone.utc) <= timestamp < datetime(epoch, 4, 1, tzinfo=timezone.utc):
        raise ValueError('Acquisition outside start-year window')
    return timestamp


def patch_window(grid_id, transform):
    """Integer source read window including halo; boundless reads stay masked."""
    match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', grid_id)
    if not match:
        raise ValueError('Unexpected cell identifier')
    # Affine coefficients a,b,c,d,e,f, no CRS inference or reprojection.
    a, b, c, d, e, f = tuple(transform)[:6]
    if (a, b, d, e) != (10, 0, 0, -10) or not np.isfinite([c, f]).all():
        raise ValueError('Unexpected raster transform')
    east, north = map(int, match.groups())
    centre_x, centre_y = east*500+250, north*500+250
    col, row = (centre_x-660-c)/10, (f-centre_y-660)/10
    if col != np.floor(col) or row != np.floor(row):
        raise ValueError('Cell and raster pixel boundaries are misaligned')
    return {'row_off': int(row), 'col_off': int(col), 'height': 132, 'width': 132}


def prepare_patch(reflectance, scl, aoi, source_extent, *, bands, mask_config):
    """Normalize one halo patch, retaining validity and exclusive QC reasons."""
    raw = np.asarray(reflectance)
    scl, aoi, extent = map(np.asarray, (scl, aoi, source_extent))
    if tuple(bands) != BANDS or raw.shape != (6, 132, 132) or raw.dtype.kind != 'f':
        raise ValueError('Wrong reflectance bands, shape or floating dtype')
    if scl.shape != (132, 132) or scl.dtype.kind not in 'iu' or not np.isin(scl, range(12)).all():
        raise ValueError('Unknown or malformed SCL')
    if any(m.shape != (132, 132) or m.dtype != bool for m in (aoi, extent)):
        raise ValueError('Explicit boolean AOI/source masks required')
    policy = MaskPolicy.from_mapping(mask_config)
    if (policy.valid_classes != frozenset([4, 5, 6, 7]) or policy.dark_class_2_valid
            or policy.dilate_classes != frozenset([3, 8, 9, 10, 11])
            or policy.dilation_radius_pixels != 2):
        raise ValueError('Mask differs from frozen source policy')
    finite = np.isfinite(raw).all(axis=0)
    nonnodata = (raw != -9999.).all(axis=0)
    scl_valid, _ = build_valid_mask(scl, policy)
    # Reasons are exclusive with this fixed priority; support is retained separately.
    reason = np.zeros((132, 132), dtype=np.uint8)
    for code, excluded in reversed(list(enumerate(
            [~extent, ~aoi, ~finite, ~nonnodata, ~scl_valid], start=1))):
        reason[excluded] = code
    valid = (reason == 0)[2:-2, 2:-2]
    values = raw[:, 2:-2, 2:-2]
    normalized = np.zeros((6, 128, 128), dtype=np.float32)
    z = (values[:, valid].astype(np.float64)*10000.-MEAN[:, None])/STD[:, None]
    if not np.isfinite(z).all() or np.any(np.abs(z) > np.finfo(np.float32).max):
        raise ValueError('Nonfinite or overflowing normalized values')
    normalized[:, valid] = z.astype(np.float32)
    core = np.zeros((128, 128), dtype=bool)
    core[39:89, 39:89] = True
    stats = {}
    accepted = True
    cropped_reasons = reason[2:-2, 2:-2]
    for name, region in [('core', core), ('context', ~core)]:
        invalid = int((region & ~valid).sum())
        stats[name] = {'pixels': int(region.sum()), 'invalid_pixels': invalid,
                       'exclusions': {str(code): int(((cropped_reasons == code) & region).sum())
                                      for code in range(1, 6)}}
        accepted &= invalid / region.sum() <= .05
    stats.update(accepted=bool(accepted),
                 valid_out_of_range_values=int(((values[:, valid] < 0) | (values[:, valid] > 1)).sum()))
    return normalized, valid, stats


def pool_tokens(tokens, valid):
    """Pool 80m spatial tokens by exact valid-pixel region overlap; exclude CLS."""
    tokens, valid = np.asarray(tokens), np.asarray(valid)
    if (tokens.shape != (257, 1024) or not np.isfinite(tokens).all()
            or valid.shape != (128, 128) or valid.dtype != bool):
        raise ValueError('Invalid tokens or pixel mask')
    core = np.zeros_like(valid)
    core[39:89, 39:89] = True
    vectors, denominators = [], []
    for region in (core, ~core):
        counts = (region & valid).reshape(16, 8, 16, 8).sum(axis=(1, 3)).reshape(256)
        denominator = int(counts.sum())
        if denominator == 0:
            raise ValueError('Empty pooling region')
        vectors.append(np.average(tokens[1:], axis=0, weights=counts).astype(np.float32))
        denominators.append(denominator)
    return np.concatenate(vectors), denominators


def aggregate_dates(vectors, acquired_at, epoch):
    """Equal unique-date mean; caller passes only accepted representations."""
    values = np.asarray(vectors)
    dates = [validate_acquisition(t, epoch).date() for t in acquired_at]
    if (values.shape != (len(dates), 2048) or not np.isfinite(values).all()
            or len(dates) != len(set(dates)) or len(dates) > 8):
        raise ValueError('Invalid or duplicated date embeddings')
    if len(dates) < 4:
        return None, {'evidence_available': False, 'accepted_dates': len(dates),
                      'reason': 'fewer_than_four_accepted_unique_dates'}
    return values.mean(axis=0, dtype=np.float64).astype(np.float32), {
        'evidence_available': True, 'accepted_dates': len(dates), 'reason': None}
