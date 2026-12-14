# Handoff Instructions for a New LLM Session (Support)

## Latest: 14 December unseen 2024-to-2026 test PASSED

Saved B_tree, no refit: 23 of 446 flagged cells grew (5.2%) against 1.41% overall,
ratio 3.65. Satellite proxy, one period. See docs/forecast-2026-test.md. Also run:
Open Buildings second source, not supported (docs/open-buildings-comparison-plan.md).
Next: map and final report from the saved ranking. No 2026 rerun, no tuning on it.

## Latest: 14 December saved-table temporal/target diagnostic completed

User requested finishing the remaining work without wasting time. Ran a bounded
offline descriptive diagnosis on Modal sankar132095/main, no acquisition/fitting.
App ap-k4RaABxkBBq9faSmN5QHqU; call fc-01M9SKNX9H1B74XH0TVWS2YN8W;
status passed, four synthetic/weighting gates, outbound/B2/checkpoint/fits zero.
Receipt results/scientific_design_review/temporal-target-diagnostic-1.0.0/attempt-1.json
SHA 87e50ad03eecc276c928a408aefda0e37a570e0a08b48fcea7470b7ee798dcd6.
Matched positive rates: 777/3961 (19.62%) training versus 136/4062 (3.35%) dev.
Same 3852 locations still differ: 729 versus 134 positives (18.93% versus 3.48%).
Shared 2020 built values identical. Membership turnover is not the sole cause.
BSI/NDBI means shift -1.457/-1.170 training SD in period-specific matched groups;
this does not diagnose radiometric error, physical change or label-dip cause.
Artificial prevalence-reweighted AP is descriptive ONLY, not an improvement.
Original scores/conclusion stand. No new model, calibration or threshold fit.
See docs/temporal-target-diagnostic-results.md for results and precise limits.
Remaining scientific dependency: independent dated reference validation under
existing reference-label-validation protocol, or explicitly limited proxy-only
research claims. Do not represent project as deployment-ready/fully complete.
All jobs finished; no automatic retry or new training/acquisition pending.

## CURRENT — 14 December corrected comparison COMPLETE; Clay added value NOT established

User-approved extraction, four-arm fitting and independent offline output
review all completed on Modal `sankar132095/main`, Python 3.12. No execution error.
The prespecified added-value condition FAILED as a scientific decision, so
do NOT promote Clay, start a new search, deploy or tune the exposed benchmark.

All arms used the same 3,961 training cells (2018→2020) and 4,062 development
cells (2020→2022), with 136 development positives. Each flagged 407 cells under
the top-10% rule. AP / precision / recall:

- A: 0.064012 / 0.076167 / 0.227941.
- B: 0.069119 / 0.081081 / 0.242647.
- B_tree: 0.088917 / 0.095823 / 0.286765.
- C: 0.071729 / 0.073710 / 0.220588.

AP is NOT accuracy; these are weak proxy-label results, not deployment evidence.
Tree has highest observed AP, not proven statistical superiority. Clay–tree
AP difference is −0.017188; 2 km CI [−0.037636,+0.006138],
5 km CI [−0.039897,+0.007923]. All six C-vs-control intervals include zero.
C's training-fold mean AP of 0.534865 did not translate to development AP
of 0.071729. Cause not established; label dip and
pretraining overlap remain unresolved. Do not attribute the gap solely to
labels or to an algorithm; different prevalence also affects AP.

Artifacts create-only under results/scientific_design_review/clay-screen-1.0.1:

- `embeddings-attempt-1`: passed; final golden max absolute difference
  2.384185791e-7. All 32 source hashes, 359 C2a blocks, 24 decoded windows and
  72,560 mask comparisons passed. Abstentions: 605 training / 442 development.
- `fit-attempt-1`: `controlled_clay_screen_complete`; conclusion
  `clay_added_value_not_established_in_prespecified_screen`.
  App ap-eYd3hp6GyKVtBTXAkU8cdy; call fc-01M9SJKA7S0AC29HR38THQVQE1.
  Receipt SHA: e0f76a589e07bb0e873806e442d7727cccde2d3ef98a0c5dc8c870cb7f12fc72.
  Predictions SHA: 2467d6302be28e50d60e425fc8d221a842afe59f7552d07b738da612928fa38c.
  Models SHA: 337290910208a1e14cb0cd931b2d86ac5e9bfba3d6efe1fb243d5624df60af7b.
  Read-only collection verified every saved file byte-identical to original
  completed Modal result; no local scientific computation/tests.
- `output-review-attempt-1.json`: passed. App ap-Je1Jbwq8Pn6REnbEuTg426;
  call fc-01M9SJR4PJPEXS502KE7ZFNVM2. Validated hashes, source accounting, QC,
  exact cohort/label alignment, independent metrics, training selection and the
  decision. Zero outbound, B2 or checkpoint requests; zero new fits.
  All workers are complete.

README and docs/clay-controlled-screen.md contain full results/CIs/limitations.
Keep the original baseline, legacy failure, A1, labels and exposed 2022→2024
archive untouched. No B2 write, Git stage/commit/push, deletion, overwrite or
deployment occurred. Recommended NEXT
gate: target/temporal-diagnosis review, with scoped approval before new science,
acquisition or architecture changes. No pending automatic retry or new fit.

## Historical checkpoints from this completed execution

### Earlier checkpoint — extraction PASSED; corrected CPU comparison RUNNING

UPDATE06:06UTC: extraction PASSED. Saved embeddings-attempt-1/receipt.json;
all local artifact sizes/SHA verified. Final2020golden maxabs2.384185791e-7
(unchangedatol=rtol=1e-5), pretransferdateparity6.8545e-7, C2a359blocks/24windows
passed; effective precision highest/noTF32 before/after.2018eligible3961,
2020eligible4062; accepted-date counts29701/28145; mask comparisons36528/36032.
No model fits in GPU stage. Artifacts2018.npzSHAeff7878cd4430e136509477642a1717af86462dc8fc812f4d2e8f68d27764a1f,
2020.npzSHAed36060f4a8f5185746b4abb975e96ac730e2a7a1781cbaa32a7c3d09201f99a,
QCcsvSHA85f685caf85c02414930112056179cf6ae1d145db2b4cecf3c0966f80c2c1656.
CPU fit submitted with same tested code/assets: app ap-eYd3hp6GyKVtBTXAkU8cdy;
session22084. Collect that SAME stage, no duplicate fits. No B2/weights for CPU.
After completion run prepared offline output review, then document honest AP/
precision/recall/CI decision; never compare headline directly to old exposed
2022→2024 scores or claim physical-growth/confirmatory accuracy.

User replied "please do" to the next full controlled comparison. Presented the
exact scope before submission: sankar132095/main, Python3.12; one L4/2CPU/32GiB
worker, 32 immutable 2018/2020 COGs totaling5,939,793,514B/22,674GET/32HEAD,
one pinned5,158,764,629Bcheckpoint; no B2 writes. Then only if every engineering
gate passes, CPU4/16GiB fitting under the unchanged A/B/B_tree/C design.
Approx1–2hours, requested-resource compute estimate$1–$2.30 (not a billing cap;
build/storage/API/excess-resource charges excluded). Worker limits110minGPU,
50minCPU. Modal official pricing checked14Dec2026: modal.com/pricing.

App ap-R57RL4TRvfeeQShGbcyOhL; call fc-01M9SFHVT0Z80D6JACC6EEVNHB;
job results/scientific_design_review/clay-screen-1.0.1/embeddings-attempt-1-job.json.
Session56663 waits/collects that same call. Do not submit a second call or change
tested code while running. At05:34UTC checkpoint/corrected pilot gate passed,
all32full-source SHA hashes passed. By05:49UTC all eight2018scenes completed
(accepted date-patch counts4035,3278,2771,3695,3933,3929,4157,3903).
2020scene extraction and final2020reference parity remain pending. Existing158test gate has matching code
and asset hashes. Independent numeric review already passed (prior section).

No source/model/label design changes, no benchmark2022→2024 scoring, no Git
stage/commit/push/delete/overwrite. Outputs create-only underclay-screen-1.0.1.
Stop on any error; do not auto-retry or proceed to fitting after a failed gate.
Completion of submission is not completion of extraction or predictive evidence.
Prepared (not run) clay_screen_result_review_job.py independently reviews saved
QC/embedding/cohort alignment, source accounting, metrics and the predeclared
decision on offline Modal CPU AFTER successful fitting. It does not fit or use
B2/weights. Do not run it before required output assets exist. No extra model
search or exposed-benchmark scoring is allowed.

### Earlier checkpoint — parity repair complete; full comparison not yet rerun

Independent offline reference review passed (ap-uUXsJ3a8RxqxFSH527iB3d /
fc-01M9SF9PWBRASKP59AHJ5C9AHG): exact mappings/means, corrected batch64 vs old
legacy means reproduces failure, maxabs0.000167548656,7220/22528values beyond
unchanged tolerance. Expected cross-policy failure, not a corrected gate error.
Corrected-workflow regression passed158tests/11knownRasterio warnings,
zerooutbound/B2/fits (ap-XGpXpjQP2iWbOqjP9WGsRJ /
fc-01M9SF9RC5MP15RQR1CN5ABPRY). Receipt clay-screen-1.0.1/tests-attempt-1.
Prepared corrected runner is now tested; full embeddings/fitting are NOT run.
Next execution must present/confirm its scope before starting the full batch;
do not confuse this completed repair with a measured predictive benefit.

Real pilot completed: ap-eh60afz7MvLjh3NHI3DmP8 /
fc-01M9SDMRM6QCN0WS493833S58D. All96input/mask/QC identities and C2a passed;
legacy-medium79date vectors reproduce EXACTLY (max abs 0), and all11legacy
means reproduce within original tolerance. Highest versus legacy date difference
max0.000343978405, 68,733/161,792 values beyond unchanged1e-5 tolerance. Thus
the precision mismatch is experimentally confirmed on the real checkpoint.
Highest repeats/invalid-value invariance exact; batches1,2,4,8,16,32,64 all pass
date/season/permutation gates against NEW highest reference. Selected64 on
engineering only, no prediction scores. Exactly750157348B/2864GET/16HEAD,
no transport errors/B2writes/fits; runtime1554s. All returned artifacts locally
size/hash-verified. Corrected NPZ SHA f7a9dda5f41d6d942fb619406f6ecc239b95c31ff03c9eac085def84a0eea903.
Final offline numeric review and corrected-screen regression PASSED. No full
batch or fitting rerun authorized by this record; do not claim predictive gain.

### Earlier diagnosis-stage notes (superseded by completed result above)

User requested completing the failed Clay parity correction. Preserve the original
A1 pilot and failed full batch. No fitting, B2 writes or benchmark scoring here.
Offline import-state measurement proves pinned Clay model.py changes float32
matmul precision from highest/TF32=false to medium/TF32=true at import. The A1
loader imported Clay AFTER configuration; batch extraction reapplied highest.
This is a confirmed policy drift, but its numerical explanation must still be
tested on the real pretrained pilot. Do NOT claim the full cause confirmed yet.

New src/models/clay_precision.py guards actual state before/after each forward.
Production src/models/clay_screening_features.py now uses the guarded forward;
follow-up Modal regression passed 131 tests (ap-vR8qgkRnnTEWfw2NcWPJSK).
Legacy clay_screening_job.py refuses NEW embeddings submissions with the old
reference; existing reservations remain collectable. Separate create-only
clay_corrected_screen_job.py is prepared, not run. It requires corrected-reference
success and same-code offline tests, checks 79 dates/11 means BEFORE full B2
acquisition, and reuses frozen metadata/cohort/design. Its namespace is
clay-screen-1.0.1; no old output is overwritten. Specification:
docs/clay-precision-correction.md. Do not launch its full batch merely because
the file exists; current active execution is the bounded pilot diagnosis only.
Modal CPU regression: 130 passed, 11 known Rasterio deprecation warnings, zero
outbound/B2/fits (ap-ELUxoCsKIUaBYrZvpJGcRR). Original offline random-weight L4
batch-size diagnostic passed 1,2,4,8,16,32,64 under highest; this is not evidence
of pretrained parity or prediction gain. Create-only evidence lives under
results/scientific_design_review/clay-batch-parity-1.0.0.

clay_batch_parity_live_job.py runs original bounded 2020 pilot only: 750,157,348
B2 bytes, 2,864 range GETs, 16 HEADs plus one hash-pinned checkpoint. It verifies
96 exact normalized tensor/mask/QC identities BEFORE downloading weights, then
requires legacy-medium single-patch reproduction of original 79 date vectors
and 11 means. Only after that may it create a NEW highest-precision reference,
check repeats/raw-invalid perturbation and batch/permutation parity at unchanged
atol=rtol=1e-5. No reference overwrite, no accuracy claim, no full-cohort retry.
The original client PDF remains historical; no silent replacement.

### Historical document audit — legacy batch parity failed, no comparison fits yet

Read-only collection of existing call fc-01M9QVN8HTCVTXX1MTVVV97Y94 retrieved
the original result; no new job, B2 read, checkpoint transfer or fit was started.
Saved create-only embeddings-attempt-1/receipt.json under clay-screen-1.0.0,
SHA256 0b6c5e11e6868e9e2ae82deed8e0c270870a72d12618122ba6f08f748a554403.
Status failed, ValueError, clay_screening_features.py:193: batched2020season
vectors did not match accepted A1 golden vectors at atol=rtol=1e-5. Cause and
numerical difference magnitude are unresolved; do not call it harmless rounding.
All32source hashes/C2a359blocks24windows/checkpointSHA passed; all16scene
completion events exist. Artifacts empty: no validated batch embeddings or new
A/B/B_tree/C fitting result. Preserve all prior work, no automatic rerun or
tolerance relaxation. Current user task is client documentation, not new fitting.
Collector docs/collect_clay_status_for_document.py only gets an existing call.

### Historical delegated screen checkpoint (13 December)

Latest user: take 1–3 hours, no routine questions, finish until Clay adds or not.
New explicit scope `configs/clay_screening.json`; design and preserved boundaries
in `docs/clay-controlled-screen.md`. Prior metadata-only proposal approval limit
is superseded for this NEW screen, not retroactively for completed experiments.
Only Modal sankar132095/main Python3.12. Train2018→20, develop2020→22; never score
exposed2022→24 archive. A/B/B_tree/C, same buffered folds/common eligible cells,
predeclared AP/paired-bootstrap decision. Existing baseline/labels unchanged;
2022dip unresolved, pretraining overlap unresolved, exploratory proxy claims only.
Runner `clay_screening_job.py`: tests → GPU synthetic → source metadata → full
hashed32sceneCOG acquisition + frozen features → CPU fitting. Create-only stage
outputs and call IDs under results/scientific_design_review/clay-screen-1.0.0.
No B2 writes, Git stage/commit/push, deletion or overwrite. One checkpoint transfer.
Do not repeat completed stages or spend ambiguously; collect saved call IDs.

Screen gates completed:145tests passed (attempt2; attempt1 fixture failure kept),
GPU64bitwise passed; metadata passed4,566train/4,504dev; offline lineage passed.
See stage job receipts for call IDs. Full32COGscope5,939,793,514B/22,674GET/32HEAD,
plus one5,158,764,629Bcheckpoint. Independent lineage review explicitly qualifies
the missing index-input identities in historical aggregation manifest. No result
score yet. Extraction submission follows these gates; do not launch duplicates.

## HISTORICAL — 2018 saved identity inventory COMPLETE; former metadata proposal

User "okay" approved preparing the next source inventory/proposal, NOT B2
execution. Used only three hash-pinned local metadata files on Modal
sankar132095/main, Python3.12.10. App ap-4z8eN6PwZE75aAbj02NKQz,
call fc-01M9QSEQY0BZBNFDY9866CWNE5, image im-aZgSsgEVg4W6xq672fk9aW.
67targeted tests passed (19new),0failures/skips/outbound/secrets/B2/EE/weights/
fits. New module src/datasets/clay_2018_inventory.py and test file; offline-only
runner clay_2018_inventory_job.py exposes NO live entrypoint. Do not rerun.
Saved receipt results/scientific_design_review/clay-2018-admission-1.0.0/
saved-inventory-attempt-1.json SHA
25e4039e6b973b8765d654b738d4dfccda125182ad4d9bd0b665196d68e2b73a.
2018historical audit already binds16rasters/8pairs,3002090358full-objectbytes;
dates Jan3/8/18,Feb22/27,Mar4/9/14. No3GBdownload/currentHEAD/header/pixel
verification occurred. Correct prior "2018notpinned" shorthand: historicalpins
exist;2018notadmittedtoClayP1/A1. Archivedaudit SHA d479185c... matches45408B
publishedsnapshot; exact16sourceVersionIds/hashes inreceipt. No latest fallback.
Proposal docs/clay-2018-source-admission-proposal.md: oneCPU2/4GiB/600s metadata
worker, exactly18HEADs (16TIFF+manifest+grid), <=1026GET (1024TIFF
ranges+2small control GET), <=7045029payloadbytes; noGPU/B2writes/decoder/
weights/forwards/fits. B2outputpathsnone; new metadata-attempt-1 local outputs
<=8MiB/createonly. Expected2-5min plusoverhead; ~$.0042-.0105 requestedcompute,
~$.0211at600s,notbillingcap/excludescharges. No live approval/executor yet.
Next on approval: implement separate2018guard+bounded schema metadata parser,
offline Modal tests, then only that metadata scope. Existing numeric P1 parser
does not check dtype/nodata/bandXML; A1 acquisition validator excludes2018.
Do NOT broaden completed scopes or use2020maskreferences as2018truth.
Full6371cell geometry planning != trainingcohort; complete decoder/pixel budgets,
2018acceptance,matched provenance and scientific choices stillunresolved.
No activejobs. A1/baselines/labels/exposedbenchmark preserved; no Git authority.

## CURRENT - A1 REAL-IMAGE ENGINEERING ACCEPTANCE AND OUTPUT REVIEW PASSED

Single approved run completed on sankar132095/main, app
ap-L3sK00ltMtG7bMbufvFlsx, call fc-01M9QRBV9JNVYD6CWTYK2CK9KA,
exact tested image im-TGlOJac6DqrJQP0fIcLfBn. NO retry or scientific error.
All96 mask-parity records checked;79 dates accepted;11 cell-year vectors;
1explicit abstention EPSG32644_E1415_N3920 (0accepted dates), as prespecified.
237frozen forwards: each accepted patch original/repeat/invalid-perturbation;
all same-shape repeats and invariance passed. C2a359block+24windowhash parity.
Exact B2 accounting750157348bytes/2864rangeGET/16HEAD, no failed/unexpected
request or SDK retry. One5158764629byte verified checkpoint, strict265encoder
keys and410exact reviewed unused keys. No persistent Volume or new B2writes,
fitting, labels, benchmark views, accuracy or physical-growth claim.
Create-only acceptance-attempt-1 has receipt.json (2361971B), patch_qc.json
(153029B) and embeddings.npz (698348B); combined3213348B <8MiB.
Receipt SHA d5d0500f9c783433d659e961c6a54c87e7d0ee4bfd5517fce4531eb283b8e9be;
QC SHA06ac42a06a0d900eddec6f3a5e9521375c60d2a038096dc44488efa3363ccfa1;
NPZ SHA10a0dad8cce57e734d20da8d91c027a5a96af23d8dd1d2b113e6e581b3dc7276.
Pixel stage247.944s (excludes weight transfer/load); full live call ~6min.
Descriptive cosine within-cell mean.945445 vs between-cell.828878; NOT a
selection gate, forecast signal, accuracy metric or representative estimate.
Offline saved-output review PASSED: clay_acceptance_review_job.py, app
ap-Mx68Du5UQweXHXPX4ZdwGi. Hash-bound saved artifacts only; no B2/EE/secrets/
weights/forwards/fits. Call fc-01M9QRW8ABJTZMGK279KVTFG0V, image
im-DKu3e2SnXCDlskjsNRudnX. Verified96records/79date mappings/11bitwise exact
recomputed means/explicit abstention, numeric schema/hashes, all2864range
identities/750157348bytes/16HEADs and strict checkpoint receipt. No new forwards.
Receipt output-review-attempt-1.json SHA
5daf12dd8ee546bdfde9e705169f89d1aad1d3b9f17e678c9265a7d0a83ab850.
No active job; do not resubmit any occupied test/live/review attempt.
README, scope, completion route and tracking updated to completed A1 status.
A1 accepts2020engineering only. Next scientific decisions/2018source planning remain; no batch/training
or publication authority and no promise of model improvement.
Earlier pending-live status sections below are historical; do not rerun A1.

## CURRENT - A1 exact executor tests PASSED; one approved live run starting

Test app ap-iM433xQrp1ZnX8OZIWZHHE, runner clay_acceptance_live_job.py, action test.
Only sankar132095/main/Python3.12. CPU executor-tests-attempt-1 then conditional
L4 executor-gpu-attempt-1; collect existing calls, never resubmit occupied jobs.
CPU 282passed, 14 known Rasterio warnings, 24.97s, no failures/errors/skips,
outbound0; call fc-01M9QR7WQWM034122C6TZD4DXS. Same image
im-TGlOJac6DqrJQP0fIcLfBn L4 synthetic whole-pipeline check PASSED20.881s,
88 accepted synthetic dates / 11 cell-years, 264 forwards, outbound0,
no B2/EE/weights/fits; call fc-01M9QR90C83W40FPTV3HCWF3C1.
Receipts under clay-acceptance-1.0.0/: executor-tests-attempt-1.json SHA
4a45d1ee743155fcb6d46dadbd67051ec20654f7be3d776fb6367dec90bf0454;
executor-gpu-attempt-1.json SHA
4faf5f47c851c01a16b4f62110c2cbc2895994c5996acd0f48f32476b99573bf.
Live command started, app ap-L3sK00ltMtG7bMbufvFlsx, action live --approved.
Durable live call: fc-01M9QRBV9JNVYD6CWTYK2CK9KA, submitted13:09:35UTC.
Auxiliary container-exec progress stream is unavailable (ClientClosed despite
exit0); no further auxiliary attempt. Monitor original collector/result only.
Do not launch another live command. Check acceptance-attempt-1-job.json for
the durable call ID and collect that same call; if only its reservation exists,
submission is ambiguous and MUST NOT be repeated. Final result pending.
User approved this one A1
scope, conditional on passing exact CPU/GPU gates; no further approval needed
for that bounded scope. No fitting/citywide batch/new-period/Git authority.
New code: clay_acceptance_executor.py, clay_acceptance_process.py,
clay_acceptance_control.py, executor/process unit tests and live runner.
One-shot guarded 16-object read; 96 bound decoded core references; C2a 359/24
parity before first forward; accepted-only three forwards; explicit abstention;
numeric vector archive; supervisor journals before requests and never restarts;
weights ephemeral; output <=8MiB create-only. No full-raster SHA reverify claim.
Default runner action tests only. Stop/report immediately on test/live error.
If CPU/GPU pass, the separately gated approved live action is:
MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run --detach -e main
clay_acceptance_live_job.py --action live --approved
Verify actual CLI bool syntax with local --help if needed; do not guess/retry
a scientific submission. Collect through --action collect-live after interruption.
Source/code hash changes after tests require a new offline attempt, not reuse.

## CURRENT - A1 scope approved; increment 1 regression PASSED

User "Okay please continue" approves the consolidated one-run A1 proposal in
docs/clay-a1-execution-approval.md. Only sankar132095/main; same limits and
ephemeral/fail-first/create-only protections. No A1 imagery/weights transferred.
New src/models/clay_acceptance_scope.py joins the pinned 2020 identities,
strips later-year label values, checks exact range accounting and 132px windows,
defines measured-cap AcceptanceStore and exact 359-block/24-window C2a parity.
New tests/unit/test_clay_acceptance_scope.py covers saved scope plus mutations.
Offline runner clay_acceptance_scope_job.py completed app
ap-UgzKCLPwrQYc0iBG0vvvBw; do not resubmit occupied attempt 1.
Image im-8zgpAX6rwXcfkSdCiCB3Sx; call fc-01M9QQGPEQG2RBN41ZQVFW7ECS.
256 tests passed (26 new scope/parity tests), 9 known warnings, 22.11s;
zero failures/errors/skips/outbound. Python 3.12.10; full snapshot matched.
Receipt clay-acceptance-1.0.0/scope-tests-attempt-1.json under
results/scientific_design_review/, SHA-256
2074ba5e1b207e8541e944652343782abd136d210c161ff04379179b14bb6148.
Frozen scope SHA b23caec42d6a71aff066e98721774fb64ba82ad6802e4977c440190c0611b026.
No active job. These are component tests, NOT full executor acceptance.
This runner exposes ONLY test/collect, no live worker or secrets.
Next after this component regression: integrate supervised end-to-end A1
executor, G1-G7, bounded output bundle and create-only controller; test that
exact code/image before its single approved live submission. No training,
2018 metadata/images, citywide batch, label changes or Git publication.
Earlier unapproved-A1 headings below are historical and superseded here.

## CURRENT — combined environment attempt2 PASSED; no active jobs

User "please continue yourself" approved the pending CPU/GPU offline attempt2.
Only sankar132095/main. App ap-pf0z34akVPsPvLRqLDaKE7, combinedimage
im-irROhttpLKKBhSo2Llfe69. CPU:230passed/9known warnings22.50s, including
11/11new A1tests, zero failures/errors/skips/outbound. This is17targeted test
files, NOT a whole-project full regression. All283codehashes/fixturehashes
matched; exact decoder pins, scientificstack unchanged vsC1, pipcheck0.
CPUcall fc-01M9QPVE6TGKQXGMR2Q2Q8XAW2, receipt environment-tests-attempt-2.json
SHA439dd2c53a8f64ec7089a11aaabe27d6439b4f6e3312ca0783048dbf96e3bbfa.
L4call fc-01M9QPWF8ABCBM4EBAK1KP1VGT PASSED12.743s; receipt
gpu-compat-attempt-2.json SHA
f5f8737093523ccee01bcc13461c7db470b1d0f7db72776872fd1aa6099ef70a.
Bothreceipts under results/scientific_design_review/clay-acceptance-1.0.0/.
Synthetic/random-init ONLY: same-shape repeated outputs bitwise equal,
masked-value invariance passed, four accepted dates, finite2048cellvector,
no gradients/secrets/B2/EE/checkpoint/fits. Batch-vs-single token maxdiff
3.0994415283203125e-06 recorded as descriptive, not bitwise equivalence.
Attempt1 preserved; do NOT rerun occupied attempt2 targets/jobs.

Runner now records bounded per-test JUnit results and11A1test outcomes, reports
missing fixtures before tests, validates early profile and prevents reusing a
passing stage to authorise changed code/image. No tests/acceptance were relaxed.
New consolidated proposal docs/clay-a1-execution-approval.md checked current
Modal/B2 pricing13Dec. Recommended one A1 scope:750157348B2bytes/2864GET/16HEAD
(16objects/8pairs2020), pinned5158764629-byte Clay weights, ephemeral scratch,
stopfirsterror/no retries, L4/2CPU/32GiB/1800s, createonly<=8MiB. Expected12–15min,
workercompute$.22–.28,~$.55at timeout excludingcharges/notbillingcap.
No volume/persistence or B2output writes. A1 IS NOT APPROVED OR IMPLEMENTED as a
full live executor yet; exact executor/offline acceptance must precede any live
submission after scope approval. G1–G7remain unexecuted; no model-gain claim.
Next: get one consolidated A1 approval; implement/test exact executor, then run
only that approved scope. No citywidebatch/training/newbenchmark/Git authority.

## CURRENT 13 December 2026 (A1 env) — attempt-1 stopped; attempt-2 awaits approval

Profile rule unchanged (`sankar132095`/`main`, per command). No active jobs.
- Inventory of decoder image `im-0HKeyu8VKFQxGQdRwkRQ2K`: passed, outbound 0
  (`clay-acceptance-1.0.0/decoder-image-inventory-attempt-1.json`).
- Combined image = C1 base `im-3C6XhG1n2xPXj7jdBiWgU4` + 12 pins `--no-deps`
  (rasterio 1.5.0, affine 3.0.1, cligj 0.7.2, pyparsing 3.3.3, shapely 2.1.2,
  boto3/botocore 1.43.0, s3transfer 0.17.1, jmespath 1.1.0, python-dateutil
  2.9.0.post0, six 1.17.0, urllib3 2.8.0); no EE/pandas. Built
  `im-OpIVx5jDL1sZke9Ir66ZyV`. Gates passed: added pins, scientific stack == C1,
  pip check clean, code hashes.
- `environment-tests-attempt-1.json`: FAILED, 52 failed / 178 passed, outbound 0;
  visible cause = missing baked joint-support fixtures (`/opt/vizag-joint*`).
  GPU stage not started. Do not rerun attempt-1.
- Prepared (not run): `clay_acceptance_env_job.py` attempt-2 = same image recipe
  + identical hash-pinned fixtures; fixed summary parsing. Runs only on approval.
- A1 itself remains unapproved; synthetic tests never satisfy G1–G7.

## CURRENT 13 December 2026 (later) — route + A1 proposal ready; awaiting decisions

Read first: `docs/forecast-completion-route-and-clay-acceptance.md`.
Use only `MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main`, Python 3.12. No active jobs.

**Verified this step (offline Modal, zero B2/EE, no secrets, create-only):**
- Safe B2 diagnostics implemented: per-attempt request ID, host ID, server Date,
  Retry-After, UTC start/duration in all `DecoderStore` readers and the 503 retry
  path; a hidden SDK retry is fatal. 114 passed, outbound 0.
  `transport-diagnostics-1.0.0/transport-diagnostics-tests-attempt-1.json` SHA `8e917d2b...`.
  Live B2 behaviour is untested; 503 cause unresolved, not assumed.
- Context geometry (`forecast-review-2.0.0/context-geometry-attempt-1.json` SHA
  `c6c5049c...`): Clay input footprint 1,320 m; required cell-edge gap 1,320 m =
  3 rows per side of each northing-band edge (now 1); AOI-only lower bound
  669/6,371 cells abstain (all 459 boundary cells); development 2020–22 9/147
  positives and 364/4,357 negatives affected.
- Reconciled review-2 (still DRAFT; its pinned config is unchanged). Its
  corrections are listed in the new doc, section 1. 2018 imagery is not pinned.
  The failing 20240330 object is not on the issue-year forecasting path.
- Joint-support provenance unchanged: 276 decoded + 12 count-determined masks;
  no reflectance recovered, no label validation. The 2022–24 archive remains
  exposed and was not read.

**Unresolved (user decisions):** claim scope (Track P exploratory proxy vs Track V
physical validation); A1 approval with weight persistence and 503 allowance;
AOI-in-context abstention policy; Arm B features/radius and tuning grid;
operating rule/minimum effect; new confirmatory period/region.

**Single next execution step:** A1 real-image acceptance, ONLY after explicit
approval. Scope: 2020 epoch, 12 fixed cells, 8 pairs, 750,157,348 bytes / 2,864
GETs / 16 HEADs; Clay v1.5 checkpoint 5,158,764,629 bytes; L4/2CPU/32GiB,
1,800 s; gates G0–G7 (incl. bit-exact C2a reproduction and mask parity with the
decoded joint masks). Before it: build and offline-test the combined
torch + decoder image. Do not rerun occupied runners/targets.

## CURRENT 13 December — evaluation contract drafted and checked; Sankar only

User requested project completion using only the Sankar profile. Continued the
next data-free design step, not unbounded B2/weights/fitting. New
`docs/forecast-evaluation-review-2.md`, JSON contract
`configs/forecast_evaluation_review.json`, review/timing/context guards in
`src/models/forecast_protocol_review.py`, and `forecast_protocol_review_job.py`.
Runner refuses local submission unless MODAL_PROFILE=sankar132095 and
MODAL_ENVIRONMENT=main; no global profile change, no secrets attached.

46 targeted synthetic tests passed0.12s/outbound0 on Modal3.12.10, same source
hashes. This is NOT a new full-suite regression. App
ap-03nJrEU83owJCN5fkLRhKY/call fc-01M9QH1EVDAZH2PRZNFRXN8S86,
image im-oRSJyvcic1V9jUXXctjNOA. Receipt
results/scientific_design_review/forecast-review-2.0.0/protocol-review-attempt-1.json
SHA7c79c1216c4624be90d1f4320aa7b3c98b7b08aa0a8202c153a41ad5f585d230.
Occupied target/job: do not rerun. No active jobs, B2/EE, downloads, fits,
relabelling, overwrites, commits or publication.

Important new design check: existing500m cell buffers do not automatically
separate1280m Clay contexts. Proposed exact full-context non-overlap+500m gap
requires context-aware memberships before image fitting. No citywide membership
recomputation was performed. Timing guard checks exclusive Apr1UTC cutoff and
separates retrospective acquisition-time from historical-publication claims.

Protocol remains DRAFT, not frozen/approved. Five material choices stay open:
proxy-vs-physical claim, new confirmation/exploratory strategy, reference-source
feasibility, operational requirement, exact image/features/head/tuning design.
Recommend an explicitly exploratory proxy prototype until independent reference
and new evaluation exist; do not silently adopt that as a physical forecast.
Next implementation scope needs these choices resolved at the applicable gate
and a bounded real-image/weight proposal before any new B2/encoder execution.
Training remains blocked. Completed joint-support evidence below is retained.

## CURRENT 13 December 2026 - joint-support diagnostic completed offline, zero B2

**State.** The 12-case joint Sentinel/SCL x DW seasonal-support diagnostic is
now complete from saved evidence. No B2/EE request, secret, fit, label change,
weight download, B2 write or Git operation occurred. No active jobs.

**Why no B2 read was needed.** The pinned review-1.4.1 statistics
(`results/scientific_design_review/review-1.4.1/patch-review-receipt.json`,
SHA `9649158d...`, the audit's `prior.json`) record the missing 20240330 date's
core valid count per cell as exactly 2500/2500 (8 cells) or 0/2500 (4 cells:
SCL 0 / non-finite everywhere). Those counts determine the 50x50 masks uniquely.
The joint audit had reproduced these prior statistics exactly for all 276
decoded cell-dates. Final-date masks are *count-determined*, NOT re-decoded.

**Run.** `joint_support_completion_job.py` (new) on tested base image
`im-0HKeyu8VKFQxGQdRwkRQ2K` + 3 new files -> `im-uTLsBXaKWg2vBp3xpBBlS7`.
Remote verified 17 reused-module hashes against the passing retry test receipt
(SHA `421d295d...`), then ran 42 tests (new + joint-support + resume regressions):
**42 passed in 3.26 s, outbound 0**, Python 3.12.10, then computed. Worker 4.57 s.
App `ap-87kCqgebCbV1X1bj1onmkr`, call `fc-01M9QFERDCZXN2P7WA91KNE49Q`.
Receipt `clay-design-1.0.0/joint-support-completion-attempt-1.json`
SHA `8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a`
(job record SHA `5099cbf7...`). Completed valid-array SHA `79698856...`.
Gate passed: the all-valid DW-only reference reproduced the saved DW expansion
review (`paired-dw-expansion-review-attempt-1.json`) built counts/predicates exactly.

**Result (primary >=4 valid dates).** 12/12 cells scorable; 11 keep all 2500
AOI pixels, E1474_N3901 keeps 2353. **Zero >=10pp predicate changes vs DW-only
support** in either transition, for k=1..7. Full-vs-selected disagreement
unchanged: 0/12 (2020-22), 2/12 (2022-24: E1442_N3898, E1457_N3893). All four
drop/rebound dips persist under both observation sets. k=8 changes (3 full, 1
selected) come from tiny selected subsets (e.g. n=2) and are descriptive only.
Robustness: at k=4, 11/12 cells' supports do not depend on the final-date mask at
all (2024 counts are >=6 or exactly 4 without it); only E1474_N3901 relies on the
count-determined mask. **Fragility found:** four cells have exactly 4 valid 2024
acquisitions (the production minimum), so their composites have zero margin.

**Claim boundary.** Seasonal support on 12 outcome-selected cells only. Not
per-acquisition joint masks, citywide label error, physical truth, 2022-dip
cause, prospective eligibility or forecasting improvement.

**B2 503 status (deferred, not solved).** All five live failures are on one
object version (`...20240330..._reflectance.tif`, 162,299,571 bytes), in three
adjacent 256 KiB blocks at 125.8-126.6 MB; block 126091264 succeeded once and
failed four times; ~13,800 other range GETs returned 206. Transport logs keep
status/type/message hash only - no request IDs, Date or Retry-After values - so
the service cause cannot be diagnosed or escalated. Any future pipeline that
reads this scene (e.g. Clay real-image embeddings) may encounter it again: add
request-id/header/timestamp capture before any new approved B2 scope.

**Modal profile trap.** The machine's ACTIVE default profile is
`charanch53030`, which gets PermissionDenied on this project's calls. Project
work lives in `sankar132095`, env `main`. Run with
`MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main modal run ...`; the global
active profile was NOT changed.

**Performance reconciliation (13 Dec).** No saved AP of ~0.19 or ~0.34 exists
as a headline result. Holdout 2022->2024: baseline E1 logistic AP 0.292904
(4504 legacy-eligible rows, trained 2018-22); proxy-1.0.0 logistic 0.275247 /
tree 0.282794 (4513 issued rows, trained 2018-20 only, exposed benchmark).
Different cohorts/training/thresholds: not a clean comparison. "19%" matches
logistic recall 19.03% @0.15 or 2018-20 prevalence 19.39%; "34%" matches only
baseline spatial-CV fold-0 AP 0.3391 (pooled OOF 0.3700). Tree-minus-logistic
AP CI includes zero. See tracking/progress.md 13 Dec table.

Do NOT run `joint_support_review_job.py` (success-only; targets failed retry
output). Do not rerun the completion runner (target/job occupied).

## Earlier entries (historical)

CURRENT12December: approved bounded503 final-pair attempt FAILED; STOPPED.
NO ACTIVE JOBS. Do NOT rerun occupied retry test/live targets. New approval
needed for any further B2 scope. 106offline tests passed8.65s,outbound0,
9known synthetic warnings; same-code/image gate PASSED. Testapp
ap-ROcaEbvl9r642MivL0OLuN/call fc-01M9KA56G66KVRBYSCAD90RSNC,
image im-0HKeyu8VKFQxGQdRwkRQ2K. Testreceipt joint-support-retry-tests-
attempt-2.json SHA421d295db1481e2c35aeb7051038eb47bb078d265429ba762e1917a51116ee90.
Liveapp ap-01ohHD9gHHSEXqmBKrmh5t/call fc-01M9KA7P4PNJDY1CMWTXY3NZK3:
20.463919961s; first range126091264-126353407 returned503ServiceUnavailable
THREE times, backoff1s/2s, then terminal stop.3GET1HEAD,786432reservedbytes,
0completedpixelbytes. This is persistent across the approved retries, NOT a
proven rate-limit/corruption diagnosis. All attempt charges and hashes logged.
23seedpairs/276records recovered; NPZ/lock hashes identical to approvedseed.
Live receipt joint-support-retry-attempt-1/receipt.json SHA
d2eca1d9115116c1be46c9dc60fa9ac2b0c4d81a0cf834e273b993c54cf290b7.
No success summary or offline success review; joint_support_review_job.py
targets this failedoutput and MUST NOT run until retargeted to future success.
No labels/fits/weights/B2writes/Git or predictive improvement. Next meaningful
decision is a separately bounded service/download-path investigation or a
later approved retry, not more automatic full/final-pair attempts. Existing
scientific gates remain open. Earlier CURRENT entries below are historical.

Latest: retry test1 passed106 tests but local handoff BLOCKED source hashes:
two retry/accounting files were strengthened during image build, after upload.
No B2 job submitted. Full result preserved as joint-support-retry-tests-attempt-
1-mismatch.json (not a passing same-code authorization). Local Python -c
diagnostic also failed quoting before executing; replaced by a checked-in-style
control script joint_support_test_receipt.py to collect existing remote result.
Fixed runner captures source hashes before image construction and rejects local
changes before submission. Freeze source now; fresh test2 must pass matching
hashes/image. Do NOT rerun occupied attempt1 targets. Approval remains only for
one bounded final-pair live attempt after its matching tests pass.

12 December 2026: user "yes do" APPROVED the proposed final-pair HTTP503-only
exception (55,889,211 reserved bytes /214 GET /2 HEAD; <=3attempts per range,
<=20extra attempts; 1/2second backoff or Retry-After <=30seconds). Implemented
as separate RetryFinalPairStore; baseline readers unchanged. Original23pairs
remain hash-pinned. All106 affected offline Modal tests passed9.31s, outbound0,
9known synthetic Rasterio warnings. App ap-uuskUvLj8OKIv2b2N9UjiN,
call fc-01M9K9Z758CK1059CRZ9ZFZKA1, image im-tDgMJDpxL7owMJ2IhI2Nff.
Waiting for create-only test receipt transport; no live B2 job submitted yet.
Fresh runner joint_support_retry_job.py; targets joint-support-retry-tests-
attempt-1.json and joint-support-retry-attempt-1/. Stop every non503/fatal error;
no whole-run retry. Offline successful-range accounting now retains/charges
failed attempts and is fault-tested. joint_support_review_job.py retargeted
to this new image/output: run ONLY if all288mask output completes successfully.
No labels, fitting, B2 writes, weight downloads or Git publication authorized.

CURRENT: final-pair-only resume1 FAILED on anotherB2HTTP503; STOPPED/NOACTIVEJOBS.
92offline tests passed8.89s,outbound0; sameimage im-g6dUjtPRzdJOiwuh9U4Btn
live app ap-LBuZdfux40tMG7OyijQ5UL/call fc-01M9K8WVT4F6QWPYW733XPNJ7Z.
35.800031196s,49GET1HEAD,12845056reserved/12582912completedbytes.
Probeblock481SUCCEEDED,thenlaterblock482failed503ServiceUnavailable:
126353408-126615551, samepinnedfinalreflectanceobject/version.23pairs/276masks
preservedwithIDENTICALseedmask/lockhashes; no wholebatchrepeat/no sourcechanges.
Receipt joint-support-resume-attempt-1/receipt.json SHA
6c1323b72eb0e54c8e812d1b72e585b3abf8f5416b416bb08cf7cba0ce29a615.
No joint-support completion/summary/successreview, no labels/fits/B2writes/Git.
Backblaze official integration checklist reviewed12Dec: 503nonupload APIs
should honorRetry-After or exponentialbackoff starting1s. NOT proof of rate
limiting (actualerror ServiceUnavailable,notSlowDown). Currentstop-any-error
rule forbidsautomaticretry, so none enabled. Newapproval REQUIRED to except
503rangeGETonly: propose<=3attempts/range,<=20extraattemptstotal,1/2sbackoff
orRetryAfter<=30s(otherwisestop);55,889,211newbytes/214GET/2HEADmax,
samefinalpair,23savedpairsreused,600sworker,retries0atSDK/functionlevel.
No implementation or networkexecution of this exception yet. Don't blindly
continueone-shot resumes or retrywhole1.84GBbatch. docs/sentinel-joint-support-
proposal.md records requestedscope and failureevidence. Futuretestedtransport
must explicitlylog/account every503attempt, preservepartialstate, stopallother
errors, and updateoffline review's range-accounting contract forfailedattempts.

CURRENT:92resume acceptance/regression tests passed8.89s,outbound0;9known
synthetic RasterioPendingDeprecation warnings. App ap-gWzu9FIA4dc1wHS2bIUwrt,
call fc-01M9K8SN9545YTEVZY77RXB8PX,image im-g6dUjtPRzdJOiwuh9U4Btn.
Testreceipt joint-support-resume-tests-attempt-1.json SHA
b30cf97a288bfef51320e1cf404e85124ac369f0864ab2b4bb3bbf24bd24d382.
Same-image final-pair live RUNNING app ap-LBuZdfux40tMG7OyijQ5UL.
Do NOT resubmit. Cap50646331newbytes/194GET2HEAD,600sworker,
540schild,2CPU4GiB,retries0.23savedpairs verified/reused; probe481first.
After success ONLY run adapted joint_support_review_job.py (sameimage, fresh
resume output,2HEAD/194GET50.65MBcaps, allreusedmaskslots equality checks).
On error stop/report and preserve seed23pair evidence; noautomaticretry.

CURRENT: user "continue" approved final-pair-only resume, NOT wholebatch.
Implemented datasets/joint_support_resume.py +joint_support_resume_job.py,
strict276record/mask/date/config/scope reuse and FinalPairStore allowing only
final20240330pair,50646331bytes/194GET/2HEAD. Probefailedblock481first after
versionedHEAD; retaincache so no extraGET. Firsterror stops, SDKretries0.
Source executor/process now accept validatedresume seed, preload checkpoint23,
readonlylastpair, complete288records, childtimeout540s,parent600s.2CPU4GiB.
Fresh offline tests RUNNING app ap-gWzu9FIA4dc1wHS2bIUwrt; no live resume yet.
Fresh targets joint-support-resume-tests-attempt-1.json and
joint-support-resume-attempt-1/. Don't repeat oldfullauditattempts. Onpass use
same-image/currentcode gate, then approvedrunonce. Onerror stop/report.
Expected1-3min+build/tests,CPU/RAMestimatedunder$.01excludingcharges/notcap.
Create-only8MiB output, no B2writes,weights,fits,labels/Git. After success adapt
offline review to freshresumedoutput/new2HEAD50.65MBlimits, verify allreused
maskslots unchanged and all288recordidentities, then recomputeall12supportcurves.

CURRENT12DecemberIST: fresh joint audit2 FAILED; STOPPED, NO RETRY/activejobs.
Now exact captured cause: B2 ClientError HTTP503 ServiceUnavailable,GetObject.
App ap-RHgrRQpUu0qXem86ufKRCh/call fc-01M9K6PXNJES38Y63ERP9A8GD6,
same80-test image im-b03m5A20MWZ5tSMfIDeswX.1047.626991518s,
6873GET47HEAD,1799727117reserved/1799464973completedbytes. Failure on final
20240330reflectance range126091264-126353407,262144reserved/0completed.
No unexpectedblock, no guard relaxation. Attempt1underlyingcause STILLUNKNOWN;
do not retroactively label it503. Original failures/tests preserved.
Logging and recovery fixes WORKED:23completepairs/276daily records saved as
explicitly partial,not scientificcompletion. NPZ slots not represented by
records are placeholders,NOT observed zeros. Outputs under
joint-support-audit-attempt-2/:receipt SHA
a0816d0506e326fb68ffaa0f7bcd0679cbf5549630bc2dc7f26a587e8c15679f;
sentinel_support_masks.npz31375bytes SHA
da3e66a0c1fff4c10da4860fd37954f0df1fc7ed7c3fccfec0b934a417a4de31;
source-lock.json269477bytes SHA
882308558dd483faaca6771e42a15025a90d7a7774bc829ae6a9befd68561c54.
Next prepare RESUME-ONLY finalscene pair,not wholebatch: saved plan gives
reflectance50069504bytes/191GET +SCL576827bytes/3GET =50646331bytes/194GET,
2HEAD. New distinct scope,not approved/executed. Propose checking the failed
pinned allowed block first within SAMEcache/budget; stop503before fullpairread.
Then merge only after validating partialarchivehashes,276record/date identities,
same pinned scope/config/versions and allnew12records. No filled-in missingdate.
Future executor needs strict tests; no automatic backoff/retry authorized.
Success-only joint_support_review_job.py remains unused (pointsattempt2which
failed; MUST retarget to any future successful resumed output before use).
No labels/weights/fits/B2writes/Git or forecast improvement. Actual scientific
joint-support gate stillOPEN. Modal read-only monitor CLI '-c' parsing failed
before remoteexecution; workerunaffected; no monitoring retries/datarequests.

CURRENT12DecemberIST: user "plese resolve and run" authorized fixes and one
fresh bounded rerun.80offline Modal tests passed5.81s,outbound0;test3 app
ap-Avqrezmu0oLpX14jgRfebr/call fc-01M9K6M61V1SN0X93ZZRT7M51A,
image im-b03m5A20MWZ5tSMfIDeswX. Test3receipt SHA
5de608384a7c23d3e3888b88be1c751000e75fd1dd58768063fa149abd8313d4.
Fixes verified: first transport error type/status/code captured before native
EOF without rawmessages/credentials; fsynced per-scene mask/lock+commit markers,
parent recovers latest committed partial on child failure/crash; tested late
failure recovery23pairs and corrupt/uncommitted checkpoint rejection. Checkpoints
protect child-process failures, not total host/container loss. No SDK/autoretries.
Fresh live2 RUNNING app ap-RHgrRQpUu0qXem86ufKRCh; don't resubmit. New caps
additional1837790536bytes/7019GET48HEAD, separately from oldreserved1799464973/
completed1799202829. Output joint-support-audit-attempt-2/ create-only<=8MiB.
After success only, use joint_support_review_job.py offline review (now points
at attempt2/newimage), then update measured docs. On failure stop/report and
preserve returned partial masks; do NOT repeat entire batch automatically.
No independenttruth/cause/modelgain claim; no labels/fits/B2writes/Git.

CURRENT: approved joint-support live attempt1 FAILED; STOPPED, NO RETRY.
App ap-Ay6zT2KtpAXOt47MogW1QM/call fc-01M9K5BH7N6KW118CHDVPNP441;
same77-test image im-WIXMQHEnTsIFn9r8ygv4iT. Worker566.48352414s.
Gate final20240330reflectance decode, RasterioIOError,transport_failed=true,
unexpected_request=null,childexit0,timed_out=false,finalaccounting=true.
6872GETattempts/47HEAD;reserved1799464973bytes,completed1799202829bytes.
Last262144byte interval125829120-126091263 returned0completedbytes for
2024/...20240330..._reflectance.tif,VersionId retained in receipt. NOT a
proven cap/allowlist denial, timeout, HTTP500 or corrupted source. First
underlying transport exception was NOT retained; RasterioIOError wraps it.
Receipt joint-support-audit-attempt-1/receipt.json SHA
eebd4286945dce28fdea74bd04dd9dd9e1b2e1a3500cb42d19a1ea6dde09f2bf.
No numeric mask/summary artifact returned: intermediate arrays lived in child
memory and were only serialized on full success. Do NOT claim recovery of
completed scene masks or completion of joint support. Earlier DW results remain
complete; no labels/models/B2objects/Git changed. No active jobs.
No offline success review was run; joint_support_review_job.py remains unused.
Next safe fix/design: preserve FIRST redacted transport exception/code/status
before native EOF, and durable per-scene masks/identity checkpoints that remain
explicitly partial on failure. New tests required; no blind retry, dependency
upgrade or source mutation. Any rerun needs a fresh exact transfer scope;
consumed bytes are not free/unconsumed and current allowance is not reusable.
Older running/passed entries describe earlier stages, not live success.

CURRENT: final joint-audit77tests passed4.62s,outbound0,Python3.12.10;
live approved audit RUNNING. Test2 app ap-VfhUSnyAwUMzkrv0Xyoef5/call
fc-01M9K59YWZRQJMN5R087WHG9X7/image im-WIXMQHEnTsIFn9r8ygv4iT.
Test2receipt SHA5824b2da5275674f65abb45765af6f65bfff0d5ba9d7f1ef18eb31633594710d.
Test1passed76/4.90s, preserved; added preallocation NPZheader safety gate,
not a failed/retried test.9known syntheticRasterioPendingDeprecation warnings.
Sameimage live app ap-Ay6zT2KtpAXOt47MogW1QM/call
fc-01M9K5BH7N6KW118CHDVPNP441,submitted2026-12-11T18:20:26.704640Z.
Target joint-support-audit-attempt-1/ and job/reservation now occupied.
DO NOT RESUBMIT. Await existingcall, collect ifneeded. Stop/report firsterror.
Supervisor child timeout1680s,parent1800s,exact1.837790536GB7019GET48HEAD caps.
After successful collection only, run joint_support_review_job.py --action review
offline on Modal to verify artifacts/range accounting and recompute support
curves from saved numeric masks. No additional B2reads for review. Combined
live+review scienceoutputs<=8MiB. Preserve alloldresults. Phase8paused/nofits.

CURRENT: user "okaay do it" approved exact new joint-support read scope.
Implemented joint_support_audit_job.py and datasets/joint_support_inputs.py,
joint_support_executor.py,joint_support_process.py,utils/joint_support_control.py.
Fresh offline acceptance tests submitted to Modal; live NOT yet submitted.
Test app ap-5LzY75veasdFBu2dQ6bAU5. Await tests; execute approved scope only
after same-image/current-hash tests pass. New tests and output target attempt1.
Uses existing NativeDecoderFile+sticky failure and isolated child1680s; worker
1800s,2CPU4GiB. DecoderStore defaults unchanged; per-class caps allow isolated
JointStore bounds1837790536bytes/7019GET/48HEAD, source scope regenerated from
pinned saved inputs before any IO.36DWNPYs and boundary reused,0EErequests.
All288core mask statistics must reproduce saved daily counts. Store numeric
valid/finite/SCL masks for reuse, no reflectance arrays locally. NPZ<=3MiB;
combinedcreate-only8MiB. No weights/fits/B2writes/labels/Git. Stop/report any
error, preserve receipts; no automatic retry. Older unapproved notes superseded
only for this exact scope; scientific readiness/modelgain still not established.

CURRENT: joint Sentinel/DW seasonal-support scope prepared, NOT executed.
Actual mask config configs/preprocessing.yaml#mask, not configs/masks.yaml.
Path lookup mistake documented; no scientific/data failure. New pure helper
src/labels/sentinel_joint_support.py plans canonical54px halo/50px core windows,
applies existing mask+six-band finiteness and compares common seasonal support.
Primary min4dates is existing production rule; predeclared1..8curve descriptive.
NOT per-acquisition joint DW masks, independenttruth or prediction eligibility.
35offline Modal tests passed0.93s,3.12.10,outbound0;app
ap-MKYOoIwt7ICjVso95n00Pf/call fc-01M9K44X6JHNPKEPTH7J9YA3MK,
image im-46FsuKirDexx1XCycq95E5. joint-support-plan-attempt-1.json SHA
f09ec4f750ef163e09f7d660d3a3c1fc33a9228f43b9a17c39f300705444bf29.
Planning runner target/job/reservation occupied: DO NOT RERUN. No activejobs.
Verified conservative old74px envelope covers new54px tiles/intervals:
1837790536bytes,7019rangeGETs,48HEADs,48pinnedobjects/24pairs/288cell-dates.
New B2 scope still needs approval; old allowances consumed. No EE/boundary
requests,weights,fits,writes,labels/Git. Proposed2CPU4GiB1800s,retries0,
10-25min plusbuild/tests,$.02-.06CPU/RAM estimate excludingcharges/notcap;
8MiB create-only joint-support-audit-attempt-1/ with <=3MiB numeric masks NPZ.
docs/sentinel-joint-support-proposal.md has complete scope/contracts/limits.
Live executor NOT implemented; require crash-contained native adapter/sticky
latch,exactnewscopedguards and same-image current tests before any approved IO.
Pure planning tests do NOT certify that future executor. Preserve baseline.
Prior12case DW batch remains complete;2022cause/modelgain still unresolved.

CURRENT: fixed12case DW sensitivity batch COMPLETE, not fullproject/allD2.
User authorized grouping remaining11cases.93Modal tests passed13.39s,outbound0;
app ap-voMlWeV90c6QXf9a6DEWaZ/call fc-01M9K2QAC8EAC50HGXBRJQ0EQW.
Sameimage im-7iUiZIPWOP30DnlufE2Toa live app ap-GIGTgqvgupfUQktnk1lGuF/
call fc-01M9K2T07RWP8Q5PKXAE083ZM7 completed42.203741396s,72steps,
6metadata/33thumbnail/33GET,669504pixelbytes,allHTTP200,0B2requests/fits/writes.
Reused prior3NPYs/boundary; metadata stable and agrees with originalcanary.
Offline review app ap-QYzvcALfsBpdQYzlnBFNp9/call fc-01M9K2XPEMJWWTEV9T3Z3WYZ2H
passed: all12AOIcounts match plan,2500commonpixels each,exact10pp arithmetic,
request limits and fixedpopulation.0outbound.2020-22threshold disagreement0/12,
2022-24=2/12. Four drop/rebound dips persist under bothsets. Notcitywideerror/
physicaltruth/cause/modelgain. Labels/baseline/exposedbenchmark preserved.
See docs/dw-observation-sensitivity-results.md for all hashes/results/limits.
Outputs paired-dw-pixel-expansion-attempt-1/, tests-attempt-1 and offline
paired-dw-expansion-review-attempt-1.json are occupied; DO NOT RERUN runners.
No active jobs/errors/retries. Next actual joint Sentinel/SCL support scope,
reference/qualifiedclaim,Clayreal-imageacceptance,controlledmodel evaluation.
No training/weights/newdata/Git authority inferred from completeddiagnostic.
Older in-progress/proposal headings below are historical.

CURRENT: user "do all at a time" authorized bounded remaining11fixedcase batch.
Implemented dw_pixel_expansion_job.py, labels/dw_pixel_expansion.py and guarded
create-only output transport/tests. Offline Modal tests submitted; await result
before live execution. Reuse canary3NPYs/boundary,0B2requests;6metadata checks,
33thumbnail/33GET max1081344pixelbytes;2CPU4GiB1800s,retries0,<=2MiB output.
Fresh targets paired-dw-pixel-expansion-tests-attempt-1.json and
paired-dw-pixel-expansion-attempt-1/. Same-image/current-code tests required.
No training/weights/label changes/Git authorized by this bounded batch.
Stop/report any error immediately, preserve failed evidence; no automatic retry.

CURRENT11December2026: one-cell three-epoch canary COMPLETE, not full D2/project.
CRS correction verified:86passed9.22s,outbound0,Modal3.12.10. Test3 app
ap-biymAaBpa4htv2negUL6is/call fc-01M9K1KXVMWAFRJX5GC4X2W7ES/image
im-pH637AcWsuggc7TlkdW70c; testreceipt SHA
37239af1e36d5fed8a195f5a6f7e9650773181ff697d515aee03d4f7d2da7f1f.
Same-image live2 app ap-JxmE4DANjHpjikVwcLs9AE/call fc-01M9K1P780A51SK9VK0PJ8YX0Z:
8.19703482s,6metadata values,3thumbnail creates,3pixelGETs allHTTP200;
3NPYx20288bytes=60864pixelbytes.0newB2requests, saved boundary reused;
cumulative canary B2scope remains1HEAD/1GET32768bytes from live1. Before/after
metadata stable. All2500AOIpixels supported for all3epochs;0built/label mask
disagreements. Full/selected8date fractions2020=.5488/.702,2022=.3748/.418,
2024=.5164/.5056. Full/selected tiepixelcounts90/41,58/79,42/112.2022dip
persists in both; no cause/independenttruth/modelgain claim.
Live2receipt SHA7323b342039a066fa6e7d8104eeac93d2acb05e2f05d5b1a057305584592baa8;
summary SHA4c21af215c53b4b3a5d3b26ead3184a03a567b77675057dce3f2d904a2ee3f5d.
Seven output files185236bytes total, below1MiB. No fits/writes/label changes/Git.
Offline fixed-threshold review completed on Modal,5synthetic arithmetic checks
pass,outbound0; app ap-RtHPRz7gpMsBml8lOI2rne/call fc-01M9K1WQHQXKZ3F80T6RAV2J0D.
2022->2024 fullchange.1416 vsselected.0876 flips numerical>=.10 predicate.
2020->2022=-.174/-.284,neitherpositive. NOT eligibility-aware label replacement.
Artifacts: paired-dw-canary-threshold-review-attempt-1.json; do not rerun.
Threshold-review receipt SHA
762b151edb28e3237029859c01cc9a008defe62c66425fb07bf67b060f693568.
Final-log warning followed saved review success/CLI0; no active jobs. Runner
test3/live2 paths occupied: refuse rerun. All approved canary EE scope consumed.
Next proposal (not yet executed): remaining11fixedcases, reuse thiscase's tiles
and pinned boundary,33newthumbnail creates/33NPYGETs<=1081344pixelbytes,
6newmetadata checks. Exact bounded expansion proposal at top of diagnosis spec;
must test per-cell geometry/masks and approve new scope before new reads.
Still open: real joint Sentinel/SCL support, independent truth/qualified proxy
claims, Clay real-image acceptance and controlled evaluation. Phase8paused;
no80%or deployment claim. Previous failure notes below are historical.

CURRENT11December2026: alias fix VERIFIED by84passed6.99s on Modal3.12.10,
outbound0, test2 app ap-w1MmeCvGuv102J3JE9G44G/call fc-01M9K0XYV7X1VV1WM6M2HC22G4,
image im-0JQZUolY9lOOEjr51dt3W9. Test receipt SHA
e7053b95a4e34192de30979620b814c0ac122fad9356b58c20a4467be143d3b7.
Same-image live1 app ap-UT9vuUVtTfwfVhcJaL6SRx/call fc-01M9K10595BTXM7127QEHBP8QF
stopped after verified boundary1HEAD/1GET32768bytes: Unexpected boundary CRS.
Saved file declares urn:ogc:def:crs:EPSG::32644; decoder incorrectly assumed
geographic4326 only. NOT data corruption. No EE authentication/metadata/pixels,
weights/fits/writes/Git. Worker1.053552342s; CLI1,no active jobs,no retry.
Live1receipt SHA847bb4bbc93441c6e9b422380338eaf9967fbbb58a440859f7148fd685ec50d2;
boundary SHAafe9ed8aad6f3f37d628f8ecb3b772bc4ae051d8251517d0cdea6ca8ded9df49.
Corrected CRS handling implemented, UNTESTED: honor explicit32644 without
reprojection; transform only validated4326. Added exact saved-boundary2500pixel
test and projected pixel-center fixture. Resume uses pinned saved boundary+
failure receipt, NO B2 secret/client or new B2 requests. Do not reread B2;
its1HEAD/1GET scope is consumed. Existing EE3epoch scope remains unconsumed.
Runner now fresh test3/live2 paths. Next continuation: test3, then live2 only
after pass/same-image/code checks; no new data-scope approval needed. Prior
test1/test2/live1 evidence unchanged. Fullproject/D2notcomplete; no2022cause/
accuracy/80%claim. Final-log warning after successful test2receipt/CLI0 was not
a test failure. No scientific processing ran locally; CRS metadata inspected only.

LATEST11December2026: pixel-canary scope APPROVED; offline test1 FAILED,
stopped before live submission. App ap-MYesakhkfmOXkSXES85LNY / call
fc-01M9K0MNCK11CD6ZXKZNA9BTYJ / image im-p5KhchghC5A9nsy5CrvTJF:
71passed,13failed in9.59s, outbound0/B2reads0/pixels0/fits0.13failures share
metadata AST allowlist check at bind. Guard expected Filter.inList; official
SDK source implements inList via Filter.listContains with operands reversed.
Serialization parity/membership and mask/NPY tests passed; transport fault
tests were blocked by this early guard, not validated as passing.
Failed receipt paired-dw-pixel-canary-tests-attempt-1.json SHA
9e5fbda75232c35c638825e5bd29fe0a8ba97bb5597ab53092fdf74e7ad62e10.
CLI1; live job Test-Path=False, no active jobs. No automatic retry.
Narrow alias correction implemented + explicit serialized-name assertion and
unexpected-name diagnostics; UNTESTED. Runner points at fresh test2 paths;
test1/job/reservation/evidence unchanged. Next continuation: test2 only, live
only after pass/current hashes/same image under existing approved scope.
No need to repeat data-scope approval.3epoch canary remains entirely unconsumed.
No model improvement/2022cause/80%completion claimed. All prior manifest and
source results preserved. Full implementation now exists in dw_pixel_canary_job.py,
src/labels/dw_pixel_canary.py, src/utils/dw_canary_control.py and new unit tests.
Pinned rasterio1.5.0/shapely2.1.2 installed on Modal; explicit8references and
legacy fixtures checked. Source-copy layer took139.68s; completed, not failure.

LATEST: prepared paired-pixel canary scope, not executed. New pure diagnostic
src/labels/dw_pixel_diagnosis.py +16synthetic tests passed0.22s on Modal3.12.10,
outbound0, app ap-LUQhjmLntE8pg8j42vueek / call fc-01M9JZEYNAE4YAYY2JFSKGK9P6.
Fresh receipt paired-dw-diagnosis-tests-attempt-1.json; runner paths occupied.
No B2/pixels/weights/fits/Git. Exact proposed one-case/three-epoch canary is at
top of diagnosis spec:1boundaryHEAD/GET32768bytes,6metadata values,3thumbnail
creates/3NPY GETs<=98304pixelbytes;2CPU4GiB900s,<=1MiB local create-only output.
Needs exact execution scope approval and live graph/transport/rasterization
tests before access; no live executor implemented. Use download route, not
unverified computePixels permission; no IAM edits. Preserve full+selected
acquisition grouping and report modal ties (officialmode returns minimum on
ties), paired support and stable three-epoch denominators. Synthetic statistic
tests are NOT pixel acceptance. No cause/improvement/80%claim. All earlier
manifest results below remain valid; no rereads of consumed three-object scope.

CURRENT: historical manifest review COMPLETE, full D2/project NOT complete.
User requested completion after prior test failure: corrected explicit fixture
packaging/dependency checks; fresh test2 passed113 in1.68s, outbound0, Python3.12.10.
Test app ap-QUJxxeb1ElJiPvRfYFOe3p / call fc-01M9JYZC25870XQTYTRDTZNFDA,
image im-nMzVCat5cluwVPGct5XqQd; same tested image used live.
Test receipt historical-manifest-execution-tests-attempt-2.json SHA
419ba46c2f7a9ae09f913f364d108bb9ce7cccfb4de63fc0e9346f3c45bc1f6a.
Live app ap-hTLfhvw0oWwXHHVgwoOVvd / call fc-01M9JZ1PM36796E8832X0V8HWW:
3HEAD/3GET,11844verifiedbytes,zeroerrors/denials,2.297604199s worker. All
schema/grid/boundary/output bindings passed; source lists equal current catalog
for2020/22/24: assets33/32/31, acquisitiongroups33/32/29. Exact payloads retained
base64 inside create-only historical-dw-manifest-review-attempt-1/receipt.json,
SHA3f2e1ed9d13f3e75e8d509e87c3ee576fffaafe9878d31a52068dd0ba4d18bc3.
Final-log warning followed saved success/CLI0; no retry/no active jobs.
Three-manifest scope now CONSUMED; all runner test/live paths occupied.
Do not rerun as-is or redownload saved manifests. Earlier failure and all prior
evidence unchanged. No pixels/weights/fits/B2writes/labelchanges/Gitpublication.
Per-asset historical algorithm versions are not in the manifest: source-list
equality is NOT pixel equality or an explanation of2022dip. Next scientific
work: same-vintage matched-date versus full-season label sensitivity with joint
valid-support design; separate bounded pixel scope, not authorized by this
consumed three-manifest read. See diagnosis spec completion gates. Phase8paused;
no accuracy gain or80%/project-complete claim. Older status notes are historical.

LATEST: execution test harness FAILED; STOPPED before B2,11December2026.
User approved proposed three-manifest read scope. Implemented
dw_historical_manifest_job.py and src/labels/dw_manifest_reader.py with tests.
Execution test1 app ap-btQ8wbNuElqWRD0oSy1ffY, call
fc-01M9JT0PR34JF6YH66MSKVJX8F, image im-1MJdsiO9kKFRrNX3iIWrcU:
78passed,31failed,4errors in2.30s; zero outbound/B2/model fits. Failure cause:
wrapper chose older D0 base to get pinned boto3, but it lacks ee and the
/opt/vizag-lineage and /opt/vizag-d2-inventory fixtures needed by included
regression modules. Preconditions/reference hashes passed; no live review
submitted (Test-Path live-job.json=False). CLI exit1; no active jobs.
Failed receipt historical-manifest-execution-tests-attempt-1.json SHA
c97d8938990485c262fcc51fd0fa434399c277f4cdd12f616cf2ca77bec9b290.
No automatic retry or scientific gate bypass. Runner remains at occupied
test1 paths: DO NOT rerun as-is. Earlier87-test pass is a distinct wrapper/image,
not authority to run this changed live executor. Correct the wrapper dependency
and explicit fixture packaging, retain all regressions, then fresh test2 paths
and same-tested-image gate before consuming the approved3HEAD/3GET scope.
No B2 payloads, pixels, weights, label changes, fits or Git publication.
No claim of80%completion. Older prepared/unapproved notes below are historical;
the three-manifest scope now approved but unexecuted.

LATEST 11 December 2026: historical manifest validator implemented and tested
offline on Modal3.12.10. 87 tests passed in1.72s (new synthetic manifest faults
plus source-lineage/inventory regressions), zero outbound. App
ap-xka44LQwXDxpMQrPaHDfVJ / call fc-01M9JRE3ECZ9B1ZTQX6AZGHE89,
image im-Hr46lZdj83llrTkYVBUt1y. Receipt historical-manifest-tests-attempt-1.json
SHA522ccc5db96fa03cb4985dace64a1dbd2186bcecc2468421374b643bcbb61247.
New src/labels/dw_historical_manifest.py, corresponding test and offline-only
dw_historical_manifest_tests_job.py. No B2/live executor implemented; no secrets,
pixels, weights, fits, Git mutation or old-output replacement. CLI exited0;
no active jobs. Test/job/reservation paths occupied: do not rerun as-is.
User requested progress to80%; no claim of reaching80%. Historical manifest
payloads and D2/D3/image/evaluation gates remain open. Distinct11844-byte
B2scope still needs explicit approval under standing execution restrictions.
Next: bind three exact-version manifests to pinned plan/grid/boundary/output
references, implement bounded3HEAD/3GET no-retry transport and Modal tests;
live only after corresponding approval. Source-list disagreement is a result,
not permission to replace historical labels. Per-asset algorithm versions are
absent in the production manifest schema; do not claim pixel equivalence.

CURRENT: source-catalog acquisition identity COMPLETE for24/24 selected scenes
(8 each2020/22/24); fullD2/project NOT complete. Live source attempt2 app
ap-wmsMLzwvO94qZn3B8xcz6p / call fc-01M9JMPPR7GDVSESFZVKE92H5F completed
23fresh exact lookups+1pinned response,29.209437142s. Cumulative source reads24,
DW values111,total135. Test4:122passed4.08s,zero outbound, app
ap-eQjkwBB4GcAHQvT2iPJ77b / call fc-01M9JMMR9AGGPH9E9QGZ2GNJF7.
Receipt source-lineage-attempt-2/receipt.json SHA
cfabc0952bc4f8ab13c773ffb1be112fb759a441251d9423f7504ddc229f1ea4.
Nine recorded source/DW clock differences; causeunknown, no tolerance fitting.
Source acquisition invariants verified; rawpixel/historicalversion/2022cause/
training gates remain false. No active jobs; final-log collection warning was
after saved successful receipt/CLI0. Do NOT rerun occupied output paths.
Next exact proposal: three B2 historical manifests,11844bytes,3HEAD+3GET,version/
hash pinned in diagnosis spec; prepared NOT approved/executed. No B2/pixels/
weights/fits/Git. Baseline/exposed benchmark preserved. Older notes below are
historical and their source-lineage approval statements are superseded.

CURRENT: monthly catalog attempt2 COMPLETE, not full D2/project. 56 tests passed
before live execution. App ap-0cEWLYFvamjiIRfVXVkq4U / call
fc-01M9J4RDQPWTMNH6YJ97817AR5,9values,269.526535941s. Assets2020/22/24=33/32/31;
acquisition groups33/32/29; selected token candidates8/8 per epoch,24/24 total.
Receipt SHA daec09b19bcde38fd00656bb5faafc9fb753446a564f4f22998846c15b8112f9.
Offline evidence review app ap-eNmArY6A4XI1bxYGNDJnBf / call
fc-01M9J577S9Z8SQA9TNW31GN10G:10passed0.19s,zero outbound. Reproduced every
old query response; all12 previous negatives have token candidates excluded by
the old time predicate. Review SHA cff1593d67e5291e90075725167602e59a54fb480034eb1f8e0a7c0735e1b8c5.
Canonical/matching/pixel/historical-provenance gates remain CLOSED;2022dipcause
unresolved. New L1C collection/property scope specified but NOT executed/approved.
Cumulative live D2values111. No B2/pixels/weights/fits/Git. Output paths occupied;
do not rerun/overwrite. Broader affected-label offline regression COMPLETE:
89 passed in 2.42s, zero outbound, app ap-GJmzAnNswUruGobe2lRfVI / call
fc-01M9J5AZR5Z47HR5T0M2ZY0KS1. Receipt d2-label-regression-attempt-1.json,
SHA7191b276f28e82e75ca140c4ea8a665fb6a8e97c09fa7bd3573f8f85e552a544.
Six affected modules, NOT a full-repository regression claim. No active jobs.

LATEST MONTHLY FINDING: 50 offline Modal tests passed (3.12s); monthly live1
app ap-CQsgrHYjCoyieLRNwO0x79 / call fc-01M9J452F1M27MX0XNH9YSGN32
made 2 value calls, Jan/Feb2020 HTTP200; January validated, February stopped:
asset 20200217T044849_20200217T045733_T44QQE, system:time_start 1581915831154,
offset 902.154 seconds exceeds assumed 900. Algorithm3.5/QA1. Exact diagnostic
retained; receipt SHA c99303b111257fdb23d3cba8fb41f427d0261e822a1b1ad5fc778f6cad357e9b.
Worker51.756838204s. This asset is excluded by our selected-query time filter;
canonical match/uniqueness not proven. Do not arbitrarily increase tolerance.
Next: source-supported canonical identity/time-semantics specification and
Modal regression tests, then separately scoped revised queries. No furtherlive
attempt after error. Cumulative values102. Tests/monthlylive1 paths occupied;
runner refuses overwrite. Baseline preserved; no B2/pixels/weights/fits/Git.

LATEST: diagnostics implemented, 39 offline tests passed (Modal app
ap-h0p6AYJKnIxYVFSqCJl6UH, call fc-01M9J38W2TFPRZ6ACPTPY1X51M).
Live diagnostic attempt 5 app ap-R0fthWn9DqBGuz78WD6fl3 / call
fc-01M9J3ADRAP4VVQCYH3GVVK79P stopped: 24 selected HTTP200, first 2020
inventory ReadTimeout at 120s, no status, 25 values, 137.179710288s worker.
Receipt SHA 88091ce8febc95c283c06a9630f61de63151f00072d5ccb144838229f3c554a7.
No rejected row reached validation in this run. Cumulative values 100.
Runner points at occupied test7/live5; no rerun/overwrite or automatic retry.
Next design: bounded monthly metadata partitions and pinned selected evidence
reuse, not another identical whole-season request. See diagnosis spec for gates.
No B2/pixels/weights/fits/Git; baseline preserved; project and D2 incomplete.

LATEST live attempt 4: 120-second read timeout got HTTP 200 for all 24 selected
queries plus 2020 inventory (3,486 bytes). Stopped with ValueError: D2 asset
outside epoch/window/time sanity gate, 25 value attempts, 88.917448185s worker.
App ap-zCTXnBkQSLwUTu8ctcjOFD / call fc-01M9J2EJ5DF9C4JWDMB1XEFF0W.
Receipt SHA256 4b160b5a0b8b82ea6c243936b2769b50446687ea8480c81fb67a0bd4745f17d9.
Raw rejected inventory was not retained: exact row/clause unknown. Do not guess
or loosen gates. Need bounded rejected-row/clause diagnostics, Modal tests,
and timestamp semantics review before a new scoped request. No automatic retry.
Attempt 4 output paths are now occupied; do not rerun/overwrite. Cumulative
value attempts 75; no pixels/B2/weights/fits/Git. D2/project remain incomplete.

Timeout update, 11 Dec 2026: user approved increasing the D2 read timeout.
Metadata value requests now use connect/read (15, 120) seconds; OAuth/discovery/
algorithms retain (15, 45). Worker timeout remains 600 seconds, retries zero,
response caps unchanged. Request logs record both timeout settings. Modal-only
offline test attempt 6: 34 passed in 1.95s, zero outbound attempts; app
ap-TFqPCirgdC6DgcnUgh55Ym, call fc-01M9J26SVA14HWWRV81GZMNZRQ.
Receipt: results/scientific_design_review/clay-design-1.0.0/d2-metadata-tests-attempt-6.json.
No live attempt 4 submitted in this timeout-change turn. Runner now reserves
fresh attempt 4 paths; previous outputs untouched. Longer timeout is tested as
transport configuration, NOT proven to resolve the live seasonal inventory.

**CURRENT - D2 partial evidence reviewed; seasonal gate BLOCKED, 11 Dec2026.**
User requested autonomous completion/no routine questions. Do not claim project
complete. No pixels/B2/weights/fits/Git operations occurred in this continuation.
Preserve baseline/exposed benchmark; Phase8 remains paused.

Verified explicitcomparison fix: test2 app ap-kVI8NJgWJvXiKTPeB5w4L6/call
fc-01M9J0DG97Q4T18BC41ENTGBMK,29passed1.76s. Live1 app
ap-9jOkaXc13cpaAj9vrmCxZJ/callfc-01M9J0EXBB15N02Q45VY850N7T failed403
atdiscovery aftersuccessfulOAuth;0valuequeries. ReceiptSHA
685bae791849ba2b8619588b95072122c5ea5cc64d69bcb87bd9a88e8e419cdd.
Official SDK suppresses quota-project header for discovery; corrected ours
without changingIAM/scopes. AddedboundedredactedHTTPerrorcapture.
Test3 app ap-vNWFU044k38Sg8ILTkcf2B/callfc-01M9J0KDKSS4NT2QVC5H7TM2QW:
30passed1.58s. Live2 app ap-738Js6grCGgDEpTvmhLEM7/call
fc-01M9J0MYFN12CTYH51SCVADR8G,discovery+algorithms200;24selectedqueries200,
first2020seasonalquery timedout(read45s),25valueattempts,51.904sworker.
ReceiptSHA277f182f4e1ab3481d13fa8db95174a2b24cc75787006f6d7ce20d27e95c000c.
Originalfailurehandlerdiscardedpartialrows,retainedhashesonly; do not guessdata.

Fixed bounded partial-evidence journal in failure receipt (not stagecompletion;
not durable against hard container death). Added queryIDs and malformedresponse
failure latch. Test4 app ap-rzqCkcW7nkeePrfq1gQeH5/call
fc-01M9J0Z4FFV6ERCGGGP7D9D6BA,32passed1.73s. Replaced image-list mapping
with documented native Collection.reduceColumns/Reducer.toList(4,2): index/time
required,versionfieldsoptional,no rowdropdueoptionalnulls; sametile/date/limits.
No AOIfilter added: originalproduction seasonalquery was tile/date, and per
acquisition builtmedian/labelmode thenequalweight, NOT arbitraryfirst/mosaic.
Test5 app ap-JkC0tT0gWXTGfzvbDe812T/callfc-01M9J169ZBQZN6QDR59D6TGBE0:
33passed1.82s;imageim-Qm95to60R1RVvdHPY8WWJd. Test5receiptSHA
954406f9e0ae336bdb7740ef29c82b8a143befa34064b7e028deed131ada28c0.

One explicitrecoverylive3 app ap-XThQUYivK2w4CmKu6QoJYr/call
fc-01M9J17TH2SX5RHC6XA1QR3KVW:25valueattempts,24selected200,first2020
seasonalqueryReadTimeoutagain;52.600sworker. No furtherliveattemptsafterthis.
Metadata-only cumulativevalueattempts0+25+25=50,not27total. OAuth3/discovery3/
algorithms2 separatelylogged;nohiddenSDKretries. Allattemptjobs/reservations/
receipts retained. Live3receipt includes24partialqueries, crossinventoryFALSE,
SHA c55b6661ba9e76c4ec694007ced0f8828b9c2351555e629d4027772f10475e48.
Runnercurrently points at COMPLETED test5/live3 targets:refuse rerun/overwrite.
No inventory2022or2024 attempted, no seasonalinventorycompleted.

Offline savedreview app ap-O2rtGm8v2HKHzJh6jXr9OM/call
fc-01M9J1EWRJKNT8AFBJE11SW1R6,10tests passed0.12s,zerooutbound;
dw_d2_saved_review_job.py/src/labels/dw_saved_metadata.py verified24retained
queryidentities/rowmetadata/logaccounting againstpinnedpreflight+caseplan.
Saved d2-saved-metadata-review-attempt-1.json,11408bytes,SHA
ae11b5caa84299cca050f5f2d1f49395542f4b882914e77407ae8549246d27fb.
Per2020/22/24:unique3/5/4;noexactquerymatch5/3/4;ambiguous0/0/0.
All12matchedcurrentrecords haveDWalgorithm3.5/QA1. MissingqueryresultdoesNOT
prove sourceimageabsent. No seasonal/crossinventory or historicalrasterversion
verification. No2022cause,labelaccuracy ormodelgainestablished.

NEXT scientific gate:resolveL2A-selectedproduct -> canonicalL1C/DWidentity and
actualDWavailability, plus boundedseasonalinventoryresponse. OfficialDWcatalog
says sourceL1Cnamesandcloudpercentage<=35;these are hypotheses fornomatch,
NOT provenexplanationsforanyof12cases. Do not relaxprefix/timestamps, swapdates,
inventlabels,addspatialfilterthatchangesinventory,delete reversals,ortrainpast
these unresolvedgates. ExistingMDspec has full evidence/remaining requirements.

**LATEST - D2 offline guard failed; correction implemented, UNVERIFIED.**
User requested doing proposed work correctly; treated as approval ONLY of
the previously presented27-value-evaluation metadata scope. New files:
configs/dw_d2_metadata.yaml, dw_d2_metadata_job.py, src/labels/dw_metadata.py,
src/utils/dw_metadata_control.py, tests/unit/test_dw_metadata.py. No pixels/
B2/weights/fits/exports. Own non-retrying requests transport, bounded/cached
SDK schema+algorithm GETs, one-shot JWT OAuth;27 exact planned ASTs only.
Official SDK pinned1.7.56/requests2.32.5; full dependency snapshot in receipt.
Missing/ambiguous matches explicit; never arbitrarily pick reprocessing assets.
Optional SDK STAC warning-catalog urllib fetch disabled/logged; no source
classification/confidence invented. All runtime/tests remain Modal3.12 only.

Attempt1 offline app ap-re68zOOjp3ZGvh2xfPqpM7, call
fc-01M9HYZE1M4D27W9Y5N4WQERWG/image im-9qrtYR6F81gRbTYnuXEcqP:
27passed/2failed1.75s,outbound0. SDK Filter.gte emitsFilter.not wrappinglt,
which ASTguardrefused. Twofailures samecause, noEE/B2/pixels/fits. Saved
d2-metadata-tests-attempt-1.json/job/reservation;SHA
e18a99f0fe02646379513cd26da6c0e63c3e36de344f19bb6f0c8c264214258f.
STOPPED/reported; no auto-rerun or live job. Inspected official Filter source,
changed query to explicitFilter.greaterThanOrEquals (same semantics); guard
unchanged, test requires absenceFilter.not/presenceexplicitcomparison.
Runner now uses fresh testattempt2 paths, liveattempt1 unused. Correction
NOT YET TESTED; next run testattempt2 only, and live ONLY after current-hash
passing testreceipt/sameimage. No retry/delete/overwrite of original attempt1.
D0/D1 remain complete; D2metadata not complete and no2022cause/accuracyclaim.
Prior D2 proposal/no-implementation notes below are historical.

**CURRENT - D0 COMPLETE, D1 COMPLETE; no fitting approval, 11 December 2026.**
Next D2 METADATA-ONLY scope is now proposed at top of diagnosis spec:
27boundedEEvalueattempts (24selected candidate lists+3seasonal inventories),
up to603metadataentries includingoverflow sentinels; no pixels/B2/weights/fits.
2CPU4GiB600s/retries0; freshd2-metadata-attempt-1/<=2MiB,receipt<=1MiB.
Authentication/init/schema requests separately logged; requires pinned EE
client, synthetic Modal guard tests and fresh approval BEFORE any EE access.
No executor or tests for D2 implemented; do not infer approval from user asking
to complete project. Original seasonal provenance and missing/duplicate policy
remain gates; do not blindly use hardcoded32-scene exact-match helper.
Fixed null-boolean validation order in sentinel_evidence_audit.validate_frames:
require_bool now precedes validate_transition_labels. No rules/labels changed.
Added30 strict tests covering10 flags x3 invalid values before arithmetic.
New Modal offline attempt2:90 passed/3.50s/no warnings printed/outbound0.
App ap-YQc01Q8Io1DtFE1sRul3AM, call fc-01M9HWR0AFTEA2841R5KNEQJF5.
Preserved failed attempt1 receipt/job/reservation/failure observation. No retry
of existing attempts. Test2 receiptSHA
1a701d6c62a3121cb1123235847c55b8ab826efab088a3e783ef646a513d30a9.

Executed approved D0 ONCE on same image im-3yiyE3hVO8Y06Z4HeQMNSl:
app ap-LOKSh3458peT0kRy0EoKji/call fc-01M9HWSFC19R8MP7857NE81NGK.
Status d0_complete_scientific_gates_open;8.956152363s worker;4HEAD/4GET,
1125075 reserved+verified bytes,errors0/denials0,no listings/retry/B2writes/
imagery/weights/fits/label edits/Git.6371cells/25484epoch/19113transition/
12742trajectoryrows. Previous means/cohort/label/reversal checks reproduced.
Artifacts saved create-only label-diagnosis-d0-attempt-1/,2932214bytes total;
post-save fiveartifact sizes/hashes verified. Receipt17331bytesSHA
9fd369a05e1b7bb638517a18938ead9a15a5e318030b76e20886adce7ad8d623.
RunnerSHA f652323ed83c962c097300916020cd4000b636e4ef7cefb12838e7c93746a342.
Do not rerun completed test2/live1 or reuse their jobs/reservations.

Common LEGACY4425cells positives822/139/732 (18.58/3.14/16.54%); drops53/334/44.
Allsupported6368perperiod;3unsupported retained. Legacyeligible4558/4495/4504;
not corrected forecast-issued counts. Allsupported2020-22drops355,338 with
start mincount>=8; not a causal/cloud/physical-validity finding. Trajectories
rise/drop258 (2018/20/22),drop/rebound167 (2020/22/24). Counts matchprioraudit,
not new independent evidence. Source-label changes never inferred or applied.
Start-time issuanceNULL: membership inputs not in approvedscope; no invented
population. D0 structural+D1savednumericaldone; D2/D3/scientificgatesOPEN.

NEXT: bounded D2 metadata/exact-asset matching proposal using same24selected
scene acquisitions/12cases, before any DW pixel acquisition. Aggregates cannot
recover dailyclasses/topclassconfidence. No new EE/B2/weights/fits authorized.
AOImask/realembeddingacceptance, independentreferences/pretrainingoverlap and
new confirmatory evaluation remain unresolved. Phase8paused,baseline/exposed
benchmarkpreserved. Keep Modal3.12only. See diagnosis spec currenttop forlimits.
Older failed/pending sections below are history, not reasons to repeat work.

**Current - D0 approved, offline gate FAILED; no live submission, 11 Dec 2026.**
Exact 1125075-byte/four-version scope approved by user. Config approval now
recorded; no other acquisition/training approval. New label_diagnosis_d0_job.py,
src/labels/diagnosis_d0.py, src/utils/label_diagnosis_control.py and tests.
Reuses existing validate_frames with lazy descriptive imports, exact SDK pins,
no version listing/retry/latest fallback, create-only outputs and source gates.
App ap-PNNSdvf3EZ2X5q5IUjtXgX, call fc-01M9HVV26PS4Z59QHBRS0H4M7R:
59 passed/1 failed, 4.09s, Python3.12.10, zero outbound/B2/fits. Null eligibility
test found boolean validation happens AFTER transition arithmetic (~None).
Stopped before live B2 submission. Required correction NOT YET APPLIED:
move require_bool transition checks before validate_transition_labels;
do not simply accept TypeError in the test. Do not auto-rerun attempt1.
Preserve label-diagnosis-d0-tests-attempt-1.json/job/reservation. ReceiptSHA
0cf2baf291aa29383a3b0f7729084d9032b7e31940fcaff2f0836a511e96fdb6.
Image im-SBps5dppowhKIPVuCjGShQ; runnerSHA
648073ab2f81b923492ca0b145e16bed944159e3ceb9e62b773bcc27948555af.
New offline passing attempt required before live; update create-only runner
test attempt paths, never delete/reuse old ones. Live attempt1 remains unused.
No source labels, baseline or exposed benchmark changed. Phase8 remains paused.
See bugs_and_fixes.md and diagnosis spec top; older approval-pending notes below
are historical. All scientific compute/tests remain Modal-only.

**Latest — D1 saved observation diagnosis COMPLETE; D0 proposed,11Dec2026.**
User requested nextstep after Astra alignment review. Reprioritized label track,
no more encoder/decoder runs. Added src/labels/observation_diagnosis.py and
scientific_diagnosis.py plus tests, label_diagnosis_job.py (offline only).
Modal ap-19nHxQVvTCjEp41B4Ldj5E/callfc-01M9HT8NNBVRS5R20JT3F3BB1Y:
32targeted tests passed1.09s; D1 real saved288stats/48source identities/36panel
refs validated,zerooutbound/B2/weights/fits/label changes. No panels reopened
or rerendered. D1receipt44763bytes label-observation-diagnosis-attempt-1.json
SHAff231e2e839070d492f41290e398968c5da3576a8ce00a42cdc2ebd4b90f5da7;
job/reservation preserved, do not rerun. Per-epoch sampledenominator240000:
source_missing2020/22/24=0/20000/40000;sourcefinite maskrejected12024/2435/2152;
maskvalid227976/217565/197848. These are pixel-dates in12selectedcases,not
citywide accuracy,not cloud-only errors,not causal2022/DW-label proof.
New D0 pure helper synthetic tested BF/support/2km strata,nullable reversal
trajectories,inputpreservation,countbounds; no real fulltablejoin. Start-time
issuance not inferred fromlegacyflag; remainnull/unresolved. D2/D3 open.
Next proposal in configs/label_diagnosis_d0.yaml executionfalse:4exactversions
incompleted audit,1125075bytes/4HEAD/4GET,no listings/retries/writes/fits or
images/weights. Need fresh approval andtested exact IO/output wrapper before
live D0. 2CPU4GiB600s,expected2-5min,compute~$.0042-.0105 pluscharges;
create-only label-diagnosis-d0-attempt-1/ outputs<=16MiB,receipt<=2MiB.
Exact keys/hashes/versions and gates at top of diagnosis spec. Prior aggregate
audit reused,not rerun. Do not stage/commit/push/delete or claim full D0/accuracy.

**Latest — C2a decoder COMPLETE, 11 December 2026 IST. Do not rerun.**
Recovered coherently: isolated unchanged four-case diagnosis on Modal
ap-ESpBjUwbt1X58jXCKOyFVr/callfc-01M9GK98XV2NHVQPE8JD56GNXK found only
unknown_block denial aborts(-6); normal/unknownSCL/wrongbands exit0. Pinned
Rasterio1.5.0 native read callback lacks exception handling there. Added native
EOF+sticky-failure boundary, not fabricated pixels; after every native open/read
Python failure check prevents success. Strict byte/block denials kept, no
dependency upgrade. Tests/live now in child processes; fsync pre-request
reservations, no restart, crash/timeout parent receipt with conservative bounds.
169 targeted tests passed3.46s,0outbound,9 upstream fixture deprecation warnings.
Test ap-y73U6fZi1rVRFrpyiVGcpw/callfc-01M9GKJCTYB8130BNQY0R755XJ.
Executed already-approved first-pair probe ONCE: app ap-u4hm0ZNi2mkcn89kSQb3Ja,
callfc-01M9GKM9VTC61D46YPZT2Y59BR, same test/live imageim-PPxOx18JnDa3FTmQX9FuLu.
Statusc2a_decoder_probe_passed_mask_and_embedding_gates_pending.24windows/12cases,
93,955,576bytes,359GET,2HEAD;75.6405s decoder time,childexit0/no timeout/unknown
read/transportfail; accounting final. No weights/embeddings/fits/B2writes or
localpixels. Immutable196546byte real-image-decoder-attempt-1/receipt.json SHA
1220d755e56e263e1868722697448669467092ff2fe1775c7ac4c720630fc0d1.
Saved diagnosis/test2/verification/completion receipts and all jobs/reservations;
original failure evidence preserved. Final log-collection timeout AFTER saved
receipt; appcompleted/CLIexit0. Do not retry populated attempts/test2/live1.
Next bind AOI boundary/mask source and exact scope before mask/normalization/
date-support and real D0/D1 diagnosis. No full288image batch/weight download/
embedding/relabelling/training approval inferred. C1/P1/C2a engineering done;
scientific label/coverage/evaluation unresolved,Phase8paused,baseline/exposed
benchmark intact. No stage/commit/push/delete. Current proposal top has evidence.

**Latest — C2a SYNTHETIC NATIVE ABORT; live probe not submitted, 10 December 2026.**
User approved exact93,955,576byte/359GET/2HEAD decoder-only scope. Implemented
clay_decoder_job.py, src/datasets/clay_decoder_probe.py and synthetic tests;
first Modal test app ap-Ft7RsaKPabf0tXo3hrhAlb / call
fc-01M9GJ7NA0GEQ32V5WEPRSAAGX / image im-QpnIQPj3nyAYzZEWRYtUgS.
Rasterio1.5.0 over pinned P1 SDK base, NumPy2.2.6. Worker SIGABRT exit134
at rasterio.open inside execute_decoder during parametrized schema/scope-
failure test. Exact parameter/native cause unknown; no completed pytest count
or normal test receipt returned. No live B2 call, payloads, weights or fits.
Stopped/reported immediately; no fix/retry after error. Exact app stopped with
modal app stop --yes -e main (exit0); no containers running. Initial stop lacked
confirmation and changed nothing. Preserve job/reservation and separate
real-image-decoder-tests-attempt-1-failure-observation.json. Do not resubmit
reserved test attempt1 or bypass current-hash passing tests. Live directory
real-image-decoder-attempt-1 does not exist. No source output overwritten.
Next diagnose native custom-opener failure, consider subprocess isolation/
parent-side abort evidence. No guessed upgrades/allowlist expansion or live
probe until safe synthetic fault handling passes under a NEW tested attempt.
C1/P1 remain complete; no prediction accuracy claim, no staging/commit/push.

**Latest - live P1 COMPLETE + saved-metadata range review, 10 December2026.**
User requested all immediately after exact P1 scope; treated as approval of P1
only,not blanket weights/data/training. Added clay_preflight_job.py plus pure
control output/client helpers. Before real run,136 targeted tests passed1.14s
onModal ap-I04uDQmqwsuQn59HvflrME,callfc-01M9GGSF7WZZW93ZAWSA2P9Q8H.
Found published bounds floating roundoff in read-only inspection; changed exact
comparison to abs1e-6m/rtol0, retaining integergrid authoritative. Tested both
roundoff acceptance and0.1mm/nonfinite rejection. New plannerSHA
63fc5edaa1227955cc964678138a7cc7c331ea89d7f8145aa3fdc49d35c1b9f1.
Live ap-IbzLHWE7Wzngpf6qnBTtge/callfc-01M9GGVHV6JXVQ8KHW7R3DHWQ8:
p1_metadata_complete_primary_ranges_only,24.4144worker seconds;
196608bytes/48GET/48HEAD,all48 pinned sources passed;no pixels/weights/fits/
B2writes. Exact create-only outputs real-image-preflight-attempt-1 (3files)
saved plus job/reservation; do not rerun. Source/receipt/range hashes and
test/live image identities in current docs/clay-real-image-pilot-proposal.md.
Saved-metadata review ap-K21la87IwdtSfMgOy5f1S5/callfc-01M9GH1ZKGDVC5EYW2VMNYQ4VH:
8 tests passed0.08s,zerooutbound; comparednewwindows witholdsameversiontransform.
Range-review receipt135645bytes SHAa26ea27934aa4ee27e4f14b85a22ae3a466ac7035cf621f0f4c305a275221183.
Full candidate envelope2034136392bytes/7768GET for288physicalpatches/576windows;
NOT downloaded/approved,not complete decoderbudget. First20200108reflectance/SCL
pair12cases candidate93955576bytes/359GET/2HEAD. Next implement/test synthetic
exact-range decoder wrapper; obtain separate C2a approval for this93.96MB
decoder-onlyprobe,2CPU4GiB600s,no retries/weights/GPU/fits/B2writes,<=2MiB
create-only real-image-decoder-attempt-1 outputs,no localpixels. Unknownblocks
muststop. C2a cannot establish finalmask/embedding quality. Fullpilot also
needs pinned AOImask/boundary sourceandbytes; sourceextent not AOI. D0/D1 exact
table scopes, weights, references and evaluation remain open. C1 complete;
Phase8paused;baselineandexposedbenchmark unchanged. No stage/commit/push/delete.

**Latest - P0/P1 synthetic safety checks PASSED, 10 December 2026.**
Corrected expected row109 (production geometry unchanged). Attempt3 passed97
on ap-WKEnACtp9KvqEn1VQPEAWY. Added stdlib clay_metadata_reader.py: bounded
HEAD/range transport, explicit no-retry client requirement, parser adapted
from old preflight, fixed raw-reference hash pins, exact48-source/12-case
orchestration and API guard; no real-input runner exposed. Attempt4 passed122;
final attempt5 app ap-AfDhJ6AN3Dl1qsnfHhWiPF/call fc-01M9GFR34DXWDEM2NWQCVHK7YV:
125 targeted tests passed0.41s, worker0.860s,Python3.12.10,outbound0. Full
synthetic TIFF integration plus48-source success/injected3rdHEAD stop tested.
Immutable range-planner-synthetic-attempt-5.json SHA
9b54d426386ca628bf1012c9836dba036815d6db89fcb4f0d730add5ed788989.
Do not rerun populated attempts1-5. PlannerSHA49749a8810fbb4e1418d7d338a48e1fabe865c85a6a325247133cf0dd5b3b824;
readerSHA4384f5e4390badfe6083556a7a5c09214ec4ca51e0a84958daca67947447f698.
P1 live wrapper still needs approval binding/no-retry client/split bounded
create-only outputs and wrapper tests before first live call. User asked
whole-project completion but specific data/weight/training gates remain;
present exact P1 scope for approval, do not infer blanket authorization.
See current docs/clay-real-image-pilot-proposal.md. P1 proposed48 exact pinned
sources,16MiB/4096GET/48HEAD,2CPU4GiB600s,retries0; no decode/GPU/weights/fits,
local real-image-preflight-attempt-1 outputs only,no B2 output. Pricing checked
officialModal10Dec:compute~$0.0042-.0105/2-5min,~$.0211/timeout pluscharges.
No B2/data/weights/fits or staging/commit/push occurred. C1 complete, scientific
label/evaluation gates open. Tests targeted, not a new full regression run.

**Latest - P0 synthetic attempt2 STOPPED, 10 December 2026.**
User approved correcting fixture/testing. Corrected tag33922 to six values;
production planner unchanged (SHA49749a8810fbb4e1418d7d338a48e1fabe865c85a6a325247133cf0dd5b3b824).
Negative tests now assert specific rejection messages; five added cases cover
malformed/nonfinite georeferencing, ambiguous CRS and shared SCL tile dedup.
Modal ap-2cBJoRnJZs1uZMAY2I3OE6 / fc-01M9GFC83ZA5KF8BE797S86TZK:
96 passed,1 failed,0.32s pytest. The one remaining test expects row159; actual
109 is correct: (2000000-1998250-660)/10=109. Other geometry/boundary/sparse
and rejection tests passed. No source schema relaxation is needed.
Saved new range-planner-synthetic-attempt-2.json and job/reservation, retaining
attempt1. Zero outbound/B2/weights/project data/fits. Stopped and reported;
no auto-retry or subsequent fix. Next continuation correct expected row109,
review remaining expected indices independently, then use NEW attempt3.
P0 not passed; no P1 execution approval or real-data/weight operations.

**Latest - P0 synthetic attempt1 STOPPED, 10 December 2026.**
Implemented pure src/datasets/clay_range_plan.py, tests/unit/test_clay_range_plan.py
and synthetic-only clay_range_plan_job.py. Modal app ap-3GtxnL681HzBB5jXbRD8Lk,
call fc-01M9GF316YARGRPDT221606EAN: 88 passed,4 failed,0.39s pytest;
worker0.768s. No outbound attempts/B2/weights/project data/fits. Receipt and
job/reservation preserved as range-planner-synthetic-attempt-1*.json under
clay-design-1.0.0. Do not rerun populated attempt1.
Cause: NEW test fixture TIFF tag33922 has five entries rather than required
six; valid-path tests fail strict georeferencing check before geometry. Correct
fixture to [0,0,0,700000,2000000,0], retaining six-value gate. No fix or retry
made after failure; stopped/reported per user rule. Negative tests passing
does not establish intended rejection path while fixture is malformed: review
them again with corrected fixture. P0 is NOT complete or ready for real data.
No production schema relaxation or P1 approval. Next authorized continuation:
correct fixture, test with new create-only attempt2, inspect result before any
P1 metadata scope. Existing C1 success/baseline/evidence unchanged. No Git writes.

**Latest - real-image planning specification prepared, 10 December 2026.**
Read docs/clay-real-image-pilot-proposal.md. C1 remains complete; do not rerun.
New staged P0 synthetic planner / P1 metadata-only / C2 image inference and
independent D0/D1 scopes are explicit. Existing48 source identities available,
but old74px ranges cannot authorize new132px reads. Proposed P1 caps16MiB,
4096 range requests/48 HEADs, no pixels decoded/weights/GPU/B2 writes/fits;
NOT approved or executed. Need P0 implementation and Modal synthetic tests,
then present final P1 scope for approval. Exact C2 ranges/budget still unknown.
No scientific computation/tests/network/B2 or model downloads this increment;
only saved-record inspection and documentation. One read-only wrong module-path
lookup failed, reported immediately, resolved via rg to src/datasets; no mutation.
Preserve baseline/outputs and frozen design flags. No stage/commit/push.

**Latest - C1 COMPLETED,10December2026; do not resubmit attempt4.**
App ap-bTz1beETVoP10pXKD3Kthl,call fc-01M9GCHX54FCC6QQ1GC2N62TDB,
status c1_checkpoint_synthetic_compatibility_passed. Full5,158,764,629bytes/SHA
matched; safe CPU load, exact410 ignored state, strict265-key Encoder load
passed. Six L4 synthetic forwards/eight sample evaluations passed. Repeats0;
single/batch max abs2.0265579223632812e-6(atol/rtol1e-5); zero/ramp2.152946949.
Finite float32[N,257,1024],ordered256 tokens/no masks/no gradients validated.
No B2/project data/fits/model-library requests/retry/Git writes. Worker84.566s,
startup/build additional. Immutable21,352byte attempt4 receipt SHA
d4ed0d2abcc8c0025187c506626f1368c4b787d6451fb9d5b0a1fec42a5effdc.
Saved checkpoint-compatibility-completion.json; preserve all receipts/jobs/
reservations and failed attempts. Last tests731 regression/64 isolated(overlap),
one torch module skipped in production but covered separately,two old warnings.
No executable code change. Frozen YAML design snapshot/execution=false stays;
completed receipt supersedes its historical unverified metadata, not approvals.
Read current top of proposal/spec/roadmap. Next PREPARE bounded real-image
128px adapter pilot and label-diagnosis source ranges/bytes/gates/costs/output
proposal. No image/B2/label/weight acquisition or fitting authorized yet; prior
small-window permission cannot be reused. Scientific label/evaluation and
accuracy gates unresolved; Phase8 stays paused. Earlier pending-C1 entries
below are historical. No commit/stage/push.

**Latest - approved exact AWS host fix verified,10 December2026; no transfer approval.**
Added ONLY us.aws.cdn.hf.co; current set is original5+observed GCP/AWS=7,
no wildcard. URL reason telemetry and all HTTPS/port/credential/fragment/
redirect/hash/size/restricted-loading/exact410-key/strict encoder gates intact.
Eleven net new cases; Modal ap-pvhLWUsdcJGPOKN3g3zIil:731 passed, one torch
module skipped,two old warnings,35.73s. Isolated ap-AsKlzCcNgXlyLjO4k7yhll:
64passed,4.13s,zero outbound attempts, covering torch (totals overlap).
Saved immutable test9 and aws-cdn-fix-verification.json. Runner now references
passing current-hash test9 and fresh real attempt4 paths. No real attempt4
output/job/reservation, endpoint request, weights/B2/data/GPU forward/fit or
stage/commit/push. Old evidence including attempts1-3 preserved.
Next fresh approval needed for exact one5,158,764,629-byte transfer, pinned
SHA, L4/2CPU/32GiB/900s,retries0, six synthetic forwards only, <=1MiB create-only
checkpoint-attempt-4/checkpoint-receipt.json; no B2/training. See current top
of proposal for cost/runtime and contract. Any unexpected URL stops with
sanitized metadata; do not promise full routing/encoder success. Actual strict
load/GPU compatibility and accuracy remain unproven. Older pending-fix text
below is history, superseded by this implementation.

**Latest - approved ranged-GET identifies AWS host rejection,10December2026.**
App ap-IGOiuT1nuMVttYLAvH1Tj4,call fc-01M9G96S8P0YVV103553Y4X3AS:
HTTP302, reason host_not_allowed, HTTPS us.aws.cdn.hf.co, no credentials or
fragment/default port. One GET Range0-0,no follow/body reads/GPU/B2/fits,0.170s.
Saved get-redirect-metadata-attempt-1.json plus job/reservation; SHA
59061d235010892c5799834627c26aeba1144f6b0ad94a92ea7aab43eff3a628.
Official HF model-download docs explicitly list both AWS/GCP CDN names;
get-redirect-endpoint-verification.json records verification. Current allowlist
includes GCP but NOT AWS. No code/permissions changed or full retry. Original
attempt3 URL remains unproven; current ranged GET is direct evidence, not guess.
Trailing final-log timeout warning occurred after saved result; exit0/App done,
do not rerun. Tests unchanged720/53. Next propose/obtain approval for exact AWS
addition and Modal tests (no weights), preserve all other guards and receipts,
then obtain separate fresh full-transfer scope. No wildcard/guessed host change,
no B2/data/GPU inference/fits/stage/commit/push. Read current proposal top.

**Latest - safe URL diagnostics/GET metadata probe tested,10December2026.**
Structured guard reasons and sanitized scheme/host/port/bools/hash implemented;
no raw signed URL details. Same rules/hostlist, no widening. Future C1 receipts
record redirect_rejection. Current checkpoint job still targets spent attempt3
and refuses rerun; do not treat diagnostic tests as weight-transfer permission.
Prepared ranged GET metadata CLI (same origin, Range0-0, no follow/body read).
New get-redirect-metadata-attempt-1 output/job does not exist; live probe needs
approval for exact scope at top of docs/clay-checkpoint-compatibility-proposal.md.
Modal ap-UZwif5wCI5Q47NHzqSNZdu:720passed, one torch module skipped,two old
warnings,35.06s; isolated ap-ZmnSHyLqGXBiFj008uJM2K:53passed,3.96s, no
outbound attempts; covers torch (totals overlap). Dry-run ap-eq23YvEq6mSGnjqCTYPqdj
passed, no live request. Immutable test8 and get-redirect-diagnostic-verification.json
saved. No new weights/B2/data/GPU inference/fits/staging/commit/push.
Next approve one initial-origin GET+Range0-0 CPU metadata request,0.25CPU/256MiB/
60s/retries0, no follow/body reads,<=16KiB create-only receipt. Assess exact
observed rejection/provider docs; do not infer old GET route or guess new hosts.
No more full transfers until actual cause diagnosed and fresh scope approved.

**Latest - approved attempt3 STOPPED,10December2026; no retry authorized.**
App ap-ffsinn0K45G7KtUri3ASEG,call fc-01M9G3T2DFBS8D5RF299A54KC8:
PermissionError at bounded_checkpoint_transfer_and_hash,2.810worker seconds.
Error hash60915ce7... matches redirect URL allowlist guard. Current guard also
checks scheme/port/credentials/fragment, so actual cause within those checks
and exact hostname are unknown; do not guess another CDN. Reported body bytes0,
forwards0,B2/project data/fits0; reviewed410-key/schema/env/L4 prechecks passed.
Immutable attempt3 receipt SHA c7497cb65cf6eaabb852607320065c5f08b55b91d5541a3c19b93a59d9a21c8d.
Preserve receipt/job/reservation. Attempt2 payload/hash/content evidence valid.
No code changed, tests remain706/45. No actual real strict load or GPU forward.
Read current top of docs/clay-checkpoint-compatibility-proposal.md. Next proposed
scope: safe rejection-reason/scheme/host/port telemetry + Modal tests; prepare
initial GET-header/Range0-0 CPU probe (no follow/body reads) and obtain explicit
network approval. HEAD route did not guarantee later GET route. Do not guess/
widen hosts or retry full transfer; any new download needs fresh approval.
No commit/stage/push. Earlier pending-attempt3 text below is historical.

**Latest - exact410-key policy reviewed/implemented/tested,10December2026.**
Pinned Clay source separates Encoder from MAE decoder/teacher/projection; runner
never constructs/calls those training modules. Permission uses exact410 names
from hash-pinned attempt-2 receipt, not wildcard prefixes. Wrong receipt/hash/
identities, unknown extras or missing reviewed keys stop;265 encoder strict
keys/shapes/dtypes/finiteness gates unchanged. Default without receipt denies
all unused keys. No safe-global additions or unsafe-pickle fallback.
Modal ap-Rpxa4VZD3xznTuz3gjrPYo:706 passed, one torch module skipped, two old
warnings,40.78s; isolated ap-PUJ6rot4XJgtVtuRLSLWQv:45passed,5.59s, zero
outbound attempts. Suites overlap; isolated covers torch. Immutable test7 and
exact-inventory-policy-verification.json saved. Fresh real attempt3 paths,
hash-bound runner/test guards and original attempt2 receipt pin prepared.
No new weight/data/B2 download, GPU forward, fit or Git write. Old evidence intact.
Next fresh approval for one5,158,764,629-byte transfer needed because previous
worker retained no persistent weights. See current exact scope in proposal:
L4/2CPU/32GiB/900s, retries0; six synthetic forwards only; <=1MiB create-only
checkpoint-attempt-3/checkpoint-receipt.json; no B2/training. Actual strict real
load and GPU compatibility still pending, no accuracy claim. Do not auto-run.
Older pending-review-policy entries below are history, superseded here.

**Latest - attempt-2 payload/inspection passed; content REVIEW STOP, 10 December 2026.**
App ap-aTBZufI80PYWQfVsI41Hgk, call fc-01M9G30E39C6GFRDD2ETK63SRG.
User approved exact transfer. All5,158,764,629bytes/SHA matched; one redirect,
57.532worker seconds. Restricted torch weights-only load succeeded, all265
encoder keys/shapes/dtypes/finite values matched C0 schema. No strict encoder
load/construction or forward yet. Inventory found410 extra keys: decoder65,
proj2, teacher343. Empty unused-key permission policy deliberately stopped
before inference; CLI exit1 follows saved review status, not transfer failure.
Immutable checkpoint-attempt-2/checkpoint-receipt.json:39,874bytes,SHA
f97e5dde24bf8375e436a80285480672431b122c0719c2b3f79b47912220dbb1.
No forwards/fits/B2/project data/model-library requests/retry/permission changes.
Preserve receipt/job/reservation and all old evidence. No persistent/local
weight payload. No code changes; tests remain705 regression/38 isolated.
Next review410 keys against pinned official architecture, propose exact allowed
ignored-key inventory (not a loose wildcard), test policy on Modal, then obtain
fresh execution/transfer scope. Another full download may be needed; no reuse
of spent approval or blind retry. Compatibility/accuracy still unestablished.
Read current docs/clay-checkpoint-compatibility-proposal.md section; older
pending-attempt-2 statements below are history. No commit/stage/push.

**Latest - exact-host fix verified, 10 December 2026; weights NOT approved.**
Added ONLY us.gcp.cdn.hf.co; all transport/hash/loading/content guards unchanged.
12 new security cases. Modal full suite ap-RS8tVmJnvYeH4kwd6R9KmN:705 passed,
one torch module skipped, two existing warnings,31.53s. Isolated suite
ap-VAIGL4bKPR6lrGIKcbZWep:38 passed,3.87s, zero outbound attempts; covers
the skipped torch module (totals overlap). Test-attempt-6 receipt and
cdn-host-fix-verification.json saved under existing clay-design-1.0.0 results.
Runner uses fresh checkpoint-attempt-2 paths and current hash-bound passing
test receipt. No real attempt-2 job/output/reservation or weight download yet.
No B2/data/GPU inference/fits/commit/stage/push. Preserve all prior evidence.
Read top of docs/clay-checkpoint-compatibility-proposal.md for exact next scope;
obtain fresh approval for 5,158,764,629 bytes, L4/2CPU/32GiB/900s/retries0,
<=1MiB create-only checkpoint-attempt-2/checkpoint-receipt.json, no B2/training.
Unknown checkpoint groups still stop before inference; no accuracy claim.
Older pending-fix statements below are history, superseded by this entry.

**Latest - approved HEAD completed; exact CDN verified, 9 December 2026.**
App ap-N4iswFFZ7uk8vfnHfNqtpY, call fc-01M9E11JNNAYA0CN69T2VCXDMA:
one HEAD, HTTP302, HTTPS us.gcp.cdn.hf.co:443; 0.162 worker seconds. No follow,
body reads, GPU, B2 or fits. Immutable redirect-metadata-attempt-1.json saved
with job/reservation. SHA af65b076137b5b26b1ed1ba6136097766b59bd70ab4ea847ef19cc0669583503.
Official https://huggingface.co/docs/hub/models-downloading lists this exact
US CDN hostname. Sidecar redirect-endpoint-verification.json records source
and limitations; do not mutate original observed receipt. Current C1 allowlist
does not include this host. No source change/host expansion/retry yet; baseline
and exposed benchmark intact. HEAD does not prove original failed GET host,
CDN payload availability or checkpoint validity. Read current proposal top.
Next seek approval for exact one-host fix + Modal synthetic tests and fresh
C1 attempt-2/receipt paths. No wildcard, no other new hosts, no weakened gates.
Then separately propose/get approval for another 5,158,764,629-byte transfer;
the first weight scope cannot be reused. Tests unchanged: 693 regression and
prior 26 isolated C1 checks. No commit/stage/push. Older pending HEAD entries
below are superseded by this completed diagnosis.

**Latest - HEAD diagnostic implemented/tested; network approval pending, 9 December 2026.**
User approved preparation/testing only. Added src/models/clay_redirect_probe.py,
clay_redirect_probe_job.py and 15 synthetic tests. Modal regression
ap-fEK3l3bVCYfH2qJBzOJvhK: 693 passed, one unchanged torch module skipped,
two existing fixture warnings, 44.59s. Dry-run ap-x3AR1tDHkfjtsKLB3SRcJf
completed; no probe worker or Hugging Face request. Verification transcription
redirect-probe-verification.json saved under existing clay-design-1.0.0 results.
Read exact HEAD scope at top of docs/clay-checkpoint-compatibility-proposal.md:
one HEAD to pinned Hugging Face origin, no follow/body read/retry/GET fallback,
0.25CPU/256MiB/60s, socket timeout20s, <=16KiB create-only receipt, no GPU/B2/
weights/training. Only sanitized host/status/Location hash returned. Network
execution needs approval; nothing live yet. No modification to C1 downloader,
host allowlist or failed attempt-1. Next approve/run this HEAD scope, verify
observed hostname with official docs, then separately propose/test minimal fix
and seek fresh weight-transfer approval. A HEAD address is not proof of old GET
destination or endpoint ownership. Preserve baseline/benchmark; no Git writes.

**Latest - approved C1 attempt STOPPED, 9 December 2026. Do not retry.**
User approved the prior exact one-transfer scope. App `ap-V4PWDLxA72x4fMNtft1KTe`,
call `fc-01M9DKTD1V2NTAX54ZKTMX0QEM`: c1_failed, gate
bounded_checkpoint_transfer_and_hash, PermissionError. Exception hash matches
`Checkpoint redirect outside explicit HTTPS host allowlist`. Actual rejected
hostname unknown, not included in receipt; do not guess it. Actual L4/driver,
schema/source/package prechecks passed. Reported checkpoint body bytes=0,
forward_invocations=0, weight_verified=false; no B2/project data/fits.
Create-only checkpoint-attempt-1/checkpoint-receipt.json is saved under existing
clay-design-1.0.0 results, plus immutable job/reservation. Preserve all three.
No retry/resume/allowlist change/unsafe load/commit/push. First-attempt approval
does not authorize another GET or silent endpoint widening. Read current top
section of docs/clay-checkpoint-compatibility-proposal.md. Next proposal:
prepare/test bounded CPU Modal HEAD-only metadata probe, no following redirects
or checkpoint body, sanitized hostname/status/hash only; obtain approval for
network execution, then verify official endpoint before proposing a small fix.
No code changed after failure; tests remain 678 regression/26 targeted. Earlier
unapproved-first-attempt and nonexistent-output statements below are history.

**Latest - C1 implementation verified, real transfer awaiting approval, 9 December 2026.**
Follow the current top section of `docs/clay-checkpoint-compatibility-proposal.md`.
`src/models/clay_checkpoint.py` and `clay_checkpoint_job.py` implement bounded
hash/size transfer, restricted weights-only load, exact C0 encoder schema and
strict loading, unused-key fail-closed inventory and six synthetic forward gates.
Unknown unused prefixes are NOT approved; inspect/stop/review, never loosen load.
Final targeted Modal `ap-0uABiT4zt25cl3VXeNGpSi`: 26 passed, 3.59s, zero
outbound attempts, weights/data/B2/fits. Derived image `im-foVEq0x4cnU1uUD7mBZy4S`.
Full regression `ap-BrLeiLqXHO66OtzIgmHcvb`: 678 passed, one torch module skipped
(covered separately on Clay image), two existing fixture warnings, 29.77s.
Create-only receipt `checkpoint-synthetic-tests-attempt-5.json` under existing
`results/scientific_design_review/clay-design-1.0.0/`; implementation and runner
hashes verified. First three failed test jobs and passing attempt-4 preserved.
See bug log: automounted /root/src shadowed baked package, path guard, fixtures.
Do not rerun any existing test reservation/receipt. Default runner action=test;
it refuses repeats. Before any new real action, get explicit approval for one
5,158,764,629-byte checkpoint, L4/2CPU/32GiB/900s, no retry/resume, no B2/data/fit,
<=1MiB create-only local receipt. No actual checkpoint transfer is approved yet.
Real output checkpoint-attempt-1 does not exist. If content inspection stops,
another transfer needs fresh approval, not an automatic retry. Preserve flags,
baseline, exposed benchmark and all previous outputs; no commit/stage/push.
Older unimplemented-C1 statements below are history, superseded by this entry.

**Latest - C0 source environment completed, 9 December 2026. Do not resubmit.**
App `ap-DXm33m4FBEVAO1UErNuXjV`, call `fc-01M9DGKP6JF8J7FDWJ5C0PS9GS`.
Image `im-3C6XhG1n2xPXj7jdBiWgU4`: Python3.12.10, torch2.8.0+cu128,
CPU synthetic random encoder [1,6,128,128] -> finite [1,257,1024], 256 ordered
spatial tokens, no weights/B2/data/fit. Worker11.47s; build additional.
663 regression tests passed on Modal. Saved/hash-checked create-only results
in `results/scientific_design_review/clay-design-1.0.0/environment-attempt-1/`.
`dependency-lock.txt` is raw inventory with duplicate Modal overlay metadata,
not pip-ready lock. Follow-up `environment-resolution.json` resolves selected
versions, no second encoder run; app `ap-E4y14oYOVplh7a0pY5Kxoa`.
Read completed C0 section of `docs/clay-checkpoint-compatibility-proposal.md`.
Next implement/test C1 executor referencing this frozen image and schema; then
present exact 5,158,764,629-byte weight scope for approval. No weight download
or project-data/B2 execution yet approved; preserve all baseline/benchmark data.

**Latest - label reconciliation and checkpoint proposal, 9 December 2026.**
`src/labels/reconciliation.py` added, synthetic tests verified on Modal app
`ap-THS6DapF4oEoafSZM1QKNY`: 661 passed, two existing warnings, 31.05 seconds.
Only reconciliation core is implemented; full real-data D0/D1, geographic/case
strata and reversal trajectories remain pending. No data/weights/B2 accessed.
Read `docs/clay-checkpoint-compatibility-proposal.md`: C0 first verifies an
isolated package/source environment with synthetic inputs; C1 separately needs
explicit 5,158,764,629-byte checkpoint approval. Dependency pins are candidates,
not verified lock; executor is not yet implemented. Do not download checkpoint
or start raster extraction. Upstream GSD requires a scalar torch tensor.
Five pinned public source/license files were read/hashed; no model code executed.
Next implementation is C0 runner with bounded source/package scope; preserve
current design execution=false. No training, output overwrite or Git publication.

**Latest - synthetic Clay adapter verified, 9 December 2026.**
`src/models/clay_adapter.py` and `tests/unit/test_clay_adapter.py` implement/test
the design validator, scale conversion, halo masking, native patch windows,
overlap-weighted token pooling and unique-date aggregation. Modal run
`ap-mCmUvdeuCq3bDEwmmDnLPi`: 649 passed, two existing warnings, 39.88 seconds.
No IO/torch/model loading in the adapter; design execution guard always refuses.
No weights/data downloads, B2 access, fitting, output overwrite or Git push.
Actual Clay dependency/checkpoint compatibility and source identity/range gates
remain unresolved. Next: prepare separate bounded compatibility/source-range
proposals and implement synthetic diagnosis reconciliation; no production run.

**Latest - Clay and label-diagnosis specification prepared, 9 December 2026.**
Read `docs/clay-compatibility-and-label-diagnosis.md` and
`configs/clay_redesign_spec.yaml`. User authorized preparation only; execution
flags are false. Candidate Clay v1.5 checkpoint/code revisions and published
5,158,764,629-byte hash are pinned, payload not downloaded/verified. Specifies
six-band scale conversion, 128x128 native patches, masks/pooling/date support,
diagnosis stages and create-only outputs. Dependency lock, actual encoder
compatibility, source range budget, provenance and reference/evaluation gates
remain open. Do not treat proposed 5% support/4-date rules as validated.
No tests or Modal calls in this specification step; latest regression remains
631. No B2/weight/data access, overwrite, staging or Git push.
Next increment: contract validator and synthetic adapter tests on Modal without
real weights/data/B2, then prepare separate bounded execution proposals.

**Latest - research-only redesign completed, 9 December 2026:** user explicitly
requested GPT-6 Astra deep research, not execution. Astra review and primary
papers/model cards/docs/issues consolidated in `docs/sentinel-research-roadmap.md`.
Conditional image candidate is a frozen Clay encoder + regularized small head;
DOFA alternate. No checkpoint approved: units/masks/footprints/provenance remain
gates. Prithvi narrow-NIR/HLS mismatch makes it non-drop-in. Current five means
omit image structure; label inconsistency remains unresolved. Do not silently
relabel, retune the exposed benchmark, start fine-tuning or rerun old audits.
Next deliverable is bounded compatibility/label-diagnosis design, with new
evaluation plan and explicit execution approval. No code/data/model outputs
changed during research; no Modal run, B2 access, dataset download or Git push.

**Latest - spatial bootstrap complete, 8 December 2026; do not resubmit.**
App `ap-gw0J7Tu6PBCoyrMYNnP4va`, call `fc-01M9AAW9AQVJCKNR5Y5PFSMB6X`.
Outputs saved and hash-checked in
`results/scientific_design_review/proxy-1.0.0/spatial-uncertainty/`.
631 tests passed. 2,000 paired replicates at each of 2 km (347 blocks) and
5 km (70 blocks), no B2 access or fits. AP-difference intervals include zero
at both scales; recall interval includes zero at 5 km. No robust superiority
claim or deployment. Next: diagnose temporal label-rate shift/feature-label
errors before considering a new model plan; do not tune against this benchmark.
Spatially held-out training was not performed. Earlier pending bootstrap notes
below are historical. Full results: `docs/forecast-refinement-contract.md`.

**Latest - benchmark completed, 8 December 2026. Do not resubmit.**
App `ap-gTXCbfEbJmJUk45opxakoS`, call `fc-01M9AAGRJ90RCDE19S4VW2F3B0`.
Saved/hash-verified `results/scientific_design_review/proxy-1.0.0/benchmark/`.
4,513 rows, 746 positives; no refits or B2 writes. 628 tests passed on Modal.
Tree at frozen 0.15: AP 0.282794, precision 32.09%, recall 23.06%, 172 TP,
364 FP, 574 FN. Logistic: AP 0.275247, precision 30.41%, recall 19.03%.
Both Brier scores worse than frozen prevalence reference. No deployment:
Phase 8 paused. Next gate is spatially paired uncertainty/error and temporal
shift diagnosis, not threshold tuning on the now-scored benchmark. Read the
completed benchmark section of `docs/forecast-refinement-contract.md`.
All pending benchmark statements below are historical. No Git publication.

**Latest - 8 December 2026:** development comparison completed; do not resubmit.
App `ap-PppF9blMDUq6B4e2UMT8zy`, call `fc-01M9AA2V3NBD0NB53YZ3PETPW0`.
Outputs already saved and hash-verified under
`results/scientific_design_review/proxy-1.0.0/development/`.
627 tests passed. Exactly two Modal fits, 4,015,559 pinned read bytes, no B2 writes.
Read the executed-results section of `docs/forecast-refinement-contract.md`.
Tree selected by development AP 0.066702 vs logistic 0.060212; both selected
probability cutoffs 0.15. Tree precision 7.34%, recall 25.85%, 38 TP / 480 FP:
not deployment-ready. Selection is frozen in the receipt; no retuning/refitting.
Next logical gate: separately evaluate saved estimators on the previously
exposed 2022-2024 benchmark on Modal, with source/model/receipt hashes pinned.
This step is not implemented or executed yet. Do not claim pristine holdout,
physical-growth validation, or improved future performance. Phase 8 stays paused.
Earlier pause/design-only statements below are historical.

**Individual-date completion, 7 December 2026:** replacement Modal app
`ap-STXo9xdjYXmxMXjABQChTA` succeeded. Results are already collected in
`results/scientific_design_review/review-1.4.1/`; do not collect or submit again.
All 36 panel hashes were checked and all panels visually inspected. The run read
1,837,790,536 bytes in 7,019 requests, with 288 cell-date records and no B2 writes
or model fits. 617 regression tests passed. See the final findings in
`docs/sentinel-individual-date-review.md`: four reversal cases remain unresolved;
four cells have only four nonempty selected dates in 2024. Training remains
paused. The next gate is explicit choice of physical-growth validation versus
a qualified provisional proxy-prediction comparison, not automatic training.
The original cancelled attempt and immutable receipts remain preserved.

**Refinement design update:** read `docs/forecast-refinement-contract.md` before
new execution. Target/input/evaluation rules are proposed, not applied. Physical
label validation remains unresolved. Do not interpret general continuation as
permission to silently replace the physical-growth claim with proxy prediction.

**Current checkpoint — 7 December 2026:** corrected Modal image review and all
12 diagnostic panels are complete. **602 tests passed** (two existing warnings);
all 36 cell-year checks passed. The run read exactly **350,145,520 bytes** in
1,339 requests, with zero B2 writes or model fits. TIFF-derived allowed-block
planning and plain-JSON failure handling resolved the earlier execution failure.
Four reversal cases remain scientifically unresolved; Phase 8 remains paused.
Earlier failed-run/pending-review statements below are historical, superseded by
the [completed findings and next scientific gate](../docs/sentinel-image-review-findings.md). No relabelling or Git
publication occurred.

If you are a new session — new machine, context reset, or a different LLM entirely — picking this project
up cold, follow these steps in order.

## 1. Orient yourself

1. Read [`tracking.md`](tracking.md) (the hub) — it links everything below and gives the current status
   snapshot.
2. Read [`overview.md`](overview.md) for the condensed project summary and phase list.
3. Read [`progress.md`](progress.md) to know exactly which phase/part is next and whether anything is
   mid-flight.
4. Skim [`architecture.md`](architecture.md) so you understand the storage-tier constraints before touching
   anything data-related.
5. Check [`open_questions.md`](open_questions.md) for anything still waiting on the user — **do not guess
   these values.**
6. Only after all of the above, read [`../plan.md`](../plan.md) in full for the authoritative spec of the
   phase you're about to work on.

## 1a. Runtime and Git context (v0.2.0)

**Latest attempt:** patch run `ap-cQrA6JCvy8TPA9YEsCEGeO` stopped at 256 MiB
range ceiling; no completed patch receipt/panels. 588 Modal tests passed. No retry
or cap increase. Need bounded TIFF tile-offset/byte-count preflight and plain-JSON
failure receipt before another pixel run. See `docs/sentinel-image-review-proposal.md`.
Metadata plan below remains complete; visual review does not.

**Latest completed run, 6 December 2026:** cell-evidence audit-1.1.0 succeeded in
`ap-WXZvEkLRhbmQZMJCZr43pG`, four objects/1,125,075 bytes, zero writes/fits. Receipt
616,854 bytes already exists: do not overwrite/rerun. 547 Modal tests passed in
`ap-xWMHeJOIfS3cbzutm2NDGf`. Results and next image/provenance gate are in
`docs/sentinel-cell-evidence-audit-proposal.md`. Dip also appears in built
probabilities; observation-count-only explanation is unsupported. No cause proven.

**Latest steering:** user deferred Bhoonidhi and requested Astra research using
stored Sentinel evidence. Read `docs/sentinel-research-roadmap.md` first. Prepare
the raster-transfer gate in `docs/sentinel-image-review-proposal.md` next.
Metadata/case selection is complete: 574 tests; run `ap-l9XgBIRPrhLLS1O0cqRiJC`,
3,987,644 bytes, zero raster reads/writes/fits. The 52,032-byte create-only receipt
`results/scientific_design_review/review-1.2.0/image-review-plan.json` exists; do not
overwrite or rerun. Twelve cells selected, all four stable controls matched. All
eight Sentinel dates per epoch appear in the larger DW date set. Raster transfer
requires a new bounded approval; no cause or training readiness established.
Older external-reference discovery notes below are historical, not the next task.

**Source-discovery follow-up:** read `docs/reference-imagery-source-discovery.md`.
Official-source research did not establish exact-AOI dated scenes. Bhoonidhi
catalogue needs interactive search capability (documentation says browsing can
be unauthenticated); Airbus archive API requires authentication. Do not invent
scene counts, infer absence, download fallbacks or call reference validation done.

**Step 2 update, 3 December 2026:** reference-validation design is prepared at
`docs/reference-label-validation-protocol.md`. No sampling/imagery execution has
occurred. Next gate is reference-source/date/rights feasibility followed by an
explicitly bounded execution proposal. Do not treat the proposed 60-unit pilot or
illustrative 600-unit expansion as approved transfers or human-annotation results.

**Priority update, 3 December 2026:** scientific design is reopened and Phase 8
execution is on hold. The user approved Step 1 only: a read-only Modal tabular
label/feature/temporal audit, 4,773,624 pinned source bytes, no B2 writes or fits,
one create-only local audit receipt capped at 1 MiB. **Step 1 is complete:** 520
Modal tests passed; actual audit `ap-NVmI9KuQZszmDjh9WV8uoD` read the approved
bytes with zero fits/writes and saved a 56,173-byte receipt at
`results/scientific_design_review/audit-1.0.0/read-only-audit.json`.
Fixed-cohort rates still shift 18.58%→3.14%→16.54%; 167 drop/rebound trajectories
around 2022 require inspection; OSM is 275 days after a March cutoff. These are
diagnostics, not proven causes or label errors. Next: design independent reference
validation with an approved imagery transfer scope. Preserve the baseline. Do not
interpret this as approval to compare models, tune thresholds or train a custom
DL model. Independent reference-label validation and a forecast-cutoff decision
remain open. See `docs/scientific-design-review.md` for the current audit status.

**Latest checkpoint, 2 December 2026 — supersedes the historical notes below:**
Phase 6 gate accepted through the explicit Part 7.2 proposal approval. Phase 7 Parts
7.1/7.2 technically complete; Phase 7 user scientific gate pending. Modal regression:
503 passed, one existing warning. E1 baseline: six fits, seven new B2 objects,
441,432 bytes; independent read-only review `ap-IwzpfHVfUIAmNve6c72HwK` passed.
Holdout recall is only 7/746 (0.94%), F1 0.0184, AP 0.2929, ROC 0.7084; Brier
0.1450 is worse than training-prevalence reference 0.1409. Accuracy 83.44% is
majority-equivalent. Do not call it forecast-ready, tune using the viewed holdout,
rerun the reserved contract, or begin Phase 8 without the next user decision.
Read `docs/phase-7.2-baseline.md` and receipts under `results/phase7/contract-7.2.0/`.
Nothing was staged, committed or pushed in Parts 6/7; historical Git permissions
below do not authorize a new push.

All project compute/tests run in Modal and all persistent runtime artifacts live in Backblaze B2. The local
checkout is source/control-plane only. Use Modal profile `sankar132095`, environment `main`, and inject B2
credentials through the named Modal Secret `vizag-b2`; never mount or upload `.env`.

Git metadata was safely restored on 2026-11-04. The user explicitly approved committing and pushing the
recovered checkpoint to `origin/main` on 2026-11-09 and renewed that authorization on
2026-11-10, requesting accurate documentation and a professional README first.
Verify the current commit and remote with Git;
do not infer them from this historical note. Never force-push or include credentials or runtime data.

Current checkpoint (2026-11-14): Phases 3, 4 and 5 are complete. Corrected Dynamic World contract
5.1.1, transition-label contract 5.2.0 and sensitivity contract 5.3.0 are populated and immutable.
The user explicitly confirmed 10 percentage points as the primary growth threshold after reviewing
5%/10%/20% sensitivity. Full Modal regression **436 passed, one known synthetic all-NaN warning**.
Phase 6 dataset assembly and leakage validation is next. Do not rerun populated Phase 5 contracts.
User approved Part 3.6 and the production run created 20 index COGs (1,309,726,569 bytes), independently
downloaded/hashed and fully pixel-audited them, then published one exact-byte-verified 17,788-byte manifest.
Read `results/phase3/indices_validation.md`, its machine-readable `.json`, and
`docs/phase-3.6-indices-contract.md` before proceeding.

**Known scientific QC and approved handling:** 2018 contains rare extreme finite index outliers;
2022 contains 12 slight outliers each in NDVI/NDBI/NDWI. The user has approved the review evidence
and affected-index-only exclusion of already-flagged values from future feature means. Preserve
original COGs, record per-cell exclusions/usable coverage, keep empty means missing, and do not
clip or automatically drop whole cells. Policy: `configs/feature_aggregation.yaml`. Its actual
Part 4.2 implements this rule. Approved eligibility requires >=50% usable support for every
required index/epoch plus valid elevation and slope; all QC rows remain preserved.
17 near-zero 2018 NDVI denominators became nodata under the approved guard.

**Phase 3 gate review evidence and the specific downstream rule are now user-approved.** Read
`results/phase3/gate_review_summary.md`, `review.md`, `range_review.json`/`.csv`, all four
`qc_<epoch>.png` files and `gate_review_receipt.json`. Approved run
`ap-TzE1Q1IpjSls5mOpRKwUU0` used 2,778,034,701 input bytes and published eight exact-version/
hash-verified artifacts totaling 5,389,770 bytes; stored/readback/local viewing payload is
16,169,310 bytes (within 48 MiB). Native unique outliers: 2018=11,378, 2022=12, others=0.
All flagged ratios have a negative term; severe 2018 cases show cancellation. A composite-only
review does not establish individual source-scene physical causes. Only affected-index exclusion
of flagged values is approved: no clipping, broader negative-reflectance mask or new denominator
threshold. Published review/receipt pending flags are immutable historical snapshots, superseded
by the later decision in `docs/phase-4-prediction-quality-plan.md`. Part 4.1 completed and was
visually approved on 2026-11-11. Part 4.2 was later separately approved and completed; do not infer permission for later parts. Do not rerun `part3-gate-review`, overwrite its outputs or clear the
successful persistent reservation `vizag-phase3-gate-review-v1`. Output manifest is
`vizag-geoai/v2/manifests/phase3_gate_review.v1.json`.

Authentication works when the command has network access; do not recreate credentials for sandbox
connectivity failures. Source/output contract 3.6.0 is populated: do not rerun `part3-indices-build`.
Per-epoch persistent Modal reservations retain successful results; no lock is silently removed.
**Part 3.7 read-only audit is approved and passed.** Read `results/phase3/storage_report.md`
and `storage_audit.json`: 92 expected rasters present, 13,419,102,871 bytes; 100 v2 objects and
versions, zero delete markers. Two manifests byte-hashed; no raster payload read or B2 write.
**Part 3.7 publication is also approved and complete.** Read `results/phase3/archive_completion.md`
and `.json`: 16 frozen snapshots (122,487 bytes) plus one completion manifest (41,766 bytes),
all exact-version read-back/hash verified; 164,253 new bytes. V2 now has 117 objects/versions,
13,795,150,258 bytes, zero delete markers. Existing production identities unchanged.
The original audit reports are preserved historical snapshots; pending-publication wording
in them is superseded by the completion receipt. Phase 3 gate was subsequently user-approved;
Part 4.1 is complete and visually approved. Do not rerun `part3-archive-publish` or remove its persistent
reservation: the successful result remains in `vizag-phase3-archive-publication-3-7-0`.
The 16 allowlisted source files remain frozen by `configs/archive_publication.yaml`.
Use source-based `modal run -e main modal_app.py --action part3-storage-audit`, not an in-memory
`serialized=True` function: local Python 3.11 can launch the approved remote Python 3.12 image.
The active workspace is `sankar132095`; do not reinstall Python or recreate credentials to fix
the previously introduced serialization mismatch. The fixed test suite is self-contained and
does not depend on local markdown reports being present in the remote image.

**Part 4.1 grid publication is complete; do not rerun it.** Modal run
`ap-0XT8PeoGerm8Mu7VlDv49j` restored the pinned 32,768-byte boundary and created 6,371 fixed
500 m cells (5,912 full, 459 edge). Four `contract-4.1.0` objects totaling 2,936,091 bytes were
created once and exact-version/read-back/hash verified. The persistent reservation is
`vizag-phase4-grid-4-1-0`; preserve it. Local evidence is under
`results/phase4/grid/contract-4.1.0/`. The user approved the preview on 2026-11-11.
Part 4.2 is complete. Do not rerun its populated six-output contract.

**Phase 5 is complete and gate-approved; do not rerun populated contracts 5.1.1, 5.2.0 or 5.3.0.** The original
contract 5.1.0 rectangle-wide pilot is preserved but scientifically superseded. Contract 5.1.1
applies the exact buffered GVMC AOI and contains four epoch COG sets. Final cell aggregation produced
25,484 unique rows under `vizag-geoai/v2/derived/labels/contract-5.1.1/`; 6,368 cells have evidence
and three tiny edge slivers are explicitly unsupported. Final read-only review run
`ap-UIhfWQiQ18QWOb2OEsEJa4` passed. Part 5.2 preserved 19,113 cell-transition rows and passed
exact-version review. Part 5.3 validated 57,339 sensitivity rows; the user confirmed 10 percentage
points as primary. Phase 6 is next; do not treat WorldCover as training truth or select the target
using downstream model scores. Read `docs/phase-5.2-completion.md` and
`docs/phase-5.3-completion.md` before proceeding.

**Part 4.2a metadata-only preflight completed; do not mistake it for aggregation.** Run
`ap-Aa5eCAKVU7wPh0pwIn3I4W` read 52,147 bytes from three pinned small objects, pinned all 20 index
COGs and both DEM versions, read zero raster payload bytes and made zero B2 writes. Both legacy DEM
uploads lacked SHA-256 metadata; the later strict payload gate resolved that historical blocker.
Corrected full batch `ap-Dz1CfM1F43J7c3bAnkHkcH` published six verified outputs, manifest last.
Read-only review `ap-wKjNJgIpGetKO9w1nqLs01` approved >=50% support for every required index/epoch
plus valid elevation/slope, retaining 6,355 cells. Preserve all rows and QC fields. Evidence is in
`results/phase4/features/contract-4.2.0/`; Part 4.3 is next. See
`docs/phase-4.2-feature-aggregation-proposal.md`.

The reviewed 19-page academic report and vector diagrams are in `results/project_report/`. Identity
fields remain placeholders. Dashboard illustrations and the pressure-index discussion are proposals;
no trained model or real predictions have been built. A separate public demo UI now exists in
`sites/vizag-growth-demo/`, with its own source repository and real geographic layers but fictional
analytics. A two-year model is not yet a validated 2030 forecast.

### Historical SSH note

The current remote is HTTPS: `https://github.com/Sreecharan03/Vizag-population-gowth-pred.git`.
The historical remote was `git@github.com:Sreecharan03/Vizag-population-gowth-pred.git`, pushed via a
repo-scoped **deploy key** generated on the *previous* Studio's disk (`~/.ssh/id_ed25519_vizag`). SSH keys
are local to the Studio's filesystem and do not follow you to a new Studio automatically. If `git push`
fails with a permission error here, stop and report the authentication blocker. Ask for approval
before provisioning any replacement credential or changing the remote/authentication configuration.
Do not fall back to embedding a token in the remote URL or committing any key material.

## 2. Rules while working

- **All Visakhapatnam geographic/boundary/distance data must come from verified open sources**
  (OpenStreetMap, official GVMC/Survey of India data, Copernicus, WorldPop, ESA WorldCover, etc.). Never
  estimate, approximate, or infer a geographic fact from general knowledge — if a verified source isn't
  reachable, stop and ask the user rather than guessing. This applies especially to Phase 1's boundary
  config and Phase 4's OSM distance aggregation.
- **Git authorization:** the user explicitly authorized this checkpoint's commit/push on 2026-11-09.
  Follow the latest user instructions for later releases; older blanket authorizations do not override
  a subsequent request to obtain approval.
  This does **not** cover destructive git operations (force-push, history rewrite, branch deletion) or
  anything that would stage `.env` or `data/` — those still require explicit confirmation.

- **Never re-download the raw Sentinel-2 data.** Confirmed in B2: 280 `.SAFE.zip` scenes, 182.82 GB,
  all 4 planned epochs, integrity-audited OK (Phase 2 Parts 2.1/2.3). B2 is the permanent source of truth.
- **Never guess a config value, credential, bucket name, or storage limit.** If it's marked unconfirmed in
  `open_questions.md`, stop and ask the user.
- **Follow the one-part-at-a-time loop** from `plan.md` Section 0 exactly:
  `PROPOSE (next part only) → WAIT for explicit "yes" → IMPLEMENT only that part → TEST (incl. full
  regression suite) → REPORT in plain language → WAIT again.`
  Never bundle multiple parts into one approval. Never skip a phase gate.
- **Do not re-propose or re-implement a part already marked done** in `progress.md` unless the user
  explicitly asks you to revisit it.
- **Data-safety rules apply to every heavy operation:** print estimated bytes/source/destination/
  reversibility before any download/upload/move/delete and get explicit "yes"; default to `--dry-run`;
  never run a delete-flag command against B2 or `data/`; local raw deletion only via `safe_evict()`.

## 3. Before you report back to the user

- If you hit a bug, log it in [`bugs_and_fixes.md`](bugs_and_fixes.md) (symptom / root cause / fix) —
  **before** reporting the part as done.
- If a config value or assumption got confirmed, update [`open_questions.md`](open_questions.md)
  immediately.
- If a new `.md` file was created anywhere in the repo, add a row to [`md_index.md`](md_index.md).
- Update [`progress.md`](progress.md) (status table + per-part log row) for the part you just finished.
- Add a one-line entry to [`changelog.md`](changelog.md).
- If you locked in an architectural decision (e.g., an ADR), record it in
  [`architecture.md`](architecture.md)'s decisions log.
- If a phase completed or its real status changed materially, update `../README.md`'s status table too —
  it's a human-facing summary and goes stale fast otherwise.
- **Before every `git add`/commit, run the real secret-scan** (`src.utils.secrets.scan_files_for_leaked_secrets`
  against every staged file, with `get_known_secret_values()` loaded from `.env` via `load_dotenv`) — this
  has caught nothing so far, but it's cheap insurance and is now standard practice, not optional.

Treat "update the tracking files" as an implicit last step of every REPORT in the plan's workflow loop —
this is what makes the next session's handoff free of manual re-explanation.

## 4. If the plan itself seems wrong or incomplete

Do not silently improvise a fix. Stop, flag it to the user, propose the specific plan change, wait for
approval, then update both `../plan.md` and this file's changelog to reflect the agreed change.
