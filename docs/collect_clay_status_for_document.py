"""Read an already-submitted Modal result; never spawn/build/train/read B2."""
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DIRECTORY=ROOT/'results/scientific_design_review/clay-screen-1.0.0'

def main():
    import modal
    if (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
        raise PermissionError('Explicit sankar132095/main required')
    job=json.loads((DIRECTORY/'embeddings-attempt-1-job.json').read_bytes())
    if (job['profile'],job['environment'])!=('sankar132095','main'):raise ValueError('Profile mismatch')
    target=DIRECTORY/'embeddings-attempt-1'
    if target.exists():
        result=json.loads((target/'receipt.json').read_bytes())
    else:
        try:
            outputs=modal.FunctionCall.from_id(job['function_call_id']).get(timeout=0)
        except Exception as exc:
            print(json.dumps(dict(status='saved_result_unavailable',error_type=type(exc).__name__,
                error_message_sha256=hashlib.sha256(str(exc).encode()).hexdigest(),
                function_call_id=job['function_call_id'],new_jobs=0)))
            return
        if not isinstance(outputs,dict) or sum(map(len,outputs.values()))>268435456:
            raise ValueError('Unexpected result bundle')
        result=json.loads(outputs['receipt.json'])
        for name,spec in result.get('artifacts',{}).items():
            body=outputs[name]
            if len(body)!=spec['bytes'] or hashlib.sha256(body).hexdigest()!=spec['sha256']:
                raise ValueError('Saved result integrity mismatch')
        for name in outputs:
            if Path(name).name!=name:raise ValueError('Unsafe output filename')
        target.mkdir(exist_ok=False)
        for name,body in outputs.items():
            with (target/name).open('xb') as stream:stream.write(body)
    print(json.dumps({k:result[k] for k in ('status','stage','error_type','frames','reports',
        'golden_max_absolute_difference','model_fits','b2_writes') if k in result},indent=2))
    print('NO_NEW_JOBS_NO_B2_READS_NO_MODEL_FITS')

if __name__=='__main__':main()
