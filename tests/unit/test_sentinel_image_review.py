"""Synthetic metadata planning tests; all project execution is remote."""
import copy
import hashlib
import json
from types import SimpleNamespace

import geopandas as gpd
import pytest
from shapely.geometry import box

from src.datasets import sentinel_image_review as review
from src.datasets.scientific_design_audit import encode
from src.utils.io import load_config
from src.utils.review_receipt import receipt_target, write_receipt, load_references
from tests.unit.test_sentinel_evidence_audit import fixture  # noqa: F401


@pytest.fixture
def setup(fixture):
    ac, lc, evidence, labels, client = fixture
    config = copy.deepcopy(load_config('sentinel_image_review'))
    sources = copy.deepcopy(ac['sources'])
    history = {}
    def add(key, body):
        sha = hashlib.sha256(body).hexdigest()
        return {'key': key, 'bytes': len(body), 'sha256': sha,
                'version_id': client.add(key, body, sha)}
    grid = gpd.GeoDataFrame({'grid_id': sorted(evidence.grid_id.unique()), 'aoi_fraction': [1.0]*4},
        geometry=[box(700000+i*500, 1950000, 700500+i*500, 1950500) for i in range(4)], crs='EPSG:32644')
    sources['grid'] = add('fixture/grid.geojson', grid.to_crs('EPSG:4326').to_json().encode())
    scenes = []
    for year in config['epochs']:
        scenes.extend({'epoch': year, 'scene_id': f'S2A_MSIL2A_{year}010{d}T050000_N0000_R000_T44QQE_x'} for d in range(1,9))
        root = config['dw_prefix'].format(epoch=year)
        outputs = {role: add(f'{root}dynamic_world_{year}_{role}.tif', b'raster-must-not-be-read') for role in config['dw_roles']}
        add(f'{root}dynamic_world_{year}_pilot_manifest.json', encode({'epoch': year,
            'source_collection': 'GOOGLE/DYNAMICWORLD/V1', 'source_assets': [f'{year}0101T050000_x'],
            'source_asset_count': 1, 'acquisition_count': 1, 'outputs': outputs}))
        root = config['composite_prefix'].format(epoch=year)
        for role in config['composite_roles']:
            item = add(f'{root}{role}.tif', b'raster-must-not-be-read')
            history[item['key']] = item
    item = add(config['scene_manifest_key'], b'\n'.join(encode(r).strip().replace(b'\n', b'') for r in scenes))
    history[item['key']] = item
    config['maximum_source_bytes'] = sum(s['bytes'] for s in sources.values()) + 4*config['maximum_metadata_bytes']
    return config, sources, ac, lc, evidence, labels, client, history, grid


def test_full_plan_reads_only_nine_payloads(setup):
    c, s, ac, lc, e, l, client, h, _ = setup
    before = copy.deepcopy(client.objects)
    result = review.run(client, 'bucket', c, s, ac, lc, h)
    assert len(client.gets) == len(set(client.gets)) == 9
    assert all(not key.endswith('.tif') for key in client.gets)
    assert len(result['raster_identities_head_only']) == 15
    assert result['source_bytes_read'] <= c['maximum_source_bytes']
    assert result['b2_writes'] == result['model_fits'] == result['raster_payloads_read'] == 0
    assert client.objects == before and not client.puts
    assert all(stream.closed for stream in client.streams)
    assert result['selection']['unmatched_reversals'] == ['reversal']
    assert not any(r['payload_hash_verified'] for r in result['raster_identities_head_only'])


def test_selection_is_order_invariant_and_unique(setup):
    c, _, _, _, e, l, *_ = setup
    a = review.select_cells(e, l, c)
    b = review.select_cells(e.sample(frac=1, random_state=7), l.sample(frac=1, random_state=3), c)
    assert a == b
    assert len({i['grid_id'] for i in a['selected']}) == a['selected_count']


def test_stable_matching_and_missing_strata(setup):
    c, _, _, _, e, l, *_ = setup
    e.loc[e.grid_id.eq('stable'), 'modal_built_fraction'] = .5
    result = review.select_cells(e, l, c)
    match = next(i for i in result['selected'] if i['group'] == 'stable_comparison')
    assert match['grid_id'] == 'stable' and match['matched_reversal'] == 'reversal'
    assert result['candidate_counts']['near_below'] == 0
    assert result['unmatched_reversals'] == []


@pytest.mark.parametrize('fault', ['duplicate', 'missing', 'empty', 'crs'])
def test_grid_contract(setup, fault):
    c, _, _, _, e, l, *_, grid = setup
    if fault == 'duplicate': grid.loc[1, 'grid_id'] = grid.loc[0, 'grid_id']
    if fault == 'missing': grid = grid.iloc[:-1]
    if fault == 'empty': grid.loc[0, 'geometry'] = box(0,0,0,0)
    if fault == 'crs': grid = grid.set_crs(None, allow_override=True)
    with pytest.raises(ValueError):
        review.attach_geometry(review.select_cells(e,l,c), grid, e.grid_id.unique(), c)


@pytest.mark.parametrize('op', ['PutObject', 'DeleteObject', 'CopyObject', 'ListObjectsV2'])
def test_guard_forbids_mutations_and_inventory(setup, op):
    c, s, *_ = setup
    with pytest.raises(PermissionError):
        review.make_guard('bucket', c, s)(SimpleNamespace(name=op), {'Bucket':'bucket', 'Key':s['grid']['key']})


def test_guard_forbids_raster_get_reread_and_unpinned(setup):
    c, s, *_ = setup
    gets, heads = review.scopes(c,s)
    guard = review.make_guard('bucket', c,s)
    op = SimpleNamespace(name='GetObject')
    with pytest.raises(PermissionError): guard(op, {'Bucket':'bucket','Key': sorted(heads)[0], 'VersionId':'v'})
    key = s['grid']['key']
    with pytest.raises(PermissionError): guard(op, {'Bucket':'bucket','Key':key})
    with pytest.raises(PermissionError): guard(op, {'Bucket':'bucket','Key':key,'VersionId':'v','Range':'bytes=0-1'})
    guard(op, {'Bucket':'bucket','Key':key,'VersionId':'v'})
    with pytest.raises(PermissionError): guard(op, {'Bucket':'bucket','Key':key,'VersionId':'v'})


@pytest.mark.parametrize('fault', ['cap', 'version', 'hash', 'head', 'history', 'response'])
def test_reader_fails_closed(setup, fault):
    c, s, _, _, _, _, client, *_ = setup
    expected = copy.deepcopy(s['grid'])
    if fault == 'cap': c['maximum_source_bytes'] = 1
    if fault == 'version': expected['version_id'] = 'wrong'
    if fault == 'hash': expected['sha256'] = '0'*64
    if fault == 'head': client.bad_head = True
    if fault == 'history': client.history.append(copy.deepcopy(client.history[0]))
    if fault == 'response': client.corrupt_get = True
    reader = review.Reader(client, 'bucket', c, s)
    if fault == 'history': expected = s['evidence']
    with pytest.raises(ValueError): reader.read(expected['key'], expected)
    assert all(stream.closed for stream in client.streams)


def test_metadata_size_cap_precedes_get(setup):
    c, s, _, _, _, _, client, h, _ = setup
    c['maximum_metadata_bytes'] = 1
    with pytest.raises(ValueError): review.Reader(client,'bucket',c,s).read(c['scene_manifest_key'], h[c['scene_manifest_key']])
    assert not client.gets


def test_bad_manifest_binding_stops(setup):
    c,s,ac,lc,e,l,client,h,_ = setup
    s['evidence']['sha256'] = '0'*64
    with pytest.raises(ValueError, match='provenance'): review.run(client,'bucket',c,s,ac,lc,h)
    assert len(client.gets) == 1


@pytest.mark.parametrize('fault', ['epoch', 'asset_count', 'acquisition_count', 'date'])
def test_date_provenance_validation(setup, fault):
    c,s,_,_,_,_,client,h,_ = setup
    scenes = [json.loads(x) for x in client.objects[c['scene_manifest_key']]['body'].splitlines()]
    key = c['dw_prefix'].format(epoch=2020) + 'dynamic_world_2020_pilot_manifest.json'
    manifest = json.loads(client.objects[key]['body'])
    if fault == 'epoch': manifest['epoch'] = 2022
    if fault == 'asset_count': manifest['source_asset_count'] = 2
    if fault == 'acquisition_count': manifest['acquisition_count'] = 2
    if fault == 'date': manifest['source_assets'] = ['20200401T050000_x']
    with pytest.raises(ValueError): review.compare_dates(scenes,manifest,2020,c)


def test_approval_budget_and_cell_cap(setup):
    c,s,_,_,e,l,*_ = setup
    bad = {**c,'execution_approved':False}
    with pytest.raises(PermissionError): review.validate_policy(bad,s)
    with pytest.raises(ValueError): review.validate_policy({**c,'maximum_source_bytes':1},s)
    with pytest.raises(ValueError): review.select_cells(e,l,{**c,'maximum_cells':0})


def test_receipt_create_only_cap_and_path(tmp_path):
    config = {'receipt':'new/receipt.json'}
    target = receipt_target(tmp_path,config)
    with pytest.raises(ValueError): write_receipt(target, {'hello':'world'},1)
    assert not target.exists()
    write_receipt(target, {'hello':'world'},1000)
    with pytest.raises(FileExistsError): receipt_target(tmp_path,config)
    with pytest.raises(FileExistsError): write_receipt(target, {},1000)
    with pytest.raises(FileExistsError): receipt_target(tmp_path,{'receipt':'../outside.json'})


def test_reference_receipt_hash_verification(tmp_path):
    p = tmp_path/'prior.json'
    p.write_bytes(b'{"sources":{}}')
    config = {'prior_receipt':'prior.json','prior_receipt_sha256':'0'*64,
              'storage_receipt':'prior.json','storage_receipt_sha256':'0'*64}
    with pytest.raises(ValueError, match='hash mismatch'): load_references(tmp_path,config)
