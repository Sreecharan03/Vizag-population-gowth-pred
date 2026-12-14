"""Offline historical DW manifest validation; no storage client or pixel IO.

Pins are observations, not independent ground truth. Source-list agreement does
not establish algorithm-version or pixel equality. Mismatches remain evidence.
"""
import hashlib
import json
import math
import re
from datetime import datetime

PREFIX = 'vizag-geoai/v2/labels/dynamic_world/contract-5.1.1/'
ROLES = {'built_statistics', 'label_mode', 'valid_count'}
FIELDS = {'contract_version', 'epoch', 'source_collection', 'tile',
          'supersedes_contract', 'supersession_reason', 'boundary', 'window',
          'source_assets', 'source_asset_count', 'acquisition_count', 'outputs', 'grid'}


def integer(value, minimum=1):
    return type(value) is int and value >= minimum


def identity(value):
    if (not isinstance(value, dict) or not isinstance(value.get('key'), str)
            or not value['key'] or not integer(value.get('bytes'))
            or not isinstance(value.get('sha256'), str)
            or re.fullmatch('[0-9a-f]{64}', value['sha256']) is None):
        raise ValueError('Malformed object identity')


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError('Nonfinite JSON constant')


def verify_manifest(body, pin, epoch, expected_grid, expected_boundary,
                    expected_outputs, catalog_indices):
    """Validate one bounded payload against explicit, separately pinned inputs.

    This function never fetches data. Caller must verify the input-reference
    hashes and the version-pinned transport separately before invoking it.
    """
    if type(epoch) is not int or epoch not in (2020, 2022, 2024):
        raise ValueError('Unapproved epoch')
    identity(pin)
    if (pin['key'] != f'{PREFIX}{epoch}/dynamic_world_{epoch}_pilot_manifest.json'
            or not isinstance(pin.get('version_id'), str) or not pin['version_id']
            or pin['version_id'] == 'null' or pin['bytes'] > 16384):
        raise ValueError('Manifest pin outside scope')
    if (not isinstance(body, bytes) or len(body) != pin['bytes']
            or hashlib.sha256(body).hexdigest() != pin['sha256']):
        raise ValueError('Manifest payload size/hash mismatch')
    doc = json.loads(body, object_pairs_hook=_pairs, parse_constant=_reject_constant)
    if not isinstance(doc, dict) or set(doc) != FIELDS:
        raise ValueError('Unexpected manifest schema')
    if (type(doc['epoch']) is not int or doc['epoch'] != epoch
            or doc['contract_version'] != '5.1.1-dynamic-world-aoi-mask'
            or doc['source_collection'] != 'GOOGLE/DYNAMICWORLD/V1'
            or doc['tile'] != 'T44QQE'
            or doc['supersedes_contract'] != '5.1.0-dynamic-world-v1'
            or not isinstance(doc['supersession_reason'], str)
            or not doc['supersession_reason'].strip()
            or doc['window'] != {'start': f'{epoch}-01-01', 'end_exclusive': f'{epoch}-04-01'}):
        raise ValueError('Manifest contract/epoch/window mismatch')
    grid = doc['grid']
    if (not isinstance(grid, dict) or set(grid) != {'crs', 'transform', 'width', 'height'}
            or grid['crs'] != 'EPSG:32644' or not integer(grid['width'])
            or not integer(grid['height']) or not isinstance(grid['transform'], list)
            or len(grid['transform']) != 6
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in grid['transform'])
            or grid['transform'][0] != 10 or grid['transform'][4] != -10
            or grid['transform'][1] != 0 or grid['transform'][3] != 0
            or grid != expected_grid):
        raise ValueError('Manifest grid mismatch')
    boundary = doc['boundary']
    identity(boundary)
    if (set(boundary) != {'key', 'version_id', 'bytes', 'sha256', 'aoi_pixels'}
            or not isinstance(boundary['version_id'], str) or not boundary['version_id']
            or not integer(boundary['aoi_pixels'])
            or boundary['aoi_pixels'] > grid['width'] * grid['height']
            or boundary != expected_boundary):
        raise ValueError('Manifest boundary mismatch')
    outputs = doc['outputs']
    if not isinstance(outputs, dict) or set(outputs) != ROLES or set(expected_outputs) != ROLES:
        raise ValueError('Manifest output role mismatch')
    for role, item in outputs.items():
        identity(item)
        if (set(item) != {'key', 'bytes', 'sha256', 'strict_cog', 'qc'}
                or item['key'] != f'{PREFIX}{epoch}/dynamic_world_{epoch}_{role}.tif'
                or item['strict_cog'] is not True or not isinstance(item['qc'], dict)
                or any(item[k] != expected_outputs[role][k] for k in ('key', 'bytes', 'sha256'))):
            raise ValueError('Manifest output binding mismatch')
    assets = doc['source_assets']
    if (not isinstance(assets, list) or not 1 <= len(assets) <= 128
            or any(not isinstance(a, str) for a in assets) or len(set(assets)) != len(assets)
            or not integer(doc['source_asset_count']) or doc['source_asset_count'] != len(assets)):
        raise ValueError('Manifest source count/duplicates mismatch')
    for asset in assets:
        if re.fullmatch(r'\d{8}T\d{6}_\d{8}T\d{6}_T44QQE', asset) is None:
            raise ValueError('Manifest asset identity mismatch')
        sensing, granule, _ = asset.split('_')
        stamp = datetime.strptime(sensing, '%Y%m%dT%H%M%S')
        datetime.strptime(granule, '%Y%m%dT%H%M%S')
        if stamp.year != epoch or stamp.month not in (1, 2, 3):
            raise ValueError('Manifest source outside season')
    groups = {asset.split('_', 1)[0] for asset in assets}
    if not integer(doc['acquisition_count']) or doc['acquisition_count'] != len(groups):
        raise ValueError('Manifest acquisition count mismatch')
    if (not isinstance(catalog_indices, list) or not catalog_indices
            or any(not isinstance(a, str) for a in catalog_indices)
            or len(set(catalog_indices)) != len(catalog_indices)):
        raise ValueError('Malformed comparison inventory')
    historical, current = set(assets), set(catalog_indices)
    return dict(epoch=epoch, status='manifest_structure_and_observed_pins_verified',
                source_asset_count=len(assets), acquisition_count=len(groups),
                source_lists_equal=historical == current,
                historical_only=sorted(historical-current), current_only=sorted(current-historical),
                pin_basis='earlier_metadata_observation_not_independent_verification',
                per_asset_algorithm_versions_recorded=False,
                historical_pixel_equality_verified=False,
                label_dip_cause_established=False, training_authorized=False)
