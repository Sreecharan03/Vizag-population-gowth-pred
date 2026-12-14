"""Prespecified matched exploratory A/B/B_tree/C comparison; Modal only callers."""
import io
import json
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.models.clay_screening_features import MEANS, STATE, indices
from src.splitting.spatial_block_cv import assign_blocks


def memberships(training, all_grids, spec):
    cells = pd.DataFrame({'grid_id':sorted(all_grids)})
    cells[['easting_bin','northing_bin']]=np.array([indices(g) for g in cells.grid_id])
    weights=training.groupby('grid_id').size()
    assigned=assign_blocks(cells,2000,5,weights=weights)
    joined=training[['grid_id']].merge(assigned,on='grid_id',validate='one_to_one')
    folds=[]
    for fold in range(5):
        band=assigned.loc[assigned.spatial_fold.eq(fold),'block_y']
        lower,upper=int(band.min())*2000,(int(band.max())+1)*2000
        val=joined.spatial_fold.eq(fold).to_numpy()
        train=(~val)&((joined.y_m.to_numpy()+250<=lower-1500)|(joined.y_m.to_numpy()-250>=upper+1500))
        y=training.growth_label.to_numpy(int)
        if any(len(np.unique(y[mask]))!=2 for mask in (train,val)):
            raise ValueError('A required buffered fold lacks both classes')
        folds.append((np.flatnonzero(train),np.flatnonzero(val)))
    return folds,assigned


def pipeline(arm, parameter, spec):
    if arm=='B_tree':
        return make_pipeline(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True),
            HistGradientBoostingClassifier(**spec['tree_fixed'],**parameter,random_state=42))
    steps=[]
    if arm=='B': steps.append(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True))
    steps.extend([StandardScaler(),LogisticRegression(C=parameter,**spec['logistic'],random_state=42)])
    return make_pipeline(*steps)


def select(arm,x,y,folds,spec,observe=None):
    grid=spec['tree_grid'] if arm=='B_tree' else spec['logistic_C_grid']
    best=None; curve=[]
    for index,param in enumerate(grid):
        oof=np.full(len(y),np.nan);scores=[]
        for fi,(train,val) in enumerate(folds):
            model=pipeline(arm,param,spec)
            with warnings.catch_warnings():
                warnings.simplefilter('error',ConvergenceWarning)
                model.fit(x[train],y[train])
            p=model.predict_proba(x[val])[:,1]
            if not np.isfinite(p).all(): raise ValueError('Invalid fold probabilities')
            oof[val]=p;scores.append(float(average_precision_score(y[val],p)))
        if not np.isfinite(oof).all(): raise ValueError('Incomplete out-of-fold coverage')
        mean=float(np.mean(scores));curve.append(dict(parameter=param,mean_fold_ap=mean,fold_ap=scores))
        if best is None or mean>best['mean']:
            best=dict(mean=mean,index=index,parameter=param,oof=oof,fold_ap=scores)
        if observe:observe(dict(stage='cv_candidate',arm=arm,candidate=index,mean_fold_ap=mean))
    model=pipeline(arm,best['parameter'],spec)
    with warnings.catch_warnings():
        warnings.simplefilter('error',ConvergenceWarning)
        model.fit(x,y)
    return model,best,curve


def operating_metrics(y,p):
    if len(np.unique(y))!=2 or not np.isfinite(p).all() or np.any((p<0)|(p>1)):
        raise ValueError('Invalid evaluation labels/probabilities')
    # Callers sort grid IDs first, so stable ranking fixes probability ties.
    selected=np.zeros(len(p),bool)
    selected[np.argsort(-p,kind='stable')[:int(np.ceil(.1*len(p)))]]=True
    tp=int(np.sum(selected&(y==1)));fp=int(np.sum(selected&(y==0)));fn=int(np.sum(~selected&(y==1)))
    bins=[]
    for left in np.linspace(0,.9,10):
        keep=(p>=left)&(p<left+.1 if left<.9 else p<=1)
        if keep.any():bins.append(dict(lower=float(left),rows=int(keep.sum()),mean_probability=float(p[keep].mean()),positive_fraction=float(y[keep].mean())))
    return dict(rows=len(y),positives=int(y.sum()),prevalence=float(y.mean()),
        average_precision=float(average_precision_score(y,p)),roc_auc=float(roc_auc_score(y,p)),
        brier=float(brier_score_loss(y,p)),flagged=int(selected.sum()),
        precision=tp/(tp+fp),recall=tp/(tp+fn),tp=tp,fp=fp,fn=fn,tn=int(np.sum(~selected&(y==0))),
        operating_rule='top10percent_research_capacity',calibration=bins)


def bootstrap(y,probabilities,grids,spec):
    xy=(np.asarray([indices(g) for g in grids])+.5)*500
    report=[]
    arms=list(probabilities)
    for size in spec['bootstrap']['block_scales_m']:
        blocks,inverse=np.unique(np.floor(xy/size).astype(int),axis=0,return_inverse=True)
        if len(blocks)<5:raise ValueError('Insufficient geographic blocks')
        rng=np.random.default_rng(spec['bootstrap']['seed']);draws=[]
        for _ in range(spec['bootstrap']['replicates']):
            w=np.bincount(rng.integers(len(blocks),size=len(blocks)),minlength=len(blocks))[inverse]
            if np.sum(w*y)==0 or np.sum(w*(1-y))==0:continue
            draws.append([average_precision_score(y,probabilities[a],sample_weight=w) for a in arms])
        if len(draws)<spec['bootstrap']['minimum_valid_fraction']*spec['bootstrap']['replicates']:
            raise ValueError('Too many undefined geographic bootstrap draws')
        draws=np.asarray(draws);c=arms.index('C');contrasts={}
        for other in ('A','B','B_tree'):
            d=draws[:,c]-draws[:,arms.index(other)]
            point=average_precision_score(y,probabilities['C'])-average_precision_score(y,probabilities[other])
            contrasts['C_minus_'+other]=dict(estimate=float(point),interval_95=np.quantile(d,[.025,.975]).tolist())
        report.append(dict(block_m=size,occupied_blocks=len(blocks),valid_replicates=len(draws),contrasts=contrasts))
    return report


def evaluate(cohort,embeddings,spec,observe=None):
    vector_maps={}
    coverage=[]
    for year,data in embeddings.items():
        maps={str(data['grids'][ci]):data['vectors'][j] for j,ci in enumerate(data['cell_indices'])}
        vector_maps[year]=maps
        part=cohort.loc[cohort.start_epoch.eq(year)]
        common=part.issued&part.grid_id.isin(maps)
        coverage.append(dict(epoch=year,candidates=len(part),issued=int(part.issued.sum()),scorable=int(part.scorable.sum()),
                             clay_accepted_issued=int(common.sum()),clay_abstained_issued=int((part.issued&~common).sum())))
    frames={year:cohort.loc[cohort.start_epoch.eq(year)&cohort.issued&cohort.scorable&cohort.grid_id.isin(vector_maps[year])]
                      .sort_values('grid_id').reset_index(drop=True) for year in (2018,2020)}
    train,dev=frames[2018],frames[2020]
    if len(train)<500 or len(dev)<500:raise ValueError('Insufficient matched population')
    folds,assigned=memberships(train,set(cohort.grid_id),spec)
    matrices={}
    for year,frame in frames.items():
        matrices[year]=dict(A=frame[MEANS].to_numpy(float),B=frame[MEANS+STATE].to_numpy(float),
            B_tree=frame[MEANS+STATE].to_numpy(float),C=np.stack([vector_maps[year][g] for g in frame.grid_id]).astype(float))
    ytrain=train.growth_label.to_numpy(int);ydev=dev.growth_label.to_numpy(int)
    models,bests,metrics,curves,probs={},{},{},{},{}
    for arm in ('A','B','B_tree','C'):
        model,best,curve=select(arm,matrices[2018][arm],ytrain,folds,spec,observe)
        p=model.predict_proba(matrices[2020][arm])[:,1]
        models[arm]=model;bests[arm]={k:v for k,v in best.items() if k!='oof'}
        metrics[arm]=operating_metrics(ydev,p);curves[arm]=curve;probs[arm]=p
    uncertainty=bootstrap(ydev,probs,dev.grid_id.tolist(),spec)
    passes=[]
    for other in ('A','B','B_tree'):
        passes.append(bests['C']['mean']>bests[other]['mean'])
        for scale in uncertainty:
            d=scale['contrasts']['C_minus_'+other]
            passes.append(d['estimate']>=spec['minimum_research_AP_gain'] and d['interval_95'][0]>0)
    conclusion='clay_added_value_established_in_exploratory_screen' if all(passes) else 'clay_added_value_not_established_in_prespecified_screen'
    predictions=dev[['row_id','grid_id','start_epoch','end_epoch','growth_label']].copy()
    for arm,p in probs.items():predictions[arm+'_probability']=p
    sensitivity={}
    for arm in ('A','B','B_tree'):
        a=cohort.loc[cohort.start_epoch.eq(2018)&cohort.issued&cohort.scorable].sort_values('grid_id')
        b=cohort.loc[cohort.start_epoch.eq(2020)&cohort.issued&cohort.scorable].sort_values('grid_id')
        cols=MEANS if arm=='A' else MEANS+STATE
        model=pipeline(arm,bests[arm]['parameter'],spec)
        with warnings.catch_warnings():
            warnings.simplefilter('error',ConvergenceWarning);model.fit(a[cols].to_numpy(float),a.growth_label.to_numpy(int))
        sensitivity[arm]=operating_metrics(b.growth_label.to_numpy(int),model.predict_proba(b[cols].to_numpy(float))[:,1])
    folds_report=[dict(fold=i,train_rows=len(a),validation_rows=len(b),train_positives=int(ytrain[a].sum()),
                       validation_positives=int(ytrain[b].sum()),cell_edge_gap_m=1500) for i,(a,b) in enumerate(folds)]
    result=dict(status='controlled_clay_screen_complete',conclusion=conclusion,claim=spec['claim'],
        coverage=coverage,matched_training_rows=len(train),matched_development_rows=len(dev),folds=folds_report,
        selected=bests,search_curves=curves,metrics=metrics,paired_uncertainty=uncertainty,
        full_issued_tabular_sensitivity=sensitivity,sensitivity_hyperparameters='selected on common training folds, not retuned',
        research_minimum_AP_gain=.01,benchmark_archive_scored=False,physical_truth_validated=False,
        confirmatory_improvement_established=False,label_dip_resolved=False)
    return result,predictions,models
