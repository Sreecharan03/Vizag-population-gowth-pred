"""One-cell current-vintage DW canary. No fitting or production label changes."""
import ast
import io
import json
import re
import struct

import numpy as np

from src.labels.dw_metadata import (MetadataTransport, METADATA_FUNCTIONS, COLLECTION,
    PROJECT, PROPERTIES, BASE, VALUE_URL, validate_records, expression_functions)
from src.labels.dw_pixel_diagnosis import BANDS, EPOCHS, validate_cube
from src.utils.label_diagnosis_control import encode, digest

TRANSFORM = [10, 0, 721000, 0, -10, 1949500]
GRID_ID = 'EPSG32644_E1442_N3898'
THUMB_URL = f'{BASE}/v1/projects/{PROJECT}/thumbnails?fields=name'
BOUNDARY = dict(key='vizag-geoai/data/boundaries/gvmc_boundary_buffered.geojson', bytes=32768,
    version_id='4_z2250dbc1f968e033a7050713_f114e6b26c000f3d2_d20260927_m183835_c005_v0501031_t0014_u01790534315534',
    sha256='afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49')


def source_groups(inventory, selected, lineage):
    if len(inventory) != 3 or len(selected) != 24 or len(lineage) != 24:
        raise ValueError('Canary source population mismatch')
    verified = {r['scene_id']: r for r in lineage}
    if len(verified) != 24 or any(r['acquisition_identity_verified'] is not True for r in lineage):
        raise ValueError('Source acquisition identity not verified')
    result = {}
    for season, expected_assets, expected_groups in zip(inventory, (33, 32, 31), (33, 32, 29)):
        year = season['epoch']
        if year != EPOCHS[len(result)]: raise ValueError('Canary epoch order mismatch')
        raw = [{k: row.get(k) for k in PROPERTIES} for row in season['assets']]
        rows = validate_records(raw, year, time_policy='catalog_window_v1')
        groups = {}
        for row in rows:
            groups.setdefault(row['system:index'].split('_')[0], []).append(row['system:index'])
        if len(rows) != expected_assets or len(groups) != expected_groups:
            raise ValueError('Full-season source/group population changed')
        tokens = []
        for entry in selected:
            if entry['scene']['epoch'] != year: continue
            if entry['match_state'] != 'unique' or len(entry['candidates']) != 1:
                raise ValueError('Selected source not unique')
            index = entry['candidates'][0]['system:index']
            proof = verified[entry['scene']['product_id']]
            if proof['epoch'] != year or proof['dw_asset_index'] != index:
                raise ValueError('Source proof does not bind selected DW asset')
            token = index.split('_')[0]
            if token not in groups or index not in groups[token]:
                raise ValueError('Selected acquisition missing from full inventory')
            tokens.append(token)
        if len(tokens) != 8 or len(set(tokens)) != 8:
            raise ValueError('Expected eight distinct selected acquisitions')
        result[year] = dict(full={k: sorted(v) for k, v in sorted(groups.items())},
                            selected_tokens=sorted(tokens), catalog_rows=raw)
    return result


def build_plan(ee, sources, transform=None):
    """Serialize only, no SDK network evaluation/download calls."""
    planned = {}
    for year in EPOCHS:
        source = sources[year]
        indices = sorted(index for group in source['full'].values() for index in group)
        collection = ee.ImageCollection(COLLECTION).filter(ee.Filter.inList('system:index', indices))
        metadata = collection.limit(129, 'system:index').reduceColumns(
            ee.Reducer.toList(tupleSize=4, numOptional=2), PROPERTIES).get('list')
        normalized = {}
        for token, group_indices in source['full'].items():
            group = collection.filter(ee.Filter.inList('system:index', group_indices))
            normalized[token] = (group.select('built').median().rename('built')
                                  .addBands(group.select('label').mode().rename('label')))
        products = []
        for prefix, tokens in (('full', list(normalized)), ('selected', source['selected_tokens'])):
            subset = ee.ImageCollection.fromImages([normalized[t] for t in tokens])
            labels = subset.select('label')
            label_count = labels.count()
            frequencies = []
            for class_id in range(9):
                def is_class(image, class_id=class_id):
                    return image.eq(class_id)
                frequencies.append(labels.map(is_class).sum().unmask(0))
            frequency_collection = ee.ImageCollection.fromImages(frequencies)
            maximum = frequency_collection.max()
            ties = frequency_collection.map(lambda image: image.eq(maximum)).sum().updateMask(label_count.gt(0))
            products.extend([
                labels.mode().unmask(255).rename(prefix+'_mode'),
                subset.select('built').count().unmask(0).rename(prefix+'_built_count'),
                label_count.unmask(0).rename(prefix+'_label_count'),
                ties.unmask(0).rename(prefix+'_ties')])
        image = ee.Image.cat(*products).select(list(BANDS)).toUint8()
        params = dict(format='NPY', bands=[{'id': b} for b in BANDS], crs='EPSG:32644',
                      crs_transform=TRANSFORM if transform is None else transform, dimensions=[50, 50])
        # Same exact grid/format serialization used by pinned SDK getDownloadId.
        download_image = image._build_download_id_image(params)
        body = dict(expression=ee.serializer.encode(download_image, for_cloud_api=True),
                    fileFormat='NPY', bandIds=list(BANDS))
        planned[year] = dict(metadata=ee.serializer.encode(metadata, for_cloud_api=True),
                             thumbnail=body)
    return planned


class CanaryTransport(MetadataTransport):
    query_budgets = (6,)

    def __init__(self, session):
        super().__init__(session, maximum_queries=6)
        self.planned = None
        self.position = 0
        self.sequence = ([('before', y) for y in EPOCHS]
            + [step for y in EPOCHS for step in (('thumbnail', y), ('pixels', y))]
            + [('after', y) for y in EPOCHS])
        self.download_names = set()

    def bind(self, planned):
        if self.planned is not None or set(planned) != set(EPOCHS):
            raise PermissionError('Canary graph binding mismatch')
        for item in planned.values():
            # SDK inList is an alias: serialized listContains has operands reversed.
            unexpected = expression_functions(item['metadata']) - (METADATA_FUNCTIONS | {'Filter.listContains'})
            if unexpected:
                raise PermissionError('Non-metadata graph in metadata endpoint: '+','.join(sorted(unexpected)))
            if (set(item['thumbnail']) != {'expression', 'fileFormat', 'bandIds'}
                    or item['thumbnail']['fileFormat'] != 'NPY'
                    or item['thumbnail']['bandIds'] != list(BANDS)):
                raise PermissionError('Canary pixel request schema mismatch')
        # Freeze bytes, not mutable caller-owned graph dictionaries.
        self.planned = {y: {kind: encode(body if kind == 'thumbnail' else {'expression': body})
                            for kind, body in item.items()} for y, item in planned.items()}

    def reserve(self, phase, year):
        if (self.failed or self.planned is None or self.position >= len(self.sequence)
                or self.sequence[self.position] != (phase, year)):
            self.failed = True
            raise PermissionError('Unplanned, repeated or out-of-order canary operation')
        self.position += 1

    def metadata(self, year, phase, expected):
        self.reserve(phase, year)
        try:
            raw = self._send('value', 'POST', VALUE_URL, body=self.planned[year]['metadata'],
                headers={'content-type': 'application/json'}, maximum_bytes=65536)
            value = json.loads(raw)
            if set(value) != {'result'} or not isinstance(value['result'], list):
                raise ValueError('Malformed canary metadata response')
            rows = validate_records(value['result'], year, time_policy='catalog_window_v1')
            if ({r['system:index'] for r in rows} != set(expected)
                    or any(r.get(k) is None for r in rows for k in PROPERTIES[2:])):
                raise ValueError('Canary metadata missing source/version fields')
            return [{k: r[k] for k in PROPERTIES} for r in rows]
        except Exception:
            self.failed = True
            raise
        finally:
            if self.log: self.log[-1].update(epoch=year, phase=phase)

    def thumbnail(self, year):
        self.reserve('thumbnail', year)
        try:
            raw = self._send('thumbnail', 'POST', THUMB_URL, body=self.planned[year]['thumbnail'],
                headers={'content-type': 'application/json'}, maximum_bytes=16384)
            value = json.loads(raw)
            name = value.get('name')
            if (set(value) != {'name'} or not isinstance(name, str)
                    or not re.fullmatch(r'projects/'+re.escape(PROJECT)+r'/thumbnails/[A-Za-z0-9_-]{1,512}', name)
                    or name in self.download_names):
                raise ValueError('Unexpected thumbnail resource identity')
            self.download_names.add(name)
            return name
        except Exception:
            self.failed = True
            raise

    def pixels(self, year, name):
        self.reserve('pixels', year)
        if name not in self.download_names:
            self.failed = True
            raise PermissionError('Unregistered thumbnail download')
        return self._send('pixels', 'GET', BASE+'/v1/'+name+':getPixels', maximum_bytes=32768)


def decode_npy(body, full_acquisitions):
    """Validate header before allocation. No pickle/object dtype or trailing data."""
    if not isinstance(body, bytes) or not 10 <= len(body) <= 32768 or body[:6] != b'\x93NUMPY':
        raise ValueError('Invalid or oversized NPY payload')
    version = body[6:8]
    if version == b'\x01\x00':
        offset, header_size = 10, struct.unpack('<H', body[8:10])[0]
    elif version == b'\x02\x00' and len(body) >= 12:
        offset, header_size = 12, struct.unpack('<I', body[8:12])[0]
    else:
        raise ValueError('Unsupported NPY version')
    if header_size > 4096 or offset+header_size > len(body):
        raise ValueError('NPY header exceeds cap')
    header = ast.literal_eval(body[offset:offset+header_size].decode('latin1').strip())
    if (not isinstance(header, dict) or set(header) != {'descr', 'fortran_order', 'shape'}
            or header['shape'] != (50, 50) or header['fortran_order'] is not False
            or header['descr'] != [(name, '|u1') for name in BANDS]
            or len(body) != offset+header_size+50*50*len(BANDS)):
        raise ValueError('NPY dtype/shape/order/length outside exact schema')
    stream = io.BytesIO(body)
    cube = np.load(stream, allow_pickle=False, max_header_size=4096)
    if stream.tell() != len(body): raise ValueError('Trailing NPY data')
    validate_cube(cube, full_acquisitions)
    return cube


def boundary_mask(body, transform=None):
    from affine import Affine
    from rasterio.features import geometry_mask
    from rasterio.warp import transform_geom
    from shapely.geometry import shape
    if len(body) != BOUNDARY['bytes'] or digest(body) != BOUNDARY['sha256']:
        raise ValueError('Boundary payload pin mismatch')
    return rasterize_boundary(json.loads(body), transform=transform)


def rasterize_boundary(doc, transform=None):
    from affine import Affine
    from rasterio.crs import CRS
    from rasterio.features import geometry_mask
    from rasterio.warp import transform_geom
    from shapely.geometry import shape
    if (not isinstance(doc, dict) or doc.get('type') != 'FeatureCollection'
            or not isinstance(doc.get('features'), list) or not doc['features']):
        raise ValueError('Boundary must be a nonempty GeoJSON FeatureCollection')
    crs = doc.get('crs', {}).get('properties', {}).get('name', 'EPSG:4326')
    if crs not in ('EPSG:4326', 'urn:ogc:def:crs:OGC:1.3:CRS84', 'urn:ogc:def:crs:EPSG::4326',
                   'EPSG:32644', 'urn:ogc:def:crs:EPSG::32644'):
        raise ValueError('Unexpected boundary CRS')
    source_crs, target_crs = CRS.from_string(crs), CRS.from_epsg(32644)
    geometries = []
    for feature in doc['features']:
        geometry = feature.get('geometry')
        polygon = shape(geometry)
        if polygon.geom_type not in ('Polygon', 'MultiPolygon') or polygon.is_empty or not polygon.is_valid:
            raise ValueError('Boundary geometry invalid')
        if not np.isfinite(polygon.bounds).all(): raise ValueError('Nonfinite boundary bounds')
        geometries.append(geometry if source_crs == target_crs
                          else transform_geom(source_crs, target_crs, geometry))
    return geometry_mask(geometries, out_shape=(50, 50), transform=Affine(*(TRANSFORM if transform is None else transform)),
                         all_touched=False, invert=True)
