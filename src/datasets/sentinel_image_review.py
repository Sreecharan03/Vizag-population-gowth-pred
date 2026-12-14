"""Read-only case selection and provenance planning; never opens a raster."""
from __future__ import annotations

import hashlib
import io
import json
import re
from datetime import datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from src.datasets.sentinel_evidence_audit import METRICS, validate_frames
from src.datasets.scientific_design_audit import encode
from src.labels.growth_labels import manifest_output_identity
from src.storage.archive_publish import exact_versions


def scopes(config, sources):
    gets = {s['key'] for s in sources.values()}
    gets.add(config['scene_manifest_key'])
    heads = set()
    for year in config['epochs']:
        root = config['dw_prefix'].format(epoch=year)
        gets.add(f'{root}dynamic_world_{year}_pilot_manifest.json')
        heads.update(f'{root}dynamic_world_{year}_{role}.tif' for role in config['dw_roles'])
        root = config['composite_prefix'].format(epoch=year)
        heads.update(f'{root}{role}.tif' for role in config['composite_roles'])
    return gets, heads


def validate_policy(config, sources):
    if (config.get('execution_approved') is not True or
            config.get('b2_writes_authorized') is not False or
            config.get('model_fits_authorized') is not False):
        raise PermissionError('Approved read-only scope required')
    gets, heads = scopes(config, sources)
    if (set(sources) != {'evidence', 'evidence_manifest', 'labels', 'label_manifest', 'grid'}
            or len(gets) != 9 or len(heads) != 15 or gets & heads
            or sum(s['bytes'] for s in sources.values()) + 4*config['maximum_metadata_bytes']
            > config['maximum_source_bytes']):
        raise ValueError('Source scope/budget mismatch')


def make_guard(bucket, config, sources):
    gets, heads = scopes(config, sources)
    seen = set()
    def guard(model, params, **kwargs):
        op = model.name
        key = params.get('Prefix') if op == 'ListObjectVersions' else params.get('Key')
        if (op not in {'ListObjectVersions', 'HeadObject', 'GetObject'} or
                params.get('Bucket') != bucket or key not in gets | heads):
            raise PermissionError('Operation outside review scope')
        if op != 'ListObjectVersions' and not params.get('VersionId'):
            raise PermissionError('Explicit object version required')
        if op == 'GetObject':
            if key not in gets or key in seen or 'Range' in params:
                raise PermissionError('Raster/read-again/range GET forbidden')
            seen.add(key)
    return guard


class Reader:
    def __init__(self, client, bucket, config, sources):
        self.client, self.bucket, self.config = client, bucket, config
        self.gets, self.heads = scopes(config, sources)
        self.pinned = {s['key'] for s in sources.values()}
        self.total, self.seen, self.identities = 0, set(), {}

    def identity(self, key, expected=None):
        if key not in self.gets | self.heads:
            raise PermissionError('Unknown source')
        versions = exact_versions(self.client, self.bucket, key)
        if len(versions) != 1 or not versions[0].get('IsLatest') or not versions[0].get('Size'):
            raise ValueError('Missing or ambiguous object history')
        item = versions[0]
        identity = {'key': key, 'bytes': item['Size'], 'version_id': item['VersionId']}
        head = self.client.head_object(Bucket=self.bucket, Key=key, VersionId=item['VersionId'])
        if head.get('VersionId') != item['VersionId'] or head['ContentLength'] != item['Size']:
            raise ValueError('HEAD identity mismatch')
        metadata_hash = head.get('Metadata', {}).get('sha256')
        if expected:
            for field in ('bytes', 'version_id'):
                if field in expected and expected[field] != identity[field]:
                    raise ValueError('Historical identity mismatch')
            if metadata_hash and expected.get('sha256') and metadata_hash != expected['sha256']:
                raise ValueError('Historical hash metadata mismatch')
        identity['expected_sha256'] = (expected or {}).get('sha256')
        identity['metadata_sha256'] = metadata_hash
        identity['payload_hash_verified'] = False
        return identity

    def read(self, key, expected=None):
        if key not in self.gets or key in self.seen:
            raise PermissionError('Forbidden or repeated payload read')
        identity = self.identity(key, expected)
        size = identity['bytes']
        cap = expected['bytes'] if key in self.pinned else self.config['maximum_metadata_bytes']
        if size > cap or self.total + size > self.config['maximum_source_bytes']:
            raise ValueError('Payload ceiling exceeded before GET')
        self.seen.add(key)
        self.total += size
        response = self.client.get_object(Bucket=self.bucket, Key=key, VersionId=identity['version_id'])
        try:
            if response.get('ContentLength') != size or response.get('VersionId') != identity['version_id']:
                raise ValueError('GET identity mismatch')
            body = response['Body'].read(size)
        finally:
            response['Body'].close()
        digest = hashlib.sha256(body).hexdigest()
        if len(body) != size or any(h and h != digest for h in
                (identity['expected_sha256'], identity['metadata_sha256'])):
            raise ValueError('Payload length/hash mismatch')
        identity.update(sha256=digest, payload_hash_verified=bool(identity['expected_sha256']),
                        hash_basis='historical pin' if identity['expected_sha256'] else 'new observation; not independent historical verification')
        self.identities[key] = identity
        return body


def select_cells(evidence, labels, config):
    years = config['epochs']
    frames = {y: evidence[evidence.epoch.eq(y)].set_index('grid_id').sort_index() for y in years}
    a, b, c = (frames[y] for y in years)
    supported = a.evidence_available & b.evidence_available & c.evidence_available
    d1, d2 = b.modal_built_fraction-a.modal_built_fraction, c.modal_built_fraction-b.modal_built_fraction
    order = lambda i: (hashlib.sha256(f"{config['seed']}|{i}".encode()).hexdigest(), i)
    candidates = {
        'drop_rebound': list(a.index[supported & d1.le(-config['reversal_magnitude']) & d2.ge(config['reversal_magnitude'])]),
        'stable': list(a.index[supported & d1.abs().le(config['stable_magnitude']) & d2.abs().le(config['stable_magnitude'])]),
        'sustained_growth': list(a.index[supported & d1.ge(config['reversal_magnitude']) & d2.ge(config['reversal_magnitude'])]),
    }
    pair = labels[labels.start_epoch.eq(years[1]) & labels.end_epoch.eq(years[2])].set_index('grid_id').reindex(a.index)
    threshold = float(pair.candidate_threshold_fraction.iloc[0])
    near = supported & pair.label_eligible & (d2-threshold).abs().le(config['near_threshold_distance'])
    candidates['near_below'] = list(a.index[near & d2.lt(threshold)])
    candidates['near_at_or_above'] = list(a.index[near & d2.ge(threshold)])
    picked, used, unmatched = [], set(), []
    def add(i, group, matched=None):
        used.add(i)
        picked.append({'grid_id': i, 'group': group, 'matched_reversal': matched,
                       'endpoints': {str(y): {m: float(frames[y].loc[i, m]) for m in METRICS} for y in years}})
    reversals = sorted(candidates['drop_rebound'], key=order)[:config['reversal_count']]
    for i in reversals:
        add(i, 'drop_rebound')
    for i in reversals:
        eligible = [j for j in candidates['stable'] if j not in used
                    and abs(a.loc[j, 'modal_built_fraction']-a.loc[i, 'modal_built_fraction']) <= config['match_fraction']
                    and abs(a.loc[j, 'mean_valid_observation_count']-a.loc[i, 'mean_valid_observation_count']) <= config['match_support']]
        if not eligible:
            unmatched.append(i)
            continue
        j = min(eligible, key=lambda j: (abs(a.loc[j, 'modal_built_fraction']-a.loc[i, 'modal_built_fraction']),
                    abs(a.loc[j, 'mean_valid_observation_count']-a.loc[i, 'mean_valid_observation_count']), order(j)))
        add(j, 'stable_comparison', i)
    for group, count in [('sustained_growth', config['growth_count']), ('near_below', 1), ('near_at_or_above', 1)]:
        for i in sorted(set(candidates[group])-used, key=order)[:count]:
            add(i, group)
    if len(picked) > config['maximum_cells']:
        raise ValueError('Selection exceeds cell cap')
    return {'candidate_counts': {k: len(v) for k, v in candidates.items()}, 'selected': picked,
            'unmatched_reversals': unmatched, 'selected_count': len(picked),
            'sampling': 'deterministic diagnostic selection; not representative or causal'}


def attach_geometry(selection, grid, ids, config):
    if (grid.crs is None or grid.grid_id.isna().any() or grid.grid_id.duplicated().any()
            or set(grid.grid_id) != set(ids) or grid.geometry.isna().any()
            or grid.geometry.is_empty.any() or not grid.geometry.is_valid.all()):
        raise ValueError('Grid key/geometry mismatch')
    metric = grid.to_crs(config['metric_crs']).set_index('grid_id')
    if not np.isfinite(metric.total_bounds).all():
        raise ValueError('Invalid projected bounds')
    for item in selection['selected']:
        row = metric.loc[item['grid_id']]
        item['footprint_bounds_m'] = list(row.geometry.bounds)
        item['geometry_wkt'] = row.geometry.wkt
        item['aoi_fraction'] = float(row.aoi_fraction)
        item['geometry_note'] = 'Published full grid square, not AOI-clipped polygon'


def timestamp(token, year):
    result = datetime.strptime(token, '%Y%m%dT%H%M%S')
    if result.year != year or result.month not in (1, 2, 3):
        raise ValueError('Acquisition outside declared seasonal epoch')
    return result.isoformat() + 'Z'


def compare_dates(scenes, manifest, year, config):
    rows = [r for r in scenes if int(r['epoch']) == year]
    names = [r['scene_id'] for r in rows]
    if len(names) != config['expected_scenes_per_epoch'] or len(set(names)) != len(names):
        raise ValueError('Sentinel scene count/uniqueness mismatch')
    sentinel = []
    for name in names:
        match = re.match(r'^S2[ABC]_MSIL2A_(\d{8}T\d{6})_', name)
        if not match:
            raise ValueError('Unparseable Sentinel acquisition identity')
        sentinel.append(timestamp(match[1], year))
    if manifest.get('epoch') != year or manifest.get('source_collection') != 'GOOGLE/DYNAMICWORLD/V1':
        raise ValueError('Dynamic World epoch/collection mismatch')
    assets = manifest.get('source_assets')
    if assets is None:
        return {'year': year, 'sentinel_scenes': names, 'sentinel_times': sorted(sentinel),
                'dw_date_status': 'unknown: source asset identifiers absent', 'date_comparison': None}
    if (not isinstance(assets, list) or len(assets) != manifest['source_asset_count']
            or len(set(assets)) != len(assets)):
        raise ValueError('DW asset count/uniqueness mismatch')
    tokens = set()
    for asset in assets:
        token = asset.rsplit('/', 1)[-1].split('_')[0]
        timestamp(token, year)
        tokens.add(token)
    if len(tokens) != manifest['acquisition_count']:
        raise ValueError('DW acquisition count mismatch')
    dw_times = sorted(timestamp(t, year) for t in tokens)
    sd, dd = {s[:10] for s in sentinel}, {s[:10] for s in dw_times}
    return {'year': year, 'sentinel_scenes': sorted(names), 'sentinel_times': sorted(sentinel),
            'dw_assets': sorted(assets), 'dw_acquisition_times': dw_times,
            'dw_date_status': 'parsed from published system:index acquisition tokens',
            'date_comparison': {'common_dates': sorted(sd & dd), 'sentinel_only_dates': sorted(sd-dd),
                                'dw_only_dates': sorted(dd-sd)},
            'qualification': 'Different observation sets are not proof of cause; composite tags and per-cell masking not read'}


def run(client, bucket, config, sources, audit_config, label_config, historical):
    validate_policy(config, sources)
    reader = Reader(client, bucket, config, sources)
    frames = {}
    for mr, tr in [('evidence_manifest', 'evidence'), ('label_manifest', 'labels')]:
        manifest = json.loads(reader.read(sources[mr]['key'], sources[mr]))
        bound = manifest_output_identity(manifest, sources[tr]['key'])
        if any(bound.get(k) != sources[tr][k] for k in ('bytes', 'sha256')) or (
                bound.get('version_id') and bound['version_id'] != sources[tr]['version_id']):
            raise ValueError('Table/manifest provenance mismatch')
        frames[tr] = pd.read_parquet(io.BytesIO(reader.read(sources[tr]['key'], sources[tr])))
    validate_frames(frames['evidence'], frames['labels'], audit_config, label_config)
    grid = gpd.read_file(io.BytesIO(reader.read(sources['grid']['key'], sources['grid'])))
    selection = select_cells(frames['evidence'], frames['labels'], config)
    attach_geometry(selection, grid, frames['evidence'].grid_id.unique(), config)
    scene_key = config['scene_manifest_key']
    scenes = [json.loads(line) for line in reader.read(scene_key, historical.get(scene_key)).splitlines() if line]
    provenance, rasters = [], []
    for year in config['epochs']:
        root = config['dw_prefix'].format(epoch=year)
        key = f'{root}dynamic_world_{year}_pilot_manifest.json'
        manifest = json.loads(reader.read(key, historical.get(key)))
        provenance.append(compare_dates(scenes, manifest, year, config))
        for role in config['dw_roles']:
            key = f'{root}dynamic_world_{year}_{role}.tif'
            expected = manifest_output_identity(manifest, key)
            rasters.append(reader.identity(key, expected))
        root = config['composite_prefix'].format(epoch=year)
        for role in config['composite_roles']:
            key = f'{root}{role}.tif'
            if key not in historical:
                raise ValueError('Historical composite identity missing')
            rasters.append(reader.identity(key, historical[key]))
    result = {'status': 'image_review_metadata_complete_raster_gate_pending',
              'source_bytes_read': reader.total, 'b2_writes': 0, 'model_fits': 0, 'raster_payloads_read': 0,
              'contract_version': config['contract_version'], 'configuration': config,
              'sources': reader.identities, 'raster_identities_head_only': rasters,
              'selection': selection, 'provenance': provenance,
              'metric_crs': config['metric_crs'], 'independent_ground_truth_validated': False,
              'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if len(encode(result)) > config['maximum_receipt_bytes']:
        raise ValueError('Receipt exceeds approved ceiling')
    return result
