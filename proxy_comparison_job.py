"""Bounded Modal proxy stages; benchmark uses hash-pinned saved estimators."""
import json
from pathlib import Path
import modal

if modal.is_local():
    from modal_app import image
else:
    image = None
app = modal.App('vizag-proxy-comparison-preflight', image=image)
secret = modal.Secret.from_name('vizag-b2', environment_name='main',
                               required_keys=['B2_KEY_ID', 'B2_APPLICATION_KEY'])
FROZEN_RECEIPT_SHA = '50124c5b73fb52eaaf9c6f283b6410e8cb3864c02ebb1ace128555aa804e5b05'
FROZEN_ESTIMATOR_SHA = 'ff2d1725f84373ca15e49b926241080d77edd0e57c6abaadccbeac55414e1cd7'


@app.function(secrets=[secret], cpu=2, memory=4096, timeout=300, retries=0)
def preflight(phase: str = 'preflight', expected: dict | None = None,
              frozen_receipt: bytes = b'', frozen_estimators: bytes = b''):
    import hashlib
    import io
    import os
    import boto3
    import pandas as pd
    from botocore.config import Config
    from src.utils.io import load_config
    from src.models.proxy_comparison import build_cohort, PREDICTORS, compare_development

    if phase not in {'preflight', 'development', 'benchmark'}:
        raise ValueError('Unknown phase')
    if phase == 'benchmark':
        import importlib.metadata
        if (hashlib.sha256(frozen_receipt).hexdigest() != FROZEN_RECEIPT_SHA
                or hashlib.sha256(frozen_estimators).hexdigest() != FROZEN_ESTIMATOR_SHA):
            raise ValueError('Frozen artifact identity mismatch; refusing deserialization')
        frozen = json.loads(frozen_receipt)
        if any(importlib.metadata.version(k) != v for k, v in frozen['versions'].items()):
            raise ValueError('Estimator runtime version mismatch')

    assembly, b2 = load_config('dataset_assembly'), load_config('b2')
    specs = {name: assembly['sources'][name] for name in ['features', 'labels']}
    if phase == 'benchmark' and specs != frozen['sources']:
        raise ValueError('Frozen sources changed')
    if sum(s['bytes'] for s in specs.values()) != 4015559:
        raise ValueError('Approved two-source payload changed')
    client = boto3.client('s3', endpoint_url=b2['endpoint_url'],
        aws_access_key_id=os.environ['B2_KEY_ID'],
        aws_secret_access_key=os.environ['B2_APPLICATION_KEY'],
        config=Config(connect_timeout=20, read_timeout=90, retries={'total_max_attempts': 1}))
    allowed = {s['key']: s for s in specs.values()}
    seen = set()
    def guard(model, params, **kwargs):
        spec = allowed.get(params.get('Key'))
        if (model.name != 'GetObject' or spec is None
                or params.get('Bucket') != b2['bucket']
                or params.get('VersionId') != spec['version_id']
                or spec['key'] in seen or 'Range' in params):
            raise PermissionError('Exact-version read-once scope violated')
        seen.add(spec['key'])
    client.meta.events.register('before-parameter-build.s3', guard)
    frames = {}
    for name, spec in specs.items():
        response = client.get_object(Bucket=b2['bucket'], Key=spec['key'], VersionId=spec['version_id'])
        try:
            if response['ContentLength'] != spec['bytes'] or response.get('VersionId') != spec['version_id']:
                raise ValueError('Response identity changed')
            body = response['Body'].read(spec['bytes'] + 1)
        finally:
            response['Body'].close()
        if len(body) != spec['bytes'] or hashlib.sha256(body).hexdigest() != spec['sha256']:
            raise ValueError('Payload hash/length changed')
        frames[name] = pd.read_parquet(io.BytesIO(body))
    if len(frames['features']) != 25484 or len(frames['labels']) != 19113:
        raise ValueError('Source dimensions changed')
    cohort = build_cohort(frames['features'], frames['labels'])
    periods = []
    for (start, end), rows in cohort.groupby(['start_epoch', 'end_epoch']):
        periods.append({'start_epoch': int(start), 'end_epoch': int(end),
            'candidates': len(rows), 'issued': int(rows.issued.sum()),
            'scorable': int(rows.scorable.sum()),
            'issued_unscorable': int((rows.issued & ~rows.scorable).sum())})
    receipt = {'status': 'proxy_cohort_preflight_passed_no_fits', 'source_bytes': 4015559,
            'sources': specs, 'b2_writes': 0, 'model_fits': 0,
            'predictors': list(PREDICTORS), 'periods': periods,
            'implementation_sha256': hashlib.sha256(
                Path('/root/vizag/src/models/proxy_comparison.py').read_bytes()).hexdigest(),
            'claim': 'retrospective satellite-proxy prediction; not independently validated construction'}
    if phase == 'preflight':
        return receipt
    if expected is None or any(receipt[k] != expected[k] for k in ['sources', 'periods', 'predictors']):
        raise ValueError('Production cohort differs from verified preflight')
    import base64
    import importlib.metadata
    import pickle
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=2):
        if phase == 'benchmark':
            from src.models.proxy_comparison import evaluate_frozen_benchmark
            fitted = pickle.loads(frozen_estimators)  # Only the exact pinned trusted artifact.
            report, predictions = evaluate_frozen_benchmark(cohort, fitted, frozen['report'])
        else:
            report, predictions, fitted = compare_development(cohort, return_estimators=True)
    receipt.update(status=('proxy_benchmark_complete_no_refit' if phase == 'benchmark'
                           else 'proxy_development_complete_benchmark_not_scored'),
        model_fits=0 if phase == 'benchmark' else 2,
        report=report, versions={name: importlib.metadata.version(name)
            for name in ['scikit-learn', 'numpy', 'pandas']})
    if phase == 'benchmark':
        receipt.update(frozen_receipt_sha256=FROZEN_RECEIPT_SHA,
                       frozen_estimator_sha256=FROZEN_ESTIMATOR_SHA)
        payloads = {'benchmark_predictions.csv': predictions.to_csv(index=False).encode()}
    else:
        payloads = {'development_predictions.csv': predictions.to_csv(index=False).encode(),
                    'research_estimators.pkl': pickle.dumps(fitted, protocol=5)}
    receipt['artifacts'] = {name: {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
                            for name, body in payloads.items()}
    receipt_bytes = (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if len(receipt_bytes) > 1048576 or sum(map(len, payloads.values())) + len(receipt_bytes) > 8388608:
        raise ValueError('Development output exceeds 8 MiB cap')
    return {'receipt': receipt,
            'payloads': {name: base64.b64encode(body).decode() for name, body in payloads.items()}}


@app.local_entrypoint()
def main(action: str = 'preflight'):
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent / 'results/scientific_design_review/proxy-1.0.0'
    target = root / 'cohort-preflight.json'
    if action == 'preflight':
        if target.exists():
            raise FileExistsError('Preflight receipt already exists; no repeat read')
        result = preflight.remote()
        write_receipt(target, result, 1048576)
        print(json.dumps(result), flush=True)
        return
    if action not in {'development', 'collect-development', 'benchmark', 'collect-benchmark'}:
        raise ValueError('Unknown action')
    import base64
    import hashlib
    from src.utils.durable_review import submit_once
    phase = 'benchmark' if action.endswith('benchmark') else 'development'
    output = root / phase
    job = root / (phase + '-job.json')
    if output.exists():
        raise FileExistsError('Development outputs already exist')
    expected = json.loads(target.read_text(encoding='utf-8'))
    frozen_receipt, frozen_estimators = b'', b''
    if phase == 'benchmark':
        frozen_receipt = (root / 'development' / 'development-receipt.json').read_bytes()
        frozen_estimators = (root / 'development' / 'research_estimators.pkl').read_bytes()
        if (hashlib.sha256(frozen_receipt).hexdigest() != FROZEN_RECEIPT_SHA
                or hashlib.sha256(frozen_estimators).hexdigest() != FROZEN_ESTIMATOR_SHA):
            raise ValueError('Saved artifact changed')
    if action == phase:
        record = submit_once(job, lambda: preflight.spawn(phase, expected, frozen_receipt, frozen_estimators),
                             {'preflight_sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
        print(json.dumps(record), flush=True)
    else:
        record = json.loads(job.read_text(encoding='utf-8'))
    if record['preflight_sha256'] != hashlib.sha256(target.read_bytes()).hexdigest():
        raise ValueError('Preflight identity changed')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    artifacts = result['receipt']['artifacts']
    expected_artifacts = ({'benchmark_predictions.csv'} if phase == 'benchmark'
                          else {'development_predictions.csv', 'research_estimators.pkl'})
    if set(artifacts) != expected_artifacts or set(result['payloads']) != set(artifacts):
        raise ValueError('Unexpected output schema')
    decoded = {}
    for name, spec in artifacts.items():
        body = base64.b64decode(result['payloads'][name], validate=True)
        if len(body) != spec['bytes'] or hashlib.sha256(body).hexdigest() != spec['sha256']:
            raise ValueError('Output integrity failure')
        decoded[name] = body
    receipt_bytes = (json.dumps(result['receipt'], sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if len(receipt_bytes) > 1048576 or sum(map(len, decoded.values())) + len(receipt_bytes) > 8388608:
        raise ValueError('Output cap exceeded')
    output.mkdir(exist_ok=False)
    for name, body in decoded.items():
        with (output / name).open('xb') as stream:
            stream.write(body)
    write_receipt(output / (phase + '-receipt.json'), result['receipt'], 1048576)
    print(json.dumps(result['receipt']['report']), flush=True)
