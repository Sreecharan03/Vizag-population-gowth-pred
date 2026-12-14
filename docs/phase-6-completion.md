# Phase 6 completion and user-review gate

Date: **2 December 2026**. Parts 6.1–6.4 are technically complete and scientifically reviewed.
The mandatory user gate remains **pending**. No model training has started.

## Results

| Experiment | Predictors | Training rows | Temporal holdout rows | Extra feature-related drops |
|---|---:|---:|---:|---:|
| E1 satellite-only | 5 | 9,053 | 4,504 | 0 |
| E2 plus population | 7 | 9,053 | 4,504 | 0 |
| E3 plus roads/accessibility | 11 | 9,053 | 4,504 | 0 |
| E4 full, including terrain | 13 | 9,053 | 4,504 | 0 |

All 19,113 Phase 5 transition rows remain represented in the cohort audit. Of these, 13,557
are label-eligible and 5,556 are explicitly excluded under the frozen Phase 5 rules. No label
threshold, source raster or existing table was changed. No imputation, scaling, resampling or
model fitting was performed.

| Transition | Role | Rows | Positive labels | Negative labels |
|---|---|---:|---:|---:|
| 2018→2020 | Training | 4,558 | 884 | 3,674 |
| 2020→2022 | Training | 4,495 | 147 | 4,348 |
| 2022→2024 | Temporal holdout | 4,504 | 746 | 3,758 |

The unique sample key is `(grid_id, start_epoch, end_epoch)`. The same location across time is
intentional; no cell-transition key appears in both temporal splits. All predictors join exactly
to the start epoch. The per-predictor source-epoch audit reports **zero violations**.

## Geographic validation

Five contiguous northing bands use whole 2 km super-grid blocks. Boundaries balance training
record counts, never class values, model scores or holdout labels. A cell has the same fold in
both training transitions. A 500 m geographic gap excludes neighbours from each fold's training
set. The largest/smallest validation-size ratio is **1.2212**, below the unchanged 4.0 cap.

| Fold | Training rows | Validation rows | Validation positives | Buffer-excluded rows |
|---|---:|---:|---:|---:|
| 0 | 7,283 | 1,641 | 186 | 129 |
| 1 | 6,781 | 2,004 | 195 | 268 |
| 2 | 6,837 | 1,965 | 207 | 251 |
| 3 | 7,098 | 1,732 | 182 | 223 |
| 4 | 7,230 | 1,711 | 261 | 112 |

No train/validation cell overlaps were found. Every training sample is a validation sample
exactly once across the five folds. CV memberships are explicit (`train`, `validation`,
`buffer_excluded`); the final temporal holdout has no CV membership.

The 2020→2022 transition remains rare in every spatial validation region: 18/818, 27/990,
35/974, 30/860 and 37/853 positives. These warnings remain in the published report. Later
model evaluation must handle class imbalance without using holdout data for tuning.

![Verified spatial fold assignment](../results/phase6/contract-6.0.0/spatial_folds.png)

## Audit scope and scientific qualifications

Zero source-epoch violations **does not establish historical as-published information
availability**. This is retrospective reference-year research:

- WorldPop R2025A is a later release with historical estimates; this audit does not prove the
  historical vintages of all its underlying covariates.
- OSM uses December 31 snapshots; satellite/Dynamic World products represent January–March.
  Inputs share reference years but not exact within-year cutoffs.
- Frozen Phase 5 labels inherit all-epoch support eligibility, including later data availability.
  This is a research cohort, not a prospective eligibility rule.
- Copernicus terrain is treated as a static physical covariate. The 500 m CV buffer is a
  declared geographic safeguard, not an empirically estimated autocorrelation range.
- Population-growth columns are excluded from these four primary ablations because 2018 has
  no earlier interval and some fractions have undefined denominators. No artificial fill values
  were introduced.

These qualifications are also stored in the production contract. They must accompany later
results. Any stronger as-of-date forecasting claim requires a separate source-vintage design.

## Immutable B2 publication

**18 create-only objects, 4,552,718 bytes**: eight training/holdout tables, spatial-cell and
CV-membership tables, cohort audit, four JSON reports, a CSV summary, a PNG map, and a final
manifest. No current or historical destination version existed before publication.

- Data: `vizag-geoai/v2/derived/datasets/contract-6.0.0/`
- Reports: `vizag-geoai/v2/results/phase6/contract-6.0.0/`
- Manifest: `vizag-geoai/v2/manifests/dataset_assembly_manifest.contract-6.0.0.json`
- Manifest bytes: **38,932**.
- Manifest SHA-256: `b5adc6cc84a1b5507af9e87d794482635bcd66e5e12a8769c0a08ddb4d9baba9`.
- Manifest version: `4_z2250dbc1f968e033a7050713_f105ea3f11ca8cdb0_d20261202_m150653_c005_v0501050_t0011_u01796224013327`.

Each object passed exact-version read-back; the manifest was published last. The manifest
preserves configuration, predictor lists, source identities and implementation fingerprints.
The read-only review independently reloaded pinned sources and compared every published table
and report with a fresh recomputation, including semantic Parquet equality.

## Execution evidence

All compute/tests ran on Modal Python 3.12 in `sankar132095/main`:

- Environment verification: `ap-imuuYo80i29YiEULBoIU31`.
- Zero-write source preflight: `ap-xMrNeN02Qaa6t9itTG67Pe`.
- Initial no-write spatial gate rejection: `ap-Xws3MO8Me6Wj0wpQWLAolD`.
- Corrected zero-write calculation: `ap-cU8kKs48PhFKccnV2KsZ6Y`.
- Production: [ap-y7As7WeRRb3Z6JHYV1pKz5](https://modal.com/apps/sankar132095/main/ap-y7As7WeRRb3Z6JHYV1pKz5).
- Scientific review: [ap-TdS48w1ZQ5grVhMEZwGvej](https://modal.com/apps/sankar132095/main/ap-TdS48w1ZQ5grVhMEZwGvej), zero writes.
- Final regression: [ap-cPUbUqdWS48joKQqQu5ltS](https://modal.com/apps/sankar132095/main/ap-cPUbUqdWS48joKQqQu5ltS): **454 passed**, one existing synthetic all-NaN warning.

Receipts: `results/phase6/contract-6.0.0/{part6-preflight,part6-plan,part6-build,part6-review}.json`.
The local map is decoded from the remote review, not calculated locally. The source tree and
existing files were preserved; nothing was staged, committed, pushed, deleted or overwritten in B2.

## Corrected implementation issue

The first calculation divided northing block rows evenly. The real irregular coastal AOI
produced a 4.055 fold-size ratio, so the declared gate correctly stopped before any B2 write.
The correction balances contiguous whole-block bands by training-record count. It preserves
the original size cap and buffer, and does not use class values or holdout data. Regression tests
verify invariance to class flips and input row order. Details are in `tracking/bugs_and_fixes.md`.

## Gate decision required before Phase 7

Review the split sizes, spatial map, zero-violation scope and qualifications above. The Phase 6
gate is **pending explicit user confirmation**; Phase 7 training has not been authorized by this
completion record. No predictive accuracy is claimed.

**Subsequent gate decision, 2 December 2026:** the Part 7.2 proposal explicitly
included accepting these qualifications. The user replied **"approve 7.2"**,
accepting this gate for proceeding with the frozen satellite-only baseline.
The original B2 Phase 6 manifest remains unchanged as a historical record;
its pending-gate field is superseded by this later user decision. This approval
does not establish historical publication-availability or prediction accuracy.
