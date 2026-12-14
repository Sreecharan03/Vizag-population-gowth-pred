"""Offline, label-light context-geometry diagnostic. ZERO B2/EE requests, no fitting.

  MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run context_geometry_job.py

Inputs (all local, hash-pinned): buffered GVMC boundary, 6,371-cell feature export
(grid ids / aoi_fraction only) and the already-inspected 2020-2022 development
predictions (scorable/growth_label only; probabilities unused). The exposed
2022-2024 archive is NOT read. AOI-only acceptance is a lower bound on abstention.
"""
import hashlib
import json
import os
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
BASE_IMAGE = 'im-0HKeyu8VKFQxGQdRwkRQ2K'
OUT = 'results/scientific_design_review/forecast-review-2.0.0/'
INPUTS = {
    'boundary.geojson': ('results/scientific_design_review/clay-design-1.0.0/paired-dw-pixel-canary-attempt-1/boundary.geojson',
        'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49'),
    'features.csv': ('results/feature_csv_export_2026_12_07/assembled_cell_epoch_features.csv',
        'a9c5464a544285b40bf6043e76227f393129f68f62f41cd0c1fae66b652678bb'),
    'development.csv': ('results/scientific_design_review/proxy-1.0.0/development/development_predictions.csv',
        '57eb8655a5e7cf3ef644005becfc11e561422eb5ae2ed25b72ff6f9136677e1f')}
CHANGED = ('context_geometry_job.py','src/models/context_geometry.py','tests/unit/test_context_geometry.py')
TESTS = ('tests/unit/test_context_geometry.py',)
DRIVER = '''import resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-p','no:cacheprovider',*sys.argv[1:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''
image = modal.Image.from_id(BASE_IMAGE)
for name in CHANGED:
    image = image.add_local_file(name,remote_path='/root/vizag/'+name,copy=True)
app = modal.App('vizag-offline-context-geometry',image=image)


def digest(data): return hashlib.sha256(data).hexdigest()

SNAPSHOT = {n:digest((ROOT/n).read_bytes()) for n in CHANGED} if modal.is_local() else None


@app.function(cpu=2,memory=4096,timeout=600,retries=0)
def run(bodies:dict,pins:dict):
    import csv
    import io
    import re
    import sys
    import time
    import platform
    import numpy as np
    os.chdir('/root/vizag'); sys.path.insert(0,'/root/vizag'); started = time.monotonic()
    result = dict(status='failed',gate='hashes',python=platform.python_version(),b2_requests=0,
        secrets_attached=False,model_fits=0,exposed_archive_read=False,labels_changed=False)
    code = {n:digest(Path('/root/vizag/'+n).read_bytes()) for n in CHANGED}
    if code != pins['code'] or {n:digest(b) for n,b in bodies.items()} != {n:p for n,(_,p) in INPUTS.items()}:
        return result
    from src.utils.isolated_process import run_process
    process = run_process([sys.executable,'-c',DRIVER,*TESTS],cwd='/root/vizag',timeout_seconds=240)
    offline = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)',process['log_tail']) == ['0']
    summary = re.findall(r'(\d+ passed[^\n]*)',process['log_tail'])
    result.update(gate='tests',tests=dict(return_code=process['return_code'],outbound_attempts=0 if offline else None,
        summary=summary[-1] if summary else None,log_tail=process['log_tail'][-4000:]))
    if process['return_code'] != 0 or not offline: return result
    from affine import Affine
    from rasterio.features import geometry_mask
    from src.models.clay_environment import deny_outbound_requests
    from src.models.context_geometry import (boundary_geometries,aoi_raster,patch_aoi_stats,patch_window,
        band_edge_exclusion,cell_index,CONTEXT_PIXELS,REQUIRED_GAP_M)
    try:
        with deny_outbound_requests() as outbound:
            result['gate'] = 'inputs'
            geometries = boundary_geometries(json.loads(bodies['boundary.geojson']))
            aoi = {}
            for row in csv.DictReader(io.StringIO(bodies['features.csv'].decode('utf-8-sig'))):
                value = float(row['aoi_fraction'])
                if aoi.setdefault(row['grid_id'],value) != value: raise ValueError('aoi_fraction varies by epoch')
            grids = sorted(aoi)
            if len(grids) != 6371: raise ValueError('Expected 6,371 cells')
            result['gate'] = 'raster'
            mask,origin = aoi_raster(geometries,grids)
            stats = {g:patch_aoi_stats(mask,origin,g) for g in grids}
            checked = grids[::64]
            for g in checked:
                east,north = cell_index(g)
                own = geometry_mask(geometries,out_shape=(128,128),all_touched=False,invert=True,
                    transform=Affine(10,0,east*500-390,0,-10,(north+1)*500+390))
                rows,cols = patch_window(g,origin)
                if not np.array_equal(mask[rows,cols],own): raise ValueError('Shared raster slice differs')
            core_diff = np.array([abs((2500-stats[g]['core_outside'])/2500-aoi[g]) for g in grids])
            result['gate'] = 'summary'
            def tally(cells):
                cells = list(cells)
                return dict(cells=len(cells),core_ok=sum(stats[g]['core_ok'] for g in cells),
                    context_ok=sum(stats[g]['context_ok'] for g in cells),
                    both_ok=sum(stats[g]['core_ok'] and stats[g]['context_ok'] for g in cells))
            interior = [g for g in grids if aoi[g] == 1.0]
            development = {}
            for row in csv.DictReader(io.StringIO(bodies['development.csv'].decode('utf-8'))):
                if row['model'] != 'logistic': continue
                if row['grid_id'] in development: raise ValueError('Duplicate development row')
                if (row['start_epoch'],row['end_epoch']) != ('2020','2022'): raise ValueError('Not development period')
                development[row['grid_id']] = (row['scorable'] == 'True', row['growth_label'])
            positives = [g for g,(s,y) in development.items() if s and y == '1']
            negatives = [g for g,(s,y) in development.items() if s and y == '0']
            fractions = np.array([stats[g]['context_outside']/CONTEXT_PIXELS for g in grids])
            result.update(status='context_geometry_diagnostic_complete_no_decision',gate='complete',
                outbound_attempts=len(outbound),cells=len(grids),slice_equivalence_cells_checked=len(checked),
                core_fraction_vs_feature_aoi_fraction=dict(max_abs_diff=float(core_diff.max()),
                    cells_exactly_equal=int((core_diff == 0).sum())),
                aoi_only_acceptance=dict(all_cells=tally(grids),interior_aoi_fraction_1=tally(interior),
                    boundary_aoi_fraction_lt_1=tally(g for g in grids if aoi[g] < 1.0)),
                context_outside_fraction_quantiles={q:float(np.quantile(fractions,float(q)))
                    for q in ('0.5','0.75','0.9','0.95')},
                development_2020_2022=dict(issued_rows=len(development),scorable_positives=tally(positives),
                    scorable_negatives=tally(negatives)),
                band_edge_exclusion=band_edge_exclusion(grids),required_cell_edge_gap_m=REQUIRED_GAP_M,
                per_cell=dict(grid_id=grids,core_outside=[stats[g]['core_outside'] for g in grids],
                    context_outside=[stats[g]['context_outside'] for g in grids]),
                interpretation=('AOI-only lower bound on Clay patch abstention under the frozen 5% caps. '
                    'No imagery, clouds, source extent or labels beyond 2020-2022 development used. Not a decision.'))
    except Exception as exc:
        result.update(error_type=type(exc).__name__,error=str(exc)[:500])
    result['elapsed_seconds'] = time.monotonic()-started
    return result


@app.local_entrypoint()
def main(action:str='run'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    if (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095','main'):
        raise PermissionError('Run with MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main')
    target = ROOT/OUT/'context-geometry-attempt-1.json'; job = ROOT/OUT/'context-geometry-attempt-1-job.json'
    if target.exists(): raise FileExistsError('Existing receipt; no overwrite')
    if action == 'run':
        if {n:digest((ROOT/n).read_bytes()) for n in CHANGED} != SNAPSHOT: raise ValueError('Source changed; no submission')
        bodies = {n:(ROOT/p).read_bytes() for n,(p,_) in INPUTS.items()}
        if {n:digest(b) for n,b in bodies.items()} != {n:p for n,(_,p) in INPUTS.items()}: raise ValueError('Input pin mismatch')
        record = submit_once(job,lambda:run.spawn(bodies,dict(code=SNAPSHOT)),dict(base_image_id=BASE_IMAGE,
            image_id=image.object_id,code_hashes=SNAPSHOT,input_pins={n:p for n,(_,p) in INPUTS.items()},
            profile='sankar132095',environment='main',b2_requests_authorized=0,secrets_attached=False))
    elif action == 'collect': record = json.loads(job.read_bytes())
    else: raise ValueError('Offline diagnostic only')
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,dict(record,**result),2097152)
    print(json.dumps({k:result.get(k) for k in ('status','gate','error','tests','aoi_only_acceptance',
        'development_2020_2022','core_fraction_vs_feature_aoi_fraction')},indent=1,default=str)[:6000],flush=True)
    if result['status'] != 'context_geometry_diagnostic_complete_no_decision': raise RuntimeError('Stopped; evidence saved; no retry')
