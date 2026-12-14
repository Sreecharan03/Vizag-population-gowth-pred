"""Pure primary-TIFF range planning. No IO, acquisition, decoding or approval."""
import math
import re
from datetime import datetime, timezone


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError('Expected bounded integer metadata')
    return value


def validate_sources(sources):
    """Validate the full pilot identity set; never resolve missing versions."""
    if len(sources) != 48:
        raise ValueError('Exactly 48 pinned scene sources required')
    seen, scenes = set(), {}
    for item in sources:
        key, version = item['key'], item['version_id']
        epoch, role = item['epoch'], item['role']
        if (type(epoch) is not int or epoch not in (2020, 2022, 2024)
                or role not in ('reflectance', 'scl')
                or not isinstance(version, str) or not version or version == 'null'
                or not isinstance(key, str)
                or not key.startswith('vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/'+str(epoch)+'/')
                or not key.endswith('_'+role+'.tif') or key in seen):
            raise ValueError('Wrong or duplicate source identity')
        _integer(item['bytes'], 1)
        if not re.fullmatch('[0-9a-f]{64}', item['expected_sha256']):
            raise ValueError('Missing manifest hash binding')
        scene = item['scene_id']
        if key.rsplit('/', 1)[1] != scene+'_'+role+'.tif':
            raise ValueError('Scene/key mismatch')
        try:
            acquired = datetime.strptime(scene.split('_')[2], '%Y%m%dT%H%M%S').replace(tzinfo=timezone.utc)
        except (ValueError, IndexError) as exc:
            raise ValueError('Invalid scene acquisition') from exc
        if not datetime(epoch, 1, 1, tzinfo=timezone.utc) <= acquired < datetime(epoch, 4, 1, tzinfo=timezone.utc):
            raise ValueError('Scene outside acquisition cutoff')
        seen.add(key)
        scenes.setdefault((epoch, scene), set()).add(role)
    if any(roles != {'reflectance', 'scl'} for roles in scenes.values()) or any(
            sum(year == epoch for year, _ in scenes) != 8 for epoch in (2020, 2022, 2024)):
        raise ValueError('Eight paired scenes per epoch required')
    return tuple(sorted(seen))


def plan_primary_ranges(tags, cells, source, *, block_bytes=262144):
    """Plan 132px halo reads from complete primary tags, clipping source extent.

    Ranges are inclusive. They exclude decoder metadata/masks/read-ahead and
    therefore NEVER authorize C2 or claim a complete extraction budget.
    """
    block_bytes = _integer(block_bytes, 1)
    size = _integer(source['bytes'], 1)
    if not isinstance(source['version_id'], str) or not source['version_id'] or source['version_id'] == 'null':
        raise ValueError('Pinned source version required')
    role = source['role']
    if role not in ('reflectance', 'scl'):
        raise ValueError('Unknown raster role')
    width, height, bands, tw, th = [
        _integer(tags[k][0], 1) for k in (256, 257, 277, 322, 323)]
    if bands != (6 if role == 'reflectance' else 1):
        raise ValueError('Raster role/band count mismatch')
    planar = tags.get(284, [1])[0]
    if type(planar) is not int or planar not in (1, 2):
        raise ValueError('Unsupported planar layout')
    scale, tie, keys = tags[33550], tags[33922], tags[34735]
    if (len(scale) != 3 or list(scale[:2]) != [10, 10] or len(tie) != 6
            or not all(math.isfinite(x) for x in (*scale, *tie))
            or len(keys) < 4 or len(keys) != 4+4*keys[3]):
        raise ValueError('Invalid georeferencing')
    entries = [keys[i:i+4] for i in range(4, len(keys), 4)]
    if len({entry[0] for entry in entries}) != len(entries) or [3072, 0, 1, 32644] not in [list(e) for e in entries]:
        raise ValueError('Expected unambiguous EPSG:32644')
    origin_x, origin_y = tie[3]-tie[0]*10, tie[4]+tie[1]*10
    nx, ny = math.ceil(width/tw), math.ceil(height/th)
    planes = bands if planar == 2 else 1
    offsets, counts = tags[324], tags[325]
    if len(offsets) != nx*ny*planes or len(counts) != len(offsets):
        raise ValueError('Complete primary tile arrays required')
    # Validate ALL offsets, not just the selected subset.
    for offset, count in zip(offsets, counts):
        _integer(offset); _integer(count)
        if (offset == 0) != (count == 0) or offset+count > size:
            raise ValueError('Invalid primary tile extent')
    selected, windows, ids = set(), [], set()
    if not cells:
        raise ValueError('No pilot cells')
    for cell in cells:
        grid = cell['grid_id']
        match = re.fullmatch(r'EPSG32644_E(\d+)_N(\d+)', grid)
        if not match or grid in ids:
            raise ValueError('Invalid or duplicate cell')
        ids.add(grid)
        east, north = map(int, match.groups())
        bounds = [east*500, north*500, (east+1)*500, (north+1)*500]
        supplied = cell['footprint_bounds_m']
        # Published WKT reprojection leaves sub-nanometre round-off. Identity
        # still comes from the integer grid; accept only <=1 micrometre noise.
        if len(supplied) != 4 or not all(
                math.isfinite(value) and math.isclose(value, expected, rel_tol=0, abs_tol=1e-6)
                for value, expected in zip(supplied, bounds)):
            raise ValueError('Cell identifier/bounds mismatch')
        col, row = (bounds[0]+250-660-origin_x)/10, (origin_y-bounds[1]-250-660)/10
        if col != math.floor(col) or row != math.floor(row):
            raise ValueError('Misaligned cell/source grid')
        col, row = int(col), int(row)
        left, top = max(0, col), max(0, row)
        right, bottom = min(width, col+132), min(height, row+132)
        indices = []
        inside = max(0, right-left)*max(0, bottom-top)
        if inside:
            indices = [p*nx*ny+r*nx+c for p in range(planes)
                       for r in range(top//th, math.ceil(bottom/th))
                       for c in range(left//tw, math.ceil(right/tw))]
        selected.update(indices)
        windows.append({'grid_id': grid, 'source_window': [col, row, 132, 132],
                        'outside_source_pixels': 132*132-inside, 'tile_indices': indices})
    ranges = []
    sparse = []
    for i in sorted(selected):
        start, length = offsets[i], counts[i]
        if not length:
            sparse.append(i)
            continue
        end = start+length-1
        ranges.append([start, end])
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]+1:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    blocks = set()
    for start, end in merged:
        blocks.update(range(start//block_bytes, end//block_bytes+1))
    return {'key': source['key'], 'version_id': source['version_id'],
            'windows': windows, 'tile_indices': sorted(selected), 'sparse_tile_indices': sparse,
            'tile_ranges': merged, 'block_indices': sorted(blocks), 'block_bytes': block_bytes,
            'compressed_bytes': sum(b-a+1 for a, b in merged),
            'aligned_bytes': sum(min(block_bytes, size-i*block_bytes) for i in blocks),
            'range_requests': len(blocks), 'execution_authorized': False,
            'complete_decoder_budget': False, 'whole_raster_hash_reverified': False,
            'qualification': 'Primary full-resolution tiles only; metadata, masks and decoder read-ahead excluded'}
