# Targeted stored-image review: preparation gate

**Current checkpoint — 7 December 2026:** corrected Modal image review and all
12 diagnostic panels are complete. **602 tests passed** (two existing warnings);
all 36 cell-year checks passed. The run read exactly **350,145,520 bytes** in
1,339 requests, with zero B2 writes or model fits. TIFF-derived allowed-block
planning and plain-JSON failure handling resolved the earlier execution failure.
Four reversal cases remain scientifically unresolved; Phase 8 remains paused.
Earlier failed-run/pending-review statements below are historical, superseded by
the [completed findings and next scientific gate](sentinel-image-review-findings.md). No relabelling or Git
publication occurred.

Prepared and executed 6 December 2026 following user approval. Metadata planning
is complete; no raster payload was transferred. Phase 8 remains paused.

## Completed run and findings

- Modal tests: **574 passed, two existing synthetic-test warnings, 23.67 seconds**;
  [regression run](https://modal.com/apps/sankar132095/main/ap-ALNeIxbgLBoOULgVwSCNtn).
- [Metadata run](https://modal.com/apps/sankar132095/main/ap-l9XgBIRPrhLLS1O0cqRiJC):
  **3,987,644 payload bytes**, nine objects, 15 raster identities checked by HEAD;
  zero B2 writes, model fits or raster payload reads. No production rerun.
- Receipt: `results/scientific_design_review/review-1.2.0/image-review-plan.json`,
  **52,032 bytes**, SHA-256
  `ec4327664cfc8d3e30c85f43bbb76c75c4a21027177b11bd341354d3058567fe`.
- Executor SHA-256 matches receipt:
  `672509784545971e4f4328e5060d472e0b96e3c3486620283c6b6028a62c104a`.
- The terminal session expired before final polling. The create-only completed
  receipt and existing app log (`local entrypoint completed`) recovered completion
  evidence. No data reads were repeated to recover status.

All 12 predeclared case slots were filled: four reversals, four matched stable
comparisons, two sustained-growth cases and one case on each side of the growth
threshold. No unmatched reversals. Candidate pools: 167 reversals, 3,491 stable,
39 sustained-growth, 88 near-below and 86 near-at/above. These are diagnostic
samples, not representative accuracy estimates or causal controls.

| Epoch | Selected Sentinel scenes | DW source assets | DW distinct acquisition times | Common dates | Sentinel-only dates | DW-only dates |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | 8 | 33 | 33 | 8 | 0 | 25 |
| 2022 | 8 | 32 | 32 | 8 | 0 | 24 |
| 2024 | 8 | 31 | 29 | 8 | 0 | 21 |

All selected Sentinel acquisition dates occur in the DW date sets. DW includes
additional dates; 2024 contains multiple assets for some acquisition times.
This confirms nonidentical observation sets, **not the cause of the 2022 dip**.
Per-cell masking, composite TIFF tags and visual physical-change evidence remain
uninspected. Dates were parsed from published source identifiers, not newly queried
from the providers. Three DW manifest hashes were recorded as new observations,
not independently historical-pinned hashes; six other payloads were historically
hash-pinned. Raster HEAD checks do not re-verify whole raster payload hashes.

Next gate: bounded COG header/tile planning and aligned visual panels for these
fixed cells. Image transfer has not been approved or executed by this run.

## Question and order

Investigate whether the 2020/2022/2024 drop/rebound examples are consistent with
visible change, differences in observation dates/quality, or unresolved ambiguity.
Do not assume the 2022 values are erroneous or replace labels automatically.

First select cases and resolve source provenance on Modal. Then propose a bounded
raster-window transfer using the resolved object versions. The existing aggregate
receipt cannot identify stable controls or exact clipped cell footprints by itself.
Reading imagery before these checks would not establish a defensible comparison.

## Approved metadata/case-selection run

The user approved this bounded workload on 6 December 2026 ("I approvw").
Implementation and synthetic tests precede the production read.

One Python 3.12 Modal worker, profile `sankar132095`, environment `main`, 2 CPU,
4 GiB RAM, no GPU, 600-second timeout, no automatic retries. Expected runtime
2–5 minutes excluding image build/queue. Requested-resource compute estimate
approximately US$0.004–0.011; about US$0.021 at ten minutes, not a billing cap.
Tests/builds, usage above requested resources, storage/API fees and network overhead
are additional. Rate basis: https://modal.com/pricing (checked 6 December 2026).

Read-only sources in B2 bucket `satilliate-images`:

| Source | Payload budget |
|---|---:|
| Four exact cell-audit sources in `configs/sentinel_evidence_audit.yaml`, using versions resolved in the completed receipt | 1,125,075 bytes |
| `vizag-geoai/v2/derived/grid/contract-4.1.0/analysis_grid.geojson`, pinned version/hash in `configs/dataset_assembly.yaml` | 2,816,012 bytes |
| `vizag-geoai/v2/manifests/scene_extraction_manifest.jsonl` | maximum 65,536 bytes |
| Three `vizag-geoai/v2/labels/dynamic_world/contract-5.1.1/{year}/dynamic_world_{year}_pilot_manifest.json`, years 2020, 2022, 2024 | maximum 65,536 bytes each |
| **Total payload ceiling** | **4,203,231 bytes** |

The five pinned objects total exactly 3,941,087 bytes. The four additional JSON
manifest sizes/versions must be resolved before GET and recorded; their allowance
is a ceiling, not a claimed observed size. Require a unique current version and
check historical identity evidence where available. Do not call a newly computed
hash independent historical verification. Reject oversized/ambiguous/mismatched
objects. Read each payload once, using explicit version IDs; no raster GETs.

Allow only exact-key version listing, HEAD and the nine allowlisted metadata/table
GETs. At most 15 raster identities may be listed/HEADed: for each of three years,
`vizag-geoai/v2/processed/sentinel2/composites/contract-3.5.0/{year}/composite.tif`,
`valid_obs_count.tif` in that directory, and Dynamic World `built_statistics`,
`label_mode`, `valid_count` outputs in the epoch directory above. No broad bucket
inventory, Earth Engine/provider calls, raster headers or tile payloads. HTTP/list
response overhead is outside the object-payload ceiling and must be distinguished.

## Predeclared case selection

Select at most 12 unique cells, supported at all three endpoints, using exact
published evidence and exact stored grid geometries. Source inspection established
that these are full 500 m squares with AOI-coverage attributes, not clipped polygons.
No extra boundary transfer is added. No selection from baseline errors
or predicted probabilities. Stable SHA-256 ordering of `review-1.2.0|grid_id`,
with grid ID as a tie-break, avoids dependence on table order.

1. Four drop/rebound cases: change <= -0.10 then >= +0.10.
2. Up to four stable comparison cases: absolute change <= 0.02 in both legs.
   Match each selected reversal on 2020 modal fraction within 0.10 and mean
   observation support within 3; rank by absolute fraction difference, support
   difference, then the stable ordering. No reuse. Report unmatched cases rather
   than relaxing criteria after seeing images. These are descriptive controls,
   not causal matching or representative accuracy samples.
3. Two sustained-growth cases: each leg >= 0.10, excluding selected cells.
4. Two eligible threshold-adjacent cases: 2022–2024 change within 0.01 of 0.10,
   excluding selected cells. Prefer one below and one at/above the threshold;
   disclose missing strata rather than silently substituting.

Report candidate counts, selected IDs, actual endpoint values, geometry bounds,
missing matches and selection rules. Smaller cohorts are valid and visible.
Use the same 2020/2022/2024 endpoints for every selected cell.

## Provenance and output gates

- Validate hashes/versions, table schemas, unique cell-year keys and exact grid join.
- Reconcile published endpoint fractions; preserve unsupported cells as exclusions.
- Extract actual Sentinel scene IDs/dates and DW asset/acquisition dates. Compare
  date sets and counts, not just season labels. Missing date evidence stays unknown.
- DW and Sentinel used different observation sets; this is a hypothesis to inspect,
  not an established cause. Composite TIFF tags are deferred to the raster gate.
- Save one create-only local aggregate planning receipt, maximum 1 MiB, at
  `results/scientific_design_review/review-1.2.0/image-review-plan.json`.
- All dataset computation is Modal-only. Local JSON persistence is control-plane
  evidence. No B2 output path: **zero B2 writes**, no fits, relabelling or deletion.
- Stop on first execution/integrity error. Existing receipt means stop, not replace.
- Synthetic Modal tests must cover selection determinism, missing cohorts/matches,
  duplicates, provenance mismatch, byte/operation caps and create-only output.

## Subsequent image gate (not approved by this proposal)

### Execution stopped: 6 December 2026

**Correction in progress:** 600 Modal tests passed for the bounded TIFF planner
in `ap-hZ1Nf6ehsodIdZNQHUTpcP`. Metadata run `ap-og66inMXTu5tM2h1sfjmw7`
completed after 61,440 bytes with no pixel decoding. Its frozen receipt is
`results/scientific_design_review/review-1.3.1/tile-preflight.json`, SHA-256
`de069be1440f93acb22fa9f68765d333606d61302cecac8e7802d99f0795ce0e`.
Required full-resolution compressed tiles total 322,250,059 bytes; aligned
256 KiB blocks total 346,999,792 bytes / 1,327 requests before metadata union.
This measured tile workload alone exceeds the prior 256 MiB ceiling.

Corrected contract 1.3.2 derives an exact allowed block set from tile ranges plus
the preflight metadata ranges, bound to the same 15 immutable versions and 12
cases. The effective limit is the sum of that set, not the 512 MiB outer sanity
ceiling. Unknown blocks fail before GET. Plain-JSON failure receipts preserve
consumed/reserved byte evidence without a local Rasterio installation. Output
directory is new: `results/scientific_design_review/review-1.3.2/`.

588 tests passed with two existing warnings in 24.45 seconds:
https://modal.com/apps/sankar132095/main/ap-Kpuw2WwK30e34XqQ5lMu51

Real run https://modal.com/apps/sankar132095/main/ap-cQrA6JCvy8TPA9YEsCEGeO
stopped at the range-transfer ceiling before another GET. GDAL then reported a
tile read failure with an expected compressed tile size of 4,709,065 bytes.
The 256 MiB estimate was insufficient for dispersed windows and compressed-block
read-ahead. Exact completed bytes are not claimed: no final receipt returned.
No panel output directory exists. No B2 writes, fits, deletion or relabelling.

The CLI additionally could not deserialize the remote Rasterio exception because
Rasterio is intentionally absent locally. This secondary error is not the cause;
do not install local geospatial compute to mask it. Future error handling should
return bounded plain-JSON failure evidence with bytes consumed and last source.

No retry or cap increase. Required correction: bounded TIFF header/IFD inspection
of tile offsets/counts, deduplicated compressed-tile requirements across all frozen
windows, and range-read amplification measurement before the next pixel run.
Preserve cases/scales; do not drop cases to fit an arbitrary ceiling. Visual review
is incomplete. Neither corrupt imagery nor a physical-change cause is established.

**6 December follow-up authorization:** user subsequently requested "no do complet
steps oplase", directing completion of this image review without further budget
prompts. This supersedes the pending-transfer status above for the bounded patch
run only, not training, relabelling, external acquisition or B2 publication.
Implementation: `configs/sentinel_patch_review.yaml` and
`src/datasets/sentinel_patch_review.py`. One Modal worker, Python 3.12, 2 CPU,
4 GiB, no GPU, 1,200-second timeout, no retries; anticipated 5–15 minutes plus
queue/build. Requested-resource compute roughly US$0.01–0.03 (not a billing cap;
tests/builds/network overhead additional). Hard raster payload limit 256 MiB,
2,048 range requests maximum; 15 exact versions from the frozen metadata receipt.
Only HEAD/range GET permitted, with 206/Content-Range/version/length validation.
No provider calls, B2 writes, deletion or overwrite. Original raster hashes are
not claimed reverified by partial reads; each received range is separately hashed.
Local output cap 32 MiB: 12 PNG panels plus <=1 MiB JSON receipt, create-only under
`results/scientific_design_review/review-1.3.0/`. Transport base64 overhead is
additional. Local PNG persistence/viewing is permitted control-plane review;
all raster reads, patch calculations and rendering occur on Modal.

Implementation checks official Rasterio custom-opener guidance; passing a file
object directly would load the full source, so `opener=` is used instead:
https://rasterio.readthedocs.io/en/stable/api/rasterio.html

Prepare matched-footprint RGB (B04/B03/B02), false-colour (B08/B04/B03), Sentinel
support, DW mode/probability/support and temporal variability panels. Fixed scales
across years; preserve nodata and label display clipping. These are derived
composites, not single-date photographs. Use 500 m cells with a fixed 100 m context
buffer, clipping only at raster bounds. No resampling categorical labels as continuous.

Compressed COG transfer is determined by tile layout, not merely patch pixel count.
The next proposal must budget header/IFD reads and compressed tiles, bind reads to
versions, enforce a hard byte ceiling, and stop if range reads are ignored. Do not
claim full-object hash re-verification from partial reads. Individual-date imagery
and masks require a further bounded scope if composites remain ambiguous.

Review outcomes: change supported, change contradicted, or unresolved, with reasons.
Sentinel/DW agreement is not independent ground truth. The viewed 2022–2024 period
remains diagnostic, not a fresh model-selection holdout. No accuracy improvement
or model winner can be inferred from this review.
