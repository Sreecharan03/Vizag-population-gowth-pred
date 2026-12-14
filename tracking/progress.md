# Phase-by-Phase Progress

**14 December: corrected Clay comparison COMPLETE; added value NOT established.**
All engineering gates and final independent offline review passed on Modal.
Matched training/development cells: 3,961 / 4,062; 136 development positives.
AP: A 0.0640, B 0.0691, tree 0.0889, Clay 0.0717. At top 10%, tree precision /
recall were 9.58% / 28.68%; Clay 7.37% / 22.06%. All paired Clay-gain 95% CIs
include zero. This is not deployment-ready evidence or accuracy. Training-fold
scores did not carry over to temporal development. The target, 2022 dip and
pretraining overlap remain unresolved. No promotion, new search or benchmark
tuning. Complete receipts are under `clay-screen-1.0.1`; all workers finished.
Full results: `docs/clay-controlled-screen.md`. Baseline, labels and exposed
benchmark preserved; no B2 writes, Git publication, deletion or overwrite.

**Earlier 14 December checkpoint: comparison approved; extraction running.** Scope
presented and recorded in handoff:32pinnedCOGs5.94GB plus one5.16GBcheckpoint,
L4/32GiB on sankar132095/main; then CPU comparison only after all gates pass.
App ap-R57RL4TRvfeeQShGbcyOhL, call fc-01M9SFHVT0Z80D6JACC6EEVNHB.
Create-only1.0.1outputs; original baseline/exposed benchmark untouched. No
predictive result yet; submission is not completion. Stop on any error.

**14 December: parity repair completed and independently reviewed.** Real
Modal pilot reproduced all79legacydatevectors exactly; all96input/mask/QC
identities match. Corrected highest-policy reference passes all1–64batch/date/
season/permutation gates without relaxing tolerance. Offline numeric review
reproduced old seasonal mismatch and verified corrected mappings/means.
Corrected-workflow regression:158passed,11knownRasterio warnings. No full
cohort retry, model fitting, benchmark scoring, B2 writes or accuracy-gain claim.
See docs/clay-precision-correction.md and handoff for exact evidence.

**14 December: client explanation completed; existing Clay failure collected.**
New12-page PDF and editable Word under results/client_refinement_2026_12_14/.
All12PDFpages visually reviewed;10evidence files embedded; original reference
PDF/images/results hash-checked unchanged. Only document rendering/package
checks ran locally; no scientific tests/fits/newjobs/B2reads. Existing Modal
call returned failed pilot-vector parity (handoff has exactSHA/call). No valid
batch embeddings or newA/B/B_tree/C comparison scores; root cause unresolved.

**13 December (delegated completion): controlled Clay screen started.**
The user authorised completion through a measured adds-or-not answer. New design
is frozen before scoring in configs/clay_screening.json and documented in
docs/clay-controlled-screen.md. CPU/GPU gates precede live acquisition/fitting.
No performance result yet; original baseline and exposed benchmark preserved.

**13 December (2018 planning): saved inventory and proposal complete.**
67 targeted tests passed on Modal; zero outbound/B2/EE/weights/fits/secrets.
Historical Phase3 records already pin16rasters/8scene pairs (3,002,090,358B);
no current remote validation or imagery download. Proposed metadata-only scope
<=7,045,029B/18HEAD/1,026GET, no GPU or B2outputs, still unapproved and not
implemented. See docs/clay-2018-source-admission-proposal.md. No active job.

**13 December (A1 LIVE): engineering acceptance PASSED.** 96cell-date masks
checked;79accepted date vectors,11season-mean vectors and1explicit abstention.
C2a359block/24windowhash parity,96core-mask parity,237deterministic/invariant
frozen forwards. Exact approved B2/checkpoint payloads; no retry/error/write/
fit/relabel. Saved outputs3213348B, create-only. Offline artifact review PASSED:
all79date bindings,11bitwise exact recomputed means,96mask records, schemas,
hashes, abstention and2864range/16HEAD accounting; zero new requests/forwards.
No active job. Review receipt output-review-attempt-1.json (see handoff forpins).
This is not model training, predictive improvement or physical-label validation.

**13 December (A1 executor):** end-to-end engineering executor implemented;
matching CPU regression PASSED282tests (14known warnings,24.97s), then
random-init whole-pipeline L4 check PASSED20.881s, app
ap-iM433xQrp1ZnX8OZIWZHHE. Both offline, no B2/EE/weights/fits. Single approved
live command started app ap-L3sK00ltMtG7bMbufvFlsx; final result pending. Baseline,
labels and exposed benchmark preserved. No accuracy improvement claim.

**13 December (A1 implementation): consolidated scope approved.**
Increment 1 implements the label-free pinned 2020 scope, exact budget/window
checks and C2a parity gate. Offline Modal component regression PASSED:
256 tests, including 26 new checks, 9 known warnings, 22.11s, no failures/skips
or outbound connections. App ap-UgzKCLPwrQYc0iBG0vvvBw; no active job.
Receipt: clay-acceptance-1.0.0/scope-tests-attempt-1.json. No A1 live executor, transfers,
weights or inference yet. Whole-executor testing remains required before live.

**13 December (A1 env): attempt2 PASSED on sankar132095/main.**
230targeted CPU tests passed22.50s,9known warnings;11/11new A1tests passed,
0failures/errors/skips. All283source/fixturehashes and version gates passed,
pipcheck0. Sameimage im-irROhttpLKKBhSo2Llfe69 L4synthetic test passed12.743s:
exact same-shape repeats, masked-value invariance, finite2048features.
No secrets/B2/EE/weights/fits; no activejobs or real-image acceptance claim.
Proposal docs/clay-a1-execution-approval.md awaits one scoped approval.
Attempt1 preserved; attempt2 jobs/outputs occupied; no rerun.

**13 December (A1 env): combined torch+rasterio image built (`im-OpIVx5jDL1sZke9Ir66ZyV`); version/pip gates passed; regression attempt-1 failed on missing baked joint-support fixtures (52 failed / 178 passed). Attempt-2 prepared, awaiting approval. A1 not authorised.**

**13 December (later): route, evaluation spec and A1 acceptance proposal drafted.**
`docs/forecast-completion-route-and-clay-acceptance.md`. Two offline Modal runs
(zero B2/EE, no secrets): transport diagnostics 114 passed; context geometry
measured the 1,320 m input footprint, 3-row band exclusion and ≥10.5% AOI-only
Clay abstention. A1 proposal: 2020 epoch, 12 cells, 750,157,348 bytes / 2,864
GETs / 16 HEADs + 5,158,764,629-byte checkpoint, L4, about US$0.25–0.55. Not
approved. No fits, labels, weights or benchmark views. Six decisions open.

**13 December: evaluation redesign draft and46targeted guards passed on Modal.**
Only sankar132095/main, Python3.12.10; zero outbound/secrets/B2/weights/fits.
`docs/forecast-evaluation-review-2.md` and JSON counterpart specify unchanged
proxy target, cutoff/cohort separation, exposed-period roles, full1280m patch
separation and the A–D ablation sequence. Draft retains five unresolved
scientific choices and grants no training permission. Receipt
forecast-review-2.0.0/protocol-review-attempt-1.json SHA7c79c121... .
This is46new targeted tests, not a full regression or predictive improvement.
No active jobs. Existing baselines/labels/benchmark remain preserved.

**Latest 13 December 2026: joint-support diagnostic completed offline, zero B2.**
The missing 20240330 pair's 12 core masks are uniquely determined by pinned
review-1.4.1 counts (2500 or 0 of 2500). 42 Modal tests passed (3.26 s,
outbound 0); receipt `joint-support-completion-attempt-1.json` SHA `8ef968b2...`.
At >=4 dates: zero >=10pp predicate changes vs DW-only support; 2/12 full-vs-
selected disagreements (2022-24) unchanged; four dips persist. Four cells sit
exactly at the 4-observation minimum in 2024. B2 503 issue deferred, not fixed.
Scientific label/evaluation gates remain open; no fitting or labels changed.

### Reconciled performance history (verified 13 Dec against saved receipts)

All AP values are threshold-free. Precision/recall depend on the probability
cutoff shown. Proxy labels (DW >=10pp built-fraction change), not physical truth.

| Run / file -> field | Model, predictors | Train | Evaluated rows (prevalence) | AP | Cutoff: precision / recall |
|---|---|---|---|---:|---|
| Phase 7.2 E1, `part7-baseline-build.json` -> `spatial_oof_model_metrics` | logistic C=1, 5 index means | 5 spatial folds over 2018-20 + 2020-22 | 9,053 OOF (11.39%) | 0.3700 | 0.5: 52.49% / 9.21% |
| same, `part7-baseline-review.json` -> `metrics.spatial_cv.folds[0..4]...pooled` | same | per fold | 1,641-2,004 per fold | 0.339, 0.379, 0.398, 0.358, 0.454 | - |
| same -> `metrics.spatial_cv.out_of_fold.transitions` | same | same | 2018-20: 4,558 (19.39%); 2020-22: 4,495 (3.27%) | 0.4186; 0.0611 | - |
| E1 temporal holdout -> `temporal_holdout_metrics.model` | same | 2018-20 + 2020-22 (9,053) | 2022-24 legacy-eligible 4,504 (16.56%) | **0.292904** | 0.5: 50.00% / 0.94% (7 TP) |
| proxy-1.0.0 development, `development-receipt.json` | logistic / HistGB, same 5 | 2018-20 only (4,566) | 2020-22 issued 4,504 (3.26%) | 0.0602 / 0.0667 | 0.15 (selected here, optimistic) |
| proxy-1.0.0 benchmark, `benchmark-receipt.json` -> `report.candidates.logistic` | logistic | 2018-20 only | 2022-24 issued 4,513 (16.53%), **previously exposed** | **0.275247** | 0.15: 30.41% / 19.03%; 0.5: 27.08% / 1.74% |
| same -> `report.candidates.hist_gradient_boosting` | HistGB | 2018-20 only | same | **0.282794** | 0.15: 32.09% / 23.06%; 0.5: 31.82% / 1.88% |
| spatial bootstrap, `spatial-uncertainty/receipt.json` | tree minus logistic | - | same, 2 km / 5 km blocks | +0.0075 (CI -0.0085..+0.0228 / -0.0094..+0.0241) | - |

Constant (prevalence) AP references: 0.1656 (4,504 rows) and 0.1653 (4,513 rows).
The two holdouts differ in cohort rule (legacy eligibility vs issuance),
training periods and estimator, and the benchmark had already been seen. They
must not be read as a clean regression or improvement. No saved headline AP is
~0.19 or ~0.34: the nearest values are logistic recall 19.03%, 2018-20
prevalence 19.39%, and baseline fold-0 AP 0.3391 (one fold of five).

**Latest12December:106Modal tests passed; approved503 retry exhausted.**
Fresh frozen-source test2 passed8.65s/outbound0 after an earlier snapshot
handoff mismatch correctlyblocked execution. Live final-pair first range
returned503three times; stopped20.46s,3GET1HEAD,0completedpixelbytes.
23of24pairs preserved with unchanged hashes; no summary/scientificcompletion.
No active jobs, further retries, labels/fits/weights/B2writes/Git. Next scope
requires targeted service/download-path investigation, not wholebatchrestart.
Detailed evidence in docs/sentinel-joint-support-proposal.md and handoff.

**Latest: final-pair resume stopped onB2HTTP503;23pairs safelypreserved.**
92offline tests passed; only12.58MBread before49thGETfailed, not anotherfull
batch. Firstprobe succeeded,laterGETfailed. No scientificcompletion/training.
Backblaze-recommended bounded503backoff needs explicitexception to current
stop-any-error policy; proposal55.89MB/214GET/2HEADmaxnotimplemented/executed.
No activejobs, labels/fits/B2writes/Git. See joint-supportproposal for evidence.

**Latest12DecemberIST: reliability fixes verified; audit2stopped on B2HTTP503.**
80offline tests passed and live failure retained ServiceUnavailable cause and
23completepairs/276daily mask records. Final20240330pair remains unfinished;
no scientificjoint-support completion, no fitting/labelchanges. New targeted
resume proposal only50646331bytes/194GET/2HEAD, not another1.84GBbatch;
not yet approved/executed. All old evidence preserved, no activejobs.

**Latest: joint-support live audit FAILED, stopped without retry.**
77offline tests passed, but live final20240330reflectance decode returned
RasterioIOError/transport latch after566.48s,6872GET47HEAD,1799202829completed
bytes. Underlying transport status not captured; no cause guessed. Saved
failure receipt, no numeric mask/summary artifacts. Need first-cause logging,
durable scene checkpoints, tests and fresh exact rerun scope. Joint scientific
gate remains open; prior12caseDWcheckcomplete, labels/baseline unchanged.

**Joint-support preparation complete, live audit NOT started.**
35offline Modal tests passed0.93s,outbound0. Actualmaskpolicy bound to existing
configs/preprocessing.yaml;54pxhalo/50pxcore and fixed4dateprimarysupport.
Saved conservative range envelope verified:1837790536bytes/7019GET/48HEAD.
Separate B2approval and liveexecutor implementation/acceptance still required.
No newdata/weights/fits/writes/labels/Git. See sentinel-joint-support-proposal.md.

**Current: twelve-case DW observation sensitivity COMPLETE.**
93offline Modal tests passed; bounded eleven-case live batch and saved-result
review succeeded.0B2requests;669504newpixelbytes,6metadata/33thumbnail/33GET,
42.204sworker. All12cases2500commonpixels;10ppdisagreement0/12(2020-22),
2/12(2022-24). Four diagnostic dips persist in bothsets. Labels/baseline kept,
no citywideerror/cause/accuracygain claim. Fullresults and receipts:
docs/dw-observation-sensitivity-results.md. Actual joint Sentinel/SCL support,
reference/qualifiedclaim,real-imageacceptance/evaluation remain. Noactivejobs.

**Current11December2026 - One-cell paired-DW canary and threshold review complete.**
86acceptance/regression tests passed9.22s, zero outbound on Modal3.12.10.
Same tested image completed6metadata/3thumbnail/3pixelGET operations in8.197s,
60864pixelbytes;0newB2requests. Reused pinned boundary; all2500AOIpixels
supported across2020/22/24. Full/selected fractions=.5488/.702,.3748/.418,
.5164/.5056. Metadata stable,0count-mask disagreements. No fits or label changes.
Offline5checked threshold arithmetic confirms2022->2024 full+.1416 versus
selected+.0876 crosses different sides of10pp; one-cell diagnostic only.
2022dip persists under both sets; no physical cause/accuracy/80%claim.
Next: separately scoped11case expansion, then joint Sentinel/SCL support and
scientific image/model validation. Fullproject/D2 remains incomplete.

**Current11December2026 -84tests pass; live canary stopped before EE at CRS guard.**
Alias fix verified; transport tests now pass. Live boundary pin/version verified
but decoder rejected its legitimate projected EPSG32644 metadata. No pixels
or EE metadata attempted. CRS correction and real-boundary test implemented,
not retested. Planned resume reuses saved boundary, zero new B2 requests.
Scientific canary result/2022cause/modelgain remain unestablished.

**Current11December2026 - Canary implemented, offline guard correction pending tests.**
User approved exact one-cell/three-epoch scope. First Modal acceptance run:
71passed/13failed9.59s, zero outbound.13failures share the inList/listContains
serialized-function guard mismatch; no live submission or source read.
Narrow correction/assertion added, untested. Preserve failed attempt; next is
fresh test2, not training or repeated approval. No scientific-canary result yet.

**11December2026 - Paired pixel-statistic rules tested, canary scoped.**
16synthetic Modal tests passed0.22s, zero outbound. New diagnostics enforce
identical supports and stable temporal denominators, report ties/count-mask
differences and distinguish unscorable from zero growth. No live pixels/B2/fits.
One-case/three-epoch canary proposal in diagnosis spec; executor/transport/mask
tests still required before live. Neither2022cause nor modelgain established.

**Current11December2026 - Historical manifest review complete.**
Packaging corrected;113 affected tests passed1.68s on Modal3.12.10, zero
outbound. Same tested image completed3HEAD/3GET,11844verifiedbytes, zero errors
in2.297604199s. All three payloads match observed pins; schemas, grid, boundary
and raster-output bindings pass. Stored/current source lists equal: assets
33/32/31 and acquisitions33/32/29 by2020/22/24. Failed attempt preserved.
No pixel/weight download, fit, B2write, label replacement or Git publication.
Historical per-asset versions/pixel equality, matched-date sensitivity,
independent validation, real-image acceptance and redesigned model evaluation
remain open. No project80%or improvement claim. Older blocked notes below
describe superseded checkpoints, not the current manifest-review outcome.

**11 December2026 - Approved manifest review blocked at offline execution tests.**
Three-manifest read scope is now approved, NOT consumed. New execution wrapper
test1:78passed/31failed/4errors,2.30s,zero outbound. Older image omitted ee and
saved regression fixtures; no live job submitted and no B2 reads. Failure
preserved; follow standing stop-on-error rule, no automatic rerun. Fix packaging
and run fresh tests before live. Earlier87-test validator pass is still valid
for its own image/code only. Project has not reached an evidence-based80%.

**11 December 2026 - Historical manifest validator ready, live review pending.**
87 synthetic/affected regression tests passed on Modal3.12.10 in1.72s, zero
outbound. Checks observed payload pins, strict production schema, epoch/window,
grid/boundary/output bindings, counts and acquisition grouping. Reports source
membership differences; never infers historical pixel or algorithm equality.
No live manifests read, no B2/pixel/weight/model/Git mutations. Receipt
historical-manifest-tests-attempt-1.json, app ap-xka44LQwXDxpMQrPaHDfVJ.
This is engineering readiness, not a closed scientific stage or80%completion.

The earlier approximately65%figure is a rough deliverable estimate, not an
audited ratio or accuracy score. Do not increase it for test/code volume.
Before a defensible later-stage completion claim: finish historical provenance
review and matched-date sensitivity; resolve independent truth or explicitly
qualify proxy-only claims; accept real-image masks/dates/embeddings; execute
predeclared controlled model evaluation. Final product/report then follows the
measured outcome, including a negative result if improvement is not supported.

**11 December 2026 — Source acquisition metadata check complete.**
24/24 pass the exact source/product/spacecraft/orbit/tile invariants;122 affected
tests passed on Modal. Used23fresh L1C lookups plus one saved response, staying
within the24-source budget. Nine catalog-clock differences are recorded with
unknown cause. Historical pixel provenance, matched-date label sensitivity,
independent truth and redesigned evaluation remain open; no training improvement
or full-project completion claimed. Next: separately scoped11844-byte B2
manifest review, prepared but not executed. All baseline/evidence preserved.

**11 December 2026 — Catalog metadata stage complete, scientific D2 open.**
Nine monthly queries completed: 96 assets, 24/24 unique selected token candidates.
The 56 pre-execution tests, 10 offline evidence-review tests, and final broader
89-test affected-label suite passed on Modal. Old query outputs reproduced
exactly: all 12 negative results are explained by the narrow time filter.
No physical-lineage, 2022-cause or prediction-gain claim. Baseline/labels preserved.
Source lineage and later pixel/model execution remain separately gated.

**11 December2026 - D2 partial results verified, NOT stage/project completion.**
Latest33executor tests passed;10saved-reviewtests passed on Modal0outbound.
Discoveryauth-headerissuefixed/measured. Live2and3 eachmade25metadataattempts,
completed24selectedqueries thenfirst2020inventoryReadTimeout45s. Failedreceipts
preserved;live3retainsresponses. No seasonalinventories completed;no newpixel/
B2/weights/fits/Git. Exactmatches3/8,5/8,4/8 for2020/22/24;nomatchnotabsence.
NeedcanonicalL1C/DWidentity,eligibilityandseasonalprovenancebeforecomparison;
2022causeunresolved. D0/D1 complete; training/physicaltruth/evaluationgatesopen.

**11 December2026 - D2 metadata implementation, offline gate NOT passed.**
27 passed/2 failed on SDKgte serialization intoFilter.not; no outbound/EE/B2/
pixels/fits. Stopped, failure preserved. Explicit named-comparison correction
implemented with unchanged guard; new offline testattempt2 pending. No live
submission, D0/D1 unaffected,2022cause still unresolved. See bugs_and_fixes.

**11 December 2026 - D0 completed on Modal after verified ordering fix.**
90 targeted tests passed3.50s; one approved live audit reconciled6371cells,
25484cell-years,19113transitions and12742trajectoryrows.4HEAD/4GET,
1125075bytes verified,0errors/0writes/0fits; outputs saved and hash-verified.
Same4425legacycells reproduce growth18.58/3.14/16.54%; no cause/accuracy
claim. D0 internal structural+D1saved-observationdone; issuanceNULL,D2/D3,
realembeddingacceptance and predictive-evaluationgates remain open.
Next boundedD2metadata/matchingproposal; no new acquisition/training approved.

**11 December 2026 - D0 scope approved; live run NOT started.**
Guarded reader/output implementation reached Modal offline tests:
59 passed, 1 failed (4.09s). A deliberately null eligibility flag reaches
arithmetic before boolean validation. Stopped with evidence preserved;
required ordering fix and fresh passing test attempt remain. Zero B2 reads,
writes or fits. See bugs_and_fixes.md; D1 is complete, scientific gates open.

**11 December 2026 — D1 saved observation diagnosis completed on Modal.**
Validated288case-dates/48sources/36panel refs after32targeted tests passed.
Separated nonfinite/nodata support from mask rejection; no imagery rerun,
B2 reads, fits or label changes. New D0 strata/trajectory code synthetic tested,
but real25484/19113-row reconciliation needs proposed1125075-byte approval
and tested exact IO. No conclusion that missingness caused2022's label dip.

**11 December 2026 — native fix verified and C2a live decoder COMPLETE.**
Isolated four-case diagnosis identified unapproved-block read as native-abort
trigger. Fixed native callback exception boundary without relaxing limits or
upgrading dependencies; added child supervision and durable request accounting.
169 targeted tests passed3.46s (9 upstream fixture warnings). Approved live
probe decoded24 windows/12 cases:93,955,576bytes,359GET,2HEAD,75.64s,childexit0.
No weights/embeddings/fits/B2writes; immutable receipt and docs saved. Do not
rerun. AOI-mask/normalization/date-support, label diagnosis and evaluation remain.

**10 December 2026 — C2a synthetic tests stopped on native abort.**
Approved decoder-only implementation reached offline Modal testing, but
Rasterio/GDAL aborted at rasterio.open in a failure-path test (SIGABRT/134).
No complete pytest result; live B2 probe not submitted. App explicitly stopped;
job/reservation and separate observation preserved. No weights/fits/B2 writes.
Native failure containment/diagnosis is the next gate; C1/P1 remain complete.

**10 December 2026 - approved live P1 metadata preflight COMPLETE:**
136 targeted wrapper checks passed; live Modal run checked48 pinned sources,
read196608bytes via48GET/48HEAD,worker24.414s. No pixels/weights/fits/B2writes.
Create-only3-file source-lock/range-plan/receipt andjob preserved. Follow-up
saved-metadata review:8tests passed,noB2; full candidate2,034,136,392bytes/7768GET,
not yet authorized and decodercoverage unproven. Next proposed firstpair
decoder-only93,955,576bytes/359GET/2HEAD needs testedwrapper+separate approval.
AOI source, labeldiagnosis and model evaluation remain open;project not complete.

**10 December 2026 - P0 and P1 synthetic safety implementation verified:**
Fixture corrections closed with97 passing checks; added bounded metadata
reader/parser and pinned-reference48-source orchestration. Final Modal run
ap-AfDhJ6AN3Dl1qsnfHhWiPF:125 targeted tests passed0.41s,zero outbound/B2/
weights/data/fits. All failed/successful attempts retained. Not a full regression
rerun. P1 live wrapper/approval and real metadata execution remain pending;
C2 image inference and scientific label/evaluation gates remain uncompleted.
See docs/clay-real-image-pilot-proposal.md current status and exact scope.

**10December2026 - C1 compatibility COMPLETE:**
Approved attempt4 verified exact payload/SHA, restricted load, exact410-key
ignore policy and strict265-key Encoder. Six synthetic L4 forwards passed,
repeat diff0/single-batch max2.0266e-6; worker84.566s. Immutable receipt/summary
saved. No B2/project data/fits or Git writes. Real-image/label/accuracy validation
still open; next scope those pilots before fresh execution approval. No code
change, last tests731 regression/64 isolated. Preserve populated attempt4.

**10 December2026 - exact AWS CDN fix implemented and tested:**
Only us.aws.cdn.hf.co added, allowing both observed documented CDN routes.
731 Modal regression passed, one torch module skipped/two old warnings,35.73s;
isolated64 checks passed,4.13s,covering torch,zero outbound attempts. Safe
telemetry/exact410-key policy unchanged. Saved immutable test9/verification;
fresh attempt4 prepared, no real download/B2/data/GPU forward/fits/Git writes.
Actual C1 compatibility incomplete; exact new transfer scope awaits approval.

**10December2026 - live GET metadata diagnosis complete:**
One approved Modal request returned HTTP302 to us.aws.cdn.hf.co; shared guard
reports host_not_allowed. Official HF docs verify this hostname; current list
only includes the observed GCP CDN. No follow/body read/weights/GPU/B2/fits or
code change. Immutable receipt/sidecar/job preserved. Next exact AWS addition
and Modal tests require approval; full download remains separate.720/53 tests
unchanged; original attempt3 URL and actual real encoder inference unresolved.

**10December2026 - sanitized diagnostics and ranged-GET probe implemented/tested:**
14 new checks;720 Modal regression passed (one torch module skipped,two existing
warnings,35.06s); isolated53 passed,3.96s, covers torch, no network. Guard now
records exact safe reason/endpoint without signed data; hostlist unchanged.
Dry-run passed. Live CPU metadata probe awaits approval; no new weights/B2/data/
GPU inference/fits/Git writes. Prior attempt3's rejected URL remains unknown.

**10December2026 - approved attempt3 stopped at redirect guard:**
Reported body bytes0/forwards0/B2/project data/fits0; no retry. Exact410-key
reference/env/L4 prechecks passed. Rejected URL details unknown; cannot assert
which hostname/URL property triggered the guard. Receipt/job preserved; prior
attempt2 download/hash/content evidence remains valid. Next improve sanitized
diagnostics and propose initial-GET metadata check before any more full downloads.
No code changes; tests unchanged706/45. Real C1 GPU compatibility incomplete.

**10December2026 - exact ignored-key review/implementation complete:**
Pinned official source supports encoder-only separation. Permission bound to
exact410 names from attempt-2 hash-pinned receipt; unknown/missing keys still
stop.706 regression tests passed on Modal (one torch module skipped, two old
warnings,40.78s); isolated45 checks passed,5.59s, covering torch, no network.
No new weights/data/B2/forwards/fits/Git writes. Fresh attempt3 proposal ready,
but another transfer and real six-forward compatibility check need approval.

**10 December 2026 - approved attempt-2 verified checkpoint; review gate reached:**
Full5,158,764,629bytes and SHA matched. Restricted weights-only load passed;
265 encoder keys/shapes/dtypes/finite values matched C0. Recorded410 additional
keys (decoder65/proj2/teacher343); planned empty-unused-permissions gate stopped
before strict encoder load or inference. Immutable receipt/job preserved.
No forwards/B2/project data/fits/retries/Git writes. Next exact ignored-key
scientific/code review and policy proposal, not automatic re-download. Model
compatibility and accuracy unknown. Tests unchanged705 regression/38 isolated.

**10 December 2026 - exact-CDN fix complete, no weight transfer:**
Only us.gcp.cdn.hf.co added; 12 new security cases. Modal regression:705 passed,
one torch module skipped/two existing warnings,31.53s. Isolated suite:38 passed,
3.87s, covering torch, zero outbound attempts. Saved create-only verification;
fresh attempt-2 paths prepared. No real weights/B2/data/GPU inference/fits/Git
writes. Actual compatibility/accuracy unknown; fresh transfer approval needed.

**9 December 2026 - approved HEAD diagnosis completed:**
One Modal HEAD returned HTTPS us.gcp.cdn.hf.co:443. Official Hugging Face
model-download docs explicitly list this endpoint; current allowlist omits it.
Immutable receipt and documentation sidecar saved. No redirect follow, body
read, weights, GPU, B2, training, code change or Git writes. Proposed next:
approve exact-host fix and Modal tests; a new weight-transfer approval remains
separate. Last tests unchanged: 693 regression, prior 26 isolated C1 tests.

**9 December 2026 - redirect diagnostic prepared and verified, not executed live:**
15 new synthetic cases; Modal full regression 693 passed, one unchanged torch
module skipped, two existing warnings (44.59s). Dry-run passed without invoking
network worker. One HEAD-only CPU scope prepared; requires separate approval.
No real endpoint requests, weights/data/B2/fits, host expansion or Git writes.
Evidence and exact bounds: docs/clay-checkpoint-compatibility-proposal.md.

**9 December 2026 - approved C1 attempt stopped at redirect guard:**
Actual L4/driver and environment/schema prechecks passed, but a redirect URL
failed the explicit HTTPS host allowlist. App ap-V4PWDLxA72x4fMNtft1KTe.
Zero checkpoint body bytes/forwards/B2/data/fits reported; no retry. Failure
receipt/job/reservation preserved. Actual rejected host is unknown; metadata
diagnosis is proposed, not executed. No checkpoint compatibility or predictive
gain established. Last tests unchanged: 678 regression, 26 targeted on Modal.

**9 December 2026 - C1 executor implemented, transfer NOT executed:**
26 targeted synthetic tests passed on frozen Clay Modal environment (3.59s),
full regression 678 passed, one torch module skipped there but tested separately,
two existing warnings (29.77s). Pinned strict state/transfer/approval guards,
durable create-only job/receipt and bounded L4 runner implemented. Unknown
unused prefixes stop before inference. Startup/path/fixture errors documented
and corrected; failed attempts preserved. Zero real weights/data/B2/fits.
Next: explicit exact 5,158,764,629-byte scope approval, not training or imagery.
Evidence: `docs/clay-checkpoint-compatibility-proposal.md` current C1 section.

**9 December 2026 - C0 source environment passed:** 663 Modal regression tests;
tested isolated Clay source image with synthetic random encoder, finite output
[1,257,1024], all tokens ordered, no hidden requests or weights/data/B2 access.
Installed metadata overlay resolution saved separately; reuse tested image ID,
not raw inventory as pip lock. Real checkpoint/GPU compatibility remains pending.
See `docs/clay-checkpoint-compatibility-proposal.md`. No training or Git push.

**9 December 2026 - reconciliation increment complete:** 12 new synthetic
checks, full Modal regression **661 passed**, two existing warnings, 31.05 s.
Core evidence/label reconciliation preserves unsupported/negative cases and
rejects changed source endpoints/labels. Real-data diagnosis remains pending.
Prepared staged C0 environment / C1 checkpoint proposal; no checkpoint download,
imagery, B2 access, fitting or Git push. Dependency/image lock remains open.

**9 December 2026 - synthetic Clay adapter increment complete:** validator and
pure NumPy preparation helpers implemented; 18 new synthetic cases, full Modal
suite **649 passed**, two existing warnings, 39.88 seconds. App
`ap-mCmUvdeuCq3bDEwmmDnLPi`. No weights, imagery/B2, fitting or overwrite.
This establishes preprocessing checks only; encoder compatibility, label
diagnosis and predictive improvement remain unmeasured.

**9 December 2026 - redesign specification increment complete:** exact candidate
Clay checkpoint/code metadata, bands/normalization, 128-pixel native footprint,
mask/pooling policy, temporal cutoff, label-diagnosis stages, output schemas and
remaining execution gates documented in `docs/clay-compatibility-and-label-diagnosis.md`
and `configs/clay_redesign_spec.yaml`. Documentation/configuration only;
no scientific computation or tests run. Latest Modal regression remains 631.
Payload/code compatibility and independent physical validation remain unresolved.

**Latest - spatial uncertainty complete, 8 December 2026:** 631 tests passed;
2,000 paired bootstrap draws at 2 km and 5 km, saved per-block errors, no B2
access or fits. AP superiority not established (both intervals include zero);
recall advantage is scale-sensitive. Phase 8 remains paused. Diagnose temporal
label-rate shift and feature/label errors next; no new training is authorized
by these diagnostic results. See `docs/forecast-refinement-contract.md`.

**Latest - frozen benchmark complete, 8 December 2026:** 628 Modal tests passed;
inference only, no B2 writes, 4,513 rows / 746 positive proxy labels. Trees at
frozen 0.15: precision 32.09%, recall 23.06%; logistic 30.41% / 19.03%.
Observed AP gain 0.007547 is not significance-tested. Tree misses 574 positives
and has worse Brier than the constant reference: no deployment, Phase 8 paused.
See `docs/forecast-refinement-contract.md`; pending benchmark notes below are
historical. Next gate: spatial uncertainty and error/temporal-shift diagnosis.

**Latest - 8 December 2026:** bounded proxy development experiment complete on
Modal: 2 fits, 4,566 training and 4,504 development rows; 627 tests passed.
Tree AP 0.066702 versus logistic 0.060212, but selected tree cutoff 0.15 yields
38 TP / 480 FP (7.34% precision, 25.85% recall). Not deployment-ready.
Selection and estimators saved; benchmark scoring is still pending. No B2
writes or Git publication. Phase 8 remains paused. Full evidence and caveats:
[executed comparison](../docs/forecast-refinement-contract.md).
The checkpoints below are historical.

**Latest, 7 December 2026:** individual-date review completed and documented:
36 panels inspected, 288 cell-date records, 1,837,790,536 read bytes, 7,019 range
GETs, 617 tests passed; no B2 writes or fitting. Saved outputs are in
`results/scientific_design_review/review-1.4.1/`. Scientific label validation
remains unresolved; training stays paused. See
[final date-level findings](../docs/sentinel-individual-date-review.md).
The composite checkpoint below is earlier history.

**Current checkpoint — 7 December 2026:** corrected Modal image review and all
12 diagnostic panels are complete. **602 tests passed** (two existing warnings);
all 36 cell-year checks passed. The run read exactly **350,145,520 bytes** in
1,339 requests, with zero B2 writes or model fits. TIFF-derived allowed-block
planning and plain-JSON failure handling resolved the earlier execution failure.
Four reversal cases remain scientifically unresolved; Phase 8 remains paused.
Earlier failed-run/pending-review statements below are historical, superseded by
the [completed findings and next scientific gate](../docs/sentinel-image-review-findings.md). No relabelling or Git
publication occurred.

**Read after [`tracking.md`](tracking.md).** This is the live status table against the 12 phases defined in
[`../plan.md`](../plan.md). Update the Status / Parts-done / Gate columns as work happens — this table is
the fastest way for a new session to see exactly where things stand.

Statuses: `Not started` / `In progress` / `Blocked` / `Gate pending` / `Complete`.

Latest patch attempt: 588 tests passed; real run stopped at 256 MiB range ceiling.
No completed panels or interpretation. Correct compressed-tile sizing and failure
receipts before retry; no retry has occurred. Metadata completion below is unchanged.

Latest scientific-review step (6 December 2026): approved image-review metadata
plan complete, 574 tests passed, 3,987,644 bytes read on Modal with no raster reads,
B2 writes or fits. Twelve diagnostic/comparison cells selected; acquisition date
sets compared. See `docs/sentinel-image-review-proposal.md`. Next is separately
bounded raster inspection; Phase 8 remains paused and baseline unchanged.

| Phase | Title | Status | Parts done | Phase Gate confirmed? |
|---|---|---|---|---|
| Research C1 | Frozen Clay checkpoint compatibility | Complete: verified real checkpoint,strict load,six L4 synthetic forwards | C0/C1 complete | Engineering gate only; real-image/label/predictive validation unapproved/unresolved |
| 0 | Project scaffolding & environment | Gate pending | 5/5 | No |
| 1 | Study boundary & configuration | Complete | 2/2 | **Yes** — boundary visual confirmed by user 2026-10-10 (`phase1_boundary_check.png`); Part 1.2 configs are plain config files with no separate visual gate per plan.md |
| 2 | B2 inventory, reconciliation & acquisition | Complete | 6/6 | **Yes** — A1–A5 all confirmed 2026-10-10; nothing deleted/overwritten anywhere throughout |
| 3 | Advanced Sentinel-2 preprocessing | Complete | 8/8 | Yes — user approved review evidence and the affected-index-only outlier exclusion rule on 2026-11-10; originals remain unchanged |
| 4 | Grid construction & feature aggregation | Complete | 4/4 | Yes — 25,484-row assembled feature table validated under contract 4.4.0 |
| 5 | Label generation | Complete | 3/3 | **Yes** — 5%/10%/20% sensitivity reviewed; user confirmed 10 percentage points on 2026-11-14 |
| 6 | Dataset assembly & split | Complete | 4/4 | Yes — user accepted documented qualifications in the approved Part 7.2 proposal on 2026-12-02 |
| 7 | Baseline model (E1) | Gate pending | 2/2 | No — technically complete; weak holdout detection and calibration require review |
| 8 | Multimodal models & ablation (E2–E4) | Not started | 0/3 | No |
| 9 | Explainability (SHAP) | Not started | 0/3 | No |
| 10 | 2030 prediction & Infrastructure Pressure Index | Not started | 0/3 | No |
| 11 | Final report, reproducibility & documentation | Not started | 0/3 | No |

## Current position (detail)

- **Cell-evidence audit complete (2026-12-06):** 547 Modal tests passed; run
  `ap-WXZvEkLRhbmQZMJCZr43pG` verified four objects/1,125,075 bytes, zero writes/fits.
  Receipt 616,854 bytes under audit-1.1.0. The 2022 decline occurs in both modal
  fraction and built probability; observation counts alone do not explain it.
  See `docs/sentinel-cell-evidence-audit-proposal.md` for evidence and limitations.
  Next: bounded stored-image/provenance inspection. Training remains scientifically pending.

- **Latest direction:** user redirected research to stored Sentinel evidence and
  requested Astra review. `docs/sentinel-research-roadmap.md` orders cell-level
  probability/support audit, targeted image inspection, forecast-contract review
  and conditional model comparison. External imagery search deferred. This update
  is research structure only; no new Modal/B2 run or training.

- **Reference-source discovery (2026-12-03):** official Bhoonidhi/Bhuvan,
  Airbus, NICFI, Google Earth and Landsat routes reviewed. No exact-AOI scene/date
  inventory obtained; text browsing cannot operate Bhoonidhi's interactive search,
  and Airbus archive API needs authenticated access. No Modal/B2/image run.
  Source gate remains open, not “no imagery exists”; see
  `docs/reference-imagery-source-discovery.md`. Do not resume training.

- **Scientific review Step 2 design prepared (2026-12-03):** see
  `docs/reference-label-validation-protocol.md`. Proposed 60-transition probability
  feasibility pilot plus separate reversal diagnostics; no sample drawn, imagery
  downloaded, B2 accessed or models fitted. Independent dated reference availability,
  usage rights and qualified human interpretation remain gates. Phase 8 stays held.

- **Scientific design reopened (2026-12-03), priority before Phase 8:** user rejected
  treating 0.94% recall as an adequate solution. Approved a staged label/feature/time
  audit and explicitly approved a 4,773,624-byte read-only transfer for Step 1.
  Step 1 completed in `ap-NVmI9KuQZszmDjh9WV8uoD`, zero fits/writes, ten objects,
  4,773,624 bytes. The 56,173-byte receipt preserves baseline identity and reports
  167 drop/rebound candidates, persistent fixed-cohort rate variation, redundant
  predictors and the 275-day OSM/March-cutoff mismatch. Regression: 520 passed,
  one existing warning, 14.40 s. No label/feature/threshold changes. Reference imagery
  was not inspected; label correctness remains open. Design independent reference
  validation next, not model comparisons. See `docs/scientific-design-review.md`.

- **Part 7.2 technically complete, gate pending (2026-12-02):** user approved the exact six-fit,
  seven-object, 16 MiB-capped proposal and Phase 6 qualifications with "approve 7.2".
  Final Modal regression `ap-ehLERZQR8nDmWLTwqpdPjM`: 503 passed, one existing warning.
  Preflight `ap-T2MX5gFlWEVer2WkVAHXDY` passed with 756,648 bytes read, no holdout payload,
  zero fits and zero writes; reconstructed all five frozen buffered folds.
  Production `ap-rcxkdUeqvdPlKGdEN8TRvi` published seven exact-version-verified objects,
  441,432 bytes. Review `ap-IwzpfHVfUIAmNve6c72HwK` passed with zero writes/refits/unpickling.
  Holdout AP 0.2929, ROC 0.7084, F1 0.0184, recall 0.94% (7/746), Brier 0.1450
  versus constant reference 0.1409. Accuracy 83.44% equals always predicting no growth.
  No holdout-driven threshold adjustment; no Phase 8 run. Do not retry/refit a reserved run.
  See `docs/phase-7.2-baseline.md` and `results/phase7/contract-7.2.0/`.

- **Phase 7.1 framework (2026-12-02):** fold-local scaling, strict feature/split guards,
  temporal evaluation without refitting, training-only reference baselines, per-transition
  and pooled OOF metrics, calibration diagnostics and exclusive model-bundle saving are
  implemented. Only synthetic test data are fitted on Modal. The first lint issue was fixed;
  final run `ap-4pUrBk203amvXSCm7aAjWz` passed 489 tests in 16.70 seconds, with the
  one existing synthetic all-NaN warning. Part 7.1 is complete, including temporal test coverage.
  No production training, B2 writes or Git publication occurred in this part.
  See `docs/phase-7.1-framework.md`.

- **Phase 6 complete; user gate accepted in the Part 7.2 approval (2026-12-02):** reference-epoch leakage checks,
  temporal split, five contiguous buffered spatial folds and four nested feature sets are published
  under contract 6.0.0. Each experiment has 9,053 training and 4,504 holdout rows; zero extra
  feature drops. All 18 new B2 objects (4,552,718 bytes) passed exact-version readback; independent
  recomputation in `ap-TdS48w1ZQ5grVhMEZwGvej` passed with zero writes. Final Modal suite
  `ap-cPUbUqdWS48joKQqQu5ltS`: 454 passed, one existing warning. Source-vintage, within-year
  alignment and inherited cohort qualifications are retained in `docs/phase-6-completion.md`.
  No training occurred during Phase 6; Part 7.2 later fitted the baseline. The first equal-height spatial partition failed balance checks before
  publication; training-count-balanced whole-block bands fixed it without relaxing the gates.

- **Infrastructure migration verified 2026-11-04:** project version 0.2.0 uses Modal as the only
  compute/test plane and Backblaze B2 as the only persistent runtime store. Modal Python 3.12.10,
  geospatial imports and normalized B2 secret presence were verified remotely. Full regression:
  **211/211 passed in Modal (4.23 s)**. No B2 objects were accessed or changed.
- **Part 3.1 complete and confirmed (2026-11-04):** complete real inventory processed in Modal; 280 raw
  archives catalogued; all four epochs have complete L2A coverage of required tile `T44QQE`; outputs
  written and size-verified under `vizag-geoai/v2/`; 219/219 tests pass remotely. User explicitly
  confirmed epochs `[2018, 2020, 2022, 2024]`.
- **Part 3.2 complete and confirmed (2026-11-04):** 56 complete dry-season L2A scenes triaged from B2
  using SCL windows only; 32 selected (8 per epoch). Mean usable coverage: 2018=98.70%, 2020=96.98%,
  2022=85.49%, 2024=71.70%. Cloud/shadow rates are low, but 2022/2024 contain partial-coverage nodata
  (13.56%/27.82% mean). User approved the selection with this limitation recorded; Phase 3.5 must inspect
  `valid_obs_count` and halt if combined coverage is inadequate.
- **Part 3.3 complete (2026-11-05):** all 32 selected scenes were extracted to 64 immutable
  contract-3.3.2 COGs. The verified 32-row manifest is 34,713 bytes with SHA-256
  `9168f92fb3ed33694c06b643e9d8a533899206cd8bf0a77633ed93955e8ebe6e`. Final audit found
  32 complete pairs and zero partial pairs; no existing COG was overwritten.
- **Part 3.4 complete (2026-11-05):** configurable in-memory SCL masks use classes 4/5/6/7 as valid,
  conservatively exclude class 2, and dilate cloud/shadow classes by a circular 2 pixels. Read-only
  validation scanned all 32 SCL COGs (24,659,693 compressed bytes), found zero unknown values, and measured
  epoch valid fractions 98.07%/96.47%/85.08%/71.44%.
- **Part 3.5 complete (2026-11-06):** approved threshold is 4 valid observations with at least 99% AOI
  coverage. Four six-band median composites and four count rasters were published as immutable
  contract-3.5.0 strict COGs (1,468,221,549 bytes total). Independent read-only audit streamed and matched
  every SHA-256, confirmed one version per key, validated schema/grid/provenance, and proved pixel-level
  agreement between count ≥4 and composite validity. Coverage: 2018=99.6693%, 2020=99.9107%,
  2022=99.7986%, 2024=99.3729%.
- **Part 3.6 production complete (2026-11-10):** user approved the workload; full Modal suite
  **295 passed, one existing warning**. Downloaded and byte-hashed the four audited composites
  (1,465,909,833 bytes), created 20 immutable index COGs (1,309,726,569 bytes), downloaded the exact
  published versions and verified hashes, strict COGs, grids/provenance and every index pixel.
  Created one 17,788-byte manifest with SHA-256
  `4fb908c22737c7fc8de60f6ac4a36a5522d3d1e538b1bc330e8b4bb951dd0fcb` after all four audits.
  Range QC remains open: 2018 has rare extreme finite values; 2022 has 12 slight outliers each in
  NDVI/NDBI/NDWI. Preserved and reported, not clipped; review before features/models. Evidence:
  `results/phase3/indices_validation.md` and `.json`.
- **Part 3.7 read-only audit approved and completed (2026-11-10):** source-based Modal launch
  works on remote Python 3.12.10; full regression **315 passed**, one existing warning.
  Verified presence/size/version identities for all 92 expected rasters (13,419,102,871 bytes),
  SHA metadata for 28 composite/count/index rasters, and full hashes of both critical manifests
  (52,501 bytes read). V2 contains 100 objects/versions, 13,794,986,005 bytes, no delete markers.
  Two older pilot rasters are preserved. No raster payload read, B2 write, eviction or Git mutation.
  Evidence: `results/phase3/storage_report.md` and `storage_audit.json`.
- **Part 3.7 publication complete (2026-11-10):** user explicitly approved the exact transfer.
  Full regression **338 passed**, one existing warning. Rechecked the 94 existing references
  against the approved snapshot, then published 16 frozen snapshots (122,487 bytes) and the
  completion manifest last (41,766 bytes). All 17 exact-version read-back/hash checks passed;
  total new payload **164,253 bytes**, below the approved 188,023-byte cap. V2 now contains
  117 current objects/versions, 13,795,150,258 bytes, zero delete markers. All 92 production
  rasters unchanged; no raster payload transfer, overwrite, deletion or Git mutation.
  Eviction was not required. Evidence: `results/phase3/archive_completion.md` and `.json`.
- **Phase 3 gate evidence generated and verified (2026-11-10):** approved source-based Modal
  run `ap-TzE1Q1IpjSls5mOpRKwUU0` completed successfully; full regression **357 passed**, one
  existing warning. Read/hash checked all 28 pinned raster versions, recomputed native formula,
  mask/range/coverage statistics, and matched all prior index counts. Four figures plus three
  review reports and a final manifest were published and exact-version verified, then saved
  locally without overwrite. Input 2,778,034,701 bytes; new output 5,389,770 bytes;
  stored/readback/viewing payload 16,169,310 bytes, within the approved 48 MiB cap.
  Unique outlier pixels: 2018=11,378; 2020=0; 2022=12; 2024=0. Every flagged ratio has a negative
  term; largest 2018 excursions have strong denominator cancellation. Original rasters unchanged.
  Evidence: `results/phase3/gate_review_summary.md`, `review.md`, four `qc_<epoch>.png` files,
  `range_review.json`/`.csv`, `gate_review_receipt.json` and `phase3_gate_review.v1.json`.
- **Phase 3 gate approved (2026-11-10):** user approved the review evidence, then explicitly
  approved affected-index-only exclusion of already-flagged out-of-range values from future
  feature means. Preserve original COGs, carry per-cell exclusions/support counts, keep empty
  means missing; do not clip or drop whole cells automatically. Policy recorded separately
  in `configs/feature_aggregation.yaml`; Part 4.2 later implemented the rule. Final review
  approved >=50% per-index/per-epoch support plus valid terrain; this is a data-eligibility
  policy, not a promise of prediction accuracy.
- **Part 4.1 complete and visually approved (2026-11-11):** Modal Python 3.12.10 restored and
  hash-verified the pinned 32,768-byte boundary, built 6,371 fixed 500 m squares (5,912 full and
  459 edge), and validated stable IDs, exact dimensions, EPSG:4326 interchange, zero AOI gap and
  zero overlap. Four create-only B2 outputs totaling 2,936,091 bytes were exact-version/read-back/
  hash verified. Full Modal suite: 367 passed, one existing warning. The user approved the preview.
  Part 4.2 subsequently started under separately approved guarded units.
- **Part 4.2a source preflight complete (2026-11-11):** 371 Modal tests passed, then the
  metadata-only job read 52,147 bytes across three pinned small objects and pinned all 20 index
  COGs plus both DEM object versions. Raster payload reads=0 and B2 writes=0. The two legacy DEM
  uploads have correct single-version sizes (46,382,829 bytes combined) but no SHA-256 metadata.
  The later approved version-pinned DEM gate passed; this preflight remains historical evidence.
- **Part 4.2 DEM gate and satellite pilot passed (2026-11-11):** the corrected half-pixel-aligned
  DEM contract passed exact-version hashes, strict COG/schema/seam checks and all 25,920,000 pixels
  with zero B2 writes (`ap-XtNy5uLjfsykXJySgzFpbI`). The aggregation core then passed 381 Modal
  tests. A create-only 2024 NDVI pilot (`ap-ESKgft4wckfIBJXclDGxns`) retained all 6,371 grid rows,
  reconciled 15,353,996 AOI candidates, 15,257,709 usable and 96,287 nodata pixels, and found zero
  out-of-range values. Three tiny edge cells have no 10 m pixel centre and remain missing. This
  was a historical pilot gate; the subsequent full batch and policy review completed successfully.
- **Part 4.2 complete (2026-11-11):** corrected full batch `ap-Dz1CfM1F43J7c3bAnkHkcH`
  produced 25,484 satellite rows and 6,371 terrain rows. Six create-only outputs totaling
  3,308,109 bytes were exact-version hash/read-back verified with the manifest last. Read-only
  review `ap-wKjNJgIpGetKO9w1nqLs01` revalidated all outputs and the support map. Approved
  eligibility is >=50% usable support for every required index/epoch plus valid elevation/slope,
  retaining 6,355 cells across all epochs while preserving every evidence row.
- **Part 4.3 complete (2026-11-12):** official WorldPop Global2 R2025A rasters and authentic
  ohsome API v2 historical OSM snapshots were acquired for 2018/2020/2022/2024. Final Modal
  aggregation `ap-jA33oh65sIRu9Q8hSSTujJ` produced 25,484 unique rows for all 6,371 cells and four
  epochs with no missing, non-finite or negative metrics. Contract 4.3.1 supersedes the preserved
  4.3.0 table after review replaced unstable tiny-edge road-density denominators with the fixed
  0.25 km² analysis-cell denominator and retained `aoi_fraction`. Full regression: 402 passed,
  one existing warning.
- **Part 4.4 technically complete; Phase 4 gate presented (2026-11-12):** corrected Modal production run
  `ap-oVzU63TWtILbwHolnRgNCk` assembled the pinned Part 4.2 and 4.3.1 sources into 25,484
  unique rows, 69 columns, 6,371 cells and four epochs. It retained 6,355 eligible and 16
  explicitly ineligible cells. The first attempt stopped before writing because the validator
  rejected legitimate zero-support source nulls; the corrected fail-closed rule accepts them
  only when support is zero and the row is ineligible, with no imputation or row deletion.
  Four create-only B2 objects totaling 3,832,563 bytes were exact-version/read-back/hash
  verified with the manifest last. Leakage-safe growth uses only the immediately preceding
  epoch. Full Modal regression: 405 passed, one existing warning.
- **Part 5.1 source preflight passed (2026-11-12):** read-only Modal run
  `ap-dU3AeibKf2cToxvrFA9dBU` pinned all 20 approved index COGs (1,309,726,569
  bytes) and the single 39,539,634-byte WorldCover 2021 v200 object with zero
  pixel reads and zero B2 writes. WorldCover lacks SHA-256 metadata, so its exact
  version must be payload-hashed in the bounded header/pixel pilot. The 2021 map
  will cross-check bracketing 2020/2022 classifications and will not be represented
  as two dated references. Full Modal regression: 407 passed, one existing warning.
- **Part 5.1 fixed-rule scientific pilot failed safely (2026-11-12):** full-pixel
  Modal run `ap-RPrppXevOdvK4JnsyhgOpE` evaluated 30 multi-index rules against the
  2021 WorldCover built class for both bracketing epochs. The best rule reached only
  0.564/0.567 balanced accuracy, 0.227/0.234 F1 and 0.148/0.152 recall in 2020/2022,
  predicting about 3.3% built versus WorldCover's 11.0%. This systematic undercount
  fails the label-quality gate. The run wrote zero B2 objects; no classification or
  labels were published, and Parts 5.2/5.3 remain unstarted. A time-aware validated
  reference/classifier is required before Part 5.1 can complete.
- **Part 5.1 Dynamic World design and access gate passed (2026-11-12/13):** primary-source
  review selected `GOOGLE/DYNAMICWORLD/V1` as one time-aware label source, with WorldCover/GHSL
  restricted to independent audits. Earth Engine project `vizag-geoai-ee-20261112` is registered
  non-commercially. Metadata planning found 118 exact `T44QQE` observations across the four
  January-March windows and 100% AOI coverage; sampled per-pixel valid-count minima were 5-6.
  Exact matching to the eight Phase 3 scenes was abandoned after authentic Dynamic World gaps
  proved that one-to-one substitution was invalid.
- **Part 5.1 least-privilege download correction (2026-11-13):** the first pilot stopped before
  writes because `roles/earthengine.viewer` lacks `earthengine.thumbnails.create`. Instead of
  granting broad Writer access, custom role `vizagEarthEngineThumbnailCreator` contains only that
  permission. A 64x64 Modal probe returned 4,096 valid pixels with zero B2 access and zero exports.
- **Part 5.1 2022 Dynamic World pilot published (2026-11-13):** Modal run
  `ap-wLyycPqfUrxigh2z2o9EyH` composed 32 equal-weight acquisitions and published three strict,
  create-only COGs plus a manifest under `vizag-geoai/v2/labels/dynamic_world/contract-5.1.0/2022/`.
  All 31,776,122 pixels are valid; valid count is 5-32 (mean 15.574); built median is
  0.01657-0.77745 and temporal standard deviation 0.00023-0.30727. A prior attempt exposed a
  two-band/2D-mask QC indexing bug before publication; the tested helper fix raised the suite to
  414 passed, one known warning. No object was written by either failed attempt.
- **Part 5.1 pilot scientific review requires a spatial gate (2026-11-13):** read-only run
  `ap-5U2xu4joBNHGe8oBrYRHrH` measured an 11.859% Dynamic World mode-built fraction. The explicitly
  non-authoritative WorldCover 2021 audit achieved 0.916 balanced accuracy, 0.902 recall, 0.451
  precision and 0.602 F1. The next action is deterministic stratified spatial review. The
  2018/2020/2024 batch, cell fractions, Phase 5.2 and Phase 5.3 remain unstarted.
- **Part 5.1 completed under corrected AOI contract (2026-11-14):** visual review exposed that
  contract 5.1.0 had treated the full rectangular raster extent as valid. It remains preserved as
  superseded evidence. Contract 5.1.1 applies the hash/version-pinned buffered GVMC boundary and
  produced strict COGs for 2018/2020/2022/2024 with exactly 15,353,996 valid AOI pixels each,
  zero outside-valid pixels and minimum observation support 5–6. Read-only four-epoch audit
  `ap-odelFIugTPNraCSkdvsevv` passed. Cell aggregation run `ap-wVbMjqtgogtCFq4dh6e9A6`
  published a 25,484-row table, summary and manifest, preserving all 6,371 cells; three sub-pixel
  boundary slivers are explicitly unsupported rather than dropped or fabricated. Exact-version
  review `ap-UIhfWQiQ18QWOb2OEsEJa4` passed. Modal regression: 422 passed, one known warning.
- **Part 5.2 complete (2026-11-14):** contract 5.2.0 preserves 19,113 rows across all 6,371
  cells and three transitions. Endpoint-only deltas, missing-evidence, analysis-eligibility,
  already-built and majority-water exclusions passed exact-version scientific review. The
  2022–2024 transition remains isolated as temporal holdout. Regression: 431 passed.
- **Part 5.3 complete and gate-approved (2026-11-14):** contract 5.3.0 contains 57,339 rows
  spanning 5%, 10% and 20% thresholds. Nested positive sets, class balance and label changes
  were independently recomputed. The user explicitly confirmed the predeclared 10-percentage-point
  primary threshold. Regression: 436 passed; Phase 6 is next.
- **Part 3.3.1 validation history (2026-11-04):** accuracy-first float32 reflectance plus separate SCL
  COG design approved. Complete read-only Modal metadata/header scan passed for all 32 scenes and 224
  required assets. Baselines are 04.00/05.00/05.10; every required offset mapping and frozen grid invariant
  passed. JP2 nodata tags are unset, so pixel-level nodata semantics are the next mandatory validation gate.
  Pixel validation is now complete: per-band DN=0 must be masked before radiometry/resampling and combined
  with (not replaced by) the SCL mask. All 32 scenes completed via preemption-resilient epoch units; 235 tests pass.
  Persisted nodata `-9999.0` is approved and the fail-closed metadata-driven conversion is implemented;
  real-pixel statistics now pass across all 32 scenes and mixed baselines with stable cross-epoch scaling.
  Rare out-of-nominal values are recorded, not clipped. 242/242 tests pass; no extraction output yet.
  Spatial/resampling validation also passed all 32 scenes: exact window equivalence, one frozen 10 m grid,
  nodata-safe bilinear SWIR, and class-safe nearest SCL. 247/247 tests pass. Part 3.3.1 contract validation is complete.
  The one-scene 2018 pilot COG pair is now remotely validated after resuming at the final checkpoint without
  overwrite: reflectance 375,165,086 bytes and SCL 481,974 bytes. The GDAL `.tif` VSI allowlist omission is
  fixed with regression coverage; 249/249 Modal tests pass. Batch extraction of the remaining scenes has not started.
  The subsequent read-only batch preflight passed: all 32 source archives exist (26,094,806,854 bytes total),
  output pairs are 1 complete / 31 absent / 0 partial, and the extraction manifest does not yet exist.
  Batch planning and overwrite-safety checks are covered by 257/257 passing Modal tests. Awaiting separate
  approval before any extraction output or manifest is written.
- **Plan gap flagged:** `plan.md`'s Phase 0 "Test cases" list doesn't name any test for `validation.py`
  (only logging's test is named), even though `validation.py` is an explicit Part 0.3 deliverable reused by
  every later phase. Wrote 18 tests for it anyway rather than leaving shared assertions untested — see
  `changelog.md`. Not treated as a plan deviation requiring a stop, since it's purely additive.

## Per-part log

As each part is implemented, add a row here (most recent first) with a one-line result. Full narrative
detail (what broke, what was decided) belongs in [`changelog.md`](changelog.md) and
[`bugs_and_fixes.md`](bugs_and_fixes.md); this table stays terse and scannable.

| Part | Date completed | Tests passing? | One-line result |
|---|---|---|---|
| 5.3 | 2026-11-14 | 436 passed, one existing warning in Modal | Validated 57,339 sensitivity rows at 5%/10%/20%; user confirmed 10 percentage points as primary and closed the Phase 5 gate. |
| 6.1 | 2026-12-02 | 454 passed, one existing warning in Modal | Explicit predictor allowlists, start-epoch joins and per-feature provenance checks; zero reference-epoch violations. Historical publication-time availability is not established; qualifications retained. |
| 6.2 | 2026-12-02 | Same final suite; exact-version review passed | 9,053 training and 4,504 temporal-holdout rows per experiment; 2022–2024 stays outside training/CV; no overlapping transition keys. |
| 6.3 | 2026-12-02 | Same final suite; exact-version review passed | Five contiguous 2 km block folds, training-count-balanced northing bands, 500 m buffer, zero cell overlap; validation-size ratio 1.2212. Initial equal-height rejection documented and fixed without relaxing gates. |
| 6.4 | 2026-12-02 | Same final suite; independent scientific review passed | E1/E2/E3/E4 have 5/7/11/13 predictors and 13,557 rows each; 18 create-only B2 outputs, 4,552,718 bytes, manifest last. User gate remains pending. |
| 5.2 | 2026-11-14 | 431 passed, one existing warning in Modal | Published and independently reviewed 19,113 leakage-safe cell-transition rows with auditable exclusions and a separate temporal holdout. |
| 5.1 | 2026-11-14 | 422 passed, one existing warning in Modal | Four AOI-masked Dynamic World epochs and a hash/version-pinned 25,484-row cell-year evidence table passed final scientific review; all 6,371 cells retained, three zero-pixel boundary slivers explicitly unsupported. |
| 3.6 | 2026-11-10 | 295 passed, one existing warning in Modal | Published and independently byte/pixel-audited 20 index COGs plus a verified manifest. Finite 2018 extremes and 12 slight 2022 outliers per affected index flagged for scientific review before downstream use. |
| 3.5 | 2026-11-06 | Latest user-supplied regression `ExitCode.OK`, one warning; count omitted in excerpt; independent audit passed | Four contract-3.5.0 epoch composites plus count rasters passed strict COG, streamed hash, single-version, coverage and pixel-validity gates. |
| 3.4 | 2026-11-05 | 266/266 passing in Modal | Configurable SCL validity and 20 m cloud/shadow dilation validated read-only across all 32 SCL COGs; zero unknown classes and no B2 writes. |
| 3.3 | 2026-11-05 | 260/260 passing in Modal | Extracted and validated 32 reflectance/SCL pairs under immutable contract-3.3.2 paths; published and audited a 32-row SHA-256-identified manifest without overwriting existing outputs. |
| 3.2 | 2026-11-04 | 226/226 passing in Modal | 56 complete real dry-season scenes triaged with SCL-only windows; 32 selected (8/epoch) and user-approved. Very low cloud/shadow, but partial-coverage nodata recorded for 2022 (13.56%) and 2024 (27.82%); Phase 3.5 valid-observation gate is mandatory. |
| 3.1 | 2026-11-04 | 219/219 passing in Modal | Full real B2 inventory parsed into a 280-scene catalogue. Required-tile L2A candidates: 2018=19, 2020=22, 2022=21, 2024=24; no L1C-only epochs, gaps or duplicates. Two new v0.2 B2 outputs written and verified. User confirmed epochs `[2018, 2020, 2022, 2024]`. |
| 0.1 | 2026-09-29 | N/A (no tests specified for this part; verified by `git status` clean + `pyproject.toml` valid) | Repo init: `pyproject.toml` (Python 3.11–3.12, Part-0.1 core libs pinned), `.gitignore` (secrets, data/, models/, predictions/, logs/, Studio env noise), `git init` + GitHub remote (`origin`) wired via a repo-scoped SSH deploy key. |
| 0.2 | 2026-09-29 | 10/10 passing (`pytest tests/`) | `configs/paths.yaml` (every path from `plan.md` Section 1) + `src/utils/io.py`: `find_repo_root()` (cwd-independent), `load_config()`, `resolve_path()`, `ConfigError`, and `find_duplicate_paths()` for the "two keys, one path" edge case (warns, doesn't fail). Added `tests/unit/test_io.py` and the Phase-0-mandated `tests/unit/test_no_hardcoded_paths.py` lint test (includes a self-check that the detector isn't vacuous). Installed `pytest`+`pyyaml`; added `pyyaml` to `pyproject.toml`. |
| 0.3 | 2026-09-29 | 32/32 passing (`pytest tests/`) | `src/utils/logging.py`: `get_run_logger(phase, run_timestamp=...)` → append-safe `logs/<phase>_<timestamp>.log`. `src/utils/validation.py`: `assert_crs`, `assert_bounds_within`, `assert_no_nan`, `assert_nodata_consistent` (two-directional — catches both "nodata not masked" and "valid pixel misread as nodata"), all raising `ValidationError`. Refined `test_no_hardcoded_paths` to exempt only the literal *argument inside* a `resolve_path(...)` call (was about to false-positive on `resolve_path("logs")` since the dotted key and the path happen to be spelled the same). Credential-redaction in the logger is deliberately deferred to Part 0.4 (that's where `plan.md` places its edge case/test, and no secret ever flows through logging yet). |
| 0.4 | 2026-10-10 | 48/48 passing (`pytest tests/`) | Installed full geospatial stack (rasterio/GDAL incl. JP2OpenJPEG — verified via a real lossless write+read round-trip, not just a static driver-table check; rioxarray, dask, geopandas, pyarrow, rio-cogeo) + boto3/python-dotenv; resolved a numpy2 dependency conflict across the whole stack (see `bugs_and_fixes.md`) and updated `pyproject.toml` pins to match. Confirmed B2 connectivity end-to-end (bucket `satilliate-images`, endpoint `s3.us-east-005.backblazeb2.com`, read scope). New: `src/utils/env_check.py` (`check_jp2_driver_available`, `check_b2_credentials_present`, `NoCredentialsError`/`MissingDriverError`/`AuthFailedError`/`ReadOnlyKeyError` taxonomy — the latter two defined now, raised later by Part 0.5's real backend), `src/utils/secrets.py` (name-pattern-based credential detection, `redact()`, `scan_files_for_leaked_secrets()`), logger now redacts credential-like values automatically. Wrote `configs/b2.yaml` (endpoint+bucket confirmed; prefixes left `null`, pending Phase 2 inventory) and `configs/storage.yaml` (`budget_gb` confirmed at **150 GB** on 2026-10-10 — everything beyond that must stay in B2 only, per the user). **Part 0.4 is now complete.** |
| 0.5 | 2026-10-10 | 78/78 passing (`pytest tests/`) | `src/storage/backends.py`: `StorageBackend`-shaped `LocalBackend`, `FakeBackend` (byte/request counters), `B2Backend` (real boto3 S3-compatible calls, maps `ClientError` codes to `AuthFailedError`/`ReadOnlyKeyError`). **No backend exposes any delete method** — structurally enforced, plus a static AST scan confirming no code path calls one. `src/storage/manifest.py`: `Manifest`/`ManifestRecord`/`ManifestState` — the full `LISTED→...→EVICTED`/`FAILED` state machine, atomic writes (temp file + `os.replace`), a portable cross-process/thread file lock, stale-`.part`-file cleanup. `src/storage/guard.py`: `check_budget()` against the real 150 GB cap, refuses on `budget_gb: null` or projected overage, never frees space itself. `src/storage/evict.py`: `safe_evict()` — refuses (writes nothing) unless both B2-verified and derivative-validated; only a successful eviction gets a ledger entry. Manually verified `B2Backend` end-to-end against the real `satilliate-images` bucket (listed the known boundary files) — not an automated test, per the plan's "tests never touch real B2" rule. Caught and fixed a false positive in the Part 0.2 hardcoded-path lint (prose error messages starting with `"configs/..."` were being flagged) — narrowed the detector to exclude any string containing whitespace, with a regression test. **This was the last part of Phase 0.** |
| 2.1 | 2026-10-10 | 105/105 passing (`pytest tests/`) | **Done ahead of Phase 1**, by explicit user choice, to avoid redoing work that might already exist in B2. `src/acquisition/product_id.py`: parses a B2 key into Sentinel-2 product metadata (mission/level/sensing date/baseline/orbit/tile/processing date), matching by parsed product ID not exact key string; handles 3 real naming variants found in the bucket (`.SAFE.zip` raw archive, `.SAFE_<kind>.<ext>` per-scene derivative, and a shorter mosaic-composite naming with no tile ID). `src/acquisition/inventory.py`: paginated read-only listing, classification (complete/incomplete/duplicate/suspect-size/boundary/other/unknown — junk like `.DS_Store`/`Thumbs.db` always "unknown", never marked for deletion), writes `data/manifests/b2_inventory.jsonl` + `results/phase2/inventory_report.md`. **Ran for real against `satilliate-images`:** 1,474 objects, 205.85 GB. Two parser gaps found and fixed mid-run (a mosaic-naming variant and the raw `.SAFE.zip` extension) — see `bugs_and_fixes.md`. **Confirmed Assumption A1**: the raw ~190 GB archive is real and in B2 (280 `.SAFE.zip` files, 182.82 GB, all 4 epochs present) — it wasn't visible in Part 0.4's small 10-key sample. **Confirmed A4**: zipped, not unzipped. |
| 1.1 | 2026-10-10 | 121/121 passing (`pytest tests/`) | `src/acquisition/boundary.py`: `fetch_osm_boundary()` queries OpenStreetMap Nominatim for the real GVMC administrative boundary (never estimated), validates it's actually an administrative entity (`category=="boundary"`, plausible `type`) before accepting; `reproject_and_buffer()` to `EPSG:32644` + configurable buffer; `check_area_sanity()`; `cross_check_against_existing()` compares against whatever's already in B2 without trusting it as ground truth; `plot_boundary_check()` writes the Phase 1 Gate PNG. `configs/boundary.yaml` created with the real retrieval metadata (OSM relation 17493324, retrieved 2026-10-10). **Ran for real:** matched "Visakhapatnam, Visakhapatnam Urban..." (OSM relation 17493324), area 625.15 km². **Cross-check vs. the B2 boundary file found by Part 2.1: IoU = 1.0, exact area match** — the existing B2 file is geometrically identical to this freshly-verified OSM fetch, so it was almost certainly already built the same way. `results/phase1_boundary_check.png` generated — reviewed, matches Vizag's real shape (coastal, irregular). **User confirmed the gate 2026-10-10 ("yes").** |
| 1.2 | 2026-10-10 | 131/131 passing (`pytest tests/`) | `configs/temporal.yaml` (epochs `[2018,2020,2022,2024]` — confirmed against the real B2 inventory, not assumed; training pairs 2018→2020/2020→2022; holdout 2022→2024; prediction target 2030), `configs/grid.yaml` (500 m cells, documented rationale), `configs/label.yaml` (sensitivity thresholds 5/10/20%, primary 10%, already-built exclusion 90%). No test is named for this part in `plan.md` (same gap as Part 0.3) — wrote 10 tests anyway, including a check that the temporal holdout pair can't overlap/leak into the training pairs. **Phase 1 is now fully complete; no further gate action needed** (the plan's Phase 1 Gate criterion is specifically the boundary visual, already confirmed in Part 1.1). |
| 2.2 | 2026-10-10 | 146/146 passing (`pytest tests/`) | `src/acquisition/reconcile.py`: `compute_required_tiles()` — computes which Sentinel-2 MGRS tiles the buffered boundary actually intersects using the real MGRS grid (the `mgrs` library, point-sampled at ~2km density), not assumed from whatever's already in B2. **Finding: only `T44QQE` is strictly required** given the current 5km buffer — `T44QPE`/`T44QQF` (also present in B2) are extra, not wasted, would become required if the buffer distance increases. `reconcile_sentinel2()`/`reconcile_small_datasets()` diff requirements against Part 2.1's inventory. Writes `configs/data_requirements.yaml` and `results/phase2/missing_report.md`. **Ran for real:** zero missing (tile,epoch) pairs for Sentinel-2 (19-24 scenes per epoch for T44QQE); WorldPop fully covered (all 4 years); **DEM, WorldCover, and OSM data are entirely missing** — not yet fetched by anyone, confirmed absent from the real inventory. Added `mgrs` to `pyproject.toml`. 15 new tests, 146/146 total passing. |
| 2.3 | 2026-10-10 | 164/164 passing (`pytest tests/`) | `src/acquisition/integrity.py`: `check_zip_band_completeness()` reads ONLY a raw `.SAFE.zip`'s central directory via HTTP range requests (no content download) to verify all 6 bands (B02/B03/B04/B08/B11/B12) + SCL + `MTD_MSIL2A.xml` are present — a genuinely cheap check, proven in tests to transfer well under half the archive size. `check_size_sanity()`, `audit_scene()` (catches per-scene errors so one bad file doesn't abort the batch), `run_integrity_audit()` (scoped to required tiles only, per Section 1A.4's "read only what's needed"). Added `etag: str \\| None` to `ObjectInfo` (`backends.py`) — B2's ETag recorded as a drift-detection fingerprint, not verified against anything (multipart-upload ETags aren't plain content MD5s). **Ran for real against all 86 required-tile (T44QQE) raw scenes: 86/86 OK** — every scene has all 6 bands + SCL + metadata, sane size, zero corruption. Caught 2 more hardcoded-path-lint false positives mid-build (a dict key `"results"` and a substring-membership-test operand `"/IMG_DATA/"` both coincidentally matched the path-literal heuristic) — narrowed the lint further with 3 new regression tests. 164/164 total passing. |
| 2.4 | 2026-10-10 | 185/185 passing (`pytest tests/`) | `src/acquisition/sources/{dem,worldcover,osm}.py` + `src/acquisition/fetch_missing.py`. DEM: Copernicus GLO-30 (AWS Open Data `s3://copernicus-dem-30m`, public, no auth), tile IDs computed from the real buffered-boundary geometry (1° grid). WorldCover: ESA WorldCover 10m 2021 (`s3://esa-worldcover`, public), 3° grid. OSM: roads + amenities fetched live via Overpass (through osmnx), scoped to the buffered boundary — not a regional extract. `run_fetch_missing()` defaults to `dry_run=True` (estimate only); real run checks the storage guard first, verifies every file (valid raster/CRS for DEM+WorldCover, non-empty valid geometries for OSM) before upload, and **skips uploading anything that fails verification**. WorldPop skipped — already present. **Ran for real (user-approved):** dry-run estimated ~86 MB (DEM 46.4 MB + WorldCover 39.5 MB); real fetch got DEM (2 tiles, both OK), WorldCover (1 tile, OK), OSM (116,806 road features/30.5 MB + 627 amenities/300 KB, both OK) — **9/9 files verified OK, 0 skipped**, all uploaded to B2 under `vizag-geoai/data/raw/{dem,worldcover,osm}/` (matching the existing WorldPop prefix convention, not a new `raw_small`-named B2 prefix), local copies preserved in `data/raw_small/`. Confirmed present in both places post-upload. Caught one more hardcoded-path-lint false positive (an f-string literal fragment `"/map/"` building a remote S3 key) — narrowed with 2 more regression tests. 185/185 total passing. |
| 2.5 | 2026-10-10 | 196/196 passing (`pytest tests/`) | `src/acquisition/acquire_large.py`: `check_remaining_large_items()` re-reconciles fresh (not cached from Part 2.2) against the current `configs/data_requirements.yaml` and the real inventory. **Ran for real: still zero missing (tile, epoch) pairs** — nothing to fetch, consistent with Part 2.2. The full stream-through staging/upload/verify/evict flow for large items is deliberately not built speculatively — there's no real missing item to validate it against right now; it gets built if/when one actually appears (e.g. buffer distance increases, or a new epoch is added). `results/phase2/part_2_5_resume_status.md` written. |
| 2.6 | 2026-10-10 | 196/196 passing (`pytest tests/`) | `src/acquisition/backup.py`: `backup_manifests_to_b2()` mirrors `data/manifests/` to B2 (copy-only) under `configs/b2.yaml`'s newly-set `manifests_backup` prefix (`vizag-geoai/data/manifests/` — didn't exist before, no legacy-naming conflict unlike `processed_backup`, which is still deliberately `null`). Added `Manifest.pending()` (`src/storage/manifest.py`) — returns records not yet in a terminal state, the actual resumable worklist. **Resume drill proven by test, not just asserted**: `test_pending_simulates_a_resume_with_zero_duplicate_work` processes a 2-item worklist, "crashes" one mid-flight, reloads via a brand-new `Manifest` instance on the same file (simulating a Studio restart), and confirms only the interrupted item gets reprocessed — the completed one is never touched again. **Ran for real:** `b2_inventory.jsonl` (632,216 bytes) backed up and confirmed present in B2. `results/phase2/part_2_6_backup_status.md` written. **This was the last part of Phase 2** — all 6 parts done, though the Phase 2 Gate itself still needs the user on Assumption A5 (B2 pricing), per `plan.md`'s explicit gate checklist. |
| 3.0 | 2026-10-10 | 211/211 passing (`pytest tests/`) | `src/preprocessing/read_strategy.py`: benchmarks strategy (a) fetch-to-staging vs. (b) direct remote windowed read via GDAL's `/vsizip/vsis3/` chain against B2. `parse_curl_verbose_log()` (pure, unit-tested) measures real bytes transferred + request count by parsing libcurl's verbose output captured at the OS stderr-fd level — `read_band_window_remote()` itself isn't unit tested (needs live network/credentials), consistent with the project's established pattern. Refactored `integrity.py`'s private `_RangeReadFile` into a shared public `RangeReadFile` in `src/storage/backends.py` (now used by both Part 2.3 and Part 3.0) and added `list_zip_contents()`. Added `docs.decisions` to `configs/paths.yaml` rather than hardcoding the path. **Ran for real on 2 scenes from T44QQE:** strategy (b) won decisively — 2.8x faster (1.39s vs 3.96s avg), 98.5% less data (8.89 MB vs 606.3 MB avg), zero staging disk vs up to 928 MB. `results/phase3/read_benchmark.md` + `docs/decisions/ADR-001-read-strategy.md` written. **User approved strategy (b) 2026-10-10 — ADR-001 marked Accepted.** 15 new tests, 211/211 total passing. |
# 14 December: additional offline temporal/target diagnosis complete

Modal sankar132095/main passed saved-evidence checks, no B2/weights/fits/outbound.
Matched label prevalence 19.62% to 3.35%; fixed 3852-location rates 18.93% to 3.48%.
Shared 2020 values agree exactly; input mean shifts also measured. Cause of dip
and independent physical truth remain unresolved. No predictive improvement
claimed. Details: docs/temporal-target-diagnostic-results.md. All workers complete.

