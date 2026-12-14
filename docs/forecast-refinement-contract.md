# Forecast refinement: target, inputs and evaluation

**Later 13 December delegated execution:** [controlled Clay screen](clay-controlled-screen.md)
records the new exact exploratory train2018→20/develop2020→22 scope and frozen
decision rule. Latest user authority supersedes the earlier metadata-only
proposal boundary, not the target or preservation rules. Tests/GPU/metadata and
offline lineage gates passed; acquisition/extraction running. No accuracy claim
before measured matched results, no exposed-benchmark tuning or replacement.

**13 December addendum:** [2018 source admission proposal](clay-2018-source-admission-proposal.md)
records the completed offline inventory (67Modaltests) and exact, not-yet-approved
metadata scope. Historical source pins exist; no2018Clayreal-pixel acceptance,
embedding batch, new fit or predictive gain is established. Existing cohorts,
labels, baseline and exposed benchmark are not replaced by this planning step.

**9 December 2026 specification addendum:**
[Clay compatibility and label-diagnosis contract](clay-compatibility-and-label-diagnosis.md)
defines the next research adapter and diagnosis stages. This adds no training
approval and changes no target, baseline or exposed-benchmark artifacts.

## Completed spatial uncertainty check - 8 December 2026

Modal app `ap-gw0J7Tu6PBCoyrMYNnP4va`, call
`fc-01M9AAW9AQVJCKNR5Y5PFSMB6X`, completed. All 2,000 replicates per scale
were valid for every reported metric. Saved benchmark point estimates were
reproduced to 1e-12 tolerance. No B2 reads/writes, model fits or tuning.

| Tree minus logistic | Observed difference | 95% interval: 2 km / 347 blocks | 95% interval: 5 km / 70 blocks |
|---|---:|---:|---:|
| Average precision | +0.00755 | -0.00854 to +0.02281 | -0.00936 to +0.02407 |
| Recall, percentage points | +4.02 | +0.50 to +7.52 | -0.65 to +7.85 |
| Precision, percentage points | +1.68 | -2.35 to +5.79 | -2.05 to +5.57 |
| Brier (positive is worse) | +0.00047 | -0.00137 to +0.00228 | -0.00149 to +0.00264 |

**Conclusion:** no robust overall superiority is established by this diagnostic.
The primary AP interval includes zero at both scales, as do precision and Brier
differences. The recall interval excludes zero for 2 km but includes zero for
5 km: evidence is sensitive to the assumed geographic dependence scale.
This does not prove equivalence or prove that no improvement exists. It means
the observed modest gain is insufficient evidence for a reliable upgrade.
Do not cherry-pick the 2 km recall result; retain both prespecified scales.

Tree recall uncertainty is 19.14%-26.76% at 2 km and 18.72%-27.89% at 5 km.
Tree precision uncertainty is 27.36%-36.66% and 27.00%-37.13%, respectively.
These approximate intervals are conditional on fixed predictions and proxy
labels, not confidence bounds on true physical construction or future years.
Existing weak absolute performance and label limitations still bar deployment.
Phase 8 remains paused. Next work should diagnose temporal label-rate shift
and feature/label errors before proposing further model changes; no such new
experiment was run during this step.

Evidence: `results/scientific_design_review/proxy-1.0.0/spatial-uncertainty/`
contains `receipt.json` and `block-errors.csv` (417 block records across both
scales, 18,981 bytes). Block CSV SHA256:
`e4fbb97366146c1dce07a283795aefb3b8aaa79b01f7345a8e0a32468b10b00c`.
631 tests passed on Modal (two existing fixture warnings, 39.87 seconds), app
`ap-iS3vzFmUN0GOdlzatcSyOR`. No commit or push. Earlier pending spatial-gate
statements below are historical; the geographic bootstrap is now completed,
but spatially held-out model fitting was not performed.

## Spatial uncertainty protocol - 8 December 2026

Approved inference-output diagnostic only. The exact saved benchmark CSV and
receipt are hash-pinned and sent to Modal; no B2 reads, secrets, model loading,
fits or threshold tuning. Grid IDs are decoded using the existing EPSG:32644,
500 m, zero-anchor contract. Primary blocks are the existing 2 km blocks;
5 km blocks provide a prespecified sensitivity check, not outcome-driven choice.
For each scale, sample the occupied blocks uniformly with replacement, retaining
all cells in each sampled block; use the same multiplicities for both models.
Recompute pooled cell-weighted metrics, not averages of per-block ratios.

Use 2,000 replicates, seed 42, and 2.5/97.5 percentile endpoints for fixed-model
AP, recall, precision, Brier and paired tree-minus-logistic differences. Skip
undefined statistics explicitly and fail if fewer than 95% of draws remain.
Report occupied-block counts and save block-level TP/FP/FN, cell counts,
positive counts and metric grid bounds. No unverified neighbourhood names.
The pairing/percentile principles follow the
[SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html);
our sampling unit is a geographic block, not an individual row.

Intervals are approximate geographic-resampling diagnostics conditional on
these saved models, proxy labels, grid origin and block scales. Inter-block
dependence may remain; these are not validated future-city confidence bounds,
training uncertainty, independent label validation or multiplicity-adjusted
significance tests. Do not select a model, block scale or threshold based on
these intervals. Reproduce saved benchmark point estimates as a validation gate.

Modal budget: 2 CPUs / 4 GiB, 300-second timeout, no retries, expected 1-3
minutes plus startup. Small CPU-only workload, no GPU/storage transfer charges
from B2; actual Modal charges depend on runtime. New local block CSV/receipt
capped at 1 MiB; create-only job reservation prevents duplicate submission.
One initial Windows wildcard file search failed without changing state;
corrected `rg` search found `src/grid/build_grid.py` and zero-anchor config.

## Completed frozen benchmark - 8 December 2026

Modal app `ap-gTXCbfEbJmJUk45opxakoS`, call
`fc-01M9AAGRJ90RCDE19S4VW2F3B0`, completed the authorized evaluation with zero
fits and zero B2 writes. All 4,513 issued 2022-2024 rows were scorable; 746 had
positive proxy labels (16.53%). The worker read 4,015,559 pinned bytes and used
the exact saved estimators, library versions and development-selected cutoffs.

| Benchmark metric | Logistic comparator | Selected boosted trees |
|---|---:|---:|
| Frozen probability cutoff | 0.15 | 0.15 |
| Average precision | 0.275247 | 0.282794 |
| ROC AUC | 0.700409 | 0.700108 |
| Precision | 30.41% | 32.09% |
| Recall | 19.03% | 23.06% |
| F1 | 0.234130 | 0.268331 |
| True positives / false negatives | 142 / 604 | 172 / 574 |
| False positives / true negatives | 325 / 3442 | 364 / 3403 |
| Brier score (lower better) | 0.142002 | 0.142469 |

**Decision: do not promote to deployment or resume Phase 8.** Trees have a
modest observed AP gain (0.007547), find 30 additional positives, and produce
39 additional false positives versus matched logistic. They miss 574 of 746
positives. Brier is worse than both logistic and the frozen training-prevalence
constant (0.138777). The constant AP is 0.165300. Statistical significance has
not been established; spatially paired uncertainty is still pending.

Tree recall at the unchanged 0.50 default cutoff is only 1.88%. Thus the much
higher recall at 0.15 mainly reflects the disclosed threshold tradeoff, not a
breakthrough algorithm. Do not present this as a clean comparison to the old
0.94%-recall baseline: its training periods and eligibility differ. This check
also uses a previously exposed benchmark, not a pristine holdout.

No threshold or model was selected using these benchmark outcomes. The selected
tree remains frozen, but is not approved for operational use. Physical-growth
label validation remains unresolved. Next scientific gate is spatially paired
uncertainty and error/temporal-shift diagnosis on the saved evidence, not another
threshold sweep on this benchmark or a production batch. Any subsequent model
revision needs an explicitly separated evaluation plan.

Saved predictions: `results/scientific_design_review/proxy-1.0.0/benchmark/benchmark_predictions.csv`
(1,066,688 bytes), SHA256
`9aa33326d351e57ef6c241b9fa4a2b32ffb1ab2b917313e6aa4951dc8b53136e`.
Receipt SHA256:
`be7a5dbe9b845b4c932a30448d75151d6576c752051afa08a0ac12e11c070260`.
Both saved files were hash-checked. Regression app
`ap-5NCvMesdUjJDw3N1cSVWqY`: **628 passed**, two existing fixture warnings,
26.48 seconds. No errors occurred in this evaluation. No commit, push or B2
publication. Earlier pending statements below describe the pre-execution state.

## Frozen benchmark execution protocol - 8 December 2026

User approved the next 2022-2024 check after development results were disclosed.
`proxy_comparison_job.py --action benchmark` verifies the exact development
receipt and fitted-estimator SHA256 identities before submission and again
before remote deserialization. It requires the same NumPy/pandas/scikit-learn
versions and pinned sources. Model selection and both 0.15 probability cutoffs
come only from the saved development receipt. No refit, threshold search,
benchmark-based candidate switching, or data-driven filtering is permitted.

Workload: two inference passes on 4,513 issued/scorable rows, 4,015,559 pinned
B2 read bytes, zero B2 writes, 2 CPUs / 4 GiB, 300-second timeout, no retries.
Expected worker runtime 1-3 minutes plus startup; estimated requested compute
US$0.002-0.006 at previously checked rates (not a billing cap; excludes build,
test and API costs). Create-only local predictions and receipt are capped at
8 MiB combined. A saved Modal call ID permits collection without resubmission.
The benchmark was exposed in prior work; this is not pristine holdout evidence.
Results remain pending until a complete, hash-verified receipt is saved.

## Executed development comparison - 8 December 2026

Modal app `ap-PppF9blMDUq6B4e2UMT8zy`, call
`fc-01M9AA2V3NBD0NB53YZ3PETPW0`, completed successfully. Exactly two fits used
4,566 training rows (2018-2020); evaluation used 4,504 development rows
(2020-2022), including 147 positives (3.264%). Two pinned B2 objects were read
(4,015,559 bytes); no B2 writes. All computation occurred on Modal.

| Development metric | Logistic | Histogram boosted trees |
|---|---:|---:|
| Average precision (selection metric) | 0.060212 | 0.066702 |
| ROC AUC | 0.680439 | 0.675120 |
| Brier score (lower better) | 0.038239 | 0.038314 |
| Recall at fixed 0.50 probability cutoff | 2.04% | 2.04% |
| Development-selected probability cutoff | 0.15 | 0.15 |
| Precision at selected cutoff | 7.26% | 7.34% |
| Recall at selected cutoff | 24.49% | 25.85% |
| F1 at selected cutoff | 0.111975 | 0.114286 |
| True positives / false negatives | 36 / 111 | 38 / 109 |
| False positives / true negatives | 460 / 3897 | 480 / 3877 |

**Interpretation:** boosted trees win the prespecified development AP comparison,
but the absolute AP gain is only 0.006490; ROC AUC and Brier are slightly worse.
At its selected cutoff, the tree flags 518 cells, of which only 38 are positive.
This is not a deployment-quality result or proof of improvement over the old
0.94%-recall benchmark, which used a different period and training setup.
Most recall increase versus 0.50 comes from lowering the decision cutoff, not
from a large advantage of trees over logistic. The target remains a >=0.10
built-fraction change; the 0.15 probability cutoff is a different quantity.

Training prevalence was 19.36%, versus 3.26% on development: substantial temporal
label-rate shift is observed, but its physical versus measurement cause is not
established. The training-prevalence constant has AP 0.032638 and Brier 0.057483.
Threshold selection and model choice use development outcomes, so the reported
selected scores are optimistic. No additional tuning is justified by these
results alone. Physical labels and spatial robustness remain unresolved.

**Frozen next evaluation:** saved histogram boosted trees at probability 0.15;
retain saved logistic at its own development-selected 0.15 as comparator.
Do not refit or retune before a separate 2022-2024 evaluation. This benchmark
was previously exposed, so it must never be described as a pristine holdout.
It has not been scored by this experiment. Phase 8 remains paused.

Evidence: `results/scientific_design_review/proxy-1.0.0/development/` contains
the receipt, 966,705-byte predictions CSV and 361,839-byte fitted-estimator file.
Both artifact hashes were verified after saving. Receipt SHA256:
`50124c5b73fb52eaaf9c6f283b6410e8cb3864c02ebb1ace128555aa804e5b05`.
Estimator SHA256:
`ff2d1725f84373ca15e49b926241080d77edd0e57c6abaadccbeac55414e1cd7`.
Never unpickle untrusted artifacts. Runtime versions are saved in the receipt.
Modal regression `ap-noraClHS6ePADMr6AMgsOk`: **627 passed**, two existing
fixture warnings, 28.55 seconds. No staging, commit, push or B2 publication.

## Fast-route implementation update — 7 December 2026

Following the user's request to proceed with the recommended fast next step,
`src/models/proxy_comparison.py` implements a separate research comparison.
This does not replace published datasets or authorize operational forecasts.
The individual-date review is now complete; the earlier pending ledger below
is historical. Physical-growth validation is still unresolved.

- Keep the five E1 satellite means and the unchanged >=0.10 built-fraction
  change rule. Start-year built fraction is an eligibility input only, not an
  added model predictor. No roads, population, terrain or end-year predictors.
- Recompute eligibility from start-year AOI presence, >=50% usable support for
  every satellite index, finite index means, available start built/water
  evidence, start built fraction <90% and start water fraction <50%.
  Do not reuse the all-epoch/terrain `model_eligible_cell` flag.
- Retain every candidate. Mark predictions as issued using start-time rules;
  mark issued rows scorable separately using available endpoint built evidence.
  Negative changes stay label zero. No reversal removal or target redefinition.
- Fast first comparison: two fixed fits on 2018-2020; 2020-2022 is development.
  Logistic uses StandardScaler fitted only on training, C=1, lbfgs, max_iter=2000.
  One histogram-boosted-tree model uses 200 iterations, learning_rate=0.05,
  15 leaves maximum, min_samples_leaf=30, L2=1, seed=42, no early stopping.
  These are conservative fixed settings, not empirically optimal parameters.
  No search, GPU, new imagery, TabPFN, deep learning, weighting or final refit.
- Compare average precision against same-cohort logistic and training-prevalence
  references. Report precision, recall, confusion matrix and Brier/calibration.
  Both models also receive a development-only research threshold: maximum F1
  over 19 fixed thresholds 0.05-0.95; ties choose the higher threshold. This is
  a disclosed research convention, not an approved operational tradeoff.
  Selected development F1 is optimistic and must be labelled accordingly.
- The implementation deliberately leaves 2022-2024 unscored. Freeze the selected
  candidate and threshold in a receipt before a separate benchmark evaluation.
  This remains a previously exposed benchmark, never a pristine new holdout.
  Spatial robustness and paired block uncertainty remain required before any
  promotion claim; this initial fixed-fit screen does not replace those gates.

The tree implementation uses the existing scikit-learn dependency; disabling
early stopping avoids an implicit random validation split. See the
[official estimator documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html).

`proxy_comparison_job.py` exposes separate preflight and development actions:
4,015,559 bytes per action, two exact-version/hash-checked B2 GETs, no retries,
2 CPU / 4 GiB, 300-second timeout, no B2 writes. Expected runtime 1-3 minutes
plus image startup; requested CPU/RAM compute is approximately US$0.002-0.006
at the previously checked rates, excluding builds/tests/API charges and not a
billing cap. Preflight saves a create-only receipt (maximum 1 MiB) at
`results/scientific_design_review/proxy-1.0.0/cohort-preflight.json`.
Development performs exactly two fits, saves the call ID before collection,
and returns create-only predictions, fitted estimators and a selection receipt
(8 MiB total cap). It never scores the benchmark or writes to B2. Detached
submission allows collection of the same call after a client interruption.

Tests include future-support independence, endpoint absence without withdrawal
of issued predictions, negative-change retention, invalid-source rejection,
deterministic threshold selection and invariance to benchmark-target changes.
The results and test run will be recorded after execution; implementation alone
does not establish better predictions.

Regression completed on Modal: **626 passed**, two existing warnings, 29.79
seconds; app `ap-DgtqBL7y58u5yvwgnxiyZN`. The earlier path-checker collision and
its fix are retained in `tracking/bugs_and_fixes.md`. New production-data
preflight app: `ap-e7MjLzzbYjYNhVN3ZelnFS`; its saved receipt confirms completion:
4,566 issued/scorable training rows, 4,504 development rows and 4,513 benchmark
rows. Each period has 6,371 candidates; no issued rows lack endpoint evidence.
No fits or B2 writes occurred during preflight.

---

Prepared 7 December 2026 from saved audit evidence. **Design completed for review; not an executed experiment or an approved replacement for published contracts.** Phase 8 remains paused. This document narrows claims rather than retroactively changing results.

## 1. The task in plain language

Use information from the start of a two-year period to predict which 500 m cells will show at least a ten-percentage-point increase in the Dynamic World built-class fraction by the end. This is currently **forecasting a satellite-derived proxy**, not independently verified building construction or population growth.

Proposed measurement cutoff: 31 March of the start year, after the January–March observation window. The cutoff describes acquisition dates only. A real operational issue date must additionally follow source publication, ingestion and processing; those historical availability dates have not been proven. Therefore existing data support a retrospective acquisition-time experiment, not a strict historical as-published backtest.

Keep the frozen definition: `y = 1 if BF(end) - BF(start) >= 0.10`, otherwise zero for eligible labelled rows. Do not confuse this with the model's probability cutoff. Keep unsupported/ambiguous cases visible. No conversion of negative changes to missing values or automatic removal of reversals.

The validated horizon must remain two years. The configured 2030 output is six years after 2024 and cannot be justified by these two-year experiments. Neither chaining predictions nor renaming probabilities resolves that gap.

## 2. Input policy for the proposed experiment

| Input | Proposed treatment | Reason / required check |
|---|---|---|
| Five start-year satellite index means | Retain as the common baseline feature set | Already used by E1; reproduce source joins and masks |
| Start-year built fraction | Separate proposed ablation, not silently added | Available before the endpoint under the retrospective cutoff; shared measurement error with the target can create artefacts |
| Start-year neighbouring built fraction | Later separate ablation only | Define radius and edge support before computation; audit overlapping footprints and validation gaps |
| End-year imagery, built fraction, support or change | Labels/evaluation only, never model inputs | Contains information from the future |
| December 31 OSM snapshots for the same start year | Exclude from March-end experiment | Audit measured a 275-day look-ahead; later or new snapshots require a new contract |
| WorldPop R2025A historical rasters | Exclude from strict historical availability claims | Retrospective release; underlying covariate availability unverified |
| Terrain | Defer contextual ablation | Static terrain assumption and source-vintage limitations must be explicit |

Do not shift the cutoff to December merely to include roads: that changes the target lead time. Do not retrospectively claim the original E1 failed because of roads or population; neither was an E1 predictor.

### Cohort correction required before a new build

The old label cohort inherits all-epoch support eligibility. Preserve it for reproduction, but do not call it a prospective prediction population. In a new contract, prediction eligibility must depend only on boundary and start-time usable evidence. Endpoint support determines whether that issued prediction can be scored, not whether it would have been issued. Report all issued, scorable and unscorable counts separately, by period and location. Do not restrict every period to the common all-year cohort.

## 3. Label ambiguity: what can actually be completed

Completed: tabular audit, acquisition-date comparison, 12 fixed diagnostic panels, and 36 cell-year numerical reconciliations. Four drop/rebound examples remain unresolved. They are not four established errors.

Next bounded internal check, before any further pixel download:

1. Preserve the same 12 cases, including controls and near-threshold examples. No selection of easier examples.
2. Resolve exact scene-stack and SCL identities from the existing extraction manifest for 2020, 2022 and 2024. SCL is the scene classification layer used to identify cloud/shadow and other surface classes.
3. Plan the compressed TIFF tiles for the stored individual observations and the same footprints. Include masks, headers, versions and read overhead; stop if metadata do not bind the required sources.
4. Present the exact bounded workload, receipt path and runtime/cost before executing it. Do not reuse the previous 350,145,520-byte allowance: it was for different composite products.
5. On Modal, inspect chronological clear observations against masks and fixed displays. Ask whether apparent change persists across dates, rather than appearing only in a seasonal summary. Record unresolved cases, not forced yes/no answers.

This can diagnose internal processing or observation effects, but cannot supply independent truth. The existing independent-reference protocol requires dated reference imagery and qualified interpretation; neither is currently available as a verified project input. An AI coding agent cannot truthfully mark that gate complete.

## 4. Evaluation that acknowledges what has already been seen

All three existing periods have been inspected at least through aggregate evidence. No rearrangement of them creates a pristine new holdout.

| Period | Proposed role | Claim limit |
|---|---|---|
| 2018–2020 | Development training; spatially buffered internal folds | Tune only within these training folds; include fold-specific preprocessing |
| 2020–2022 | Forward-time development stress test | Already audited; useful for temporal robustness, not an untouched confirmation |
| 2022–2024 | Locked, previously exposed benchmark | Report transparently after protocol freeze; no repeated threshold/model selection on it |
| A future or otherwise genuinely unexposed period/region | Potential confirmatory evaluation | Dataset availability, labels, rights, suitability and authority are not yet established |

The proposed forward development split has fewer training examples and only one development transition. Report that limitation. Adding 2020–2022 to a final fit must be predeclared, after candidate and threshold selection; it must not erase the forward-development result. A new region tests geographic transfer, not automatically future temporal transfer.

## 5. Model comparison specification: conditional, not started

Preserve the original logistic model as evidence. A controlled comparison needs newly fitted logistic and constant references on the same newly approved cohort and features as the candidates; comparing scores across changed populations would be misleading.

Candidates remain one boosted-tree implementation and TabPFN. Exact library/checkpoint versions, licence, preprocessing, resource requirements, pretraining limitations and bounded search space must be verified before selection. No automatic custom architecture or broad algorithm sweep.

Predeclare the following before any fit:

- Primary ranking measure: average precision, compared with the constant and logistic references on identical rows.
- Report precision and recall together, plus the full confusion matrix and numbers of predicted positives. More recall from flagging every cell is not success.
- Choose any operating threshold only from development predictions. A useful precision floor or review-capacity limit must come from the intended use; none has been approved, so no arbitrary target is inserted here.
- Report Brier score and reliability summaries. Any probability calibration must use held-out training/development predictions, never benchmark labels.
- Use paired spatial-block uncertainty estimates with a declared block design; do not treat neighbouring cells as independent. Report small-sample/period limitations, including undefined metrics.
- Report each period, not only pooled metrics. No perfect-accuracy promise and no automatic promotion from a better point estimate.

Passing a software test suite proves implementation checks, not these scientific acceptance conditions.

## 6. Completion ledger and remaining decisions

| Work | Current status |
|---|---|
| Existing artifact preservation and evidence identity check | Complete; four local audit receipt hashes rechecked |
| Composite diagnostic review | Complete; findings retained, physical cause unresolved |
| Proposed target, cutoff and feature exclusions | Documented here; not silently applied to production |
| Cohort and evaluation redesign | Specified here; new dataset not built |
| Individual-date mask check | Scope designed; tile/source budget still needs metadata discovery |
| Independent physical label validation | Not complete; requires unavailable verified reference evidence/interpretation |
| Model comparison and forecast approval | Not started; depends on the preceding gates and approved acceptance criterion |

To proceed beyond this design, the user must choose whether to keep independent physical-growth validation as the training prerequisite, or explicitly permit a provisional **proxy-prediction research comparison** while that validation remains unresolved. The latter cannot be presented as validated urban-growth forecasting. This is a change in the scientific claim, not merely a compute-budget decision.

## Evidence

- [Initial audit and temporal findings](scientific-design-review.md)
- [Baseline and confusion matrix](phase-7.2-baseline.md)
- [Completed image review](sentinel-image-review-findings.md)
- [Independent reference protocol](reference-label-validation-protocol.md)

Rechecked local receipt SHA-256 identities (no B2 payload reread):

| Receipt | SHA-256 |
|---|---|
| audit-1.0.0/read-only-audit.json | `84887eafae7143697ded87e3ff01ec39f4b25d6ba67991166e2f9525ee6c0c70` |
| audit-1.1.0/cell-evidence-audit.json | `9dfc3e408f2c4e633fcf5000f19bafd36497a93c3d368af0deca59fc1cdeec4c` |
| review-1.2.0/image-review-plan.json | `ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe` |
| review-1.3.2/patch-review-receipt.json | `3e58be49c6d71717bc3e6395d773f5cbc650af78791453524f2f75d7e265806a` |

This update performed local document/control-plane work only. No source data compute, tests, model fits, B2 writes, Git staging or publication. The latest actual regression remains the prior 602-test Modal run, not a newly executed test.
