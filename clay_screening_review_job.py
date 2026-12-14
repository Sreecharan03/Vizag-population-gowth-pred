"""Offline independent saved-artifact gate, using the same tested dependency image."""
import hashlib
import io
import json
import os
from pathlib import Path
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
    raise PermissionError('sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results/scientific_design_review/clay-screen-1.0.0'
image=modal.Image.from_id('im-TRBC5lG3PlJaDJSvAVQ7K9').add_local_file(
 'src/models/clay_screening_review.py','/root/vizag/src/models/clay_screening_review.py',copy=True)
app=modal.App('vizag-clay-screen-offline-review',image=image)


@app.function(cpu=2,memory=8192,timeout=300,retries=0)
def review(action:str,bodies:dict,pins:dict):
    import numpy as np
    import pandas as pd
    from src.models.clay_environment import deny_outbound_requests
    from src.models.clay_screening_review import lineage,artifact_review
    for name,body in bodies.items():
        if hashlib.sha256(body).hexdigest()!=pins[name]:raise ValueError('Review input hash drift')
    with deny_outbound_requests() as attempts:
        cohort=pd.read_parquet(io.BytesIO(bodies['cohort']))
        if action=='lineage':
            result=lineage(json.loads(Path('/opt/vizag-screen/audit.json').read_bytes()),
                json.loads(bodies['metadata']),{k:bodies[k] for k in ('index_manifest','feature_manifest','aggregation_manifest')},cohort)
            bad=cohort.copy();bad.loc[0,'aoi_fraction']=2
            try:
                lineage(json.loads(Path('/opt/vizag-screen/audit.json').read_bytes()),
                    json.loads(bodies['metadata']),{k:bodies[k] for k in ('index_manifest','feature_manifest','aggregation_manifest')},bad)
            except ValueError:result['negative_fraction_test_passed']=True
            else:raise ValueError('Negative lineage test failed')
        elif action=='artifacts':
            saved=json.loads(bodies['embedding_receipt'])
            for year in (2018,2020):
                expected=saved['artifacts'][str(year)+'.npz'];body=bodies[str(year)]
                if len(body)!=expected['bytes'] or hashlib.sha256(body).hexdigest()!=expected['sha256']:
                    raise ValueError('Worker-to-saved embedding integrity mismatch')
            expected=saved['artifacts']['patch_qc.csv']
            if len(bodies['qc'])!=expected['bytes'] or hashlib.sha256(bodies['qc']).hexdigest()!=expected['sha256']:
                raise ValueError('Worker-to-saved QC integrity mismatch')
            vectors={y:dict(np.load(io.BytesIO(bodies[str(y)]),allow_pickle=False)) for y in (2018,2020)}
            result=artifact_review(cohort,vectors,pd.read_csv(io.BytesIO(bodies['qc'])))
            golden=json.loads(Path('/opt/vizag-screen/golden_receipt').read_bytes())
            for row in golden['cell_years']:
                positions=np.flatnonzero(vectors[2020]['grids']==row['grid_id'])
                if len(positions)!=1:raise ValueError('A1 engineering cell missing')
                i=positions[0]
                if (int(vectors[2020]['accepted_dates'][i])!=row['accepted_dates']
                        or bool(vectors[2020]['eligible'][i])!=row['evidence_available']):
                    raise ValueError('Saved acceptance decisions differ from A1')
            result['a1_cell_acceptance_counts_matched']=12
        elif action=='results':
            import joblib
            from src.models.clay_screening_features import MEANS,STATE
            from src.models.clay_screening_eval import operating_metrics
            saved=json.loads(bodies['fit']);pred=pd.read_csv(io.BytesIO(bodies['predictions']))
            if pred.row_id.duplicated().any() or not pred.start_epoch.eq(2020).all() or not pred.end_epoch.eq(2022).all():
                raise ValueError('Prediction schema/temporal scope failed')
            rows=cohort.set_index('row_id').loc[pred.row_id]
            if not np.array_equal(rows.growth_label.to_numpy(int),pred.growth_label.to_numpy(int)):
                raise ValueError('Saved prediction labels mismatch')
            models=joblib.load(io.BytesIO(bodies['models']))
            vectors=dict(np.load(io.BytesIO(bodies['2020']),allow_pickle=False))
            mapping={str(vectors['grids'][ci]):vectors['vectors'][j] for j,ci in enumerate(vectors['cell_indices'])}
            for arm in ('A','B','B_tree','C'):
                x=(np.stack([mapping[g] for g in pred.grid_id]).astype(float) if arm=='C'
                   else rows[MEANS if arm=='A' else MEANS+STATE].to_numpy(float))
                regenerated=models[arm].predict_proba(x)[:,1]
                if not np.allclose(regenerated,pred[arm+'_probability'],atol=1e-12,rtol=1e-12):
                    raise ValueError('Saved model does not regenerate published predictions')
                actual=operating_metrics(pred.growth_label.to_numpy(int),pred[arm+'_probability'].to_numpy())
                if abs(actual['average_precision']-saved['metrics'][arm]['average_precision'])>1e-12:
                    raise ValueError('Saved AP mismatch')
                for k in ('tp','fp','fn','tn','flagged'):
                    if actual[k]!=saved['metrics'][arm][k]:raise ValueError('Saved operating metrics mismatch')
            result=dict(status='passed',metrics_recomputed=True,model_predictions_reproduced=True,
                        prediction_rows=len(pred),benchmark_scored=False)
        else:raise ValueError('Unknown review')
    if attempts:raise PermissionError('Offline review attempted outbound access')
    result.update(input_hashes=pins,outbound_attempts=len(attempts),model_fits=0,
        review_module_sha256=hashlib.sha256(Path('/root/vizag/src/models/clay_screening_review.py').read_bytes()).hexdigest())
    return result


@app.local_entrypoint()
def main(action:str='lineage'):
    from src.utils.durable_review import submit_once
    from src.utils.review_receipt import write_receipt
    m=OUT/'metadata-attempt-1';e=OUT/'embeddings-attempt-1';f=OUT/'fit-attempt-1'
    paths={'cohort':m/'cohort.parquet'}
    if action=='lineage':
        paths.update(metadata=m/'receipt.json',**{n:m/(n+'.json') for n in ('index_manifest','feature_manifest','aggregation_manifest')})
    elif action=='artifacts':paths.update({str(y):e/(str(y)+'.npz') for y in (2018,2020)},qc=e/'patch_qc.csv',embedding_receipt=e/'receipt.json')
    elif action=='results':paths.update(fit=f/'receipt.json',predictions=f/'development_predictions.csv',models=f/'models.joblib',**{'2020':e/'2020.npz'})
    else:raise ValueError('Unknown review')
    target=OUT/(action+'-review-attempt-1.json');job=OUT/(action+'-review-attempt-1-job.json')
    if target.exists():raise FileExistsError('Occupied review receipt')
    if not job.exists():
        bodies={n:p.read_bytes() for n,p in paths.items()};pins={n:hashlib.sha256(b).hexdigest() for n,b in bodies.items()}
        record=submit_once(job,lambda:review.spawn(action,bodies,pins),dict(profile='sankar132095',environment='main'))
    else:record=json.loads(job.read_bytes())
    print(json.dumps(record),flush=True)
    result=modal.FunctionCall.from_id(record['function_call_id']).get()
    write_receipt(target,result,1048576);print(json.dumps(result),flush=True)
