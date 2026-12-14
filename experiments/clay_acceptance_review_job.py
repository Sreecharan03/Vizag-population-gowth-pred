"""Review saved A1 outputs on Modal only; no secrets, B2, weights or forwards."""
import hashlib
import json
import os
from pathlib import Path

import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0, '/root/vizag')

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT/'results/scientific_design_review/clay-acceptance-1.0.0'
PINS = {'receipt.json': 'd5d0500f9c783433d659e961c6a54c87e7d0ee4bfd5517fce4531eb283b8e9be',
        'patch_qc.json': '06ac42a06a0d900eddec6f3a5e9521375c60d2a038096dc44488efa3363ccfa1',
        'embeddings.npz': '10a0dad8cce57e734d20da8d91c027a5a96af23d8dd1d2b113e6e581b3dc7276'}
image = modal.Image.from_id('im-TGlOJac6DqrJQP0fIcLfBn')
for name, expected in PINS.items():
    if modal.is_local() and hashlib.sha256((OUTPUT/'acceptance-attempt-1'/name).read_bytes()).hexdigest() != expected:
        raise ValueError('Saved A1 artifact hash mismatch')
    image = image.add_local_file(str(OUTPUT/'acceptance-attempt-1'/name),
                                 remote_path='/opt/vizag-a1-output-review/'+name, copy=True)
app = modal.App('vizag-clay-a1-saved-output-review', image=image)


def verify():
    import io
    import zipfile
    import numpy as np
    from src.models.clay_acceptance_scope import build_scope, scope_sha256, MAX_BYTES, MAX_GETS, MAX_HEADS
    from src.models.clay_adapter import aggregate_dates
    bodies = {name: (Path('/opt/vizag-a1-output-review')/name).read_bytes() for name in PINS}
    for name, expected in PINS.items():
        if hashlib.sha256(bodies[name]).hexdigest() != expected:
            raise ValueError('Baked A1 artifact hash mismatch')
    if sum(map(len, bodies.values())) > 8*1024*1024:
        raise ValueError('Output exceeds approved combined cap')
    receipt, patches = json.loads(bodies['receipt.json']), json.loads(bodies['patch_qc.json'])
    if (receipt['status'] != 'a1_engineering_acceptance_passed_no_accuracy_claim'
            or receipt['profile'] != 'sankar132095' or receipt['environment'] != 'main'
            or receipt['image_id'] != 'im-TGlOJac6DqrJQP0fIcLfBn'
            or receipt['b2_writes'] != 0 or receipt['model_fits'] != 0
            or receipt['accuracy_improvement_established'] is not False
            or receipt['training_authorized'] is not False):
        raise ValueError('Receipt claim/scope mismatch')
    if (receipt['weight_bytes_received'] != 5158764629 or not receipt['weight_verified']
            or receipt['weight_sha256'] != '21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0'
            or not receipt['strict_encoder_load'] or receipt['checkpoint_inventory']['encoder_state_keys'] != 265
            or receipt['checkpoint_inventory']['unapproved_unused_keys']
            or receipt['checkpoint_inventory']['missing_reviewed_unused_keys']
            or len(receipt['checkpoint_inventory']['unused_keys']) != 410):
        raise ValueError('Checkpoint/strict inventory gate not evidenced')
    saved = {n: json.loads((Path('/opt/vizag-a1-scope')/(n+'.json')).read_bytes())
             for n in ('lock', 'plans', 'review', 'prior')}
    scope = build_scope(saved['lock'], saved['plans'], saved['review'], saved['prior'])
    if receipt['scope_sha256'] != scope_sha256(scope):
        raise ValueError('Output not bound to approved scope')
    sources = {s['key']: s for s in scope['sources']}
    observed, transfer_bytes = set(), 0
    for row in receipt['range_receipts']:
        spec = sources[row['key']]
        index = row['start']//262144
        identity = (row['key'], index)
        end = min((index+1)*262144, spec['bytes'])-1
        if (identity in observed or index not in spec['allowed_block_indices']
                or row['start'] != index*262144 or row['end'] != end
                or row['version_id'] != spec['version_id'] or row['http_status'] != 206
                or row['completed_bytes'] != end-row['start']+1 or row['reserved_bytes'] != row['completed_bytes']
                or row.get('sdk_retry_attempts') not in (None, 0) or len(row['sha256']) != 64):
            raise ValueError('Saved range accounting/identity invalid')
        observed.add(identity); transfer_bytes += row['completed_bytes']
    allowed = {(s['key'], i) for s in scope['sources'] for i in s['allowed_block_indices']}
    if (observed != allowed or transfer_bytes != MAX_BYTES or len(observed) != MAX_GETS
            or receipt['head_attempts'] != MAX_HEADS
            or {r['key'] for r in receipt['head_diagnostics']} != set(sources)
            or receipt['reserved_bytes'] != MAX_BYTES or receipt['completed_bytes'] != MAX_BYTES
            or receipt['range_get_attempts'] != MAX_GETS or receipt['transport_failed']
            or receipt['unexpected_request'] is not None or receipt['first_transport_error'] is not None):
        raise ValueError('Final transfer accounting inconsistent')
    if receipt['c2a_parity'] != dict(passed=True, exact_block_hashes=359, exact_decoded_window_hashes=24):
        raise ValueError('C2a parity receipt missing')
    for name, pin in receipt['artifacts'].items():
        if len(bodies[name]) != pin['bytes'] or hashlib.sha256(bodies[name]).hexdigest() != pin['sha256']:
            raise ValueError('Artifact binding mismatch')
    with zipfile.ZipFile(io.BytesIO(bodies['embeddings.npz'])) as archive:
        entries = archive.infolist()
        expected = {'date_vectors.npy', 'date_cell_indices.npy', 'date_scene_indices.npy', 'cell_vectors.npy', 'cell_indices.npy'}
        if (len(entries) != 5 or {m.filename for m in entries} != expected
                or sum(m.file_size for m in entries) > 2097152 or any(m.flag_bits & 1 for m in entries)):
            raise ValueError('Unbounded/unsafe numeric archive')
    with np.load(io.BytesIO(bodies['embeddings.npz']), allow_pickle=False) as archive:
        arrays = {n: archive[n] for n in archive.files}
    n, m = receipt['accepted_dates'], receipt['accepted_cell_years']
    schema = {'date_vectors': ((n, 2048), np.dtype('float32')),
        'cell_vectors': ((m, 2048), np.dtype('float32')),
        'date_cell_indices': ((n,), np.dtype('int16')), 'date_scene_indices': ((n,), np.dtype('int16')),
        'cell_indices': ((m,), np.dtype('int16'))}
    for name, array in arrays.items():
        if (array.shape, array.dtype) != schema[name] or not np.isfinite(array).all():
            raise ValueError('Numeric embedding allocation/schema invalid')
    pairs = [scope['sources'][i:i+2] for i in range(0, 16, 2)]
    cells, scenes = scope['cells'], [p[0]['scene_id'] for p in pairs]
    if receipt['cells'] != cells or receipt['scenes'] != scenes or len(patches) != 96:
        raise ValueError('Case/scene membership mismatch')
    by_identity = {}
    for row in patches:
        ci, di = row['cell_index'], row['date_index']
        identity = (ci, di)
        if (not 0 <= ci < 12 or not 0 <= di < 8 or identity in by_identity
                or row['grid_id'] != cells[ci] or row['scene_id'] != scenes[di]
                or row['acquired_at'] != pairs[di][0]['acquired_at']
                or row['reflectance_key'] != pairs[di][0]['key'] or row['scl_key'] != pairs[di][1]['key']
                or row['mask_parity'] != dict(equal=True, mismatched_pixels=0)):
            raise ValueError('Patch identity/mask parity invalid')
        expected_acceptance = all(row['qc'][r]['invalid_pixels']/row['qc'][r]['pixels'] <= .05 for r in ('core', 'context'))
        if (row['encoded'] != expected_acceptance or row['qc']['accepted'] != expected_acceptance
                or row['forward_invocations'] != (3 if row['encoded'] else 0)):
            raise ValueError('Patch acceptance/forward accounting invalid')
        if row['encoded'] and not (row['repeat_bitwise_equal'] and row['invalid_value_invariance']):
            raise ValueError('Encoded patch lacks determinism/invariance evidence')
        by_identity[identity] = row
    encoded = {(ci, di) for (ci, di), row in by_identity.items() if row['encoded']}
    indices = list(zip(arrays['date_cell_indices'].tolist(), arrays['date_scene_indices'].tolist()))
    if len(indices) != len(set(indices)) or set(indices) != encoded or len(encoded) != n:
        raise ValueError('Accepted-only date vector mapping invalid')
    for index, identity in enumerate(indices):
        if hashlib.sha256(arrays['date_vectors'][index].tobytes()).hexdigest() != by_identity[identity]['vector_sha256']:
            raise ValueError('Date vector bytes differ from patch QC')
    means, eligible = [], []
    for ci, grid in enumerate(cells):
        chosen = [i for i, identity in enumerate(indices) if identity[0] == ci]
        dates = [pairs[indices[i][1]][0]['acquired_at'] for i in chosen]
        mean, aggregation = aggregate_dates(arrays['date_vectors'][chosen], dates, 2020)
        expected_summary = dict(grid_id=grid, cell_index=ci, **aggregation)
        if receipt['cell_years'][ci] != expected_summary:
            raise ValueError('Cell-year aggregation/abstention metadata invalid')
        if mean is not None:
            means.append(mean); eligible.append(ci)
    if (eligible != arrays['cell_indices'].tolist() or not np.array_equal(np.asarray(means), arrays['cell_vectors'])
            or receipt['forward_invocations'] != 3*n or m+receipt['abstained_cell_years'] != 12):
        raise ValueError('Cell means or final accounting inconsistent')
    control = cells.index('EPSG32644_E1415_N3920')
    if control in eligible or any(ci == control for ci, di in indices):
        raise ValueError('Prespecified abstention control received a vector')
    return dict(status='passed', artifact_pins=PINS, combined_artifact_bytes=sum(map(len, bodies.values())),
        patch_records=96, accepted_dates=n, accepted_cell_years=m, abstained_cell_years=12-m,
        exact_recomputed_cell_means=m, mask_parity_records=96, forward_invocations=3*n,
        verified_b2_payload_bytes=transfer_bytes, verified_range_gets=len(observed), verified_heads=MAX_HEADS,
        checkpoint_bytes=5158764629, b2_requests=0, earthengine_requests=0, weights_downloaded=0,
        model_fits=0, new_encoder_forwards=0, labels_changed=False,
        predictive_improvement_established=False, physical_label_validity_established=False)


@app.function(cpu=2, memory=2048, timeout=300, retries=0)
def review():
    from src.models.clay_environment import deny_outbound_requests
    with deny_outbound_requests() as attempts:
        result = verify()
    if attempts:
        raise PermissionError('Output review attempted outbound request')
    return dict(result, outbound_attempts=len(attempts), image_id=image.object_id)


@app.local_entrypoint()
def main(action: str = 'review'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    target, job = OUTPUT/'output-review-attempt-1.json', OUTPUT/'output-review-attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Occupied review receipt; no rerun')
    if action == 'review':
        record = submit_once(job, lambda: review.spawn(), dict(profile='sankar132095', environment='main',
            runner_sha256=hashlib.sha256((ROOT/'clay_acceptance_review_job.py').read_bytes()).hexdigest()))
    elif action == 'collect':
        record = json.loads(job.read_bytes())
    else:
        raise ValueError('Only review/collect permitted')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target, {**record, **result}, 65536)
    print(json.dumps(result), flush=True)
