# 2018 Clay inputs: saved inventory and next metadata scope

13 December 2026. **Inventory complete; live metadata admission not approved or
implemented. No new B2/EE access, imagery/weight download or training occurred.**

## 1. What we established

The imagery is not missing from the historical record. The hash-pinned Phase 3
storage audit already records **eight 2018 scene pairs / 16 processed rasters**,
with exact keys, VersionIds, byte sizes and SHA-256 pins. Their historical full
object sizes total **3,002,090,358 bytes**; that is NOT a proposed download.

Acquisition dates: **3, 8 and 18 January; 22 and 27 February; 4, 9 and 14 March
2018**. These are the curated processed scenes, not arbitrary examples from the
larger raw archive. All are within `[2018-01-01, 2018-04-01)` UTC.

This corrects the earlier shorthand "2018 is not pinned": historical identities
exist, but 2018 was **not admitted to the completed Clay P1/A1 scope** and lacks
its own current metadata/range and real-pixel acceptance evidence. Historical
pins do not establish current readability, header correctness, fresh full-object
hash verification or useful predictive information.

Evidence, produced entirely on Modal `sankar132095/main`, Python 3.12.10:

- **67 targeted tests passed**, including 19 new inventory/mutation checks;
  no failures/skips, zero outbound, no secrets attached.
- App `ap-4z8eN6PwZE75aAbj02NKQz`, call `fc-01M9QSEQY0BZBNFDY9866CWNE5`,
  image `im-aZgSsgEVg4W6xq672fk9aW`.
- [Machine-readable inventory](../results/scientific_design_review/clay-2018-admission-1.0.0/saved-inventory-attempt-1.json)
  contains **every exact source key, VersionId, size and hash**, the proposed
  limits, individual test outcomes and unresolved gates. Receipt SHA-256:
  `25e4039e6b973b8765d654b738d4dfccda125182ad4d9bd0b665196d68e2b73a`.
- Inputs: Phase 3 storage audit `d479185c...` (45,408 bytes), its publication
  receipt `c5bff3ce...`, and the grid manifest `e91a5e85...`. The archived audit's
  size/hash/readback binding matched the local saved audit. No remote refresh.

## 2. Exact next execution proposal: metadata only

Purpose: reconcile the pinned extraction manifest, verify geometry-only grid
identity, and inspect primary TIFF metadata to build a **primary-tile** plan.
This is not pixel extraction or permission to train.

| Item | Proposed scope |
|---|---|
| Runtime | Modal `sankar132095/main`, Python 3.12; 2 CPU, 4 GiB, 600 s, retries 0, no GPU |
| Scene objects | Only the 16 historical 2018 VersionIds in the inventory; 8 reflectance/SCL pairs |
| Manifest | Exact-version full GET of `vizag-geoai/v2/manifests/scene_extraction_manifest.jsonl`, 34,713 bytes, SHA `9168f92f...` |
| Grid geometry | Exact-version full GET of `vizag-geoai/v2/derived/grid/contract-4.1.0/analysis_grid.geojson`, 2,816,012 bytes, SHA `e5739a99...` |
| TIFF reads | Up to 4,194,304 payload bytes in up to 1,024 aligned 4,096-byte metadata range GETs, plus 16 pinned HEADs |
| Combined ceiling | **7,045,029 payload bytes; 18 HEADs; up to 1,026 GETs**, including the two control objects |
| Excluded | List/latest resolution, whole-TIFF GET, raster decoding, checkpoint download, encoder forwards, fitting, EE and B2 writes |
| B2 output paths | **None** |
| Local outputs | New `results/scientific_design_review/clay-2018-admission-1.0.0/metadata-attempt-1/`; combined maximum 8 MiB |

Exact control-object VersionIds and full hashes are in `source_manifest` and
`geometry_only_grid` in the inventory. No path or latest version is inferred.
The 4 MiB TIFF allowance is a **proposed hard ceiling, not measured demand**.
Aligned metadata blocks can contain adjacent compressed pixel bytes; we do not
claim zero pixel-containing bytes transferred, only no raster decoding or
whole-image acquisition. Any cap exhaustion stops the attempt without expansion.

The geometric plan covers up to **6,371 grid IDs**, **50,968 cell-date candidates**
and **101,936 role-specific windows**. These are planning maxima, NOT training
rows, accepted observations or a new scientific cohort. No labels or benchmark
predictions are used to choose cells. Do not use the 12 outcome-selected A1
engineering examples as the forecasting cohort.

## 3. Required implementation and validation gates

Before live submission, implement a separate 2018 metadata guard and pass its
exact-code/image offline Modal tests. The current inventory runner deliberately
has no live entrypoint. Do not broaden or rerun the completed 2020 A1 wrappers.

1. Verify all input pins, unused target and durable pre-submission reservation.
2. Require exact HEAD VersionIds/sizes and control payload hashes; reconcile
   all eight 2018 manifest entries against all 16 saved raster identities.
   Missing versions stop the run; no latest-version or alternate-scene fallback.
3. Validate the grid's EPSG:32644, zero anchor, 500 m squares and 6,371 unique
   IDs. Geometry planning is separate from issued/scorable cohort selection.
4. Inspect bounded TIFF/BigTIFF metadata: dimensions, 10 m transform, EPSG:32644,
   paired grids, primary tile offsets/counts, compression/planar layout, band
   count and bounded schema/provenance tags. Production expectations are six
   float32 reflectance bands B02/B03/B04/B08/B11/B12, nodata -9999, and one uint8
   SCL band, nodata 0; these have NOT been read back for this admission.
5. The old numeric primary-tag parser does not establish dtype, nodata or band
   descriptions. Extend only the new reader with bounded numeric/ASCII/XML
   metadata checks, tested for malformed and oversized payloads; do not claim
   that the existing parser already covers these fields.
6. Derive cell-centred 132x132 source windows (2-pixel SCL halo), preserving
   source-edge padding. Store large window tables as bounded numeric arrays,
   not 101,936 verbose JSON records. The encoder tensor remains 128x128.
7. Record every attempted request and reserved/completed bytes with safe
   diagnostics. SDK total attempts 1; hidden retry, HTTP error or validation
   failure stops immediately. No automatic second attempt.
8. Mark the result **primary tile plan only**: no complete decoder/cache/mask/
   read-ahead coverage claim and no downstream pixel execution authority.

Outputs: `receipt.json`, `source-lock.json`, `primary-tags.json`,
`primary-range-plan.json`, `windows.npz` (numeric only, no object arrays).
Validate names, hashes and combined size before create-only publication.
Reserve before spawn; preserve the call ID; collect the same call after an
interruption. An occupied or ambiguous reservation is never automatically retried.

## 4. Runtime and cost for this proposal

Expected metadata worker runtime **2-5 minutes**, plus tests/build/startup;
10-minute worker timeout. This is an estimate, not a guaranteed duration.

Checked 13 December: [Modal pricing](https://modal.com/pricing) lists CPU
$0.0000131/core/s and memory $0.00000222/GiB/s. At the proposed 2 CPU/4 GiB
allocation, the illustrative requested-worker rate is $0.00003508/s: about
**$0.0042-$0.0105 for 2-5 minutes**, or **$0.0211 for 600 seconds**. Builds,
offline tests, startup, network, taxes and actual allocation/utilisation can add
charges. This is not an account spending cap or a total project budget.

[Backblaze pricing](https://www.backblaze.com/cloud-storage/pricing) lists free
transactions and egress up to 3x average monthly storage, then $0.01/GB excess.
If all proposed 0.007045 GB were chargeable at that egress rate, it would be
about $0.000071. Account allowances/terms are not inspected or assumed.
No new persistent B2 or Modal Volume storage is proposed.

## 5. What still blocks image batches and training

- **Pixel workload:** exact compressed ranges, complete decoder allowance,
  accepted-date coverage, runtime/cost and final cohort are not measured yet.
  They require a later proposal, not guesses based on the small A1 pilot.
- **2018 adapter:** existing `validate_acquisition` excludes 2018. The new
  inventory explicitly does not change that. A versioned training adapter and
  separate 2018 real-pixel acceptance are required. Never use 2020 masks as
  parity references for 2018, or pretend a 2018 decoded-mask archive exists.
- **Matched provenance:** before a model comparison, establish the same
  acquisition set for tabular satellite means and image features. The selected
  extraction manifest alone must not be overclaimed as proof of every upstream
  composite/index provenance link. Any further remote evidence needs a scope.
- **Scientific design:** claim scope, context AOI policy, Arm B features/radius,
  tuning grid/PCA, operating rule and minimum useful effect remain unresolved.
  Keep identical cohorts/folds and at least the 1,320 m context-aware cell-edge
  gap. The exposed 2022-2024 archive is not a fresh confirmatory holdout.
- **Interpretation:** later reprocessing/publication and Clay pretraining require
  retrospective-transfer disclosure. Acquisition cutoff is not historical
  availability. The 2022 label dip and physical label validity remain unresolved.

No claim of improved accuracy, physical construction prediction, project
completion or 2030 validity follows from this inventory or the proposed metadata
run. Existing baselines, labels, A1 outputs and exposed benchmark stay unchanged.

## Approval boundary

The completed work is offline saved-evidence inventory and proposal preparation.
**The next approval would cover only section 2**, after the exact metadata reader
passes offline Modal tests. It would not authorise pixel extraction, weights,
embeddings, model fitting, relabelling, overwriting or Git publication.
