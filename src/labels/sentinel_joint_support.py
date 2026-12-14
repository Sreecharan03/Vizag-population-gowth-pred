"""Joint seasonal Sentinel/DW support diagnostics. No IO, fitting or relabelling."""
import math
import numpy as np
from src.datasets.clay_range_plan import validate_sources
from src.datasets.sentinel_patch_review import measured_config
from src.labels.dw_pixel_expansion import fixed_cases, case_grid
from src.labels.dw_pixel_diagnosis import EPOCHS, validate_cube
from src.preprocessing.scl_mask import MaskPolicy, build_valid_mask


def frozen_policy(config):
    expected = dict(valid_classes=[4,5,6,7],invalid_classes=[0,1,3,8,9,10,11],
        dark_class_2_valid=False,dilate_classes=[3,8,9,10,11],dilation_radius_pixels=2,
        unknown_classes_invalid=True)
    if config['mask'] != expected or config['composite']['min_valid_observations'] != 4:
        raise ValueError('Joint diagnosis must preserve existing mask and four-date policy')
    return MaskPolicy.from_mapping(config['mask'])


def scope_plan(plan, preflight, prior_receipt, config):
    """Conservative saved-range envelope, NOT execution authority or new IO.

    The old merged tile intervals lack a lossless tile-index->offset map. Reuse
    their tested superset rather than claiming a newly minimized byte budget.
    """
    frozen_policy(config)
    cases = fixed_cases(plan)
    sources = preflight['scene_sources']; validate_sources(sources)
    if (preflight['parent_plan_sha256'] != 'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'
            or prior_receipt['status'] != 'individual_dates_rendered_interpretation_pending'):
        raise ValueError('Saved preflight/review identity mismatch')
    if prior_receipt['source_identities'] != preflight['scene_plan']['raster_identities_head_only']:
        raise ValueError('Old source evidence does not bind saved plan')
    outer = dict(range_block_bytes=262144,maximum_source_bytes=1837790536,maximum_requests=7019)
    measured = measured_config(preflight['scene_plan'],preflight,outer)
    identities = {s['key']:s for s in sources}
    previous = set()
    for item in prior_receipt['range_receipts']:
        spec = identities.get(item['key'])
        if spec is None or item['end']-item['start']+1 != item['bytes']:
            raise ValueError('Invalid successful range receipt')
        # Old range records omit VersionId; their pinned source_identities above
        # bind it. Never invent a newly resolved/latest object version.
        previous.add((item['key'],spec['version_id'],item['start'],item['end']))
    records = []
    historical = {r['key']:r for r in preflight['rasters']}
    for source in sources:
        saved = historical[source['key']]
        if saved['version_id'] != source['version_id']: raise ValueError('Historical version mismatch')
        a,b,x0,d,e,y0 = saved['transform'][:6]
        if [a,b,d,e] != [10,0,0,-10]: raise ValueError('Noncanonical Sentinel grid')
        windows = []; old_windows = {w['grid_id']:w for w in saved['windows']}
        nx,ny = math.ceil(saved['width']/saved['tile_width']),math.ceil(saved['height']/saved['tile_height'])
        planes = saved['bands'] if saved['planar_configuration'] == 2 else 1
        for case in cases:
            transform = case_grid(case); col = (transform[2]-20-x0)/10; row = (y0-transform[5]-20)/10
            if col != int(col) or row != int(row): raise ValueError('Misregistered source/cell grid')
            col,row = int(col),int(row)
            if col < 0 or row < 0 or col+54 > saved['width'] or row+54 > saved['height']:
                raise ValueError('Source-edge case needs separately specified padding; no guessing')
            indices = {p*nx*ny+r*nx+c for p in range(planes)
                for r in range(row//saved['tile_height'],math.ceil((row+54)/saved['tile_height']))
                for c in range(col//saved['tile_width'],math.ceil((col+54)/saved['tile_width']))}
            if not indices <= set(old_windows[case['grid_id']]['tile_indices']):
                raise ValueError('New window requires unmeasured tile metadata')
            windows.append(dict(grid_id=case['grid_id'],source_window=[col,row,54,54],core=[2,2,50,50],
                tile_indices=sorted(indices),aoi_transform=transform))
        indices = measured['allowed_blocks'][source['key']]
        for index in indices:
            start,end = index*262144,min((index+1)*262144,source['bytes'])-1
            if (source['key'],source['version_id'],start,end) not in previous:
                raise ValueError('Candidate interval absent from prior successful decoder receipt')
        records.append(dict(**source,windows=windows,allowed_block_indices=indices,
            candidate_bytes=sum(min(262144,source['bytes']-i*262144) for i in indices),
            candidate_gets=len(indices)))
    return dict(status='joint_support_scope_planned_no_execution',sources=records,
        cases=[dict(grid_id=c['grid_id'],group=c['group']) for c in cases],
        source_count=48,scene_pairs=24,cell_date_records=288,raster_windows=576,
        maximum_head_attempts=48,maximum_range_gets=measured['maximum_requests'],
        maximum_source_bytes=measured['maximum_source_bytes'],range_block_bytes=262144,
        window_pixels=54,core_pixels=50,primary_support_minimum_dates=4,
        diagnostic_support_curve_dates=list(range(1,9)),
        new_earthengine_requests=0,new_boundary_requests=0,weights_downloaded=0,model_fits=0,
        execution_authorized=False,b2_writes_authorized=False,labels_changed=False,
        candidate_envelope_is_minimized=False,complete_decoder_coverage_guaranteed=False,
        qualification='Conservative previously decoded range superset. Stop on any unplanned decoder request; no cap expansion or automatic retry.')


def daily_masks(reflectance, scl, policy):
    if (reflectance.shape != (6,54,54) or scl.shape != (54,54)
            or not np.issubdtype(reflectance.dtype,np.floating)
            or not np.issubdtype(scl.dtype,np.integer) or not np.isin(scl,range(12)).all()):
        raise ValueError('Invalid six-band halo patch or SCL schema')
    finite = np.isfinite(reflectance).all(axis=0) & (reflectance != -9999).all(axis=0)
    valid,_ = build_valid_mask(scl,policy,reflectance_valid=finite)
    # Dilate on the halo BEFORE cropping; outside-core cloud seeds matter.
    return dict(valid=valid[2:52,2:52].copy(),finite=finite[2:52,2:52].copy(),
        scl=scl[2:52,2:52].astype('uint8',copy=True))


def compare_support(cubes, valid_dates, aoi, full_counts):
    if aoi.shape != (50,50) or aoi.dtype != np.dtype('bool'):
        raise ValueError('Invalid AOI mask')
    counts = {}
    for year in EPOCHS:
        validate_cube(cubes[year],full_counts[year])
        valid = valid_dates[year]
        if valid.shape != (8,50,50) or valid.dtype != np.dtype('bool'):
            raise ValueError('Exactly eight bound daily boolean masks required')
        counts[year] = valid.sum(axis=0)
    curve = []
    for minimum in range(1,9):
        supports = {y:aoi & (counts[y] >= minimum) & (cubes[y]['full_label_count'] > 0)
            & (cubes[y]['selected_label_count'] > 0) for y in EPOCHS}
        stable = np.logical_and.reduce([supports[y] for y in EPOCHS]); n = int(stable.sum())
        fractions = []
        for year in EPOCHS:
            row = dict(epoch=year,paired_epoch_pixels=int(supports[year].sum()))
            for subset in ('full','selected'):
                built = int(np.count_nonzero(stable & (cubes[year][subset+'_mode'] == 6)))
                row[subset+'_built_pixels'] = built if n else None
                row[subset+'_built_fraction'] = built/n if n else None
            fractions.append(row)
        transitions = []
        for i,j in ((0,1),(1,2)):
            row = dict(start_epoch=EPOCHS[i],end_epoch=EPOCHS[j])
            for subset in ('full','selected'):
                delta = (fractions[j][subset+'_built_pixels']-fractions[i][subset+'_built_pixels']) if n else None
                row[subset+'_fraction_change'] = delta/n if n else None
                row[subset+'_growth_at_10pp'] = delta*10 >= n if n else None
            transitions.append(row)
        curve.append(dict(minimum_dates=minimum,common_all_epochs_pixels=n,
            fractions=fractions,transitions=transitions))
    return dict(status='joint_seasonal_support_diagnostic_only',primary_minimum_dates=4,
        support_curve=curve,production_labels_changed=False,training_authorized=False,
        future_endpoint_support_used_for_diagnostic_only=True,
        daily_dw_sentinel_joint_masks_established=False,independent_truth_validated=False)
