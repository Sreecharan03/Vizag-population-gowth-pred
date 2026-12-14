"""Versioned 2018/2020 cohort and frozen-image feature extraction, not fitting."""
import hashlib
import io
import json
from datetime import datetime, timezone

import numpy as np

from src.models.clay_adapter import BANDS, prepare_patch, patch_window, pool_tokens
from src.models.clay_acceptance import perturb_invalid, configure_determinism
from src.models.clay_precision import encode_strict as encode
from src.labels.sentinel_joint_support import daily_masks
from src.preprocessing.scl_mask import MaskPolicy

MEANS = [r+'_filtered_mean' for r in ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')]
SUPPORT = [r+'_usable_fraction_of_aoi_pixels' for r in ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')]
STATE = ['built_fraction_t1', 'water_fraction_t1', 'elevation_mean_m', 'slope_mean_degrees',
         'neighbour_built_mean', 'neighbour_built_std']


def indices(grid):
    import re
    match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', grid)
    if not match: raise ValueError('Invalid grid ID')
    return int(match[1]), int(match[2])


def cohort_and_context(features, labels):
    import pandas as pd
    fcols = ['grid_id', 'epoch', 'aoi_fraction', *MEANS, *SUPPORT, 'elevation_mean_m', 'slope_mean_degrees']
    lcols = ['grid_id', 'start_epoch', 'end_epoch', 'built_fraction_t1', 'built_fraction_t2',
             'built_evidence_t1', 'built_evidence_t2', 'water_evidence_t1', 'water_fraction_t1']
    f, l = features[fcols].copy(), labels[lcols].copy()
    if (set(f.epoch) != {2018, 2020} or set(l.start_epoch) != {2018, 2020}
            or f.duplicated(['grid_id', 'epoch']).any() or l.duplicated(['grid_id', 'start_epoch']).any()
            or not l.end_epoch.eq(l.start_epoch+2).all()):
        raise ValueError('Input period/key drift')
    for column in ['built_evidence_t1', 'built_evidence_t2', 'water_evidence_t1']:
        if l[column].isna().any() or not pd.api.types.is_bool_dtype(l[column]):
            raise ValueError('Invalid evidence flags')
    rows = l.merge(f.rename(columns={'epoch': 'start_epoch'}), on=['grid_id', 'start_epoch'], validate='one_to_one')
    if len(rows) != len(l): raise ValueError('Missing start feature row')
    rows['issued'] = (rows.aoi_fraction.gt(0) & rows[SUPPORT].ge(.5).all(axis=1)
        & np.isfinite(rows[MEANS]).all(axis=1) & rows.built_evidence_t1
        & rows.built_fraction_t1.notna() & rows.built_fraction_t1.lt(.9)
        & rows.water_evidence_t1 & rows.water_fraction_t1.notna() & rows.water_fraction_t1.lt(.5))
    rows['scorable'] = rows.issued & rows.built_evidence_t2 & rows.built_fraction_t2.notna()
    rows['growth_label'] = np.where(rows.scorable, (rows.built_fraction_t2-rows.built_fraction_t1).ge(.1).astype(int), np.nan)
    rows['row_id'] = rows.grid_id+'_'+rows.start_epoch.astype(str)+'_'+rows.end_epoch.astype(str)
    rows['neighbour_built_mean'], rows['neighbour_built_std'] = np.nan, np.nan
    for year, part in rows.groupby('start_epoch'):
        values = {indices(r.grid_id): r.built_fraction_t1 for r in part.itertuples()
                  if r.built_evidence_t1 and np.isfinite(r.built_fraction_t1)}
        for i, row in part.iterrows():
            e, n = indices(row.grid_id)
            nearby = [values[(e+dx, n+dy)] for dx in (-1,0,1) for dy in (-1,0,1)
                      if (dx or dy) and (e+dx,n+dy) in values]
            if nearby:
                rows.loc[i, ['neighbour_built_mean', 'neighbour_built_std']] = [np.mean(nearby), np.std(nearby)]
    return rows.sort_values(['start_epoch', 'grid_id']).reset_index(drop=True)


def cutout(data, window, nodata):
    col, row = window['col_off'], window['row_off']
    height, width = data.shape[-2:]
    left, top, right, bottom = max(0,col), max(0,row), min(width,col+132), min(height,row+132)
    array = np.full((data.shape[0],132,132), nodata, dtype=data.dtype)
    extent = np.zeros((132,132), bool)
    if right > left and bottom > top:
        array[:,top-row:bottom-row,left-col:right-col] = data[:,top:bottom,left:right]
        extent[top-row:bottom-row,left-col:right-col] = True
    return array, extent


def aoi_patch(grid, geometries):
    from affine import Affine
    from rasterio.features import geometry_mask
    e, n = indices(grid)
    transform = Affine(10,0,e*500+250-660,0,-10,n*500+250+660)
    return geometry_mask(geometries, out_shape=(132,132), transform=transform, all_touched=False, invert=True)


def aggregate_year(date_vectors, accepted):
    if date_vectors.shape != (*accepted.shape,2048) or accepted.dtype != bool or not np.isfinite(date_vectors).all():
        raise ValueError('Date accumulator invalid')
    valid = accepted.sum(axis=1) >= 4
    means = np.asarray([date_vectors[i, accepted[i]].mean(axis=0,dtype=np.float64).astype(np.float32)
                        for i in np.flatnonzero(valid)],dtype=np.float32).reshape(-1,2048)
    return valid, means


def verify_c2a_files(paths, sources, c2a, windows):
    """Full-file hash pin plus C2a's saved 359 blocks and 24 decoded windows."""
    import rasterio
    from rasterio.windows import Window
    first = c2a['diagnostics'][0]['key']
    source_by_key = {s['key']:s for s in sources}
    for record in c2a['range_receipts']:
        with open(paths[record['key']], 'rb') as stream:
            stream.seek(record['start']); body = stream.read(record['end']-record['start']+1)
        if hashlib.sha256(body).hexdigest() != record['sha256']:
            raise ValueError('C2a source block parity failure')
    for row in c2a['diagnostics']:
        with rasterio.open(paths[row['key']]) as src:
            window = patch_window(row['grid_id'], tuple(src.transform))
            full = src.read(window=Window(window['col_off'],window['row_off'],132,132),
                            boundless=True, fill_value=src.nodata)
        if hashlib.sha256(full.tobytes()).hexdigest() != row['sha256_decoded_array']:
            raise ValueError('C2a decoded window parity failure')
    return dict(block_hashes=359, decoded_windows=24, passed=True)


def extract(paths, sources, cohort, boundary, encoder, torch, mask_config, *, golden, observe=None, batch_size=64):
    import rasterio
    from src.models.context_geometry import boundary_geometries
    from src.datasets.clay_screening_io import check_header
    configure_determinism(torch, 'cuda')
    geometries = boundary_geometries(boundary)
    all_grids = sorted(set(cohort.grid_id))
    aois = {g:aoi_patch(g,geometries) for g in all_grids}
    policy = MaskPolicy.from_mapping(mask_config)
    results, qc, reports = {}, [], []
    for epoch in (2018,2020):
        issued = sorted(cohort.loc[cohort.start_epoch.eq(epoch)&cohort.issued, 'grid_id'])
        grids = sorted(set(issued) | set(golden['cells']))
        selected = [s for s in sources if s['epoch']==epoch]
        pairs = [selected[i:i+2] for i in range(0,16,2)]
        accepted = np.zeros((len(grids),8), bool)
        date_vectors = np.zeros((len(grids),8,2048), np.float32)
        forwards, comparisons, spotchecks = 0, 0, []
        for di, pair in enumerate(pairs):
            r, s = pair
            stamp = datetime.strptime(r['acquired_at'],'%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
            if (stamp.year != epoch or stamp.month>3 or r['role']!='reflectance' or s['role']!='scl'
                    or r['scene_id']!=s['scene_id']): raise ValueError('Training adapter scene/time scope drift')
            with rasterio.open(paths[r['key']]) as src:
                header = check_header(src,r); raw=src.read()
            with rasterio.open(paths[s['key']]) as src:
                other=check_header(src,s); classes=src.read()
            if (header['transform'],header['width'],header['height']) != (other['transform'],other['width'],other['height']):
                raise ValueError('Paired grids mismatch')
            pending, positions, valids = [], [], []
            def flush():
                nonlocal forwards
                if not pending: return
                pixels=np.stack(pending)
                tokens=encode(encoder,pixels,torch,'cuda'); forwards += len(pixels)
                if not spotchecks:
                    repeat=encode(encoder,pixels,torch,'cuda'); forwards += len(pixels)
                    perturbed=encode(encoder,pixels.copy(),torch,'cuda'); forwards += len(pixels)
                    if not np.array_equal(tokens,repeat) or not np.array_equal(tokens,perturbed):
                        raise ValueError('Same-batch determinism failed')
                    spotchecks.append(dict(batch=len(pixels),same_batch_bitwise=True))
                for j,ci in enumerate(positions):
                    vector,_=pool_tokens(tokens[j],valids[j])
                    date_vectors[ci,di]=vector; accepted[ci,di]=True
                pending.clear(); positions.clear(); valids.clear()
            for ci,grid in enumerate(grids):
                w=patch_window(grid,header['transform'])
                values,extent=cutout(raw,w,-9999.)
                scl,scl_extent=cutout(classes,w,0)
                patch=dict(reflectance=values,scl=scl[0],aoi=aois[grid],extent=extent)
                normalized,valid,stats=prepare_patch(values,scl[0],aois[grid],extent,bands=BANDS,mask_config=mask_config)
                # Independent legacy 54px halo computation, newly decoded for this epoch;
                # NOT a reused 2020 reference mask or independent physical truth.
                reference=daily_masks(values[:,39:93,39:93],scl[0,39:93,39:93],policy)['valid']
                expected=reference&aois[grid][41:91,41:91]&extent[41:91,41:91]
                if not np.array_equal(valid[39:89,39:89],expected): raise ValueError('Legacy/adapter core mask parity failed')
                comparisons += 1
                qc.append(dict(epoch=epoch,grid_id=grid,date_index=di,accepted=stats['accepted'],
                    core_invalid=stats['core']['invalid_pixels'],context_invalid=stats['context']['invalid_pixels']))
                if stats['accepted']:
                    changed,_=perturb_invalid(patch,mask_config)
                    n2,v2,_=prepare_patch(changed['reflectance'],changed['scl'],changed['aoi'],changed['extent'],bands=BANDS,mask_config=mask_config)
                    if not np.array_equal(normalized,n2) or not np.array_equal(valid,v2):
                        raise ValueError('Invalid raw values changed normalized input')
                    pending.append(normalized);positions.append(ci);valids.append(valid)
                    if len(pending)==batch_size: flush()
            flush()
            if observe: observe(dict(stage='scene_embeddings_complete',epoch=epoch,date_index=di,accepted=int(accepted[:,di].sum())))
            del raw,classes
        eligible,means=aggregate_year(date_vectors,accepted)
        output=dict(grids=np.asarray(grids,dtype='U32'),eligible=eligible,accepted_dates=accepted.sum(axis=1).astype(np.int16),
                    cell_indices=np.flatnonzero(eligible).astype(np.int32),vectors=means)
        if epoch==2020:
            maximum=0.
            for j,old_index in enumerate(golden['indices']):
                grid=golden['cells'][old_index]; ci=grids.index(grid)
                if not eligible[ci]: raise ValueError('A1 accepted cell now abstains')
                value=means[np.flatnonzero(eligible).tolist().index(ci)]
                delta=float(np.max(np.abs(value-golden['vectors'][j])))
                maximum=max(maximum,delta)
                if not np.allclose(value,golden['vectors'][j],atol=1e-5,rtol=1e-5):
                    if observe: observe(dict(stage='golden_parity_failed',grid_id=grid,
                        maximum_absolute_difference=delta,atol=1e-5,rtol=1e-5))
                    raise ValueError('Batch features differ from pinned A1 golden vector')
            output['golden_max_absolute_difference']=maximum
        results[epoch]=output
        reports.append(dict(epoch=epoch,issued_cells=len(issued),engineering_cells=len(grids),
            accepted_dates=int(accepted.sum()),eligible_cells=int(eligible.sum()),
            mask_parity_records=comparisons,forward_patch_invocations=forwards,spotchecks=spotchecks))
    return results,qc,reports


def pack_embeddings(results):
    bodies={}
    for year,result in results.items():
        stream=io.BytesIO()
        np.savez_compressed(stream,**{k:v for k,v in result.items() if isinstance(v,np.ndarray)})
        bodies[str(year)+'.npz']=stream.getvalue()
    return bodies
