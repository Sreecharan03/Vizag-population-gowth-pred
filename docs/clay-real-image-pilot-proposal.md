# Clay real-image pilot: staged execution proposal

## Current: C2a decoder-only probe completed — 11 December 2026 (IST)

The native failure was diagnosed, corrected, verified and followed by the
already-approved live probe. No new data scope or repeated approval was used.
The previous failure entries below remain evidence, not current blockers.

### Verified cause and fix

Four independent synthetic subprocesses tested the unchanged decoder:
normal decoding, unknown-SCL rejection and wrong-band rejection exited0;
**unapproved-block denial alone exited with SIGABRT (-6)**. Diagnosis app
`ap-ESpBjUwbt1X58jXCKOyFVr`, call `fc-01M9GK98XV2NHVQPE8JD56GNXK`.
Pinned Rasterio1.5.0 [native opener source](https://raw.githubusercontent.com/rasterio/rasterio/1.5.0/rasterio/_vsiopener.pyx)
calls Python `read()` without an exception handler at that callback boundary.
This, together with the isolated reproduction, identifies the denied-read
exception crossing that boundary as the failure addressed here; it is not a
claim that every possible native crash has been explained.

Added a native-boundary adapter that returns **zero bytes**, never fabricated
pixels, and latches transport failure. Python validates that latch after every
native open/read; any latch prohibits success even if GDAL returns an array.
Direct Python block requests still raise on denial. Source/block/byte limits
and dependency versions were not loosened or upgraded.

Tests and live decoding now run in supervised child processes. No child is
restarted automatically; core dumps are disabled. Live request reservations
are fsynced before issuing network requests. If a child crashes, the parent
returns failure with durable reserved-byte upper/completed-byte lower bounds,
explicitly marked non-final rather than inventing exact final consumption.
Tests exercise native abort, timeout, journal recovery, callback rejection and
transport errors. This does not promise that native libraries cannot fail.

### Measured verification and live result

| Gate | Evidence |
|---|---|
| Targeted tests |169 passed in3.46s on Modal;0 outbound attempts |
| Warnings |9 pending-deprecation warnings from Rasterio's synthetic from_origin/Affine multiplication; no failed gates |
| Test app/call |ap-y73U6fZi1rVRFrpyiVGcpw / fc-01M9GKJCTYB8130BNQY0R755XJ |
| Live app/call |ap-u4hm0ZNi2mkcn89kSQb3Ja / fc-01M9GKM9VTC61D46YPZT2Y59BR |
| Test/live image |im-PPxOx18JnDa3FTmQX9FuLu |
| Environment |Python3.12.10,Rasterio1.5.0,GDAL3.12.1,NumPy2.2.6,boto3/botocore1.43.0 |
| Live status |c2a_decoder_probe_passed_mask_and_embedding_gates_pending; completed |
| Scope |First20200108 reflectance/SCL pair;12 fixed cases,24 unique132px halo raster windows |
| Actual returned payload |93,955,576bytes;359 Range GETs;2 HEADs — exactly within approved caps |
| Decoder elapsed |75.640544246s; startup/build additional |
| Child result |exit0,no timeout,no unexpected block,no transport failure; final accounting |
| Excluded work |No weights,embeddings,fits,B2 writes or local pixel arrays |

All headers, CRS/transforms/dimensions, band order/types/nodata/provenance and
decoded shape/finiteness/SCL-schema checks passed. Per-window hashes and
diagnostics are recorded, not source pixels. No new whole-raster SHA verification
is claimed from these range reads. This is a one-scene technical decoder result,
not citywide validation, full mask acceptance or forecasting accuracy.

### Immutable output identities

Under `results/scientific_design_review/clay-design-1.0.0/`:

| Artifact | Bytes | SHA256 |
|---|---:|---|
|decoder-isolated-diagnosis-attempt-1.json|8254|4d1a7e724a5ff68882efcd124e048dc3cfd26fa62a05a53f4fed822a1f37b0bf|
|real-image-decoder-tests-attempt-2.json|4207|aaa5ab730311dcd1863416de369d37ae488357898f518d1202bf2785a23e9e1e|
|real-image-decoder-attempt-1/receipt.json|196546|1220d755e56e263e1868722697448669467092ff2fe1775c7ac4c720630fc0d1|

Also saved `decoder-native-fix-verification.json` and `decoder-completion.json`.
Original native-abort observation, jobs/reservations and all earlier artifacts
remain unchanged. **Do not rerun populated attempts or reacquire this scene pair
to recreate the same decoder evidence.** Final Modal log collection timed out
after the receipt was saved; CLI exit0/App completed and child exit0. No retry.

### Remaining scientific gate

Bind the AOI mask/boundary source, then scope mask/normalization/date-support
and label diagnosis. Source extent alone is not an AOI mask. No full288-patch
extraction, new checkpoint download, embedding batch, relabelling or training
is approved by completing C2a. Baseline and exposed benchmark remain unchanged;
Phase8 stays paused and accuracy improvement remains unmeasured.

## Current: C2a synthetic worker aborted; live probe NOT started — 10 December 2026

User approved the presented 93,955,576-byte decoder-only scope. Implemented
`src/datasets/clay_decoder_probe.py`, synthetic GeoTIFF tests and
`clay_decoder_job.py`. The first action was offline Modal testing, with no B2
secret attached to the test function and no live probe submission.

App `ap-Ft7RsaKPabf0tXo3hrhAlb`, call
`fc-01M9GJ7NA0GEQ32V5WEPRSAAGX`, image `im-QpnIQPj3nyAYzZEWRYtUgS`.
Rasterio1.5.0 was installed over the pinned P1 SDK/Python base; NumPy2.2.6 was
retained. The worker emitted **Fatal Python error: Aborted / SIGABRT, exit134**.
Trace: `rasterio.open()` called by `execute_decoder` during the parametrized
synthetic schema/scope-failure test. The returned trace does not identify the
test parameter or establish the underlying native-library cause. Do not turn
partial pytest progress dots into a passing test count.

Stopped and reported immediately; no automatic retry or dependency/permission
change. Explicit exact-app cancellation then succeeded; the CLI reported no
running containers. The first cancellation command requested confirmation and
made no change; after checking CLI help, `--yes` cancellation returned exit0.
No live B2 payloads, project pixels, weights, fits or B2 writes occurred.
The scientific inputs used in testing were generated synthetic GeoTIFFs only.

The native abort prevented a normal worker/test receipt from returning. Kept
the original test job/reservation and saved a separate control-plane observation:
`results/scientific_design_review/clay-design-1.0.0/real-image-decoder-tests-attempt-1-failure-observation.json`.
This is failure evidence, not a successful or complete worker receipt. The
normal test receipt and live output directory do not exist; never resubmit the
reserved attempt1 or bypass the passing-current-hash test gate.

Next work is diagnosis and crash-contained synthetic testing before any live
read. Review custom-opener exception handling and native-library versions;
keep byte/block denial intact. A native abort cannot be caught by Python's
`except Exception`, so test-process isolation and parent-side failure evidence
must be considered. Do not guess the cause, blindly upgrade dependencies, or
claim that successful normal reads establish safe failure handling. P1 and C1
remain completed; C2a is blocked on this engineering failure, not on B2 auth.
Earlier proposed/pending C2a text below is history superseded by this status.

## Current: approved P1 completed; saved-range review completed - 10 December 2026

User requested completion immediately after the exact P1 scope was presented;
executed that bounded metadata scope only, not blanket data/weight/training.
The live wrapper was implemented and tested first. Published case bounds have
sub-nanometre floating-point round-off; replaced exact comparison with fixed
absolute1e-6 metre tolerance, zero relative tolerance. Integer grid identifiers
still define the window; tests accept measured round-off and reject0.1mm shifts
and nonfinite values. No window movement or schema weakening to force a run.

### Measured execution evidence

| Gate | Result |
|---|---|
| Wrapper tests |136 targeted passed1.14s,Python3.12.10,zero worker outbound attempts |
| Test app/call |ap-I04uDQmqwsuQn59HvflrME / fc-01M9GGSF7WZZW93ZAWSA2P9Q8H |
| Live app/call |ap-IbzLHWE7Wzngpf6qnBTtge / fc-01M9GGVHV6JXVQ8KHW7R3DHWQ8 |
| Live status |p1_metadata_complete_primary_ranges_only; gate completed |
| Actual metadata traffic |196,608 returned bytes,48 Range GETs,48 HEADs |
| Worker elapsed |24.414401524 seconds; builds/startup additional |
| Versions |boto3/botocore1.43.0; frozen C0 Python base |
| Mutations/expensive work |No B2 writes, pixels decoded, weights or fits |

Fresh immutable outputs under
`results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/`:

| File | Bytes | SHA256 |
|---|---:|---|
|range-plan.json|331004|78e4025f646eae361d9435a40c96f8aef56824e3d2e4484a0ad2be442662673c|
|receipt.json|25865|b4fad6ee9cd4328303ed2ce70a204c903364a9aedbca99d411017fe2b004c4e2|
|source-lock.json|54996|9d5489a0ce8622894f1cb46f222ffd728ae750848128ab16fdbbe244f38009bb|

Wrapper tests receipt SHA256
`65ba54778a1715665b8b37394f1feb4dde0d29bf3ec9286bc06b4aa0835fbe51`.
Test image im-JUUGBDZz7yaXKGkCXVF2VD; live image im-ndn8X6dexkgcc4HVm7TgaL,
same tested source hashes and pinned SDK/base. A new source-copy layer was
built; record both image identities rather than asserting they were identical.
All jobs/reservations and prior attempts retained. Do not rerun populated P1.

### Saved-metadata range review (no new B2 reads)

Modal app ap-K21la87IwdtSfMgOy5f1S5, call fc-01M9GH1ZKGDVC5EYW2VMNYQ4VH.
Eight synthetic review tests passed0.08s, followed by hash-pinned metadata
review with zero outbound attempts. Checked new window geometry against the
old same-version transforms and recomputed block accounting on Modal only.
Saved `real-image-range-review-attempt-1.json`135645bytes, SHA256
`a26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183`.

- 288 physical cell-date patches,576 raster windows,36 cell-years.
- Primary compressed tile intervals:1,931,320,898bytes.
- Candidate256KiB block envelope including observed metadata:
  **2,034,136,392bytes /7,768 range GETs** across48 sources.
- Deterministic first-scene pair:2020,
  S2B_MSIL2A_20200108T045159_N0500_R076_T44QQE_20230428T212829,
  reflectance and SCL,12 fixed cases/24 raster windows.
  Candidate **93,955,576bytes /359 range GETs /2 HEADs**.

These are future candidate traffic measurements, NOT bytes downloaded. They
include primary tiles and observed metadata only. Decoder masks/overviews/read-
ahead coverage is not proven; unexpected requests must fail closed, not expand
the allowlist. No newly verified whole-raster hash or accuracy result.

### Next proposed C2a decoder-only scope, not executed/approved

First implement/test the exact-range decoder wrapper on Modal with synthetic
TIFFs. Then seek approval for only the first-scene pair/12 fixed cases above:
2CPU/4GiB,600s timeout,retries0; max93,955,576payload bytes,359GETs,2HEADs;
no weights/GPU/training/B2 writes. No retries if an unexpected block is needed.
New create-only local directory
`results/scientific_design_review/clay-design-1.0.0/real-image-decoder-attempt-1/`,
receipt/diagnostics <=2MiB; no pixel arrays returned. B2 output paths:none.
Expected2-5minutes; worker compute ~$0.0042-0.0105,~$0.0211 at600s at the
already checked Modal list rates; builds/API/storage/network additional,
not a billing cap. Decoder success would establish read/shape/schema behaviour
only, not final patch acceptance or image feature quality.

The full mask/inference pilot must separately bind its AOI-mask/boundary source
and any extra bytes before execution. Source-extent support is not an AOI
mask. Label D0/D1 inputs and scopes, checkpoint reacquisition, independent
references and confirmatory evaluation remain separate unresolved gates.
No full-batch/image/weight/training approval inferred from P1 completion.
Earlier pending-P1/old source-hash statements below are preserved history.

## Current: P0 and synthetic P1 orchestration verified - 10 December 2026

The two test-fixture mistakes below are corrected; production geometry was
not weakened. Attempt3: **97 passed** on Modal app
`ap-WKEnACtp9KvqEn1VQPEAWY`, call `fc-01M9GFESN6BG3R2CF4EHZEVBJ6`.
Added stdlib-only bounded transport/primary-TIFF parser and pinned-reference
orchestrator, adapted from the existing preflight parser without modifying it.
Attempt4 reader/integration tests:122 passed. Final attempt5: **125 passed
in0.41s**, app `ap-AfDhJ6AN3Dl1qsnfHhWiPF`, call
`fc-01M9GFR34DXWDEM2NWQCVHK7YV`, Python3.12.10, worker0.860s.
These are targeted tests, not a new full-repository regression count.

Coverage includes correct132px halo geometry, clipping/outside-source records,
sparse/planar-separate/shared tile ranges, band/CRS/version/cutoff identities,
explicit rejection messages, classic/BigTIFF in both endian orders, complete
synthetic TIFF-to-range-plan integration, exact48-source orchestration,
injected third-source stop, bounded cache/last block, pre-request budgets,
unbounded GET/write/list/latest-version rejection, and response-body closure.
Synthetic reference pins are monkeypatched only inside tests; real constants
remain fixed. No secrets attached, no actual B2/project data/weights/fit, and
zero worker outbound attempts. Public pricing page was read separately.

Files: `src/datasets/clay_range_plan.py`, `src/datasets/clay_metadata_reader.py`,
their unit tests and `clay_range_plan_job.py` (synthetic test/collect only).
Planner SHA256 `49749a8810fbb4e1418d7d338a48e1fabe865c85a6a325247133cf0dd5b3b824`;
metadata reader SHA256 `4384f5e4390badfe6083556a7a5c09214ec4ca51e0a84958daca67947447f698`.
Immutable final receipt887bytes:
`results/scientific_design_review/clay-design-1.0.0/range-planner-synthetic-attempt-5.json`,
SHA256 `9b54d426386ca628bf1012c9836dba036815d6db89fcb4f0d730add5ed788989`.
All earlier receipts/jobs/reservations retained; no populated attempt reruns.

**Next approval gate: P1 live metadata only.** The pure orchestrator is tested,
but a live Modal wrapper still needs to bind the approval, source receipts,
no-retry B2 client and create-only split output transport; test that wrapper
before its first live call. Synthetic tests do not establish actual source
availability or complete C2 decoder traffic. The P1 scope below is unchanged.
Current [Modal list rates](https://modal.com/pricing), checked10December2026,
remain $0.0000131/core/s and $0.00000222/GiB/s. Proposed2CPU/4GiB worker
compute is ~$0.0042-0.0105 for120-300s, ~$0.0211 at600s. Startup/build,
storage/API/network charges are additional; not a billing cap.
No live P1 approval, B2 read, C2 acquisition or training inferred from this work.
Earlier failed/unimplemented statements below are retained historical entries.

## P0 attempt2 stopped - 10 December 2026

Corrected the synthetic tie-point fixture, retained production validation and
added exact rejection-message checks plus five boundary/schema/dedup cases.
Modal `ap-2cBJoRnJZs1uZMAY2I3OE6`, call `fc-01M9GFC83ZA5KF8BE797S86TZK`:
96 passed,1 failed in0.32s. Remaining failure is an incorrect test expectation
row159, not planner geometry: `(2000000-1998250-660)/10=109` is the correct
halo row. Stopped/reported without automatic retry; immutable attempt2 receipt,
job and reservation preserved alongside attempt1. Zero outbound/B2/data/weight
reads or fits. P0 remains unpassed. Next fix is the expected row assertion,
then a fresh synthetic attempt; no production validation weakening or P1 access.

## P0 attempt1 stopped - 10 December 2026

Pure range planner and synthetic-only runner implemented. Modal app
`ap-3GtxnL681HzBB5jXbRD8Lk`, call `fc-01M9GF316YARGRPDT221606EAN`:
88 passed,4 failed (0.39s pytest). The new synthetic fixture's TIFF tie-point
tag33922 has five values, while the planner correctly requires six. Valid-path
tests stop at this check; intended negative-path coverage must be rechecked
after fixing the fixture. Do not weaken production georeferencing validation.
Failure receipt saved at `clay-design-1.0.0/range-planner-synthetic-attempt-1.json`
under the scientific-review results root, with job/reservation. No automatic
retry, fixture fix, B2/network requests, weights/project data, or fits after
failure. P0 remains incomplete; preserve attempt1. Next continuation needs a
corrected fixture and fresh create-only synthetic attempt, not real-data access.

Prepared 10 December 2026. **Specification only; execution not approved.**
Follow `sentinel-research-roadmap.md` and
`clay-compatibility-and-label-diagnosis.md`; this is not a replacement design.

## Completed prerequisite

C1 passed on Modal L4: app `ap-bTz1beETVoP10pXKD3Kthl`, call
`fc-01M9GCHX54FCC6QQ1GC2N62TDB`. The exact checkpoint, restricted loading,
265 encoder keys and six synthetic forwards passed. Receipt SHA256:
`d4ed0d2abcc8c0025187c506626f1368c4b787d6451fb9d5b0a1fec42a5effdc`.
This establishes technical compatibility, not label validity or accuracy.
Do not repeat C1. Its remote temporary checkpoint is not a reusable stored copy.

## Sequence and approval boundaries

| Step | Work | Permission boundary |
|---|---|---|
| P0 | Implement source-lock planning and test with synthetic TIFFs on Modal | No B2, real imagery, weights or fitting |
| P1 | Read bounded TIFF metadata from the 48 already pinned scene rasters | Separate metadata-only execution approval |
| P2 | Review measured larger-window ranges and publish exact pixel/inference proposal | No pixel reads or weight transfer until approved |
| C2 | Extract approved patches, frozen-encoder inference, QC and pooling | Separate exact data/weight/GPU scope |
| D0/D1 | Reconcile existing label tables and saved date evidence | Independent exact table/read scope; can proceed without C2 |
| D2/D3 | Matched-date DW sensitivity and independent physical references | Separate acquisition/reference protocols |

No training or production embedding batch belongs to this proposal. Phase 8
remains paused. Existing baseline, labels and exposed benchmark stay unchanged.

## P0/P1 source contract

Use the exact 12 cases, three epochs (2020/2022/2024) and eight selected scenes
per epoch: 288 planned case-date rows, 36 cell-years. No case reselection.
Inputs are saved locally; scientific planning calculations run only on Modal:

| Saved input | Identity |
|---|---|
| `review-1.2.0/image-review-plan.json` | SHA256 `ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe` |
| `review-1.4.0/individual-date-preflight.json` | SHA256 `26636575cb8986f4797e0b2eeb6e43e7f04efdc348e3f9b6d1e10bf965bea7d4` |
| `review-1.4.1/patch-review-receipt.json` | SHA256 `9649158d45f84223ca6209dc25d9d1d22777f12593dd4d46b96d664c11b4d9f1` |

Paths above are under `results/scientific_design_review/`. Preserve original
bytes. Bind configuration and implementation hashes in each new receipt.

The preflight already records 48 exact keys, versions, lengths and manifest
hash bindings: 24 six-band reflectance stacks and 24 SCL rasters in bucket
`satilliate-images`, under
`vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/{epoch}/`.
The saved `scene_sources` supplies the exact list; do not reconstruct names,
list prefixes, resolve latest versions, or traverse manifests automatically.

The old receipt contains ranges selected for 74-pixel windows, not a complete
new 132-pixel plan. **Neither its old range set nor its 1,837,790,536-byte
pixel approval authorizes the larger footprint.** New intersections require
full primary-IFD tile offsets/counts. Reuse any demonstrably sufficient saved
metadata; otherwise obtain the P1 scope below, never infer compressed offsets.

### Proposed P1 scope, not approval

One Modal Python 3.12 CPU worker, 2 CPU, 4 GiB, timeout 600 seconds, retries 0.
Only explicit-version HEAD and bounded metadata Range GET for the 48 locked
objects. No version listing, manifest fetching, source pixels decoded, GDAL
read-ahead, weight download, GPU, B2 writes or fits. Metadata-aligned blocks can
contain incidental compressed bytes; they must be counted, not described as
zero raster traffic.

Hard proposal ceilings: **16,777,216 returned B2 payload bytes, 4,096 Range
GET attempts and 48 HEAD attempts**; disable SDK retries and charge requests
before issuing them. Metadata block size 4,096 bytes, tag extent <=262,144
bytes, IFD entries <=1,024. Use the existing bounded TIFF parser and cache;
fail before any request exceeding scope. Record all actual intervals and bytes.
Transport headers/provider overhead are additional. No full-raster fallback.

Expected 2-5 minutes including startup; 10-minute worker timeout. Historical
7 December rates documented in the individual-date review imply roughly
US$0.004-0.011 worker compute for 120-300 seconds, US$0.021 at timeout.
These are planning estimates, not verified current prices or a billing cap;
builds, tests, network, B2 and control-plane charges are additional. Refresh
pricing when presenting final execution approval.

New create-only P1 directory:
`results/scientific_design_review/clay-design-1.0.0/real-image-preflight-attempt-1/`.
Proposed files: `source-lock.json`, `range-plan.json`, `receipt.json` (combined
<=16 MiB; receipt <=2 MiB). Reservation and call ID must be saved before
collecting the same call. Refuse populated output/reservation; no auto-resubmit.
**B2 output paths: none.** No new image panels, pixels or weights returned locally.

P1 must report exact deduplicated compressed ranges and aligned block ceilings
for C2, including TIFF metadata and any decoder requests. An unknown request
must fail closed. A primary-tile estimate alone is not a complete GDAL budget.

## C2 fixed adapter and validation contract

- EPSG:32644, existing 10 m transform; 128x128 patch centred on the 500 m cell.
  Core `[39:89,39:89]`; read 132x132 with radius-2 mask halo, then crop.
  No resizing, reprojection, raw SAFE fallback or interpolation.
- Bands B02/B03/B04/B08/B11/B12, unit surface reflectance. Normalize
  `(10000*r-mean)/std` with exact six means/stds in the frozen design YAML;
  do not reapply BOA offsets or clip valid values. Reject wrong band identity.
- Existing SCL validity/dilation plus finite six-band/nodata, AOI and source
  support. Reject unknown SCL values. Separate exclusion counts and denominators.
- Invalid fraction <=5% separately for 2,500 core and 13,884 context pixels.
  Keep rejected records; thresholds are proposed engineering gates, not proven
  scientific quality thresholds. Zero-fill after normalization; mask separately.
- Float32 `[N,6,128,128]`; exact wavelengths, scalar tensor GSD10; zero time
  and latlon metadata. Frozen encoder, no gradients/augmentation/head fitting.
  Preserve 256 ordered tokens, exclude CLS in geometric valid-overlap pooling;
  output core/context vectors of length1024 each. Check finite values, support,
  repeatability and controlled masked-value invariance.
- Acquisition Jan1 inclusive to Apr1 exclusive UTC. At least four accepted
  unique dates per cell-year; equal-date means. Missing representations remain
  explicit. 2024 is endpoint diagnosis, never an input to a 2022 forecast.
- Preserve all 288 QC rows and 36 cell-years, including failures/rejections.
  Date vectors only for accepted dates. Hash/version-bind every source and
  artifact. Range reads cannot establish a newly verified full-raster hash.

C2 uses the already verified checkpoint/code/dependency pins and strict loader
from C1, but needs a **fresh explicit 5,158,764,629-byte weight-transfer scope**
unless an independently approved persistent source is established. Do not
assume the temporary C1 worker retained weights. C2 GPU resources, forward
count, source bytes, complete request budget and cost remain unresolved until
P1 and implementation measurements; do not submit an approximate pixel budget.

## Independent label diagnosis

D0 must reproduce 25,484 cell-year and 19,113 transition rows over 6,371 cells;
preserve original labels/cohorts and separate prospective-issuance flags. Verify
BF endpoints and deltas with absolute tolerance1e-10; frozen growth rule remains
`delta >= 0.10`, not a probability threshold. Report negative changes, large
drops, stability, near-threshold cases, reversal trajectories and fixed BF,
observation-support and geographic strata, with missing denominators.

The four-object audit already succeeded; do not rerun unchanged summaries.
Its aggregate receipt is not the complete row data. A new full-row join needs
exact pinned table versions/hashes/bytes and a separate approved read scope.
D1 reuses saved 288 date statistics and 36 panels, never rerenders them. Verify
scene/case uniqueness and distinguish source-nodata from SCL rejection.
Neither stage may relabel, train, infer independent truth, or fabricate per-date
DW probabilities from seasonal aggregates. D2 and D3 remain separate gates.

## Completion criteria and remaining decisions

This planning step is complete when the staged contract, existing evidence and
unresolved quantities are explicit. **P0 implementation/tests and P1 execution
are not claimed complete by this document.** Next implement/test P0 on Modal,
then present its measured readiness and P1 scope for approval. Stop/report any
error; preserve bounded failure evidence; no automatic retry.

Unresolved: complete larger-footprint offsets/ranges; decoder metadata coverage;
exact C2 resource/byte/request/cost scope; D0 full-row inputs; checkpoint-specific
pretraining overlap; independent dated references; and a fresh confirmatory
evaluation with operational precision/review-capacity criteria. None is settled
by passing C1. No accuracy improvement or 2030 forecasting claim is permitted.
