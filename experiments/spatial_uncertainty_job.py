"""Modal-only analysis of pinned saved predictions; no secrets or B2 access."""
import hashlib
import json
from pathlib import Path
import modal

if modal.is_local():
    from modal_app import image
else:
    image = None
app = modal.App('vizag-spatial-uncertainty', image=image)
PREDICTION_SHA = '9aa33326d351e57ef6c241b9fa4a2b32ffb1ab2b917313e6aa4951dc8b53136e'
RECEIPT_SHA = 'be7a5dbe9b845b4c932a30448d75151d6576c752051afa08a0ac12e11c070260'


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def run(prediction_bytes: bytes, receipt_bytes: bytes):
    import io
    import base64
    import pandas as pd
    from threadpoolctl import threadpool_limits
    from src.models.spatial_uncertainty import analyze
    if (hashlib.sha256(prediction_bytes).hexdigest() != PREDICTION_SHA
            or hashlib.sha256(receipt_bytes).hexdigest() != RECEIPT_SHA):
        raise ValueError('Pinned input hash mismatch')
    prior = json.loads(receipt_bytes)
    predictions = pd.read_csv(io.BytesIO(prediction_bytes))
    if len(predictions) != 9026:
        raise ValueError('Prediction row count changed')
    with threadpool_limits(limits=2):
        report, blocks = analyze(predictions)
    # Independently reproduce the previously recorded point estimates.
    for name in ('logistic', 'hist_gradient_boosting'):
        for metric, original in [('average_precision', 'average_precision'),
                                 ('recall', 'recall'), ('precision', 'precision'),
                                 ('brier', 'brier_score')]:
            actual = report['scales'][0]['summary'][name][metric]['estimate']
            if abs(actual-prior['report']['candidates'][name]['frozen_development_threshold'][original]) > 1e-12:
                raise ValueError('Benchmark metric reproduction failed')
    body = blocks.to_csv(index=False).encode()
    report.update(status='spatial_uncertainty_complete', b2_reads=0, b2_writes=0,
                  prediction_sha256=PREDICTION_SHA, benchmark_receipt_sha256=RECEIPT_SHA,
                  block_csv_sha256=hashlib.sha256(body).hexdigest(), block_csv_bytes=len(body),
                  implementation_sha256=hashlib.sha256(
                      Path('/root/vizag/src/models/spatial_uncertainty.py').read_bytes()).hexdigest())
    return {'receipt': report, 'block_csv': base64.b64encode(body).decode()}


@app.local_entrypoint()
def main(action: str = 'run'):
    import base64
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    root = Path(__file__).resolve().parent / 'results/scientific_design_review/proxy-1.0.0'
    output = root / 'spatial-uncertainty'
    job = root / 'spatial-uncertainty-job.json'
    if output.exists():
        raise FileExistsError('Existing output; refusing overwrite or repeat')
    if action == 'run':
        predictions = (root / 'benchmark' / 'benchmark_predictions.csv').read_bytes()
        receipt = (root / 'benchmark' / 'benchmark-receipt.json').read_bytes()
        if hashlib.sha256(predictions).hexdigest() != PREDICTION_SHA or hashlib.sha256(receipt).hexdigest() != RECEIPT_SHA:
            raise ValueError('Input changed')
        record = submit_once(job, lambda: run.spawn(predictions, receipt),
                             {'prediction_sha256': PREDICTION_SHA})
        print(json.dumps(record), flush=True)
    elif action == 'collect':
        record = json.loads(job.read_text())
    else:
        raise ValueError('Unknown action')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    report = result['receipt']
    body = base64.b64decode(result['block_csv'], validate=True)
    if len(body) != report['block_csv_bytes'] or hashlib.sha256(body).hexdigest() != report['block_csv_sha256']:
        raise ValueError('Output hash mismatch')
    if len(body) + len(json.dumps(report, indent=2).encode()) > 1048576:
        raise ValueError('Output exceeds 1 MiB cap')
    output.mkdir(exist_ok=False)
    with (output / 'block-errors.csv').open('xb') as stream:
        stream.write(body)
    write_receipt(output / 'receipt.json', report, 524288)
    print(json.dumps(report), flush=True)
