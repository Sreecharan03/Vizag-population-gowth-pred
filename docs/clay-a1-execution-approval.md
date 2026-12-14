# A1 real-image acceptance - approved scope and measured result

## Approval and implementation update (13 December 2026)

**Live result: A1 engineering acceptance PASSED.** All96 cell-dates were
checked;79 passed per-date QC;11 cells have season-mean 2048-feature vectors;
the prespecified context/AOI control abstained (0accepted dates). All96 core
mask comparisons matched decoded 2020 reference masks. Exactly237 frozen
forwards passed bitwise repeat and invalid-value invariance. C2a reproduction
matched359 block hashes and24 decoded-window hashes.

Exactly750157348B2 payload bytes,2864rangeGETs,16HEADs, one5158764629-byte
hash-verified checkpoint, strict265encoder keys/410reviewed unused keys.
No failed/unexpected scientific request, retry, B2write, fit or label change.
Image `im-TGlOJac6DqrJQP0fIcLfBn`, app `ap-L3sK00ltMtG7bMbufvFlsx`, call
`fc-01M9QRBV9JNVYD6CWTYK2CK9KA`. Create-only outputs total3213348bytes,
below8MiB. Live receipt SHA
`d5d0500f9c783433d659e961c6a54c87e7d0ee4bfd5517fce4531eb283b8e9be`.
Separate saved-output review **PASSED** on Modal without new data access,
weight downloads, encoder forwards or fitting. It verified numeric schemas,
all accepted vector mappings, the explicit abstention, all11 recomputed cell
means bitwise and exact range accounting. Review app
`ap-Mx68Du5UQweXHXPX4ZdwGi`, call `fc-01M9QRW8ABJTZMGK279KVTFG0V`, receipt
`clay-acceptance-1.0.0/output-review-attempt-1.json` SHA-256
`5daf12dd8ee546bdfde9e705169f89d1aad1d3b9f17e678c9265a7d0a83ab850`.
No active job; outputs/reservations must never be rerun or overwritten.
This accepts the engineering path for2020, NOT forecasting accuracy, physical
label validity, citywide eligibility,2018training inputs or a trained model.
Earlier implementation/pending statements below are retained as history.

User approved continuing this one A1 scope. The previous awaiting-approval
wording below is historical. Approval does not bypass the matching-executor
test gate. The historical implementation sequence below records how that gate
was satisfied before the one approved transfer/inference run.

Increment 1 adds a label-free 2020 scope builder, measured-cap transport and
exact C2a block/window parity checks. `clay_acceptance_scope_job.py` tests this
increment on Modal without secrets, B2, Earth Engine or weights. It deliberately
has no live entrypoint. Component tests alone did not satisfy G1-G7; the later
exact-executor tests, live run and saved-output review closed the engineering
gates. None establishes model improvement.

Increment 1 result: **256 passed**, including 26 new checks; 9 known Rasterio
warnings, 22.11s, no failures/errors/skips or outbound attempts. Python 3.12.10.
App `ap-UgzKCLPwrQYc0iBG0vvvBw`, image `im-8zgpAX6rwXcfkSdCiCB3Sx`, call
`fc-01M9QQGPEQG2RBN41ZQVFW7ECS`. Receipt under
`results/scientific_design_review/clay-acceptance-1.0.0/scope-tests-attempt-1.json`,
SHA-256 `2074ba5e1b207e8541e944652343782abd136d210c161ff04379179b14bb6148`.
The 359/24 parity tests use saved C2a hashes, not freshly downloaded pixels.

13 December 2026. **Scope approved, exact tests and live acceptance completed.**
This is an engineering acceptance check, not training or a forecasting result.
Use only Modal `sankar132095/main`, Python 3.12. Do not switch profiles globally.

## 1. Prerequisite now passed

Executor integration is now implemented in `clay_acceptance_live_job.py`,
`src/models/clay_acceptance_executor.py`, `src/models/clay_acceptance_process.py`
and `src/utils/clay_acceptance_control.py`. CPU regression **282 passed**
(14 known warnings, 24.97s; zero failures/errors/skips/outbound), then same-image
random-init L4 end-to-end check **passed in 20.881s**, app
`ap-iM433xQrp1ZnX8OZIWZHHE`, image `im-TGlOJac6DqrJQP0fIcLfBn`.
L4 exercised 88 synthetic accepted dates, 11 cell-years and 264 forwards;
zero B2/EE/weights/fits. These counts are synthetic, not the live result.
The single approved live command completed successfully under app
`ap-L3sK00ltMtG7bMbufvFlsx`. This runner freezes code/evidence/image
bindings across both tests and the live gate; an occupied reservation cannot
be silently retried. No scientific policy or baseline has been changed.

Combined environment `im-irROhttpLKKBhSo2Llfe69` passed:

- CPU: **230 tests passed**, nine known synthetic Rasterio warnings, 22.50 s;
  all **11 new A1 tests passed**, zero failures/errors/skips. All283 code-file
  hashes and every mounted fixture matched; scientific packages unchanged from
  C1, exact decoder pins, `pip check` exit0. Outbound attempts0.
- L4: **passed in12.743s**, synthetic GeoTIFF decoding and random-init Clay in
  one process; output2048-vector finite, four accepted dates, same-shape repeated
  outputs bitwise equal. Masked-value perturbations changed neither normalised
  tensors nor masks nor tokens. Zero outbound, pretrained weights or fits.
- Different batch shapes had maximum token difference `3.0994415283203125e-06`;
  that is a disclosed descriptive floating-point difference, not evidence that
  all batch shapes are bitwise equal. Repeat determinism used identical shapes.

App`ap-pf0z34akVPsPvLRqLDaKE7`:
CPU call`fc-01M9QPVE6TGKQXGMR2Q2Q8XAW2`, receipt
`clay-acceptance-1.0.0/environment-tests-attempt-2.json`, SHA
`439dd2c53a8f64ec7089a11aaabe27d6439b4f6e3312ca0783048dbf96e3bbfa`.
GPU call`fc-01M9QPWF8ABCBM4EBAK1KP1VGT`, receipt
`clay-acceptance-1.0.0/gpu-compat-attempt-2.json`, SHA
`f5f8737093523ccee01bcc13461c7db470b1d0f7db72776872fd1aa6099ef70a`.
Receipt paths are under `results/scientific_design_review/`.
Attempt1 remains preserved; its missing-fixture failure is not hidden.

These earlier environment checks satisfied environment readiness only. The
exact executor was subsequently implemented, frozen and tested before the
successful live run, as recorded above. No code/image/fixture substitution was
used to bypass a gate.

## 2. Exact payload scope

**Images:** 2020 only; the same12 fixed engineering cases and eight selected
scene pairs (96cell-dates,16objects). Read only the exact VersionIds/block
allowlists bound by
`clay-design-1.0.0/real-image-range-review-attempt-1.json`, SHA-256
`a26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183`.
All identities are already saved; no List, latest-version resolution or source
replacement. Bounds: **750,157,348 B2 payload bytes,2,864 rangeGETs,16HEADs**.
No B2 output paths/writes. Do not use 2018 or2024 imagery in this scope.

**Weights:** one transfer of the pinned `made-with-clay/Clay` checkpoint,
revision`70200ebcccdf67bf2a0cb9984c77ddee26c10ed2`, file`v1.5/clay-v1.5.ckpt`;
**5,158,764,629bytes**, SHA-256
`21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0`.
Use the existing bounded HTTPS/redirect policy, exact byte/hash checks and
restricted loading. Pinned code revision`f14e698f3c237cabf8d28dec669a362d66625381`.
No fallback weights, resumptions or automatic second transfer.

Total planned successful **payload** transfers:5,908,921,977bytes, about5.91GB;
this excludes protocol/header overhead. Stages report separately reserved,
completed and failed transfer bytes. Existing consumed allowances are not reused.

## 3. Storage and error choices recommended for this one approval

- **Ephemeral weights for A1.** No new Modal Volume or recurring storage charge.
  Future reuse/persistence needs a distinct decision; do not silently download
  again for a later batch under this allowance. Verified outputs persist locally;
  scratch lifetime follows the existing bounded Modal worker policy.
- **Stop on the first B2/HTTP error.** No503exception or extra-attempt allowance
  in this proposal. SDK and Modal function retries off; collect failure evidence,
  not a rerun. Log allowlisted request IDs, host IDs, Date, Retry-After and UTC
  start/duration without credentials or signed URLs. A hidden SDK retry is fatal.
- Preserve the currently specified AOI/mask policy for this engineering test;
  report rejections, do not tune the policy to admit more cases. This is not
  approval of a production population or a claim-scope decision.

## 4. Workload and current cost estimate

One L4,2CPU,32GiB,1,800s worker limit,retries0. Expected12–15minutes plus
image/test/startup overhead; estimated requested worker compute **US$0.22–0.28**,
about **US$0.55 at the timeout**. These are not a billing cap or total project
budget. Builds, executor tests, startup, taxes and account-specific usage may add
charges. No larger GPU or longer worker without a new scope.

Checked13December against [Modal pricing](https://modal.com/pricing):
L4$0.000206/s,CPU$0.0000131/core/s,RAM$0.00000222/GiB/s. Requested worker
rate is$0.00030324/s. No assumption that monthly credits remain available.

[Backblaze pricing](https://www.backblaze.com/cloud-storage/pricing) currently
lists free transactions and free egress up to3× average monthly storage; excess
egress is$0.01/GB. If the entire0.750GB read were chargeable at that public
egress rate it would be about$0.0075, excluding any applicable account terms.
The account's remaining allowance is not inspected or assumed. No new B2
storage. HF download and account/network charges are not a guaranteed zero.

## 5. Acceptance, outputs and overwrite protection

Use G0–G7 from`forecast-completion-route-and-clay-acceptance.md`:

1. Matching passing image/code/fixture gates and unused output/reservation.
2. Exact checkpoint bytes/hash and strict265-key encoder loading.
3. Pinned HEAD identities, allowlisted rangeGETs, hard payload/request ceilings.
4. Exact reproduction of the earlier20200108 block and decoded-window hashes.
5. Core-mask parity against **decoded 2020 masks**, not count-determined2024slots.
6. Explicit per-date core/context QC and cell-year accepted/abstained statuses.
7. Finite257×1024tokens and2048pooled features; same-shape repeat determinism
   and masked-value invariance. No gradients/fitting or label-based selection.

Create-only local destination:
`results/scientific_design_review/clay-acceptance-1.0.0/acceptance-attempt-1/`
with`receipt.json`,`patch_qc.json`,`embeddings.npz`, <=8MiB combined. Bind every
vector to case, scene/date, mask/config and checkpoint identities. No object
arrays or local raw reflectance dumps; encode only accepted dates and record
abstentions. A1 may legitimately abstain; do not manufacture missing vectors.
Reserve once before spawn, save the function-call ID durably, refuse occupied
targets/reservations, and collect the same call after interruption.

Stop on failed gates or ambiguous state. Retain partial/failure receipts;
no overwrite, delete, label replacement, Git publication or silent retry.

## Approval requested

Approve this **one A1 scope**, using ephemeral weights and fail-on-first-error,
only after its exact executor's offline checks pass. It authorises neither
2018 metadata/pixels, a citywide embedding batch, training, production labels,
physical-growth claims, nor a new benchmark evaluation. Remaining scientific
decisions stay visible and need resolution before their corresponding work.
