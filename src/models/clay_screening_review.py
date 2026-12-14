"""Offline lineage and saved-output checks for the controlled Clay screen."""
import copy
import json
import numpy as np
from src.models.clay_screening_features import MEANS,SUPPORT


def lineage(audit,metadata,manifests,cohort):
    identities={r['key']:r for r in audit['audit']['checked_identities']}
    rows=[json.loads(line) for line in manifests['index_manifest'].splitlines() if line]
    if len(rows)!=4 or {r['epoch'] for r in rows}!={2018,2020,2022,2024}:
        raise ValueError('Index manifest epoch set changed')
    for row in rows:
        if row['epoch'] not in (2018,2020):continue
        source=row['source'];pinned=identities[source['key']]
        if any(source[k]!=pinned[k] for k in ('key','bytes','sha256')):
            raise ValueError('Index to composite source binding failed')
        if not row['source_sha256_verified']:raise ValueError('Unverified composite source')
        if len(row['outputs'])!=5:raise ValueError('Index role membership changed')
        for value in row['outputs'].values():
            pinned=identities[value['key']]
            if any(value[k]!=pinned[k] for k in ('bytes','sha256')):
                raise ValueError('Published index output binding failed')
    feature=json.loads(manifests['feature_manifest'])
    aggregation=json.loads(manifests['aggregation_manifest'])
    feature_source=next(r for r in metadata['small_reads'] if r['key'].endswith('assembled_cell_epoch_features.parquet'))
    expected=next(r for r in feature['outputs'] if r['key']==feature_source['key'])
    if expected['bytes']!=feature_source['bytes'] or expected['sha256']!=metadata['controls']['features']['sha256']:
        raise ValueError('Assembled table manifest binding failed')
    for role in ('satellite','terrain'):
        source=feature['sources'][role]
        target=next(r for r in aggregation['outputs'] if r['key']==source['key'])
        if any(source[k]!=target[k] for k in ('key','bytes','sha256','version_id')):
            raise ValueError('Assembly to aggregation output binding failed')
    if len(cohort)!=12742 or cohort.row_id.duplicated().any() or cohort.grid_id.nunique()!=6371:
        raise ValueError('Cohort schema/count/uniqueness failed')
    for column in ['aoi_fraction',*SUPPORT,'built_fraction_t1','built_fraction_t2','water_fraction_t1']:
        values=cohort[column].dropna()
        if not np.isfinite(values).all() or not values.between(0,1).all():
            raise ValueError('Invalid fraction '+column)
    for column in MEANS:
        values=cohort[column].dropna()
        if not np.isfinite(values).all() or not values.between(-1,1).all():
            raise ValueError('Invalid index '+column)
    for column in ['elevation_mean_m','slope_mean_degrees','neighbour_built_mean','neighbour_built_std']:
        if not np.isfinite(cohort[column].dropna()).all():raise ValueError('Nonfinite context feature')
    if not cohort.slope_mean_degrees.dropna().between(0,90).all():raise ValueError('Invalid slope')
    selected=cohort.loc[cohort.scorable]
    expected=(selected.built_fraction_t2-selected.built_fraction_t1).ge(.10).astype(int)
    if not np.array_equal(selected.growth_label.to_numpy(int),expected):raise ValueError('Target mismatch')
    return dict(status='passed',source_composite_bindings=2,index_output_bindings=10,
        assembly_input_bindings=2,cohort_rows=len(cohort),unique_cells=6371,
        qualification='Manifests bind composite-to-index and aggregation-output-to-assembly. Aggregation manifest does not itself record its index inputs; historical execution configuration is supporting evidence, not a new pixel recomputation.')


def artifact_review(cohort,vectors,qc):
    reports=[]
    if qc.duplicated(['epoch','grid_id','date_index']).any():raise ValueError('Duplicate date QC')
    for year,data in vectors.items():
        grids=data['grids'];eligible=data['eligible'];ci=data['cell_indices'];x=data['vectors']
        if (len(set(grids))!=len(grids) or eligible.dtype!=bool or x.dtype!=np.float32
                or x.shape!=(len(ci),2048) or not np.isfinite(x).all()
                or not np.array_equal(ci,np.flatnonzero(eligible))
                or not np.array_equal(eligible,data['accepted_dates']>=4)):
            raise ValueError('Embedding numeric schema failed')
        part=qc.loc[qc.epoch.eq(year)]
        if len(part)!=len(grids)*8:raise ValueError('Incomplete cell-date QC')
        counts=part.groupby('grid_id').accepted.sum().reindex(grids).to_numpy()
        if not np.array_equal(counts,data['accepted_dates']):raise ValueError('Accepted-date count mismatch')
        expected=(part.core_invalid<=125)&(part.context_invalid<=.05*(128*128-2500))
        if not np.array_equal(part.accepted,expected):raise ValueError('QC acceptance policy mismatch')
        issued=cohort.loc[cohort.start_epoch.eq(year)&cohort.issued,'grid_id']
        if not set(issued)<=set(grids):raise ValueError('Issued cell missing from QC')
        scored=cohort.loc[cohort.start_epoch.eq(year)&cohort.scorable]
        common=scored.grid_id.isin(grids[ci])
        reports.append(dict(epoch=year,encoded_cells=len(x),issued_cells=len(issued),
             accepted_issued=int(issued.isin(grids[ci]).sum()),qc_rows=len(part),
             issued_scorable_positives=int(scored.growth_label.sum()),
             accepted_scorable_positives=int(scored.loc[common,'growth_label'].sum()),
             abstained_scorable_positives=int(scored.loc[~common,'growth_label'].sum())))
    return dict(status='passed',reports=reports,network_requests=0,model_fits=0)
