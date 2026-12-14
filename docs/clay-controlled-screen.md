# Controlled Clay adds-or-not screen — 13 December 2026

## Final measured result — 14 December 2026

**The corrected comparison is complete and independently reviewed. Clay added
value was NOT established under the prespecified rule.** This is a completed
negative research result, not a runtime failure. Do not promote a model or claim
that the whole project is finished.

The same **3,961 training cells** (2018 predictors → 2020 proxy outcome) and
**4,062 development cells** (2020 predictors → 2022 proxy outcome) were used for
all four arms. Development has **136 positive proxy labels** (prevalence
0.033481). The operating rule flags the top 10%: **407 cells per arm**. These
results are NOT directly comparable to the older exposed 2022→2024 benchmark.

| Arm and inputs | Training-fold mean AP | Development AP | Precision, top 10% | Recall, top 10% |
|---|---:|---:|---:|---:|
| A: five satellite index means, logistic | 0.4534 | 0.0640 | 7.62% | 22.79% |
| B: A + starting built/water, terrain, neighbours, logistic | 0.4597 | 0.0691 | 8.11% | 24.26% |
| B_tree: same B inputs, boosted trees | 0.5272 | 0.0889 | 9.58% | 28.68% |
| C: frozen Clay image features, logistic readout | 0.5349 | 0.0717 | 7.37% | 22.06% |

AP means average precision, a precision–recall ranking metric; **it is not
accuracy**. Training-fold AP is not an out-of-time result. All models perform
much less well on development, so strong training-fold numbers must not be
presented as predictive success. The cause of this gap is not established here;
AP is prevalence-dependent, and the unresolved 2022 label dip remains material.

The tree control has the highest **observed point estimate**, not statistically
proven superiority. Of its 407 flagged cells, 39 carry a positive proxy label
and 368 do not; it misses 97 of 136 positives. Clay flags 30 positives and 377
negatives and misses 106 positives. Neither is deployment-ready evidence.
Clay's Brier score is 0.069807 versus the tree's 0.042968 (lower is better);
raw probabilities must not be advertised as validated confidence.

### Prespecified uncertainty and decision

All 2,000 paired bootstrap replicates were valid at both scales: 324 occupied
2 km blocks and 65 occupied 5 km blocks. Every interval below includes zero.

| Contrast, development AP | Point difference | 2 km paired 95% interval | 5 km paired 95% interval |
|---|---:|---:|---:|
| Clay − A | +0.007717 | [−0.007656, +0.031358] | [−0.009344, +0.032914] |
| Clay − B | +0.002610 | [−0.013430, +0.023044] | [−0.015322, +0.025247] |
| Clay − B_tree | −0.017188 | [−0.037636, +0.006138] | [−0.039897, +0.007923] |

The frozen rule required at least +0.01 development AP against **every** control,
positive lower bounds at both block scales, and a positive training-fold mean
direction. Clay's training-fold direction passed, but development effect-size
and uncertainty requirements did not. No relabelling, cutoff search, extra
architecture search, calibration fit or exposed-benchmark scoring followed.

Training-only selection chose C=1 for A/B; tree max_leaf_nodes=7 and
l2_regularization=10; Clay readout C=0.001. The encoder remained frozen.
The all-issued tree sensitivity covers 4,504 development cells, 147 positives:
AP 0.084947, precision 9.09%, recall 27.89% at top 10%. That sensitivity also
has low observed performance; it does not identify the underlying cause.

### Engineering, coverage and preserved evidence

- All 32 pinned source hashes passed: 5,939,793,514 bytes, 22,674 range GETs,
  32 HEADs, plus one pinned checkpoint. No B2 writes or automatic retries.
- C2a's 359 block and 24 window hashes passed; all 72,560 adapter/core-mask
  comparisons passed. Both actual precision measurements remained highest,
  TF32 disabled, deterministic algorithms enabled.
- Final 2020 pilot-mean maximum difference **0.000000238419**, below unchanged
  `atol=rtol=1e-5`. This validates the precision repair, not prediction accuracy.
- 605/4,566 issued training cells and 442/4,504 issued development cells
  abstained from Clay for insufficient accepted dates. No vectors were invented.
- 158 matching-code Modal regression tests passed before execution. The final
  independent offline review verified source accounting, QC/embedding hashes,
  accepted-date counts, exact cohort/label alignment, recomputed metrics,
  training-only selection and the frozen decision. It performed zero new fits,
  B2 requests or checkpoint requests. All saved fit files also match the
  original completed Modal response byte-for-byte.

Create-only evidence under `results/scientific_design_review/clay-screen-1.0.1/`:

- `embeddings-attempt-1/receipt.json` and 2018/2020 NPZ feature archives;
  extraction app `ap-R57RL4TRvfeeQShGbcyOhL`, call `fc-01M9SFHVT0Z80D6JACC6EEVNHB`.
- `fit-attempt-1/receipt.json`, `development_predictions.csv`, `models.joblib`;
  app `ap-eYd3hp6GyKVtBTXAkU8cdy`, call `fc-01M9SJKA7S0AC29HR38THQVQE1`.
  Receipt SHA256 `e0f76a589e07bb0e873806e442d7727cccde2d3ef98a0c5dc8c870cb7f12fc72`.
- `output-review-attempt-1.json`: **passed**; app `ap-Je1Jbwq8Pn6REnbEuTg426`,
  call `fc-01M9SJR4PJPEXS502KE7ZFNVM2`.

Existing baseline, failed legacy batch, original pilot, labels and exposed
benchmark are preserved. No Git stage/commit/push, deletion, overwrite or
production deployment occurred. These are exploratory Dynamic World proxy
results, not verified physical growth, causal evidence or confirmatory accuracy.
Pretraining overlap and the 2022 label-dip cause remain unresolved.

### Recommended next gate — not executed

Hold model promotion. Reopen the target/temporal-diagnosis review using the
existing evidence: establish whether changes in labels, observation support,
class prevalence or genuine land change explain the temporal performance gap.
Any further model design or acquisition needs its own scoped execution plan;
do not spend on a new architecture or tune the exposed benchmark to improve a
headline. This negative result does not show that all image-based approaches
are ineffective, and does not justify discarding the stored imagery.

## Historical execution checkpoints

**14 December targeted follow-up COMPLETED:** real pretrained pilot reproduction
confirmed the import-time precision mismatch. All79legacydatevectors reproduced
exactly; all96input/mask/QC identities match. Corrected highest policy passes
all tested batch sizes1–64 at unchanged tolerances, including date vectors,
11cell means and permutations. Independent offline review reproduced the old
seasonal failure and verified corrected mappings/means.158Modal tests passed.
New reference/output namespace is separate; old evidence preserved. Full batch
and matched model comparison have NOT been rerun, so no predictive gain claimed.
See [correction and measured evidence](clay-precision-correction.md).

**Earlier diagnosis checkpoint (superseded):** an offline Modal experiment
confirmed that pinned Clay's import changes effective PyTorch precision to
`medium`/TF32 enabled. The original A1 configured `highest` before import;
batch extraction configured it afterward. Therefore the original A1 receipt's
requested settings do not establish effective highest precision. The original
pilot remains historical input/mask/repeat evidence, not a valid highest-policy
golden reference. Real pretrained reproduction is running before attributing
the numerical failure or creating a separate corrected reference. No tolerance
change, fitting, benchmark scoring or B2 writes. New precision guards passed
130 Modal tests; evidence: `clay-batch-parity-1.0.0/tests-attempt-2`.

**14 December saved-result update (earlier checkpoint):** read-only collection of the original call
returned `status=failed`. Full source/checkpoint hashes and C2a parity passed,
but the2020seasonal vectors failed the A1 golden-vector tolerance check at
`clay_screening_features.py:193`. Cause and discrepancy magnitude are unresolved.
No validated batch embedding artifacts or downstream comparison fits were
returned. The pilot remains accepted; city-scale equivalence and predictive
benefit are not established. No experiment was restarted for this document audit.
Receipt: `embeddings-attempt-1/receipt.json`, SHA256
`0b6c5e11e6868e9e2ae82deed8e0c270870a72d12618122ba6f08f748a554403`.
Earlier submitted/running statements below are historical execution checkpoints.

## Authority and purpose

The user delegated completion of a measured Clay comparison without routine
approval questions, allowing roughly 1–3 hours. This replaces the earlier narrow
2018 metadata-proposal boundary for this new experiment only. Existing accepted
experiments, labels and the exposed benchmark remain immutable. Only Modal
`sankar132095/main`, Python 3.12, performs scientific computation and tests.

This is an exploratory retrospective forecast of the existing Dynamic World
proxy, **not** verified physical urban growth or a confirmatory test. The 2022
label dip and possible pretraining overlap remain unresolved. No result is
promised before measurement.

## Frozen decisions, before any screening scores

The machine-readable specification is `configs/clay_screening.json`.

1. Train on 2018 predictors → 2020 endpoint; develop on 2020 predictors → 2022
   endpoint. Do not load or score the exposed 2022 → 2024 benchmark archive.
2. Use the existing absolute built-fraction change threshold of 0.10. Issue only
   from starting-year evidence. Endpoint evidence determines scorability, never
   issuance or predictor construction. Preserve missing/abstained rows.
3. Compare A (five satellite index means), B (A + starting built/water fractions,
   terrain and neighbouring starting built fractions), B_tree (same B inputs,
   histogram gradient boosting), and C (frozen 2,048-dimensional Clay features,
   regularized logistic readout). No custom architecture or encoder fine-tuning.
4. All arms use identical training folds and matched Clay-accepted cells. Five
   training-count-balanced full-width northing bands, 2 km blocks and 1,500 m
   cell-edge separation accommodate B's full 1,500 m input footprint. This is
   conservative relative to the 1,320 m Clay source footprint, leaving at least
   500 m between input footprints across the validation boundary.
5. Choose hyperparameters on mean training-fold average precision (AP) only.
   Fixed grids, fold-local preprocessing and strict convergence gates. Use the
   top 10% ranked cells as a **research review-capacity convention**, not an
   approved business threshold. AP is ranking quality, not percentage accuracy.
6. Clay adds value in this screen only if C beats **each** of A, B and B_tree by
   at least 0.01 development AP, paired spatial-bootstrap 95% lower bounds are
   positive at both 2 km and 5 km scales, and internal-fold mean AP differences
   agree in direction. Otherwise report that added value is not established.
   The 0.01 cutoff is a declared research convention, not a discovered optimum.

Starting built fraction also appears in the change target, so shared measurement
error/regression to the mean can contribute to B/B_tree scores. This control is
deliberate and must not be interpreted causally. Neighbour values use the existing
AOI-clipped fraction wherever starting evidence is available; the 1,500m square
is the conservative maximum input footprint, not a claim that water/outside-AOI
parts were measured. Spatial intervals are nominal exploratory uncertainty, not
a multiplicity-adjusted confirmatory test. Common-cohort scores and full-issued
sensitivity describe different populations and must not be mixed into a headline.

## Compatibility and acquisition

Reuse Clay v1.5 checkpoint SHA-256
`21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0`
at the exact accepted revision; strict 265-key encoder load and exactly reviewed
unused keys. Six bands B02/B03/B04/B08/B11/B12, stored unit surface reflectance
multiplied by 10,000 for the published means/stds; no second BOA offset or
clipping. Read 132×132 with mask halo, encode 6×128×128 at 10 m, zero time/latlon
as in accepted A1. Frozen eval float32; valid-pixel-weighted core/context pooling;
equal mean of at least four accepted unique dates. The accepted mask/AOI policy
and separate ≤5% invalid core/context limits do not change.

Historical audit pins all 32 processed scene rasters for 2018 and 2020. Read
small immutable control objects and guarded headers first, verify manifest and
matched eight-date composite membership. Then stream each compressed raster
once, exact VersionId, bounded ranges, no SDK retries, and verify its complete
SHA-256. No new imagery product or raw SAFE download. One remote checkpoint
transfer; ephemeral remote scratch, no persistent weight volume. Reproduce C2a's
359 block/24 decoded-window hashes and compare the 11 accepted 2020 A1 seasonal
vectors against the saved golden vectors (float32 batch tolerance 1e-5).

## Gates and output contract

- Same-image CPU tests and dependency checks, followed by L4 synthetic batch-64
  deterministic encoder compatibility; no secrets, data or checkpoint at these gates.
- Exact source identities, schemas, dates, transforms and composite membership.
- Full source hashes, C2a parity, independent legacy mask implementation parity,
  invalid-value invariance, accepted-date accounting and A1 golden-vector parity.
- Common-cohort buffered selection, convergence, finite predictions, paired
  uncertainty and separate full-issued tabular sensitivity.

New local outputs only under
`results/scientific_design_review/clay-screen-1.0.0/`: create-only job reservations,
receipts, cohort Parquet, source/header evidence, numeric embeddings NPZ, patch QC,
development predictions CSV and fitted readout pipelines. Combined stage-output
cap 256 MiB. No B2 output paths or writes; no overwrite/delete or Git changes.
Every stage has a durable call ID; reconnect by collecting the same call, never
blindly launch a duplicate. Failure evidence is saved and reported.

The L4 worker has a 6,600 s timeout, 2 CPU and 32 GiB memory; CPU fitting has a
3,000 s timeout. These are execution limits, not billing caps. Source acquisition
and full-cohort inference are materially larger than the previous metadata-only
proposal; that proposal is not being represented as the current workload.

## Status

145 targeted offline tests passed (11 existing Rasterio deprecation warnings),
including full synthetic extraction and mask parity; batch64 L4 bitwise repeat
passed. The first test attempt's undersized bootstrap fixture is retained as
failure evidence; the minimum-block gate was not weakened. Metadata checks passed
with 34 HEADs/34 bounded raster ranges (8,825,507 raster payload bytes), plus six
pinned small control objects. The cohort has 4,566 issued/scorable training cells
and 4,504 development cells. Full source scope: 5,939,793,514 compressed bytes,
22,674 range GETs and 32 HEADs, plus one 5,158,764,629-byte checkpoint download.

Independent offline lineage/range/target review passed, with a passing negative
fraction fixture and zero outbound access/fits. **Provenance qualification:**
manifests bind composite→indices and aggregation outputs→assembly, but the
aggregation manifest does not itself record its input index identities. The
historical execution configuration supports that link; this is not a new pixel
recomputation of the tabular features.

Live extraction submitted; no screening accuracy result exists yet. Passing A1
established compatibility, not predictive value.

## Durable evidence

All paths below are inside `results/scientific_design_review/clay-screen-1.0.0/`.

| Gate | Receipt/job | Modal call |
| --- | --- | --- |
| CPU regression, 145 passed | `tests-attempt-2/receipt.json` | `fc-01M9QVB8V1CD5WCMMVZN9GBK8T` |
| Synthetic L4 batch64 | `gpu-attempt-1/receipt.json` | `fc-01M9QVD5XGA8EAAKDWB2GW2S9J` |
| Pinned metadata/cohort | `metadata-attempt-1/receipt.json` | `fc-01M9QVF2TAYXZBX0GE7C9R2Q97` |
| Independent offline lineage | `lineage-review-attempt-1.json` | `fc-01M9QVK3XKN3BWBZ8HV6X9VZ9V` |
| Full source acquisition/extraction | `embeddings-attempt-1-job.json` | `fc-01M9QVN8HTCVTXX1MTVVV97Y94` |

The tested dependency image is `im-TRBC5lG3PlJaDJSvAVQ7K9`, based on accepted
A1 image `im-TGlOJac6DqrJQP0fIcLfBn`. Torch2.8.0+cu128, NumPy2.2.6 and
Rasterio1.5.0 are unchanged; pandas2.3.3/scipy1.16.3/scikit-learn1.7.2/
pyarrow26.0.0 and their explicit supporting packages were added without dependency
resolution changing existing packages. `pip check` passed. Old estimator pickles
are not loaded into this new fitting environment.
