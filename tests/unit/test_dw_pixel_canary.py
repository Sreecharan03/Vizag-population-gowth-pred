"""Offline canary graph/transport/mask/decoder acceptance. Modal only."""
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from tests.unit.test_dw_metadata import ee_api, Session
from tests.unit.test_dw_pixel_diagnosis import fixture as cube_fixture
from src.labels.dw_metadata import PROPERTIES, PROJECT
from src.labels.dw_pixel_diagnosis import BANDS
from src.labels import dw_pixel_canary as c


def sources():
    root = Path('/opt/vizag-canary')
    return c.source_groups(*[json.loads((root/name).read_bytes())
        for name in ('inventory.json', 'selected.json', 'lineage.json')])


@pytest.fixture
def plan(ee_api):
    return c.build_plan(ee_api, sources())


def test_real_membership_and_acquisition_grouping():
    saved = sources()
    assert [len(saved[y]['full']) for y in c.EPOCHS] == [33, 32, 29]
    assert sum(len(v) for v in saved[2024]['full'].values()) == 31
    assert all(len(saved[y]['selected_tokens']) == 8 for y in c.EPOCHS)


def test_pixel_request_matches_pinned_sdk_serialization(ee_api, plan):
    # Compare actual official getDownloadId REST-body format on an independent image.
    from ee import data
    captured = {}
    def create(**kwargs):
        captured.update(kwargs)
        return 'synthetic-request'
    projects = SimpleNamespace(thumbnails=lambda: SimpleNamespace(create=create))
    image = ee_api.Image.constant([1]*len(BANDS)).rename(list(BANDS)).toUint8()
    params = dict(image=image, format='NPY', bands=[{'id': b} for b in BANDS], crs='EPSG:32644',
                  crs_transform=c.TRANSFORM, dimensions=[50, 50])
    with patch.object(data, '_get_cloud_projects', return_value=projects), \
         patch.object(data, '_execute_cloud_call', return_value={'name': 'synthetic'}):
        data.getDownloadId(params)
    expected = dict(expression=ee_api.serializer.encode(image._build_download_id_image(params),
                    for_cloud_api=True), fileFormat='NPY', bandIds=list(BANDS), filenamePrefix=None)
    assert captured['body'] == expected
    assert captured['fields'] == 'name'
    for year, item in plan.items():
        names = c.expression_functions(item['metadata'])
        assert 'Filter.listContains' in names and 'Filter.inList' not in names
        assert item['thumbnail']['bandIds'] == list(BANDS)
        encoded = json.dumps(item['thumbnail'])
        assert 'EPSG:32644' in encoded and '721000' in encoded and '1949500' in encoded
        assert 'Image.load' not in encoded and 'Classifier.' not in encoded
        assert 'reduce.mode' in encoded and 'Image.eq' in encoded


def test_transport_exact_full_sequence_and_no_extra_requests(plan):
    session = Session(); t = c.CanaryTransport(session); t._token = 'synthetic'; t.bind(plan)
    original = sources()
    for phase in ('before', 'pixels', 'after'):
        for year in c.EPOCHS:
            indices = sorted(i for group in original[year]['full'].values() for i in group)
            if phase == 'pixels':
                session.body = json.dumps({'name': f'projects/{PROJECT}/thumbnails/test-{year}'}).encode()
                name = t.thumbnail(year); session.body = b'synthetic-binary'
                assert t.pixels(year, name) == b'synthetic-binary'
            else:
                session.body = json.dumps({'result': original[year]['catalog_rows']}).encode()
                assert len(t.metadata(year, phase, indices)) == len(indices)
    assert len(session.calls) == 12 and t.position == 12 and not t.failed
    assert all(response.closed for response in session.responses)
    with pytest.raises(PermissionError): t.thumbnail(2024)
    assert len(session.calls) == 12


@pytest.mark.parametrize('fault', ['order', 'status', 'cap', 'json', 'missing_version', 'missing_asset'])
def test_metadata_failure_latches(plan, fault):
    session = Session(); t = c.CanaryTransport(session); t._token = 'synthetic'; t.bind(plan)
    saved = sources()[2020]; indices = [i for group in saved['full'].values() for i in group]
    rows = copy.deepcopy(saved['catalog_rows'])
    if fault == 'missing_version': rows[0][PROPERTIES[2]] = None
    if fault == 'missing_asset': rows.pop()
    session.body = json.dumps({'result': rows}).encode()
    if fault == 'status': session.status = 503
    if fault == 'cap': session.body = b'x'*65537
    if fault == 'json': session.body = b'{'
    with pytest.raises((ValueError, PermissionError)):
        t.metadata(2020, 'after' if fault == 'order' else 'before', indices)
    count = len(session.calls)
    with pytest.raises(PermissionError): t.metadata(2022, 'before', [])
    assert len(session.calls) == count and t.failed


@pytest.mark.parametrize('name', ['projects/wrong/thumbnails/a', 'https://evil/a', '../a',
    f'projects/{PROJECT}/thumbnails/a?token=secret', None])
def test_bad_thumbnail_identity_refused(plan, name):
    session = Session(); t = c.CanaryTransport(session); t._token = 'synthetic'; t.bind(plan)
    t.position = 3  # isolated thumbnail fault, no network metadata calls
    session.body = json.dumps({'name': name}).encode()
    with pytest.raises(ValueError): t.thumbnail(2020)
    assert t.failed and len(session.calls) == 1


def test_unregistered_download_and_mutated_plan_refused(plan):
    session = Session(); t = c.CanaryTransport(session); t._token = 'synthetic'; t.bind(plan)
    frozen = t.planned[2020]['thumbnail']
    plan[2020]['thumbnail']['fileFormat'] = 'JPEG'
    assert t.planned[2020]['thumbnail'] == frozen
    t.position = 4
    with pytest.raises(PermissionError): t.pixels(2020, 'unregistered')
    assert not session.calls


def npy_bytes(array):
    stream = io.BytesIO(); np.save(stream, array, allow_pickle=False); return stream.getvalue()


def test_npy_decoder_valid_schema():
    cubes, _, _ = cube_fixture(); body = npy_bytes(cubes[2020])
    assert len(body) <= 32768
    assert np.array_equal(c.decode_npy(body, 33), cubes[2020])


@pytest.mark.parametrize('fault', ['shape', 'dtype', 'bands', 'truncated', 'trailing', 'oversized', 'object'])
def test_npy_allocation_and_schema_guard(fault):
    cubes, _, _ = cube_fixture(); array = cubes[2020]
    if fault == 'shape': array = array[:49]
    if fault == 'dtype': array = np.zeros((50, 50), dtype=[(b, 'u2') for b in BANDS])
    if fault == 'bands': array = np.zeros((50, 50), dtype=[('wrong', 'u1')])
    if fault == 'object':
        stream = io.BytesIO(); np.save(stream, np.array([{'x': 1}], dtype=object), allow_pickle=True)
        body = stream.getvalue()
    else: body = npy_bytes(array)
    if fault == 'truncated': body = body[:-1]
    if fault == 'trailing': body += b'x'
    if fault == 'oversized': body = b'x'*32769
    with pytest.raises(ValueError): c.decode_npy(body, 33)


def test_mask_uses_pixel_centers_not_all_touched():
    from rasterio.warp import transform_geom
    # Polygon crosses first-column centers but only touches a sliver of column2.
    polygon = {'type': 'Polygon', 'coordinates': [[[721000,1949000], [721010.1,1949000],
                 [721010.1,1949500], [721000,1949500], [721000,1949000]]]}
    doc = {'type': 'FeatureCollection', 'features': [{'type': 'Feature',
           'geometry': transform_geom('EPSG:32644', 'EPSG:4326', polygon), 'properties': {}}]}
    mask = c.rasterize_boundary(doc)
    assert mask.dtype == bool and mask.shape == (50, 50)
    assert mask.sum() == 50 and mask[:, 0].all() and not mask[:, 1:].any()


@pytest.mark.parametrize('doc', [{}, {'type': 'FeatureCollection', 'features': []},
    {'type': 'FeatureCollection', 'features': [{'geometry': {'type': 'Point', 'coordinates': [83,17]}}]}])
def test_invalid_boundary_geometry_refused(doc):
    with pytest.raises(ValueError): c.rasterize_boundary(doc)


def test_boundary_pin_rejected_before_decoding():
    with pytest.raises(ValueError): c.boundary_mask(b'not-pinned')


def test_saved_real_projected_boundary_reproduces_2500_aoi_pixels():
    body = Path('/opt/vizag-canary/saved-boundary.geojson').read_bytes()
    assert json.loads(body)['crs']['properties']['name'] == 'urn:ogc:def:crs:EPSG::32644'
    mask = c.boundary_mask(body)
    assert mask.shape == (50, 50) and mask.dtype == bool and int(mask.sum()) == 2500


def test_projected_boundary_is_not_transformed_as_longitude_latitude():
    polygon = {'type': 'Polygon', 'coordinates': [[[721000,1949000],[721010.1,1949000],
        [721010.1,1949500],[721000,1949500],[721000,1949000]]]}
    doc = {'type': 'FeatureCollection', 'crs': {'type': 'name',
        'properties': {'name': 'urn:ogc:def:crs:EPSG::32644'}},
        'features': [{'type': 'Feature', 'properties': {}, 'geometry': polygon}]}
    mask = c.rasterize_boundary(doc)
    assert int(mask.sum()) == 50 and mask[:, 0].all()


def test_partial_bundle_is_bounded_and_create_only(tmp_path):
    from src.utils.dw_canary_control import pack, publish, validate
    bundle = pack({'status': 'paired_dw_pixel_canary_failed'}, {'2020.npy': b'partial-evidence'})
    publish(tmp_path/'new', bundle)
    with pytest.raises(FileExistsError): publish(tmp_path/'new', bundle)
    bundle['files']['2020.npy'] = 'eA=='
    with pytest.raises(ValueError): validate(bundle)


def test_success_bundle_requires_all_artifacts():
    from src.utils.dw_canary_control import pack, SUCCESS
    with pytest.raises(ValueError): pack({'status': SUCCESS}, {})


def test_exact_boundary_reader_consumes_one_head_and_get():
    from src.labels.diagnosis_d0 import ExactReader
    from src.utils.label_diagnosis_control import digest
    body = b'synthetic boundary'
    pin = dict(c.BOUNDARY, bytes=len(body), sha256=digest(body))
    class Client:
        def __init__(self): self.calls = 0
        def response(self):
            self.calls += 1
            return dict(ContentLength=len(body), VersionId=pin['version_id'],
                        ResponseMetadata={'HTTPStatusCode': 200})
        def head_object(self, **params): return self.response()
        def get_object(self, **params): return dict(self.response(), Body=io.BytesIO(body))
    client = Client(); reader = ExactReader(client,
        dict(bucket='satilliate-images', sources={'boundary': pin}, maximum_source_bytes=len(body)))
    assert reader.read(pin) == body
    with pytest.raises(PermissionError): reader.read(pin)
    assert client.calls == 2
