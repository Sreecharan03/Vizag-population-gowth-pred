"""D1 saved-evidence review and D0 synthetic preparation, Modal only, no B2."""
import hashlib
import json
from pathlib import Path
import modal

if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')
    import src
    if Path(src.__file__).resolve() != Path('/root/vizag/src/__init__.py'):
        raise RuntimeError('Diagnosis must use baked current source')

ROOT = Path(__file__).resolve().parent
BASE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
REFS = {
    'plan.json': ('results/scientific_design_review/review-1.2.0/image-review-plan.json', 'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'),
    'preflight.json': ('results/scientific_design_review/review-1.4.0/individual-date-preflight.json', '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    'dates.json': ('results/scientific_design_review/review-1.4.1/patch-review-receipt.json', '9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1')}
FILES = ('src/labels/reconciliation.py', 'src/labels/observation_diagnosis.py',
    'src/labels/scientific_diagnosis.py', 'tests/unit/test_label_reconciliation.py',
    'tests/unit/test_observation_diagnosis.py', 'tests/unit/test_scientific_diagnosis.py')
image = (modal.Image.from_id(BASE).pip_install('pandas==2.3.3')
    .add_local_dir('src', remote_path='/root/vizag/src', copy=True)
    .add_local_dir('tests', remote_path='/root/vizag/tests', copy=True))
for name, (path, _) in REFS.items():
    image = image.add_local_file(path, remote_path='/opt/vizag-diagnosis/'+name, copy=True)
app = modal.App('vizag-saved-label-observation-diagnosis', image=image)


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def review():
    import os
    import platform
    import pytest
    from src.models.clay_environment import deny_outbound_requests
    from src.labels.observation_diagnosis import diagnose_observations
    os.chdir('/root/vizag')
    if platform.python_version_tuple()[:2] != ('3', '12'): raise ValueError('Python 3.12 required')
    with deny_outbound_requests() as attempts:
        code = pytest.main(['-q', *[name for name in FILES if name.startswith('tests/')],
                            'tests/unit/test_durable_review.py'])
        result = {'status': 'diagnosis_synthetic_tests_failed', 'pytest_exit_code': int(code)}
        if code == 0:
            values = {}
            for name, (_, expected) in REFS.items():
                body = (Path('/opt/vizag-diagnosis')/name).read_bytes()
                if hashlib.sha256(body).hexdigest() != expected:
                    raise ValueError('Saved observation reference hash mismatch')
                values[name] = json.loads(body)
            result = diagnose_observations(values['plan.json'], values['preflight.json'], values['dates.json'])
    result.update(python=platform.python_version(), outbound_attempts=len(attempts),
        code_hashes={name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES},
        d0_real_table_execution=False)
    if attempts: result['status'] = 'diagnosis_outbound_attempt_rejected'
    return result


@app.local_entrypoint()
def main(action: str = 'review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    evidence = ROOT/'results/scientific_design_review/clay-design-1.0.0'
    target, job = evidence/'label-observation-diagnosis-attempt-1.json', evidence/'label-observation-diagnosis-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing diagnosis; no rerun or overwrite')
    metadata = {'image_id': image.object_id, 'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'code_hashes': {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES},
        'references': {name: pin for name, (_, pin) in REFS.items()}}
    if action == 'review': record = submit_once(job, lambda: review.spawn(), metadata)
    elif action == 'collect': record = json.loads(job.read_text())
    else: raise ValueError('Unknown diagnosis action')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    if result['code_hashes'] != record['code_hashes']: raise ValueError('Diagnosis source hash mismatch')
    write_receipt(target, {**record, **result}, 1048576)
    print(json.dumps({key: value for key, value in result.items() if key not in ('cell_year_rows', 'code_hashes')}), flush=True)
    if result['status'] != 'd1_saved_observation_diagnosis_complete_not_label_validation':
        raise RuntimeError('Diagnosis stopped; evidence saved; no automatic retry')
