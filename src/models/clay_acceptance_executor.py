"""A1 real-image engineering acceptance. Never fit, tune, relabel or write B2.

All IO is injected or guarded. The worker/controller must provide hash-verified
evidence, passing same-code tests, the approved scope and one unused reservation.
"""
import hashlib
import io
import time

import numpy as np

from src.models.clay_acceptance import (
    check_mask_parity, encode, mask_provenance, parity_reference, perturb_invalid,
)
from src.models.clay_acceptance_scope import AcceptanceStore, check_c2a_parity, scope_sha256
from src.models.clay_adapter import BANDS, aggregate_dates, pool_tokens, prepare_patch
from src.models.clay_environment import deny_outbound_requests

SUCCESS = 'a1_engineering_acceptance_passed_no_accuracy_claim'


def reference_masks(scope, arrays, joint_lock, completion):
    """Bind the 96 decoded 2020 reference slots by explicit scene and cell IDs."""
    labels, counts = mask_provenance(arrays['valid'].shape[:3], completion['final_date_provenance'])
    if counts != {'decoded': 276, 'count_determined': 12}:
        raise ValueError('Joint mask provenance drift')
    records = [row for row in joint_lock['records'] if row['epoch'] == 2020]
    expected = {(s['scene_id'], grid) for s in scope['sources'] for grid in scope['cells']}
    result, indices = {}, set()
    for row in records:
        identity, index = (row['scene_id'], row['grid_id']), tuple(row['array_index'])
        if identity not in expected or identity in result or index in indices or index[1] != 0:
            raise ValueError('Joint reference identity/index drift')
        result[identity] = parity_reference(arrays['valid'], labels, index).copy()
        indices.add(index)
    if len(result) != 96 or set(result) != expected:
        raise ValueError('96 explicitly bound decoded 2020 masks required')
    return result


def read_source(store, spec):
    """C2a-equivalent guarded decoding, including clipped source-edge padding."""
    import rasterio
    from rasterio.windows import Window
    key, role = spec['key'], spec['role']
    store.head(key)
    decoded, diagnostics = {}, []
    with rasterio.open(key, opener=store.opener) as src:
        store.check()
        old = spec['historical']
        signature = (src.crs.to_epsg(), tuple(src.transform), src.width, src.height)
        if signature != (32644, tuple(old['transform']), old['width'], old['height']):
            raise ValueError('A1 source grid differs from pinned historical metadata')
        count, dtype, nodata, names = (6, 'float32', -9999, BANDS) if role == 'reflectance' else (1, 'uint8', 0, ('SCL',))
        if (src.count != count or src.dtypes != (dtype,)*count or src.nodata != nodata
                or src.descriptions != names or src.tags().get('scene_id') != spec['scene_id']
                or src.tags().get('contract_version') != '3.3.2'):
            raise ValueError('A1 band/type/nodata/provenance drift')
        for window in spec['windows']:
            col, row, width, height = window['source_window']
            if (width, height) != (132, 132) or window['grid_id'] in decoded:
                raise ValueError('Wrong/duplicate A1 window')
            left, top = max(0, col), max(0, row)
            right, bottom = min(src.width, col+132), min(src.height, row+132)
            array = np.full((count, 132, 132), nodata, dtype=dtype)
            extent = np.zeros((132, 132), bool)
            if right > left and bottom > top:
                data = src.read(window=Window(left, top, right-left, bottom-top), masked=False)
                store.check()  # Required after EVERY native call, including callback EOF.
                if data.shape != (count, bottom-top, right-left):
                    raise ValueError('Decoded window shape mismatch')
                array[:, top-row:bottom-row, left-col:right-col] = data
                extent[top-row:bottom-row, left-col:right-col] = True
            outside = int((~extent).sum())
            if outside != window['outside_source_pixels'] or not np.isfinite(array).all():
                raise ValueError('Source extent/nonfinite diagnostic drift')
            if role == 'scl' and not np.isin(array, range(12)).all():
                raise ValueError('Unknown SCL class')
            decoded[window['grid_id']] = (array, extent)
            diagnostics.append(dict(key=key, grid_id=window['grid_id'], role=role,
                shape=list(array.shape), dtype=str(array.dtype),
                sha256_decoded_array=hashlib.sha256(array.tobytes(order='C')).hexdigest(),
                outside_source_pixels=outside, nonfinite_values=0))
    store.check()
    store.cache.clear()  # Same source-at-a-time lifecycle as the C2a parity reference.
    return decoded, diagnostics


def source_aoi(spec, grid_id, geometries):
    from affine import Affine
    from rasterio.features import geometry_mask
    window = next(w for w in spec['windows'] if w['grid_id'] == grid_id)
    col, row, _, _ = window['source_window']
    transform = Affine(*spec['historical']['transform'][:6])*Affine.translation(col, row)
    return geometry_mask(geometries, out_shape=(132, 132), transform=transform,
                         all_touched=False, invert=True)


def accept_patch(patch, reference, encoder, torch, device, mask_config):
    """G4-G7 for a date: parity first; accepted-only, exactly three forwards."""
    normalized, valid, qc = prepare_patch(*(patch[k] for k in ('reflectance', 'scl', 'aoi', 'extent')),
                                        bands=BANDS, mask_config=mask_config)
    parity = check_mask_parity(valid, reference, patch['aoi'], patch['extent'])
    if not parity['equal']:
        raise ValueError('Decoded core mask parity failed')
    row = dict(qc=qc, mask_parity=parity, encoded=False, forward_invocations=0,
               tensor_sha256=hashlib.sha256(normalized.tobytes()).hexdigest(),
               valid_sha256=hashlib.sha256(valid.tobytes()).hexdigest())
    if not qc['accepted']:
        return row, None
    changed, touched = perturb_invalid(patch, mask_config)
    other, other_valid, _ = prepare_patch(*(changed[k] for k in ('reflectance', 'scl', 'aoi', 'extent')),
                                        bands=BANDS, mask_config=mask_config)
    if not np.array_equal(normalized, other) or not np.array_equal(valid, other_valid):
        raise ValueError('Masked-value tensor/mask invariance failed before forward')
    with deny_outbound_requests() as attempts:
        tokens = encode(encoder, normalized[None], torch, device)
        repeat = encode(encoder, normalized[None], torch, device)
        perturbed = encode(encoder, other[None], torch, device)
        if attempts:
            raise PermissionError('Encoder attempted outbound request')
    if not np.array_equal(tokens, repeat) or not np.array_equal(tokens, perturbed):
        raise ValueError('Same-shape repeat or masked-value token invariance failed')
    vector, denominators = pool_tokens(tokens[0], valid)
    if any(p.requires_grad or p.grad is not None for p in encoder.parameters()):
        raise ValueError('Frozen encoder gradient gate failed')
    row.update(encoded=True, forward_invocations=3, repeat_bitwise_equal=True,
        invalid_value_invariance=True, perturbed_pixels=touched, token_shape=list(tokens.shape),
        pooled_valid_pixels=denominators, vector_sha256=hashlib.sha256(vector.tobytes()).hexdigest())
    return row, vector


def execute_pixels(client, scope, expected_scope_sha256, c2a, references, geometries,
                   encoder, torch, device, mask_config, *, approved=False, observe=None):
    """One pass over eight pairs; abort after the first failed gate or request.

    The caller owns crash supervision and checkpoint loading. No partial success
    is possible: arrays are returned only after every gate and final accounting.
    """
    if approved is not True:
        raise PermissionError('Explicit A1 approval required')
    import rasterio
    store = AcceptanceStore(client, scope, expected_scope_sha256=expected_scope_sha256, observer=observe)
    result = dict(status='a1_pixels_failed', gate='register_guard', b2_writes=0, model_fits=0,
        epoch=2020, scope_sha256=scope_sha256(scope), patch_qc=[], forward_invocations=0,
        claim='engineering acceptance only; no predictive improvement established')
    events, hook, identifier = client.meta.events, 'before-parameter-build.s3', 'clay-a1-exact-guard'
    events.register(hook, store.guard, unique_id=identifier)
    start = time.monotonic()
    vectors, date_indices, cell_indices = [], [], []
    arrays = None
    try:
        pairs = [scope['sources'][i:i+2] for i in range(0, 16, 2)]
        scenes = [pair[0]['scene_id'] for pair in pairs]
        result['scenes'] = scenes
        result['cells'] = list(scope['cells'])
        if len(references) != 96:
            raise ValueError('Missing reference masks')
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_PAM_ENABLED=False,
                          GDAL_HTTP_MAX_RETRY=0, VSI_CACHE=False):
            for di, pair in enumerate(pairs):
                refl, scl = pair
                if (refl['role'], scl['role']) != ('reflectance', 'scl') or refl['scene_id'] != scl['scene_id']:
                    raise ValueError('Pair order/identity drift')
                if refl['historical'] != scl['historical']:
                    raise ValueError('Paired grids differ')
                result['gate'] = 'G2_decode_scene_'+str(di)
                reflectance, rdiagnostics = read_source(store, refl)
                classification, sdiagnostics = read_source(store, scl)
                if di == 0:
                    result['gate'] = 'G3_C2a_parity'
                    result['c2a_parity'] = check_c2a_parity(store.logs, rdiagnostics+sdiagnostics, c2a)
                result['gate'] = 'G4_G7_scene_'+str(di)
                for ci, grid in enumerate(scope['cells']):
                    raw, extent = reflectance[grid]
                    classes, scl_extent = classification[grid]
                    if not np.array_equal(extent, scl_extent):
                        raise ValueError('Paired source extent mismatch')
                    patch = dict(reflectance=raw, scl=classes[0], extent=extent,
                        aoi=source_aoi(refl, grid, geometries), acquired_at=refl['acquired_at'])
                    row, vector = accept_patch(patch, references[(refl['scene_id'], grid)],
                                               encoder, torch, device, mask_config)
                    row.update(grid_id=grid, cell_index=ci, scene_id=refl['scene_id'], date_index=di,
                        acquired_at=refl['acquired_at'], reflectance_key=refl['key'], scl_key=scl['key'])
                    result['patch_qc'].append(row)
                    result['forward_invocations'] += row['forward_invocations']
                    if vector is not None:
                        vectors.append(vector); cell_indices.append(ci); date_indices.append(di)
                if observe:
                    observe(dict(stage='scene_completed', scene_index=di,
                                 patch_records=len(result['patch_qc']), forward_invocations=result['forward_invocations']))
        result['gate'] = 'G5_cell_aggregation_and_final_accounting'
        means, eligible_indices, summaries = [], [], []
        for ci, grid in enumerate(scope['cells']):
            selected = [i for i, index in enumerate(cell_indices) if index == ci]
            stack = np.asarray([vectors[i] for i in selected], dtype=np.float32).reshape(-1, 2048)
            dates = [pairs[date_indices[i]][0]['acquired_at'] for i in selected]
            vector, aggregation = aggregate_dates(stack, dates, 2020)
            summaries.append(dict(grid_id=grid, cell_index=ci, **aggregation))
            if vector is not None:
                means.append(vector); eligible_indices.append(ci)
        if len(result['patch_qc']) != 96 or not means or not vectors:
            raise ValueError('Incomplete patch accounting or no accepted cell-year')
        abstention_case = [row for row in result['patch_qc'] if row['grid_id'] == 'EPSG32644_E1415_N3920']
        if len(abstention_case) != 8 or any(row['encoded'] for row in abstention_case):
            raise ValueError('Prespecified AOI/context abstention control not reproduced')
        store.check()
        if (store.head_attempts != 16 or store.reserved_bytes != store.completed_bytes
                or store.get_attempts != len(store.logs)):
            raise ValueError('Final source request accounting failed')
        result.update(status=SUCCESS, gate='completed', cell_years=summaries,
            accepted_dates=len(vectors), accepted_cell_years=len(means), abstained_cell_years=12-len(means))
        arrays = dict(date_vectors=np.asarray(vectors, dtype=np.float32),
            date_cell_indices=np.asarray(cell_indices, dtype=np.int16),
            date_scene_indices=np.asarray(date_indices, dtype=np.int16),
            cell_vectors=np.asarray(means, dtype=np.float32),
            cell_indices=np.asarray(eligible_indices, dtype=np.int16))
        result['descriptive_similarity'] = cosine_diagnostic(arrays['date_vectors'], cell_indices)
    except Exception as exc:
        result.update(status='a1_pixels_failed', error_type=type(exc).__name__,
            error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    finally:
        events.unregister(hook, unique_id=identifier)
        result.update(reserved_bytes=store.reserved_bytes, completed_bytes=store.completed_bytes,
            range_get_attempts=store.get_attempts, head_attempts=store.head_attempts,
            range_receipts=store.logs, head_diagnostics=store.head_diagnostics,
            first_transport_error=store.first_error, unexpected_request=store.rejection,
            transport_failed=store.failed, elapsed_seconds=time.monotonic()-start)
    return result, arrays


def cosine_diagnostic(vectors, cell_indices):
    """Descriptive only: never a model-selection or acceptance threshold."""
    values = np.asarray(vectors, dtype=np.float64)
    norms = np.linalg.norm(values, axis=1)
    within, between = [], []
    for i in range(len(values)):
        for j in range(i):
            if norms[i] > 0 and norms[j] > 0:
                similarity = float(np.dot(values[i], values[j])/(norms[i]*norms[j]))
                (within if cell_indices[i] == cell_indices[j] else between).append(similarity)
    def summary(records):
        return dict(pairs=len(records), mean=float(np.mean(records)) if records else None,
                    minimum=min(records) if records else None, maximum=max(records) if records else None)
    return dict(within_cell=summary(within), between_cell=summary(between),
                zero_norm_vectors=int((norms == 0).sum()), used_as_acceptance_gate=False)


def archive_embeddings(arrays):
    """Only bounded numeric arrays; no object serialization, labels or raw pixels."""
    if arrays is None:
        arrays = {}
    expected = {'date_vectors', 'date_cell_indices', 'date_scene_indices', 'cell_vectors', 'cell_indices'}
    if arrays and set(arrays) != expected:
        raise ValueError('Unexpected embedding archive fields')
    if any(not isinstance(a, np.ndarray) or a.dtype.hasobject or not np.isfinite(a).all()
           for a in arrays.values()) or sum(a.nbytes for a in arrays.values()) > 2097152:
        raise ValueError('Unsafe/unbounded embedding arrays')
    output = io.BytesIO()
    np.savez_compressed(output, **arrays)
    return output.getvalue()
