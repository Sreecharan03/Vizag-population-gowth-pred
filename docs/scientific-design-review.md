# Scientific-design review — reopened after the E1 baseline

Date: **3 December 2026**. Phase 8 execution is on hold. The published Part 7.2
baseline remains immutable evidence, not a model approved for forecasting.

**6 December follow-up:** the approved four-object cell-evidence audit is complete,
with 547 Modal tests passing and zero B2 writes/model fits. Both categorical and
probability summaries show the 2022 dip; its cause remains unresolved. Astra reviewed
the interpretation. Next is bounded stored-imagery/acquisition-provenance review.
See [execution evidence and findings](sentinel-cell-evidence-audit-proposal.md).

The user approved a step-by-step review of labels, available features and temporal
validation before comparing a strong tabular candidate with TabPFN. An image-based
forecasting experiment remains conditional on data suitability. No model-comparison
or deep-learning training run is authorized by the first audit step.

## Step 1: approved read-only tabular audit

Explicit transfer approval: **"Approve this read-only audit"** on 3 December 2026.

- Compute: Modal Python 3.12, `sankar132095/main`, one worker, 2 requested CPU
  cores, 4 GiB RAM, no GPU, 600-second timeout, zero automatic retries.
- Payload read budget: **4,773,624 bytes**, 10 pinned objects. HTTP/version-list/
  header response overhead is additional; no source imagery or model binary is read.
- Inputs: Phase 6 and baseline manifests; assembled features and their manifest;
  transition labels and their manifest; historical OSM manifest; E1 training,
  frozen CV memberships and spatial-cell tables. Exact identities are resolved
  only through the pinned contracts in `configs/scientific_design_audit.yaml`.
- B2 writes, deletes and copies: **zero**, enforced by an application-level API guard.
- Model fits, calibration fitting, threshold search and label modifications: **zero**.
- Result: a create-only, maximum **1 MiB** local control-plane receipt at
  `results/scientific_design_review/audit-1.0.0/read-only-audit.json`.
- Expected execution: approximately 2–5 minutes, a few US cents of Modal compute,
  excluding preparation/API charges; estimate rather than billing cap. Published
  [Modal pricing](https://modal.com/pricing) checked 3 December 2026.

The source objects are read into Modal memory only. Existing baseline payloads
are checked by exact-version history and SHA metadata/size headers; their payload
hashes are **not** recomputed in this audit. Baseline manifest bytes are hashed.
Small aggregate diagnostics and a bounded list of candidate cell IDs return as
control-plane evidence; no full source table is copied to the local workspace.

## Measurements and safeguards

1. Recheck label construction, source endpoint consistency and frozen 10-point rule.
2. Report positive/negative changes separately for all and eligible cells; compare
   a common eligible cohort descriptively, without redefining the modelling cohort.
3. Identify large rise–drop/drop–rebound trajectories and counts near the label
   threshold. Candidate IDs are diagnostic examples, **not** an unbiased reference
   sample or automatically corrected labels.
4. Describe feature distributions by epoch; check the frozen training table against
   its exact source values and original eligible labels. Report high predictor
   correlations on historical training rows only, without outcome-based selection.
5. Check the known road-length/density rescaling and distinguish approved model
   predictors from the other source columns. Do not automatically drop columns.
6. Reconstruct the frozen spatial memberships. Explicitly retain that the geographic
   gap is not an empirically measured autocorrelation range or a patch-overlap audit.
7. Compare March-end and December-end cutoff scenarios using actual OSM snapshot
   timestamps and the declared satellite window. Do not select a cutoff silently.
8. Record that WorldPop observation/reference years do not prove historical release
   availability, the prior holdout has been viewed, and pooled spatial CV is not
   forward-chaining. No six-year 2030 probability is validated by two-year targets.

## Boundaries of the result

This is a **first, descriptive tabular audit**, not completion of all scientific
validation. It does not inspect raster pixels, Dynamic World confidence/support
rasters or independent reference imagery. It cannot confirm whether a reversal
is genuine demolition, a classifier fluctuation or another observation effect.

A successful run means that the audit executed and preserved evidence. It does
not mean that labels, model design or forecast accuracy have been approved.
Failures stop the run; old objects and partial diagnostic evidence are not deleted.

## Next gates, not yet authorized for execution

1. Review measured audit findings and propose a probability-based independent label
   sample with dated reference imagery, including interpreter uncertainty.
2. Agree a precise forecast cutoff, horizon, evaluation partition and success
   criteria. Any changed data contract must be versioned and explicitly approved.
3. Only then propose a controlled tabular/TabPFN comparison with training-only
   tuning. Existing 2022→2024 results must not drive repeated holdout optimisation.
4. Consider image-based forecasting if spatial information warrants it. A method
   requiring the future image is change detection, not future prediction. Pretrained
   encoder band mapping, resolution, normalization and pretraining provenance need
   an explicit compatibility review.

## Research basis

- [Dynamic World official documentation](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1): probabilistic model outputs, not surveyed ground truth.
- [Land-change accuracy-assessment good practice](https://www.sciencedirect.com/science/article/pii/S0034425714000704): probability sampling and credible reference interpretation.
- [Spatial validation research](https://www.nature.com/articles/s41467-020-18321-y): dependence can inflate random-split estimates.
- [TabPFN small-data research](https://www.nature.com/articles/s41586-024-08328-6): relevant comparator, not proof of suitability under this spatial/temporal shift.
- [Urban Change Forecasting from Satellite Images](https://link.springer.com/article/10.1007/s41064-023-00258-8): distinguishes earlier-image forecasting from two-image change detection.

## Execution evidence

Step 1 is **complete**; the broader scientific review remains open.

- Regression: [ap-lugaJvUNjnDyF8L6eQI7YW](https://modal.com/apps/sankar132095/main/ap-lugaJvUNjnDyF8L6eQI7YW): **520 passed**, one existing synthetic all-NaN warning, **14.40 seconds**. Includes 17 new audit test cases.
- Real read-only audit: [ap-NVmI9KuQZszmDjh9WV8uoD](https://modal.com/apps/sankar132095/main/ap-NVmI9KuQZszmDjh9WV8uoD): **4,773,624 payload bytes**, ten pinned objects, **zero model fits and zero B2 writes**.
- Receipt: `results/scientific_design_review/audit-1.0.0/read-only-audit.json`, **56,173 bytes**, below the 1 MiB cap.
- The baseline manifest's exact bytes/hash and all six baseline output version/size/SHA-metadata headers matched. No baseline output payload was downloaded or changed.
- Frozen training values/labels and reconstructed buffered memberships matched their sources.

The Modal regression and real audit completed without execution errors. A later
local PowerShell command intended only to format the saved feature summaries
failed on pipe syntax. It did not alter or invalidate the receipt; the audit was
not retried. No staging, commit, push, deletion or overwrite was performed.

## Measured findings

### 1. Label-rate variation is not explained solely by eligibility changes

| Transition | Eligible rows | Positive labels | Positive rate | Negative changes, eligible | Drops of at least 10 points, eligible |
|---|---:|---:|---:|---:|---:|
| 2018→2020 | 4,558 | 884 | 19.39% | 688 | 54 |
| 2020→2022 | 4,495 | 147 | 3.27% | **1,983** | **337** |
| 2022→2024, previously viewed benchmark | 4,504 | 746 | 16.56% | 621 | 45 |

All-cell negative-change counts are 795, 2,208 and 712 respectively; these must
not be confused with the eligible-only counts above. The same **4,425** cells
are eligible in all three intervals. Within that fixed comparison cohort,
positive rates remain **18.58%, 3.14%, 16.54%**. Thus changing eligibility is not
the sole explanation for the period differences. The common cohort is diagnostic
only; it is not a proposed future-informed replacement modelling cohort.

For complete supported cell trajectories, the audit found:

- **258** rise-then-drop cases across 2018→2020→2022.
- **167** drop-then-rebound cases across 2020→2022→2024.

Each leg has magnitude at least 0.10. These counts cover all supported trajectories,
not only the common eligible subset. They are not confirmed demolition, reconstruction
or classification errors. The receipt contains a bounded set of candidate IDs for
inspection; these examples are not a probability-based validation sample.

Among eligible cells, 173, 59 and 174 respectively have estimated change within
one percentage point of the 10-point threshold. No threshold was changed.

The unweighted mean supported-cell built fraction is 0.1632 in 2018, 0.1994 in
2020, 0.1901 in 2022 and 0.2210 in 2024. These are **not area-weighted city built-up
percentages**. They reinforce the need to inspect the 2020–2022 difference, not
to infer a physical cause without reference evidence.

### 2. Predictor count overstates distinct information

- Road density is exactly a rescaling of road length under the fixed cell-area
  denominator: training Spearman correlation **1.0** in both historical epochs.
- Population total/density Spearman correlations are **0.9953** and **0.9960**.
- NDBI/BSI cell-mean correlations are **0.9807** and **0.9884**.
- These correlation calculations use historical training rows only, not target-
  conditioned feature selection. Correlation alone does not mandate dropping a
  variable or prove the cause of poor forecasting.
- Existing E1 uses five cell means; all current feature sets omit explicit
  start-year built fraction and built-neighbourhood context. Start-year fraction
  is available in the endpoint evidence, but adding it needs a separately reviewed
  feature contract and measurement-error/leakage assessment.

### 3. Exact temporal cutoff must be decided before contextual modelling

The verified OSM timestamps are December 31 of each year. Against a **March 31**
prediction cutoff, each snapshot is **275 days in the future**. Against a December
31 cutoff, it is no longer future-dated, but the declared satellite-window end is
**275 days old** and the effective target interval changes. This does not establish
historical publication availability for either source.

WorldPop's R2025A release is later than the historical reference years. The audit
does not verify its underlying historical covariate vintages. It is not presently
justified to describe E2–E4 as strict as-of-date forecast backtests.

The five frozen buffered spatial folds were reconstructed successfully, but
pooled spatial validation is **not forward-chaining temporal validation**. The
2022→2024 benchmark has already been viewed. Neither its reuse nor a two-year
target can establish a pristine six-year 2030 forecast evaluation.

## Decision after Step 1

**Latest user direction:** prioritise existing Sentinel-2/Dynamic World evidence;
defer the external-imagery search. Follow the
[ordered Sentinel research roadmap](sentinel-research-roadmap.md). The reference
protocol below remains a proposed independent-validation route, not the immediate
execution prerequisite. Physical truth remains unverified.

Step 2 design is now documented in
[`reference-label-validation-protocol.md`](reference-label-validation-protocol.md).
It proposes a 60-transition feasibility pilot, separate reversal diagnostics,
dated independent evidence, blinded dual interpretation and weighted uncertainty.
No sample was drawn and no imagery/annotation execution is authorized. Reference
availability, rights and qualified interpretation remain unresolved gates.

**Do not resume Phase 8 or choose a winning algorithm yet.** Internal consistency
checks passed; physical label validity remains unverified. The next logical step
is to design and approve independent reference-label validation, prioritising the
2020→2022 issue while retaining a probability-based sample of stable/growth cases.
Do not label every reversal as an error, change old labels automatically, or use
the diagnostic examples alone to estimate map accuracy. Confidence/support raster
inspection and independent dated imagery require their own transfer scope and approval.

After reference review, agree the forecast cutoff/horizon and a revised validation
protocol before proposing tabular/TabPFN training. No accuracy promise is made.
