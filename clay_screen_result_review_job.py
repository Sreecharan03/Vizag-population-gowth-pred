"""Offline output review after the frozen corrected comparison; never fits a model."""
import hashlib
import io
import json
import os
from pathlib import Path
import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'),os.environ.get('MODAL_ENVIRONMENT'))!=('sankar132095','main'):
    raise PermissionError('Explicit sankar132095/main required')
if not modal.is_local():
    import sys
    sys.path.insert(0,'/root/vizag')
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/'results/scientific_design_review/clay-screen-1.0.1'
ASSETS={
    'extraction':str(OUTPUT/'embeddings-attempt-1/receipt.json'),
    'qc':str(OUTPUT/'embeddings-attempt-1/patch_qc.csv'),
    '2018':str(OUTPUT/'embeddings-attempt-1/2018.npz'),
    '2020':str(OUTPUT/'embeddings-attempt-1/2020.npz'),
    'fit':str(OUTPUT/'fit-attempt-1/receipt.json'),
    'predictions':str(OUTPUT/'fit-attempt-1/development_predictions.csv'),
    'metadata':str(ROOT/'results/scientific_design_review/clay-screen-1.0.0/metadata-attempt-1/receipt.json'),
    'cohort':str(ROOT/'results/scientific_design_review/clay-screen-1.0.0/metadata-attempt-1/cohort.parquet'),
    'spec':str(ROOT/'configs/clay_screening.json'),
}
image=modal.Image.from_id('im-bIzofzJB5k7VyljaQk3cDm')
for name,path in ASSETS.items():image=image.add_local_file(path,'/opt/vizag-final-review/'+name,copy=True)
app=modal.App('vizag-clay-corrected-output-review',image=image)


def require(condition,gate):
    if not condition:raise ValueError(gate)


@app.function(cpu=2,memory=8192,timeout=900,retries=0)
def review(pins:dict):
    import numpy as np
    import pandas as pd
    from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss
    from src.models.clay_environment import deny_outbound_requests
    result=dict(status='failed',b2_requests=0,checkpoint_requests=0,model_fits=0,
        exposed_benchmark_scored=False,evidence_hashes=pins)
    gate='identity'
    try:
        with deny_outbound_requests() as attempts:
            bodies={n:Path('/opt/vizag-final-review',n).read_bytes() for n in ASSETS}
            require(all(hashlib.sha256(body).hexdigest()==pins[n] for n,body in bodies.items()),gate)
            extraction=json.loads(bodies['extraction']);fit=json.loads(bodies['fit'])
            metadata=json.loads(bodies['metadata']);spec=json.loads(bodies['spec'])
            cohort=pd.read_parquet(io.BytesIO(bodies['cohort']))
            qc=pd.read_csv(io.BytesIO(bodies['qc']))
            predictions=pd.read_csv(io.BytesIO(bodies['predictions']),float_precision='round_trip')
            require(extraction['status']=='passed' and fit['status']=='controlled_clay_screen_complete','completed_stages')
            require(extraction['code_hashes']==fit['code_hashes'] and extraction['asset_hashes']==fit['asset_hashes'],'same_execution_inputs')
            require(extraction['artifacts']['patch_qc.csv']==dict(bytes=len(bodies['qc']),sha256=pins['qc']),'qc_hash_binding')
            require(extraction['asset_hashes']['cohort']==pins['cohort'] and extraction['asset_hashes']['metadata']==pins['metadata'],'original_cohort_binding')
            require(fit['code_hashes']['configs/clay_screening.json']==pins['spec'],'frozen_design')
            require(not fit['benchmark_archive_scored'] and not fit['physical_truth_validated'] and not fit['confirmatory_improvement_established'],'claim_limits')
            for key in ('effective_precision','effective_final_precision'):
                s=extraction[key]
                require(s==dict(matmul_precision='highest',matmul_allow_tf32=False,cudnn_allow_tf32=False,cudnn_benchmark=False,deterministic=True),'effective_precision')
            require(extraction['c2a_parity']==dict(block_hashes=359,decoded_windows=24,passed=True),'source_decoder_parity')
            require(extraction['pretransfer_date_parity']['passed'] and all(r['passed'] for r in extraction['pretransfer_season_parity'].values()),'pretransfer_pilot')
            sources={r['key']:r for r in metadata['sources']};transfers=extraction['source_transfers']
            require(len(transfers)==32 and len({r['key'] for r in transfers})==32 and set(sources)=={r['key'] for r in transfers},'full_source_membership')
            require(sum(r['bytes'] for r in transfers)==5939793514 and sum(r['gets'] for r in transfers)==22674 and sum(r['heads'] for r in transfers)==32,'full_source_accounting')
            require(all(r['sha256']==sources[r['key']]['expected_sha256'] and r['bytes']==sources[r['key']]['bytes'] for r in transfers),'full_source_hashes')
            require(not qc.duplicated(['epoch','grid_id','date_index']).any() and set(qc.epoch)=={2018,2020},'qc_uniqueness')
            require(qc.accepted.dtype==bool and qc.date_index.between(0,7).all(),'qc_schema')
            require(np.array_equal(qc.accepted.to_numpy(),(qc.core_invalid<=125).to_numpy()&(qc.context_invalid<=694).to_numpy()),'unchanged_mask_acceptance')
            common={};coverage=[]
            for year in (2018,2020):
                gate='embedding_schema_'+str(year)
                body=bodies[str(year)]
                require(extraction['artifacts'][str(year)+'.npz']==dict(bytes=len(body),sha256=pins[str(year)]),'embedding_hash_binding')
                data=dict(np.load(io.BytesIO(body),allow_pickle=False))
                require(len(set(data['grids']))==len(data['grids']) and data['vectors'].dtype==np.float32 and data['vectors'].shape==(len(data['cell_indices']),2048) and np.isfinite(data['vectors']).all(),gate)
                require(np.array_equal(data['cell_indices'],np.flatnonzero(data['eligible'])) and np.array_equal(data['eligible'],data['accepted_dates']>=4),gate)
                dates=qc.loc[qc.epoch.eq(year)].groupby('grid_id').accepted.agg(['sum','size']).reindex(data['grids'])
                require(dates['size'].eq(8).all() and np.array_equal(dates['sum'].to_numpy(),data['accepted_dates']),gate)
                part=cohort.loc[cohort.start_epoch.eq(year)]
                accepted=set(data['grids'][data['cell_indices']])
                common[year]=part.loc[part.issued&part.scorable&part.grid_id.isin(accepted)].sort_values('grid_id').reset_index(drop=True)
                coverage.append(dict(epoch=year,issued=int(part.issued.sum()),matched=len(common[year]),abstained_issued=int((part.issued&~part.grid_id.isin(accepted)).sum())))
            require(len(common[2018])==fit['matched_training_rows'] and len(common[2020])==fit['matched_development_rows'],'matched_cohort_counts')
            dev=common[2020]
            require(predictions.row_id.tolist()==dev.row_id.tolist() and predictions.grid_id.tolist()==dev.grid_id.tolist(),'prediction_row_alignment')
            y=dev.growth_label.to_numpy(int)
            require(np.array_equal(predictions.growth_label.to_numpy(),y),'development_labels')
            metrics={};means={}
            for arm in ('A','B','B_tree','C'):
                gate='metrics_'+arm;p=predictions[arm+'_probability'].to_numpy()
                require(np.isfinite(p).all() and np.all((p>=0)&(p<=1)),gate)
                selected=np.zeros(len(p),bool)
                selected[np.lexsort((dev.grid_id.to_numpy(),-p))[:int(np.ceil(len(p)*.1))]]=True
                tp=int(np.sum(selected&(y==1)));fp=int(np.sum(selected&(y==0)));fn=int(np.sum(~selected&(y==1)));tn=int(np.sum(~selected&(y==0)))
                measured=dict(average_precision=float(average_precision_score(y,p)),roc_auc=float(roc_auc_score(y,p)),brier=float(brier_score_loss(y,p)),precision=tp/(tp+fp),recall=tp/(tp+fn),tp=tp,fp=fp,fn=fn,tn=tn)
                require(all(np.isclose(value,fit['metrics'][arm][k],atol=1e-12,rtol=1e-12) for k,value in measured.items()),gate)
                metrics[arm]=measured
                curve=fit['search_curves'][arm];best=fit['selected'][arm]
                index=int(np.argmax([r['mean_fold_ap'] for r in curve]))
                require(best['index']==index and best['parameter']==curve[index]['parameter'] and np.isclose(best['mean'],np.mean(best['fold_ap'])),'training_only_selection_'+arm)
                means[arm]=best['mean']
            passes=[]
            require({r['block_m'] for r in fit['paired_uncertainty']}=={2000,5000},'bootstrap_scales')
            for other in ('A','B','B_tree'):
                passes.append(means['C']>means[other])
                for uncertainty in fit['paired_uncertainty']:
                    d=uncertainty['contrasts']['C_minus_'+other]
                    require(uncertainty['valid_replicates']>=1900 and uncertainty['occupied_blocks']>=5,'bootstrap_support')
                    require(np.isclose(d['estimate'],metrics['C']['average_precision']-metrics[other]['average_precision'],atol=1e-12),'paired_contrast')
                    passes.append(d['estimate']>=.01 and d['interval_95'][0]>0)
            conclusion='clay_added_value_established_in_exploratory_screen' if all(passes) else 'clay_added_value_not_established_in_prespecified_screen'
            require(fit['conclusion']==conclusion,'prespecified_decision')
            result.update(status='passed',coverage=coverage,metrics=metrics,conclusion=conclusion,
                exact_cohort_and_label_alignment=True,all_source_hashes_verified=True,
                limitation='proxy target, unresolved 2022 label dip and pretraining overlap; not confirmatory physical-growth evidence')
        require(not attempts,'offline_network')
        result['outbound_attempts']=len(attempts)
    except Exception as exc:
        result.update(status='failed',gate=gate,error_type=type(exc).__name__,message_sha256=hashlib.sha256(str(exc).encode()).hexdigest())
    return result


@app.local_entrypoint()
def main():
    from src.utils.durable_review import submit_once
    target=OUTPUT/'output-review-attempt-1.json';job=OUTPUT/'output-review-attempt-1-job.json'
    if target.exists():raise FileExistsError('Occupied output review; preserve evidence')
    pins={n:hashlib.sha256(Path(p).read_bytes()).hexdigest() for n,p in ASSETS.items()}
    if not job.exists():record=submit_once(job,lambda:review.spawn(pins),dict(profile='sankar132095',environment='main',evidence_hashes=pins))
    else:record=json.loads(job.read_bytes())
    if record['evidence_hashes']!=pins:raise ValueError('Review reservation drift')
    print(json.dumps(record),flush=True)
    result=modal.FunctionCall.from_id(record['function_call_id']).get()
    with target.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(result),flush=True)
    if result['status']!='passed':raise RuntimeError('Output review failed; no retry')
