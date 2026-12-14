# Clay precision correction — 14 December 2026

**Subsequent full-run verification completed:** corrected extraction passed all
32 source hashes, 72,560 mask comparisons and final pilot-mean parity (maximum
difference0.000000238419). The four-arm comparison and independent output review
also completed. Clay added value was **not** established: development AP0.0717
versus tree0.0889, all paired Clay-gain intervals include zero. This closes the
software parity issue but does not establish useful physical-growth prediction.
[Full measured results and limitations](clay-controlled-screen.md).
Statements below about an unexecuted full batch describe the earlier repair
checkpoint, not the current result. No original output was overwritten.

## Purpose

Repair the failed engineering comparison, not change labels or select a model
using prediction scores. The original baseline, exposed benchmark, A1 pilot and
failed full-batch receipt remain historical evidence and must not be overwritten.

## Confirmed mechanism

The pinned Clay `claymodel/model.py` executes
`torch.set_float32_matmul_precision('medium')` at import. An offline Modal
experiment measured highest/no-TF32 before import, medium/TF32 after import,
and highest/no-TF32 after explicit reapplication. The original A1 configured
precision **before** this import; full-batch extraction configured it again
**afterward**. Requested settings in the old receipt were not effective-state
measurements. No checkpoint corruption or raster corruption follows from this.

The source SHA256 is
`ebf06103d64a8746509f8a4f900bbebf35eb4b54482bcaeecb953de0df81dcf1`.
Evidence: `results/scientific_design_review/clay-batch-parity-1.0.0/import-state-attempt-1.json`.
The real pretrained pilot confirmed the numerical explanation: under the legacy
effective policy, all 79 saved date vectors reproduced **exactly** (maximum
absolute difference 0). Changing only to the enforced highest policy changed
68,733 of 161,792 vector values beyond the unchanged tolerance; maximum absolute
difference was 0.000343978405. Thus this is a measured policy mismatch, not a
reason to relax the engineering threshold.

All 96 input/mask/QC identities and C2a parity passed. Highest-policy repeats
and invalid-value invariance were exact. All batch sizes 1–64 passed date,
11-cell-mean and permutation checks against the separately versioned reference;
the largest observed date-vector difference across tested batches was
0.000000715256, below tolerance. Batch size 64 is selected on engineering gates
only. No label or prediction score was used.

The bounded run completed in 1,554 seconds, with exactly 750,157,348 B2 bytes,
2,864 range GETs and 16 HEADs. No transport error, retry, B2 write or fit occurred.
Modal app: `ap-eh60afz7MvLjh3NHI3DmP8`; call:
`fc-01M9SDMRM6QCN0WS493833S58D`. Local artifact sizes and SHA256 hashes were
verified after collection. New reference SHA256:
`f7a9dda5f41d6d942fb619406f6ecc239b95c31ff03c9eac085def84a0eea903`.
Independent offline numeric review **passed**: mappings and all corrected means
recompute exactly. Comparing corrected batch-64 seasonal vectors to the old A1
reference reproduces the original failure: 7,220/22,528 values beyond tolerance,
maximum absolute difference 0.000167548656. This comparison is expected to fail;
it verifies the diagnosed mismatch, not a failed corrected-reference gate.
Review app `ap-uUXsJ3a8RxqxFSH527iB3d`, call
`fc-01M9SF9PWBRASKP59AHJ5C9AHG`; saved as
`clay-batch-parity-1.0.0/corrected-reference-review-attempt-1.json`.

The separately versioned corrected workflow **passed 158 Modal tests**, with
11 known Rasterio deprecation warnings and zero outbound/B2 requests or fits:
app `ap-XGpXpjQP2iWbOqjP9WGsRJ`, call `fc-01M9SF9RC5MP15RQR1CN5ABPRY`.
Receipt: `clay-screen-1.0.1/tests-attempt-1/receipt.json`.
**This parity-repair step is complete.** Full extraction and model fitting have
not been rerun. Their execution scope remains separate.

## Ordered verification gates

1. **Offline regression:** effective precision must be highest, CUDA/cuDNN TF32
   disabled, cuDNN benchmark disabled, deterministic algorithms enabled. Verify
   state before and after every production forward. Tests run only on Modal.
   Latest targeted production-guard run: **131 passed**, 11 known Rasterio
   deprecation warnings, zero outbound/B2/checkpoint requests or model fits.
2. **Original input identity:** reread only the frozen 2020 engineering pilot:
   16 version-pinned COGs, 12 cells × 8 dates. Maximum 750,157,348 B2 bytes,
   2,864 range GETs, 16 HEADs, no SDK retry or B2 writes. Require exact matches
   for all 96 normalized tensors, masks and acceptance decisions, plus C2a's
   359 compressed block and 24 decoded-window hashes. Stop before weights if
   any input identity fails.
3. **Historical reproduction:** download one SHA-pinned Clay v1.5 checkpoint;
   strict encoder load. Measure the legacy effective medium policy and require
   its 79 single-date vectors and 11 cell means to reproduce the old pilot at
   the original `atol=rtol=1e-5`. Failure means further diagnosis, not a new golden.
4. **Corrected reference:** enforce highest **after** loading, then compute a
   separate single-patch reference. Require repeat determinism and raw-invalid
   pixel perturbation invariance. Preserve the 79 accepted dates, 11 cell means
   and one abstention; no mask relaxation or invented features.
5. **Batch compatibility:** compare sizes 1, 2, 4, 8, 16, 32 and 64, including
   seed-42 input permutations and all cell means, to the corrected reference.
   Keep the unchanged tolerances. Select the largest passing engineering batch,
   never using labels or prediction performance. Save actual discrepancy metrics.
6. **Production re-entry:** the separately versioned runner
   `clay_corrected_screen_job.py` requires completed diagnosis and exact artifact
   hashes. It reuses the original frozen metadata/cohort and scientific design.
   It verifies the corrected pilot **before** full B2 acquisition, then uses
   guarded forwards and checks full-batch cell means again. This workflow is
   prepared, not automatically authorized or executed by writing this document.

## Unchanged scientific contract

- Bands: B02, B03, B04, B08, B11, B12; original normalization and published
  band statistics. No new reflectance offset, band substitution or resizing.
- Source read 132×132 at 10 m (1,320 m), including a 2-pixel mask halo; encoder
  tensor 128×128 (1,280 m), central 50×50 pixels represent the 500 m cell.
- Same SCL validity/dilation, AOI/source-extent exclusions, ≤5% invalid pixels
  separately in core and context; at least four accepted unique dates per cell.
- Frozen 2,048-dimensional core/context vectors; equal date mean. No fine-tuning,
  architecture search, PCA or label-based choice of numerical settings.
- Any subsequent A/B/B_tree/C comparison retains training 2018→2020 and
  development 2020→2022, the original 0.10 absolute change target, buffered folds
  and prespecified AP/paired-bootstrap decision. Do not score the exposed
  2022→2024 benchmark again. The 2022 label dip and pretraining overlap remain
  unresolved scientific limitations.

## Output and overwrite protections

Diagnostic results are create-only under
`results/scientific_design_review/clay-batch-parity-1.0.0/real-pilot-attempt-1/`.
The new reference is `corrected_highest_reference.npz`; the old A1 NPZ is not
replaced. Numeric inputs and candidate vectors are retained for reproducibility.
Future corrected-screen results use `clay-screen-1.0.1`, not the failed 1.0.0
namespace. Every stage reserves a call once, rejects occupied destinations,
checks hashes and stops on error without automatic retry. No B2 write, Git
stage/commit/push, explicit deletion or exposed-benchmark access is allowed.

Correct engineering parity alone does **not** establish that Clay improves
prediction. That answer requires the subsequent prespecified model comparison.
