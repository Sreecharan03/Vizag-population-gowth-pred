"""Bounded exact-version COG windows and diagnostic panels, no publication/fitting."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window, from_bounds


class RangeStore:
    """Only range GETs, checked before reading; cache avoids repeated block payloads."""
    def __init__(self, client, bucket, identities, config):
        self.client, self.bucket, self.config = client, bucket, config
        self.identities = {v['key']: v for v in identities}
        self.cache, self.logs = {}, []
        self.total = 0

    def guard(self, model, params, **kwargs):
        key = params.get('Key')
        spec = self.identities.get(key)
        if (model.name not in {'GetObject', 'HeadObject'} or spec is None
                or params.get('Bucket') != self.bucket or params.get('VersionId') != spec['version_id']):
            raise PermissionError('Raster review refuses unpinned/non-read operation')
        if model.name == 'GetObject' and 'Range' not in params:
            raise PermissionError('Whole raster GET forbidden')

    def verify_head(self, key):
        spec = self.identities[key]
        head = self.client.head_object(Bucket=self.bucket, Key=key, VersionId=spec['version_id'])
        if head.get('VersionId') != spec['version_id'] or head['ContentLength'] != spec['bytes']:
            raise ValueError('Raster identity changed')
        observed = head.get('Metadata', {}).get('sha256')
        expected = spec.get('expected_sha256') or spec.get('metadata_sha256')
        if expected and observed != expected:
            raise ValueError('Raster hash metadata changed')

    def block(self, key, index):
        allowed = self.config.get('allowed_blocks')
        if allowed is not None and index not in allowed.get(key,[]):
            raise PermissionError('Requested block is outside measured tile/metadata plan')
        token = (key,index)
        if token in self.cache:
            return self.cache[token]
        spec = self.identities[key]
        start = index*self.config['range_block_bytes']
        end = min(start+self.config['range_block_bytes'], spec['bytes'])-1
        length = end-start+1
        if length <= 0:
            return b''
        if self.total+length > self.config['maximum_source_bytes'] or len(self.logs) >= self.config['maximum_requests']:
            raise RuntimeError('Range transfer/request ceiling reached before GET')
        self.total += length
        response = self.client.get_object(Bucket=self.bucket, Key=key,
            VersionId=spec['version_id'], Range=f'bytes={start}-{end}')
        try:
            if (response.get('ResponseMetadata', {}).get('HTTPStatusCode') != 206
                    or response.get('ContentRange') != f"bytes {start}-{end}/{spec['bytes']}"
                    or response.get('ContentLength') != length or response.get('VersionId') != spec['version_id']):
                raise ValueError('Range response ignored or identity mismatch')
            body = response['Body'].read(length)
        finally:
            response['Body'].close()
        if len(body) != length:
            raise ValueError('Truncated range response')
        self.logs.append({'key':key,'start':start,'end':end,'bytes':length,
                          'sha256':hashlib.sha256(body).hexdigest()})
        self.cache[token] = body
        return body

    def opener(self, key, mode='rb'):
        if key not in self.identities or mode not in ('r','rb'):
            raise FileNotFoundError('Only exact allowlisted read paths exist')
        return RangeFile(self,key)


class RangeFile(io.RawIOBase):
    def __init__(self, store, key):
        super().__init__()
        self.store, self.key, self.position = store, key, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.position
    def seek(self, offset, whence=0):
        if whence not in (0,1,2): raise ValueError('Invalid seek mode')
        target = offset + (0 if whence == 0 else self.position if whence == 1 else self.store.identities[self.key]['bytes'])
        if target < 0: raise ValueError('Negative seek')
        self.position = target
        return target
    def read(self, size=-1):
        if self.closed: raise ValueError('Closed range file')
        if size is None or size < 0: raise PermissionError('Unbounded file read forbidden')
        remaining = min(size,max(0,self.store.identities[self.key]['bytes']-self.position))
        chunks, blocksize = [], self.store.config['range_block_bytes']
        while remaining:
            index, offset = divmod(self.position,blocksize)
            block = self.store.block(self.key,index)
            n = min(remaining,len(block)-offset)
            if n <= 0: raise ValueError('Range reader made no progress')
            chunks.append(block[offset:offset+n])
            self.position += n
            remaining -= n
        return b''.join(chunks)
    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)


def pixel_window(bounds, transform, width, height, pad):
    left,bottom,right,top = bounds
    raw = from_bounds(left-pad,bottom-pad,right+pad,top+pad,transform)
    c0,r0 = max(0,math.floor(raw.col_off+1e-7)),max(0,math.floor(raw.row_off+1e-7))
    c1,r1 = min(width,math.ceil(raw.col_off+raw.width-1e-7)),min(height,math.ceil(raw.row_off+raw.height-1e-7))
    if c1 <= c0 or r1 <= r0: raise ValueError('Cell outside source raster')
    return Window(c0,r0,c1-c0,r1-r0)


def classify(key):
    name = key.rsplit('/',1)[-1]
    if name == 'composite.tif': return 'reflectance'
    if name == 'valid_obs_count.tif': return 'sentinel_support'
    for role in ('built_statistics','label_mode','valid_count'):
        if name.endswith('_'+role+'.tif'): return role
    raise ValueError('Unexpected raster role')


def render(cell, layers, config):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap, BoundaryNorm
    from matplotlib.patches import Rectangle
    colors = ['#419BDF','#397D49','#88B053','#7A87C6','#E49635','#DFC35A','#C4281B','#A59B8F','#B39FE1']
    categorical = ListedColormap(colors)
    categorical.set_bad('#eeeeee')
    rows = ['RGB: red/green/blue','False colour: near-IR/red/green','DW class (built = red)',
            'DW built probability (0–1)','DW temporal variation (0–0.35)',
            'Sentinel valid observations (0–8)','DW valid observations (0–64)']
    fig, axes = plt.subplots(7,3,figsize=config['figure_size'])
    for col,year in enumerate(config['epochs']):
        values = layers[year]
        ref = values['reflectance']
        rgb = np.moveaxis(ref[[2,1,0]],0,-1)
        false = np.moveaxis(ref[[3,2,1]],0,-1)
        images = [rgb,false,values['label_mode'][0],values['built_statistics'][0],
                  values['built_statistics'][1],values['sentinel_support'][0],values['valid_count'][0]]
        for row,data in enumerate(images):
            ax = axes[row,col]
            if row < 2:
                display = np.clip(data/config['reflectance_display_max'],0,1)
                invalid = ~np.isfinite(display).all(axis=2)
                display[invalid] = .92
                ax.imshow(display, interpolation='nearest')
            else:
                kwargs = {'interpolation':'nearest'}
                if row == 2: kwargs.update(cmap=categorical,norm=BoundaryNorm(np.arange(-.5,9.5),9))
                else: kwargs.update(cmap='viridis',vmin=0,vmax=[1,config['temporal_stddev_display_max'],
                    config['sentinel_count_display_max'],config['dw_count_display_max']][row-3])
                im = ax.imshow(np.ma.masked_invalid(data),**kwargs)
                fig.colorbar(im,ax=ax,fraction=.046,pad=.02)
            window = values['window']
            inner = values['inner_window']
            ax.add_patch(Rectangle((inner.col_off-window.col_off-.5,inner.row_off-window.row_off-.5),
                inner.width,inner.height,fill=False,edgecolor='white',linewidth=1.0))
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f'{year} | {rows[row]}',fontsize=9)
    fig.suptitle(f"{cell['grid_id']} | {cell['group']}\n500 m white square + 100 m context; north up; fixed display scales",fontsize=12)
    fig.text(.5,.008,'Derived Jan–Mar composites, not single-date photos. Grey = nodata. Display clipping only. Shared-source diagnostic, not ground truth.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.02,1,.96))
    stream = io.BytesIO()
    fig.savefig(stream,format='png',dpi=config['dpi'])
    plt.close(fig)
    return stream.getvalue()


def run(client,bucket,plan,config,store=None):
    if (config.get('execution_approved') is not True or config.get('b2_writes_authorized') is not False
            or config.get('model_fits_authorized') is not False):
        raise PermissionError('Read-only approval required')
    cells = plan['selection']['selected']
    sources = plan['raster_identities_head_only']
    if (len(cells) != config['expected_cells'] or len({c['grid_id'] for c in cells}) != len(cells)
            or len(sources) != config['expected_sources'] or len({s['key'] for s in sources}) != len(sources)):
        raise ValueError('Frozen case/source counts mismatch')
    store = store or RangeStore(client,bucket,sources,config)
    client.meta.events.register('before-parameter-build.s3',store.guard)
    patches = {c['grid_id']:{y:{} for y in config['epochs']} for c in cells}
    headers, reference_grid = [], None
    for spec in sources:
        key = spec['key']
        year = int(key.split('/')[-2])
        if year not in config['epochs']: raise ValueError('Unexpected epoch')
        role = classify(key)
        store.verify_head(key)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'), rasterio.open(key,opener=store.opener) as src:
            signature = (src.crs.to_string(),tuple(src.transform),src.width,src.height)
            expected_count = 6 if role == 'reflectance' else 2 if role == 'built_statistics' else 1
            if (src.crs.to_string() != config['metric_crs'] or src.count != expected_count
                    or src.res != (config['pixel_size_m'],config['pixel_size_m'])):
                raise ValueError('Raster CRS/band/resolution mismatch')
            if reference_grid is None: reference_grid = signature
            if signature != reference_grid: raise ValueError('Raster grids are not aligned')
            if role == 'reflectance' and tuple(src.descriptions) != ('B02','B03','B04','B08','B11','B12'):
                raise ValueError('Reflectance band order mismatch')
            headers.append({'key':key,'crs':src.crs.to_string(),'transform':list(src.transform),
                'width':src.width,'height':src.height,'bands':src.count,'descriptions':list(src.descriptions),
                'block_shapes':[list(b) for b in src.block_shapes],'nodata':src.nodata,'tags':src.tags()})
            for cell in cells:
                window = pixel_window(cell['footprint_bounds_m'],src.transform,src.width,src.height,config['context_m'])
                inner = pixel_window(cell['footprint_bounds_m'],src.transform,src.width,src.height,0)
                target = patches[cell['grid_id']][year]
                if role in target: raise ValueError('Duplicate raster role')
                target[role] = src.read(window=window,masked=True).astype('float64').filled(np.nan)
                target['window'],target['inner_window'] = window,inner
        store.cache.clear()
        print(json.dumps({'raster_complete':key,'source_bytes_read':store.total,'range_requests':len(store.logs)}),flush=True)
    summaries, images, output_size = [], {}, 0
    for cell in cells:
        values = patches[cell['grid_id']]
        endpoints = {}
        for year in config['epochs']:
            v = values[year]
            w,inner = v['window'],v['inner_window']
            r,c = int(inner.row_off-w.row_off),int(inner.col_off-w.col_off)
            labels = v['label_mode'][0,r:r+int(inner.height),c:c+int(inner.width)]
            probability = v['built_statistics'][0,r:r+int(inner.height),c:c+int(inner.width)]
            valid = np.isfinite(labels)
            count = int(valid.sum())
            fraction = float(np.mean(labels[valid] == 6)) if count else None
            mean_prob = float(np.nanmean(probability)) if np.isfinite(probability).any() else None
            expected = cell['endpoints'][str(year)]
            if count != expected['aoi_pixel_count'] or fraction is None or not np.isclose(fraction,expected['modal_built_fraction'],atol=1e-10,rtol=0):
                raise ValueError('Patch evidence does not reconcile with frozen cell table')
            if mean_prob is None or not np.isclose(mean_prob,expected['mean_built_probability'],atol=1e-6,rtol=0):
                raise ValueError('Patch probability does not reconcile with frozen cell table')
            endpoints[str(year)] = {'aoi_pixels':count,'modal_built_fraction':fraction,'mean_built_probability':mean_prob}
        body = render(cell,values,config)
        name = cell['grid_id']+'.png'
        output_size += len(body)
        if output_size > config['maximum_output_bytes']-config['maximum_receipt_bytes']:
            raise ValueError('Panel output ceiling exceeded')
        images[name] = base64.b64encode(body).decode('ascii')
        summaries.append({'grid_id':cell['grid_id'],'group':cell['group'],'endpoints':endpoints,
            'panel':name,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()})
    receipt = {'status':'patches_rendered_visual_interpretation_pending','contract_version':config['contract_version'],
        'source_bytes_read':store.total,'range_requests':len(store.logs),'b2_writes':0,'model_fits':0,
        'output_image_bytes':output_size,'cells':summaries,'headers':headers,'range_receipts':store.logs,
        'source_identities':sources,'configuration':config,'whole_raster_hashes_reverified':False,
        'independent_ground_truth_validated':False,'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    raw = (json.dumps(receipt,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    if len(raw) > config['maximum_receipt_bytes']: raise ValueError('Receipt ceiling exceeded')
    return {'receipt':receipt,'images':images}


def measured_config(plan, preflight, config):
    if preflight.get('status') != 'tile_preflight_complete_no_pixel_decode':
        raise ValueError('Successful tile preflight required')
    specs={s['key']:s for s in plan['raster_identities_head_only']}
    records=preflight['rasters']
    if len(records)!=len(specs) or {r['key'] for r in records}!=set(specs):
        raise ValueError('Preflight raster set mismatch')
    blocks={key:set() for key in specs}
    size=config['range_block_bytes']
    for record in records:
        spec=specs[record['key']]
        if record['version_id']!=spec['version_id']: raise ValueError('Preflight version mismatch')
        for start,end in record['tile_ranges']:
            if start<0 or end<start or end>=spec['bytes']: raise ValueError('Invalid planned tile extent')
            blocks[record['key']].update(range(start//size,end//size+1))
    for item in preflight['range_receipts']:
        key=item['key']
        if key not in specs or item['start']<0 or item['end']>=specs[key]['bytes']:
            raise ValueError('Invalid metadata extent')
        blocks[key].update(range(item['start']//size,item['end']//size+1))
    total=sum(min(size,specs[key]['bytes']-index*size) for key,indices in blocks.items() for index in indices)
    requests=sum(map(len,blocks.values()))
    if total>config['maximum_source_bytes'] or requests>config['maximum_requests']:
        raise ValueError('Measured workload exceeds outer sanity ceiling')
    return {**config,'maximum_source_bytes':total,'maximum_requests':requests,
            'allowed_blocks':{key:sorted(indices) for key,indices in blocks.items()}}


def execute(client,bucket,plan,preflight,config):
    config=measured_config(plan,preflight,config)
    store=RangeStore(client,bucket,plan['raster_identities_head_only'],config)
    try:
        return run(client,bucket,plan,config,store)
    except Exception as exc:
        return {'failure':{'status':'patch_review_failed','error_type':type(exc).__name__,
                'error':str(exc)[:2000],'reserved_range_bytes':store.total,
                'completed_range_bytes':sum(r['bytes'] for r in store.logs),
                'range_requests':len(store.logs),'last_completed_range':store.logs[-1] if store.logs else None,
                'b2_writes':0,'model_fits':0,'configuration':config,
                'implementation_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}
