# Vizag GeoAI

## Current status - 14 December 2026

**Corrected Clay comparison completed and independently reviewed: added value
not established.** On the same 4,062-cell 2020→2022 development cohort, observed
AP was **0.0889 for the tree control** and **0.0717 for Clay**. At the fixed
top-10% rule, tree precision/recall were **9.58% / 28.68%**, Clay **7.37% / 22.06%**.
AP is not accuracy; neither result supports deployment. All paired Clay AP-gain
intervals include zero. Training-fold scores do not carry over to development;
the unresolved 2022 label dip and temporal validation need scientific review.
No automatic model promotion, new architecture search or benchmark tuning.
[Full matched results, uncertainty and evidence](docs/clay-controlled-screen.md).

The full 32-raster extraction passed hashes, masks and corrected precision
parity; all outputs are create-only under `clay-screen-1.0.1`. Original baseline
and exposed 2022→2024 benchmark remain untouched. No B2 writes or Git publication.

### Earlier 14 December repair checkpoint

**Clay parity repair completed:** the real pilot confirmed an import-time
precision mismatch. Legacy settings reproduced all 79 saved date vectors
exactly; corrected highest precision passed unchanged date/season/permutation
gates for every tested batch size (1–64). All 96 input/mask/QC identities match.
An independent offline review reproduced the failed old seasonal comparison and
verified the separate corrected reference. **158 Modal regression tests passed.**
The production forward now checks actual settings before and after inference.
Original outputs were preserved; full-batch retry and fitting were still pending
at that repair checkpoint. The completed comparison is reported above, without
an accuracy-gain claim. [Correction and evidence](docs/clay-precision-correction.md),
[current handoff](tracking/handoff.md), [frozen screen design](docs/clay-controlled-screen.md).

**14 December update:** the original Clay full-batch result was collected
read-only. Source/checkpoint hashes passed, but pilot-vector reproduction failed;
no validated batch embeddings or new matched-model comparison scores followed.
At that collection checkpoint the cause remained unresolved and no experiment
was restarted; the targeted follow-up above is subsequent work. See the
[client explanation PDF](results/client_refinement_2026_12_14/Vizag_GeoAI_Feature_Refinements_and_Model_Plan.pdf)
and [editable Word copy](results/client_refinement_2026_12_14/Vizag_GeoAI_Feature_Refinements_and_Model_Plan.docx).
The 12-page guide explains data, features, labels, real image evidence,
algorithms, evaluation and current blockers in order. Earlier running statements
below are historical checkpoints, not a new performance claim.

**Controlled Clay adds-or-not comparison in progress**, under the user's latest
delegated execution authority. [Frozen design and evidence](docs/clay-controlled-screen.md).
145 offline tests and same-image L4 batch64 determinism passed; pinned 2018/2020
metadata, cohort and independent lineage checks passed. Frozen extraction then
matched A/B/B_tree/C evaluation uses train2018→20 and develop2020→22 only.
No improvement claimed yet; existing baseline and exposed benchmark untouched.
The earlier metadata-only proposal below is historical, not the active scope.

**Real-image Clay A1 engineering acceptance and saved-output review passed**
on Modal `sankar132095/main`, Python 3.12. The tested pipeline decodes 2020
Sentinel imagery, applies the frozen masks and normalisation, and extracts
features using the pinned, frozen Clay encoder. It does not train a predictor.

- **282 targeted offline tests passed**, followed by a same-image L4 synthetic
  whole-pipeline check and the single approved real-image run.
- **96 cell-dates checked; 79 date embeddings accepted; 11 cell-year means.**
  One cell explicitly abstained because of context/AOI validity. No invented
  vector or relaxed mask rule was used to fill that gap.
- Exact checkpoint/source pins, 359 block and 24 decoded-window hash matches,
  all 96 core-mask comparisons, and 237 repeat/invariance forwards passed.
- An offline Modal review verified output hashes, numeric schemas, mappings,
  exact cell means, abstention and transfer accounting. Three create-only
  artifacts total 3,213,348 bytes. No B2 writes, model fits or label changes.

**What this establishes:** the image-to-embedding engineering path works for
this bounded 2020 check. **What it does not establish:** improved prediction,
physical label validity, citywide coverage, a trained redesigned model or a
valid 2030 forecast. The 2022 label dip remains unresolved; Phase 8 stays paused.
Existing baselines and the exposed benchmark are preserved. This paragraph
describes A1 completion; the later controlled screen above is now active.

**2018 source plan prepared:** an offline saved-evidence inventory passed67Modal
tests and identified8scene pairs/16historically pinned rasters. No new B2access
or imagery downloads. The [metadata-only proposal](docs/clay-2018-source-admission-proposal.md)
sets an unapproved7,045,029-byte ceiling; no pixel extraction or training is
authorised. Next: approve/test that separate reader and resolve the remaining
scientific-design choices before an embedding batch or controlled model fitting.
See [A1 results and evidence](docs/clay-a1-execution-approval.md),
[completion route](docs/forecast-completion-route-and-clay-acceptance.md), and
[evaluation review](docs/forecast-evaluation-review-2.md).

## Historical checkpoint - 11 December 2026

The **12-cell observation-set diagnostic is complete**, including the original
canary and the remaining eleven fixed cases. **93 acceptance/regression tests
passed on Modal** before the new batch. The same tested image completed
6 metadata checks and 33 small pixel downloads (669,504 bytes) in 42.2 seconds
of worker time, with **zero B2 requests, fitting or label changes**. A separate
offline Modal review verified request limits, all twelve AOI counts, common
support and exact threshold arithmetic.

| Diagnostic transition | Scorable fixed cells | Different >=10-point status between observation sets |
|---|---:|---:|
|2020–2022|12|0|
|2022–2024|12|2|

All twelve cells retain 2,500 common valid pixels across three years. The four
drop/rebound cases still show a 2022 dip under both full-season and selected-date
observations. **Selecting eight dates does not resolve that anomaly.** These
outcome-stratified examples do not estimate citywide error or physical truth;
the threshold comparison is not a replacement production label. The next gate
is joint Sentinel/SCL support and target/claim review before real-image model
acceptance and controlled evaluation. No accuracy improvement is established.
See [measured results and evidence](docs/dw-observation-sensitivity-results.md).

Historical manifest review is complete: all three version-pinned Dynamic World
manifests passed hash, schema, grid, boundary and output-binding checks. Their
source lists match the current catalog: 33/32/31 assets for 2020/2022/2024,
forming 33/32/29 acquisitions. The approved run read exactly 11,844 B2 bytes
with 3 HEAD and 3 GET requests, zero operation errors and no writes.

The execution-wrapper packaging defect was corrected by explicitly pinning
dependencies and copying/hash-checking all regression fixtures. **113 affected
tests passed on Modal Python3.12.10**, zero outbound, before execution on the
same image. The failed test attempt remains preserved. Earlier evidence also
verifies all24 selected source acquisition identities and explains12 old query
misses as a time-filter defect.

Nine source/Dynamic World clock differences are recorded rather than hidden;
their cause is unknown. Historical per-asset algorithm versions/pixel equality, matched-date label
comparison and redesigned model evaluation remain open. The 2022 label dip is
not explained. Existing labels, baseline and exposed benchmark are unchanged;
No new Sentinel imagery, weights, training or Git publication occurred; the
three small DW tiles above are the only new pixel downloads in this increment.
[Measured evidence and remaining gates](docs/clay-compatibility-and-label-diagnosis.md).

## Previous checkpoint notes (historical)

**Latest finding, 11 December 2026:** monthly metadata queries now return results.
January 2020 passed; February exposed an asset with a 902.154-second timestamp
offset, exceeding our assumed 900-second rule. The previous matching query also
excludes that asset. This is evidence against our universal 15-minute assumption,
not proof of corrupt satellite data. 50 Modal tests passed; the live run stopped
and retained the exact rejected metadata. Canonical matching remains unresolved;
no label changes, B2 access or training occurred.

**Latest, 11 December 2026:** precise rejected-timestamp diagnostics are
implemented; 39 offline Modal tests passed. Live diagnostic attempt 5 then
timed out on the 2020 seasonal metadata query at 120 seconds (no HTTP status
received). The 24 selected queries succeeded and their partial evidence was
preserved. No automatic retry, B2/pixel access or training followed. D2 remains
blocked; a longer timeout alone is not a reliable solution.

**Latest execution, 11 December 2026:** the 120-second timeout allowed the 2020
seasonal metadata request to return HTTP 200. Attempt 4 then stopped at the
asset epoch/window/time sanity check; this is a validation error, not an HTTP
error or another timeout. All 24 selected queries also returned HTTP 200.
34 offline Modal tests passed before this attempt. The rejected seasonal rows
were not retained, so the precise failing timestamp is not established. D2 and
the project remain incomplete; no further request, B2 access or training followed.

**Latest, 11 December2026: D2 partial metadata reviewed; seasonal gate incomplete.**
33 executor tests and10 saved-evidence review tests passed on Modal. Corrected
SDK comparison/discovery handling and preserved partial responses on failures.
Unique exact matches:3/8 selected scenes in2020,5/8 in2022,4/8 in2024. No-match
does not prove imagery is absent. Seasonal metadata collection timed out;
matching/provenance and the2022 label dip remain unresolved. No new pixels,
B2 reads, weights, training or prediction-improvement claim. D0/D1 remain complete.
[Measured results, failures and remaining gates](docs/clay-compatibility-and-label-diagnosis.md).

**Current, 11 December 2026: validation blocker fixed; D0/D1 diagnostics complete.**
All 90 targeted tests passed on Modal. The approved D0 audit reconciled 6,371
cells, 25,484 cell-year rows and 19,113 transitions using exactly 1,125,075
pinned B2 bytes. Original labels/baseline preserved; no fitting or B2 writes.
The 2022 dip persists on a fixed cohort, but its cause is not established.
Matched-date Dynamic World diagnosis and independent validation remain open;
no predictive improvement or project-completion claim follows from this audit.
[Measured results and next scientific gate](docs/clay-compatibility-and-label-diagnosis.md).

**Latest, 11 December 2026: label-quality track resumed under Astra's plan.**
D1 validated 288 saved date statistics on Modal and separated source-missing
support from existing-mask rejection. All 32 targeted tests passed; no new
imagery, B2 reads, fits or label changes. D0 fixed-stratum/trajectory helpers
are synthetic-tested, with exact real-table scope awaiting approval. These
sample findings do not establish the cause of the 2022 label anomaly.
[Evidence, limitations and next D0 scope](docs/clay-compatibility-and-label-diagnosis.md).

**Latest, 11 December 2026: decoder blocker resolved and live probe passed.**
The cause was isolated and the native callback boundary fixed without relaxing
read limits. 169 targeted tests passed on Modal. The approved scene-pair probe
decoded 24 raster windows for 12 cases in 75.64 s, using 93,955,576 bytes within all
caps. No weights, embeddings, training or B2 writes. Mask/label validation and
model evaluation remain open; no accuracy improvement is claimed.
[Verified fix, real results and remaining gates](docs/clay-real-image-pilot-proposal.md).

**Latest, 10 December 2026: decoder test blocker identified.** The offline
synthetic decoder worker aborted inside Rasterio/GDAL during failure-path
testing. The app was stopped; the live B2 probe was not started. Failure
evidence is preserved. Native failure diagnosis/containment must pass before
real image decoding. C1 compatibility and P1 metadata checks remain complete.
[Current evidence and blocker](docs/clay-real-image-pilot-proposal.md).

**Latest, 10 December 2026: live image-source metadata preflight completed.**
All48 pinned rasters passed using196,608bytes,48GETs and48HEADs on Modal.
136 targeted wrapper tests passed; an8-test saved-metadata review measured
the larger-patch read plan. No image pixels decoded, weights downloaded,
training or B2 writes. Decoder/mask/label validation and model evaluation
remain open; no claim of improved accuracy or whole-project completion.
[Measured evidence and next bounded scope](docs/clay-real-image-pilot-proposal.md).

**Latest, 10 December 2026: larger-patch planner and metadata safety tested.**
125 targeted checks passed on Modal, including synthetic TIFF parsing,
48-source orchestration, byte/request caps and stop-on-error. No B2 data,
weights or training used. Real-image/label validation and model evaluation
are still pending; this is not an accuracy improvement claim.
[Current staged scope and approval gates](docs/clay-real-image-pilot-proposal.md).

**Latest, 10 December 2026: Clay compatibility check completed.** The real
checkpoint passed size/SHA verification, restricted loading, exact ignored-key
review and strict encoder loading. All six synthetic L4 forwards passed output
and consistency checks; worker time84.57s. No B2/project imagery, training or
predictive evaluation. This establishes compatibility—not improved accuracy.
[Measured results and remaining gates](docs/clay-checkpoint-compatibility-proposal.md).

**Latest, 10 December 2026:** approved AWS-CDN fix now permits both measured,
provider-documented AWS/GCP download routes without wildcards. **731 regression
tests passed on Modal**; 64 isolated checks cover the torch module skipped in
production (overlap), with two existing warnings. Exact checkpoint/content checks
remain intact. No new weight download, B2/data access, GPU forward, training
or Git push. Real compatibility check still needs fresh execution approval.

**Latest,10December2026:** the approved GET metadata check precisely identified
`host_not_allowed` for documented Hugging Face CDN `us.aws.cdn.hf.co`. The
allowlist already includes GCP but not AWS. Evidence saved; exact-host fix/tests
proposed, no permission change or full retry. No model body read, B2 access,
GPU inference or training. Actual encoder compatibility remains unverified.

**Latest,10December2026:** redirect diagnostics now report a precise safe
reason and endpoint without signed URL leakage. Ranged-GET metadata probe is
prepared but not run live. **720 Modal regression tests passed**; isolated53
checks cover the torch module skipped in production (overlap),two old warnings.
No host widening, new weights/B2/data, training or full retry. Live download
cause and real encoder GPU compatibility remain unresolved.

**Latest,10December2026:** checkpoint attempt3 stopped at the redirect URL
safety guard before body transfer or inference. The rejected endpoint/property
was not captured; previous HEAD routing did not guarantee a later GET route.
Attempt2's verified payload/inventory remains valid. No retry, host expansion,
B2/data access or training. Next is safer redirect diagnostics, not another
blind full download. Real encoder/GPU compatibility remains incomplete.

**Latest,10December2026:** Clay content review now permits only the exact410
measured non-encoder keys, bound to the verified receipt hash. **706 regression
tests passed on Modal**, plus45 isolated loader checks covering the torch module
skipped in production (suites overlap); two existing warnings. No new weights,
B2 access, training or GPU forwards. Final real compatibility check needs a
fresh approved transfer; no predictive improvement claimed.

**Latest, 10 December2026:** Clay checkpoint download and SHA verification
succeeded. Restricted loading and all265 encoder state-schema checks passed.
The planned review gate stopped before inference because410 additional
decoder/teacher/projection keys are not yet approved to be ignored. Receipt
preserved; no B2 access, project-data processing, training or retry. Actual
encoder inference and predictive improvement remain untested.
[Evidence and remaining content gate](docs/clay-checkpoint-compatibility-proposal.md).

**Latest, 10 December 2026:** approved fix adds only the verified
`us.gcp.cdn.hf.co` CDN. **705 regression tests passed on Modal**; isolated
loader suite passed38 checks, covering the torch module skipped in production
(suites overlap). Two existing warnings remain. No real weights/B2/data access,
GPU inference, training or Git push. Prior evidence preserved; actual checkpoint
compatibility and accuracy gains remain untested. A new transfer needs approval.

**Latest, 9 December 2026:** the approved headers-only Modal check identified
`us.gcp.cdn.hf.co`, a documented Hugging Face download CDN missing from our
allowlist. No weights were downloaded or redirects followed. Exact-host fix
and tests are proposed; no host expansion or weight retry has occurred.
Last regression: **693 passed** (one unchanged torch module skipped; two
existing warnings). Baseline/results preserved; no B2 access, training or push.
[Evidence and bounded next scope](docs/clay-checkpoint-compatibility-proposal.md).

**Latest, 9 December 2026:** Clay checkpoint loader and guarded Modal runner
are implemented: **678 regression tests passed**, plus **26 targeted loader
checks** on the isolated torch image (overlapping suites; not additive).
One torch module is skipped in the production image and tested separately;
two existing fixture warnings remain. No real weights/data/B2 access or fits.
Actual checkpoint transfer awaits approval; unknown training/teacher keys stop
for review. No predictive improvement is claimed.
[Verified implementation and exact next scope](docs/clay-checkpoint-compatibility-proposal.md).

**Latest, 9 December 2026:** Clay source environment passed a synthetic CPU
encoder check on Modal; **663 regression tests passed**. Six-band 128x128 input
produced finite 257x1024 output with all spatial tokens retained. Pretrained
checkpoint loading and forecasting gains remain untested. No weights, imagery
or B2 access. [C0 evidence and next checkpoint gate](docs/clay-checkpoint-compatibility-proposal.md).

**Latest, 9 December 2026:** label-evidence reconciliation helpers pass synthetic
checks; **661 tests passed on Modal**. A staged Clay environment/checkpoint
compatibility proposal is prepared. Real checkpoint loading, imagery diagnosis
and predictive gains remain pending. No weights/data/B2 access in this increment.
See [proposal and remaining gates](docs/clay-checkpoint-compatibility-proposal.md).

**Latest implementation checkpoint, 9 December 2026:** Clay preprocessing
adapter and contract guards pass synthetic checks; **649 tests passed on
Modal**. Real encoder compatibility and forecasting gains remain untested.
No weights/imagery downloads, B2 access or model fitting in this increment.
See [adapter specification and evidence](docs/clay-compatibility-and-label-diagnosis.md).

**Latest - spatial uncertainty completed, 8 December 2026:** the observed
tree advantage is **not robustly established**. Paired geographic resampling
(2,000 draws each at 2 km and 5 km) gives AP-difference intervals including
zero at both scales; the recall advantage also includes zero at 5 km.
**631 tests passed**; no model fits or B2 access. Phase 8 remains paused.
[Results, uncertainty and limits](docs/forecast-refinement-contract.md#completed-spatial-uncertainty-check---8-december-2026).
The benchmark point estimates below remain valid but are not proof of superiority.

**Latest - frozen benchmark completed, 8 December 2026:** on 2022-2024,
the selected boosted trees achieve **23.06% recall / 32.09% precision**, versus
matched logistic **19.03% / 30.41%**, at the frozen 0.15 probability cutoff.
Trees find 172 of 746 positive proxy labels, with 364 false alarms and 574
misses. This is a modest observed gain, **not deployment-ready**; probability
error is worse than the constant reference. **628 tests passed** on Modal.
No refitting, threshold tuning or B2 writes. Phase 8 stays paused. See
[benchmark evidence and limitations](docs/forecast-refinement-contract.md#completed-frozen-benchmark---8-december-2026).
The development-only checkpoint below is historical.

**Latest checkpoint - 8 December 2026:** the authorized two-model research
comparison completed on Modal; **627 tests passed**. Boosted trees have slightly
higher development average precision (0.0667 vs logistic 0.0602), but only
7.34% precision at 25.85% recall: **38 true positives and 480 false alarms**.
This is not deployment-ready. The selected model/probability cutoff (0.15) is
saved; the 2022-2024 benchmark remains unscored by this experiment. No B2 writes
or Git publication. Phase 8 remains paused; physical-growth validation is still
unresolved. See [results and frozen next gate](docs/forecast-refinement-contract.md#executed-development-comparison---8-december-2026).

The checkpoints below are historical; the training pause was lifted only for
the bounded two-fit proxy experiment above, not production batch training.

**Latest checkpoint — 7 December 2026:** individual-date Sentinel review is
complete: **36 panels inspected, 288 cell-date records, 48 pinned rasters**.
The successful Modal attempt read **1,837,790,536 bytes in 7,019 requests**;
all saved PNG hashes matched. **617 regression tests passed.** No B2 writes or
model fits occurred. Date-level coverage gaps are documented; four reversal
labels remain scientifically unresolved. **Training remains paused.** See
[date-level findings and the next decision](docs/sentinel-individual-date-review.md#scientific-decision-and-next-gate).

The following composite-review checkpoint is earlier evidence, not the latest
individual-date run:

**Current checkpoint — 7 December 2026:** corrected Modal image review and all
12 diagnostic panels are complete. **602 tests passed** (two existing warnings);
all 36 cell-year checks passed. The run read exactly **350,145,520 bytes** in
1,339 requests, with zero B2 writes or model fits. TIFF-derived allowed-block
planning and plain-JSON failure handling resolved the earlier execution failure.
Four reversal cases remain scientifically unresolved; Phase 8 remains paused.
Earlier failed-run/pending-review statements below are historical, superseded by
the [completed findings and next scientific gate](docs/sentinel-image-review-findings.md). No relabelling or Git
publication occurred.
### Auditable satellite data engineering for urban-growth research

A geospatial research pipeline for **Visakhapatnam, India**, designed to combine satellite
observations, population, road accessibility and terrain for explainable urban-expansion modelling.

**Current milestone (2 December 2026):** Phases 1–5 are complete. Phase 6 Parts 6.1–6.4 are
implemented, published to B2 and scientifically reviewed: each of four experiments has 9,053
training rows and 4,504 temporal-holdout rows, with five buffered spatial validation folds.
The user accepted the Phase 6 qualifications and approved Part 7.2 on 2 December 2026.
Phase 7 is technically complete: the E1 logistic baseline was trained and independently
reviewed on Modal, with seven create-only B2 outputs. **It is not forecast-ready:** temporal
growth recall is only 0.94% (7/746), despite 83.44% majority-equivalent accuracy. The Phase 7
user-review gate remains pending. See the [Phase 6 results and qualifications](docs/phase-6-completion.md),
[training framework safeguards](docs/phase-7.1-framework.md) and [Part 7.2 run record](docs/phase-7.2-baseline.md).

**6 December review update:** Phase 8 execution remains on hold. The first audit
identified label-rate shifts, 167 drop/rebound candidates and an OSM cutoff mismatch.
The approved follow-up cell-evidence audit is now complete: four verified objects,
1,125,075 bytes, zero model fits/B2 writes. Both categorical and probability summaries
show the 2022 dip; observation counts alone do not explain it. These are diagnostics,
not confirmed label errors. Next is bounded stored-image and acquisition-provenance
review, not training. The follow-up metadata run has selected 12 diagnostic/comparison
cells and verified that Sentinel dates are subsets of the larger DW date sets:
3,987,644 bytes, zero raster reads/writes/fits. Image inspection remains pending:
the patch run stopped at its 256 MiB ceiling; compressed-tile sizing needs correction.
See [review plan and completed metadata findings](docs/sentinel-image-review-proposal.md).

[Public demo](https://vizag-growth-demo.mohan1401.chatgpt.site) ·
[Validation evidence](results/phase3/) ·
[Architecture](tracking/architecture.md) ·
[Build plan](plan.md) ·
[Current status](tracking/tracking.md)

> The demo uses real geography with fictional analytics. It is not connected to model inference.
> No measured prediction accuracy or validated 2030 forecast is claimed.

## Engineering highlights

- **Remote-first raster processing:** GDAL windowed reads access bands inside remote SAFE ZIPs,
  avoiding whole-scene staging. In a two-scene benchmark, this used **98.5% fewer transferred bytes**
  and was **2.8× faster** than fetch-to-staging. These are scoped benchmark results, not a
  system-wide performance guarantee. [Benchmark](results/phase3/read_benchmark.md)
- **Scientific correctness before throughput:** metadata-driven radiometric offsets, band-specific
  nodata, categorical SCL resampling, cloud/shadow dilation and minimum observation support.
  [Extraction contract](docs/phase-3.3-extraction-contract.md)
- **Recoverable publication:** versioned output contracts, persistent Modal reservations,
  existing-output checks and exact-version read-back verification. Ambiguous writes stop for
  reconciliation rather than blindly retrying or overwriting.
- **Evidence-backed quality gates:** full-resolution formula checks, independent SHA-256 checks,
  coverage audits and visual review. Numerical anomalies remain visible instead of being hidden
  by clipping. [Scientific review](results/phase3/gate_review_summary.md)
- **Separation of concerns:** local source/control plane, Modal Python 3.12 compute, and Backblaze B2
  persistent storage. Automated tests use synthetic fixtures and fake storage backends.

## Verified results

Checkpoint: **7 December 2026**.

| Measure | Verified result |
|---|---|
| Automated regression | **602 passed**, two existing warnings; executed on Modal |
| Selected input scenes | **32**, eight per epoch: 2018, 2020, 2022, 2024 |
| Scene products | 32 six-band reflectance stacks + 32 categorical SCL rasters |
| Composite products | Four median composites + four valid-observation count rasters |
| Spectral products | Five indices × four epochs = **20 COGs** |
| Total production rasters | **92 COGs**, 13,419,102,871 bytes |
| Analysis raster grid | 10 m, UTM zone 44N, EPSG:32644 |
| Published archive | 16 frozen document/config snapshots + one completion manifest |
| Context features | **25,484 rows**: 6,371 cells × 4 epochs, contract 4.3.1 |
| Modeling datasets | Four feature sets; **9,053 training + 4,504 holdout rows each** |
| Spatial validation | Five contiguous folds, 2 km blocks, 500 m buffer, zero cell overlap |
| Source-epoch leakage check | Zero predictor violations; retrospective-vintage qualifications disclosed |

COG means Cloud Optimized GeoTIFF: a raster format supporting efficient partial reads.

The latest recorded full-suite run is
[available on Modal](https://modal.com/apps/sankar132095/main/ap-Kpuw2WwK30e34XqQ5lMu51)
(588 passed; synthetic all-NaN median and invalid-count dtype warnings).
Automated tests validate implementation behaviour; separate real-data audits validate published
outputs. Neither establishes prediction accuracy.

## Runtime architecture

![Runtime architecture: local source and control, Modal processing, Backblaze B2 persistent artifacts](results/project_report/runtime_architecture.svg)

The existing runtime diagram describes the infrastructure split. The broader
[research architecture](results/project_report/system_architecture.svg) is a **dated Part 3.5
design snapshot**; dashed components were planned at that checkpoint.

The implemented processing sequence is:

1. Inventory B2 objects and reconcile actual study-area requirements.
2. Inspect archive metadata, catalogue epochs and select usable scenes.
3. Correct reflectance using scene metadata; extract aligned AOI windows.
4. Mask invalid observations using band nodata and scene-classification data.
5. Create per-epoch median composites and observation-count rasters.
6. Calculate guarded NDVI, NDBI, NDWI, MNDWI and BSI products.
7. Audit grids, formulas, hashes, coverage and anomalies; publish review evidence.
8. Build and visually approve 6,371 stable 500 m analysis cells.
9. Aggregate the five indices for four epochs plus elevation and slope, preserving per-cell support QC.
10. Acquire one official WorldPop release and dated ohsome/OSM snapshots for every epoch.
11. Aggregate population and infrastructure context into all 6,371 cells with exact-version provenance.

See the [architecture and operational safeguards](tracking/architecture.md) for details.
B2 publication protections depend on cooperative exclusive writers; ordinary object PUT is
**not an atomic create-if-absent guarantee** against unrelated external writers.

## Data and study area

The verified GVMC administrative boundary is **625.15 km²**; processing uses a **5 km buffer**
around it. The buffered study area is larger than the administrative boundary.
[Boundary validation](results/phase1_boundary_check.png)

| Dataset | Role and current state |
|---|---|
| Sentinel-2 Level-2A | Four-epoch imagery; selected scenes processed through Phase 3 |
| WorldPop | Official Global2 R2025A, 100 m rasters for all four epochs; aggregated in Part 4.3 |
| OpenStreetMap | ohsome API v2 historical roads and amenities for all four epochs; aggregated in Part 4.3 |
| Copernicus GLO-30 DEM | Validated and aggregated to cell-level elevation and slope in Part 4.2 |
| ESA WorldCover | Independent Phase 5 audit reference; not used as historical training truth |

The raw inventory contains **280 Sentinel-2 archives, approximately 182.82 GB**, across the
inventoried tiles and epochs. The required tile is `T44QQE`: all **86 required-tile archives**
passed the structural ZIP-directory audit for required assets. This was not a full-payload
integrity hash of every raw archive.
[Inventory](results/phase2/inventory_report.md) · [Reconciliation](results/phase2/missing_report.md)

### Composite quality

Each composite pixel needs at least four valid observations; each epoch must retain at least
99% coverage inside the buffered AOI.

| Epoch | AOI coverage meeting observation requirement |
|---|---:|
| 2018 | 99.6693% |
| 2020 | 99.9107% |
| 2022 | 99.7986% |
| 2024 | 99.3729% |

[Composite audit](results/phase3/composite_validation.md) ·
[Index audit](results/phase3/indices_validation.md) ·
[Archive completion](results/phase3/archive_completion.md)

### Scientific limitation and approved handling

The native review found **11,378 unique outlier pixels in 2018**, **12 in 2022**, and none in
2020 or 2024. Rare negative input terms and denominator cancellation can produce extreme finite
ratios. Original rasters were preserved; the exact physical source causes are not established.

The approved future feature rule excludes only flagged values from the affected index mean,
retains support/exclusion counts, and leaves empty means missing. It does not clip original
rasters or automatically remove whole cells. Part 4.2 implements this rule. The approved downstream
eligibility threshold is 50% usable support per required index/epoch plus valid elevation and slope.

[Approved policy](configs/feature_aggregation.yaml) ·
[Part 4.2 completion evidence](results/phase4/features/contract-4.2.0/part4_2_completion.md) ·
[Part 4.2 scientific review](results/phase4/features/contract-4.2.0/feature_scientific_review.json) ·
[Prediction-quality plan](docs/phase-4-prediction-quality-plan.md) ·
[2018 QC](results/phase3/qc_2018.png) ·
[2020 QC](results/phase3/qc_2020.png) ·
[2022 QC](results/phase3/qc_2022.png) ·
[2024 QC](results/phase3/qc_2024.png)

## Repository structure

```text
configs/               Non-secret, versioned processing and storage policies
src/acquisition/       Inventory, reconciliation and acquisition checks
src/preprocessing/     Radiometry, extraction, masks, composites, indices and QC
src/storage/           Storage backends, manifests, archive audit and publication
src/utils/             Configuration, validation, logging and redaction
tests/                 Unit and integration tests using controlled fixtures
modal_app.py           Remote Python 3.12 image and explicit job dispatcher
results/               Validation reports, QC figures and reviewed report assets
docs/                  Processing contracts, decisions and next-step proposals
tracking/              Status, handoff, engineering decisions and change history
plan.md                Authoritative phase-by-phase implementation plan
```

Runtime datasets, credentials, models and local caches are not source artifacts.
The demo website has its own separate repository and is not embedded in this repository.

## Reproduce the checks

Use a local virtual environment as the **control plane**. Scientific execution and tests run
on Modal Python 3.12; a local Python 3.11 installation can launch the source-based application.
No local geospatial stack is needed for these launch commands.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "modal>=1.5,<2.0" "pyyaml>=6,<7"

# Interactive authentication; select the intended workspace.
modal token new

$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
modal run -e main modal_app.py --action test
```

The application is configured for workspace `sankar132095`, environment `main`.
For the configured remote functions, provision the named Modal Secret `vizag-b2` privately,
with `B2_KEY_ID` and `B2_APPLICATION_KEY`; do not commit credentials or upload a local `.env`.
Bucket and endpoint configuration is in [configs/b2.yaml](configs/b2.yaml).

The test action launches paid Modal compute but does not process production imagery or read/write
real B2 data. Production processing and transfer-heavy audits require separate workload approval.

**Do not rerun populated production contracts.** Existing scene, composite, index, archive and
QC destinations must remain intact. Review [the handoff](tracking/handoff.md) before operating jobs.
There is no production prediction CLI yet.

## Roadmap: from imagery to reliable predictions

| Stage | Status |
|---|---|
| Study boundary and acquisition | Phases 1–2 complete, gate-confirmed |
| Satellite preprocessing, indices and archive | Phase 3 complete, gate-confirmed |
| 500 m research grid | Part 4.1 complete and visually approved; 6,371 validated cells |
| Cell-level satellite/terrain features | Part 4.2 complete; six outputs verified, 6,355 cells meet the approved support/terrain rule |
| Cell-level population/infrastructure context | Part 4.3 complete; 25,484 validated cell-year rows under contract 4.3.1 |
| Assembled feature table | Part 4.4 complete; 25,484 rows, 69 columns, 6,355 model-eligible cells under contract 4.4.0; retrospective-audit qualifications recorded in Phase 6 |
| Built-fraction change labels | Phase 5 complete and gate-approved; 5%/10%/20% sensitivity reviewed and 10 percentage points confirmed as the primary threshold |
| Dataset assembly and splits | Phase 6 complete and scientifically reviewed; qualifications accepted in the Part 7.2 approval |
| Logistic and tree-based baselines | E1 logistic baseline trained, published and independently reviewed; tree experiments not started |
| Evaluation | Temporal AP 0.2929, ROC-AUC 0.7084, F1 0.0184; recall 0.94%, Brier 0.1450 worse than constant reference 0.1409; Phase 7 user gate pending |
| Explanations and infrastructure-pressure scenarios | Planned |

The evaluation plan separates historical transitions for training from a later temporal holdout,
with spatial robustness checks. Measured baseline metrics include average precision, PR-AUC,
F1, Brier score and calibration; the baseline has ranking signal but weak growth detection.
A two-year transition model cannot by itself establish
a reliable six-year 2030 forecast. Any infrastructure-pressure index will be a documented research
heuristic, not a measured infrastructure-capacity deficit.

Phase 0 implementation is complete, with its historical formal gate still pending.
The [quality plan](docs/phase-4-prediction-quality-plan.md) records the approved feature rule and
the safeguards still required for later prediction work. Phase 4 implementation is complete.
Phase 5.1 rejected the original fixed spectral-rule classifier after it under-detected about
85% of the WorldCover built pixels. Corrected Dynamic World contract 5.1.1 masks all four epochs
to the approved buffered GVMC AOI: 15,353,996 valid 10 m pixels per epoch and zero valid pixels
outside it. The final table contains 25,484 unique `(grid_id, epoch)` rows. It preserves all
6,371 cells; 6,368 have raster evidence and three tiny boundary slivers are explicitly unsupported.
Both classified built fraction and soft probability/uncertainty evidence are retained. Phase 5.2
adds 19,113 rows across the 2018–2020 and 2020–2022 training transitions and the fully separated
2022–2024 temporal holdout. Phase 5.3 validated 57,339 threshold rows at 5%, 10% and 20%.
The predeclared 10-percentage-point threshold was explicitly confirmed at the Phase 5 gate on
14 November 2026. Phase 6 then published 18 create-only artifacts (4,552,718 bytes), independently
recomputed and verified from pinned sources. The audit checks reference epochs; WorldPop release
vintages, December-vs-March observation dates and inherited all-epoch cohort selection remain
explicit scientific qualifications. Part 7.2 subsequently published the E1 model and evaluation
artifacts (441,432 bytes); its weak recall and probability calibration are explicitly reported,
not presented as a successful forecast.

## Documentation

- [Authoritative build plan](plan.md) and [live progress](tracking/progress.md)
- [Architecture and decisions](tracking/architecture.md)
- [Read-strategy decision](docs/decisions/ADR-001-read-strategy.md)
- [Part 4.3 completion and provenance](docs/phase-4.3-context-completion.md)
- [Part 4.4 completion, error correction and immutable outputs](docs/phase-4.4-completion.md)
- [Phase 5.1 method history, Dynamic World pilot and current gate](docs/phase-5.1-preflight.md)
- [Phase 5.2 transition-label completion and provenance](docs/phase-5.2-completion.md)
- [Phase 5.3 threshold sensitivity and Phase 5 gate](docs/phase-5.3-completion.md)
- [Phase 6 design and leakage-audit scope](docs/phase-6-design.md)
- [Phase 6 completed datasets, spatial folds and accepted qualifications](docs/phase-6-completion.md)
- [Phase 7.1 training-framework safeguards](docs/phase-7.1-framework.md)
- [Phase 7.2 baseline results, evidence and limitations](docs/phase-7.2-baseline.md)
- [Reviewed academic report — PDF](results/project_report/Vizag_GeoAI_Project_Report_Reviewed.pdf)
- [Editable academic report — Word](results/project_report/Vizag_GeoAI_Project_Report_Reviewed.docx)
- [Report scope and diagram notes](results/project_report/README.md)

The academic report is a **6 November Part 3.5 draft**, with identity/signature placeholders.
Illustrative locality values are not observed predictions. Current implementation status comes
from the later validation evidence and tracking records linked above.
# Latest diagnostic — 14 December 2026

The completed Clay screen did not establish added value. The follow-up offline
Modal diagnosis found substantial label and input shifts: positive-label frequency
19.62% in training versus 3.35% in development, with the drop persisting on the same
locations. This is not a causal explanation or a deployment-ready result.
See [measured diagnosis and remaining validation dependency](docs/temporal-target-diagnostic-results.md).

