# Individual-date Sentinel review

**Final checkpoint, 7 December 2026:** the approved execution, result collection,
transport verification and visual inspection of all 36 panels are complete.
Scientific validation of physical-growth labels is **not** complete; training
remains paused. Earlier pending statements below are the preserved execution
history. The final findings at the end supersede them.

7 December 2026. Scope: the same 12 diagnostic/control cells at 2020, 2022 and 2024, using eight stored selected scenes per epoch and their SCL classifications. This is internal evidence review, not independent physical ground truth or new model training.

## Completed source and TIFF preflight

- Modal regression: **609 passed**, two existing warnings, 30.29 seconds; run `ap-IMw47OUuaD889VGMTjIm2d`.
- Metadata run: [ap-1PTzp2u0KowaGwba4EUFN4](https://modal.com/apps/sankar132095/main/ap-1PTzp2u0KowaGwba4EUFN4), completed successfully.
- Read **231,321 bytes** including the pinned 34,713-byte scene manifest. No pixels decoded. Aligned metadata reads can contain incidental nonmetadata bytes.
- Resolved 48 unique current raster versions (24 reflectance stacks and 24 SCL masks); checked sizes, manifest bindings and available SHA metadata. Source rasters do not necessarily carry SHA metadata; this is not a new whole-raster hash verification.
- Saved create-only receipt: `results/scientific_design_review/review-1.4.0/individual-date-preflight.json`.
- Receipt SHA-256: `26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4`.

## Approved pixel workload

The user explicitly approved the measured workload after preflight:

- Maximum **1,837,790,536 bytes**, **7,019 range GETs**, plus HEAD/HTTP overhead. Reads must belong to the preflight-derived block set; unknown blocks fail before GET.
- One Modal Python 3.12 worker, 2 CPU, 4 GiB, no GPU, 30-minute timeout, no automatic retries.
- Expected 10–25 minutes; estimated requested-resource CPU/RAM cost approximately US$0.02–$0.06, excluding tests, image builds, B2/API/network charges. Estimate is not a billing cap. [Modal rates](https://modal.com/pricing) checked 7 December 2026: $0.0000131/core/s and $0.00000222/GiB/s.
- No B2 output paths: all B2 operations are exact-version read-only. No training, relabelling, deletion or Git publication.
- New local output directory `results/scientific_design_review/review-1.4.1/`; maximum combined output 64 MiB, including a maximum 4 MiB receipt. Existing directory causes refusal before execution.
- Expected 36 yearly PNG panels and 288 cell-date statistics. These are derived review outputs, not local source-raster processing.

## Method and validation gates

Use the frozen footprints without changing selection. Read 120 m context, apply the existing circular two-pixel cloud/shadow dilation, then display 100 m context. The extra 20 m border protects displayed edge masking. Validate CRS, transforms, dimensions, six-band order, dtype, nodata, scene ID and extraction contract. Unknown SCL classes fail.

Each yearly panel shows chronological RGB, near-infrared false colour, SCL and masked RGB for all eight dates. Reflectance display scale is fixed to 0–0.30; clipping is display-only. SCL is a surface/cloud classification, not a built-up truth map. Per-cell valid fractions use the full selected grid square, with outside-AOI nodata retained; they are not new citywide coverage estimates.

These 24 scenes are the selected Sentinel feature scenes, not every Dynamic World seasonal observation. Missing observations and differences in temporal sampling remain limits. Numerical mask consistency cannot independently validate physical change.

## Execution and interpretation

Renderer regression: **615 passed**, two existing warnings, 30.23 seconds on Modal;
run `ap-yL2Z9mqrxqugm87ASmBfFS`. The tests include chronology/source identity,
production-mask equivalence, cloud dilation at the display border, invalid-class
rejection, unchanged source arrays and plain-JSON failure handling.

Approved pixel run started: `ap-I8Nsb3wC2kRsoiH2r4iOLL`. Completion and visual
interpretation remain pending; do not infer success merely from launch.

### Interruption discovered during follow-up

The terminal handle expired and no completed local panel receipt exists. Reading
the existing Modal app logs reported `InputCancellation` and "Stopping app - local
client disconnected." The run therefore did not complete. Exact consumed bytes
are not established by a final receipt. No retry was made; the approved ceiling
does not establish unused transfer allowance. Future continuation must first
review retained logs and use a durable return mechanism that survives local-client
disconnects. This interruption is independent of the later feature CSV export.

### Durable continuation (7 December 2026)

The user's subsequent continuation instruction resumes this same review. The
cancelled call ID is `fc-01M96G63S7G93M87TEXYGJ5E5S`; retained logs confirm
`InputCancellation` following local-client disconnection. They do not establish
the complete prior transfer total. Replacement-attempt reads are additional to
whatever the cancelled attempt consumed, not a claim of remaining original bytes.

`resume_individual_review.py start` uses a detached ephemeral Modal app and
`Function.spawn()`. A create-only reservation prevents automatic duplicate
submission, including an ambiguous disconnect during submission. The returned
call ID is saved in `review-1.4.0/attempt-2-job.json`. The separate `collect`
command polls that same call without launching raster computation, then validates
the PNG hashes and output limits before create-only local publication. No new
Modal Volume, B2 output, deployment, model fit or scientific policy is introduced.
An incomplete reservation or partially written output requires inspection; it is
never silently overwritten or resubmitted.

Modal documents detached ephemeral apps and separately recoverable spawned-call
results: [app lifecycle](https://modal.com/docs/guide/apps) and
[invocation methods](https://modal.com/docs/guide/function-invocation-methods).
Results must be collected within Modal's retention window (documented as seven
days); this is disconnect recovery, not permanent remote archival.

Recovery regression: **617 passed**, two existing warnings, 30.13 seconds, on
[Modal ap-MpNVNJeb03kLvHhMwNXjyh](https://modal.com/apps/sankar132095/main/ap-MpNVNJeb03kLvHhMwNXjyh).
The additional tests cover duplicate submission refusal and preservation of an
ambiguous-submission reservation. Replacement app:
[ap-STXo9xdjYXmxMXjABQChTA](https://modal.com/apps/sankar132095/main/ap-STXo9xdjYXmxMXjABQChTA).
Launch is not completion; scientific interpretation remains pending.

The local launcher exited successfully and separate `collect` calls returned
`PENDING`, confirming the function survived launcher exit. Saved call ID:
`fc-01M97B8A93WN92YEGQ3J08YYDB`. Latest observed progress: three of 24 scenes
complete, cumulative reserved/read counter **252,840,670 bytes**; this is not a
final transfer receipt. The launcher warned that final app-log collection timed
out; direct app-log reads and FunctionCall polling remained available. Do not
interpret the launcher's "App completed" text as completion of the spawned work.

Recovery command from the repository, using profile `sankar132095`:
`python resume_individual_review.py collect`. This never starts a new render.
After successful collection, inspect all 36 PNGs and record findings before
claiming the individual-date review is complete. Training stays paused.

## Completed result and integrity evidence

Collected the existing spawned call without new raster reads. Modal reported
`SUCCESS`; the application result reported
`individual_dates_rendered_interpretation_pending`. The immutable receipt retains
that execution-time status; this document records the subsequent inspection.

| Check | Result |
|---|---|
| Remote computation | Modal Python 3.12; app `ap-STXo9xdjYXmxMXjABQChTA` |
| Read payload / range GETs | 1,837,790,536 bytes / 7,019; exactly the measured allowance |
| Source identities / distinct scenes | 48 pinned rasters / 24 scenes |
| Cells / years / dates | 12 cells; 2020, 2022, 2024; eight selected dates per year |
| Output | 36 PNGs, 288 cell-date statistics |
| PNG bytes / receipt bytes | 17,351,564 / 2,670,405 |
| Total saved bundle | 20,021,969 bytes, below the 64 MiB ceiling |
| Local transport check | All 36 saved PNG sizes and SHA-256 hashes match the receipt |
| B2 writes / model fits | 0 / 0 |
| Regression evidence | 617 tests passed on Modal; two existing warnings |

[Immutable receipt](../results/scientific_design_review/review-1.4.1/patch-review-receipt.json)
SHA-256: `9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1`.
Renderer SHA-256: `c37565f8a1910f5e4650c7970acc8f0d3933cf0cb96ca47187033f4ba79362cd`.
The read total excludes the interrupted first attempt, metadata preflight,
HTTP overhead and result download. Whole-raster hashes were not reverified.

## Date-level findings

All 36 yearly panels were visually inspected: chronological true colour,
near-infrared false colour, SCL and validity-masked true colour. Interpretations
below are qualitative diagnostic observations, not surveyed building counts.
Each cell ID has the prefix `EPSG32644_`. No location names were guessed.

| Cell suffix | Group | Observation across available dates |
|---|---|---|
| E1442_N3898 | Drop/rebound | Broad mixed surface and settlement-like pattern persists. 2020-03-03 is heavily masked (23.92% valid); all eight 2022 and 2024 dates are mask-valid throughout the cell. A broad demolition/rebuild sequence is not established. |
| E1415_N3920 | Drop/rebound | Bright/open patches vary, with a conspicuous bright patch in 2024; the surrounding pattern persists. 2020-02-12 is partly masked (54.84% valid). Bare ground versus structures remains ambiguous; no physical reversal is confirmed. |
| E1509_N3961 | Drop/rebound | Field/vegetation mosaic and northwestern structures persist on available dates. 2020-02-12 has only 6.36% valid support. Entirely nodata dates reduce support to six dates in 2022 and four in 2024. Physical reversal remains unresolved. |
| E1444_N3903 | Drop/rebound | Bright structures and vegetation remain visible across epochs, with later changes, but no clear disappearance-and-reappearance sequence. 2020-03-03 is 16% valid; 2024-01-30 is 87.44% valid. |
| E1468_N3930 | Stable comparison | Settlement-textured southwest and vegetated northeast boundary persist across dates and years. Varying brightness and SCL classes do not establish built-area change. |
| E1433_N3909 | Stable comparison | Right-hand settlement strip and mixed interior persist. Seasonal colour/class variation is visible without an obvious wholesale built-pattern change. |
| E1509_N3970 | Stable comparison | Southeastern settlement cluster persists on available dates. The same six-date/four-date support pattern occurs here despite the stable proxy label. |
| E1497_N3929 | Stable comparison | Southern settlement band and northern vegetation persist. This is another stable comparison with the same six-date/four-date support pattern. |
| E1464_N3923 | Sustained growth | More bright, structured surfaces are visible by 2024 across several dates. This supports qualitative development, not the exact proxy area increase. Central dark/vegetated appearance varies within 2022. |
| E1474_N3901 | Sustained growth | The coastal cell is vegetated in 2020, extensively cleared in 2022, and has a large bright rectangular developed surface in all four available 2024 dates. Change persists across dates rather than only appearing in a composite. Clearing, paved surfaces and roof area are not interchangeable measurements. |
| E1460_N3945 | Near below threshold | Mixed vegetation/open/settlement pattern with modest visible changes. The panels cannot certify whether physical built-area growth is below a ten-percentage-point cutoff. |
| E1457_N3893 | Near at/above threshold | Settlement texture persists with changes. Cloud/shadow masks remove substantial portions on 2020-02-12, 2022-02-11 and 2024-01-30. Exact physical growth just above the threshold is not verified. |

### Coverage is not eight clear observations everywhere

Four cells have entirely nodata reflectance over all 2,500 cell pixels on two
2022 dates and four 2024 dates: E1509_N3961, E1509_N3970, E1497_N3929 and
E1474_N3901. The dates are 2022-01-30, 2022-02-14, 2024-01-10, 2024-01-30,
2024-02-29 and 2024-03-30. Thus eight selected scenes do not mean eight usable
cell observations. These are already-empty source patches, not merely pixels
removed by the cloud mask. The cause of source nodata is not established by
this review; do not label it extraction corruption or assign a footprint cause
without inspecting the original source footprint/provenance.

The same gaps occur in reversal, stable and growth examples. They are a support
limitation, not a demonstrated cause of erroneous labels. Conversely, two
reversal cells (E1442_N3898 and E1444_N3903) have all eight 2022 dates fully
mask-valid, yet their physical reversal remains unresolved.

### Mask and display qualifications

Cloud/shadow removal is visible in affected dates, but **100% mask-valid is not
100% cloud-free or error-free**. Haze and some bright cloud-like patches remain
visible in nominally valid observations. No mask-accuracy percentage is claimed.
Green/tan SCL regions vary even where broad spatial texture persists; SCL is
not a built-up classifier and these variations do not prove a DW error.

The existing panel footer abbreviates tan as "bare". Read it as **SCL class 5,
non-vegetated**, which can include built surfaces as well as bare ground; it
must not be interpreted as a building/nonbuilding label. The immutable panels
were not rewritten. Fixed 0-0.30 display clipping also limits interpretation of
bright surfaces. RGB and false colour are views of the same observations, not
independent corroboration.

## Scientific decision and next gate

The approved internal review is finished. It adds repeat-date evidence of real
surface change in the coastal example, confirms important support gaps, and
does not resolve the four reversal labels or the physical meaning of the two
near-threshold labels. Twelve deliberately selected cases cannot estimate
citywide label accuracy. Sentinel and Dynamic World share source imagery;
this is not independent ground truth. No labels or cohorts were changed.

Do not spend on a custom image architecture or resume Phase 8 batch training
on the strength of this result alone. Follow the
[forecast refinement contract](forecast-refinement-contract.md):

1. Decide explicitly whether to retain independently validated physical-growth
   forecasting as a prerequisite, or permit a provisional satellite-proxy
   prediction research comparison. The latter is not a validated urban-growth
   forecasting claim; general continuation does not approve that claim change.
2. For an approved provisional comparison, freeze start-time-only eligibility,
   separate issued/scorable cohorts, exclude future/availability-unproven inputs,
   and lock the already-exposed benchmark's role before rebuilding tables.
3. Predeclare the same-cohort logistic/constant references, one boosted-tree
   candidate and TabPFN, development-only tuning and threshold selection, and
   precision-recall/calibration reporting. Verify versions, licences and the
   bounded Modal workload before fitting. No winning model is established here.

All baseline evidence, raw/preprocessed sources and execution receipts remain
preserved. No B2 publication, deletion, staging, commit or push was performed.
