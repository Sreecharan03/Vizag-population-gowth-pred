"""Offline descriptive diagnosis of the completed screen, never a model search."""
import hashlib
import io
import json
import os
from pathlib import Path

import modal

if modal.is_local() and (os.environ.get('MODAL_PROFILE'), os.environ.get('MODAL_ENVIRONMENT')) != ('sankar132095', 'main'):
    raise PermissionError('Explicit sankar132095/main required')
ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'results/scientific_design_review'
OUT = BASE / 'temporal-target-diagnostic-1.0.0'
ASSETS = {
    'cohort': BASE / 'clay-screen-1.0.0/metadata-attempt-1/cohort.parquet',
    'fit': BASE / 'clay-screen-1.0.1/fit-attempt-1/receipt.json',
    'predictions': BASE / 'clay-screen-1.0.1/fit-attempt-1/development_predictions.csv',
    'extraction': BASE / 'clay-screen-1.0.1/embeddings-attempt-1/receipt.json',
    '2018': BASE / 'clay-screen-1.0.1/embeddings-attempt-1/2018.npz',
    '2020': BASE / 'clay-screen-1.0.1/embeddings-attempt-1/2020.npz',
}
image = modal.Image.from_id('im-bIzofzJB5k7VyljaQk3cDm')
for name, path in ASSETS.items():
    image = image.add_local_file(str(path), '/opt/temporal-diagnosis/' + name, copy=True)
app = modal.App('vizag-offline-temporal-target-diagnosis', image=image)


@app.function(cpu=2, memory=8192, timeout=600, retries=0)
def diagnose(pins):
    import numpy as np
    import pandas as pd
    from sklearn.metrics import average_precision_score
    from src.models.clay_environment import deny_outbound_requests

    def require(value, message):
        if not value:
            raise ValueError(message)

    def summary(values):
        a = np.asarray(values, dtype=float)
        finite = a[np.isfinite(a)]
        return dict(rows=len(a), missing=int((~np.isfinite(a)).sum()),
                    mean=float(finite.mean()) if len(finite) else None,
                    quantiles=dict(zip(('min', 'q05', 'q25', 'median', 'q75', 'q95', 'max'),
                                       np.quantile(finite, [0, .05, .25, .5, .75, .95, 1]).tolist())) if len(finite) else None)

    def labels(frame):
        y = frame.growth_label.to_numpy(int)
        delta = frame.built_fraction_t2.to_numpy() - frame.built_fraction_t1.to_numpy()
        return dict(rows=len(frame), positives=int(y.sum()), prevalence=float(y.mean()),
                    start_built=summary(frame.built_fraction_t1), end_built=summary(frame.built_fraction_t2),
                    change=summary(delta), declines_at_least_10pp=int((delta <= -.1).sum()),
                    within_2pp_of_growth_threshold=int(((delta >= .08) & (delta < .12)).sum()))

    result = dict(status='failed', model_fits=0, b2_requests=0, checkpoint_requests=0,
                  exposed_benchmark_scored=False, input_hashes=pins)
    try:
        with deny_outbound_requests() as attempts:
            bodies = {n: Path('/opt/temporal-diagnosis', n).read_bytes() for n in ASSETS}
            require(all(hashlib.sha256(b).hexdigest() == pins[n] for n, b in bodies.items()), 'input hash drift')
            require(pins['cohort'] == 'bc0caff927bd4591c8c17d716da1cd779625ef8ac03331bde4cd7cca103784f4', 'frozen cohort')
            fit = json.loads(bodies['fit'])
            require(fit['status'] == 'controlled_clay_screen_complete', 'fit incomplete')
            df = pd.read_parquet(io.BytesIO(bodies['cohort']))
            pred = pd.read_csv(io.BytesIO(bodies['predictions']), float_precision='round_trip')
            require(set(df.start_epoch) == {2018, 2020} and df.end_epoch.eq(df.start_epoch + 2).all(), 'period drift')
            require(not df.duplicated(['grid_id', 'start_epoch']).any(), 'duplicate keys')
            means = [n + '_filtered_mean' for n in ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')]
            support = [n + '_usable_fraction_of_aoi_pixels' for n in ('ndvi', 'ndbi', 'ndwi', 'mndwi', 'bsi')]
            fields = means + support + ['built_fraction_t1', 'water_fraction_t1', 'elevation_mean_m',
                                       'slope_mean_degrees', 'neighbour_built_mean', 'neighbour_built_std']
            frames = {}; populations = {}; accepted_ids = {}
            for year in (2018, 2020):
                part = df.loc[df.start_epoch.eq(year)]
                data = dict(np.load(io.BytesIO(bodies[str(year)]), allow_pickle=False))
                accepted_ids[year] = set(data['grids'][data['cell_indices']])
                issued = part.loc[part.issued & part.scorable]
                common = issued.loc[issued.grid_id.isin(accepted_ids[year])].sort_values('grid_id')
                excluded = issued.loc[~issued.grid_id.isin(accepted_ids[year])]
                require(len(common) == fit['matched_training_rows' if year == 2018 else 'matched_development_rows'], 'cohort alignment')
                require(np.array_equal(common.growth_label.to_numpy(int),
                                       (common.built_fraction_t2-common.built_fraction_t1).ge(.1).to_numpy(int)), 'target predicate')
                frames[year] = common
                populations[str(year)] = dict(issued=labels(issued), matched=labels(common),
                                             abstained=labels(excluded),
                                             feature_summary={c: summary(common[c]) for c in fields},
                                             accepted_dates=summary(data['accepted_dates']))
            train, dev = frames[2018], frames[2020]
            require(pred.row_id.tolist() == dev.row_id.tolist() and
                    np.array_equal(pred.growth_label, dev.growth_label), 'prediction alignment')
            # Fixed-membership comparison: descriptive only, never a prospective cohort.
            intersection = sorted(set(train.grid_id) & set(dev.grid_id))
            paired = {y: frames[y].set_index('grid_id').loc[intersection] for y in frames}
            shared_2020_diff = np.abs(paired[2018].built_fraction_t2.to_numpy() - paired[2020].built_fraction_t1.to_numpy())
            require(np.isfinite(shared_2020_diff).all() and (shared_2020_diff <= 1e-12).all(), 'shared 2020 built identity')
            # SMD uses only training SD; no transformed feature is fed to a model.
            shift = {}
            for column in fields:
                a, b = train[column].to_numpy(float), dev[column].to_numpy(float)
                a, b = a[np.isfinite(a)], b[np.isfinite(b)]
                sd = float(a.std()) if len(a) else 0
                shift[column] = dict(development_minus_training_mean_in_training_sd=
                                     float((b.mean()-a.mean())/sd) if sd > 0 and len(b) else None)
            ptrain = float(train.growth_label.mean()); y = dev.growth_label.to_numpy(int); pdev = float(y.mean())
            require(0 < ptrain < 1 and 0 < pdev < 1, 'class support')
            # Synthetic metric gates run on Modal, not on the local client.
            require(average_precision_score([0, 1], [0, 1]) == 1, 'perfect AP synthetic')
            require(np.isclose(average_precision_score([0, 0, 0, 1], [.5]*4), .25), 'constant AP synthetic')
            weights = np.where(y == 1, ptrain/pdev, (1-ptrain)/(1-pdev))
            require(np.isclose(np.average(y, weights=weights), ptrain), 'prior reweighting synthetic identity')
            metrics = {}
            for arm in ('A', 'B', 'B_tree', 'C'):
                p = pred[arm+'_probability'].to_numpy(float)
                ap = float(average_precision_score(y, p))
                require(np.isclose(ap, fit['metrics'][arm]['average_precision'], atol=1e-12), 'saved AP identity')
                metrics[arm] = dict(observed_AP=ap, observed_AP_over_prevalence=ap/pdev,
                                   AP_reweighted_to_training_prevalence=float(average_precision_score(y, p, sample_weight=weights)),
                                   mean_predicted_probability=float(p.mean()), observed_positive_fraction=pdev,
                                   brier=float(np.mean((p-y)**2)))
            result.update(status='passed', synthetic_gates_passed=4, populations=populations,
                          fixed_membership=dict(rows=len(intersection), periods={str(y): labels(paired[y]) for y in paired},
                                                shared_2020_max_difference=float(shared_2020_diff.max())),
                          feature_shifts=shift, development_descriptive_metrics=metrics,
                          hindsight_constant_development_prevalence_brier=pdev*(1-pdev),
                          frozen_training_prevalence_constant_brier=float(np.mean((ptrain-y)**2)),
                          interpretation='Descriptive diagnosis only: reweighted AP is not new accuracy, not comparable to mean-fold CV AP, and does not identify the cause of drift. No labels, features, operating rules or models changed.',
                          unresolved=['independent physical construction truth', 'cause of 2022 built-fraction dip',
                                      'confirmatory future-period evaluation', 'pretraining temporal overlap'])
        require(not attempts, 'outbound attempt')
        result['outbound_attempts'] = len(attempts)
    except Exception as exc:
        result.update(status='failed', error_type=type(exc).__name__, message=str(exc))
    return result


@app.local_entrypoint()
def main():
    from src.utils.durable_review import submit_once
    target = OUT / 'attempt-1.json'
    job = OUT / 'attempt-1-job.json'
    if target.exists():
        raise FileExistsError('Preserve existing result')
    pins = {n: hashlib.sha256(p.read_bytes()).hexdigest() for n, p in ASSETS.items()}
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if not job.exists():
        record = submit_once(job, lambda: diagnose.spawn(pins), dict(profile='sankar132095', environment='main',
                                                                   input_hashes=pins, code_hash=code_hash))
    else:
        record = json.loads(job.read_bytes())
    if record['input_hashes'] != pins or record['code_hash'] != code_hash:
        raise ValueError('Reservation drift')
    print(json.dumps(record), flush=True)
    result = modal.FunctionCall.from_id(record['function_call_id']).get()
    raw = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    if len(raw.encode()) > 1048576:
        raise ValueError('Receipt size cap')
    with target.open('x', encoding='utf-8') as stream:
        stream.write(raw)
    print(raw, flush=True)
    if result['status'] != 'passed':
        raise RuntimeError('Diagnostic failed; no retry')
