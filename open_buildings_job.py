"""Open Buildings comparison. --action test (offline) then --action compare.

Modal sankar132095/main only. Reads Earth Engine; no B2 access, no model fits.
"""
import hashlib
import json
import os
from pathlib import Path

import modal

from src.utils.source_snapshot import ignore_generated_source

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),
                         os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')

ROOT = Path(__file__).resolve().parent
BASE = 'results/scientific_design_review/'
OUT = ROOT / BASE / 'open-buildings-1.0.0'
INPUTS = {
    'cohort': (BASE + 'clay-screen-1.0.0/metadata-attempt-1/cohort.parquet',
               'bc0caff927bd4591c8c17d716da1cd779625ef8ac03331bde4cd7cca103784f4'),
    'boundary': (BASE + 'clay-design-1.0.0/paired-dw-pixel-canary-attempt-1/boundary.geojson',
                 'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
}
CODE = ('open_buildings_job.py', 'src/labels/open_buildings.py', 'tests/unit/test_open_buildings.py')
BATCH_CELLS = 250

image = (modal.Image.debian_slim(python_version='3.12')
         .pip_install('numpy==2.2.6', 'pandas==2.3.3', 'pyarrow==26.0.0', 'shapely==2.1.2',
                      'rasterio==1.5.0', 'earthengine-api==1.7.56', 'pytest==8.4.2')
         .env({'PYTHONPATH': '/root/vizag'})
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True,
                        ignore=ignore_generated_source))
for name in ('open_buildings_job.py', 'tests/unit/test_open_buildings.py'):
    image = image.add_local_file(name, remote_path='/root/vizag/' + name, copy=True)
app = modal.App('vizag-open-buildings-comparison', image=image)


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def offline_tests():
    import subprocess
    done = subprocess.run(['python', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                           'tests/unit/test_open_buildings.py'],
                          cwd='/root/vizag', capture_output=True, text=True, timeout=240)
    return dict(status='passed' if done.returncode == 0 else 'failed',
                output=(done.stdout + done.stderr)[-20000:])


@app.function(cpu=2, memory=4096, timeout=3600, retries=0,
              secrets=[modal.Secret.from_name('vizag-earthengine', environment_name='main',
                                              required_keys=['EE_PROJECT_ID',
                                                             'EE_SERVICE_ACCOUNT_JSON_B64'])])
def compare_sources(cohort_bytes, boundary_bytes):
    import base64
    import io

    import ee
    import pandas as pd
    from google.oauth2 import service_account
    from shapely.geometry import Polygon, mapping, shape
    from shapely.ops import unary_union

    from src.labels import open_buildings as ob
    from src.models.context_geometry import boundary_geometries

    result = dict(status='failed', b2_requests=0, model_fits=0, labels_changed=False,
                  value_requests=0, completed_batches=0)
    records = []
    try:
        for name, body in (('cohort', cohort_bytes), ('boundary', boundary_bytes)):
            if hashlib.sha256(body).hexdigest() != INPUTS[name][1]:
                raise ValueError(name + ' hash drift')
        dw = ob.dynamic_world_table(pd.read_parquet(io.BytesIO(cohort_bytes)))
        aoi = unary_union([shape(g) for g in boundary_geometries(json.loads(boundary_bytes))])
        cells = {g: Polygon(ob.cell_square(g)).intersection(aoi) for g in dw.index}
        cells = {g: s for g, s in cells.items() if s.area > 0}
        if set(cells) != set(dw.index):
            raise ValueError('A cell has no area inside the boundary')
        expected = {g: s.area / ob.SCALE_M ** 2 for g, s in cells.items()}

        info = json.loads(base64.b64decode(os.environ['EE_SERVICE_ACCOUNT_JSON_B64'], validate=True))
        ee.Initialize(
            credentials=service_account.Credentials.from_service_account_info(
                info, scopes=['https://www.googleapis.com/auth/earthengine']),
            project=os.environ['EE_PROJECT_ID'])
        ee.data.setMaxRetries(0)
        region = ee.Geometry(mapping(aoi), 'EPSG:32644', False)
        grids = sorted(cells)
        result['layer_times'] = {}
        for year in ob.YEARS:
            layer = (ee.ImageCollection(ob.COLLECTION).filterBounds(region)
                     .filterDate(f'{year}-01-01', f'{year + 1}-01-01'))
            times = layer.aggregate_array('system:time_start').distinct().getInfo()
            if len(times) != 1:
                raise ValueError(f'{year}: expected one annual layer, found {len(times)}')
            result['layer_times'][str(year)] = times[0]
            presence = layer.select('building_presence').mosaic()
            bands = ee.Image.cat([presence.gte(t).rename(n) for n, t in ob.THRESHOLDS.items()])
            reducer = ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True)
            names = [f'{n}_{s}' for n in ob.THRESHOLDS for s in ('mean', 'count')]
            for start in range(0, len(grids), BATCH_CELLS):
                batch = grids[start:start + BATCH_CELLS]
                features = ee.FeatureCollection([
                    ee.Feature(ee.Geometry(mapping(cells[g]), 'EPSG:32644', False), {'grid_id': g})
                    for g in batch])
                reduced = bands.reduceRegions(collection=features, reducer=reducer,
                                              crs='EPSG:32644', scale=ob.SCALE_M, tileScale=4)
                result['value_requests'] += 1
                rows = reduced.select(['grid_id', *names], None, False).getInfo()['features']
                for row in rows:
                    values = row['properties']
                    records.append(dict(grid_id=values['grid_id'], year=year,
                                        count=values.get('p20_count'),
                                        **{n: values.get(n + '_mean') for n in ob.THRESHOLDS}))
                result['completed_batches'] += 1
        table = ob.open_buildings_table(records, expected, grids)
        result.update(ob.compare(dw, table), status='passed')
        result['cells_csv'] = dw.join(table).to_csv()
    except Exception as exc:
        result.update(error_type=type(exc).__name__, message=str(exc)[:2000],
                      partial_records=len(records))
    return result


@app.local_entrypoint()
def main(action: str):
    from src.utils.durable_review import submit_once

    if action not in ('test', 'compare'):
        raise ValueError('action must be test or compare')
    code = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in CODE}
    stem = 'tests-attempt-1' if action == 'test' else 'compare-attempt-1'
    target, job = OUT / (stem + '.json'), OUT / (stem + '-job.json')
    if target.exists():
        raise FileExistsError('Preserve the existing result')
    bodies = {}
    if action == 'compare':
        tests = json.loads((OUT / 'tests-attempt-1.json').read_bytes())
        if tests['status'] != 'passed' or tests['code_hashes'] != code:
            raise ValueError('A passing test run on this exact code is required first')
        bodies = {name: (ROOT / path).read_bytes() for name, (path, _) in INPUTS.items()}
    if job.exists():
        record = json.loads(job.read_bytes())
        if record['code_hashes'] != code:
            raise ValueError('Reservation belongs to different code')
    else:
        spawn = (offline_tests.spawn if action == 'test'
                 else lambda: compare_sources.spawn(bodies['cohort'], bodies['boundary']))
        record = submit_once(job, spawn, dict(profile='sankar132095', environment='main',
                                              code_hashes=code))
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    result['code_hashes'] = code
    table = result.pop('cells_csv', None)
    raw = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    if len(raw.encode()) > 1048576 or (table and len(table.encode()) > 8388608):
        raise ValueError('Output size cap')
    if table:
        with (OUT / 'cells-attempt-1.csv').open('x', encoding='utf-8', newline='') as stream:
            stream.write(table)
    with target.open('x', encoding='utf-8') as stream:
        stream.write(raw)
    print(raw, flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Run failed; evidence saved; no retry')
