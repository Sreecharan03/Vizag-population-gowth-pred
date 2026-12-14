"""A1 environment step 2: pinned combined PyTorch + Rasterio image, offline tests.

  MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run clay_acceptance_env_job.py

Image = cached C1/C0 torch image im-3C6XhG1n2xPXj7jdBiWgU4 (torch 2.8.0+cu128,
pinned Clay source at /opt/clay-source) + exactly the 12 packages the decoder
image im-0HKeyu8VKFQxGQdRwkRQ2K adds for rasterio/boto3/shapely, at its recorded
versions (inventory receipt decoder-image-inventory-attempt-1.json), --no-deps so
no existing package can change. Earth Engine / pandas are deliberately absent.

Two calls, each with a durable job record and create-only receipt:
  1. CPU: hash check, version/pip gates, full synthetic regression (sockets denied).
  2. L4 (only if 1 passed): rasterio + torch in ONE process, synthetic GeoTIFF
     decode -> masks -> normalisation -> RANDOM-INIT Clay encoder -> pooling,
     bitwise repeat and masked-value invariance on CUDA.
No B2/EE, secrets, checkpoint download, real imagery, fitting or publication.
Synthetic results do NOT satisfy the real-image A1 gates G1-G7.
"""
import hashlib
import json
import os
from pathlib import Path
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095','main'):
    raise PermissionError('Explicit sankar132095/main profile required before image construction')

ROOT = Path(__file__).resolve().parent
BASE_IMAGE = 'im-3C6XhG1n2xPXj7jdBiWgU4'
OUT = ROOT/'results/scientific_design_review/clay-acceptance-1.0.0'
INVENTORY = (OUT/'decoder-image-inventory-attempt-1.json', 'im-0HKeyu8VKFQxGQdRwkRQ2K')
C1_RESOLUTION = ('results/scientific_design_review/clay-design-1.0.0/environment-resolution.json',
                 None)
ADDED = {'affine': '3.0.1', 'cligj': '0.7.2', 'pyparsing': '3.3.3', 'rasterio': '1.5.0',
         'shapely': '2.1.2', 'boto3': '1.43.0', 'botocore': '1.43.0', 's3transfer': '0.17.1',
         'jmespath': '1.1.0', 'python-dateutil': '2.9.0.post0', 'six': '1.17.0',
         'urllib3': '2.8.0'}
# Gated as unchanged vs C1. Modal-runtime overlays (certifi, attrs, idna, ...) are
# recorded in changed_vs_c1 but not gated.
SCIENTIFIC = ('numpy', 'torch', 'torchvision', 'timm', 'einops', 'pytest', 'triton',
              'nvidia-cublas-cu12', 'nvidia-cudnn-cu12', 'nvidia-cuda-runtime-cu12', 'pyyaml',
              'safetensors')
P = 'results/scientific_design_review/'
# Remote absolute path: (local path, required sha256 or None). The joint-support
# fixtures reproduce the exact baked inputs of the joint-support images (same
# remote paths, same pins as joint_support_plan/audit/resume jobs); attempt-1
# lacked them (52 fixture FileNotFoundErrors, receipt preserved).
EVIDENCE = {
    '/opt/vizag-a1/c1-reviewed-receipt.json': (P+'clay-design-1.0.0/checkpoint-attempt-2/checkpoint-receipt.json', None),
    '/opt/vizag-a1/completion-receipt.json': (P+'clay-design-1.0.0/joint-support-completion-attempt-1.json',
        '8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a'),
    '/opt/vizag-a1/sentinel_support_masks.npz': (P+'clay-design-1.0.0/joint-support-retry-attempt-1/sentinel_support_masks.npz',
        'da3e66a0c1fff4c10da4860fd37954f0df1fc7ed7c3fccfec0b934a417a4de31'),
    '/opt/vizag-joint/plan.json': (P+'review-1.2.0/image-review-plan.json',
        'ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe'),
    '/opt/vizag-joint/preflight.json': (P+'review-1.4.0/individual-date-preflight.json',
        '26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4'),
    '/opt/vizag-joint/prior.json': (P+'review-1.4.1/patch-review-receipt.json',
        '9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1'),
    '/opt/vizag-joint/preprocessing.yaml': ('configs/preprocessing.yaml',
        '9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423'),
    '/opt/vizag-joint-cache/boundary.geojson': (P+'clay-design-1.0.0/paired-dw-pixel-canary-attempt-1/boundary.geojson',
        'afe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49')}
FIXTURE_DIRS = {'/opt/vizag-joint-cache/canary': P+'clay-design-1.0.0/paired-dw-pixel-canary-attempt-2',
                '/opt/vizag-joint-cache/expansion': P+'clay-design-1.0.0/paired-dw-pixel-expansion-attempt-1',
                '/opt/vizag-joint-resume': P+'clay-design-1.0.0/joint-support-audit-attempt-2'}
for remote_dir, local_dir in FIXTURE_DIRS.items():
    for path in sorted((ROOT/local_dir).rglob('*')):
        if path.is_file():
            EVIDENCE[remote_dir+'/'+path.relative_to(ROOT/local_dir).as_posix()] = (
                path.relative_to(ROOT).as_posix(), None)
TESTS = ('tests/unit/test_clay_acceptance.py', 'tests/unit/test_clay_adapter.py',
         'tests/unit/test_clay_checkpoint.py', 'tests/unit/test_clay_checkpoint_torch.py',
         'tests/unit/test_clay_environment.py', 'tests/unit/test_clay_decoder_probe.py',
         'tests/unit/test_clay_decoder_process.py', 'tests/unit/test_isolated_process.py',
         'tests/unit/test_transport_diagnostics.py', 'tests/unit/test_preprocessing_scl_mask.py',
         'tests/unit/test_sentinel_joint_support.py', 'tests/unit/test_dw_pixel_diagnosis.py',
         'tests/unit/test_joint_support_completion.py', 'tests/unit/test_joint_support_executor.py',
         'tests/unit/test_joint_support_resume.py', 'tests/unit/test_joint_support_retry.py',
         'tests/unit/test_context_geometry.py')
IGNORE = ['**/__pycache__/**', '**/*.pyc']
DRIVER = '''import os,resource,sys,pytest
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import src
assert os.path.realpath(src.__file__)=='/root/vizag/src/__init__.py', src.__file__
from src.models.clay_environment import deny_outbound_requests
with deny_outbound_requests() as attempts:
    code=pytest.main(['-q','-rfEs','-p','no:cacheprovider','--junitxml='+sys.argv[1],*sys.argv[2:]])
print('OUTBOUND_ATTEMPTS='+str(len(attempts)),flush=True)
sys.exit(int(code) if not attempts else 90)
'''


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def code_files():
    names = ['clay_acceptance_env_job.py', 'pyproject.toml']
    for top in ('src', 'tests', 'configs'):
        names += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT/top).rglob('*'))
                  if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc']
    return names


image = (modal.Image.from_id(BASE_IMAGE)
    .pip_install(*[f'{n}=={v}' for n, v in ADDED.items()], extra_options='--no-deps')
    .env({'CUBLAS_WORKSPACE_CONFIG': ':4096:8', 'PROJ_NETWORK': 'OFF',
          'GDAL_HTTP_MAX_RETRY': '0', 'AWS_MAX_ATTEMPTS': '1',
          'CLAY_C1_REVIEWED_RECEIPT': '/opt/vizag-a1/c1-reviewed-receipt.json',
          'CLAY_A1_COMPLETION_RECEIPT': '/opt/vizag-a1/completion-receipt.json',
          'CLAY_A1_MASK_ARCHIVE': '/opt/vizag-a1/sentinel_support_masks.npz'}))
for remote, (local, _) in EVIDENCE.items():
    image = image.add_local_file(local, remote_path=remote, copy=True)
image = (image.add_local_file('clay_acceptance_env_job.py', '/root/vizag/clay_acceptance_env_job.py', copy=True)
    .add_local_file('pyproject.toml', '/root/vizag/pyproject.toml', copy=True)
    .add_local_dir('configs', '/root/vizag/configs', copy=True, ignore=IGNORE)
    .add_local_dir('src', '/root/vizag/src', copy=True, ignore=IGNORE)
    .add_local_dir('tests', '/root/vizag/tests', copy=True, ignore=IGNORE))
app = modal.App('vizag-clay-a1-combined-environment', image=image)

SNAPSHOT = ({n: digest(ROOT/n) for n in code_files()} if modal.is_local() else None)
EVIDENCE_PINS = ({r: digest(ROOT/l) for r, (l, _) in EVIDENCE.items()} if modal.is_local() else None)


def remote_identity(pins, evidence):
    import platform
    import sys
    os.chdir('/root/vizag'); sys.path.insert(0, '/root/vizag')
    remote = {n: digest('/root/vizag/'+n) if Path('/root/vizag/'+n).is_file() else None for n in pins}
    remote_evidence = {r: digest(r) if Path(r).is_file() else None for r in evidence}
    mismatched = sorted([n for n in pins if remote[n] != pins[n]]
                        + [r for r in evidence if remote_evidence[r] != evidence[r]])
    return dict(python=platform.python_version(), code_files=len(pins),
                mismatched_files=mismatched,
                identity_ok=not mismatched and platform.python_version_tuple()[:2] == ('3', '12'))


@app.function(cpu=2, memory=8192, timeout=900, retries=0)
def cpu_tests(pins: dict, evidence: dict, c1_versions: dict):
    import importlib.metadata as metadata
    import re
    import subprocess
    import sys
    result = dict(status='failed', gate='identity', b2_requests=0, earthengine_requests=0,
                  secrets_attached=False, weights_downloaded=0, model_fits=0,
                  real_imagery_read=False, a1_gates_satisfied=False)
    result.update(remote_identity(pins, evidence))
    if not result['identity_ok']:
        return result
    result['gate'] = 'versions'
    def version(name):
        try: return metadata.version(name)
        except metadata.PackageNotFoundError: return None
    names = sorted(set(c1_versions) | set(ADDED))
    installed = {n: version(n) for n in names}
    result['added_versions'] = {n: installed[n] for n in ADDED}
    result['scientific_versions'] = {n: installed.get(n) for n in SCIENTIFIC}
    result['changed_vs_c1'] = {n: [c1_versions[n], installed[n]] for n in c1_versions
                               if installed[n] != c1_versions[n]}
    added_ok = all(installed[n] == v for n, v in ADDED.items())
    scientific_ok = all(n not in result['changed_vs_c1'] for n in SCIENTIFIC)
    check = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True,
                           text=True, timeout=120)
    lines = [l for l in check.stdout.splitlines() if l.strip()]
    watched = tuple(ADDED) + SCIENTIFIC
    result['pip_check'] = dict(return_code=check.returncode, lines=lines[:50])
    pip_ok = not any(re.match(r'^(%s)\b' % '|'.join(map(re.escape, watched)), l.lower())
                     for l in lines)
    from src.models.clay_environment import DIRECT_PINS
    direct_ok = all((installed.get(n) or '').split('+')[0] == v for n, v in DIRECT_PINS.items())
    result.update(added_ok=added_ok, scientific_unchanged=scientific_ok, pip_check_ok=pip_ok,
                  direct_pins_ok=direct_ok)
    if not (added_ok and scientific_ok and pip_ok and direct_ok):
        return result
    result['gate'] = 'tests'
    from src.utils.isolated_process import run_process
    import tempfile
    import xml.etree.ElementTree as ET
    test_records=[]
    with tempfile.TemporaryDirectory(prefix='vizag-a1-tests-') as directory:
        junit=Path(directory)/'results.xml'
        process = run_process([sys.executable, '-c', DRIVER, str(junit), *TESTS], cwd='/root/vizag',
                              timeout_seconds=780, log_limit=65536)
        if junit.is_file() and junit.stat().st_size <= 2097152:
            for case in ET.parse(junit).iter('testcase'):
                outcome=next((tag for tag in ('failure','error','skipped') if case.find(tag) is not None),'passed')
                test_records.append(dict(test=case.get('classname','')+'::'+case.get('name',''),outcome=outcome))
    result['individual_test_results']=test_records
    a1_records=[r for r in test_records if r['test'].split('::')[0].endswith('test_clay_acceptance')]
    result['a1_test_counts']={kind:sum(r['outcome']==kind for r in a1_records)
                              for kind in ('passed','failure','error','skipped')}
    offline = re.findall(r'OUTBOUND_ATTEMPTS=(\d+)', process['log_tail']) == ['0']
    # Whole final pytest line, e.g. '52 failed, 178 passed, 9 warnings in 20.27s'
    # (attempt-1 parsed only the 'passed' fragment; the exit-code gate still held).
    summary = re.findall(r'^=*\s*((?:\d+ [a-z]+(?:, )?)+ in [\d.]+s)', process['log_tail'], re.M)
    summary = summary[-1] if summary else None
    junit_ok=bool(test_records) and bool(a1_records) and all(r['outcome']=='passed' for r in test_records)
    no_skips = (summary is not None and not re.search(r'skipped|xfail|failed|error', summary) and junit_ok)
    result['failed_tests'] = re.findall(r'^(?:FAILED|ERROR) (\S+)', process['log_tail'], re.M)[:100]
    result.update(status='passed' if process['return_code'] == 0 and offline and no_skips else 'failed',
                  pytest_exit_code=process['return_code'], timed_out=process['timed_out'],
                  outbound_attempts=0 if offline else None, summary=summary, no_skips=no_skips,
                  test_files=list(TESTS), log_tail=process['log_tail'], junit_all_passed=junit_ok)
    return result


def geotiff_patches(MemoryFile, Window, from_origin, epoch=2020):
    """Synthetic 232x232 scenes aligned so cell E1413_N3907's window is (50, 50)."""
    import numpy as np
    from src.models.clay_adapter import MEAN, STD, patch_window
    transform = from_origin(705590, 1954910, 10, 10)
    dates = ['2020-01-08T05:00:00Z', '2020-01-28T05:00:00Z', '2020-02-17T05:00:00Z',
             '2020-03-08T05:00:00Z', '2020-03-28T05:00:00Z']
    patches, decode_exact, window = [], True, None
    for i, acquired in enumerate(dates):
        rng = np.random.default_rng(100+i)
        cube = ((MEAN + rng.normal(0, .5, (232, 232, 6))*STD)/10000.).transpose(2, 0, 1).astype('float32')
        scl = np.full((1, 232, 232), 4, 'uint8')
        if i == 2:
            scl[0, 95:120, 95:140] = 9          # date rejected by core cloud
        if i == 3:
            scl[0, 160:170, 60:70] = 8          # context cloud only, accepted
            cube[:, 175, 175] = -9999.
        arrays = {}
        for name, data, dtype, nodata in (('reflectance', cube, 'float32', -9999.),
                                          ('scl', scl, 'uint8', 0)):
            with MemoryFile() as memory:
                with memory.open(driver='GTiff', width=232, height=232, count=len(data),
                                 dtype=dtype, crs='EPSG:32644', transform=transform,
                                 nodata=nodata, tiled=True, blockxsize=128, blockysize=128) as dst:
                    dst.write(data)
                with memory.open() as src:
                    window = patch_window('EPSG32644_E1413_N3907', tuple(src.transform)[:6])
                    read = src.read(window=Window(window['col_off'], window['row_off'],
                                                  window['width'], window['height']))
            expected = data[:, window['row_off']:window['row_off']+132,
                            window['col_off']:window['col_off']+132]
            decode_exact &= bool(np.array_equal(read, expected))
            arrays[name] = read
        patches.append(dict(acquired_at=acquired, reflectance=arrays['reflectance'],
                            scl=arrays['scl'][0], aoi=np.ones((132, 132), bool),
                            extent=np.ones((132, 132), bool)))
    return patches, decode_exact, window


@app.function(gpu='L4', cpu=2, memory=16384, timeout=600, retries=0)
def gpu_compat(pins: dict, evidence: dict):
    import time
    started = time.monotonic()
    result = dict(status='failed', gate='identity', b2_requests=0, earthengine_requests=0,
                  secrets_attached=False, weights_downloaded=0, pretrained_weights_loaded=False,
                  model_fits=0, real_imagery_read=False, a1_gates_satisfied=False,
                  encoder_initialisation='random (torch.manual_seed(0)); interface test only')
    result.update(remote_identity(pins, evidence))
    if not result['identity_ok']:
        return result
    try:
        # GDAL/PROJ shared libraries load BEFORE torch/CUDA in the same process.
        import rasterio
        from rasterio.io import MemoryFile
        from rasterio.windows import Window
        from rasterio.transform import from_origin
        import boto3, botocore, shapely
        import numpy as np
        from src.models.clay_environment import deny_outbound_requests
        from src.models.clay_checkpoint import driver_version
        from src.models.clay_acceptance import (configure_determinism, embed_dates, encode,
                                                footprints, masked_value_invariance)
        from src.models.clay_adapter import BANDS, prepare_patch
        from src.utils.io import load_config
        mask = load_config('preprocessing')['mask']
        result.update(rasterio=rasterio.__version__, gdal=rasterio.__gdal_version__,
                      boto3=boto3.__version__, botocore=botocore.__version__,
                      shapely=shapely.__version__)
        with deny_outbound_requests() as attempts:
            import torch
            from claymodel.model import Encoder
            result['gate'] = 'cuda_device'
            if not torch.cuda.is_available() or 'L4' not in torch.cuda.get_device_name(0):
                raise RuntimeError('L4 CUDA device unavailable')
            result.update(torch=torch.__version__, cuda_build=torch.version.cuda,
                          cudnn=torch.backends.cudnn.version(), gpu=torch.cuda.get_device_name(0),
                          cuda_driver=driver_version())
            result['determinism'] = configure_determinism(torch, 'cuda')
            result['gate'] = 'synthetic_geotiff_decode'
            patches, exact, window = geotiff_patches(MemoryFile, Window, from_origin)
            result.update(decode_bit_exact=exact, footprints=footprints(window))
            if not exact:
                raise ValueError('Windowed GeoTIFF decode is not bit-exact')
            result['gate'] = 'random_init_encoder'
            torch.manual_seed(0)
            encoder = Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024, depth=24,
                              heads=16, dim_head=64, mlp_ratio=4).eval().requires_grad_(False).cuda()
            result['gate'] = 'embed_dates_twice'
            runs = [embed_dates(encoder, patches, 2020, torch, 'cuda', mask, BANDS) for _ in range(2)]
            result['per_date'] = [dict(acquired_at=r['acquired_at'], accepted=r['qc']['accepted'],
                core_invalid=r['qc']['core']['invalid_pixels'],
                context_invalid=r['qc']['context']['invalid_pixels'],
                pooled_valid_pixels=r.get('pooled_valid_pixels'), vector_sha256=r.get('vector_sha256'))
                for r in runs[0]['per_date']]
            result['aggregation'] = runs[0]['aggregation']
            vectors_ok = (np.array_equal(runs[0]['vectors'], runs[1]['vectors'])
                          and runs[0]['cell_vector'] is not None
                          and np.array_equal(runs[0]['cell_vector'], runs[1]['cell_vector']))
            result.update(repeat_bitwise_identical=bool(vectors_ok),
                          cell_vector_shape=list(runs[0]['cell_vector'].shape),
                          cell_vector_finite=bool(np.isfinite(runs[0]['cell_vector']).all()),
                          cell_vector_sha256=hashlib.sha256(runs[0]['cell_vector'].tobytes()).hexdigest())
            result['gate'] = 'masked_value_invariance'
            result['masked_value_invariance'] = masked_value_invariance(
                encoder, patches[3], torch, 'cuda', mask, BANDS)
            result['gate'] = 'batch_vs_single_descriptive'
            tensors = np.stack([prepare_patch(p['reflectance'], p['scl'], p['aoi'], p['extent'],
                                              bands=BANDS, mask_config=mask)[0] for p in patches[:2]])
            batch = encode(encoder, tensors, torch, 'cuda')
            single = np.concatenate([encode(encoder, t[None], torch, 'cuda') for t in tensors])
            result['batch_vs_single_max_abs_difference'] = float(np.abs(batch-single).max())
            result['gradients_absent'] = not any(p.requires_grad or p.grad is not None
                                                 for p in encoder.parameters())
            result['outbound_attempts'] = len(attempts)
        accepted = [r['accepted'] for r in result['per_date']]
        passed = (vectors_ok and result['cell_vector_finite'] and result['gradients_absent']
                  and result['masked_value_invariance']['passed'] and not result['outbound_attempts']
                  and accepted == [True, True, False, True, True]
                  and result['cell_vector_shape'] == [2048])
        result.update(status='passed' if passed else 'failed', gate='completed' if passed else result['gate'])
    except Exception as exc:
        result.update(status='failed', error_type=type(exc).__name__, error=str(exc)[:2000])
    result['elapsed_seconds'] = time.monotonic()-started
    return result


@app.local_entrypoint()
def main(action: str = 'run'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    if (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
        raise PermissionError('Run with MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main')
    inventory = json.loads(INVENTORY[0].read_bytes())
    if inventory['source_image_id'] != INVENTORY[1] or inventory['outbound_attempts'] != 0:
        raise ValueError('Inventory receipt identity mismatch')
    if any(inventory['distributions'].get(n) != [v] for n, v in ADDED.items()):
        raise ValueError('ADDED pins differ from the decoder-image inventory')
    for remote, (local, expected) in EVIDENCE.items():
        if expected and EVIDENCE_PINS[remote] != expected:
            raise ValueError('Pinned evidence hash mismatch: '+remote)
    c1 = json.loads((ROOT/C1_RESOLUTION[0]).read_bytes())['selected_versions']
    if {n: digest(ROOT/n) for n in SNAPSHOT} != SNAPSHOT:
        raise ValueError('Source changed during image construction; no submission')
    metadata = dict(base_image_id=BASE_IMAGE, image_id=image.object_id, added_packages=ADDED,
                    inventory_receipt_sha256=digest(INVENTORY[0]), code_hashes=SNAPSHOT,
                    evidence_hashes=EVIDENCE_PINS, profile='sankar132095', environment='main',
                    b2_requests_authorized=0, weights_authorized=0, secrets_attached=False)
    stages = (('environment-tests-attempt-2', lambda: cpu_tests.spawn(SNAPSHOT, EVIDENCE_PINS, c1)),
              ('gpu-compat-attempt-2', lambda: gpu_compat.spawn(SNAPSHOT, EVIDENCE_PINS)))
    for name, spawn in stages:
        target, job = OUT/(name+'.json'), OUT/(name+'-job.json')
        if target.exists():
            prior = json.loads(target.read_bytes())
            if prior['status'] != 'passed':
                raise RuntimeError(name+' already failed; no retry')
            if prior['code_hashes'] != SNAPSHOT or prior['image_id'] != image.object_id:
                raise PermissionError('Prior stage does not authorize changed source/image')
            continue
        if action == 'run' and not job.exists():
            record = submit_once(job, spawn, dict(metadata, stage=name))
            print(json.dumps({k: record[k] for k in ('stage', 'image_id', 'function_call_id')}), flush=True)
        else:
            record = json.loads(job.read_bytes())
        result = modal.FunctionCall.from_id(record['function_call_id']).get()
        write_receipt(target, dict(record, **result), 1048576)
        keys = ('status', 'gate', 'summary', 'a1_test_counts', 'mismatched_files', 'changed_vs_c1', 'pip_check',
                'repeat_bitwise_identical', 'masked_value_invariance', 'error', 'elapsed_seconds')
        print(json.dumps({k: result.get(k) for k in keys}, indent=1), flush=True)
        if result['status'] != 'passed':
            raise RuntimeError(name+' failed; receipt saved; no automatic retry')
