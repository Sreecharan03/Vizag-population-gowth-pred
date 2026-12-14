# Sentinel image review: completed diagnostic findings

Reviewed 7 December 2026. **The bounded image-review task is complete; scientific label validation is not. Phase 8 remains paused.** No training, relabelling, B2 publication or Git publication was performed.

## Execution evidence

- Modal Python 3.12 regression: **602 passed, two existing warnings, 34.46 seconds**; [test run](https://modal.com/apps/sankar132095/main/ap-RzWJvdBTvoFHAvv4JDDJBx).
- TIFF preflight read 61,440 bytes and measured 322,250,059 compressed tile bytes. The original 256 MiB ceiling could not serve this workload. This was a sizing failure, not evidence of corrupt imagery.
- The corrected executor derives an exact allowed block set from tile offsets and metadata ranges, tied to 15 pinned source versions. Unknown blocks fail before GET; exceptions return bounded plain-JSON evidence. The outer 512 MiB ceiling is not the effective allowance.
- [Successful patch run](https://modal.com/apps/sankar132095/main/ap-VWogwCBhGTBJIyeDs7tfjR): **350,145,520 bytes**, exactly the measured effective limit, **1,339 range requests**, 12 PNGs totalling **4,591,304 bytes**. Zero B2 writes and zero model fits.
- All 36 cell-year checks reconciled against the frozen table: AOI pixel counts exactly, categorical built fraction within 1e-10, mean built probability within 1e-6.
- [Immutable run receipt](../results/scientific_design_review/review-1.3.2/patch-review-receipt.json), SHA-256 `3e58be49c6d71717bc3e6395d773f5cbc650af78791453524f2f75d7e265806a`.
- Executor SHA-256 recorded by the run: `6ae4a002ff703ee26c53cb8b8b68e9ec705de9ba799e4eee943c3d0ba56bb25f`.

The receipt correctly retains its execution-time status, `patches_rendered_visual_interpretation_pending`. This document records the subsequent visual inspection; the receipt was not overwritten. Partial reads do not reverify whole-raster hashes. Transfer totals above exclude the earlier failed run and other audit stages.

## What was inspected

Twelve deliberately selected diagnostic/control cells, each at 2020, 2022 and 2024. Each panel shows a 500 m white square with 100 m context: true colour, near-infrared false colour, Dynamic World (DW) class, built probability, temporal variation, and valid-observation counts for Sentinel and DW. These are January–March composites, not individual-date photographs. Display scales are fixed; reflectance display clipping does not alter source data. Grey indicates nodata.

Built fraction below means the fraction of supported pixels whose seasonal modal DW class is built. It is a model-derived proxy, not a surveyed building-footprint percentage. DW class colours include red=built, green=trees, orange=crops, yellow=shrub/scrub, blue=water and grey=bare land.

## Cell-by-cell findings

All values are built fraction in percent, read from the completed receipt. Cell IDs retain their EPSG32644 grid identity; no neighbourhood names were guessed.

| Cell suffix | Group | 2020 / 2022 / 2024 (%) | Visual interpretation |
|---|---|---|---|
| E1442_N3898 | Drop/rebound | 54.88 / 37.48 / 51.64 | Broad mixed built/vegetated texture persists; DW built area retreats then returns. Large physical loss/rebuild is not established. |
| E1415_N3920 | Drop/rebound | 34.88 / 11.40 / 27.12 | Bright/open patches change, but clearing versus buildings is ambiguous; boundary context includes nodata. Physical reversal unresolved. |
| E1509_N3961 | Drop/rebound | 29.76 / 9.96 / 39.32 | Field/vegetation mosaic persists while DW boundaries shift strongly. Physical reversal unresolved. |
| E1444_N3903 | Drop/rebound | 42.20 / 30.64 / 66.96 | Vegetation and bright structures remain visible; 2022 DW tree expansion does not establish demolition. Physical reversal unresolved. |
| E1468_N3930 | Stable comparison | 55.00 / 55.04 / 56.40 | Built-textured southwest and vegetated northeast boundary broadly stable. |
| E1433_N3909 | Stable comparison | 34.28 / 32.96 / 33.44 | Built right-hand strip persists; nonbuilt classes vary. Broad built-pattern stability consistent. |
| E1509_N3970 | Stable comparison | 28.68 / 30.36 / 28.88 | Southeast built cluster persists; lower later Sentinel support does not produce a comparable reversal here. |
| E1497_N3929 | Stable comparison | 42.36 / 43.36 / 44.88 | Built strip and vegetated area remain broadly consistent despite declining support. |
| E1464_N3923 | Sustained growth | 13.68 / 37.44 / 56.88 | Increasing bright built-like texture, especially by 2024, is consistent with development. Exact built-area increases are not independently verified. |
| E1474_N3901 | Sustained growth | 0.04 / 28.20 / 40.72 | Clear vegetation removal by 2022 and a large rectangular developed surface by 2024 support substantial physical change. Bare land versus completed buildings remains a distinction; exact proxy fractions unverified. |
| E1460_N3945 | Near below threshold | 22.08 / 17.32 / 26.36 | Small changes in a mixed landscape; the 2022–24 proxy increase is 9.04 percentage points. Imagery cannot certify this side of the 10-point cutoff. |
| E1457_N3893 | Near at/above threshold | 66.72 / 71.60 / 81.84 | Built-textured settlement persists with changes; the 2022–24 proxy increase is 10.24 points. Imagery cannot certify the narrow margin above the cutoff. |

[Example reversal panel](../results/scientific_design_review/review-1.3.2/EPSG32644_E1442_N3898.png) · [Example physical-change panel](../results/scientific_design_review/review-1.3.2/EPSG32644_E1474_N3901.png).

## Decision and limits

1. Preserve the baseline, imagery, labels and all receipts unchanged. The extraction/reconciliation implementation passed; this is not proof that the labels represent real urban growth accurately.
2. Four reversal cases remain **unresolved**, not confirmed errors. Stable comparisons and physical-change examples show the data contain useful spatial evidence, but do not quantify predictive skill or prove the cause of the 2022 dip.
3. Sentinel and DW share source imagery. Agreement is not independent ground truth. Twelve targeted cases cannot estimate population-wide label accuracy; no accuracy percentage, statistical significance or model winner follows from them.
4. Acquisition provenance differs: eight selected Sentinel dates per epoch are subsets of larger DW date sets. Timing, seasonal appearance and classification variability remain hypotheses, not established causes. Observation counts alone are insufficient.
5. The next scientific design gate is a leakage-safe prediction-time feature/target contract and a bounded plan to resolve label ambiguity (individual-date/mask checks and, where available, independent dated interpretation). External acquisition remains deferred; do not invent reference truth or silently alter the target.
6. Only after that gate should a strong tabular candidate and TabPFN be compared on an explicitly approved evaluation design. The already-viewed 2022–24 holdout must not be reused as an untouched model-selection test. Image-based forecasting remains conditional on evidence of useful spatial information, not a promised solution.

No new remote execution is authorized by this report. No forecast-ready model or accuracy improvement is claimed.
