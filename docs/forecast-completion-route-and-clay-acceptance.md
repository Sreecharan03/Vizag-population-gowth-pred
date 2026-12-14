# Completion route, evaluation specification and Clay real-image acceptance (A1)

**Latest, 13 December: A1 engineering acceptance and saved-output review PASSED.**
282 targeted offline tests and same-image L4 synthetic integration passed before
the single approved live run. All 96 decoded 2020 core-mask references matched;
79 date embeddings were accepted, 11 cells have season means and 1 explicitly
abstained. C2a 359-block/24-window parity and 237 repeat/invariance forwards
passed. Exact approved source and checkpoint limits; no retry or fitting.
The separate offline review verified saved numeric schemas, vector identities,
cell means, abstention and request accounting. No active job.
See [approved scope and exact receipts](clay-a1-execution-approval.md).
This accepts the bounded 2020 engineering path, not forecasting accuracy or
physical label validity. Remaining comparison-design choices are unresolved.

13 December 2026. Continues `forecast-evaluation-review-2.md` (draft, receipt SHA
`7c79c121...`); does not replace it or its pinned config. **Only the bounded A1
scope was approved and executed. No batch extraction, fitting, new benchmark
evaluation or publication is authorised by this engineering result.**
Modal profile `sankar132095`, environment `main`, Python 3.12 for every run.

## 0. Evidence produced in this step (offline, zero B2/EE, no secrets)

| Run | Result | Receipt (SHA-256) |
|---|---|---|
| Transport diagnostics regression | **114 passed** in 7.66 s (106 prior joint-support/decoder tests + 8 new), outbound 0, 9 known synthetic Rasterio warnings. App `ap-Hu3fIcO2MLq6ErewktBnPS`, call `fc-01M9QJ7JEHYPRZ2813K4VY5ZH5`, image `im-OUyIVGuZDQcojD6ryTPnBm` | `transport-diagnostics-1.0.0/transport-diagnostics-tests-attempt-1.json` `8e917d2b...` |
| Context-geometry diagnostic | 4 tests passed, outbound 0; shared AOI raster equals per-patch rasterisation on 100 real cells. App `ap-Wtu3xf1Mr0HYlI8fCqo8BF`, call `fc-01M9QJEAQERK6VMSZ1QBPBRM4R` | `forecast-review-2.0.0/context-geometry-attempt-1.json` `c6c5049c...` |

Inputs to the geometry run were local and hash-pinned: boundary `afe9ed8a...`,
feature export `a9c5464a...` (grid ids, `aoi_fraction`), 2020–2022 development
predictions `57eb8655...` (`scorable`/`growth_label` only). The exposed
2022–2024 archive was not read.

## 1. Reconciliation of review-2 with the audit and code

1. **Full input footprint is 1,320 m, not 1,280 m.** `clay_adapter.patch_window`
   reads 132×132 px (cell centre ±660 m); the 2-pixel SCL halo changes the
   dilated validity mask inside the 128×128 tensor. Tensor footprint 1,280 m
   (390 m beyond each cell edge); input footprint 1,320 m (410 m).
2. **Existing folds are contiguous northing bands**, not 2-D 2 km blocks
   (`spatial_block_cv.assign_blocks`): five full-width bands of 2 km block rows,
   band edges balanced on training-row counts, 500 m buffer measured in northing
   from the whole band edge. Separation is one-dimensional.
3. **Required separation:** training patch ≥ 500 m from any validation patch
   ⇒ training cell edge ≥ 500 + 410 + 410 = **1,320 m** from the validation band
   edge. On the 500 m grid this rounds to **3 excluded cell rows per side**
   (now 1). The draft's 1,280 m gives the same rounded rows, but its stated
   footprint should be corrected in the next contract version. Measured on the
   real grid, each internal 2 km edge excludes up to 283 cells per side (versus
   up to 95 now; full per-edge counts in the receipt).
4. **AOI is treated as invalid in the Clay context** (`prepare_patch` reason
   code 2; 5% cap on 13,884 context pixels). AOI-only lower bound on abstention:
   **669 of 6,371 cells (10.5%)**, including all 459 boundary cells
   (`aoi_fraction < 1`) and 210 interior cells. Among 2020–2022 development
   rows: 9/147 positives and 364/4,357 negatives fail (6.1% vs 8.4%). Clouds/SCL
   can only increase abstention. This design choice is not flagged in review-2.
5. **2018 is not admitted to Clay's metadata/acceptance scope.** Historical
   Phase3 audit evidence already pins16rasterVersionIds/sizes/hashes (confirmed
   offline13December,67Modaltests). Training is2018→2020, so armsC/D need2018
   patches. The completed48-source ClayP1 metadata covers2020/2022/2024 only;
   A1 accepted2020only. Fresh2018headers/ranges/readability and real-pixel
   acceptance remain required. See [2018 source proposal](clay-2018-source-admission-proposal.md).
6. **The failing 20240330 object is not on the forecasting path.** Predictors use
   issue-year imagery (2018/2020/2022); 2024 imagery is endpoint diagnosis only.
   The 503 issue affects 2024 diagnostics, not arms A–D. (Review-2 was right that
   "will recur" was too strong.)
7. **2020→2022 is a temporal, not spatial, hold-out:** the same cells appear in
   2018→2020 training. Spatial generalisation is measured only by internal folds.
8. **Bindings:** the 500 m core AOI fraction equals the feature table's
   `aoi_fraction` exactly for all 5,912 interior cells; boundary cells differ by
   ≤ 0.64 pp (all of them abstain anyway).
9. Joint-support provenance stays as recorded: 276 decoded masks, 12
   count-determined validity masks; no reflectance recovered, no labels validated.

## 2. One route to completion

**Track P (recommended to complete the project): exploratory forecasting of the
Dynamic World proxy.** Target: DW seasonal modal built-fraction change ≥ 0.10
over two years. Deliverable: a reproducible, leakage-controlled comparison of
arms A–C(D) with honest coverage, uncertainty and a map demo. Claim wording:
"retrospective satellite-proxy forecast, exploratory, not independently
validated". It can finish with existing data plus approved scopes below.

**Track V (separate, cannot be completed by an agent): physical-growth
validation.** Needs a dated, licensed independent reference source and qualified
blinded reviewers (`reference-label-validation-protocol.md`, 60-unit feasibility
pilot). Until it exists, no result may be called physical construction prediction.

**Your decision:** adopt Track P's claim scope (with Track V as optional
follow-on), or hold for Track V. I have not chosen it for you.

Route under Track P, each step separately approved:
1. **A1 real-image acceptance** (section 5), 2020 epoch, 12 fixed cells.
2. 2018 metadata/range planning for start-year imagery (no pixels).
3. Freeze contract 2.0.1: corrections above, open choices in section 3 resolved.
4. Embedding batch for issued cells, 2018/2020 (2022 only for the archive view).
5. One controlled fitting run (section 4), one exposed-archive view, report.

## 3. Evaluation specification (✔ fixed by evidence, ☐ unresolved — your choice)

| Item | Specification |
|---|---|
| Unit | ✔ `grid_id × (start, end)`, EPSG:32644 500 m cells, all dates of a cell together |
| Cohort | ✔ `proxy_comparison.build_cohort`: start AOI > 0, all five index supports ≥ 0.5, finite indices, start built/water evidence, start BF < 0.90, start water < 0.50. Endpoint support only for scoring; unscorable never negative. Proxy issued rows: 4,566 / 4,504 / 4,513 |
| Clay abstention | ✔ abstain (never drop) when < 4 accepted dates; ☐ whether out-of-AOI context counts as invalid (now: yes → ≥ 10.5% abstain) or only the core must be in AOI |
| Comparison sets | ✔ (i) common Clay-accepted subset for A/B/C/D, matched; (ii) full issued population for A/B; coverage reported for both |
| Issue cutoff | ✔ acquisitions in [Jan 1, Apr 1) UTC of start year; retrospective acquisition time, not historical publication |
| Feature vintages | ✔ A: five 8-date index means (contract 3.3.2 → 4.4.0). C: Clay v1.5 (rev `70200ebc`), same 8 dates. ✔ excluded: endpoint imagery/support, same-year Dec 31 OSM, WorldPop R2025A as historical, full-year annual embeddings. ☐ B list: candidates are start BF, start water fraction, DEM elevation/slope, neighbourhood start BF within radius r (r ≤ 410 m keeps footprint ≤ Clay's) |
| Pretraining | ✔ recorded as retrospective transfer; ☐ Clay v1.5 temporal/geographic pretraining overlap not yet documented for this checkpoint |
| Temporal roles | ✔ 2018→20 training + internal folds; 2020→22 forward development (inspected); 2022→24 exposed diagnostic archive, viewed once at the end, recorded |
| Spatial separation | ✔ five contiguous northing bands of 2 km block rows, weights = 2018→20 training rows; ✔ ≥ 1,320 m cell-edge gap (3 rows) for **all** arms in the matched comparison, so A/B/C share memberships; fail if any fold lacks either class |
| Model selection | ✔ per arm, the same small predeclared grid, selected by mean OOF AP on 2018→20 folds; preprocessing/standardisation/PCA fitted inside folds; ☐ grid size and values |
| Arm C head | ✔ L2 logistic on standardised 2,048-d (1,024 core + 1,024 context) season-mean vectors; ☐ optional in-fold PCA dimension. No fusion, fine-tuning, attention or larger heads |
| Thresholds | ✔ chosen only from 2018→20 OOF predictions; ☐ operating rule (review capacity or precision floor) |
| Primary metric | ✔ AP with prevalence; also precision/recall at the frozen threshold, confusion counts, Brier, calibration, coverage/abstentions, paired 2 km/5 km block-bootstrap differences |
| Success (screen) | ✔ C is "promising" only if C − A (and C − B) AP on 2020→22, matched subset, has a 2 km **and** 5 km paired interval above 0, with OOF in the same direction. ☐ minimum useful effect and operating floor. D runs only if C passes |
| Claim | ☐ Track P exploratory wording vs waiting for Track V. Confirmatory improvement needs a new untouched period/region (☐ feasibility unknown); not created by reshuffling inspected data |

Training population effect: Phase 6 excluded 112–268 rows per fold at one row;
three rows per side scale this to roughly 3× (an estimate; exact per-fold
counts require the training labels and are a mandatory gate in step 5).
2018→2020 has ~19% positives, so missing classes are unlikely in its folds;
2020→2022 (3.3%) is not spatially folded.

## 4. Frozen Clay + small head versus matched tabular controls

The provisional design is suitable for a screening comparison, not proven useful:
- ~4,500 rows and ~880 positives against 2,048 inputs: only a strongly regularised
  linear head is defensible; any gain must survive identical rows, folds,
  tuning budget and thresholds as A and B.
- A frozen encoder isolates whether the representation carries extra signal
  without spending labels on adaptation. Fusion, fine-tuning or larger
  architectures stay out unless C passes and a specific residual is measured.
- Matched controls are essential because Clay changes three things at once:
  inputs (images vs means), spatial context (1,280 m vs 500 m) and population
  (abstentions). B's neighbourhood features address context; the common subset
  addresses population.

## 5. A1 real-image acceptance scope (completed and reviewed)

**Purpose:** prove the real-pixel → mask → normalisation → frozen-encoder →
pooling path is correct and reproducible on real imagery before any batch.
No fitting, labels or signal claims.

| Item | Proposed exact scope |
|---|---|
| Cells | the 12 fixed diagnostic cells (outcome-selected, engineering use only) |
| Imagery | 2020 epoch, all 8 pinned scene pairs (16 objects) from range review `real-image-range-review-attempt-1.json` SHA `a26ea279...`; exact VersionIds as listed there |
| B2 ceiling | **750,157,348 bytes, 2,864 range GETs, 16 HEADs**, 262,144-byte aligned blocks, no List/whole-object/write. Approved: stop on first error, no 503 retry exception or additional allowance |
| Weights | `made-with-clay/Clay` rev `70200ebc...`, `v1.5/clay-v1.5.ckpt`, **5,158,764,629 bytes**, SHA-256 `21432069...`; code rev `f14e698f`. Approved: ephemeral one-transfer scratch, no Volume/persistence |
| Resources | one Modal L4, 2 CPU, 32 GiB (C1 configuration), timeout 1,800 s, retries 0, SDK retries off |
| Runtime | measured rates: ~0.15–0.21 s per GET → 7–10 min reads; weights ~1.5 min (C1 total 84.6 s); 96 patches × 3 forwards < 2 min. Expected 12–15 min plus build |
| Cost | ≈ US$0.25–0.30 expected, ≈ US$0.55 at the timeout (C1 basis: L4/2CPU/32GiB ≈ US$0.273 per 900 s; re-check Modal pricing at approval). B2 GET/egress < US$0.01 (re-check). Not a billing cap |
| Environment | Passed exact-executor image `im-TGlOJac6DqrJQP0fIcLfBn`: 282 targeted CPU tests and same-image L4 whole-pipeline synthetic check; zero outbound/B2/weights/fits |
| Output | create-only `results/scientific_design_review/clay-acceptance-1.0.0/acceptance-attempt-1/`: receipt, `patch_qc.json`, `embeddings.npz` (accepted dates only, up to 96×2,048 + up to 12 eligible cell-year means; numeric arrays with explicit identity indices, no fabricated abstained vectors); ≤ 8 MiB; no local reflectance arrays; reservation + job record before submission; refuse existing targets |

**Gates (stop on first failure; no automatic retry):**
- G0: profile `sankar132095`/`main`; same-image passing offline tests including the new transport diagnostics; code hashes frozen before build; targets absent.
- G1: weight bytes and SHA-256 exact; strict loader with the 265 C1 encoder keys.
- G2: 16 HEADs match version/size; every GET is an allowed block; caps never exceeded. Every attempt logs request ID, host ID, server Date, Retry-After, UTC start and duration; any SDK-reported retry is fatal.
- G3: bit-exact reproduction for the 20200108 pair: all 359 block SHA-256s equal C2a range receipts; all 24 decoded-window hashes equal C2a `sha256_decoded_array`.
- G4: mask parity: adapter core validity `[39:89]` equals the joint-support decoded masks (NPZ `da3e66a0...`, 2020 slots, all 96 are decoded records, none count-determined) ∧ AOI core, for every record.
- G5: per-patch core/context invalid counts by reason; E1415_N3920 must be context-rejected (AOI alone gives 25.5%), which exercises the abstention path; every cell-year either ≥ 4 accepted dates or an explicit abstention.
- G6: tokens (257, 1,024) finite, pooled vectors 2,048; deterministic mode: a repeated forward is bitwise identical, otherwise stop and report.
- G7: masked-value invariance: perturbing raw values at invalid pixels leaves the normalised tensor and embeddings bitwise unchanged.
- Descriptive only (no pass/fail, no tuning): within-cell across-date vs between-cell cosine similarity.

Passing A1 accepts the image pipeline for one epoch only. It establishes no
forecasting signal, label validity or 2030 prediction.

## 6. Consolidated open decisions

1. Claim scope: Track P exploratory proxy vs wait for Track V.
2. A1 execution choice **resolved and completed**: one-transfer ephemeral weights and fail-on-first-error, no retry exception. Exact executor CPU/GPU tests, live acceptance and saved-output review passed. No later batch/training approval follows from this choice.
3. Clay AOI policy for context pixels (frozen design abstains ≥ 10.5% of cells).
4. Arm B feature list and radius; hyperparameter grid size; Arm C PCA option.
5. Operating rule (review capacity / precision floor) and minimum useful effect.
6. Whether a genuinely new evaluation period/region is pursued for a confirmatory claim.
