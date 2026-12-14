import copy
import pytest

from src.datasets.clay_range_plan import plan_primary_ranges, validate_sources


def fixture():
    tags = {256: [1024], 257: [1024], 277: [6], 322: [128], 323: [128],
            33550: [10, 10, 0], 33922: [0, 0, 0, 700000, 2000000, 0],
            34735: [1, 1, 0, 1, 3072, 0, 1, 32644],
            324: [4096+i*100 for i in range(64)], 325: [100]*64}
    source = {'key': 'synthetic.tif', 'version_id': 'v1', 'bytes': 11000, 'role': 'reflectance'}
    cells = [{'grid_id': 'EPSG32644_E1402_N3996',
              'footprint_bounds_m': [701000, 1998000, 701500, 1998500]}]
    return tags, cells, source


def test_halo_geometry_dedup_and_no_authorization():
    t, c, s = fixture()
    original = copy.deepcopy((t, c, s))
    p = plan_primary_ranges(t, c, s, block_bytes=256)
    # Cell centre (701250,1998250); 660 m includes the 2-pixel halo.
    assert p['windows'][0]['source_window'] == [59, 109, 132, 132]
    assert len(p['tile_indices']) == 4
    assert p['compressed_bytes'] == 400
    assert p['aligned_bytes'] >= 400
    assert not p['execution_authorized'] and not p['complete_decoder_budget']
    assert (t, c, s) == original


@pytest.mark.parametrize('fault', ['bands', 'crs', 'arrays', 'extent', 'zero', 'align', 'duplicate', 'bounds', 'version', 'block', 'negative'])
def test_fail_closed(fault):
    t, c, s = fixture(); block = 256
    if fault == 'bands': t[277] = [1]
    if fault == 'crs': t[34735][-1] = 4326
    if fault == 'arrays': t[324].pop()
    if fault == 'extent': t[324][-1] = s['bytes']
    if fault == 'zero': t[325][-1] = 0
    if fault == 'align': t[33922][3] += 1
    if fault == 'duplicate': c += copy.deepcopy(c)
    if fault == 'bounds': c[0]['footprint_bounds_m'][0] += 10
    if fault == 'version': s['version_id'] = 'null'
    if fault == 'block': block = 0
    if fault == 'negative': t[324][-1] = -1
    reasons = {'bands': 'Raster role/band count mismatch',
               'crs': 'Expected unambiguous EPSG:32644',
               'arrays': 'Complete primary tile arrays required',
               'extent': 'Invalid primary tile extent',
               'zero': 'Invalid primary tile extent',
               'align': 'Misaligned cell/source grid',
               'duplicate': 'Invalid or duplicate cell',
               'bounds': 'Cell identifier/bounds mismatch',
               'version': 'Pinned source version required',
               'block': 'Expected bounded integer metadata',
               'negative': 'Expected bounded integer metadata'}
    with pytest.raises(ValueError, match=reasons[fault]):
        plan_primary_ranges(t, c, s, block_bytes=block)


@pytest.mark.parametrize('fault', ['short_tie', 'nonfinite_tie', 'geokey_count', 'duplicate_crs'])
def test_georeferencing_rejection_is_explicit(fault):
    t, c, s = fixture()
    if fault == 'short_tie': t[33922].pop(2)
    if fault == 'nonfinite_tie': t[33922][3] = float('nan')
    if fault == 'geokey_count': t[34735][3] = 2
    if fault == 'duplicate_crs':
        t[34735][3] = 2
        t[34735] += [3072, 0, 1, 32644]
    reason = 'Expected unambiguous EPSG:32644' if fault == 'duplicate_crs' else 'Invalid georeferencing'
    with pytest.raises(ValueError, match=reason): plan_primary_ranges(t, c, s)


def test_scl_role_and_shared_tiles_are_not_double_counted():
    t, c, s = fixture(); t[277] = [1]; s['role'] = 'scl'
    c.append({'grid_id': 'EPSG32644_E1403_N3996',
              'footprint_bounds_m': [701500, 1998000, 702000, 1998500]})
    single = [plan_primary_ranges(t, [cell], s) for cell in c]
    result = plan_primary_ranges(t, c, s)
    expected = set(single[0]['tile_indices']) | set(single[1]['tile_indices'])
    assert result['tile_indices'] == sorted(expected)
    assert result['compressed_bytes'] == len(expected)*100
    assert result['compressed_bytes'] < sum(p['compressed_bytes'] for p in single)


def test_source_boundary_not_wrapped_or_dropped():
    t, c, s = fixture()
    c[0] = {'grid_id': 'EPSG32644_E1400_N3999', 'footprint_bounds_m': [700000, 1999500, 700500, 2000000]}
    p = plan_primary_ranges(t, c, s)
    assert p['windows'][0]['source_window'] == [-41, -41, 132, 132]
    assert p['windows'][0]['outside_source_pixels'] == 132**2-91**2
    assert p['tile_indices'] == [0]


def test_fully_outside_is_explicit():
    t, c, s = fixture(); t[33922][3] += 100000
    p = plan_primary_ranges(t, c, s)
    assert p['tile_indices'] == [] and p['compressed_bytes'] == 0
    assert p['windows'][0]['outside_source_pixels'] == 132**2


def test_planar_separate_and_sparse_tiles():
    t, c, s = fixture(); t[284] = [2]
    t[324] = [4096+i*10 for i in range(384)]; t[325] = [10]*384
    t[324][8] = t[325][8] = 0
    p = plan_primary_ranges(t, c, s)
    assert len(p['tile_indices']) == 24 and p['sparse_tile_indices'] == [8]
    assert p['compressed_bytes'] == 230


def sources():
    result = []
    for year in (2020, 2022, 2024):
        for day in range(1, 9):
            scene = f'S2A_MSIL2A_{year}010{day}T050000_N0500_R001_T44QQE_x'
            for role in ('reflectance', 'scl'):
                result.append({'key': f'vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/{year}/{scene}_{role}.tif',
                               'scene_id': scene, 'role': role, 'epoch': year, 'version_id': 'v1',
                               'bytes': 10000, 'expected_sha256': 'a'*64})
    return result


def test_full_source_lock():
    assert len(validate_sources(sources())) == 48


@pytest.mark.parametrize('shift,accepted', [(7e-10, True), (1e-4, False), (float('nan'), False)])
def test_published_bounds_roundoff_not_spatial_shift(shift, accepted):
    tags, cells, source = fixture()
    cells[0]['footprint_bounds_m'][0] += shift
    if accepted:
        assert plan_primary_ranges(tags, cells, source)['windows'][0]['source_window'] == [59, 109, 132, 132]
    else:
        with pytest.raises(ValueError, match='bounds mismatch'):
            plan_primary_ranges(tags, cells, source)


@pytest.mark.parametrize('fault', ['duplicate', 'cutoff', 'hash', 'version', 'pair', 'scene'])
def test_bad_source_lock(fault):
    items = sources()
    if fault == 'duplicate': items[-1] = copy.deepcopy(items[0])
    if fault == 'cutoff': items[0]['scene_id'] = items[0]['scene_id'].replace('20200101', '20200401'); items[0]['key'] = items[0]['key'].replace('20200101', '20200401')
    if fault == 'hash': items[0]['expected_sha256'] = ''
    if fault == 'version': items[0]['version_id'] = ''
    if fault == 'pair': items[-1]['epoch'] = 2022
    if fault == 'scene': items[0]['scene_id'] = 'different'
    with pytest.raises(ValueError): validate_sources(items)
