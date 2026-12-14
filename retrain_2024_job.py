"""Retrain on growth up to 2024. --action test, then fit.

Rules: docs/retrain-2024.md. Modal sankar132095/main only.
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
OUT = ROOT / BASE / 'retrain-2024-1.0.0'
INPUTS = {
    'features.csv': ('results/feature_csv_export_2026_12_07/assembled_cell_epoch_features.csv',
                     'a9c5464a544285b40bf6043e76227f393129f68f62f41cd0c1fae66b652678bb'),
    'scored.csv': (BASE + 'forecast-2026-1.0.0/scored-cells-attempt-1.csv',
                   '6590c38f89501c05e7f0991e653b1d578e178bb82334be521ff3a4528b566ddf'),
    'models.joblib': (BASE + 'clay-screen-1.0.1/fit-attempt-1/models.joblib',
                      '337290910208a1e14cb0cd931b2d86ac5e9bfba3d6efe1fb243d5624df60af7b'),
    'boundary.geojson': (BASE + 'clay-design-1.0.0/paired-dw-pixel-canary-attempt-1/boundary.geojson',
                         'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
}
CODE = ('retrain_2024_job.py', 'src/models/retrain_2024.py', 'tests/unit/test_retrain_2024.py',
        'docs/retrain-2024.md', 'forecast_2026_job.py', 'src/labels/forecast_2026.py')

image = (modal.Image.debian_slim(python_version='3.12')
         .pip_install('numpy==2.2.6', 'pandas==2.3.3', 'scipy==1.16.3', 'scikit-learn==1.7.2',
                      'joblib==1.5.2', 'threadpoolctl==3.6.0', 'pyarrow==26.0.0',
                      'rasterio==1.5.0', 'shapely==2.1.2', 'earthengine-api==1.7.56',
                      'requests==2.34.2', 'boto3==1.43.0', 'PyYAML', 'pytest==8.4.2')
         .env({'PYTHONPATH': '/root/vizag'})
         .add_local_dir('src', remote_path='/root/vizag/src', copy=True,
                        ignore=ignore_generated_source)
         .add_local_dir('configs', remote_path='/root/vizag/configs', copy=True))
for _name in ('retrain_2024_job.py', 'forecast_2026_job.py', 'tests/unit/test_retrain_2024.py'):
    image = image.add_local_file(_name, remote_path='/root/vizag/' + _name, copy=True)
for _name, (_path, _) in INPUTS.items():
    image = image.add_local_file(_path, remote_path='/opt/retrain/' + _name, copy=True)
app = modal.App('vizag-retrain-2024', image=image)

SECRETS = [
    modal.Secret.from_name('vizag-earthengine', environment_name='main',
                           required_keys=['EE_PROJECT_ID', 'EE_SERVICE_ACCOUNT_JSON_B64']),
    modal.Secret.from_name('vizag-b2', environment_name='main',
                           required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])]


@app.function(cpu=2, memory=4096, timeout=600, retries=0)
def offline_tests():
    import subprocess
    done = subprocess.run(['python', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                           'tests/unit/test_retrain_2024.py'],
                          cwd='/root/vizag', capture_output=True, text=True, timeout=500)
    return dict(status='passed' if done.returncode == 0 else 'failed',
                output=(done.stdout + done.stderr)[-20000:])


@app.function(cpu=2, memory=4096, timeout=1800, retries=0, secrets=SECRETS)
def fit_and_compare():
    import io

    import boto3
    import joblib
    import numpy as np
    import pandas as pd
    import yaml
    from botocore.config import Config
    from sklearn.base import clone

    from forecast_2026_job import EarthEngineLabels
    from src.labels import forecast_2026 as f
    from src.models import retrain_2024 as r

    result = dict(status='failed', model_fits=0, b2_writes=0, earth_engine={})
    try:
        bodies = {n: Path('/opt/retrain', n).read_bytes() for n in INPUTS}
        for name, body in bodies.items():
            if hashlib.sha256(body).hexdigest() != INPUTS[name][1]:
                raise ValueError(name + ' hash drift')
        saved = joblib.load(io.BytesIO(bodies['models.joblib']))['B_tree']
        features = pd.read_csv(io.BytesIO(bodies['features.csv']), encoding='utf-8-sig',
                               float_precision='round_trip')
        features = features[['grid_id', 'epoch', 'aoi_fraction', *f.MEANS, *f.SUPPORT,
                             'elevation_mean_m', 'slope_mean_degrees']]
        scored = pd.read_csv(io.BytesIO(bodies['scored.csv']),
                             float_precision='round_trip').set_index('grid_id').sort_index()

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

        periods = {s: r.training_rows(features, labels, s) for s in r.STARTS}
        result['training'] = {str(s): dict(rows=len(p), positives=int(p.growth.sum()))
                              for s, p in periods.items()}
        if (len(periods[2018]) != 4566 or len(periods[2020]) != 4504
                or int(periods[2020].growth.sum()) != 147):
            raise ValueError('Training cohorts differ from the recorded counts')

        # 2024 inputs: stored built fraction, water from the same Earth Engine recipe.
        last = labels.loc[labels.start_epoch.eq(2022)].set_index('grid_id').sort_index()
        stored_2024 = last.built_fraction_t2.where(last.built_evidence_t2)
        source = EarthEngineLabels(bodies['boundary.geojson'], list(last.index),
                                   result['earth_engine'])
        y2024 = source.year(2024)
        result['built_2024_reproduction'] = f.reproduction(y2024.built, stored_2024)
        if not result['built_2024_reproduction']['passed']:
            raise ValueError('Stored 2024 labels not reproduced')
        now = f.build_features(features.loc[features.epoch.eq(2024)], stored_2024, y2024.water)
        if list(now.index[now.issued]) != list(scored.index):
            raise ValueError('Issued 2024 cells differ from the saved ranking')
        now = now.loc[scored.index]

        columns = f.MEANS + f.STATE
        x_now = now[columns].to_numpy(float)
        probability = dict(saved=saved.predict_proba(x_now)[:, 1])
        gap = float(np.max(np.abs(probability['saved'] - scored.B_tree_probability.to_numpy())))
        result['saved_score_reproduction_max_difference'] = gap
        if gap > 1e-9:
            raise ValueError('Saved 2024 probabilities not reproduced')

        models = {}
        for arm, frame in (('refit_2018', periods[2018]),
                           ('retrain_all', pd.concat([periods[s] for s in r.STARTS]))):
            models[arm] = clone(saved).fit(frame[columns].to_numpy(float),
                                           frame.growth.to_numpy(int))
            result['model_fits'] += 1
            probability[arm] = models[arm].predict_proba(x_now)[:, 1]

        out = scored[['built_2024', 'built_2026']].copy()
        for arm in r.ARMS:
            out[arm + '_probability'] = probability[arm]
        out = out.reset_index()
        stream = io.BytesIO()
        joblib.dump(models, stream)
        result.update(r.compare(out), status='passed', table_csv=out.to_csv(index=False),
                      model_bytes=stream.getvalue(),
                      claim='2026 already seen; not a fresh test')
    except Exception as exc:
        result.update(error_type=type(exc).__name__, message=str(exc)[:2000])
    return result


@app.local_entrypoint()
def main(action: str):
    from src.utils.durable_review import submit_once

    if action not in ('test', 'fit'):
        raise ValueError('action must be test or fit')
    code = {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in CODE}
    stem = {'test': 'tests', 'fit': 'fit'}[action] + '-attempt-1'
    target, job = OUT / (stem + '.json'), OUT / (stem + '-job.json')
    if target.exists():
        raise FileExistsError('Preserve the existing result')
    if action == 'fit':
        receipt = json.loads((OUT / 'tests-attempt-1.json').read_bytes())
        if receipt['status'] != 'passed' or receipt['code_hashes'] != code:
            raise ValueError('A passing test run on this exact code is required first')
    spawn = offline_tests.spawn if action == 'test' else fit_and_compare.spawn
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
    for key, name in (('table_csv', 'predictions-attempt-1.csv'),
                      ('model_bytes', 'models-attempt-1.joblib')):
        value = result.pop(key, None)
        if value:
            body = value.encode() if isinstance(value, str) else value
            with (OUT / name).open('xb') as stream:
                stream.write(body)
            result[key + '_sha256'] = hashlib.sha256(body).hexdigest()
    raw = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    with target.open('x', encoding='utf-8') as stream:
        stream.write(raw)
    print(raw, flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Run failed; evidence saved; no retry')
