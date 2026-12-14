# Bugs & Fixes Log

## 14 December — full precision repair verified; weak temporal prediction is a scientific finding

Corrected full extraction PASSED:all32sourceSHA,C2a359/24,72560mask comparisons,
highest/noTF32actualstate and final2020goldenmaxabs2.384e-7. This closes the
engineering parity issue without relaxing tolerances or overwriting evidence.
CPU comparison and independent output review also completed without error.
Clay developmentAP0.071729 vs tree0.088917; all pairedC-gainCIs include0;
prespecified addedvalue NOT established. Do not mislabel weak measured scores
as a new runtime bug or automatically "fix" them with threshold/architecture
changes. Temporal target validity,2022dip and pretraining overlap remain open.
No deployment promotion. Full evidence:docs/clay-controlled-screen.md.

## 14 December — Clay precision mismatch experimentally reproduced and repaired

Final outcome: all79legacydatevectors reproduce EXACTLY on real inputs and the
pinned checkpoint. Corrected batch64 vs old A1 seasonal means reproduces the
original failure (maxabs0.000167548656,7220values beyond tolerance). All batches
1–64 match the NEW highest reference; repeats/invalid invariance exact. Independent
offline mapping/mean review passed. Corrected workflow passed158Modal tests.
Old output is preserved, not overwritten; production forwards guard actual
precision and the legacy runner blocks a new mismatched-reference batch.
No full extraction/fitting rerun, label change or predictive benefit established.

Earlier diagnosis-stage notes:

Pinned upstream claymodel/model.py calls torch.set_float32_matmul_precision
('medium') at import. Measured offline on Modal: highest/TF32=false BEFORE,
medium/TF32=true AFTER, highest/TF32=false after explicit reconfiguration.
Original A1 imports after configuration; full batch reconfigures after loading.
Do not treat A1's requested precision receipt as effective precision evidence.
src/models/clay_precision.py now verifies actual precision/determinism before
AND after a forward and explicitly enforces policy after load. All 130 targeted
Modal tests passed. Real 96-input pilot identity/reproduction diagnosis is
running under fc-01M9SDMRM6QCN0WS493833S58D, not a full batch or training rerun.
Original pilot and failed batch remain unchanged; tolerance remains 1e-5.

## 14 December — existing full Clay batch result collected: golden-vector mismatch

While preparing a client document, collected the already-submitted13December
Modal call without any new scientific execution. Sources and checkpoint hashes,
C2a block/window parity and16scene completion events passed. The final2020
seasonal-vector check raised ValueError at clay_screening_features.py:193.
The returned receipt has no embeddings artifact and no new fitted comparison.
Cause and discrepancy magnitude are not diagnosed. Do not infer numerical noise,
relax tolerances, claim Clay predictive benefit or rerun the batch from this
documentation task. Exact receipt SHA and call ID are in handoff.md; originals
and prior failures are preserved. No new tests or model fits during collection.

## 13 December - 2018 provenance wording corrected; metadata gaps retained

Earlier route text said2018wasnotpinned. The saved45408-byte Phase3 storage
audit (d479185c...) and its verified archive publication already bind16exact
2018rasterVersionIds/sizes/hashes. Correction: those identities were not yet
admitted to Clay's48-source2020/22/24 metadata scope or2020-onlyA1. No missing
imagery or new3GBdownload is inferred. Fresh metadata/readability and full
decoder budgets remain unverified. New offline inventory passed67Modaltests.
Also confirmed existing A1 validate_acquisition deliberately rejects2018 and
old primary_tags reads only numeric layout/georeference tags, not dtype,
nodata or band-nameXML. Neither was silently extended or claimed complete;
the proposal requires a separate versioned reader/adapter and test gates.

## 13 December - auxiliary live-progress inspection unavailable (not an A1 result)

The optional read-only `modal container exec` progress check first rejected
the shell `-c` option at CLI parsing. Adding the argument separator allowed
the command, but client stream printing raised `ClientClosed: Unable to
perform operation on a detached sandbox` despite CLI exit0. Therefore exit0
was NOT interpreted as successful observation. No progress content obtained;
no additional B2/checkpoint requests, writes or scientific execution requested.
The existing A1 call fc-01M9QRBV9JNVYD6CWTYK2CK9KA is unchanged and is monitored
through its original result collector, not re-submitted. No further auxiliary
container-exec attempt. Client-stream failure is not evidence of worker failure
or scientific success. No global CLI/profile/package changes made.

Final disposition: the original collector returned the completed successful
A1 receipt, and the separate saved-output review passed. Auxiliary streaming
remains uncorrected but did not block result collection or trigger any rerun.

## 13 December (A1 env) — fixture packaging and test reporting verified fixed

Attempt2 restored exact locally saved/hash-bound joint-support fixtures at their
original remote paths, without B2 access or dependency changes. Added early
missing-file/profile gates, complete final summary and bounded per-test JUnit
outcomes; all11new A1tests reported separately. Existing pass receipts cannot
authorize changed source/image. No fixture/test skipped or gate weakened.
230targeted tests passed22.50s/9knownwarnings/outbound0; all283hashes match,
pipcheck0, scientificstack unchanged. L4synthetic random-init Clay passed12.743s
including exact repeats and masked-value invariance. Earlier52failed/178passed
receipt retained. Real-image gates remain separate; full evidence in handoff
and docs/clay-a1-execution-approval.md. No checkpointdownload/B2/fits/Git.

## 13 December (A1 env) — combined-image attempt-1 STOPPED (fixtures), fix prepared, not run

1. **Attempt-1 failed at the test gate**, offline, zero B2/EE/weights:
   `clay-acceptance-1.0.0/environment-tests-attempt-1.json`, pytest exit 1,
   final line `52 failed, 178 passed, 9 warnings in 20.27s`, outbound 0. Every
   failure visible in the 12 kB log tail is `FileNotFoundError` for baked
   joint-support inputs (`/opt/vizag-joint/plan.json`): those live in the decoder
   lineage images, not in the C1 torch base. Full failed-ID list was not retained
   (log tail only), so "all 52 are fixture failures" is likely but unverified.
   Environment gates themselves passed: 12 added pins exact, scientific stack
   identical to C1, `pip check` clean, direct pins OK, 283 code hashes equal.
2. **Reporting bug in my runner:** summary regex kept only `178 passed`; the
   status still failed correctly via exit code. Fixed for attempt-2 (whole line,
   `-rfEs`, `failed_tests` list).
3. **Prepared, NOT run (needs approval):** attempt-2 bakes the same hash-pinned
   fixtures at the same paths as the joint-support jobs. Attempt-1 files kept.

## 13 December (later) — 503 diagnostics FIXED and tested; context footprint corrected

1. **Transport diagnostics implemented.** New `src/datasets/transport_diagnostics.py`;
   `DecoderStore` (all readers) and `RetryFinalPairStore` now log, per attempt,
   allowlisted `x-amz-request-id`, `x-amz-id-2`, server `Date`, `Retry-After`,
   UTC start and duration; first errors carry them. Values failing a strict
   charset/length check are dropped and counted. Any other header, including
   cookies and metadata, is never read. botocore `RetryAttempts > 0` is now fatal
   (hidden SDK retry). 114 Modal tests passed (106 prior + 8 new), outbound 0;
   receipt `transport-diagnostics-1.0.0/...-attempt-1.json` SHA `8e917d2b...`.
   Not exercised against live B2: no read approved.
2. **Context footprint was understated.** The Clay input read is 132 px
   (1,320 m), and its SCL halo affects the mask; 1,280 m is only the tensor. The
   required cell-edge gap is 1,320 m = 3 rows (same rounding as 1,280 m).
   Existing folds are northing bands, so separation is 1-D. Measured offline.
3. **Unflagged abstention design.** Out-of-AOI context counts as invalid; at
   least 669/6,371 cells (all 459 boundary cells) would abstain from Clay.
   Decision needed; nothing changed in the frozen adapter.
4. **Correction to my earlier note:** the failing 20240330 object is endpoint
   imagery, not on the issue-year forecasting path. It is not a Clay batch blocker.

## 13 December — larger image context needs a different spatial exclusion check

Code inspection found the existing spatial CV buffer is defined on500m cells.
Clay's1280m context extends390m beyond each side: an old500m cell gap can leave
context overlap. This is a design risk, not a measured contamination count.
New review requires exact full-context non-overlap plus a proposed500m context
gap; it does not claim existing memberships passed that test. Tiny projected
footprint guards reject overlap/touch/insufficient gap and malformed geometry.
Timing guards reject future acquisitions, exposed-benchmark reset/tuning and
unverified publication-time claims.46targeted tests passed on Sankar Modal,
outbound0; no actual folds rebuilt or models fitted. Full details in
docs/forecast-evaluation-review-2.md. Scientific approval remains separate.

## 13 December - 503 transport evidence gap; Modal default-profile trap

Not fixed in this step (no B2 scope approved); recorded so they are not lost.

1. **503 diagnostics are insufficient.** `RetryFinalPairStore.block` and the base
   `DecoderStore` record HTTP status, exception type and a message hash only.
   Response headers (`x-amz-request-id`, `x-amz-id-2`, `Date`, `Retry-After`)
   and per-attempt UTC timestamps are discarded. All five 503 messages hash to
   `89f1dc9b...`, so they carry no per-request identity. The cause cannot be
   distinguished between an object-specific storage problem and a transient
   gateway one, and nothing can be escalated to Backblaze. Failures cluster in
   blocks 480-482 of one 162 MB object version; block 481 succeeded once and
   failed four times. Fix before any future approved read: log redacted
   request IDs, Date and Retry-After, plus monotonic and UTC attempt times.
2. **Modal profile trap.** `~/.modal.toml` active profile is `charanch53030`;
   project apps, images and calls live in `sankar132095`/`main`
   (`charanch53030` gets PermissionDenied on project call IDs). Use
   per-command `MODAL_PROFILE=sankar132095 MODAL_ENVIRONMENT=main`.
   The global active profile was not changed.

The joint-support diagnostic itself no longer depends on this object: see
handoff 13 December (count-determined final-date masks, zero B2).

## 12 December - Bounded503 exception tested; persistent service error remains

Implemented a separate final-pair reader: <=3attempts/range, <=20extraGETs,
55,889,211reservedbytes/214GET/2HEAD. Only exact-version GET HTTP503 eligible;
HEAD/allother errors stop. Failed attempts remain charged and durably logged;
Retry-After <=30seconds supported. Original readers retain fail-first behavior.
Source strengthened while test1 image built: handoff hash gate BLOCKED that
result, preserved mismatch receipt; added prebuild snapshot guard and froze
source. Fresh106tests passed8.65s/outbound0 onmatching image. No local tests.
Live failed first range three503s,1/2second delays,20.46s,3GET1HEAD,
786432reserved/0completedbytes; stopped/recovered23pairs, identical oldhashes.
Transport policy is implemented, upstream availability is NOT resolved.
No automatic new attempt or successful-science/model claim. See proposal/receipt.

## 12 December - Final-pair resume isolated continuing B2 service failures

92tests passed8.89s,outbound0. New final-pair-only resume verified all276saved
maskrecords and restrictedreader to2objects/50.65MB. Probe481succeeded;
laterblock482returnedHTTP503ServiceUnavailable. Stoppedafter49GET1HEAD,
12845056reserved/12582912completedbytes,35.80s.23pairmasks/lockhashes unchanged.
No successreview, labels/fits/sourcewrites or retries. Failure receipt SHA
6c1323b72eb0e54c8e812d1b72e585b3abf8f5416b416bb08cf7cba0ce29a615.
OfficialBackblazeintegrationchecklist recommends Retry-After/exponentialbackoff
for503; currentstrictstoprule forbidsit. Proposedbounded503GET-only exception
is documented,but neither approved nor implemented. Do not claim B2fixed or
use rate-limiting diagnosis without evidence. No activejobs.

## 12 December IST - Transport cause captured; checkpoint recovery verified live

80Modal tests passed5.81s,outbound0. Added first-error type/code/status retention
without rawmessages/credentials; fsynced exclusive per-scene checkpoint commits,
late-child failure recovery and corruption/uncommitted-file rejection.
Fresh authorized attempt2 then failed with B2 HTTP503 ServiceUnavailable on
GetObject, final20240330reflectance range126091264-126353407. No retries.
This does NOT establish attempt1's missing transport cause or corrupt data.
1047.627s,6873GET47HEAD,1799727117reserved/1799464973completedbytes.
Both fixes worked: retained exact error and23completepairs/276daily records,
explicitly partial with no scientificcompletion. No entire-batch rerun next:
finalpair saved envelope50646331bytes/194GET/2HEAD; separate scope/executor
still needed. Source/mask hashes in handoff/proposal. No labels/fits/B2writes/Git.
One read-only monitoring CLI command rejected '-c' locally before execution;
no workerimpact or data IO; not the audit's503cause.

## 12 December IST / 11 December UTC - Joint audit stopped on transport failure

Live app ap-Ay6zT2KtpAXOt47MogW1QM safely returned failure at final20240330
reflectance decode after566.48352414s. RasterioIOError,transport latch true,
no unexpectedblock record; childexit0,no timeout.6872GET/47HEAD,
1799464973reserved/1799202829completedbytes. Last262144byte range completed0.
The first underlying B2/SDK failure was not retained; exact cause/status unknown.
Do not call it HTTP500, cap denial or corrupt data. No automatic retry/newread.
Saved receipt SHAeebd4286945dce28fdea74bd04dd9dd9e1b2e1a3500cb42d19a1ea6dde09f2bf.
77offline tests remain valid implementation evidence, not live success.

Two reliability gaps identified, not yet fixed/verified: capture the first
redacted transport exception before native EOF, and persist per-scene numeric
masks/identity checkpoints instead of retaining all results only in memory.
Failure receipt returned with no mask artifacts, so intermediate arrays cannot
be claimed as reusable. Future rerun needs fresh scoped bytes and new tests.
No source mutation, labels/models/B2writes/Git. Earlier DW batch still complete.

## 11 December 2026 - Mask configuration lookup corrected

Read-only setup attempted nonexistent configs/masks.yaml and stopped/reported;
no B2, science, training or data mutation occurred. Correct repository path is
configs/preprocessing.yaml,mask section. Located with rg, pinned its unchanged
SHA9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423,
and bound planner/tests to that exact policy.35offline Modal tests passed0.93s,
outbound0; joint-support planning complete, liveexecutor not implemented/approved.
This was a path lookup mistake, not missing scientific input or corrupted data.

## 11December2026 - Boundary CRS correction verified; approved canary succeeded

86Modal acceptance/regression tests passed9.22s, including exact saved boundary
2500pixel coverage and projected pixel-center fixture. Same-image live2 reused
the verified boundary, with no B2client/secret/newrequests.6metadata values,
3thumbnail creates and3NPYGETs allHTTP200;60864pixelbytes,8.19703482s. Metadata
stable across run, all2500pixels supported and0built/label mask disagreements.
Both earlier failed attempts preserved. All successes saved/CLI0; final-log
warning after offline threshold review did not invalidate its saved result.
See latest handoff/spec for receipts. No retry of consumed B2scope, labels,
model fits or Git publication.2022cause remains unresolved despite canary success.

## 11December2026 - Native projected boundary was incorrectly assumed geographic

Canary test2 passed84tests6.99s,outbound0, confirming the serialized-filter fix.
Live1 then stopped in1.053552342s after1HEAD/1GET32768verifiedbytes. Boundary
version/hash correct, but guard rejected its explicit
urn:ogc:def:crs:EPSG::32644 declaration because I had allowed only4326 aliases.
Production geopandas.to_crs handles this projected input correctly; our new
decoder assumption was wrong. No EE calls/pixels or model/data writes occurred.

Saved live1receipt SHA847bb4bbc93441c6e9b422380338eaf9967fbbb58a440859f7148fd685ec50d2.
Corrective code honors the actual declared32644 directly and transforms only
validated4326 inputs. Added real hash-pinned boundary2500pixel regression and
a native projected sliver/pixel-center test. UNTESTED: stop-on-error/no retry
honored. Fresh test3/live2 paths prepared. Resume mounts saved boundary and
receipt, removes B2 credentials/client, adds0newB2requests; do not duplicate the
already consumed read. Old receipts/output directories preserved.

## 11December2026 - Canary guard used SDK shortcut instead of serialized function

Status: narrow correction implemented, NOT retested. First acceptance run on
Modal3.12.10:71passed/13failed in9.59s, zero outbound/B2/pixels/fits. All13
failures occur in metadata bind allowlist. Code admitted Filter.inList, but
official SDK defines inList as Filter.listContains with reversed operands:
https://github.com/google/earthengine-api/blob/master/python/ee/filter.py
Pinned-tag raw-source lookup was unavailable; current official source supports
the alias explanation, and next test explicitly asserts the pinned SDK's AST.
No arbitrary allow-all: replace only the unused alias with listContains and
include precise unexpected function names on future rejection. No source list,
matching rule, masks, budgets, target or production label changes.

Receipt SHA9e5fbda75232c35c638825e5bd29fe0a8ba97bb5597ab53092fdf74e7ad62e10;
app ap-MYesakhkfmOXkSXES85LNY/call fc-01M9K0MNCK11CD6ZXKZNA9BTYJ.
No live submission (job path absent), no automatic retry. Fresh test2 paths
prepared; must pass same-image tests before consuming approved canary scope.
Initial local Windows wildcard search also failed harmlessly; corrected to
literal directory searches. One139.68s source-copy layer completed successfully.

Before execution, checked official download SDK/REST docs and corrected the
draft fileFormat to NPY (not NUMPY_NDARRAY). SDK-body parity test passed.

## 11 December2026 - Manifest test packaging corrected and verified

Resolved the defect recorded below without dropping regressions. Explicit
earthengine-api1.7.56/requests2.32.5 requirements augment the pinned D0 base;
prechecks verify boto3/botocore1.43.0,PyYAML6.0.3,pytest8.4.2 and ee import.
All10 regression fixture destinations are explicitly copied from hash-pinned
local evidence; all are verified before tests. Unexpected inventory fixture
files are rejected. Fresh test2:113passed1.68s,outbound0,Python3.12.10.
Image im-nMzVCat5cluwVPGct5XqQd used for both tests and approved live run.
Live3HEAD/3GET,11844bytes,zeroerrors,allthree manifests validated. No old
attempt was overwritten. CLI0 after final-log collection warning: saved
receipt records successful worker completion; do not rerun for log collection.
See latest handoff for immutable job/receipt identities. Prior failure remains
below as historical evidence; it is no longer the current blocker.

## 11 December 2026 - Manifest execution wrapper omitted regression dependencies

Status: diagnosed, NOT fixed/retested; live read stopped before submission.
I selected the older pinned D0 image to provide boto3/botocore1.43.0. It did
not include Earth Engine or the historical fixture directories required by
the included source-lineage/inventory tests. Result:78passed,31failed,4errors
in2.30s on Modal3.12.10, zero outbound. Missing ee produced4setup errors;
missing /opt/vizag-lineage/selected.json and /opt/vizag-d2-inventory inputs
produced regression failures. New manifest reference prechecks passed.
App ap-btQ8wbNuElqWRD0oSy1ffY / call fc-01M9JT0PR34JF6YH66MSKVJX8F.
Receipt historical-manifest-execution-tests-attempt-1.json SHA
c97d8938990485c262fcc51fd0fa434399c277f4cdd12f616cf2ca77bec9b290.

Corrective plan: explicitly package each regression's pinned fixtures and
dependency requirements; do not depend on incidental inherited directories.
Keep the regression modules, not remove failing tests. Use a fresh test2/job
reservation, then require current source/dependencies/same image before live.
No automatic retry, existing receipt replacement or B2 scope consumption.
An earlier local lookup of configs/extraction.yaml also failed because the
actual config is configs/preprocessing.yaml; corrected inspection, no IO impact.

## 11 December 2026 - Source/DW clock equality was not a documented identity rule

Actual source attempt1 stopped after one HTTP200 response: same exact asset
index/product acquisition, source1578891829480 versus DW1578891829479 (1ms).
Preserved all twelve source properties and failed receipt. No source data
corruption or rounding cause established. Replaced undocumented clock equality
with independent epoch/season validation plus explicit clock-delta reporting;
strict exact-index, product, spacecraft, relative-orbit and tile checks remain.
Tests include the real response, signed deltas and contradictory identities.
Test4 passed122checks4.08s on Modal, zero outbound. One earlier launch of this
test was blocked before execution by approval-service usage limits, not an
unsafe-action determination; resumed through the same approval path on user
continuation. Live attempt2 reuses the first pinned response and requests only
the remaining23sources. Cumulative source budget24, no hidden duplicate retry.

## 11 December 2026 - Source-lineage packaging safety failures

Initial source-lineage tests passed110checks, but launch image differed from
the tested image despite equal recorded source hashes. The image pin correctly
refused submission: zero EE source queries. Local dw_metadata_control bytecode
was regenerated after the source snapshot; add_local_dir had no ignore predicate.
Added a pure generated-bytecode exclusion for src/tests, preserving source and
fixture files. Kept the image pin instead of accepting code-hash equality alone.

The first packaging retest failed at worker import: snapshot helper imported
before /root/vizag source selection, so an older inherited src package shadowed
the baked source. Explicitly stopped app ap-sGZd9Pl82QBN87HudHtSj8 (no data
deleted); preserved reservation/job and startup-failure record. Moved strict
baked-source selection before helper imports. Fresh test3:117passed4.47s,
zero outbound, app ap-qgZONktealAKpEk2XgWz27. Seven predicate cases cover Windows/
POSIX caches while retaining source/fixtures. Tests1/3 client final-log collection
timed out after saved passing receipts/CLI0; do not rerun successful tests.

Local diagnostics: absent .modalignore was checked without changing files;
the Windows py launcher had no configured3.11 interpreter; used official Modal
SDK docs instead. Optional WMI process listing was denied, not escalated; failed
client then exited. First app-stop call required confirmation; explicit --yes
stopped only our failed app. No B2/pixels/weights/fits/label changes occurred.
These are packaging/control-plane errors, not evidence against the imagery.

## 11 December 2026 - Undocumented 900-second identity assumption isolated

Monthly attempt1 returned a real asset with offset902.154s. The legacy narrow
query and compound sanity check excluded it. Source review does not establish
a universal 900s bound; raising it to fit the example would not prove identity.
Implemented explicit catalog-window validation separately from canonical source
acceptance. Legacy receipt validation stays unchanged; offsets/old-rule verdicts
are retained for diagnosis. All canonical/pixel/scientific gates remain closed.
56 Modal tests passed in2.09s, app ap-BnUJRTyuLZbWuwKB9Utdhp, zero outbound;
includes pinned counterexample, altered versions, wrong month/epoch, duplicate/
budget checks and no false identity/model gain. Fresh monthly inventory attempt2
submitted separately; test success is not its completion receipt.

## 11 December2026 - D2 discovery fixed; seasonal timeout and retained evidence

Explicit comparison correction verified29tests; live1discovery403 afterOAuth200,
0valuequeries. Matched official SDK's omission of quota-project header on static
discovery (noIAM/scopeschange);30tests thenlive2discovery+algorithms200 verified.
Live2completed24selectedrequests,firstseasonal2020queryReadTimeout45s;
25valueattempts/51.904sworker. Failurehandlerdiscardedpartialrows,kept hashonly.

Addedboundedpartialmetadata journal (caughtfailures only,notcontainer-death
durability), queryIDs, malformed-responsefailurelatch;32testspassed. Source-
reviewed native Reducer.toList(4,2) avoids image-list mapping, retains null
optionalversionfields;33testspassed. No observation/cohort/filter changes.
One explicitrecoverylive3 againcompleted24selectedrequests thenfirst2020
inventorytimedout45s;25attempts/52.600sworker. No moreliveruns afterthat.
Recoveryreceipt nowretainscompletedresponses. Cumulative50valueattempts
(0+25+25), not27total. Everyattempt iscreate-only; nohiddenHTTP/SDKretry.
SDKtransport/expressionengineering fixed; seasonal latency cause NOT proved.

Savedresponse review on Modal passed10tests with0outbound. Verifiedmatchcounts
2020/22/24 unique3/5/4, noexactmatch5/3/4. These do not establishimageabsence;
officialDWnamesfollowL1C andcloudeligibility,selectedstoredproductsareL2A.
Fullseason/historicalprovenance and2022cause remainopen. No pixel/B2/weight/
model/Git mutations. Exactreceipts/apps/hashes in currentdiagnosisspec/handoff.
Do not rerun completedattempts or silentlyraise timeouts/relaxmatchingrules.

## 11 December 2026 - D2 offline serializer guard mismatch, live NOT started

User requested proceeding correctly after the bounded27-evaluation metadata
proposal. Implemented separate D2 metadata matching, one-shot HTTP/session
guards, explicit missing/duplicate states, caps and create-only receipts.
Pinned earthengine-api1.7.56/requests2.32.5; resolved full dependencies captured
in immutable Modal image/test receipt. No B2 secret attached to the live worker.

Offline app `ap-re68zOOjp3ZGvh2xfPqpM7`, call
`fc-01M9HYZE1M4D27W9Y5N4WQERWG`, image `im-9qrtYR6F81gRbTYnuXEcqP`:
**27 passed,2 failed in1.75s**, outbound0/no live EE/B2/pixels/weights/fits.
The SDK's `Filter.gte` shortcut serializes to `Filter.not(Filter.lessThan)`;
strict metadata AST guard did not admit Filter.not. Guard stopped the planned
expression, not an actual network query. Both failures have that same cause.
Receipt `d2-metadata-tests-attempt-1.json`, SHA256
`e18a99f0fe02646379513cd26da6c0e63c3e36de344f19bb6f0c8c264214258f`.
Preserve job/reservation/receipt; no automatic rerun or live submission.

Inspected [official filter implementation](https://github.com/google/earthengine-api/blob/master/python/ee/filter.py):
the shortcut is implemented as lessThan.Not; explicit greaterThanOrEquals
is available. Implemented an explicit named lower-bound comparison, preserving
>= semantics, fifteen-minute window, tile/date/row limits and the SAME guard.
Added assertion that Filter.not is absent and greaterThanOrEquals present.
No allowlist widening. Prepared new offline attempt2 paths; **fix not yet
verified**, no attempt2 submitted. Must pass before any live metadata query.
Optional SDK STAC warning catalog fetch disabled explicitly because it would
otherwise use an extra unapproved urllib URL; not a pixel or validation bypass.
This engineering failure does not explain the2022 label dip or alter D0/D1.

## 11 December 2026 - D0 validation-order fix VERIFIED; live audit passed

Moved existing transition-boolean checks before transition-label arithmetic.
Kept strict null-input test and added30 adversarial checks across all10 flags;
no exception widening or rule/threshold/label changes. New offline Modal test
attempt2 passed90 tests in3.50s, zero outbound; prior failed attempt1 preserved.
Approved live attempt1 then completed:4HEAD/4GET,1125075 verified bytes,
zero errors/writes/fits; all table/prior checks passed. See diagnosis spec and
handoff for exact receipts/app/call IDs. The failure below is historical;
no further fix/retry is required for that defect.

## 11 December 2026 - D0 offline gate stopped on null-boolean validation order

User approved the exact four-object D0 scope. Implemented the exact-version
reader, no-list/no-retry SDK guard, fixed/common legacy-cohort reconciliation
and bounded create-only output wrapper. Reused existing full-table validation;
made its heavy descriptive imports lazy without changing its rules.

Offline Modal app `ap-PNNSdvf3EZ2X5q5IUjtXgX`, call
`fc-01M9HVV26PS4Z59QHBRS0H4M7R`, image `im-SBps5dppowhKIPVuCjGShQ`,
Python 3.12.10: **59 passed, 1 failed in 4.09 s**, zero outbound attempts,
B2 reads/writes or fits. Failure is the deliberately invalid `null_bool` case
in `test_existing_full_table_validation_reused`: `validate_frames` invokes
`validate_transition_labels` before `require_bool` validates label flags.
Pandas therefore attempts `~None` and raises TypeError instead of the intended
controlled ValueError/RuntimeError. Invalid input was rejected, not accepted,
but the controlled-validation contract did not pass.

Stopped before live submission; no automatic rerun, no test weakening, no source
relabeling. Required fix, NOT YET APPLIED: validate transition boolean columns
before calling the transition-label arithmetic helper; keep the null-input
test strict. A new offline test attempt must pass before approved live reads.
Preserve failed attempt-1 receipt/job/reservation and do not reuse their paths.
Receipt SHA256 `0cf2baf291aa29383a3b0f7729084d9032b7e31940fcaff2f0836a511e96fdb6`.
The earlier failed local `configs/labels.yaml` lookup was a path mistake;
verified actual policy is `configs/label.yaml`. Optional `.agents` and
`tests/conftest.py` discovery paths were also absent; no data execution resulted.

## 11 December 2026 — C2a native abort resolved and verified on real probe

Four isolated unchanged synthetic cases showed only unknown-block denial
aborts(-6); normal decode, wrong bands and unknown SCL rejection exit0. Source
review of pinned Rasterio1.5.0 identified Python read without handling at the
native callback. Added a zero-byte/sticky-failure adapter and checked the latch
after each native open/read; never fabricate pixels or allow a failed read to
become success. Direct Python guards still raise; caps unchanged, no upgrade.
Added subprocess containment, core-dump disabling, no restarts and fsynced
pre-request journal with explicit non-final crash accounting.169 targeted tests
passed including original failure, bad responses, abort, timeout and recovery.
Live approved probe passed24 windows:93,955,576bytes/359GET/2HEAD in75.64s.
Final log collection timeout came after saved success receipt/app exit0; no
rerun. This closes this decoder blocker only, not scientific mask/label validity.

## 10 December 2026 — C2a custom-opener synthetic test aborted natively (OPEN)

Modal app ap-Ft7RsaKPabf0tXo3hrhAlb emitted SIGABRT/exit134 at rasterio.open
during parametrized decoder schema/scope-failure testing. The normal Python
exception handler cannot catch a native process abort. Exact parameter and
native cause are not established. Stopped before live B2 submission, kept
job/reservation and separate failure-observation JSON, and explicitly stopped
the exact app. No automatic retry or production guard weakening. Next diagnose
and isolate fault tests so the parent can preserve failure evidence. No claim
of a fix; C2a cannot execute live until current synthetic tests pass safely.

## 10 December 2026 - Published case-bound round-off caught before live traffic

Read-only inspection found bounds like720999.9999999994 ratherthan721000.
The P0 exactcomparison wouldreject validpublishedgeometry. Fixed withabsolute
1e-6metre/relative0 tolerance,keeping integergrid identifiers authoritative.
Added acceptancecase for7e-10m and rejectioncases for1e-4m/nonfinite shift.
136 targeted Modal wrapperchecks passed;no livefailure/retry was needed.
Approved P1 thenpassed48sources with196608bytes/48GET/48HEAD. Savedrange
review also passed8checks. No imagerydecoding,whole-rasterhash oraccuracy claim.

## 10 December 2026 - P0 fixture errors corrected without weakening validation

Attempt1's tie-point fixture had five values; proper TIFF tuple has six,
including the raster-space zero z coordinate. Corrected fixture only.
Attempt2 exposed an independently wrong expected row159: cell centre1998250
with origin2000000 and660m halo gives109, not159. Corrected assertion and
added explicit failure-message matching so malformed fixtures cannot falsely
pass negative tests at an earlier gate. Production planner unchanged.
Attempt3:97 passed. Metadata safety additions tested separately, final125
targeted checks passed on Modal ap-AfDhJ6AN3Dl1qsnfHhWiPF. Preserved all
failure evidence; no automatic retry or production data/model access.

## 10December2026 - C1 corrected path/content policy verified end-to-end

Approved attempt4 completed using observed verified AWS/GCP routes and exact
410-key content policy. Full pinned file/hash, restricted loading, strict265-key
Encoder load and six L4 forwards passed, including repeat/batch agreement,
finite tensors/token order/masks/input sensitivity/gradient checks. No retry,
unsafe fallback or model-library requests. This closes the compatibility
execution blocker for this artifact/environment, not label quality or model
accuracy. Receipt/job and all prior failed attempts preserved; do not rerun.

## 10 December2026 - Confirmed AWS hostname gap corrected and verified

After explicit implementation approval, added only us.aws.cdn.hf.co based on
saved GET reason host_not_allowed and official provider docs. Both measured
AWS/GCP routes pass synthetic validation; lookalikes/HTTP/unsafe URL fields
and loops still reject. Exact410 inventory and encoder/payload gates untouched.
731 full/64 isolated Modal tests passed; no outbound attempt in isolated run.
Fresh test9/attempt4 paths preserve all older evidence. No real transfer or
inference this step, so CDN availability and actual GPU compatibility untested.

## 10December2026 - Safe GET probe confirms current AWS allowlist gap

Approved ap-IGOiuT1nuMVttYLAvH1Tj4 records current ranged-GET rejection exactly:
host_not_allowed for HTTPS us.aws.cdn.hf.co, no credentials/fragment/default
port. Official HF download docs list that AWS endpoint and the previously
observed GCP endpoint. Our list includes GCP only. This establishes current
missing-host cause, not the original uninstrumented attempt3 URL. Proposed
exact AWS addition/testing awaits approval; no blind wildcard expansion.
No body read/follow/weights/B2/GPU inference/fitting or retry. Saved receipt
before trailing final app-log timeout; exit0/App completed, no work rerun.

## 10December2026 - Missing redirect failure evidence corrected, no widening

Root diagnostic defect: generic PermissionError hash conflated hostname,
scheme, credentials, port and fragment failures. Added one shared assessment
used by downloader and probe, with safe reason/endpoint/bools/hash and redacted
exceptions. Future C1 receipt captures those fields. Original allowlist and
URL permissions are unchanged. Prepared initial ranged-GET header probe so
HEAD routing is no longer assumed to establish a GET destination.
Fourteen new synthetic checks and full720/isolated53 Modal tests passed.
Dry-run succeeded; no live probe/full retry. Original attempt3 cause is still
unknown; implementation fixes observability, not yet the live redirect issue.

## 10December2026 - Attempt3 exposes live-routing/diagnostic limitation

Approved ap-ffsinn0K45G7KtUri3ASEG failed before body transfer at the redirect
guard (PermissionError hash matches known fixed message), despite the reviewed
exact-key policy and known CDN addition. Unknown rejected URL: current receipt
does not distinguish scheme/host/port/credentials/fragment rejection. Do not
invent an AWS/CDN cause. Previous HEAD route and successful attempt2 transfer
were insufficient to establish stable routing for every subsequent GET.

No retry or weakening was attempted. Preserved attempt3 receipt/job and prior
attempt2 full verified payload inventory. Pending correction proposal: record
sanitized rejection reason/endpoint without signed URL data, verify it with
Modal tests, and seek bounded CPU initial-GET header/Range0-0 diagnosis scope
before proposing a provider-documented URL/host policy correction. No blind
one-host-at-a-time full-transfer loop. Real encoder load/forward still pending.

## 10December2026 - Planned unused-content gate resolved with exact membership

Review of pinned source confirmed standalone Encoder does not call MAE decoder,
teacher or training projection. Implemented exact410-key exception from the
SHA-pinned verified attempt-2 receipt; no prefix-wide allowlist. Require all
measured keys, reject any unknown/missing/renamed key, preserve strict encoder
state and safe loading. Seven new tests cover tampering, exact membership and
drift; Modal706 regression/45 isolated passed, no outbound attempts in isolated
run. Fresh test7/attempt3 paths preserve all previous evidence. No real forward
or new download; another approved run is needed to measure real compatibility.

## 10 December 2026 - C1 attempt-2 reaches planned unused-content review gate

The exact-CDN fix worked: app ap-aTBZufI80PYWQfVsI41Hgk transferred the exact
checkpoint and verified its SHA. Restricted weights-only deserialization and
265-key encoder schema/finiteness checks passed. Status then became
c1_restricted_inventory_requires_review for410 recorded non-encoder keys:
model.decoder65, model.proj2, model.teacher343. This is the planned fail-closed
content gate, not corrupted weights, a network error or a demonstrated model
failure. CLI intentionally raises after saving a non-success receipt. No
encoder strict load/forward/fitting/B2 activity or retry. Preserve receipt/job.
Next review exact ignored keys using pinned official architecture before
proposing/test-driving policy changes. Do not silently allow all unused state
or replay the consumed transfer approval. Actual inference remains untested.

## 10 December 2026 - Verified missing CDN hostname added and tested

After approval, added only us.gcp.cdn.hf.co. No wildcard, other new host or
weaker TLS/port/credential/fragment/redirect/size/hash/load/content gate.
12 new synthetic tests check exact addition, acceptance and lookalike/insecure/
unobserved-host rejection plus redirect counting. Full Modal regression705
passed (one torch module skipped, two existing warnings); isolated38 passed
with zero outbound attempts. Fresh test-6/attempt-2 paths and immutable receipts
preserve all earlier failures. Real CDN transfer/content/encoder compatibility
remain untested; a new GET requires fresh approval. No data/B2/fits or Git writes.

## 9 December 2026 - HEAD diagnosis resolves the current missing endpoint

Approved probe ap-N4iswFFZ7uk8vfnHfNqtpY returned HTTPS us.gcp.cdn.hf.co:443
from the pinned origin, one HEAD/no follow/body read. Official Hugging Face
model-download documentation lists that exact host as a US CDN edge; the
current STORAGE_HOSTS list omits it. This confirms an incomplete allowlist for
the observed route, without proving the original failed GET used the same host.
Proposed fix: add only that hostname, preserve all transport/hash/content
gates, add acceptance/lookalike/security regression tests on Modal, use fresh
attempt/receipt paths. Implementation approval is pending; no executable code
changed or second GET attempted. Saved observed receipt and documentation
sidecar; checkpoint availability/compatibility remains untested.

## 9 December 2026 - Approved C1 rejected an unlisted redirect URL

App `ap-V4PWDLxA72x4fMNtft1KTe`, call `fc-01M9DKTD1V2NTAX54ZKTMX0QEM`,
stopped with PermissionError at bounded_checkpoint_transfer_and_hash after
3.997 worker seconds. Receipt's exception-detail hash matches the static
message `Checkpoint redirect outside explicit HTTPS host allowlist` exactly.
CPU/package/source/schema and actual L4/driver prechecks passed. Zero checkpoint
body bytes, forwards, fits or project/B2 reads/writes were reported; HTTP
redirect traffic was not counted as body bytes. No retry or host expansion.

Root condition: an actual redirect URL did not satisfy the approved HTTPS host
guard. Actual hostname is unknown because the current failure receipt records
only an error hash, not sanitized redirect metadata. Do not assume a particular
CDN or call the checkpoint corrupt/incompatible. Correction remains pending:
prepare/test a CPU-only HEAD probe returning sanitized host/status and Location
hash without following/reading a body, obtain its execution approval, verify
the official endpoint, then propose a narrowly scoped fix. A second real GET
requires fresh approval. Preserve checkpoint-attempt-1 receipt/job/reservation.
No executable files changed in response; last Modal tests remain 678/26.

## 9 December 2026 - C1 synthetic fixture and batch validation

Attempt-3 `ap-mXqv4Xvs65j0mB9h3delt7` reached the correct baked module:
23 tests passed, two failed (4.00 s). Built-in complex is already allowed by
PyTorch's restricted loader, so it was an invalid rejection fixture; replaced
with an explicitly unapproved custom class, keeping weights_only=True and no
fallback. The all-zero sensitivity fixture also supplied batch size one where
two was required, producing an empty reduction. Added explicit shape/dtype/
finite gates in the comparison helper, and separate valid-batch insensitivity
and malformed-batch tests. Test workers now return bounded failure receipts
instead of losing the receipt on pytest failure; local control plane saves
then raises. Remote implementation hash must match submitted code. No real
checkpoint/data/B2 access or GPU training occurred. Attempt-4 is create-only.

## 9 December 2026 - C1 source-root path guard

Full regression `ap-F9ATtMTfdnpNUFq9L5k4BE` reported 676 passed, one failed,
one torch module skipped, two existing warnings (34.16 s). The existing
no-hardcoded-paths rule caught `/opt/clay-source` in the new library. Fix:
inject the source root from the isolated Modal runner, matching C0's pattern;
do not weaken the repository guard. A separate synthetic attempt-2 was already
building from the prior snapshot and remains preserved; final verification
must bind the corrected implementation hash, not that stale snapshot.

## 9 December 2026 - C1 synthetic runner import ordering

Corrective evidence: copy=True alone did not resolve the error; synthetic
attempt-2 `ap-AayGVkK63SZIqBuQFh9BCM` failed at the same startup import and
was stopped. Metadata-only app `ap-2dGlohJJpdSCNGSIWwP5Sb` saved
`checkpoint-import-paths.json`: the new baked module existed, but sys.path
selected `/root/src` (Modal automatic mount) before `/root/vizag/src`.
Final correction explicitly prioritizes the baked package at worker import
and asserts its origin before importing C1. No package reinstall or widening
of transfer scope. Synthetic attempt-3 uses a new reservation; prior jobs stay.

First synthetic test app `ap-6V6xbEmDpvTyftQOWmmVuC`, call
`fc-01M9DHPCJ4GK6R4TF83MSRS7SJ`, failed before function entry:
`ModuleNotFoundError: src.models.clay_checkpoint`. The frozen C0 image contains
older src; live mounts were not available during top-level runner import.
Modal repeated container startup despite function retries=0. Stopped the app;
no weights, B2, project data or model computation occurred. Preserve attempt-1
reservation/job. Fix: bake only current src/tests into a derived image using
copy=True, preserving the frozen base dependencies and upstream sources. Use
new create-only synthetic attempt-2, not the failed attempt reservation. First
stop command requested interactive confirmation and aborted without stopping;
reissued with explicit --yes. Regression runs are separate from these tests.

## 9 December 2026 - C0 dependency inventory overlays

C0 passed, but inspection found raw importlib distributions included duplicate
idna and typing-extensions metadata from Modal's `/__modal/deps` overlay. The
saved `dependency-lock.txt` filename must not imply pip-ready installability.
Preserved that receipt and used the same tested image for a metadata-only
resolution call; recorded Python-selected versions/module paths in a new
`environment-resolution.json`. No package reinstall, encoder rerun or weight
download. Reuse image ID `im-3C6XhG1n2xPXj7jdBiWgU4`, with direct version
checks, rather than recreating from conflicting entries. No scientific failure.

## 9 December 2026 - Public source hashing and GSD contract

PowerShell could not construct HttpClient before loading System.Net.Http;
failure occurred before requests. Added `Add-Type -AssemblyName System.Net.Http`
and completed the five small public source/license hash reads. No weights,
project data or B2 were involved. Upstream source inspection also showed GSD
must be a scalar torch tensor, not Python float; clarified the specification
before implementing any real inference. Reconciliation suite completed with
661 passing tests on Modal and two existing warnings, no execution error.

## 9 December 2026 - Specification source discovery

Public metadata API URLs failed in the web renderer; read-only PowerShell HTTP
calls resolved code/checkpoint revisions, size and published LFS hash without
downloading weights. A guessed `src/preprocessing/masking.py` did not exist;
`rg --files` located `scl_mask.py`. Its unknown-class masking is distinguished
from the proposed adapter's explicit schema rejection. No data was changed,
no execution retried, and no checkpoint compatibility result is claimed.

## 8 December 2026 - Spatial uncertainty safeguards

Modal regression `ap-iS3vzFmUN0GOdlzatcSyOR`: **631 passed**, two existing
fixture warnings, 39.87 seconds. Added tests for exact zero paired differences
for identical candidates, deterministic resampling, rejected mismatched cells,
and grid-centre decoding. Initial `rg src/features/grid*` lookup failed on a
Windows wildcard; corrected search found `src/grid/build_grid.py`. No data or
scientific execution was affected. Geographic statistics run only on Modal.

## 8 December 2026 - Frozen benchmark safeguards verified

Modal regression `ap-5NCvMesdUjJDw3N1cSVWqY`: **628 passed**, two existing
fixture warnings, 26.48 seconds. New benchmark test prohibits fit and threshold
selection calls and checks that changing benchmark labels does not change
probabilities, frozen cutoffs or the development-selected candidate. Saved
receipt/estimator hashes and library versions are checked before remote
deserialization. Sources remain version/hash pinned; publication is prohibited.

## 8 December 2026 - Proxy regression verified

Modal app `ap-noraClHS6ePADMr6AMgsOk`: **627 passed**, two existing fixture
warnings, 28.55 seconds. The earlier report-key collision is resolved without
weakening the path check. A new pickle round-trip test verifies that returned
fitted estimators reproduce development probabilities without refitting.
The control-plane output guard now counts the exact formatted receipt bytes
before creating output files. No benchmark scoring or B2 writes are involved.

## 7 December 2026 — Proxy comparison regression

Modal run `ap-hE7qmc57MfO694RTtCkRuh` returned 625 passed / one failed:
the static no-hardcoded-path checker interpreted the report subscript key
`models` as a project directory literal. Renamed that JSON field to `candidates`
without weakening the checker or changing scientific calculations. Production
table preflight/fitting was withheld pending the regression rerun. Two initial
config lookups and one spatial helper lookup used nonexistent filenames; the
actual files were located with `rg --files` (`label.yaml`,
`spatial_block_cv.py`). These discovery errors changed no data.

**Latest recovery verified, 7 December 2026:** the cancelled individual-date
run was replaced by detached submission with a saved FunctionCall ID and
create-only duplicate guards. The replacement completed; all 36 panels were
collected, hash-checked and inspected. 617 tests passed on Modal. No source
rerun was needed during result collection. See
[full record](../docs/sentinel-individual-date-review.md). The original cancelled
attempt's transfer total remains unknown and is not included in the successful
attempt's 1,837,790,536-byte receipt.

Earlier composite checkpoint follows:

**Current checkpoint — 7 December 2026:** corrected Modal image review and all
12 diagnostic panels are complete. **602 tests passed** (two existing warnings);
all 36 cell-year checks passed. The run read exactly **350,145,520 bytes** in
1,339 requests, with zero B2 writes or model fits. TIFF-derived allowed-block
planning and plain-JSON failure handling resolved the earlier execution failure.
Four reversal cases remain scientifically unresolved; Phase 8 remains paused.
Earlier failed-run/pending-review statements below are historical, superseded by
the [completed findings and next scientific gate](../docs/sentinel-image-review-findings.md). No relabelling or Git
publication occurred.

Every bug hit during implementation, with root cause and fix, so a future session never re-debugs the same
thing. Log a bug here **before** reporting back to the user for the part it occurred in.

| Date | Symptom | Root cause | Fix | Files affected | Phase/Part |
|---|---|---|---|---|---|
| 2026-12-07 | Feature CSV worker failed before B2 access | Export module imported local `modal_app` during remote hydration; that helper was not mounted | Restricted image construction/import to local control plane; defined remote secret reference independently. First run `ap-fGqdKG5IgAUX3it1jg7Z7a` retained | `export_features_csv.py` | CSV export |
| 2026-12-07 | Individual-date run interrupted without completed local receipt | Modal logs report local-client disconnect and InputCancellation | Preserved preflight and logs; no blind raster rerun. Durable result recovery must precede continuation | `ap-I8Nsb3wC2kRsoiH2r4iOLL` | Individual-date review incomplete |
| 2026-12-06 | Patch review hit transfer ceiling, then GDAL read failure and local exception deserialization failure | 256 MiB underestimated compressed-block workload; local control plane intentionally lacks Rasterio exception class | Stopped without retry. Pending: TIFF tile-size preflight and plain-JSON failure receipts. No completed panels, no corruption conclusion. A documentation patch context mismatch was corrected without changing data | Patch run `ap-cQrA6JCvy8TPA9YEsCEGeO` | Image review, unresolved |
| 2026-12-06 | Metadata-run terminal session no longer available during follow-up | Terminal process handle expired after run | Verified saved 52,032-byte completion receipt, matching executor hash, and existing app completion log. No rerun or repeat transfer | Execution evidence only | Image-review metadata |
| 2026-12-06 | Proposal called published grid footprints clipped polygons | Source inspection showed full 500 m squares with AOI fraction attributes | Corrected proposal and receipt geometry note before execution; preserved exact published geometries, no added boundary transfer | Image-review proposal/executor | Image-review metadata |
| 2026-12-06 | Repeated local source searches rejected Windows wildcard path operands; an unmatched search also returned exit 1 | Globs were incorrectly passed as literal paths; no-match is not a runtime pipeline failure | Reported search failures and used literal directory paths. No remote run, data transfer or mutation; all image-review execution remains pending | Source lookup only | Image-review preparation |
| 2026-12-06 | Prior regression terminal process unavailable; existing Modal log query returned no output | Session no longer retained; prior completion cannot be established | Did not claim a pass. Reissued approved Modal regression before data audit; no audit receipt existed and no real-data retry was made | Execution evidence only | Sentinel cell audit |
| 2026-12-03 | Read-only `rg` lookup rejected literal Windows glob paths | Wildcards passed as path operands | Repeated lookup using directory paths and `-g` filters. No data/file mutation or runtime audit failure | Local source lookup only | Sentinel cell-audit preparation |
| 2026-12-03 | Airbus documentation URL and Bhoonidhi manual direct open failed; Bhoonidhi catalogue returned only application shell | Public-page access/interface limitations, not a demonstrated project authentication or dataset error | Reported failures; used other official documentation/search extracts with explicit limitations. Exact AOI scene search remains unperformed; no scraping, credential provisioning or imagery substitution | Documentation research only | Reference-source discovery |
| 2026-12-03 | Read-only Step 2 lookup referenced a nonexistent `built_fraction.py`; publisher paper page was inaccessible | Guessed filename and remote publisher access limitation | Used `rg --files` and actual `dynamic_world.py`/`growth_labels.py`; read accessible primary-paper copy. No execution/data error, no project transfer or scientific result changed | Documentation research only | Scientific review Step 2 design |
| 2026-12-03 | A local optional display command failed with `EmptyPipeElement` after the successful scientific audit | A PowerShell `foreach` statement was piped directly without a subexpression | Stopped that display command and used the already saved aggregate receipt for documentation. No audit rerun, data change or scientific-result correction was needed; Modal audit and 520 tests had passed | Local control-plane display only | Scientific review Step 1 |
| 2026-12-02 | Initial Phase 7.1 Modal suite: 486 passed, one static-path lint failure | The filename-safety character string began with a slash and was misclassified as an absolute project path | Expressed the forbidden filename characters as separate tuple entries; kept the existing lint rule unchanged. Also anchored the artifact-only `models` ignore rule at the repository root so `src/models` source is not silently ignored. No production training or B2 writes | `src/models/base_trainer.py`, `.gitignore` | Phase 7.1 |
| 2026-12-02 | First Phase 6 no-write calculation rejected every spatial-block candidate | Equal-height northing bands had very unequal eligible training counts in the irregular coastal AOI; 2 km blocks produced a 4.055 maximum/minimum fold-size ratio, above the declared 4.0 cap | Balance contiguous whole-block bands by training-record counts, without class values or holdout data; retain the original size cap and 500 m buffer; add shuffle/class-invariance regression coverage | `src/splitting/spatial_block_cv.py`, `tests/unit/test_phase6.py` | Phase 6.3 |
| 2026-12-02 | Initial Modal inspection selected the CLI default workspace instead of production | Default profile was `charanch53030` | Explicit process-scoped `MODAL_PROFILE=sankar132095`; verified remote Python 3.12 and production secret; no persistent profile change | Phase 6 run commands | Phase 6 infrastructure |
| 2026-11-14 | First Phase 5.3 regression gate reported four failures before any B2 access | The new synthetic fixture accidentally reused one cell-transition key; the production uniqueness validator correctly rejected it | Assigned distinct synthetic cell IDs, retained the strict uniqueness check, and reran the full Modal suite successfully (436 passed) | `tests/unit/test_threshold_sensitivity.py` | Phase 5, Part 5.3 |
| 2026-11-14 | First Phase 5.2 build stopped before publication with `AttributeError` while validating Phase 4.4 provenance | Phase 4.4 stores manifest outputs as a list, while the new reader initially assumed a mapping | Added a tested exact-key parser supporting both list and mapping representations, then verified hash and byte size before the successful create-only rerun | `src/labels/growth_labels.py`, `tests/unit/test_growth_labels.py`, `modal_app.py` | Phase 5, Part 5.2 |
| 2026-11-14 | First cell aggregation stopped before writes because three clipped boundary cells had no valid 10 m pixel centre | Tiny edge polygons can be smaller than the raster sampling support; requiring every polygon to have a centre-selected pixel would force fabrication or dropping rows | Preserve all cells, add `evidence_available`, keep zero counts and null evidence metrics only for unsupported slivers, and validate this policy explicitly | `src/labels/dynamic_world.py`, `tests/unit/test_dynamic_world.py`, `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-14 | First four-epoch audit tried `min()` on an empty block outside the irregular AOI | Completely outside-AOI raster blocks correctly contain no valid pixels | Count AOI/nodata consistency first, then skip numerical reductions for empty blocks; rerun passed with zero writes | `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-13 | 2020 batch stopped on transient Earth Engine HTTP 500; first resume collided safely with completed 2018 and a later retry exposed a missing `time` import | Combined retry began at an immutable completed epoch; tile reads lacked bounded transient retry; retry dependency import was initially in the wrong function scope | Added epoch-specific resume actions, fresh-URL retries for 429/500/502/503/504 with bounded backoff, corrected import scope and regression tests; 2020/2024 completed without overwrite | `src/labels/dynamic_world.py`, `tests/unit/test_dynamic_world.py`, `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-13 | Spatial review showed valid Dynamic World pixels across the full rectangular grid outside the buffered GVMC AOI | Contract 5.1.0 unmasked Earth Engine output but never applied the approved boundary geometry | Preserved 5.1.0 as superseded evidence; contract 5.1.1 hash/version verifies and applies the AOI mask, then independently requires exact inside/outside validity | `configs/built_up_preflight.yaml`, `modal_app.py`, `src/labels/dynamic_world.py` | Phase 5, Part 5.1 |
| 2026-11-13 | Dynamic World pilot failed during two-band scientific QC after all temporary COGs were generated; B2 writes remained zero | A 2D validity mask was applied as though it indexed the first axis of a `(2, height, width)` array | Added `built_statistics_qc`, explicitly validates `values[:, valid]`, shared nodata masks, finite values and `[0,1]` bounds; added success and partial-nodata regression tests; 414 Modal tests passed and the create-only rerun completed | `src/labels/dynamic_world.py`, `tests/unit/test_dynamic_world.py`, `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-13 | First raster-download pilot received `earthengine.thumbnails.create` denied; no B2 object was written | Earth Engine Viewer permits metadata computation and thumbnail retrieval but not creation of a downloadable evaluated raster | Created and assigned project custom role `vizagEarthEngineThumbnailCreator` containing only `earthengine.thumbnails.create`; deliberately avoided broad Writer access; verified with a 64x64 zero-write probe | Google Cloud IAM, `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-13 | Exact Dynamic World match returned zero for some approved L2A scenes | Dynamic World has independent source eligibility and its tile `system:time_start` differs from the L2A product sensing token; not every selected Phase 3 scene has an output | Verified identity using the Dynamic World index sensing token and tile, then replaced scientifically invalid one-to-one matching with complete eligible epoch-window collections | `src/labels/dynamic_world.py`, `tests/unit/test_dynamic_world.py`, `modal_app.py` | Phase 5, Part 5.1 |
| 2026-11-12 | First feature-assembly production attempt stopped before its first B2 write because 12 satellite rows per index field and 60 terrain rows were reported as unexpected nulls | The initial Part 4.4 validator treated every source-feature null as invalid, although the approved Part 4.2 evidence deliberately retains zero-support edge cells as ineligible rather than fabricating values or dropping rows | Accept a source mean null only when its matching usable/valid pixel count is zero and the assembled row is model-ineligible; continue to fail on any eligible-row source null. Added regression coverage, reran 405 Modal tests, then completed the create-only production run | `src/grid/feature_assembly.py`, `tests/unit/test_feature_assembly.py`, `docs/phase-4.4-completion.md` | Phase 4, Part 4.4 |
| 2026-11-10 | Initial QC test run passed 357 tests but produced 36 new affine-coordinate deprecation warnings | New QC sampling used affine `*` tuple multiplication; the installed library recommends `@` | Switched the sampling transform to `@`; final Modal suite passed 357 tests with only the existing all-NaN synthetic warning. Production QC then completed without errors | `src/preprocessing/gate_review.py` | Phase 3 gate review |
| 2026-11-10 | New archive-audit regression: 314 passed, one test failed reading a missing validation markdown file in Modal | The test depended on a local report, while the established image intentionally includes only source, tests, configs and project metadata | Replaced the report-file dependency with self-contained config/contract consistency assertions; rerun passed all 315 tests. The subsequent real read-only B2 audit passed | `tests/unit/test_archive_audit.py` | Phase 3, Part 3.7 audit preparation |
| 2026-11-10 | In-memory archive-audit launch rejected local Python 3.11 versus remote Python 3.12; an earlier SDK profile probe also raised `KeyError: 0` | `serialized=True` introduced a version-matching requirement absent from the working source-code workflow; the profile probe treated Modal config as an iterable | Use supported `modal profile list` and the established source-based `modal run -e main modal_app.py --action part3-storage-audit`; no local Python reinstall, credential recreation or VS Code restart required | `modal_app.py`, `src/storage/archive_audit.py` | Phase 3, Part 3.7 audit preparation |
| 2026-11-06 | Modal rejected the Part 3.5 function definition: disk request 20,480 MiB was below the accepted 524,288 MiB minimum | `ephemeral_disk` requests increase Modal's default 512 GiB quota; it is not a way to request a smaller 20 GiB quota | Removed the unnecessary override and used the default quota. Registration, regression tests and the production run then succeeded | `modal_app.py` | Phase 3, Part 3.5 |
| 2026-11-05 | Two complete 32-scene hash passes reached manifest publication but B2 returned malformed/closed HTTP responses and left the manifest absent | Backblaze's S3 Put Object documentation does not list `If-None-Match`; the AWS conditional header was not a supported create-only mechanism on this endpoint. Hash results were initially held only in orchestration memory | Added identity-validated Modal Dict checkpoints; refuse current or historical manifest versions; issue exactly one documented ordinary PUT to an absent key; after an ambiguous response perform read-only reconciliation only. The next run created one verified manifest version | `modal_app.py`, `src/preprocessing/extraction_batch.py`, `tests/unit/test_preprocessing_extraction_batch.py` | Phase 3, Part 3.3 |
| 2026-11-05 | The Phase 3.3 pilot uploaded both COGs but failed when reopening the `.tif` outputs through GDAL `/vsis3/` | `CPL_VSIL_CURL_ALLOWED_EXTENSIONS` allowed the source `.jp2` and `.zip` extensions only, so GDAL rejected the output GeoTIFF path before schema validation | Added `.tif` to the shared allowlist with regression coverage; added a read-only output-status check and checkpoint-safe pilot resume that validates a complete existing pair without overwrite and fails closed on a partial pair. The preserved outputs reopened successfully. | `src/preprocessing/read_strategy.py`, `tests/unit/test_read_strategy.py`, `modal_app.py` | Phase 3, Part 3.3 pilot |
| 2026-11-04 | Modal preempted the 32-scene nodata scan after scene 21 and restarted from scene 1 | Batch results existed only in container memory, so the platform retry repeated completed work | Split validation into independently retryable 8-scene epoch units at concurrency 2; all four completed. Production extraction must checkpoint each scene in the manifest | `modal_app.py` | Phase 3, Part 3.3.1 |
| 2026-11-04 | Complete metadata validation initially reported B02/B03/B04/B08 absent | Product XML uses B2/B3/B4/B8 while SAFE filenames use zero-padded B02/B03/B04/B08; validator compared different valid naming conventions | Canonicalize numeric physical-band names to zero-padded codes while preserving B8A; add regression coverage; 231/231 Modal tests and corrected 32-scene scan passed | `src/preprocessing/radiometry.py`, `tests/unit/test_preprocessing_radiometry.py` | Phase 3, Part 3.3.1 |
| 2026-11-04 | Modal rejected the Part 3.2 function definition before execution because `ephemeral_disk=2048` was below the platform's accepted range | The unnecessary explicit disk override used an invalid current Modal resource value; SCL triage keeps one small window in memory and creates no raster intermediates | Removed the override and used Modal's default ephemeral disk; reran registration/tests successfully (226/226), then completed the real run | `modal_app.py` | Phase 3, Part 3.2 |
| 2026-11-04 | Three new catalogue tests failed because L2A products were recorded as level `2A`, causing false `no_complete_l2a_candidates` results | The normalization removed `MSIL` from `MSIL2A`; the desired normalized level is produced by removing only `MSI` | Changed normalization to `removeprefix("MSI")`; reran the full remote suite successfully (219/219) | `src/preprocessing/catalogue.py` | Phase 3, Part 3.1 |
| 2026-11-04 | First Modal CLI invocation failed with a Windows `charmap` Unicode error; after retry, the regression suite stopped at collection because `matplotlib` was missing | Windows control-plane output was not forced to UTF-8, and the initial Modal image dependency tuple contained only the Phase 3 subset instead of every dependency declared in `pyproject.toml` | Run Modal CLI with `PYTHONUTF8=1`; add an explicit `main(action)` dispatcher; align the remote image with the complete project dependency set. Remote rerun passed 211/211 tests. | `modal_app.py` | Infrastructure v0.2.0 prerequisite |
| 2026-09-29 | `boto3` S3 calls to B2 (`head_bucket`/`list_objects_v2`) failed with `InvalidAccessKeyId: Malformed Access Key Id` (403), repeatedly, across multiple regenerated secrets | The credential in use was the **Master Application Key**, whose `keyID` always equals the 12-char Account ID. This is valid for B2's native API (confirmed via direct `b2_authorize_account` call — succeeded every time) but is rejected by B2's S3-compatible gateway, which requires a real non-master Application Key's longer (~25-char) `keyID`. Compounded by an earlier, separate mistake: the `BUCKET-ID` env var holds B2's internal bucket ID (hex), not the bucket *name* the S3 API's `Bucket=` parameter needs. | Created a genuine non-master Application Key scoped to the bucket (25-char keyID, 31-char secret) via B2 console → App Keys → "Add a New Application Key" (not "reset master key"); used the real bucket name (`satilliate-images`, from the console) instead of `BUCKET-ID`'s value. | `.env` (user-side), no repo code | Phase 0, Part 0.4 |
| 2026-10-10 | `pip install rasterio rioxarray geopandas ...` produced a dependency-resolver conflict: `scikit-learn`/`matplotlib`/`scipy` require `numpy<2.0`, but the current `rasterio`/`geopandas`/`rioxarray` require `numpy>=2.0` | The Studio's pre-installed ML packages (`scikit-learn 1.3.2` etc.) predated numpy 2.0 and were older than this project's own `pyproject.toml` pins; installing the geospatial stack piecemeal upgraded numpy without upgrading its dependents | Upgraded the whole numpy-dependent set together in one `pip install` call (`numpy`, `scikit-learn`, `matplotlib`, `scipy`, `pandas`, `xgboost`, `lightgbm`, `shap`) so pip's resolver picked one mutually-compatible set; verified with `pip check` (no broken requirements) and a full cross-import smoke test. Updated `pyproject.toml` pins to match the new tested-compatible versions (numpy 2.x, scikit-learn 1.9.x, etc.) instead of the original Part 0.1 guesses. | `pyproject.toml` | Phase 0, Part 0.4 |
| 2026-10-10 | Real inventory run showed 352 objects (24%) misclassified as generic `other` instead of `sentinel2` | `product_id.py`'s regex only recognized the full per-scene product-ID naming; the bucket also has a second, shorter "mosaic" composite naming with no tile/baseline (`S2A_20180103T045201_R076_refl.tif`) | Added `_MOSAIC_RE` and a `mosaic_derivative` format branch; extended completeness grouping in `inventory.py` to cover it | `src/acquisition/product_id.py`, `src/acquisition/inventory.py` | Phase 2, Part 2.1 |
| 2026-10-10 | After the fix above, 280 objects were still `sentinel2/unrecognized` — turned out to be the entire raw archive | The raw zipped archive is named `<product_id>.SAFE.zip`, not plain `<product_id>.zip` as the parser assumed; this is also what caused the premature "A1 confirmed, no raw archive" note from Part 0.4 to be wrong (that was a 10-key sample that happened not to include any `.SAFE.zip` files) | Added `.SAFE.zip` as a second recognized zip-remainder pattern | `src/acquisition/product_id.py` | Phase 2, Part 2.1 |
| 2026-10-10 | `test_no_hardcoded_paths` false-flagged two literals in new Part 2.3 code: a dict key `"results"` in a return value, and `"/IMG_DATA/"` used as the right operand of an `in` membership test | The lint's `_looks_like_project_path_literal` heuristic matches by string VALUE only, with no awareness of syntactic context — a dict key or a substring-test operand can coincidentally match a project top-dir name or a leading `/` even though neither is ever used as a path | Added `_non_path_usage_ids()`: exempts `ast.Constant` nodes that are dict keys or operands of an `In`/`NotIn` comparison, with 3 regression tests (including one proving the exemption isn't a loophole for a real hardcoded path used as a dict *value*) | `tests/unit/test_no_hardcoded_paths.py` | Phase 2, Part 2.3 |
| — | *(none else yet)* | | | | |

## Known plan-level risks to watch for (not bugs yet, but flagged in `plan.md` as likely failure points)

These aren't bugs — they're places `plan.md` itself calls out as high-risk. Move a row to the table above
if/when it actually manifests as an issue.

| Risk | Where it's called out in `plan.md` | Why it matters |
|---|---|---|
| Finite spectral-index extremes from negative corrected reflectance and denominator cancellation | Phase 3, Part 3.6 actual QC finding, 2026-11-10 | 2018 has rare but severe range excursions; 2022 has 12 slight outliers in each of three indices. Full source/hash/formula audits pass; preserve the outputs, but review spatial/source context and approve a downstream policy before means/features/models. Do not silently clip or treat the extrema as physical vegetation/built-up scores. |
| Feature leakage across epochs | Phase 6, Part 6.1 | "the single most likely way this project fails a viva" — leakage check gate cannot be skipped |
| Epoch has only L1C or too few clear L2A scenes | Phase 3, D10 / Part 3.1 | Could invalidate the temporal design (2018/2020/2022/2024-25) if ignored |
| SCL misclassifying bright/dark roofs as cloud/shadow | Phase 3, Part 3.4 | Known limitation; must be documented, not silently accepted |
| Mixed Sentinel-2 processing baselines (BOA_ADD_OFFSET) | Phase 3, D5 | 2018 vs 2024 NDBI difference could reflect a processing change, not real growth, if offset isn't applied |
| B2 assumption A1 (raw data actually in B2, not just local/external drive) | Phase 2, Part 2.1 | If false, first job becomes uploading 190 GB to B2 before any old disk is deleted |
# 13 December — controlled Clay screen offline fixture correction

First screen regression: 142 passed, one failed, 10 known Rasterio warnings.
The zero-difference bootstrap fixture occupied only four 5km blocks, violating
the deliberately retained minimum-five-block gate. Expanded the synthetic map
to 16 blocks; no production gate loosened. Added full synthetic local-raster
extraction/legacy-mask/pooling/golden-vector and regularized-selection tests.
Attempt1 evidence retained; no B2/weights/fits in the failed offline run.

