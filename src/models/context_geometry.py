"""Label-free geometry of 128x128 (1,280 m) Clay patches. No IO, imagery or fitting.

Mirrors `clay_adapter.prepare_patch`: pixels outside the AOI are invalid and a
patch is accepted only if invalid/region <= 0.05 separately for the 2,500-pixel
core and 13,884-pixel context. AOI alone therefore gives a LOWER bound on
abstention: clouds, SCL, nodata and source extent can only add to it.
Also counts cells removed by context-aware northing-band separation.
"""
import re
import numpy as np

PATCH, CORE = 128, slice(39, 89)
CONTEXT_PIXELS = PATCH*PATCH - 50*50
CAP = .05
EXTENSION_M = 390          # 128-pixel patch beyond each 500 m cell edge
INPUT_EXTENSION_M = 410    # 132-pixel read incl. 2-pixel SCL dilation halo


def cell_index(grid_id):
    match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', grid_id)
    if match is None: raise ValueError('Unexpected cell identifier')
    return int(match[1]), int(match[2])


def boundary_geometries(doc):
    """Projected EPSG:32644 polygons; same CRS acceptance as the DW canary rasterizer."""
    from rasterio.crs import CRS
    from rasterio.warp import transform_geom
    from shapely.geometry import shape
    if not isinstance(doc, dict) or doc.get('type') != 'FeatureCollection' or not doc.get('features'):
        raise ValueError('Boundary must be a nonempty FeatureCollection')
    crs = doc.get('crs', {}).get('properties', {}).get('name', 'EPSG:4326')
    if crs not in ('EPSG:4326', 'urn:ogc:def:crs:OGC:1.3:CRS84', 'urn:ogc:def:crs:EPSG::4326',
                   'EPSG:32644', 'urn:ogc:def:crs:EPSG::32644'):
        raise ValueError('Unexpected boundary CRS')
    source, target = CRS.from_string(crs), CRS.from_epsg(32644)
    geometries = []
    for feature in doc['features']:
        polygon = shape(feature.get('geometry'))
        if polygon.geom_type not in ('Polygon', 'MultiPolygon') or polygon.is_empty or not polygon.is_valid:
            raise ValueError('Boundary geometry invalid')
        geometries.append(feature['geometry'] if source == target
                          else transform_geom(source, target, feature['geometry']))
    return geometries


def aoi_raster(geometries, grid_ids):
    """One pixel-centre AOI raster on the aligned 10 m grid covering every patch."""
    from affine import Affine
    from rasterio.features import geometry_mask
    index = np.array([cell_index(g) for g in grid_ids])
    x0 = int(index[:, 0].min())*500 - EXTENSION_M; x1 = (int(index[:, 0].max())+1)*500 + EXTENSION_M
    y0 = int(index[:, 1].min())*500 - EXTENSION_M; y1 = (int(index[:, 1].max())+1)*500 + EXTENSION_M
    shape = ((y1-y0)//10, (x1-x0)//10)
    mask = geometry_mask(geometries, out_shape=shape, transform=Affine(10, 0, x0, 0, -10, y1),
                         all_touched=False, invert=True)
    return mask, (x0, y1)


def patch_window(grid_id, origin):
    east, north = cell_index(grid_id); x0, top = origin
    col = (east*500 - EXTENSION_M - x0)//10; row = (top - (north+1)*500 - EXTENSION_M)//10
    if col < 0 or row < 0: raise ValueError('Patch outside planned raster')
    return slice(row, row+PATCH), slice(col, col+PATCH)


def patch_aoi_stats(mask, origin, grid_id):
    rows, cols = patch_window(grid_id, origin); patch = mask[rows, cols]
    if patch.shape != (PATCH, PATCH): raise ValueError('Patch outside planned raster')
    core_outside = int(2500 - patch[CORE, CORE].sum())
    context_outside = int(PATCH*PATCH - patch.sum()) - core_outside
    return dict(core_outside=core_outside, context_outside=context_outside,
                core_ok=core_outside/2500 <= CAP, context_ok=context_outside/CONTEXT_PIXELS <= CAP)


REQUIRED_GAP_M = 500 + 2*INPUT_EXTENSION_M   # 1,320 m cell-edge to band-edge


def band_edge_exclusion(grid_ids, block_m=2000, gaps_m=(500, REQUIRED_GAP_M)):
    """Per internal 2 km northing edge: cells a fold on the other side would exclude.

    Contiguous northing bands span the full east-west width, so separation is
    1-D. A training cell is kept only if its edge distance to the validation
    band edge is >= gap (existing rule with gap 500). Counted separately below
    and above each candidate edge. Actual band edges depend on training-row
    weights and are not reconstructed here.
    """
    north = np.array([cell_index(g)[1] for g in grid_ids])
    low, high = north*500, (north+1)*500
    edges = np.arange((low.min()//block_m+1)*block_m, high.max(), block_m)
    result = {}
    for gap in gaps_m:
        below = [int(((high <= e) & (e-high < gap)).sum()) for e in edges]
        above = [int(((low >= e) & (low-e < gap)).sum()) for e in edges]
        rows = len({int(e-h) for e in edges for h in high[(high <= e) & (e-high < gap)]})
        result[str(gap)] = dict(edges=edges.tolist(), excluded_below=below, excluded_above=above,
                                cell_rows_per_side=rows)
    return result
