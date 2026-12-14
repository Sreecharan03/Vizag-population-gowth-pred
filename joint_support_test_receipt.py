"""Read-only control-plane collection of the blocked test snapshot evidence."""
import json
from pathlib import Path
import modal
from src.utils.review_receipt import write_receipt

root = Path('results/scientific_design_review/clay-design-1.0.0')
job = json.loads((root/'joint-support-retry-tests-attempt-1-job.json').read_bytes())
result = modal.FunctionCall.from_id(job['function_call_id']).get()
differences = {k:dict(submitted=v,remote=result['code_hashes'].get(k))
    for k,v in job['code_hashes'].items() if result['code_hashes'].get(k) != v}
receipt = dict(job=job,result=result,gate='blocked_source_hash_mismatch',hash_differences=differences,
    b2_execution_authorized=False)
write_receipt(root/'joint-support-retry-tests-attempt-1-mismatch.json',receipt,1048576)
print(json.dumps(dict(test_status=result['status'],hash_differences=differences),indent=2))
