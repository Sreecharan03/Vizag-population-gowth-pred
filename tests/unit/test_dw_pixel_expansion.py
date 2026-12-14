"""Modal-only fixed population, geometry, support, transport and output tests."""
import copy
import json
from pathlib import Path
import numpy as np
import pytest
from tests.unit.test_dw_metadata import ee_api, Session
from tests.unit.test_dw_pixel_canary import sources
from tests.unit.test_dw_pixel_diagnosis import fixture as cube_fixture
from src.labels.dw_pixel_canary import GRID_ID, PROJECT, build_plan, rasterize_boundary
from src.labels.dw_pixel_expansion import fixed_cases, case_grid, review_case, ExpansionTransport
from src.utils.dw_expansion_control import pack, publish


def cases():
    return fixed_cases(json.loads(Path('/opt/vizag-canary/plan.json').read_bytes()))


def test_fixed_geometry_all_twelve():
    selected = cases()
    assert len(selected) == 12
    assert case_grid(selected[0]) == [10,0,721000,0,-10,1949500]
    for case in selected:
        transform = case_grid(case)
        assert transform[2] % 500 == 0 and transform[5] % 500 == 0
    wrong = copy.deepcopy(selected[0]); wrong['footprint_bounds_m'][0] += 1
    with pytest.raises(ValueError): case_grid(wrong)


def test_shifted_geometry_empty_and_edge_masks():
    x,y = 720000,1940000
    doc = dict(type='FeatureCollection',crs={'properties':{'name':'EPSG:32644'}},
        features=[dict(geometry=dict(type='Polygon',coordinates=[[
            [x,y],[x+6,y],[x+6,y+500],[x,y+500],[x,y]]]))])
    assert rasterize_boundary(doc,[10,0,x,0,-10,y+500]).sum() == 50
    assert rasterize_boundary(doc,[10,0,x+500,0,-10,y+500]).sum() == 0


def test_exact_threshold_zero_and_empty_support():
    cubes,mask,counts = cube_fixture()
    for cube in cubes.values():
        cube['full_mode'][:] = 0; cube['selected_mode'][:] = 0
    mask[:] = True
    cubes[2024]['full_mode'].flat[:250] = 6
    cubes[2024]['selected_mode'].flat[:249] = 6
    row = review_case(cases()[0],cubes,mask,counts)['transitions'][1]
    assert row['full_growth_at_10pp'] is True and row['selected_growth_at_10pp'] is False
    mask[:] = False
    report = review_case(cases()[0],cubes,mask,counts)
    assert report['summary']['status'] == 'unscorable_empty_aoi'
    assert all(r['proxy_growth_status_differs'] is None for r in report['transitions'])
    mask[:] = True
    for cube in cubes.values():
        for subset in ('full','selected'):
            cube[subset+'_label_count'][:] = 0; cube[subset+'_built_count'][:] = 0
            cube[subset+'_mode'][:] = 255; cube[subset+'_ties'][:] = 0
    assert review_case(cases()[0],cubes,mask,counts)['transitions'][0]['full_fraction_change'] is None


def test_changed_grid_serializes_exact_transform(ee_api):
    a = build_plan(ee_api,sources(),[10,0,720000,0,-10,1940000])
    encoded = json.dumps(a[2020]['thumbnail'])
    assert '720000' in encoded and '1940000' in encoded and '1949500' not in encoded


def test_expansion_exact_sequence_and_refuse_repeat(ee_api):
    plan = build_plan(ee_api,sources())
    ids = [c['grid_id'] for c in cases()[1:]]
    session = Session(); t = ExpansionTransport(session); t._token = 'synthetic'
    t.bind_cases({grid:plan for grid in ids})
    for phase in ('before','pixels','after'):
        if phase == 'pixels':
            for grid in ids:
                for year in (2020,2022,2024):
                    session.body = json.dumps({'name':f'projects/{PROJECT}/thumbnails/{grid}-{year}'}).encode()
                    name = t.thumbnail((grid,year)); session.body = b'test'
                    assert t.pixels((grid,year),name) == b'test'
        else:
            for year in (2020,2022,2024):
                src = sources()[year]
                session.body = json.dumps({'result':src['catalog_rows']}).encode()
                t.metadata(year,phase,[i for group in src['full'].values() for i in group])
    assert t.position == len(session.calls) == 72
    with pytest.raises(PermissionError): t.thumbnail((ids[0],2020))
    assert len(session.calls) == 72


def test_output_integrity_and_create_only(tmp_path):
    bundle = pack({'status':'failed'}, {'summary.json':b'{}'})
    publish(tmp_path/'output',bundle)
    with pytest.raises(FileExistsError): publish(tmp_path/'output',bundle)
    with pytest.raises(ValueError): pack({'status':'failed'}, {'../bad':b'{}'})
    bad = copy.deepcopy(bundle); bad['files']['summary.json'] = 'eA=='
    with pytest.raises(ValueError): publish(tmp_path/'bad',bad)


def test_failed_transport_stops_without_more_requests(ee_api):
    plan = build_plan(ee_api,sources()); session = Session()
    t = ExpansionTransport(session); t._token = 'synthetic'
    t.bind_cases({c['grid_id']:plan for c in cases()[1:]})
    session.status = 500
    with pytest.raises(Exception): t.metadata(2020,'before',[])
    assert t.failed and len(session.calls) == 1
    with pytest.raises(PermissionError): t.metadata(2022,'before',[])
    assert len(session.calls) == 1
