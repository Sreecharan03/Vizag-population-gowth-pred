"""Plan version-pinned individual scenes without decoding pixels or writing B2."""
import hashlib
import json
from pathlib import Path

from src.datasets.sentinel_tile_preflight import run as tile_preflight


MANIFEST = 'vizag-geoai/v2/manifests/scene_extraction_manifest.jsonl'


def select_sources(rows, plan):
    expected = {name: entry['year'] for entry in plan['provenance']
                for name in entry['sentinel_scenes']}
    if len(expected) != 24 or len(rows) != 32:
        raise ValueError('Expected 24 selected scenes in 32-scene manifest')
    indexed = {r['scene_id']: r for r in rows}
    if len(indexed) != len(rows) or not set(expected) <= set(indexed):
        raise ValueError('Duplicate/missing scenes')
    sources = []
    for name, year in sorted(expected.items(), key=lambda pair:(pair[1],pair[0].split('_')[2])):
        row = indexed[name]
        if row['epoch'] != year or not row.get('remote_reopen_validated'):
            raise ValueError('Invalid scene epoch/validation')
        for role in ('reflectance','scl'):
            output = row['outputs'][role]
            expected_key = f'vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/{year}/{name}_{role}.tif'
            if (output['key'] != expected_key or output['bytes'] <= 0
                    or len(output['sha256']) != 64):
                raise ValueError('Unexpected scene output identity')
            sources.append({'key':output['key'],'bytes':output['bytes'],
                'expected_sha256':output['sha256'],'scene_id':name,'epoch':year,
                'acquisition':name.split('_')[2],'role':role})
    if len({s['key'] for s in sources}) != 48:
        raise ValueError('Scene output keys not unique')
    return sources


def discover(client, bucket, plan, config):
    """Only the pinned small manifest, exact-key version lists, HEADs and TIFF ranges."""
    manifest = plan['sources'][MANIFEST]
    keys = {MANIFEST}
    manifest_reads = 0
    def guard(model, params, **kwargs):
        nonlocal manifest_reads
        key=params.get('Prefix') if model.name == 'ListObjectVersions' else params.get('Key')
        if params.get('Bucket') != bucket or key not in keys:
            raise PermissionError('Outside scene-discovery scope')
        if model.name == 'GetObject':
            if key != MANIFEST or params.get('VersionId') != manifest['version_id'] or manifest_reads:
                raise PermissionError('Only one pinned manifest GET allowed')
            manifest_reads += 1
        elif model.name not in ('HeadObject','ListObjectVersions'):
            raise PermissionError('Scene discovery is read-only')
    if not config.get('execution_approved') or config['b2_writes_authorized'] or config['model_fits_authorized']:
        raise PermissionError('Approved read-only scope required')
    client.meta.events.register('before-parameter-build.s3',guard)
    consumed=0
    try:
        response=client.get_object(Bucket=bucket,Key=MANIFEST,VersionId=manifest['version_id'])
        try:
            if response['ContentLength'] != manifest['bytes'] or response.get('VersionId') != manifest['version_id']:
                raise ValueError('Manifest identity mismatch')
            consumed=manifest['bytes']
            body=response['Body'].read(manifest['bytes']+1)
        finally: response['Body'].close()
        if len(body)!=manifest['bytes'] or hashlib.sha256(body).hexdigest()!=manifest['sha256']:
            raise ValueError('Manifest payload hash mismatch')
        sources=select_sources([json.loads(line) for line in body.splitlines() if line],plan)
        keys.update(s['key'] for s in sources)
        for spec in sources:
            # Bound listing to one page; refuse ambiguity instead of choosing a version.
            listed=client.list_object_versions(Bucket=bucket,Prefix=spec['key'],MaxKeys=100)
            versions=[v for v in listed.get('Versions',[]) if v['Key']==spec['key']]
            deleted=[v for v in listed.get('DeleteMarkers',[]) if v['Key']==spec['key']]
            if listed.get('IsTruncated') or deleted or len(versions)!=1 or not versions[0].get('IsLatest'):
                raise ValueError('Ambiguous or missing scene version')
            spec['version_id']=versions[0]['VersionId']
            head=client.head_object(Bucket=bucket,Key=spec['key'],VersionId=spec['version_id'])
            if head['ContentLength']!=spec['bytes'] or head.get('VersionId')!=spec['version_id']:
                raise ValueError('Scene size/version mismatch')
            observed=head.get('Metadata',{}).get('sha256')
            if observed and observed!=spec['expected_sha256']:
                raise ValueError('Scene SHA metadata mismatch')
            spec['metadata_sha256']=observed
            spec['hash_qualification']='Manifest payload hash pin; whole raster hash not reverified'
        client.meta.events.unregister('before-parameter-build.s3',guard)
        # RangeStore checks metadata hash only if the object carries that metadata.
        range_sources=[{**s,'expected_sha256':s['metadata_sha256']} for s in sources]
        scene_plan={'selection':plan['selection'],'raster_identities_head_only':range_sources}
        result=tile_preflight(client,bucket,scene_plan,config)
        result.update(scene_sources=sources,scene_plan=scene_plan,manifest=manifest,
            manifest_bytes_read=consumed,total_payload_bytes_read=consumed+result['source_bytes_read'],
            parent_plan_sha256=config['plan_sha256'],
            scope_note='Selected stored scenes only, not every observation used by Dynamic World')
        return result
    except Exception as exc:
        return {'status':'individual_date_discovery_failed','error_type':type(exc).__name__,
            'error':str(exc)[:2000],'manifest_reserved_bytes':consumed,'b2_writes':0,'model_fits':0}
    finally:
        client.meta.events.unregister('before-parameter-build.s3',guard)
