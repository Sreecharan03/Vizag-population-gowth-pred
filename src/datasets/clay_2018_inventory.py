"""Saved-metadata admission plan for 2018. No B2, pixels, weights or fitting.

Earlier Clay metadata wrappers intentionally admit only 2020/2022/2024.
Do not broaden those completed scopes: a future 2018 reader needs its own
approval, tests and frozen request guard.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

AUDIT_SHA = 'd479185ce1f4204b71574f9aa8a9d3c679c81b38793a5e24fd8dc82a362e2f8e'
ARCHIVE_SHA = 'c5bff3ce9f5c9eda92bf0e7f01f310f1e65b19443e3876662bbb2f078d8df7a8'
PREFIX = 'vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/2018/'
MANIFEST = 'vizag-geoai/v2/manifests/scene_extraction_manifest.jsonl'
MANIFEST_SHA = '9168f92fb3ed33694c06b643e9d8a533899206cd8bf0a77633ed93955e8ebe6e'
GRID_SHA = 'e5739a996f51cabe0edbb976390bd0070cd2e0e333d90b1652847a0b6e4d2f8f'


def pinned_json(body, expected):
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError('Saved inventory input hash mismatch')
    return json.loads(body)


def unique(records):
    result = {}
    for row in records:
        if row['key'] in result:
            raise ValueError('Duplicate saved identity')
        result[row['key']] = row
    return result


def identity(row):
    if (type(row['bytes']) is not int or row['bytes'] <= 0 or
            not isinstance(row['version_id'], str) or not row['version_id'] or row['version_id'] == 'null'
            or not re.fullmatch('[a-f0-9]{64}', row['sha256'])):
        raise ValueError('Incomplete historical identity')
    return {k: row[k] for k in ('key', 'version_id', 'bytes', 'sha256')}


def build_inventory(audit, archive, grid_manifest, *, audit_bytes):
    """Schema validation separate from byte-pin gate, to permit fault tests."""
    archived = unique(archive['publication']['archived_snapshots'])
    snapshots = [r for r in archived.values() if r['source_path'] == 'results/phase3/storage_audit.json']
    if (len(snapshots) != 1 or snapshots[0]['sha256'] != AUDIT_SHA
            or snapshots[0]['bytes'] != audit_bytes or not snapshots[0]['exact_version_readback_verified']):
        raise ValueError('Audit/archive lineage mismatch')
    if audit['audit']['bucket'] != 'satilliate-images':
        raise ValueError('Unexpected historical bucket')
    records = unique(audit['audit']['checked_identities'])
    manifest = identity(records[MANIFEST])
    if manifest['sha256'] != MANIFEST_SHA or manifest['bytes'] != 34713:
        raise ValueError('Extraction manifest identity drift')
    grid_rows = [r for r in grid_manifest['outputs'] if r['name'] == 'analysis_grid.geojson']
    if (grid_manifest['contract_version'] != '4.1.0' or grid_manifest['metric_crs'] != 'EPSG:32644'
            or grid_manifest['anchor_m'] != [0, 0] or not grid_manifest['geometry_only']
            or len(grid_rows) != 1 or not grid_rows[0]['exact_version_readback_verified']):
        raise ValueError('Grid publication lineage mismatch')
    grid = identity(grid_rows[0])
    if grid['sha256'] != GRID_SHA or grid['bytes'] != 2816012:
        raise ValueError('Frozen analysis grid identity drift')
    sources, pairs = [], {}
    for row in records.values():
        if not row['key'].startswith(PREFIX):
            continue
        match = re.fullmatch(r'(S2[AB]_MSIL2A_(2018\d{4}T\d{6})_N\d{4}_R\d{3}_T44QQE_\d{8}T\d{6})_(reflectance|scl)\.tif',
                             row['key'][len(PREFIX):])
        if not match:
            raise ValueError('Invalid 2018 scene/role/tile path')
        scene, acquired, role = match.groups()
        stamp = datetime.strptime(acquired, '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        if not datetime(2018, 1, 1, tzinfo=timezone.utc) <= stamp < datetime(2018, 4, 1, tzinfo=timezone.utc):
            raise ValueError('2018 acquisition outside Jan-Mar cutoff')
        roles = pairs.setdefault(scene, {})
        if role in roles:
            raise ValueError('Duplicate 2018 scene role')
        spec = dict(identity(row), scene_id=scene, epoch=2018, role=role,
            acquired_at=stamp.isoformat(), sha256_metadata_present=row['sha256_metadata_present'],
            current_head_verified=False, tiff_layout_verified=False,
            whole_raster_hash_reverified=False,
            hash_qualification='Historical audit/manifest pin; not a fresh whole-raster hash')
        roles[role] = spec
        sources.append(spec)
    if len(sources) != 16 or len(pairs) != 8 or any(set(p) != {'reflectance', 'scl'} for p in pairs.values()):
        raise ValueError('Expected eight complete 2018 scene pairs')
    dates = {spec['acquired_at'][:10] for spec in sources}
    if len(dates) != 8:
        raise ValueError('Eight unique acquisition dates required')
    sources.sort(key=lambda s: (s['acquired_at'], s['scene_id'], s['role']))
    metadata_cap = 4*1024*1024
    proposal = dict(status='proposed_not_authorized', execution_approved=False,
        runtime='modal', profile='sankar132095', environment='main', python='3.12',
        worker=dict(cpu=2, memory_mib=4096, timeout_seconds=600, retries=0, gpu=None),
        source_manifest=manifest, geometry_only_grid=grid,
        maximum_tiff_metadata_payload_bytes=metadata_cap, metadata_range_block_bytes=4096,
        maximum_tiff_range_gets=1024, maximum_tiff_heads=16,
        control_object_gets=2, control_object_heads=2,
        maximum_combined_payload_bytes=metadata_cap+manifest['bytes']+grid['bytes'],
        maximum_total_gets=1026, maximum_total_heads=18,
        byte_cap_is_a_proposed_ceiling_not_measured_demand=True,
        list_operations=0, b2_writes=0, raster_decode_calls=0, checkpoint_bytes=0,
        encoder_forwards=0, model_fits=0, sdk_total_max_attempts=1,
        expected_grid_cells=6371, maximum_cell_date_candidates=6371*8,
        maximum_source_windows=6371*16, scientific_cohort_selection=False,
        source_manifest_get='Exact-version bounded full GET of the small JSONL only',
        grid_get='Exact-version bounded full GET of the geometry-only GeoJSON only',
        tiff_access='Aligned bounded metadata ranges only; adjacent compressed pixel bytes may share a range; no decoding',
        complete_decoder_budget=False, downstream_pixel_execution_approved=False,
        outputs=dict(b2_paths=[], create_only=True, maximum_combined_bytes=8*1024*1024,
            proposed_local_directory='results/scientific_design_review/clay-2018-admission-1.0.0/metadata-attempt-1/',
            names=['receipt.json', 'source-lock.json', 'primary-tags.json', 'primary-range-plan.json', 'windows.npz']))
    return dict(status='saved_2018_identity_inventory_complete_no_live_admission',
        contract='clay-2018-admission-1.0.0', epoch=2018, bucket='satilliate-images',
        source_count=16, scene_count=8, acquired_dates=sorted(dates), sources=sources,
        total_historical_object_bytes=sum(s['bytes'] for s in sources),
        historical_audit_snapshot=identity(snapshots[0]), historical_audit_date=audit['recorded_date'],
        source_manifest=manifest, geometry_only_grid=grid, metadata_proposal=proposal,
        b2_requests=0, earthengine_requests=0, weights_downloaded=0, model_fits=0,
        labels_changed=False, forecast_improvement_established=False,
        unresolved=['Exact TIFF headers/primary tile arrays and source-to-grid geometry',
            'Manifest payload reconciliation against all 16 historical identities',
            'Current readability of the pinned object versions (no latest fallback)',
            'Complete decoder/cache/mask/read-ahead budget for the selected batch cohort',
            '2018 real-pixel acceptance and valid-date/coverage evidence',
            'Existing A1 acquisition validator excludes 2018; a versioned training adapter is required, not reuse of A1 scope',
            'Claim scope, context AOI policy, matched controls, tuning grid, operating rule and minimum useful effect',
            'Pretraining overlap disclosure and genuinely untouched confirmation feasibility'])


def load_inventory(audit_body, archive_body, grid_body, *, grid_sha256):
    audit = pinned_json(audit_body, AUDIT_SHA)
    archive = pinned_json(archive_body, ARCHIVE_SHA)
    grid = pinned_json(grid_body, grid_sha256)
    return build_inventory(audit, archive, grid, audit_bytes=len(audit_body))
