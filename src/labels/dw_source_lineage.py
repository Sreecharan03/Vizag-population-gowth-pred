"""Exact L1C catalog-to-L2A acquisition metadata verification, not pixel lineage."""
import math
import re
from datetime import datetime, timezone

from src.labels.dw_metadata import MetadataTransport, METADATA_FUNCTIONS, PROJECT
from src.utils.label_diagnosis_control import encode

COLLECTION = 'COPERNICUS/S2'
PROPERTIES = ['system:index', 'system:time_start', 'PRODUCT_ID', 'GRANULE_ID',
    'DATATAKE_IDENTIFIER', 'SPACECRAFT_NAME', 'SENSING_ORBIT_NUMBER',
    'SENSING_ORBIT_DIRECTION', 'MGRS_TILE', 'PROCESSING_BASELINE',
    'GENERATION_TIME', 'CLOUDY_PIXEL_PERCENTAGE']
PRODUCT = re.compile(r'(?P<platform>S2[AB])_MSIL(?P<level>1C|2A)_(?P<sensing>\d{8}T\d{6})_'
    r'N(?P<baseline>\d{4})_R(?P<orbit>\d{3})_T(?P<tile>\d{2}[A-Z]{3})_'
    r'(?P<generation>\d{8}T\d{6})(?:\.SAFE)?')


class LineageTransport(MetadataTransport):
    query_budgets = (24,)
    metadata_functions = METADATA_FUNCTIONS | {'Filter.equals'}
    value_response_cap = 65536


def validate_policy(config):
    required = dict(project=PROJECT, collection=COLLECTION, maximum_value_attempts=24,
        return_limit=2, maximum_response_bytes=65536, maximum_output_bytes=2097152,
        maximum_receipt_bytes=1048576, properties=PROPERTIES,
        optional_identity_properties=PROPERTIES[9:], runtime='modal', python='3.12',
        cpu=2, memory_mib=4096, timeout_seconds=600, retries=0, create_only=True,
        system_time_policy='independent_catalog_season_with_reported_difference')
    if config.get('execution_approved') is not True: raise PermissionError('Lineage scope not approved')
    if any(config.get(k) != v for k, v in required.items()):
        raise ValueError('Exact source-lineage scope mismatch')
    if any(config.get(k) is not False for k in ('b2_authorized', 'pixels_authorized',
            'weights_authorized', 'fits_authorized', 'exports_authorized')):
        raise PermissionError('Lineage scope prohibits B2/pixels/weights/fits/exports')


def product_identity(value, level):
    match = PRODUCT.fullmatch(value) if isinstance(value, str) else None
    if not match or match['level'] != level: raise ValueError('Invalid source product identity/level')
    for field in ('sensing', 'generation'):
        datetime.strptime(match[field], '%Y%m%dT%H%M%S')
    return match.groupdict()


def validate_candidates(selected):
    if len(selected) != 24: raise ValueError('Lineage requires exactly 24 selected scenes')
    seen_scenes, seen_assets = set(), set()
    for entry in selected:
        scene = entry['scene']; candidates = entry['candidates']
        if entry['match_state'] != 'unique' or len(candidates) != 1:
            raise ValueError('Lineage requires one candidate per selected scene')
        identity = product_identity(scene['product_id'], '2A'); candidate = candidates[0]
        expected = identity['sensing']+'_'
        if (scene['product_id'] in seen_scenes or candidate['system:index'] in seen_assets
                or identity['sensing'] != scene['sensing_timestamp'] or identity['tile'] != scene['tile']
                or not candidate['system:index'].startswith(expected)
                or not candidate['system:index'].endswith('_T'+identity['tile'])
                or int(identity['sensing'][:4]) != scene['epoch']):
            raise ValueError('Pinned candidate membership mismatch')
        seen_scenes.add(scene['product_id']); seen_assets.add(candidate['system:index'])
    if {year: sum(e['scene']['epoch'] == year for e in selected) for year in (2020, 2022, 2024)} != {2020: 8, 2022: 8, 2024: 8}:
        raise ValueError('Lineage epoch membership mismatch')


def queries(ee, selected):
    validate_candidates(selected)
    planned = []
    for entry in selected:
        index = entry['candidates'][0]['system:index']
        subset = ee.ImageCollection(COLLECTION).filter(ee.Filter.eq('system:index', index))
        # Only index/time required by the reducer: preserve missing identity
        # fields as null so validation can distinguish them from a missing asset.
        result = subset.limit(2, 'system:index').reduceColumns(
            ee.Reducer.toList(tupleSize=12, numOptional=10), PROPERTIES).get('list')
        planned.append(dict(id=entry['scene']['product_id'], entry=entry, maximum_rows=2,
            source_asset_index=index, expression=ee.serializer.encode(result, for_cloud_api=True)))
    return planned


class LineageValidationError(ValueError):
    def __init__(self, clause, entry, row=None):
        super().__init__('Source lineage validation failed: '+clause)
        safe = {}
        for name in PROPERTIES:
            value = (row or {}).get(name)
            if value is None or type(value) in (str, int, float):
                if isinstance(value, str): value = value[:256]
                if isinstance(value, float) and not math.isfinite(value): value = None
                safe[name] = value
        self.diagnostic = dict(clause=clause, scene_id=entry['scene']['product_id'],
            dw_index=entry['candidates'][0]['system:index'], rejected_metadata=safe,
            acquisition_identity_verified=False)


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_source(entry, raw):
    def reject(clause, row=None): raise LineageValidationError(clause, entry, row)
    if not isinstance(raw, list) or len(raw) != 1: reject('missing_or_ambiguous_exact_asset')
    row = raw[0]
    if isinstance(row, list):
        if len(row) != 12: reject('metadata_tuple_width')
        row = dict(zip(PROPERTIES, row))
    if not isinstance(row, dict) or set(row)-set(PROPERTIES): reject('metadata_schema')
    for name in PROPERTIES[:9]:
        if name in ('system:time_start', 'SENSING_ORBIT_NUMBER'): continue
        if not isinstance(row.get(name), str) or not 1 <= len(row[name]) <= 256:
            reject('missing_or_invalid_'+name, row)
    time_ms, orbit = row.get('system:time_start'), row.get('SENSING_ORBIT_NUMBER')
    if (not finite_number(time_ms) or not float(time_ms).is_integer()
            or not finite_number(orbit) or not float(orbit).is_integer() or orbit < 1):
        reject('time_or_orbit_type', row)
    scene, candidate = entry['scene'], entry['candidates'][0]
    if row['system:index'] != candidate['system:index']: reject('asset_identity_mismatch', row)
    instant = datetime.fromtimestamp(time_ms/1000, tz=timezone.utc)
    if not datetime(scene['epoch'], 1, 1, tzinfo=timezone.utc) <= instant < datetime(scene['epoch'], 4, 1, tzinfo=timezone.utc):
        reject('source_outside_epoch_season', row)
    try:
        l1c, l2a = product_identity(row['PRODUCT_ID'], '1C'), product_identity(scene['product_id'], '2A')
    except ValueError: reject('product_identifier', row)
    if any(l1c[k] != l2a[k] for k in ('platform', 'sensing', 'orbit', 'tile')):
        reject('cross_level_acquisition_invariants', row)
    if (row['SPACECRAFT_NAME'] != 'Sentinel-2'+l2a['platform'][-1]
            or orbit != int(l2a['orbit']) or row['MGRS_TILE'] != l2a['tile']
            or row['SENSING_ORBIT_DIRECTION'] not in ('ASCENDING', 'DESCENDING')):
        reject('spacecraft_orbit_tile_fields', row)
    baseline, generated, cloud = (row.get(k) for k in PROPERTIES[9:])
    if baseline is not None and (not isinstance(baseline, str) or not 1 <= len(baseline) <= 64):
        reject('processing_baseline_type', row)
    if generated is not None and (not finite_number(generated) or generated < 0): reject('generation_time_type', row)
    if cloud is not None and (not finite_number(cloud) or not 0 <= cloud <= 100): reject('cloud_percentage_type', row)
    if cloud is not None and cloud > 35: reject('dw_cloud_eligibility_conflict', row)
    return dict(scene_id=scene['product_id'], epoch=scene['epoch'], dw_asset_index=candidate['system:index'],
        source_collection=COLLECTION, source_metadata=row, l1c_product=l1c, l2a_product=l2a,
        acquisition_identity_verified=True, raw_pixels_provenance_verified=False,
        source_minus_dw_time_milliseconds=time_ms-candidate['system:time_start'],
        system_time_metadata_equal=time_ms == candidate['system:time_start'],
        system_time_policy='independent_catalog_season_with_reported_difference',
        historical_dw_versions_verified=False, cloud_eligibility_verified=cloud is not None,
        label_dip_cause_established=False, training_authorized=False)


def collect(planned, evaluate, progress):
    validate_candidates([p['entry'] for p in planned])
    if progress or len({p['id'] for p in planned}) != 24:
        raise ValueError('Fresh lineage plan/journal required')
    for item in planned:
        if (item['id'] != item['entry']['scene']['product_id'] or item['maximum_rows'] != 2
                or item['source_asset_index'] != item['entry']['candidates'][0]['system:index']):
            raise ValueError('Lineage query membership mismatch')
        raw = evaluate(item)
        checked = validate_source(item['entry'], raw)
        if len(encode(progress+[checked])) > 262144: raise ValueError('Lineage journal cap exceeded')
        progress.append(checked)
    return dict(selected_scenes=24, verified_acquisitions=len(progress),
        source_collection=COLLECTION, acquisition_identity_verified=True,
        raw_pixels_provenance_verified=False, historical_dw_versions_verified=False,
        label_dip_cause_established=False, training_authorized=False, pixel_work_blocked=True,
        source_dw_clock_mismatches=sum(not r['system_time_metadata_equal'] for r in progress),
        clock_difference_cause_established=False,
        epochs={str(year): sum(r['epoch'] == year for r in progress) for year in (2020, 2022, 2024)})
