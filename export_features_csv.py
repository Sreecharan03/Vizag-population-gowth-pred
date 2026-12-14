"""Create a local CSV copy; source verification and conversion execute on Modal."""
import base64
import hashlib
import json
from pathlib import Path

import modal
if modal.is_local():
    from modal_app import image
else:
    image = None
b2_secret=modal.Secret.from_name('vizag-b2',environment_name='main',
    required_keys=['B2_KEY_ID','B2_APPLICATION_KEY'])

app = modal.App('vizag-feature-csv-export', image=image)


@app.function(secrets=[b2_secret], cpu=2, memory=4096, timeout=300, retries=0)
def export_csv():
    import io
    import os
    import gzip
    import boto3
    import pandas as pd
    from botocore.config import Config
    from src.utils.io import load_config
    from src.grid.feature_assembly import validate_assembled

    source=load_config('dataset_assembly')['sources']['features']
    b2=load_config('b2')
    client=boto3.client('s3',endpoint_url=b2['endpoint_url'],
        aws_access_key_id=os.environ['B2_KEY_ID'],aws_secret_access_key=os.environ['B2_APPLICATION_KEY'],
        config=Config(connect_timeout=20,read_timeout=90,retries={'total_max_attempts':1}))
    def guard(model,params,**kwargs):
        if (model.name!='GetObject' or params.get('Bucket')!=b2['bucket']
            or params.get('Key')!=source['key'] or params.get('VersionId')!=source['version_id']):
            raise PermissionError('Only pinned feature table read permitted')
    client.meta.events.register('before-parameter-build.s3',guard)
    response=client.get_object(Bucket=b2['bucket'],Key=source['key'],VersionId=source['version_id'])
    try:
        if response['ContentLength']!=source['bytes'] or response.get('VersionId')!=source['version_id']:
            raise ValueError('Source size/version mismatch')
        raw=response['Body'].read(source['bytes']+1)
    finally: response['Body'].close()
    if len(raw)!=source['bytes'] or hashlib.sha256(raw).hexdigest()!=source['sha256']:
        raise ValueError('Source SHA-256 mismatch')
    frame=pd.read_parquet(io.BytesIO(raw))
    validate_assembled(frame,load_config('feature_assembly'))
    if frame.shape!=(25484,69) or set(frame.epoch)!={2018,2020,2022,2024}:
        raise ValueError('Unexpected feature dimensions/epochs')
    csv=frame.to_csv(index=False,lineterminator='\n',float_format='%.17g',na_rep='').encode('utf-8-sig')
    if len(csv)>64*1024*1024: raise ValueError('CSV exceeds local export cap')
    restored=pd.read_csv(io.BytesIO(csv),float_precision='round_trip')
    pd.testing.assert_frame_equal(frame.reset_index(drop=True),restored,check_dtype=False,check_exact=True)
    receipt={'status':'verified_csv_export','source':source,'rows':len(frame),'columns':len(frame.columns),
        'unique_cells':int(frame.grid_id.nunique()),'epochs':sorted(map(int,frame.epoch.unique())),
        'source_bytes_read':len(raw),'csv_bytes':len(csv),'csv_sha256':hashlib.sha256(csv).hexdigest(),
        'column_names':list(frame.columns),'source_dtypes':{c:str(d) for c,d in frame.dtypes.items()},
        'missing_values':{c:int(n) for c,n in frame.isna().sum().items() if n},
        'encoding':'UTF-8 with BOM (Excel compatible)','missing_representation':'empty CSV field',
        'roundtrip_values_verified':True,'b2_writes':0,'model_fits':0}
    return {'compressed_csv':base64.b64encode(gzip.compress(csv)).decode(),'receipt':receipt}


@app.local_entrypoint()
def main():
    import gzip
    from src.utils.review_receipt import write_receipt
    target=Path(__file__).resolve().parent/'results'/'feature_csv_export_2026_12_07'
    if target.exists(): raise FileExistsError('Export directory exists; refusing overwrite')
    result=export_csv.remote()
    csv=gzip.decompress(base64.b64decode(result['compressed_csv'],validate=True))
    receipt=result['receipt']
    if len(csv)!=receipt['csv_bytes'] or hashlib.sha256(csv).hexdigest()!=receipt['csv_sha256']:
        raise ValueError('CSV transport integrity mismatch')
    target.mkdir(exist_ok=False)
    with (target/'assembled_cell_epoch_features.csv').open('xb') as stream: stream.write(csv)
    write_receipt(target/'export-receipt.json',receipt,1048576)
    print({k:receipt[k] for k in ['status','rows','columns','unique_cells','csv_bytes','roundtrip_values_verified']})
    print(str(target/'assembled_cell_epoch_features.csv'))
