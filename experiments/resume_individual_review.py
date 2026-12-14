"""Detached Modal submission / collection; local work is control-plane only."""
import argparse
import hashlib
import json
from pathlib import Path

import modal

from src.utils.io import load_config
from src.utils.durable_review import submit_once
from src.utils.review_receipt import write_panel_bundle, write_receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start', 'collect'])
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    config = load_config('sentinel_individual_panels')
    target = (root / config['output_directory']).resolve()
    job = root / 'results/scientific_design_review/review-1.4.0/attempt-2-job.json'
    if not target.is_relative_to(root) or target.exists():
        raise FileExistsError('Unsafe/existing output directory; inspect before continuing')
    raw = (root / config['preflight']).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != config['preflight_sha256']:
        raise ValueError('Frozen preflight hash mismatch')
    if args.action == 'start':
        if not config['execution_approved']:
            raise ValueError('Execution not approved')
        if job.exists() or job.with_suffix('.reserved.json').exists():
            raise FileExistsError('Attempt already reserved; never automatically resubmit')
        from modal_app import app, render_individual_sentinel_dates
        with modal.enable_output(), app.run(detach=True, environment_name='main'):
            record = submit_once(job,
                lambda: render_individual_sentinel_dates.spawn(json.loads(raw)),
                {'preflight_sha256': digest, 'output_directory': config['output_directory'],
                 'prior_cancelled_call': 'fc-01M96G63S7G93M87TEXYGJ5E5S',
                 'maximum_source_bytes': config['maximum_source_bytes'],
                 'maximum_requests': config['maximum_requests'],
                 'b2_writes': 0, 'model_fits': 0})
            print(json.dumps(record), flush=True)
        return
    record = json.loads(job.read_text(encoding='utf-8'))
    if record['preflight_sha256'] != digest or record['output_directory'] != config['output_directory']:
        raise ValueError('Job identity mismatch')
    try:
        result = modal.FunctionCall.from_id(record['function_call_id']).get(timeout=0)
    except TimeoutError:
        print('PENDING: no new job submitted; collect this same job later.', flush=True)
        return
    if 'failure' in result:
        write_receipt(target / 'failure-receipt.json', result['failure'], config['maximum_receipt_bytes'])
        raise RuntimeError('Remote review failed; failure receipt saved. No automatic retry.')
    write_panel_bundle(target, result, config)
    print(json.dumps({k: result['receipt'][k] for k in
                     ('status', 'source_bytes_read', 'range_requests', 'output_image_bytes')}), flush=True)


if __name__ == '__main__':
    main()
