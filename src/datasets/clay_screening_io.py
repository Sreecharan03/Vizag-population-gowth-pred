"""Pinned, bounded source acquisition for the delegated Clay screening run.

Completed A1/2018 proposal scopes are not modified. This is a new explicit
2018+2020 experiment scope, with every full compressed raster hashed once.
"""
import hashlib
import io
import json
import math
from pathlib import Path
import threading

from src.datasets.clay_decoder_probe import DecoderStore, BLOCK_BYTES
from src.datasets.transport_diagnostics import attempt_diagnostics, assert_no_sdk_retry, utc_now
from src.models.clay_adapter import BANDS


def specs_from_audit(audit):
    sources, composites = [], []
    for row in audit['audit']['checked_identities']:
        key = row['key']
        if '/scene_stacks/contract-3.3.2/' in key:
            epoch = int(key.split('/contract-3.3.2/')[1].split('/')[0])
            if epoch not in (2018, 2020): continue
            role = 'reflectance' if key.endswith('_reflectance.tif') else 'scl' if key.endswith('_scl.tif') else None
            if role is None: raise ValueError('Unexpected raster role')
            scene = key.rsplit('/', 1)[1].removesuffix('_'+role+'.tif')
            sources.append(dict(key=key, bytes=row['bytes'], version_id=row['version_id'],
                expected_sha256=row['sha256'], epoch=epoch, role=role, scene_id=scene,
                acquired_at=scene.split('_')[2]))
        elif '/composites/contract-3.5.0/' in key and key.endswith('/composite.tif'):
            epoch = int(key.split('/contract-3.5.0/')[1].split('/')[0])
            if epoch in (2018, 2020):
                composites.append(dict(key=key, bytes=row['bytes'], version_id=row['version_id'],
                    expected_sha256=row['sha256'], epoch=epoch, role='composite'))
    sources.sort(key=lambda s: (s['epoch'], s['acquired_at'], s['role']))
    if (len(sources) != 32 or len(composites) != 2 or len({s['key'] for s in sources}) != 32
            or any(sum(s['epoch'] == y for s in sources) != 16 for y in (2018, 2020))):
        raise ValueError('Expected 32 historical scene rasters and two composites')
    for s in sources:
        if not s['version_id'] or len(s['expected_sha256']) != 64 or s['bytes'] <= 0:
            raise ValueError('Missing immutable source identity')
        import datetime
        t = datetime.datetime.strptime(s['acquired_at'], '%Y%m%dT%H%M%S')
        if t.year != s['epoch'] or not 1 <= t.month <= 3:
            raise ValueError('Future acquisition')
    return sources, composites


def new_client():
    import os
    import boto3
    from botocore.config import Config
    from src.utils.clay_preflight_control import make_client
    return make_client(boto3.client, Config, key_id=os.environ['B2_KEY_ID'], application_key=os.environ['B2_APPLICATION_KEY'])


def get_small(client, spec):
    """Exactly one small immutable object, no SDK operation outside this GET."""
    import time
    params = dict(Bucket='satilliate-images', Key=spec['key'], VersionId=spec['version_id'])
    def guard(model, params, **kwargs):
        if model.name != 'GetObject' or any(params.get(k)!=v for k,v in expected.items()) or 'Range' in params:
            raise PermissionError('Unexpected small-object SDK request')
    expected = params.copy()
    client.meta.events.register('before-parameter-build.s3', guard, unique_id='screen-small')
    response = None
    start, clock = utc_now(), time.monotonic()
    try:
        response = client.get_object(**params)
        diag = attempt_diagnostics(response, start, clock); assert_no_sdk_retry(diag)
        if (response.get('VersionId') != spec['version_id'] or response.get('ContentLength') != spec['bytes']
                or response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 200):
            raise ValueError('Small object identity mismatch')
        raw = response['Body'].read(spec['bytes'])
        if len(raw) != spec['bytes'] or hashlib.sha256(raw).hexdigest() != spec['sha256']:
            raise ValueError('Small object hash/length mismatch')
        return raw, dict(key=spec['key'], bytes=len(raw), version_id=spec['version_id'], **diag)
    finally:
        if response is not None: response['Body'].close()
        client.meta.events.unregister('before-parameter-build.s3', unique_id='screen-small')


def store_for(client, spec, metadata=False, observe=None):
    count = math.ceil(spec['bytes']/BLOCK_BYTES)
    count = min(count, 4) if metadata else count
    source = dict(spec, allowed_block_indices=list(range(count)))
    store = DecoderStore(client, dict(bucket='satilliate-images', sources=[source]), observer=observe)
    store.maximum_heads = 1
    store.maximum_gets = count
    store.maximum_bytes = min(spec['bytes'], 4*BLOCK_BYTES) if metadata else spec['bytes']
    client.meta.events.register('before-parameter-build.s3', store.guard, unique_id='screen-raster')
    return store


def check_header(src, spec):
    if (src.crs.to_epsg() != 32644 or tuple(src.transform)[:2] != (10., 0.)
            or tuple(src.transform)[3:5] != (0., -10.)):
        raise ValueError('Source CRS/grid mismatch')
    count, dtype, nodata, names = ((1, 'uint8', 0, ('SCL',)) if spec['role'] == 'scl'
                                  else (6, 'float32', -9999, BANDS))
    if src.count != count or src.dtypes != (dtype,)*count or src.nodata != nodata or src.descriptions != names:
        raise ValueError('Source bands/dtype/nodata mismatch')
    if spec['role'] != 'composite' and (src.tags().get('scene_id') != spec['scene_id'] or
                                        src.tags().get('contract_version') != '3.3.2'):
        raise ValueError('Scene provenance mismatch')
    return dict(key=spec['key'], width=src.width, height=src.height, transform=list(src.transform),
                crs=32644, dtype=dtype, bands=list(names), nodata=nodata, tags=src.tags())


def inspect_header(spec):
    import rasterio
    client = new_client(); store = store_for(client, spec, metadata=True)
    try:
        store.head(spec['key'])
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_PAM_ENABLED=False, GDAL_HTTP_MAX_RETRY=0, VSI_CACHE=False):
            with rasterio.open(spec['key'], opener=store.opener) as src:
                store.check()
                header = check_header(src, spec)
        store.check()
        return header, store.logs
    finally:
        client.close()


def reconcile_manifest(body, sources):
    rows = [json.loads(line) for line in body.splitlines() if line]
    by_scene = {r['scene_id']: r for r in rows}
    if len(rows) != 32 or len(by_scene) != 32: raise ValueError('Extraction manifest membership')
    for spec in sources:
        row = by_scene[spec['scene_id']]
        output = row['outputs'][spec['role']]
        if (row['epoch'] != spec['epoch'] or row['contract_version'] != '3.3.2'
                or not row['remote_reopen_validated'] or output['key'] != spec['key']
                or output['bytes'] != spec['bytes'] or output['sha256'] != spec['expected_sha256']):
            raise ValueError('Extraction/audit source identity disagreement')


def download_all(sources, directory, observe=None):
    """Four read-only source streams; each raster SHA verified, no native callbacks."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    stop = threading.Event()
    def one(index, spec):
        if stop.is_set(): raise RuntimeError('Cancelled after first source failure')
        client = new_client(); store = store_for(client, spec)
        target = Path(directory)/(str(index)+'.tif')
        digest = hashlib.sha256()
        try:
            store.head(spec['key'])
            with target.open('xb') as stream:
                for i in range(math.ceil(spec['bytes']/BLOCK_BYTES)):
                    if stop.is_set(): raise RuntimeError('Stopped after source failure')
                    body = store.block(spec['key'], i)
                    stream.write(body); digest.update(body)
                    store.cache.clear()
            if digest.hexdigest() != spec['expected_sha256']:
                raise ValueError('Full compressed raster SHA mismatch')
            if observe: observe(dict(stage='source_verified', source=index, epoch=spec['epoch'], bytes=spec['bytes']))
            return spec['key'], str(target), dict(key=spec['key'], bytes=store.completed_bytes,
                sha256=digest.hexdigest(), gets=store.get_attempts, heads=store.head_attempts)
        except Exception as exc:
            stop.set()
            if observe: observe(dict(stage='source_failed', source=index, error_type=type(exc).__name__,
                message_sha256=hashlib.sha256(str(exc).encode()).hexdigest(),
                completed_bytes=store.completed_bytes, reserved_bytes=store.reserved_bytes,
                gets=store.get_attempts, heads=store.head_attempts, transport_error=store.first_error))
            raise
        finally:
            client.close()
    paths, transfers = {}, []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(one, i, s) for i, s in enumerate(sources)]
        for future in as_completed(futures):
            key, path, report = future.result()
            paths[key] = path; transfers.append(report)
    return paths, transfers


def metadata_stage(audit, controls):
    """Validate immutable source/header/date lineage before downloading any weights."""
    sources, composites = specs_from_audit(audit)
    bodies, reads = {}, []
    client = new_client()
    try:
        for name, spec in controls.items():
            bodies[name], report = get_small(client, spec); reads.append(report)
    finally:
        client.close()
    reconcile_manifest(bodies['scene_manifest'], sources)
    headers, ranges = [], []
    for spec in [*sources, *composites]:
        header, logs = inspect_header(spec)
        headers.append(header); ranges.extend(logs)
    for epoch in (2018, 2020):
        selected = {s['scene_id'] for s in sources if s['epoch'] == epoch}
        composite = next(h for h in headers if h['key'].endswith('/'+str(epoch)+'/composite.tif'))
        if (set(composite['tags']['scene_ids'].split(',')) != selected or
                composite['tags']['minimum_valid_observations'] != '4'):
            raise ValueError('Composite and image acquisition sets differ')
    import pandas as pd
    # Filters run before data is exposed as a DataFrame; no archive prediction read.
    features = pd.read_parquet(io.BytesIO(bodies['features']), filters=[('epoch', 'in', [2018, 2020])])
    labels = pd.read_parquet(io.BytesIO(bodies['labels']), filters=[('start_epoch', 'in', [2018, 2020])])
    if len(features) != 12742 or len(labels) != 12742:
        raise ValueError('2018/2020 source row counts changed')
    return dict(sources=sources, headers=headers, small_reads=reads,
        metadata_payload_bytes=sum(r['completed_bytes'] for r in ranges), metadata_gets=len(ranges),
        metadata_heads=34, full_raster_bytes=sum(s['bytes'] for s in sources),
        full_raster_gets=sum(math.ceil(s['bytes']/BLOCK_BYTES) for s in sources),
        frames=dict(features=features, labels=labels), controls=bodies)
