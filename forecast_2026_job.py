"""2024 ranking scored on 2026. --action test, rank, then score.

Rules: docs/forecast-2026-test.md. Modal sankar132095/main only; no fitting.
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
OUT = ROOT / BASE / 'forecast-2026-1.0.0'
FIT = BASE + 'clay-screen-1.0.1/fit-attempt-1/'
INPUTS = {
    'features.csv': ('results/feature_csv_export_2026_12_07/assembled_cell_epoch_features.csv',
                     'a9c5464a544285b40bf6043e76227f393129f68f62f41cd0c1fae66b652678bb'),
    'cohort.parquet': (BASE + 'clay-screen-1.0.0/metadata-attempt-1/cohort.parquet',
                       'bc0caff927bd4591c8c17d716da1cd779625ef8ac03331bde4cd7cca103784f4'),
    'predictions.csv': (FIT + 'development_predictions.csv',
                        '2467d6302be28e50d60e425fc8d221a842afe59f7552d07b738da612928fa38c'),
    'models.joblib': (FIT + 'models.joblib',
                      '337290910208a1e14cb0cd931b2d86ac5e9bfba3d6efe1fb243d5624df60af7b'),
    'boundary.geojson': (BASE + 'clay-design-1.0.0/paired-dw-pixel-canary-attempt-1/boundary.geojson',
                         'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
}
CODE = ('forecast_2026_job.py', 'src/labels/forecast_2026.py', 'tests/unit/test_forecast_2026.py',
        'docs/forecast-2026-test.md')

image = (modal.Image.debian_slim(python_version='3.12')
         .pip_install('numpy==2.2.6', 'pandas==2.3.3', 'scipy==1.16.3', 'scikit-learn==1.7.2',
                      'joblib==1.5.2', 'threadpoolctl==3.6.0', 'pyarrow==26.0.0',
                      'rasterio==1.5.0', 'shapely==2.1.2', 'earthengine-api==1.7.56',
                      'requests==2.34.2', 'boto3==1.43.0', 'PyYAML', 'pytest==8.4.2')
         .env({'PYTHONPATH': '/root/vizag'})
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True,
                        ignore=ignore_generated_source)
         .add_local_dir('configs', remote_path='/root/vizag/configs', copy=True))
for _name in ('forecast_2026_job.py', 'tests/unit/test_forecast_2026.py'):
    image = image.add_local_file(_name, remote_path='/root/vizag/' + _name, copy=True)
for _name, (_path, _) in INPUTS.items():
    image = image.add_local_file(_path, remote_path='/opt/forecast/' + _name, copy=True)
app = modal.App('vizag-forecast-2026', image=image)

SECRETS = [
    modal.Secret.from_name('vizag-earthengine', environment_name='main',
                           required_keys=['EE_PROJECT_ID', 'EE_SERVICE_ACCOUNT_JSON_B64']),
    modal.Secret.from_name('vizag-b2', environment_name='main',
                           required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])]


def load_inputs():
    bodies = {n: Path('/opt/forecast', n).read_bytes() for n in INPUTS}
    for name, body in bodies.items():
        if hashlib.sha256(body).hexdigest() != INPUTS[name][1]:
            raise ValueError(name + ' hash drift')
    return bodies


class EarthEngineLabels:
    """Recreate the stored seasonal label-mode raster and aggregate it per cell."""

    def __init__(self, boundary_bytes, grid_ids, record):
        import base64

        import ee
        import yaml
        from google.oauth2 import service_account
        from rasterio.features import geometry_mask
        from rasterio.transform import Affine

        from src.labels import forecast_2026 as f
        from src.models.context_geometry import boundary_geometries

        config = Path('/root/vizag/configs')
        self.policy = yaml.safe_load((config / 'built_up_preflight.yaml').read_text())['dynamic_world']
        grid = yaml.safe_load((config / 'preprocessing.yaml').read_text())['extraction']
        self.width, self.height = grid['output_width'], grid['output_height']
        left, top = grid['output_bounds'][0], grid['output_bounds'][3]
        self.transform = Affine(10, 0, left, 0, -10, top)
        self.inside = geometry_mask(boundary_geometries(json.loads(boundary_bytes)),
                                    out_shape=(self.height, self.width),
                                    transform=self.transform, invert=True)
        if int(self.inside.sum()) != self.policy['expected_aoi_pixels']:
            raise ValueError('AOI pixel count differs from the stored contract')
        self.ids = f.cell_raster(grid_ids, self.width, self.height, left, top)
        self.grid_ids, self.record, self.ee, self.f = grid_ids, record, ee, f
        info = json.loads(base64.b64decode(os.environ['EE_SERVICE_ACCOUNT_JSON_B64'], validate=True))
        ee.Initialize(
            credentials=service_account.Credentials.from_service_account_info(
                info, scopes=['https://www.googleapis.com/auth/earthengine']),
            project=os.environ['EE_PROJECT_ID'])
        ee.data.setMaxRetries(0)

    def year(self, year):
        import io
        import zipfile

        import numpy as np
        import requests
        from rasterio.io import MemoryFile
        from rasterio.transform import Affine

        ee, policy = self.ee, self.policy
        start = f'{year}-{policy["window_start_month_day"]}'
        end = f'{year}-{policy["window_end_exclusive_month_day"]}'
        collection = (ee.ImageCollection(policy['collection']).filterDate(start, end)
                      .filter(ee.Filter.stringEndsWith('system:index', f'_{policy["tile"]}'))
                      .sort('system:time_start'))
        indexes = collection.aggregate_array('system:index').getInfo()
        if not indexes or len(indexes) > policy['maximum_observations']:
            raise ValueError(f'{year}: unexpected observation count {len(indexes)}')
        groups = {}
        for index in indexes:
            groups.setdefault(index.split('_', 1)[0], []).append(index)
        modes = [collection.filter(ee.Filter.inList('system:index', groups[t]))
                 .select('label').mode().rename('label') for t in sorted(groups)]
        image = (ee.ImageCollection.fromImages(modes).select('label').mode()
                 .rename('label_mode').toUint8().unmask(255))
        raster = np.full((self.height, self.width), 255, 'uint8')
        size, tiles = policy['download_tile_pixels'], 0
        for row in range(0, self.height, size):
            for col in range(0, self.width, size):
                h, w = min(size, self.height - row), min(size, self.width - col)
                if not self.inside[row:row + h, col:col + w].any():
                    continue
                transform = self.transform * Affine.translation(col, row)
                url = image.getDownloadURL(dict(
                    name=f'label_{year}_{row}_{col}', crs='EPSG:32644',
                    crs_transform=list(transform)[:6], dimensions=[w, h], format='GEO_TIFF'))
                response = requests.get(url, timeout=300)
                response.raise_for_status()
                body = response.content
                if body[:2] == b'PK':
                    with zipfile.ZipFile(io.BytesIO(body)) as archive:
                        names = [n for n in archive.namelist() if n.lower().endswith('.tif')]
                        if len(names) != 1:
                            raise ValueError('Unexpected tile archive')
                        body = archive.read(names[0])
                with MemoryFile(body) as memory, memory.open() as tile:
                    if (tile.count, tile.width, tile.height) != (1, w, h) \
                            or not tile.transform.almost_equals(transform):
                        raise ValueError('Tile grid mismatch')
                    raster[row:row + h, col:col + w] = tile.read(1)
                tiles += 1
        coverage = float((raster[self.inside] != 255).mean())
        self.record[str(year)] = dict(assets=len(indexes), acquisitions=len(groups),
                                      first=min(groups), last=max(groups), tiles=tiles,
                                      aoi_valid_fraction=coverage)
        if coverage < policy['minimum_coverage_fraction']:
            raise ValueError(f'{year}: coverage {coverage:.4f} below contract')
        return self.f.aggregate(raster, self.inside, self.ids, self.grid_ids)


def failure(result, exc):
    result.update(error_type=type(exc).__name__, message=str(exc)[:2000])
    return result


@app.function(cpu=2, memory=4096, timeout=600, retries=0)
def offline_tests():
    import subprocess
    done = subprocess.run(['python', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                           'tests/unit/test_forecast_2026.py'],
                          cwd='/root/vizag', capture_output=True, text=True, timeout=500)
    return dict(status='passed' if done.returncode == 0 else 'failed',
                output=(done.stdout + done.stderr)[-20000:])


@app.function(cpu=2, memory=8192, timeout=1800, retries=0, secrets=SECRETS)
def make_ranking():
    import io

    import boto3
    import joblib
    import numpy as np
    import pandas as pd
    import yaml
    from botocore.config import Config

    from src.labels import forecast_2026 as f

    result = dict(status='failed', model_fits=0, b2_writes=0, requested_2026=False,
                  earth_engine={})
    try:
        bodies = load_inputs()
        models = joblib.load(io.BytesIO(bodies['models.joblib']))
        features = pd.read_csv(io.BytesIO(bodies['features.csv']), encoding='utf-8-sig',
                               float_precision='round_trip')
        columns = ['grid_id', 'aoi_fraction', *f.MEANS, *f.SUPPORT,
                   'elevation_mean_m', 'slope_mean_degrees']

        def matrix(frame, arm):
            return frame[f.MEANS if arm == 'A' else f.MEANS + f.STATE].to_numpy(float)

        # Gate 1: the saved model and this feature code reproduce the saved 2020 scores.
        cohort = pd.read_parquet(io.BytesIO(bodies['cohort.parquet']))
        old = cohort.loc[cohort.start_epoch.eq(2020)].set_index('grid_id')
        rebuilt = f.build_features(
            features.loc[features.epoch.eq(2020), columns],
            old.built_fraction_t1.where(old.built_evidence_t1),
            old.water_fraction_t1.where(old.water_evidence_t1))
        if not np.array_equal(rebuilt.issued.to_numpy(), old.issued.loc[rebuilt.index].to_numpy(bool)):
            raise ValueError('Issued cells differ from the saved 2020 cohort')
        saved = pd.read_csv(io.BytesIO(bodies['predictions.csv']),
                            float_precision='round_trip').set_index('grid_id')
        gaps = {}
        for arm in ('B_tree', 'A'):
            again = models[arm].predict_proba(matrix(rebuilt.loc[saved.index], arm))[:, 1]
            gaps[arm] = float(np.max(np.abs(again - saved[arm + '_probability'].to_numpy())))
        result['saved_score_reproduction_max_difference'] = gaps
        if max(gaps.values()) > 1e-9:
            raise ValueError('Saved development probabilities not reproduced')

        # Stored labels: one pinned read.
        config = Path('/root/vizag/configs')
        spec = yaml.safe_load((config / 'dataset_assembly.yaml').read_text())['sources']['labels']
        b2 = yaml.safe_load((config / 'b2.yaml').read_text())
        client = boto3.client('s3', endpoint_url=b2['endpoint_url'],
                              aws_access_key_id=os.environ['B2_KEY_ID'],
                              aws_secret_access_key=os.environ['B2_APPLICATION_KEY'],
                              config=Config(retries={'total_max_attempts': 1}))
        response = client.get_object(Bucket=b2['bucket'], Key=spec['key'],
                                     VersionId=spec['version_id'])
        body = response['Body'].read(spec['bytes'] + 1)
        if len(body) != spec['bytes'] or hashlib.sha256(body).hexdigest() != spec['sha256']:
            raise ValueError('Stored label identity mismatch')
        result['b2_bytes'] = len(body)
        labels = pd.read_parquet(io.BytesIO(body))
        last = labels.loc[labels.start_epoch.eq(2022)].set_index('grid_id').sort_index()
        grids = list(last.index)
        if len(grids) != 6371:
            raise ValueError('Label cell count differs')

        # Gate 2: Earth Engine reproduces the stored 2022 and 2024 fractions.
        source = EarthEngineLabels(bodies['boundary.geojson'], grids, result['earth_engine'])
        y2022, y2024 = source.year(2022), source.year(2024)
        stored_2024 = last.built_fraction_t2.where(last.built_evidence_t2)
        result['label_reproduction'] = dict(
            built_2022=f.reproduction(y2022.built, last.built_fraction_t1.where(last.built_evidence_t1)),
            water_2022=f.reproduction(y2022.water, last.water_fraction_t1.where(last.water_evidence_t1)),
            built_2024=f.reproduction(y2024.built, stored_2024))
        if not all(v['passed'] for v in result['label_reproduction'].values()):
            raise ValueError('Stored labels not reproduced')

        rows = f.build_features(features.loc[features.epoch.eq(2024), columns],
                                stored_2024, y2024.water)
        ranking = rows.loc[rows.issued].copy()
        for arm in ('B_tree', 'A'):
            ranking[arm + '_probability'] = models[arm].predict_proba(matrix(ranking, arm))[:, 1]
        ranking['built_2024'] = ranking.built_fraction_t1
        ranking['flagged_top10'] = f.top_flags(ranking.B_tree_probability.to_numpy())
        keep = ['built_2024', 'B_tree_probability', 'A_probability', 'flagged_top10']
        result.update(status='passed', issued_cells=len(ranking),
                      flagged_cells=int(ranking.flagged_top10.sum()),
                      table_csv=ranking[keep].reset_index().to_csv(index=False))
    except Exception as exc:
        return failure(result, exc)
    return result


@app.function(cpu=2, memory=8192, timeout=1800, retries=0, secrets=SECRETS[:1])
def score_ranking(ranking_bytes, expected_sha256):
    import io

    import pandas as pd

    from src.labels import forecast_2026 as f

    result = dict(status='failed', model_fits=0, b2_writes=0, requested_2026=False,
                  earth_engine={}, ranking_sha256=expected_sha256)
    try:
        if hashlib.sha256(ranking_bytes).hexdigest() != expected_sha256:
            raise ValueError('Ranking hash drift')
        ranking = pd.read_csv(io.BytesIO(ranking_bytes), float_precision='round_trip')
        bodies = load_inputs()
        features = pd.read_csv(io.BytesIO(bodies['features.csv']), encoding='utf-8-sig',
                               usecols=['grid_id', 'epoch'])
        grids = sorted(features.loc[features.epoch.eq(2024), 'grid_id'])
        source = EarthEngineLabels(bodies['boundary.geojson'], grids, result['earth_engine'])
        result['requested_2026'] = True
        future = source.year(2026)
        metrics, table = f.score(ranking, future.built)
        result.update(metrics, status='passed', table_csv=table.to_csv(index=False),
                      claim='One later period of a satellite proxy; not physical construction')
    except Exception as exc:
        return failure(result, exc)
    return result


@app.local_entrypoint()
def main(action: str):
    from src.utils.durable_review import submit_once

    if action not in ('test', 'rank', 'score'):
        raise ValueError('action must be test, rank or score')
    code = {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in CODE}
    stem = {'test': 'tests', 'rank': 'rank', 'score': 'score'}[action] + '-attempt-1'
    target, job = OUT / (stem + '.json'), OUT / (stem + '-job.json')
    if target.exists():
        raise FileExistsError('Preserve the existing result')

    def passed(name):
        receipt = json.loads((OUT / (name + '-attempt-1.json')).read_bytes())
        if receipt['status'] != 'passed' or receipt['code_hashes'] != code:
            raise ValueError(f'A passing {name} run on this exact code is required first')
        return receipt

    if action == 'test':
        spawn = offline_tests.spawn
    elif action == 'rank':
        passed('tests')
        spawn = make_ranking.spawn
    else:
        receipt = passed('rank')
        body = (OUT / 'ranking-attempt-1.csv').read_bytes()
        spawn = lambda: score_ranking.spawn(body, receipt['table_sha256'])
    if job.exists():
        record = json.loads(job.read_bytes())
        if record['code_hashes'] != code:
            raise ValueError('Reservation belongs to different code')
    else:
        record = submit_once(job, spawn, dict(profile='sankar132095', environment='main',
                                              code_hashes=code))
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    result['code_hashes'] = code
    table = result.pop('table_csv', None)
    if table:
        body = table.encode()
        name = 'ranking-attempt-1.csv' if action == 'rank' else 'scored-cells-attempt-1.csv'
        with (OUT / name).open('xb') as stream:
            stream.write(body)
        result['table_sha256'] = hashlib.sha256(body).hexdigest()
    raw = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    with target.open('x', encoding='utf-8') as stream:
        stream.write(raw)
    print(raw, flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Run failed; evidence saved; no retry')
