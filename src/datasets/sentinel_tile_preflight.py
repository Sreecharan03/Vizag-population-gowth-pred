"""Inspect primary TIFF directories without decoding any image tiles."""
import hashlib
import json
import math
import struct
from pathlib import Path

from affine import Affine

from src.datasets.sentinel_patch_review import RangeStore, pixel_window


def primary_tags(stream, config):
    def read_at(offset,size):
        if offset < 0 or size > config['maximum_tag_bytes']:
            raise ValueError('Unsafe TIFF metadata extent')
        stream.seek(offset)
        result = stream.read(size)
        if len(result) != size: raise ValueError('Truncated TIFF metadata')
        return result
    header = read_at(0,16)
    endian = '<' if header[:2] == b'II' else '>' if header[:2] == b'MM' else None
    if endian is None: raise ValueError('Not TIFF byte order')
    version = struct.unpack(endian+'H',header[2:4])[0]
    if version == 42:
        offset = struct.unpack(endian+'I',header[4:8])[0]
        count_size,entry_size,inline_size = 2,12,4
        count_format,entry_format,offset_format = 'H','HHI','I'
    elif version == 43:
        if struct.unpack(endian+'HH',header[4:8]) != (8,0): raise ValueError('Unsupported BigTIFF header')
        offset = struct.unpack(endian+'Q',header[8:16])[0]
        count_size,entry_size,inline_size = 8,20,8
        count_format,entry_format,offset_format = 'Q','HHQ','Q'
    else: raise ValueError('Unsupported TIFF version')
    count = struct.unpack(endian+count_format,read_at(offset,count_size))[0]
    if count > config['maximum_ifd_entries']: raise ValueError('IFD entry ceiling')
    entries = read_at(offset+count_size,count*entry_size)
    wanted = {256,257,277,284,322,323,324,325,33550,33922,34735}
    formats = {3:('H',2),4:('I',4),12:('d',8),16:('Q',8)}
    tags = {}
    for pos in range(count):
        entry = entries[pos*entry_size:(pos+1)*entry_size]
        tag,kind,n = struct.unpack(endian+entry_format,entry[:-inline_size])
        if tag not in wanted: continue
        if tag in tags or kind not in formats: raise ValueError('Unsupported/duplicate TIFF tag')
        fmt,size = formats[kind]
        length = n*size
        if length > config['maximum_tag_bytes']: raise ValueError('TIFF tag size ceiling')
        raw = entry[-inline_size:][:length] if length <= inline_size else read_at(struct.unpack(endian+offset_format,entry[-inline_size:])[0],length)
        tags[tag] = list(struct.unpack(endian+fmt*n,raw))
    return tags


def merge_ranges(ranges):
    merged = []
    for start,end in sorted(ranges):
        if merged and start <= merged[-1][1]+1:
            merged[-1][1] = max(end,merged[-1][1])
        else: merged.append([start,end])
    return merged


def tile_plan(tags,cells,spec,config):
    required = {256,257,277,322,323,324,325,33550,33922,34735}
    if not required.issubset(tags): raise ValueError('Required tiled GeoTIFF tags absent')
    width,height,bands,tw,th = (int(tags[k][0]) for k in (256,257,277,322,323))
    if min(width,height,bands,tw,th) <= 0: raise ValueError('Invalid TIFF dimensions')
    planar = int(tags.get(284,[1])[0])
    if planar not in (1,2): raise ValueError('Unsupported planar configuration')
    scale,tie,keys = tags[33550],tags[33922],tags[34735]
    if len(scale) != 3 or len(tie) != 6 or scale[:2] != [10,10]: raise ValueError('Unsupported georeferencing')
    geokeys = {keys[p]:keys[p+1:p+4] for p in range(4,len(keys),4)}
    if geokeys.get(3072) != [0,1,32644]: raise ValueError('Expected EPSG:32644')
    transform = Affine(scale[0],0,tie[3]-tie[0]*scale[0],0,-scale[1],tie[4]+tie[1]*scale[1])
    nx,ny = math.ceil(width/tw),math.ceil(height/th)
    per_plane = nx*ny
    offsets,counts = tags[324],tags[325]
    expected = per_plane*(bands if planar == 2 else 1)
    if len(offsets) != expected or len(counts) != expected: raise ValueError('Tile array length mismatch')
    selected = set()
    windows = []
    for cell in cells:
        w = pixel_window(cell['footprint_bounds_m'],transform,width,height,config['context_m'])
        indices = [r*nx+c for r in range(int(w.row_off)//th,math.ceil((w.row_off+w.height)/th))
                   for c in range(int(w.col_off)//tw,math.ceil((w.col_off+w.width)/tw))]
        indices = [i+p*per_plane for p in range(bands if planar==2 else 1) for i in indices]
        selected.update(indices)
        windows.append({'grid_id':cell['grid_id'],'window':[w.col_off,w.row_off,w.width,w.height],'tile_indices':indices})
    ranges = []
    for i in sorted(selected):
        offset,count = offsets[i],counts[i]
        if offset == count == 0: continue
        if count <= 0 or offset < 0 or offset+count > spec['bytes']: raise ValueError('Tile range outside object')
        ranges.append([offset,offset+count-1])
    exact = merge_ranges(ranges)
    blocksize = config['planned_range_block_bytes']
    blocks = set()
    for start,end in exact: blocks.update(range(start//blocksize,end//blocksize+1))
    block_bytes = sum(min(blocksize,spec['bytes']-i*blocksize) for i in blocks)
    return {'key':spec['key'],'version_id':spec['version_id'],'width':width,'height':height,
            'bands':bands,'tile_width':tw,'tile_height':th,'planar_configuration':planar,
            'unique_required_tiles':len(selected),'required_compressed_tile_bytes':sum(b-a+1 for a,b in exact),
            'aligned_block_bytes':block_bytes,'aligned_block_requests':len(blocks),
            'tile_ranges':exact,'windows':windows,'transform':list(transform),
            'qualification':'Primary full-resolution tiles only; excludes masks, metadata and runtime read-ahead'}


def run(client,bucket,plan,config):
    if (config.get('execution_approved') is not True or config['b2_writes_authorized'] or config['model_fits_authorized']):
        raise PermissionError('Read-only approval required')
    sources,cells = plan['raster_identities_head_only'],plan['selection']['selected']
    if len(sources)!=config['expected_sources'] or len(cells)!=config['expected_cells']:
        raise ValueError('Source/case count mismatch')
    store = RangeStore(client,bucket,sources,config)
    client.meta.events.register('before-parameter-build.s3',store.guard)
    records=[]
    current=None
    try:
        for spec in sources:
            current=spec['key']
            store.verify_head(current)
            with store.opener(current) as stream:
                tags=primary_tags(stream,config)
            records.append(tile_plan(tags,cells,spec,config))
            store.cache.clear()
        result={'status':'tile_preflight_complete_no_pixel_decode','rasters':records,
                'required_compressed_tile_bytes':sum(r['required_compressed_tile_bytes'] for r in records),
                'aligned_block_bytes':sum(r['aligned_block_bytes'] for r in records),
                'aligned_block_requests':sum(r['aligned_block_requests'] for r in records)}
    except Exception as exc:
        result={'status':'tile_preflight_failed','error_type':type(exc).__name__,'error':str(exc)[:2000],
                'last_source':current,'completed_rasters':records}
    result.update(source_bytes_read=store.total,completed_range_bytes=sum(r['bytes'] for r in store.logs),
        range_receipts=store.logs,b2_writes=0,model_fits=0,pixels_decoded=0,
        metadata_block_note='4 KiB range alignment can include incidental nonmetadata bytes; no tile decoding',
        configuration=config,implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if len(json.dumps(result,allow_nan=False).encode())>config['maximum_receipt_bytes']//2:
        raise RuntimeError('Preflight receipt unexpectedly large')
    return result
