# Part 7.2 — satellite-only logistic baseline

## Approval and scope

On 2 December 2026 the user approved the Part 7.2 proposal with **"approve 7.2"**.
The proposal explicitly included accepting the documented Phase 6 review
qualifications. That gate is now accepted for proceeding, not retroactively
rewritten in the original B2 Phase 6 publication. Part 7's result-review gate
remains separate. No Phase 8 execution is authorized by this approval.

One E1 logistic baseline uses only the five Phase 6 satellite predictors. There
is no population, road, elevation or future-label predictor in E1. The runner
uses the shared Part 7.1 framework; no algorithm selection or tuning occurs.

## Exact workload

- Modal Python 3.12, production profile `sankar132095`, environment `main`.
- One worker: 2 requested physical CPU cores, 4 GiB RAM, no GPU; BLAS limited to two threads.
- Five spatial folds and one final fit: **six fits**, no automatic retries.
- Final fit: **9,053** rows, 2018→2020 and 2020→2022; **1,031** positive labels.
- Temporal holdout: **4,504** rows, 2022→2024; **746** positives. It is not opened
  until all six fits finish, and is never used for threshold or parameter selection.
- Seed 42; standardized inputs fitted within each training fold; `C=1`, `lbfgs`,
  `max_iter=2000`, no class weighting; fixed probability threshold 0.5.
- Label threshold remains **10 percentage points of built-fraction change**,
  not the 0.5 probability threshold.

## Inputs and safety

`configs/baseline_training.yaml` pins the Phase 6 manifest's exact version,
38,932-byte size and SHA-256. The manifest pins the E1 training/holdout tables,
spatial cells, CV memberships, leakage report and spatial report. Total source
set: **1,001,634 bytes per complete read**. Additional verification reads are
expected. No raw satellite downloads occur.

Preflight reads **756,648 bytes**, excluding the holdout payload. It checks source
versions/hashes, frozen configuration, training row/label/transition counts,
predictor order, leakage report and reconstructed spatial memberships/statistics.
The metric-gap reconstruction uses the frozen grid, 2 km blocks and 500 m gap.

The storage guard runs before remote work. The application-level B2 API guard
allow reads and version listing; PUT is allowed only for the seven approved keys
and only during the build action. There is no delete/copy API or automatic SDK
retry. Every destination is checked for current/historical versions and delete
markers, both before fitting and before publication. A cooperative Modal Dict
reservation is acquired once before production fitting. An existing reservation
means **stop and inspect**, not reset or rerun. This is cooperative protection
against project runners, not a promise of atomic exclusion of unrelated external
writers.

## Output inventory

Seven create-only objects, maximum **16 MiB combined**:

```text
vizag-geoai/v2/models/contract-7.2.0/E1_logistic_regression/
  model.pkl
  training_metadata.json
vizag-geoai/v2/results/phase7/contract-7.2.0/E1_logistic_regression/
  E1_metrics.json
  spatial_oof_predictions.parquet
  temporal_holdout_predictions.parquet
  scientific_review.json
vizag-geoai/v2/manifests/
  baseline_training_manifest.contract-7.2.0.json
```

The model pickle contains scaler and classifier. Training metadata includes
predictor order, source identities, configuration, parameters, dependency versions,
implementation fingerprints, model state and payload hashes. Each upload is
exact-version read-back verified. The completion manifest is published last.
An error leaves all evidence intact; ambiguous writes are never retried blindly.
The reservation keeps repeated holdout evaluation from happening automatically.

The independent read-only review reopens every output, verifies hashes and rows,
recalculates pooled/per-transition/fold metrics, checks training-only reference
probabilities and reproduces probabilities from saved scaler/linear state. It
does **not** refit the model or unpickle a downloaded model.

## Interpretation

Average precision is primary; trapezoidal PR-AUC is separately named. Report F1,
ROC-AUC, kappa, Brier, confusion matrices and calibration. Compare with training
prevalence/majority references, pooled and per transition. Single-class predictions
or scores worse than a reference are flagged and preserved, not corrected by
looking at holdout results. No strong model-performance claim is made simply
because code ran successfully.

Spatial validation is not forward-chaining temporal validation. Dynamic World
provides proxy labels, not independent field truth. All-epoch cohort eligibility,
within-year timing and unmeasured spatial autocorrelation remain limitations.
Population/OSM/DEM vintage issues concern later multimodal sets, not E1 inputs.
No uncertainty intervals or 2030 forecast validity are established here.

## Execution record

Part 7.2 is **technically complete**, with its adverse scientific findings
retained. The Phase 7 user-review gate remains pending.

| Execution | Evidence |
|---|---|
| Final regression | [ap-ehLERZQR8nDmWLTwqpdPjM](https://modal.com/apps/sankar132095/main/ap-ehLERZQR8nDmWLTwqpdPjM): **503 passed**, one existing synthetic all-NaN warning, 20.74 s |
| Zero-write preflight | [ap-T2MX5gFlWEVer2WkVAHXDY](https://modal.com/apps/sankar132095/main/ap-T2MX5gFlWEVer2WkVAHXDY): 756,648 bytes, no fits or holdout payload read |
| Production | [ap-rcxkdUeqvdPlKGdEN8TRvi](https://modal.com/apps/sankar132095/main/ap-rcxkdUeqvdPlKGdEN8TRvi): six fits, **seven new B2 objects, 441,432 bytes**, all exact-version read-back verified |
| Independent review | [ap-IwzpfHVfUIAmNve6c72HwK](https://modal.com/apps/sankar132095/main/ap-IwzpfHVfUIAmNve6c72HwK): all six payloads plus completion manifest verified, zero writes/refits/unpickling; saved probabilities and metrics reproduced |

Local control-plane receipts:
`results/phase7/contract-7.2.0/{part7-baseline-preflight,part7-baseline-build,part7-baseline-review}.json`.

Completion manifest: **11,045 bytes**, SHA-256
`caa82594fa001cd66b056c1488bf0d7131d488e1bf88e3cb21e8041e5d0e2714`, version
`4_z2250dbc1f968e033a7050713_f1045698591205e13_d20261202_m180318_c005_v0501034_t0032_u01796234598934`.

No execution errors occurred in Part 7.2. The existing synthetic all-NaN warning
and Modal background-thread shutdown notice are not failed tests. No original
B2 objects were changed; no data or source files were deleted. Nothing was staged,
committed or pushed.

## Measured results — do not mistake majority accuracy for success

| Metric | Spatial OOF, historical training | Temporal holdout 2022→2024 | Holdout training-prevalence reference |
|---|---:|---:|---:|
| Average precision | 0.3700 | 0.2929 | 0.1656 |
| Trapezoidal PR-AUC | 0.3690 | 0.2916 | 0.5828 |
| ROC-AUC | 0.8219 | 0.7084 | 0.5000 |
| F1 at probability 0.5 | 0.1568 | 0.0184 | 0.0000 |
| Cohen's kappa | 0.1271 | 0.0124 | 0.0000 |
| Brier, lower is better | 0.0843 | **0.1450** | **0.1409** |
| Balanced accuracy | 0.5407 | 0.5038 | 0.5000 |

Average precision is the primary PR summary. Trapezoidal PR-AUC can be inflated
by interpolation for a constant score (as the reference column demonstrates);
it must not be substituted for average precision or interpreted as useful
ranking for that constant predictor.

The holdout confusion matrix is **TN 3,751; FP 7; FN 739; TP 7**. Only **14**
cells were predicted positive. Precision is 50%, but growth recall is only
**0.94% (7/746)**. Overall accuracy **83.44%** is exactly equal to always
predicting no growth. The ranking has signal, but the frozen classifier detects
very little growth and its probability error is worse than a constant
training-prevalence predictor. This is **not a forecast-ready model**.

Calibration also shows underprediction: among 3,976 holdout rows with predicted
probability below 0.1, the mean predicted probability is 3.36%, while 14.51%
actually have positive proxy labels. Calibration ECE is 0.1154. These findings
do not, by themselves, establish a single cause or justify changing the holdout
threshold after inspecting results.

Per-transition spatial results must not be hidden by the pooled score:

| Transition | Rows / positives | Average precision | ROC-AUC | F1 at 0.5 |
|---|---:|---:|---:|---:|
| 2018→2020 | 4,558 / 884 | 0.4186 | 0.7708 | 0.1798 |
| 2020→2022 | 4,495 / 147 | 0.0611 | 0.6769 | **0.0000** |

OOF constant references are learned separately inside each fold; their pooled
ranking score need not equal the full cohort's prevalence because the constant
can differ across folds. The temporal reference is a single training-derived
constant, so its average precision equals holdout prevalence.

## Gate and next action

Review this baseline as an honest E1 reference, not a successful deployed growth
detector. No threshold, class weighting, calibrator or label rule was changed
after holdout evaluation. The Phase 7 gate needs the user's decision before
Phase 8. Any improvement proposal must select settings using training-only
validation; the already-viewed holdout must not become an optimisation target.
No Git staging, commits, pushes, deletes or overwrites are authorized in this part.

Approved estimate: 5–10 minutes execution, roughly US$0.01–$0.05 Modal compute,
excluding preparation and storage/API charges; estimate rather than billing cap.
Reference: [Modal published pricing](https://modal.com/pricing), checked 2 December 2026.
