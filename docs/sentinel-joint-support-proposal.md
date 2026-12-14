# Joint Sentinel / Dynamic World seasonal-support audit

## Status and purpose

### Latest (13 December 2026): diagnostic completed from saved evidence, zero B2

The 12 missing final-pair records (20240330, 2024 date index 7) did not need
re-decoding. The hash-pinned prior statistics already bound by this audit
(`prior.json` = review-1.4.1 patch-review receipt, SHA `9649158d...`) record
2500/2500 valid core pixels for 8 cells and 0/2500 (SCL 0, non-finite) for 4.
Those counts determine each 50x50 mask uniquely, and the audit had reproduced
the same statistics exactly for all 276 decoded cell-dates. Any other count
would have stopped the run; no positions were guessed or bounded.

`joint_support_completion_job.py` ran on the tested image plus three new files:
42 tests passed in 3.26 s, outbound 0, Python 3.12.10. App
`ap-87kCqgebCbV1X1bj1onmkr`, call `fc-01M9QFERDCZXN2P7WA91KNE49Q`. Receipt
`results/scientific_design_review/clay-design-1.0.0/joint-support-completion-attempt-1.json`,
SHA-256 `8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a`.
An all-valid DW-only reference computed by the same code reproduced the saved
DW expansion review's built counts and predicates exactly.

| Minimum valid dates | Scorable cells | >=10pp changes vs DW-only (full / selected) | Full-vs-selected disagreements 2020-22 / 2022-24 |
|---|---:|---:|---:|
| 1-4 (4 = production rule) | 12 | 0 / 0 | 0 / 2 |
| 5-7 | 8 | 0 / 0 | 0 / 2 |
| 8 | 8 | 3 / 1 (tiny subsets, e.g. n=2) | 0 / 0 |

At the primary rule, 11 cells keep all 2500 AOI pixels and E1474_N3901 keeps
2353. All four drop/rebound declines and rebounds persist under both observation
sets. For 11 of 12 cells the primary support does not depend on the final-date
mask at all; only E1474_N3901 uses the count-determined mask. Four cells have
exactly four valid 2024 acquisitions, the production minimum: no margin.

**Answer to the audit question:** on these 12 outcome-selected cells, restricting
to pixels with >=4 usable Sentinel observations does not change any >=10pp
decision relative to DW-only support. Observation-set sensitivity (full vs
selected DW dates) remains the larger effect. This is a diagnostic of seasonal
support, not per-acquisition joint masking, citywide label error, physical
truth, the 2022 dip's cause or prospective eligibility. The B2 503 on the final
reflectance object is unresolved and may recur for a pipeline that reads it;
future availability cannot be inferred with certainty from earlier failures.

### Earlier: approved503 retries exhausted; execution stopped

12December2026: frozen-source test2 passed **106tests in8.65seconds**, outbound0
(9known synthetic Rasterio warnings). Same image`im-0HKeyu8VKFQxGQdRwkRQ2K`
passed the source/environment gate. Live app`ap-01ohHD9gHHSEXqmBKrmh5t`, call
`fc-01M9KA7P4PNJDY1CMWTXY3NZK3`, stopped after20.463919961seconds.
The first exact-version range126091264-126353407 returned **503ServiceUnavailable
on all three attempts**, separated by1second and2seconds. No fourth attempt.
3GETs/1HEAD,786432reservedbytes,0completedpixelbytes. Reservations count failed
attempts; they are not successful download bytes. Original23pairs/276records
remain recovered with identical mask/lock hashes. No further network request,
full-batch restart, label change, fitting, weight download or Git publication.

Evidence: `joint-support-retry-attempt-1/receipt.json`, SHA-256
`d2eca1d9115116c1be46c9dc60fa9ac2b0c4d81a0cf834e273b993c54cf290b7`;
test2 receipt SHA`421d295db1481e2c35aeb7051038eb47bb078d265429ba762e1917a51116ee90`.
Both are under`results/scientific_design_review/clay-design-1.0.0/`.
Earlier test1 passed its uploaded snapshot, but a strengthened local accounting
module/test changed during image construction; the handoff hash gate correctly
blocked it. Preserved mismatch receipt, then froze sources and retested. A local
diagnostic quoting failure occurred before execution; collection used a small
control script instead. Neither problem triggered B2 reads or was hidden.

**Joint-support audit is not complete.** Retry policy now works within its
approved bounds, but does not repair a continuing upstream503. The service code
does not establish throttling, corruption, or a label/scientific cause. Next
execution needs a separately approved, bounded download-path/service diagnostic
or a later retry; do not keep spending the same scope automatically. Do not run
the success-only offline review on this failed result. All earlier pending/
unapproved/current headings below describe historical checkpoints.

### 12 December: bounded503 exception approved; offline tests passed

User "yes do" approved the proposed exception below. A separate final-pair
reader implements it without relaxing the original fail-on-first-error readers.
106 Modal tests passed in9.31seconds, outbound0, including injected503recovery,
terminal/non503 errors, exact-version/range identity, byte/request/retry ceilings,
Retry-After and failed-attempt accounting. Image`im-tDgMJDpxL7owMJ2IhI2Nff`.
Live execution has not started at this checkpoint. No model/label/accuracy claim.
Earlier unapproved/pending statements below describe historical status.

### Latest: final-pair resume stopped on503; bounded retry exception proposed

The resume passed92offline Modal tests in8.89s,outbound0, then reused the23
saved pairs without reading them again. App`ap-LBuZdfux40tMG7OyijQ5UL`,call
`fc-01M9K8WVT4F6QWPYW733XPNJ7Z`, image`im-g6dUjtPRzdJOiwuh9U4Btn`.
The first probe succeeded. A later GET126353408–126615551 returned B2HTTP503
ServiceUnavailable. Stopped after35.800031196s,49GET attempts/1HEAD,
12,845,056reserved /12,582,912completedbytes. No retry, no source switch or
success-only review. The23-pair partial masks and lock retain their exact old
hashes. New failed receipt SHA-256:
`6c1323b72eb0e54c8e812d1b72e585b3abf8f5416b416bb08cf7cba0ce29a615`.

Backblaze's [official integration checklist](https://www.backblaze.com/docs/cloud-storage-integration-checklist)
recommends honoring Retry-After or exponential backoff beginning at1second for
503responses from nonupload APIs. This supports bounded retry handling; it
does not prove rate limiting or corruption in this case. The observed code is
ServiceUnavailable, notSlowDown. Current user stop-on-error requirements take
precedence: **no retries were enabled or performed**.

Proposed NEW exception, **not approved/implemented/executed**:

- Only idempotent version-pinned rangeGETs returning HTTP503 may retry.
- At most3attempts perrange, at most20extraGETattempts across the whole run.
  Preserve the exact key/version/range; never switch source or resolve latest.
- Backoff1then2seconds, respect Retry-After up to30seconds; if waiting longer
  is requested, stop rather than silently extending the scope. No SDK/function
  retries or whole-run restart. Every attempt reserves bytes/requests first and
  is retained in the audit, including503responses.
- New ceiling55,889,211bytes /214GETattempts /2HEADs for the same finalpair,
  including at most5,242,880extra reserved bytes. All other errors stop atonce;
  exhausted503limits also stop with23-pair checkpoint recovery.
- Same2CPU/4GiB/Python3.12,600secondworker,540secondchild; expected1–5minutes
  plus tests/builds; estimatedCPU/RAM underUS$0.02excludingcharges,notbillingcap.
- Fresh create-only output, <=8MiB, no B2writes, weights, fitting, labels or Git.
  New transport/fault tests and updated offline accounting review must pass
  before running. Prior fresh scopes are consumed, not silently renewed.

This is a meaningful exception to the error policy and needs explicit approval.
Do not repeat the1.84GBbatch or silently continue one-shot resumes instead.

### Current: final-pair resume approved and implemented; testing offline

User "continue" authorized the described final-pair-only scope:50,646,331new
bytes,194rangeGETs,2HEADs, no repeats on error. New executor binds the partial
receipt/mask/lock hashes, all276record identities and prior daily statistics,
the same scope/policy and exactly the first23acquisitions. Uncommitted last-date
slots must remain empty placeholders until freshly decoded. Only the final
two pinned objects are accessible. HEAD validation precedes a first GET of
failed block481; that block remains cached for decoding within the same194GET
ceiling. No new allowance for other46objects or another full batch.

Fresh offline Modal tests are running; no live resume submitted yet. Proposed
runtime2CPU/4GiB/Python3.12,600second worker timeout,540second supervised child,
retries0. Expected1-3minutes plus builds/tests, requested CPU/RAM estimate below
US$0.01excluding other charges—not a billing cap. New create-only output
`joint-support-resume-attempt-1/`, same8MiB ceiling, no B2output paths/writes,
weights,model fitting,label replacement or Git. Any new failure preserves the
23-pair seed checkpoint; only complete288record output may enter final review.

### Latest: attempt2 captured B2 HTTP503;23 completed pairs recovered

12DecemberIST: the fresh approved rerun stopped at the final March2024
reflectance decode. The retained first exception is **ClientError, HTTP503,
ServiceUnavailable, GetObject**. This establishes the second attempt's service
error, not image corruption or the still-unknown first attempt's cause. No retry,
source replacement, dependency change or guard relaxation followed the error.

Attempt2:1,799,727,117reserved /1,799,464,973completedbytes,6,873GET attempts,
47HEAD attempts,1,047.626991518s. Failed262144byte interval
126091264–126353407 returned0completedbytes. Logging/checkpoint fixes worked:
**23 complete scene pairs /276daily records** were returned as explicitly
partial masks and identities. The missing final date is not usable data;
unpopulated NPZ positions must never be interpreted as observed zero support.
No complete joint-support summary or success-only review was produced.

New outputs under `joint-support-audit-attempt-2/`:

|Artifact|SHA-256|
|---|---|
|receipt.json|`a0816d0506e326fb68ffaa0f7bcd0679cbf5549630bc2dc7f26a587e8c15679f`|
|sentinel_support_masks.npz (31,375bytes)|`da3e66a0c1fff4c10da4860fd37954f0df1fc7ed7c3fccfec0b934a417a4de31`|
|source-lock.json (269,477bytes)|`882308558dd483faaca6771e42a15025a90d7a7774bc829ae6a9befd68561c54`|

Next proposed scope, **not yet approved/executed**: resume only the final pinned
reflectance/SCL pair. Its saved envelope is50,646,331bytes /194rangeGETs /2HEADs
(reflectance50,069,504bytes/191GETs;SCL576,827bytes/3GETs). Reuse all23completed
pairs and cached DW/boundary. Test the previously failed allowed block first,
retain it in the same decoder cache/budget, and stop immediately if503persists.
Do not repeat the whole1.84GBbatch. Bind partial hashes, exact276record identities,
config, scene dates and versions before merging the final12records. A new
tested resume executor and fresh explicit scope are required; no automatic
retry/backoff is currently authorized. No active jobs, fitting, label changes,
B2writes or Git publication. Scientific gate remains open.

### Current: reliability fixes verified; fresh bounded attempt2 running

12 December IST: user requested resolution and rerun. Added first-error
classification (exception type, optional service code/status and message hash;
no raw credential-bearing message), plus fsynced per-scene mask/lock checkpoints
with exclusive commit markers. Parent returns the latest committed partial
checkpoint on handled failure or child crash. Tests verify late failure after
23 completed pairs, interrupted/uncommitted files, corruption and no overwrite.
These protect against child-process failure, not total cloud-host/container loss.

**80 offline tests passed5.81s**,outbound0, on image
`im-b03m5A20MWZ5tSMfIDeswX`; app`ap-Avqrezmu0oLpX14jgRfebr`,
call`fc-01M9K6M61V1SN0X93ZZRT7M51A`. Fresh live2 app
`ap-RHgrRQpUu0qXem86ufKRCh` uses the same tested image and an additional
1,837,790,536-byte /7,019GET /48HEAD maximum, not the consumed old allowance.
New create-only `joint-support-audit-attempt-2/`, same8MiB output ceiling;
no fitting, label changes, source writes or automatic retry. This fixes
diagnostic/recovery gaps; it does not retrospectively establish attempt1's
transport cause or guarantee that network access cannot fail again.

### Latest: live attempt failed; no retry or scientific completion

The approved live attempt stopped after566.48352414s at the final March2024
reflectance decode. Receipt status `joint_support_audit_failed`, error type
`RasterioIOError`, transport latch true, no unplanned-request record. Child
exit0 means the failure was caught and returned, **not** that the audit passed;
it did not time out. 6,872 GET attempts /47 HEAD attempts,1,799,464,973reserved
bytes and1,799,202,829completed bytes, within caps. The final reserved262144byte
interval125829120–126091263 has zero completed bytes. Its original transport
exception/status was not retained; do not claim HTTP500, network timeout,
source corruption or a cap denial from this wrapper symptom alone.

Saved failure receipt SHA-256
`eebd4286945dce28fdea74bd04dd9dd9e1b2e1a3500cb42d19a1ea6dde09f2bf`.
No source-lock/summary/mask artifact returned: arrays were serialized only
after complete success, so earlier in-memory scene masks are not recovered
checkpoints. No success-only offline review ran. No active jobs; no retries,
labels/models/B2objects/Git changed. The scientific gate remains open.

Before any separately scoped rerun: record the first redacted transport cause
before GDAL's safe EOF wrapper, and checkpoint per-scene masks and identity
records durably, preserving an explicit partial state. Test both fault paths.
Do not repeat consumed transfers under the old allowance or weaken read guards.
Earlier passing tests and running checkpoints below are historical.

Current execution checkpoint: **77 acceptance/regression tests passed in4.62s**
on Modal3.12.10,outbound0. Nine known pending-deprecation warnings arise from
synthetic Rasterio transform fixtures, not failed gates. Test2 app
`ap-VfhUSnyAwUMzkrv0Xyoef5`,call`fc-01M9K59YWZRQJMN5R087WHG9X7`,image
`im-WIXMQHEnTsIFn9r8ygv4iT`. Same-image live audit submitted:
app`ap-Ay6zT2KtpAXOt47MogW1QM`,call`fc-01M9K5BH7N6KW118CHDVPNP441`.
No live completion claim until its saved receipt and offline review pass.
Do not resubmit the occupied attempt. Final tests include preallocation NPY
header validation, exact read caps, native callback containment, child crash
accounting, pinned cached inputs and full synthetic mask/support execution.
The earlier76-test pass is preserved; final77-test receipt SHA
`5824b2da5275674f65abb45765af6f65bfff0d5ba9d7f1ef18eb31633594710d`.

Execution scope approved by user "okaay do it" after the exact budget was
presented. Guarded executor implemented; fresh offline Modal acceptance tests
are in progress. No live read has yet been submitted. Earlier "not authorized"
wording below describes the proposal checkpoint, superseded only for this exact
approved scope. No broader fitting/data/weight/Git scope is implied.

Prepared 11 December 2026. This is a new read scope, **not executed or authorized
for B2 access**. Offline Modal planning/tests are separate from execution.
The prior twelve-case DW comparison is complete and must not be downloaded again.

Offline preparation completed: **35 tests passed in 0.93 s**, Python 3.12.10,
outbound attempts zero, B2/pixel requests zero. App
`ap-MKYOoIwt7ICjVso95n00Pf`, call `fc-01M9K44X6JHNPKEPTH7J9YA3MK`, image
`im-46FsuKirDexx1XCycq95E5`. Planner receipt
`results/scientific_design_review/clay-design-1.0.0/joint-support-plan-attempt-1.json`
SHA-256 `f09ec4f750ef163e09f7d660d3a3c1fc33a9228f43b9a17c39f300705444bf29`.
The planner verifies all 576 smaller-window tile subsets and all candidate
intervals against the old successful decoder evidence. Its output explicitly
sets execution_authorized=false. This closes planning/testing of the pure
support functions, **not implementation/acceptance of a new live executor**.
No active jobs. Do not rerun this occupied planning attempt.

Question: do the measured fraction changes and numerical >=10pp comparisons
persist when evaluated only on ground pixels with usable Sentinel observations
and valid DW seasonal labels? This does not establish physical truth, explain
the 2022 dip or demonstrate predictive improvement.

## Exact input contract

- Same twelve cells, in original order, from
  `results/scientific_design_review/review-1.2.0/image-review-plan.json`.
  No replacement of reversals, controls or near-threshold cases.
- Same 24 selected scene acquisitions: eight each in 2020, 2022 and 2024,
  January–March, with 48 version-pinned reflectance/SCL COGs under
  `vizag-geoai/v2/processed/sentinel2/scene_stacks/contract-3.3.2/<year>/`.
  Full exact keys, VersionIds, sizes and manifest hashes are carried in the
  generated scope receipt; never resolve latest versions.
- Reuse the pinned saved AOI boundary and 36 saved DW NPY tiles from the
  completed canary/expansion; no fresh boundary or Earth Engine requests.
- Real mask configuration: **`configs/preprocessing.yaml`, `mask` section**.
  SHA-256 `9e421f1216dfb1277ec0af72f22a35fabfea25d0e542b7be02a13a2263019423`.
  The earlier attempted `configs/masks.yaml` lookup was a path mistake, not a
  data failure. No audit executed during that failed lookup.

## Geometry and validity rules

EPSG:32644, north-up 10 m grid, canonical 500 m / 50×50 core for each cell.
Read a **54×54 halo patch** per raster/cell: two pixels around the core.
Validate exact source transform, alignment, extent, six-band order
`B02/B03/B04/B08/B11/B12`, float32 / -9999 reflectance and uint8 / 0 SCL.
This audit does not normalize bands, apply another BOA offset or create embeddings.

Accept SCL 4/5/6/7; reject 0/1/2/3/8/9/10/11. Dilate classes 3/8/9/10/11
with the existing circular two-pixel footprint **before cropping the core**.
Reject unknown SCL classes. A valid pixel must also have finite, non--9999
values in all six reflectance bands. Apply the AOI pixel-center mask on the
50×50 core. Do not call this verified cloud freedom: SCL can misclassify surfaces.

Preserve scene/date binding and the chronological eight-date order. For pixel p:

`SentinelCount(p, year) = sum(valid(p, selected acquisition))`, range 0..8.

Primary diagnostic support uses **at least four observations**, the already
configured production composite rule. Also report all predeclared thresholds
1..8 descriptively; do not select one for the best target/model outcome.

For each year, intersect AOI, SentinelCount>=k and nonzero DW label counts
under both the full-season and selected-date seasonal products. Report per-year
paired support and the intersection across all three years. Compare both DW
modal-built fractions and exact >=10pp predicates on the same temporal support.
Use integer built counts for threshold arithmetic; empty support yields unknown,
never zero change or a negative label. Keep all twelve cells in the report.

**Claim boundary:** these are joint *seasonal support* checks, not matching
per-acquisition DW/Sentinel cloud masks. Stored DW NPYs contain seasonal modes
and counts, not daily label masks. The temporal intersection uses endpoint
information for diagnosis only; it must not define a prospective issuance cohort.
Existing production labels, eligibility, thresholds and benchmark stay unchanged.

## Read envelope and why it is conservative

The saved 74×74-window preflight and successful individual-date decoder receipt
already bind a safe superset of compressed tiles for the new 54×54 windows.
The planner checks every smaller window's tile membership and every candidate
byte interval against those saved successful range records on Modal.

The historical primary intervals are merged; they do not preserve a lossless
tile-index-to-offset map. Therefore this proposal does **not** pretend that a
smaller window automatically minimizes transfer or invent missing offsets.
Reuse the bounded measured superset, avoiding another metadata acquisition.

| Execution item | Proposed maximum |
|---|---:|
|Pinned B2 raster objects / HEAD attempts|48 / 48|
|Scene pairs / physical cell-date records|24 / 288|
|Raster windows, each 54×54|576|
|Aligned range GET attempts|7,019|
|Returned/reserved B2 range bytes|1,837,790,536 (1.84 GB)|
|Range block size|262,144 bytes|
|New EE / boundary requests|0 / 0|
|B2 writes / weights / fits|0 / 0 / 0|

This is a **new** allowance for joint masks, not reuse of the consumed earlier
panel or decoder allowances. Earlier workers retained statistics/hashes, not
the raw masks or reflectance arrays needed for this new calculation. Some old
bytes must be read again for the distinct calculation; no technical probe is
being repeated merely to recreate its evidence.

Only exact version-pinned HEAD/range GET operations; no List, whole-file GET,
uploads, copies, deletions or version lookup. Reserve requests/bytes before IO,
disable SDK/function retries, fail on redirects/version/size/status drift or
an unplanned decoder block. Preserve failure evidence and stop immediately.
Use the crash-contained native-boundary adapter and sticky failure latch from
the validated decoder, not the older uncontained RangeStore execution route.
The saved envelope is evidence of prior decoding, not a guarantee that every
future native decoder request will fit. Never loosen the guard on failure.

## Modal workload, output and validation gates

Proposed runtime: Python 3.12, 2 CPU / 4 GiB, sequential bounded source pairs,
1,800-second worker timeout, retries zero. Expected 10–25 minutes plus builds
and tests; this is an estimate, not a completion guarantee. Requested CPU/RAM
cost is approximately US$0.02–$0.06 at published base rates, excluding tests,
builds, API/transfer/storage charges and any excess CPU use. Not a billing cap.
Rate basis checked 11 December 2026: [Modal pricing](https://modal.com/pricing).

New create-only directory:
`results/scientific_design_review/clay-design-1.0.0/joint-support-audit-attempt-1/`.
Combined output maximum **8 MiB**, including receipt, source lock, summaries,
and a maximum 3 MiB numeric-only NPZ with bound core SCL, finite and valid masks.
No local raw reflectance arrays, model artifacts or B2 output paths. Preserve
the masks so this same diagnosis need not require another raster download.
Any NPZ acceptance must use allow_pickle=False and exact dtype/shape/name/size
checks; bind the 288 mask records to case/scene/date identities in the lock.

Before executing, require current-code offline Modal tests of policy/geometry,
halo dilation, source/mask/NPY identity, temporal support, empty support, integer
thresholds, exact source/byte/request guards, crash containment, and create-only
output contracts. Require a passing same-image receipt. The present planner
tests do **not** validate a live executor that has not yet been implemented.

After execution, validate all 48 identities, 288 records, native/transport
completion, byte counts, mask bounds/coverage and source lineage; then publish
the diagnostic summary locally without changing labels. Any scientific
conclusion remains qualified until independent reference review or an explicit
proxy-only research claim, Clay real-image acceptance and controlled evaluation.
