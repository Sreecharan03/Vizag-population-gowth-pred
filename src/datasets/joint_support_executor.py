"""Approved exact-version joint masks, using the crash-safe native range adapter."""
import io
import json
import time
import numpy as np
from src.datasets.clay_decoder_probe import DecoderStore, BANDS
from src.labels.sentinel_joint_support import daily_masks, frozen_policy, compare_support
from src.labels.dw_pixel_diagnosis import EPOCHS
from src.labels.dw_pixel_canary import boundary_mask, decode_npy
from src.labels.dw_pixel_expansion import case_grid

SUCCESS = 'joint_support_audit_complete_scientific_gates_open'


class JointStore(DecoderStore):
    maximum_bytes = 1837790536
    maximum_gets = 7019
    maximum_heads = 48

    def __init__(self, client, scope, observer=None):
        if (scope['execution_authorized'] is not False or len(scope['sources']) != 48
                or scope['maximum_source_bytes'] != self.maximum_bytes
                or scope['maximum_range_gets'] != self.maximum_gets
                or scope['maximum_head_attempts'] != self.maximum_heads):
            raise PermissionError('Exact approved joint scope required, not altered limits')
        super().__init__(client,dict(bucket='satilliate-images',sources=scope['sources']),observer)


def numeric_masks(body):
    """Reject compressed bombs/object arrays before allocating numeric masks."""
    import zipfile
    if len(body) > 3145728: raise ValueError('Mask archive cap exceeded')
    expected = {'valid.npy':np.dtype('bool'),'finite.npy':np.dtype('bool'),'scl.npy':np.dtype('uint8')}
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        members = archive.infolist()
        if len(members) != 3 or {m.filename for m in members} != set(expected):
            raise ValueError('Mask archive entries mismatch')
        if any(m.file_size > 724096 or m.flag_bits & 1 for m in members):
            raise ValueError('Unbounded/encrypted mask archive')
        for member in members:
            with archive.open(member) as stream:
                version = np.lib.format.read_magic(stream)
                if version == (1,0): reader = np.lib.format.read_array_header_1_0
                elif version == (2,0): reader = np.lib.format.read_array_header_2_0
                else: raise ValueError('Unsupported mask NPY version')
                shape,fortran,dtype = reader(stream,max_header_size=4096)
                if (shape != (12,3,8,50,50) or fortran or dtype != expected[member.filename]
                        or member.file_size != stream.tell()+720000):
                    raise ValueError('Mask NPY header/length outside frozen allocation schema')
    with np.load(io.BytesIO(body),allow_pickle=False,max_header_size=4096) as arrays:
        result = {name:arrays[name] for name in ('valid','finite','scl')}
    for name,array in result.items():
        if array.shape != (12,3,8,50,50) or array.dtype != expected[name+'.npy']:
            raise ValueError('Numeric mask shape/dtype mismatch')
    if np.any(result['valid'] & ~result['finite']) or not np.isin(result['scl'],range(12)).all():
        raise ValueError('Inconsistent mask archive')
    return result


def execute(client,scope,plan,preflight,prior,config,boundary,dw_bodies,*,approved=False,observer=None,checkpoint=None,resume=None):
    if approved is not True: raise PermissionError('Exact joint audit approval required')
    import rasterio
    from rasterio.windows import Window
    if resume is None:
        store = JointStore(client,scope,observer)
    else:
        from src.datasets.joint_support_resume import FinalPairStore
        if resume.get('retry_503_approved') is True:
            from src.datasets.joint_support_retry import RetryFinalPairStore as FinalPairStore
        store = FinalPairStore(client,scope,observer)
    result = dict(status='joint_support_audit_failed',gate='prechecks',b2_writes=0,model_fits=0,
        weights_downloaded=0,labels_changed=False,training_authorized=False,
        independent_truth_validated=False,label_dip_cause_established=False)
    files = {}; start = time.monotonic()
    events,hook,identifier = client.meta.events,'before-parameter-build.s3','joint-support-exact-guard'
    events.register(hook,store.guard,unique_id=identifier)
    try:
        policy = frozen_policy(config); cases = plan['selection']['selected']
        masks = {c['grid_id']:boundary_mask(boundary,case_grid(c)) for c in cases}
        historical = {r['key']:r for r in preflight['rasters']}
        old_stats = {(r['grid_id'],r['scene_id']):r for r in prior['cell_date_statistics']}
        if len(old_stats) != 288: raise ValueError('Missing original daily statistics')
        pairs = {}
        for source in scope['sources']: pairs.setdefault(source['scene_id'],{})[source['role']] = source
        pairs = sorted(pairs.items(),key=lambda item:item[0].split('_')[2])
        if len(pairs) != 24 or any(set(roles) != {'reflectance','scl'} for _,roles in pairs):
            raise ValueError('Missing exact scene pair')
        arrays = {name:np.zeros((12,3,8,50,50),dtype='uint8' if name == 'scl' else 'bool')
            for name in ('valid','finite','scl')}
        records = []; dates = {y:[] for y in EPOCHS}; reference = None
        if resume is not None:
            arrays = {n:a.copy() for n,a in resume['arrays'].items()}
            records = list(resume['records']); dates = {y:list(resume['dates'][y]) for y in EPOCHS}
            pairs = pairs[23:]
            result.update(resumed_from_checkpoint=resume['receipt_sha256'],reused_scene_pairs=23,
                reused_mask_records=276,new_source_byte_limit=store.maximum_bytes if resume.get('retry_503_approved') else 50646331,
                new_get_limit=store.maximum_gets if resume.get('retry_503_approved') else 194,new_head_limit=2,
                http503_retry_exception=resume.get('retry_503_approved') is True)
            result['gate'] = 'failed_range_probe'
            store.probe()
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_PAM_ENABLED=False,
                GDAL_HTTP_MAX_RETRY=0,VSI_CACHE=False):
            for scene,roles in pairs:
                year = roles['reflectance']['epoch']; yi = EPOCHS.index(year); di = len(dates[year])
                if di >= 8 or roles['scl']['epoch'] != year: raise ValueError('Unexpected scene/date count')
                dates[year].append(scene)
                decoded = {}
                for role in ('reflectance','scl'):
                    spec = roles[role]; key = spec['key']; old = historical[key]
                    result['gate'] = f'head_open_{scene}_{role}'
                    store.head(key)
                    with rasterio.open(key,opener=store.opener) as src:
                        store.check()
                        signature = (src.crs.to_epsg(),tuple(src.transform),src.width,src.height)
                        if signature != (32644,tuple(old['transform']),old['width'],old['height']):
                            raise ValueError('Source georeference drift')
                        if reference is not None and reference != signature: raise ValueError('Scene grids differ')
                        reference = signature
                        count,dtype,nodata,names = (6,'float32',-9999,BANDS) if role == 'reflectance' else (1,'uint8',0,('SCL',))
                        if (src.count != count or src.dtypes != (dtype,)*count or src.nodata != nodata
                                or src.descriptions != names or src.tags().get('scene_id') != scene
                                or src.tags().get('contract_version') != '3.3.2'):
                            raise ValueError('Source schema/provenance drift')
                        result['gate'] = f'decode_{scene}_{role}'
                        for ci,window in enumerate(spec['windows']):
                            if window['grid_id'] != cases[ci]['grid_id'] or window['source_window'][2:] != [54,54]:
                                raise ValueError('Window/case identity drift')
                            data = src.read(window=Window(*window['source_window']),masked=False); store.check()
                            if data.shape != (count,54,54) or str(data.dtype) != dtype:
                                raise ValueError('Decoded halo array mismatch')
                            decoded[(ci,role)] = data
                    store.cache.clear()
                result['gate'] = f'masks_{scene}'
                for ci,case in enumerate(cases):
                    daily = daily_masks(decoded[(ci,'reflectance')],decoded[(ci,'scl')][0],policy)
                    old = old_stats[(case['grid_id'],scene)]
                    scl_counts = {str(i):int(np.count_nonzero(daily['scl'] == i)) for i in range(12)}
                    if (int(daily['valid'].sum()) != old['valid_pixels']
                            or int((~daily['finite']).sum()) != old['nonfinite_or_nodata_pixels']
                            or scl_counts != old['scl_counts']):
                        raise ValueError('New core masks do not reproduce prior daily counts')
                    for name in arrays: arrays[name][ci,yi,di] = daily[name]
                    records.append(dict(grid_id=case['grid_id'],scene_id=scene,epoch=year,date_index=di,
                        array_index=[ci,yi,di],valid_pixels=int(daily['valid'].sum()),
                        finite_pixels=int(daily['finite'].sum()),scl_counts=scl_counts))
                print(json.dumps(dict(scene_completed=scene,reserved_bytes=store.reserved_bytes,
                    completed_bytes=store.completed_bytes,range_gets=store.get_attempts)),flush=True)
                if checkpoint is not None:
                    stream = io.BytesIO(); np.savez_compressed(stream,**arrays)
                    snapshot = stream.getvalue(); numeric_masks(snapshot)
                    checkpoint(dict(completed_scenes=len(records)//12,expected_scenes=24,
                        partial=True,scope=scope,records=list(records),dates={y:list(dates[y]) for y in EPOCHS},
                        mask_configuration=config['mask'],dw_inputs_reused=True),snapshot)
        result['gate'] = 'joint_support_review'
        if len(records) != 288 or any(len(dates[y]) != 8 for y in EPOCHS):
            raise ValueError('Missing daily mask records')
        reports = []
        for ci,case in enumerate(cases):
            cube = {y:decode_npy(dw_bodies[(case['grid_id'],y)],{2020:33,2022:32,2024:29}[y]) for y in EPOCHS}
            report = compare_support(cube,{y:arrays['valid'][ci,yi] for yi,y in enumerate(EPOCHS)},
                masks[case['grid_id']],{2020:33,2022:32,2024:29})
            reports.append(dict(grid_id=case['grid_id'],group=case['group'],**report))
        stream = io.BytesIO(); np.savez_compressed(stream,**arrays); body = stream.getvalue()
        roundtrip = numeric_masks(body)
        if not all(np.array_equal(arrays[n],roundtrip[n]) for n in arrays): raise ValueError('Mask archive roundtrip mismatch')
        files['sentinel_support_masks.npz'] = body
        files['source-lock.json'] = (json.dumps(dict(scope=scope,records=records,dates=dates,
            mask_configuration=config['mask'],dw_inputs_reused=True),sort_keys=True,allow_nan=False)+'\n').encode()
        files['summary.json'] = (json.dumps(dict(status='joint_seasonal_support_diagnostic_only',cases=reports,
            primary_minimum_dates=4,all_288_daily_counts_reproduced=True,
            daily_dw_sentinel_joint_masks_established=False,labels_changed=False,
            independent_truth_validated=False,training_authorized=False),sort_keys=True,allow_nan=False)+'\n').encode()
        store.check()
        result.update(status=SUCCESS,gate='complete',mask_records=288,all_288_daily_counts_reproduced=True)
    except Exception as exc:
        import hashlib
        result.update(error_type=type(exc).__name__,error_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
        if isinstance(exc,(ValueError,PermissionError)): result['validation_error'] = str(exc)[:500]
    finally:
        events.unregister(hook,unique_id=identifier)
    result.update(elapsed_seconds=time.monotonic()-start,range_receipts=store.logs,
        reserved_bytes=store.reserved_bytes,completed_bytes=store.completed_bytes,
        range_get_attempts=store.get_attempts,head_attempts=store.head_attempts,
        unexpected_request=store.rejection,transport_failed=store.failed,transfer_accounting_final=True)
    result['first_transport_error'] = getattr(store,'first_error',None)
    return result,files
