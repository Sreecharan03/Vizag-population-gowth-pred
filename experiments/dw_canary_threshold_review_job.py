"""Offline Modal review of saved canary fractions; no data reads, fits or tuning."""
import hashlib
import json
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
PARENT = 'results/scientific_design_review/clay-design-1.0.0/'
RECEIPT = PARENT+'paired-dw-pixel-canary-attempt-2/receipt.json'
PIN = '7323b342039a066fa6e7d8104eeac93d2acb05e2f05d5b1a057305584592baa8'
image = modal.Image.from_id('im-pH637AcWsuggc7TlkdW70c')
app = modal.App('vizag-canary-fixed-threshold-review', image=image)


@app.function(cpu=2, memory=4096, timeout=300, retries=0)
def review(body: bytes):
    import math
    import platform
    import sys
    import unittest
    from fractions import Fraction
    sys.path.insert(0, '/root/vizag')
    from src.models.clay_environment import deny_outbound_requests
    if platform.python_version_tuple()[:2] != ('3','12'):
        raise ValueError('Python3.12 required')
    with deny_outbound_requests() as outbound:
        if hashlib.sha256(body).hexdigest() != PIN: raise ValueError('Saved canary receipt hash mismatch')
        saved = json.loads(body)
        if (saved['status'] != 'paired_dw_pixel_canary_complete_scientific_gates_open'
                or saved['metadata_stable_across_canary'] is not True
                or saved['summary']['common_all_epochs_pixels'] != 2500):
            raise ValueError('Incomplete or unsupported canary')
        def growth(a, b, denominator):
            if (type(a) is not int or type(b) is not int or type(denominator) is not int
                    or denominator <= 0 or not 0 <= a <= denominator or not 0 <= b <= denominator):
                raise ValueError('Invalid built counts/denominator')
            # Exact integer implementation of delta >=0.10, no float boundary tuning.
            return (b-a)*10 >= denominator
        class Checks(unittest.TestCase):
            def test_exact_threshold(self): self.assertTrue(growth(100,350,2500))
            def test_below_threshold(self): self.assertFalse(growth(100,349,2500))
            def test_above_threshold(self): self.assertTrue(growth(100,351,2500))
            def test_decline(self): self.assertFalse(growth(500,100,2500))
            def test_invalid(self):
                with self.assertRaises(ValueError): growth(0,1,0)
        tested = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
        if not tested.wasSuccessful(): raise ValueError('Threshold arithmetic tests failed')
        rows = [r for r in saved['summary']['rows'] if r['support'] == 'paired_all_epochs']
        if len(rows) != 3 or [r['epoch'] for r in rows] != [2020,2022,2024]:
            raise ValueError('Stable support rows missing or duplicated')
        counts = {}
        for row in rows:
            if row['valid_pixels'] != 2500: raise ValueError('Temporal denominator changed')
            counts[row['epoch']] = {}
            for subset in ('full','selected'):
                fraction = row[subset+'_built_fraction']
                if type(fraction) not in (float,int) or not math.isfinite(fraction):
                    raise ValueError('Missing fraction')
                count = round(fraction*2500)
                if abs(count-fraction*2500) > 1e-9: raise ValueError('Fraction does not imply integer pixel count')
                counts[row['epoch']][subset] = count
        transitions = []
        for a,b in ((2020,2022),(2022,2024)):
            row = dict(start_epoch=a,end_epoch=b,common_valid_pixels=2500)
            for subset in ('full','selected'):
                delta = Fraction(counts[b][subset]-counts[a][subset],2500)
                row[subset+'_fraction_change'] = float(delta)
                row[subset+'_growth_at_10pp'] = growth(counts[a][subset],counts[b][subset],2500)
            row['proxy_growth_status_differs'] = row['full_growth_at_10pp'] != row['selected_growth_at_10pp']
            transitions.append(row)
    return dict(status='offline_fixed_threshold_review_complete',python=platform.python_version(),
        tests_run=tested.testsRun, test_failures=len(tested.failures)+len(tested.errors),
        outbound_attempts=len(outbound),receipt_sha256=PIN, built_counts=counts,transitions=transitions,
        threshold_fraction=.10, threshold_was_tuned=False,
        independent_truth_validated=False,label_dip_cause_established=False,
        production_labels_changed=False,model_fits=0,b2_reads=0,pixels_requested=0)


@app.local_entrypoint()
def main(action: str='review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    parent = ROOT/PARENT
    target = parent/'paired-dw-canary-threshold-review-attempt-1.json'
    job = parent/'paired-dw-canary-threshold-review-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing review output; no overwrite')
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if action == 'review':
        body = (ROOT/RECEIPT).read_bytes()
        if hashlib.sha256(body).hexdigest() != PIN: raise ValueError('Saved receipt hash mismatch')
        record = submit_once(job, lambda: review.spawn(body), dict(image_id=image.object_id,runner_sha256=code_hash))
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline actions only')
    print(json.dumps(record),flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),65536)
    print(json.dumps(result),flush=True)
