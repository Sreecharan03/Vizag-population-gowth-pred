"""Individual-date RGB, false-colour and mask review on bounded pinned ranges."""
import base64
import hashlib
import io
from pathlib import Path

import numpy as np
import rasterio

from src.datasets.sentinel_patch_review import RangeStore, measured_config, pixel_window
from src.preprocessing.scl_mask import MaskPolicy, build_valid_mask


def mask_patch(reflectance, scl, policy):
    if reflectance.shape != (6,*scl.shape): raise ValueError('Scene patch shape mismatch')
    if not np.isin(scl,range(12)).all(): raise ValueError('Unknown SCL classes')
    finite=np.isfinite(reflectance).all(axis=0) & (reflectance!=-9999).all(axis=0)
    valid,_=build_valid_mask(scl,policy,reflectance_valid=finite)
    return valid,finite


def render(cell,year,scenes):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap,BoundaryNorm
    from matplotlib.patches import Rectangle
    palette=ListedColormap(['#dddddd','#ff0000','#505050','#803080','#169c35','#deb34d',
        '#3155c4','#999999','#ddddff','#ffffff','#88ddee','#ff88ee'])
    fig,axes=plt.subplots(4,8,figsize=(20,10))
    labels=['RGB (unmasked)','Near-IR / red / green','SCL classification','RGB after validity mask']
    for col,scene in enumerate(scenes):
        ref=scene['reflectance']; valid=scene['valid']; finite=scene['finite']
        rgb=np.moveaxis(ref[[2,1,0]],0,-1)
        fc=np.moveaxis(ref[[3,2,1]],0,-1)
        for row,data in enumerate([rgb,fc,scene['scl'],rgb]):
            ax=axes[row,col]
            if row==2:
                ax.imshow(data,cmap=palette,norm=BoundaryNorm(np.arange(-.5,12.5),12),interpolation='nearest')
            else:
                display=np.clip(data/.30,0,1).copy()
                display[~(valid if row==3 else finite)]=.92
                ax.imshow(display,interpolation='nearest')
            left,top,width,height=scene['inner_box']
            ax.add_patch(Rectangle((left-.5,top-.5),width,height,fill=False,edgecolor='white',linewidth=1))
            ax.set_xticks([]);ax.set_yticks([])
            if col==0: ax.set_ylabel(labels[row],fontsize=10)
            if row==0: ax.set_title(scene['date'][:10]+f"\ncell valid {scene['valid_fraction']:.0%}",fontsize=10)
    fig.suptitle(f"{cell['grid_id']} | {cell['group']} | {year}\n8 acquisition dates; white 500 m cell; 100 m context; north up",fontsize=14)
    fig.text(.5,.018,'SCL: green=vegetation; tan=bare; blue=water; purple=shadow; pale/white=cloud; pink=snow; grey=nodata/dark/unclassified.\nRGB scales fixed at 0-0.30 (display only). Mask: classes 4/5/6/7; circular 2-pixel dilation. SCL is NOT a built-up truth map.',ha='center',fontsize=10)
    fig.tight_layout(rect=(.015,.06,1,.93))
    stream=io.BytesIO();fig.savefig(stream,format='png',dpi=110);plt.close(fig)
    return stream.getvalue()


def execute(client,bucket,preflight,config,mask_config):
    store=None
    try:
        if not config['execution_approved'] or config['b2_writes_authorized'] or config['model_fits_authorized']:
            raise PermissionError('Read-only approval required')
        plan=preflight['scene_plan'];cells=plan['selection']['selected'];specs=plan['raster_identities_head_only']
        if len(cells)!=12 or len(specs)!=48: raise ValueError('Frozen scene/cell set mismatch')
        config=measured_config(plan,preflight,config)
        policy=MaskPolicy.from_mapping(mask_config)
        if policy.dilation_radius_pixels!=2 or policy.valid_classes!=frozenset([4,5,6,7]):
            raise ValueError('Mask policy drift')
        store=RangeStore(client,bucket,specs,config)
        client.meta.events.register('before-parameter-build.s3',store.guard)
        pairs={}
        for spec in specs: pairs.setdefault(spec['scene_id'],{})[spec['role']]=spec
        patches={c['grid_id']:{year:[] for year in [2020,2022,2024]} for c in cells}
        headers=[];stats=[]
        reference=None
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
            for name,roles in sorted(pairs.items(),key=lambda item:item[0].split('_')[2]):
                arrays={}; windows={};inner={};display_windows={}
                for role in ['reflectance','scl']:
                    spec=roles[role];store.verify_head(spec['key'])
                    with rasterio.open(spec['key'],opener=store.opener) as src:
                        signature=(src.crs.to_string(),tuple(src.transform),src.width,src.height)
                        if reference is None: reference=signature
                        if signature!=reference or src.crs.to_epsg()!=32644: raise ValueError('Grid mismatch')
                        count=6 if role=='reflectance' else 1
                        descriptions=('B02','B03','B04','B08','B11','B12') if count==6 else ('SCL',)
                        if (src.count!=count or src.descriptions!=descriptions or
                            src.nodata!=(-9999 if count==6 else 0) or
                            src.dtypes!=(('float32',)*6 if count==6 else ('uint8',)) or
                            src.tags().get('scene_id')!=name or src.tags().get('contract_version')!='3.3.2'):
                            raise ValueError('Scene schema/provenance mismatch')
                        headers.append({'key':spec['key'],'tags':src.tags(),'grid':signature,'descriptions':src.descriptions})
                        for cell in cells:
                            ident=cell['grid_id'];bounds=cell['footprint_bounds_m']
                            w=pixel_window(bounds,src.transform,src.width,src.height,120)
                            d=pixel_window(bounds,src.transform,src.width,src.height,100)
                            i=pixel_window(bounds,src.transform,src.width,src.height,0)
                            windows[ident]=w;inner[ident]=i;display_windows[ident]=d
                            arrays[(ident,role)]=src.read(window=w)
                    store.cache.clear()
                year=roles['reflectance']['epoch'];date=roles['reflectance']['acquisition']
                for cell in cells:
                    ident=cell['grid_id'];ref=arrays[(ident,'reflectance')];scl=arrays[(ident,'scl')][0]
                    valid,finite=mask_patch(ref,scl,policy)
                    w=windows[ident];i=inner[ident];d=display_windows[ident]
                    ir,ic=int(i.row_off-w.row_off),int(i.col_off-w.col_off)
                    dr,dc=int(d.row_off-w.row_off),int(d.col_off-w.col_off)
                    h,wi=int(i.height),int(i.width)
                    crop=(slice(ir,ir+h),slice(ic,ic+wi))
                    display_crop=(slice(dr,dr+int(d.height)),slice(dc,dc+int(d.width)))
                    counts={str(k):int((scl[crop]==k).sum()) for k in range(12)}
                    stat={'grid_id':ident,'scene_id':name,'epoch':year,'acquisition':date,
                        'cell_pixels':h*wi,'valid_pixels':int(valid[crop].sum()),
                        'valid_fraction':float(valid[crop].mean()),'scl_counts':counts,
                        'nonfinite_or_nodata_pixels':int((~finite[crop]).sum())}
                    stats.append(stat)
                    patches[ident][year].append({'reflectance':ref[(slice(None),*display_crop)],
                        'scl':scl[display_crop],'valid':valid[display_crop],'finite':finite[display_crop],
                        'inner_box':[i.col_off-d.col_off,i.row_off-d.row_off,i.width,i.height],
                        'date':f'{date[:4]}-{date[4:6]}-{date[6:8]}','valid_fraction':stat['valid_fraction']})
                print({'scene_completed':name,'range_bytes':store.total},flush=True)
        if len(stats)!=288: raise ValueError('Missing cell-date statistics')
        images={};entries=[];total=0
        for cell in cells:
            for year,scenes in patches[cell['grid_id']].items():
                if len(scenes)!=8: raise ValueError('Not eight dates in yearly panel')
                body=render(cell,year,scenes);total+=len(body)
                if total>config['maximum_output_bytes']-config['maximum_receipt_bytes']:
                    raise ValueError('Image output cap exceeded')
                name=f"{cell['grid_id']}_{year}.png"
                entries.append({'grid_id':cell['grid_id'],'epoch':year,'group':cell['group'],
                    'panel':name,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()})
                images[name]=base64.b64encode(body).decode()
        return {'images':images,'receipt':{'status':'individual_dates_rendered_interpretation_pending',
            'cells':entries,'cell_date_statistics':stats,'source_bytes_read':store.total,
            'range_requests':len(store.logs),'range_receipts':store.logs,'source_identities':specs,
            'output_image_bytes':total,'configuration':config,'mask_configuration':mask_config,
            'headers':headers,'b2_writes':0,'model_fits':0,'whole_raster_hashes_reverified':False,
            'independent_ground_truth_validated':False,
            'qualification':'Full selected grid squares; outside-AOI nodata retained; no new DW per-date observations acquired',
            'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}
    except Exception as exc:
        return {'failure':{'status':'individual_dates_failed','error_type':type(exc).__name__,
            'error':str(exc)[:2000],'reserved_bytes':store.total if store else 0,
            'completed_bytes':sum(r['bytes'] for r in store.logs) if store else 0,
            'last_range':store.logs[-1] if store and store.logs else None,'b2_writes':0,'model_fits':0}}
