"""Offline tests: AOI-only patch acceptance bound and context-aware band exclusion."""
import numpy as np
import pytest
from affine import Affine
from rasterio.features import geometry_mask
from src.models.context_geometry import (aoi_raster, patch_window, patch_aoi_stats, band_edge_exclusion,
    boundary_geometries, cell_index, CONTEXT_PIXELS, REQUIRED_GAP_M)

SQUARE = dict(type='Polygon', coordinates=[[(0, 0), (10000, 0), (10000, 7700), (0, 7700), (0, 0)]])
GRID = [f'EPSG32644_E{e}_N{n}' for e in range(2, 18) for n in range(2, 14)]


def test_interior_and_edge_counts_are_exact():
    mask, origin = aoi_raster([SQUARE], GRID)
    inside = patch_aoi_stats(mask, origin, 'EPSG32644_E10_N8')
    assert inside == dict(core_outside=0, context_outside=0, core_ok=True, context_ok=True)
    # Cell N14 would span 7000-7500; boundary top 7700 leaves 190 m of the 390 m context outside.
    mask, origin = aoi_raster([SQUARE], GRID + ['EPSG32644_E10_N14'])
    edge = patch_aoi_stats(mask, origin, 'EPSG32644_E10_N14')
    assert edge['core_outside'] == 0 and edge['context_outside'] == 19*128 and edge['context_ok'] is False
    assert 19*128/CONTEXT_PIXELS > .05


def test_shared_raster_slice_equals_per_patch_rasterization():
    mask, origin = aoi_raster([SQUARE], GRID + ['EPSG32644_E10_N14', 'EPSG32644_E0_N0'])
    for grid in ('EPSG32644_E10_N14', 'EPSG32644_E0_N0', 'EPSG32644_E17_N13', 'EPSG32644_E5_N7'):
        east, north = cell_index(grid)
        own = geometry_mask([SQUARE], out_shape=(128, 128), all_touched=False, invert=True,
            transform=Affine(10, 0, east*500-390, 0, -10, (north+1)*500+390))
        rows, cols = patch_window(grid, origin)
        assert np.array_equal(mask[rows, cols], own)


def test_band_exclusion_rounds_required_gap_to_three_rows():
    column = [f'EPSG32644_E0_N{n}' for n in range(0, 20)]
    result = band_edge_exclusion(column)
    assert REQUIRED_GAP_M == 1320
    assert result['500']['excluded_below'] == [1]*4 and result['500']['cell_rows_per_side'] == 1
    assert result['1320']['excluded_below'] == [3]*4 and result['1320']['excluded_above'] == [3]*4
    assert result['1320']['cell_rows_per_side'] == 3


def test_bad_inputs_rejected():
    with pytest.raises(ValueError): cell_index('E10_N3')
    with pytest.raises(ValueError): boundary_geometries(dict(type='FeatureCollection', features=[]))
    bad = dict(type='FeatureCollection', crs=dict(properties=dict(name='EPSG:3857')),
               features=[dict(geometry=SQUARE)])
    with pytest.raises(ValueError): boundary_geometries(bad)
    ok = dict(type='FeatureCollection', crs=dict(properties=dict(name='urn:ogc:def:crs:EPSG::32644')),
              features=[dict(geometry=SQUARE)])
    assert boundary_geometries(ok) == [SQUARE]
