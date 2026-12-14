# Bounded Clay checkpoint compatibility proposal

## C1 completed on real checkpoint and L4 - 10 December 2026

User-approved attempt4 **passed**, status
`c1_checkpoint_synthetic_compatibility_passed`, gate completed. App
`ap-bTz1beETVoP10pXKD3Kthl`, call `fc-01M9GCHX54FCC6QQ1GC2N62TDB`.
Worker84.566s; startup/build additional. Python3.12.10, torch2.8.0+cu128,
NVIDIA L4, CUDA12.8, cuDNN91002, driver620.70.06. Same frozen C0 dependency
base; runtime code/test image `im-gXOtiXF01RbXS4xR7MljLi`.

| Measured gate | Result |
|---|---|
| Payload | Exact5,158,764,629bytes; published SHA256 matched |
| Restricted deserialization | weights_only=True, CPU; no fallback |
| Ignored state | Exact410 measured keys; no missing/unapproved keys |
| Encoder | All265 keys/schema/finiteness matched; strict=True load passed |
| GPU inputs | Six calls: zero twice, fixed normalized ramp twice, paired batch twice |
| Output gates | [N,257,1024] float32/finite;256 spatial tokens retain order; no masked tokens |
| Repeated-call max absolute difference | 0 for all three pairs |
| Single-vs-batch max absolute difference | 2.0265579223632812e-6, passed atol/rtol1e-5 |
| Zero-vs-ramp max absolute difference | 2.152946949005127, passed >1e-6 sensitivity |
| Gradient/model-library request checks | No parameter gradients or outbound attempts |

Output/gradient/order gates are enforced by the hash-pinned tested code before
success status; no output tensor was returned. Eight sample evaluations across
six forward calls. No project imagery, B2, labels, fitting, tuning, benchmark
changes, unsafe loading or automatic retry. No persistent/local weight payload.

Immutable receipt21,352bytes:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-4/checkpoint-receipt.json`.
SHA256 `d4ed0d2abcc8c0025187c506626f1368c4b787d6451fb9d5b0a1fec42a5effdc`.
Job/reservation preserved; **do not rerun populated attempt4**. Completion
summary: checkpoint-compatibility-completion.json in the same evidence root.
Source/runner hashes matched tested test9; last regression731 passed (one torch
module skipped, covered by isolated64-test suite; two existing warnings).
No executable code changed in this execution/reporting increment.

**Conclusion:** checkpoint/encoder/six-band synthetic/native128px/GPU tensor
compatibility gate C1 is complete for this pinned artifact and environment.
This does not establish real-image coverage/cloud robustness, geographic
normalization correctness, pretraining independence, label validity or any
forecasting accuracy/improvement. Phase8 remains paused; baseline/exposed
benchmark and existing label/feature outputs remain intact. Frozen original
design YAML and execution=false flags remain unchanged; its earlier unverified
metadata is a historical specification snapshot, not a replacement for this
new measured receipt or blanket approval to download/extract/train.

**Next proposal only:** follow the Astra roadmap by scoping the real-image
128px adapter pilot and label-evidence diagnosis, including exact pinned source
ranges/bytes, temporal cutoffs/masks/normalization/support gates, costs and
create-only outputs. Prior smaller image-window permissions cannot be reused.
No B2/image/label extraction, model fitting or further weight acquisition is
authorized by completing C1. Prepare scope before asking for execution approval.
Earlier pending/failed sections below are retained history, superseded here.

## Approved AWS hostname fix verified synthetically - 10 December 2026

User approved implementation/testing only, not a weight retry. Added only
`us.aws.cdn.hf.co`; retained the observed/documented GCP CDN and original
five entries. Exactly seven hosts, no suffix wildcard or other additions.
Both observed routes now pass the same HTTPS443/credential/fragment guard.
All redirect loop/count, payload size/SHA, safe-loading, exact410-key content,
strict encoder and sanitized rejection telemetry gates remain unchanged.

Updated exact-set/positive route/redirect-count tests and added seven AWS
lookalike/insecure URL rejection cases (eleven net new cases). Isolated Modal
app `ap-AsKlzCcNgXlyLjO4k7yhll`, call `fc-01M9GBPDDJJPERTFG8WNGBVYZ0`:
**64 passed in4.13s**, no outbound attempts, weight bytes, B2 or fits.
Create-only test9 receipt SHA256:
`cd7bde0c1bf33e47ea3162c12f44efdbcaf2e8ffdacc50d004cabddb9174d6f2`.
Derived code/test image `im-7nNYotCfAwLiAdpCztpofE`, same frozen C0 base.

Full Modal regression `ap-pvhLWUsdcJGPOKN3g3zIil`: **731 passed, one torch
module skipped, two existing warnings,35.73s**. The skipped torch module is
covered by the64-test isolated run; suites overlap, not additive. Saved
aws-cdn-fix-verification.json beside the immutable test9 receipt. No actual
endpoint request, new weight/project/B2 data, GPU forward or fit this increment.
Runner references test9 and fresh real attempt4 paths. No old receipt changed.

Implementation SHA256:
`7cca28175659e892f53ed5809d0a0153fced1151e4bb85a84be86b38e2fa7e6d`.
Runner SHA256:
`70f430e4c9c563745e71a7ca766db7b5d8b781addb75713ef7940519ba59a42c`.

### Exact next compatibility scope - fresh approval required

One complete **5,158,764,629-byte** payload GET from the same pinned Clay
revision/URL. SHA256 remains
`21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0`.
Only observed verified AWS/GCP host additions are authorized in code; reject
any unexpected URL with safe reason/endpoint, do not auto-expand permissions.
No automatic retry/resume, proxy, persistent/local weight copy, B2/project
inputs, training, tuning or benchmark changes. One Modal L4/2CPU/32GiB,
timeout900s,retries0,batch<=2. Verify full size/SHA before weights-only CPU
load, exact410-key membership and strict265-key Encoder loading. Then exactly
six synthetic GPU forwards with all existing tensor/order/mask/finite/gradient/
repeat/batch/sensitivity checks. Any failed gate stops; no accuracy claim.

New create-only output <=1MiB:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-4/checkpoint-receipt.json`.
Job/reservation saved before spawn; collect the same call if interrupted.
B2 output paths:none. Expected3-10minutes after startup; previous proposal-rate
compute estimate US$0.055-0.182, aboutUS$0.273 at900s, excluding build/control-
plane/network/API charges, not a billing cap. All existing attempts preserved.
This implementation approval does not authorize that new transfer. The
verified request/guard logic does not guarantee provider availability or
numerical GPU compatibility. Earlier pending-AWS-fix entries below are history.

## Approved GET metadata check identifies AWS CDN rejection - 10 December 2026

App `ap-IGOiuT1nuMVttYLAvH1Tj4`, call `fc-01M9G96S8P0YVV103553Y4X3AS`,
made the one approved GET+Range0-0 request. HTTP302; sanitized assessment:
**host_not_allowed**, HTTPS hostname **us.aws.cdn.hf.co**, default port,
no credentials or fragment. One request, no redirect followed/body read, GPU,
B2 or fits. Worker elapsed0.170s; build/startup additional. Receipt saved before
final app-log collection warned of a timeout; process exited0/App completed.
That trailing logging warning did not invalidate or lose the returned result.

Immutable `get-redirect-metadata-attempt-1.json` SHA256
`59061d235010892c5799834627c26aeba1144f6b0ad94a92ea7aab43eff3a628` under
existing clay-design-1.0.0 results; retain its job/reservation. Source/runner
hashes match the tested preparation. Signed URL path/query not exposed.

Verified the exact AWS hostname in official
[Hugging Face model-download documentation](https://huggingface.co/docs/hub/models-downloading#downloading-behind-a-proxy-or-firewall),
which lists AWS and GCP CDN hosts for downloads over HTTPS443. Saved sidecar
`get-redirect-endpoint-verification.json`; observed receipt is not modified.
We have now observed different provider CDN hosts on separate requests:
earlier HEAD=GCP, current ranged GET=AWS. This explains the present guard
rejection. It does not prove which URL the uninstrumented attempt3 encountered;
Range/time/worker routing can differ. No permission change or full retry made.

### Next implementation proposal, not yet approved

Add only exact observed/documented hostname `us.aws.cdn.hf.co`, preserving the
already allowed GCP endpoint and original legacy entries. Do not use hf.co
suffix wildcards or guess additional domains. Update the exact-set contract
and acceptance/rejection tests to permit both measured CDN choices, preserve
lookalike/credentials/HTTPS/port/fragment/count/loop protection and safe reason
telemetry. Run full regression and isolated loader tests on Modal. Prepare new
test/real-attempt paths without overwriting earlier receipts. No live metadata
requests, model download, B2, GPU inference, fitting or push in that fix scope.
Actual payload/hash, exact410-key content and strict encoder guards remain.
Only after tested fix present a fresh exact single-transfer scope for approval.
Do not promise that every future route is covered; any unexpected URL still
stops with sanitized reason/endpoint rather than prompting a blind expansion.
Last code tests remain720 regression/53 isolated; no executable change here.

Earlier pending-live-probe/unknown-current-GET statements below are historical.

## Safe rejection diagnostics and GET probe prepared - 10 December 2026

User requested correct diagnosis, not another blind full retry. Implemented
structured URL assessment with stable reason codes: scheme_not_https,
host_not_allowed, credentials_present, invalid_port, port_not_443,
fragment_present and url_parse_error. Returns only safe scheme/DNS hostname/
numeric port, credential/fragment presence booleans and full-URL hash, never
paths/queries/usernames/passwords/fragment text. Actual guard uses that same
assessment; PermissionError subclass carries sanitized details, and future C1
failure receipts record redirect_rejection. No endpoint permission changed.
The original six exact host entries and all payload/content guards remain.

Prepared metadata probe GET+Range:bytes=0-0 using the same assessment. It
records rejected endpoint reasons without approving or following the URL.
Legacy HEAD mode remains available in the library but the new CLI scope is
explicitly ranged GET. No auto method fallback, redirect following, response
body read or model payload save. Even connection-close errors are sanitized.
Invalid/malformed rejected endpoints remain diagnosable without raw URLs.

Full Modal regression `ap-UZwif5wCI5Q47NHzqSNZdu`: **720 passed, one torch
module skipped, two existing warnings,35.06s**. Isolated Clay suite
`ap-ZmnSHyLqGXBiFj008uJM2K`: **53 passed,3.96s**, zero outbound attempts;
includes the skipped torch module, suite totals overlap. Fourteen new cases
cover seven rejection reasons, unchanged allowed policy, GET Range/no-follow/
no-body behaviour, malformed rejection redaction, missing approval/invalid
method and close-error redaction. Immutable test-attempt-8 receipt; SHA256
`8464eec930ea799b55d135819fdfdb7a5cd2be7504a0e863fafdb3f44dae75ef`.
Verification transcription: get-redirect-diagnostic-verification.json under
existing clay-design-1.0.0 results. Dry-run `ap-eq23YvEq6mSGnjqCTYPqdj`
passed without spawning probe or contacting Hugging Face. No new weights,
project/B2 data, GPU inference, fitting or Git publication.

### Exact next diagnostic scope - awaiting approval, no live probe yet

- One GET to the same immutable Hugging Face origin URL, headers
  Accept-Encoding:identity and Range:bytes=0-0. Connect only huggingface.co
  with certificate-verified HTTPS; do NOT follow Location/contact CDN hosts.
- Read response headers only, close immediately. No response.read, saved
  weight payload, GPU, B2, training, credentials, proxy, retry or resume.
  Range requests one byte if a compliant server returns payload; a server can
  ignore Range/send or prefetch extra wire bytes. Zero application body reads
  is not a hard network-byte/billing cap. Do not promise identical routing to
  past unrestricted GETs: Range/time/worker location may affect it.
- One Modal worker,0.25CPU,256MiB,60s timeout,retries0; socket timeout20s.
  Expected worker runtime under1minute after startup. Previous proposal rates
  imply requested worker compute <US$0.001 at60s, excluding build/control-plane/
  network/API costs; not a billing cap.
- Accepted header budget32KiB; parser may receive more before validation
  (built-in limit100 header lines, <=64KiB per line), plus TLS/DNS overhead.
  HTTP200/206/405 or missing/ambiguous/oversized headers stop; no fallback.
- Return HTTP status, Location hash and the sanitized policy assessment;
  observed host is not proof of official ownership. Verify actual findings
  against official provider documentation before any proposed policy change.
- New create-only <=16KiB output:
  results/scientific_design_review/clay-design-1.0.0/get-redirect-metadata-attempt-1.json.
  Reserve job before spawn; collect same call, never repeat spent reservation.
  B2 output paths:none. Existing HEAD/checkpoint receipts unchanged.

Current probe SHA256:
`f2ad78046610c71fae1730ee4108cc7244e15a24d4db5b8444e3c7940de47a31`;
probe runner SHA256:
`184d7934de3bc2c477a9bff151e80eecd91183f6b842d4871f3081a56d54c010`.
No full checkpoint attempt is prepared/authorized by this diagnostic. Exact
410-key policy and prior verified attempt-2 evidence remain intact. Old
pending-observability entries below are superseded by tested implementation;
the original attempt-3 endpoint is still unknown.

## Approved attempt-3 stopped at redirect guard - 10 December 2026

User approved the exact attempt-3 scope. App `ap-ffsinn0K45G7KtUri3ASEG`,
call `fc-01M9G3T2DFBS8D5RF299A54KC8`: `c1_failed` at
bounded_checkpoint_transfer_and_hash, PermissionError,2.810 worker seconds.
The error-detail SHA matches the existing fixed message "Checkpoint redirect
outside explicit HTTPS host allowlist". Reviewed410-key receipt, source/
schema/package and L4 prechecks passed; no real checkpoint loading occurred.

Reported checkpoint body bytes=0, weight_verified=false, forward_invocations=0,
project/B2 bytes and fits=0. Redirect/header traffic is not zero network
traffic. No retry, extra host permission or unsafe fallback was attempted.
Immutable saved `checkpoint-attempt-3/checkpoint-receipt.json` under existing
clay-design-1.0.0 evidence root; SHA256
`c7497cb65cf6eaabb852607320065c5f08b55b91d5541a3c19b93a59d9a21c8d`.
Job/reservation and all previous evidence preserved. Last source/runner hashes
and706/45 test results remain unchanged; no executable changes this turn.

**Diagnosis boundary:** this message covers the guard's scheme/host/port/
credentials/fragment conditions, not just hostname. The rejected URL metadata
was not captured, so do not assert that a particular new CDN caused this run.
The earlier HEAD observation of us.gcp.cdn.hf.co is not a guarantee of a later
GET redirect. Its narrow allowlist fix passed tests and attempt-2 transfer,
but was insufficient to establish stable live routing for attempt-3. Static
single-route assumptions plus missing sanitized guard diagnostics need review.
Attempt-2's full payload/hash/restricted inspection evidence remains valid;
this new stop says nothing about encoder numerical correctness or accuracy.

**Proposed next, not implemented/approved:** add sanitized rejection reason,
scheme/host/port telemetry (never signed URL path/query/credentials) and test
it on Modal. Prepare a bounded CPU-only probe of the *initial GET redirect*
using Range:bytes=0-0, no redirect following or body reads, no GPU/B2/weights
retention. A server may send/prefetch response bytes; do not equate zero
application body reads with zero wire traffic. Get explicit network scope
approval before that probe. Compare the actual sanitized endpoint/reason with
official provider download documentation; only then propose an appropriate
explicit documented-host or URL-rule correction. Do not blindly add guessed
hosts, wildcard hf.co, remove safety checks or retry a full transfer. Any new
checkpoint attempt needs a fresh exact scope. Strict real loading and six
synthetic GPU forwards are still incomplete; no accuracy claim.

Earlier pending-attempt-3-approval sections below are superseded by this stop.

## Exact ignored-key review implemented - 10 December 2026

User asked to complete the content review correctly. Reviewed the pinned
[Clay model source](https://github.com/Clay-foundation/model/blob/f14e698f3c237cabf8d28dec669a362d66625381/claymodel/model.py):
the standalone Encoder forward uses its embedding/transformer, while the MAE
wrapper separately constructs a reconstruction decoder, pretrained teacher
and teacher-space projection used by its training losses. Our runner constructs
Encoder directly, never ClayMAE; it neither constructs nor calls those modules.
This supports ignoring their state for this encoder-only compatibility test,
not for an unrelated model/training workflow. It proves no predictive benefit.

Implemented **exact410-key permission**, not prefix-wide permission. Parse only
the original attempt-2 receipt after matching SHA256
`f97e5dde24bf8375e436a80285480672431b122c0719c2b3f79b47912220dbb1`,
verified checkpoint size/hash/schema identities, unique sorted410-key inventory
and decoder65/proj2/teacher343 counts. No new policy file was invented from
guessed names; the immutable receipt is the membership source. Unknown extra
keys AND missing reviewed keys stop before strict encoder load. Encoder key/
shape/dtype/finiteness and strict=True checks remain mandatory. Without the
reviewed receipt, default behaviour remains deny-all-unused. Prefix exceptions
stay empty; unsafe-pickle fallback, teacher downloads and broad wildcards absent.
Unused tensor values are never passed into Encoder; whole-file SHA still binds
all payload values. Top-level training metadata is safely deserialized, not run.

Targeted Modal app `ap-PUJ6rot4XJgtVtuRLSLWQv`, call
`fc-01M9G3JBX9S1V3TT5NN3H87D62`: **45 passed in5.59s**, no outbound attempts,
weight bytes, B2 or fits. Seven new cases cover tampered receipt, full pinned
key membership plus a small synthetic strict-load model, unknown teacher/
decoder, missing/renamed ignored keys and missing encoder state. No actual
real-checkpoint forward has run. New test receipt: checkpoint-synthetic-tests-attempt-7.json.
Derived code/test image `im-MaetGiaO9MBjH7DosolhgT`; same frozen C0 base.

Full Modal regression `ap-Rpxa4VZD3xznTuz3gjrPYo`: **706 passed, one torch
module skipped, two existing fixture warnings,40.78s**. Torch tests are covered
in the isolated45-test run; suite totals overlap. Targeted receipt SHA:
`01b4fc3b1fb395e30a25003659c349bf9f5a985242fdc2ac0f016baf855c3abe`.
`exact-inventory-policy-verification.json` preserves the full-suite transcription.
Only code/tests, determinism env and the39,874-byte pinned receipt were added;
no packages, weights or project data downloaded.

Implementation SHA256:
`4441285e7764732bc2122180cff222adcf77ce63832da2da4899d83ad1362328`.
Runner SHA256:
`48f6aafdb7fd18e6f9983cd6645f7007d552ceba50822a33f80beb17ad1d04a0`.
Control plane validates the reviewed receipt before spawn; worker validates it
before any transfer. Current passing test/code/schema hashes remain required.

### Remaining real execution scope proposed - fresh approval required

Because attempt-2 deliberately retained no persistent weight file, final real
strict-load/synthetic-forward validation needs one newly approved complete
**5,158,764,629-byte** transfer from the same pinned URL/revision/SHA. No retry,
resume, alternative source, new host permission or B2/data/model fitting.
L4/2CPU/32GiB, batch<=2,900s timeout,retries0; weights-only CPU loading, strict
265-key encoder loading, exactly six synthetic forwards and all repeat/batch/
token/mask/finiteness/sensitivity/gradient checks remain unchanged. Required
ignored inventory is exactly the measured410-key set. Any gate failure stops.

Fresh real target: `results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-3/checkpoint-receipt.json`,
<=1MiB, create-only, job/reservation recorded before spawn. No local/persistent
weight payload; B2 output paths none. Expected3-10minutes after startup;
previous proposal-rate estimate US$0.055-0.182 compute, approximately US$0.273
at900s, excluding builds/control-plane/network/API charges; not a billing cap.
Old attempts1/2 and all tested receipts remain unchanged. This preparation does
not authorize transfer3. No full C1 completion or accuracy claim until measured.

Earlier pending-content-policy entries below are superseded by this tested
implementation; the real strict encoder load and six GPU forwards are pending.

## Approved attempt-2: payload verified, content review required - 10 December 2026

User approved the fresh exact download/compatibility scope. Modal app
`ap-aTBZufI80PYWQfVsI41Hgk`, call `fc-01M9G30E39C6GFRDD2ETK63SRG`,
completed with `c1_restricted_inventory_requires_review`, not compatibility
success. Worker elapsed57.532s; build/startup additional. One redirect; exact
**5,158,764,629 bytes** received, SHA256 matched
`21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0`.
The download-route blocker is resolved for this observed attempt.

`torch.load(weights_only=True, map_location='cpu')` succeeded without fallback
or safe-global additions. All **265 encoder state keys** matched the pinned C0
names/shapes/dtypes and passed finiteness checks. This is state inspection,
NOT a strict load into a constructed encoder or a GPU forward.

| Additional state group | Tensor keys | Current treatment |
|---|---:|---|
| model.decoder | 65 | Unapproved, not used |
| model.proj | 2 | Unapproved, not used |
| model.teacher | 343 | Unapproved, not used |

Exactly410 unused keys were recorded. The approved-unused-prefix list is
empty, so the planned guard stopped before encoder construction/loading or
inference. The CLI raises RuntimeError/exit1 for this review status after
saving the receipt; that is not a new transfer, checksum or torch-load failure.
There were zero forward invocations, model fits, project-data/B2 reads/writes,
or model-library outbound attempts. No retry or permission widening occurred.

Saved immutable receipt,39,874bytes:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-2/checkpoint-receipt.json`.
SHA256 `f97e5dde24bf8375e436a80285480672431b122c0719c2b3f79b47912220dbb1`.
Preserve its job/reservation and all earlier attempts. Tested source/runner
hashes unchanged; derived code/test image `im-q6CWFjHqilS6pFokfzfZhJ`, same C0
base. No persistent weight copy or local weight payload was created.

**Next, not implemented/approved:** review the410 recorded keys against the
pinned official Clay architecture and encoder-only inference path. Propose
explicitly which exact additional keys may be ignored and why; do not assume
that every future decoder/teacher/projection-prefixed key is acceptable.
Prefer binding any permitted ignored-key inventory to this measured receipt
rather than a broad wildcard. Preserve strict265-key encoder loading and all
transport/size/hash/safe-deserialization gates. Test the revised policy on Modal
before seeking another execution approval. A further run may need another
complete5.16GB transfer because persistent weight retention was excluded from
the approved scope; no automatic re-download is authorized. Six GPU forwards,
repeat/batch/sensitivity checks and actual model compatibility remain pending.
No predictive accuracy or improvement is established. Last executable tests
remain705 full regression and38 isolated loader checks; no code changed here.

Earlier awaiting-attempt-2-approval and unverified-payload statements below are
historical, superseded by this measured attempt.

## Approved exact-host fix verified synthetically - 10 December 2026

User approved the exact-host implementation and Modal tests, **not another
weight transfer**. Added only `us.gcp.cdn.hf.co` to STORAGE_HOSTS. No wildcard,
other host, file identity, TLS/port/credential/fragment check, redirect limit,
hash/size gate, restricted loading rule or unused-prefix permission changed.

Added 12 synthetic tests: exact original-host-set-plus-one assertion, HTTPS
default/explicit443 acceptance, eight insecure/lookalike/unobserved-host
rejections, and redirect counter/loop protection for the new host. Isolated
Modal app `ap-VAIGL4bKPR6lrGIKcbZWep`, call
`fc-01M9G1ZP9DCPP03FQJPFTJJZMZ`: **38 passed in 3.87s**, zero outbound
attempts, real weights, B2 reads/writes or fits. Create-only receipt:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-synthetic-tests-attempt-6.json`.
Frozen C0 base unchanged; derived code/test image `im-uxJ6LCjRBnxHbMvWY1c4A5`.

Full Modal regression `ap-RS8tVmJnvYeH4kwd6R9KmN`: **705 passed, one torch
module skipped, two existing warnings, 31.53s**. The torch module is covered
by the isolated 38-test run; suites overlap, not additive. Targeted receipt SHA:
`2b548b54d33afe80dfdd43a23f3fe29f63dd11f311ba419a4e2cc9d35ea7e180`.
Full-suite transcription: `cdn-host-fix-verification.json` in the same results
directory. No real endpoint requests, weights, B2, project inputs, GPU inference
or model fitting occurred in this fix increment.

Implementation SHA256:
`53c8de3ff3ca83e86db82c17c23b693bca732dffab24045b49eadb31568d6462`.
Runner SHA256:
`4d798bae365251f4443a976bcbbc37b73d2f3b0ae80c6bf413f159ca0999c69d`.
Remote implementation origin/hash matched the submitted code. Runner now uses
fresh synthetic attempt-6 and real attempt-2 paths, and requires the current
passing hash-bound test receipt. Prior failed checkpoint attempt-1 and all
synthetic/HEAD receipts, jobs and reservations are preserved untouched.

### Exact proposed next execution - not approved or started

One new complete GET body from the same pinned Clay v1.5 URL and revision:
**5,158,764,629 bytes**, SHA256
`21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0`.
Only new endpoint permission is the exact verified HTTPS us.gcp.cdn.hf.co:443.
Other unexpected endpoints still stop; no automatic retry/resume or proxy.
One Modal L4, 2CPU, 32GiB, batch<=2, timeout900s, retries0; no B2 secret,
project inputs, fitting, threshold tuning or benchmark changes. Hash/size
verification precedes weights-only deserialization. Unknown unused groups or
unsupported objects stop before inference; no loose loading or unsafe fallback.
If all content gates pass, exactly six synthetic forwards and prescribed
equivalence/token/mask/sensitivity checks follow. This cannot measure accuracy.

Fresh immutable job/reservation: `checkpoint-attempt-2-job.json` and its
`.reserved.json` sibling, under existing clay-design-1.0.0 evidence root.
Return <=1MiB create-only output:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-2/checkpoint-receipt.json`.
B2 output paths: none. No persistent weight copy or local weight download.
Expected 3-10 minutes after startup, timeout15minutes; previous proposal-rate
compute estimate US$0.055-0.182 (about US$0.273 at900s), excluding build,
control-plane/network/API charges; not a billing cap. CDN payload availability
and actual checkpoint compatibility are still unverified; stop/report errors.

The older pending-host-fix paragraphs below are historical, superseded here.

## HEAD diagnosis completed; endpoint verified - 9 December 2026

User approved the separate HEAD scope. App `ap-N4iswFFZ7uk8vfnHfNqtpY`,
call `fc-01M9E11JNNAYA0CN69T2VCXDMA`, returned HTTP302 to HTTPS hostname
**us.gcp.cdn.hf.co**, port443. One request, no redirect following, no response
body read, GPU, B2 or fits. Worker elapsed 0.162 seconds; startup/build additional.
Source/runner hashes matched the tested implementation. The signed Location
itself was not saved or printed, only its SHA256 and sanitized endpoint.

Saved create-only `redirect-metadata-attempt-1.json` in the existing
`results/scientific_design_review/clay-design-1.0.0/` directory; SHA256
`af65b076137b5b26b1ed1ba6136097766b59bd70ab4ea847ef19cc0669583503`.
Keep the job/reservation and receipt; do not rerun that attempt.

Official [Hugging Face model download documentation](https://huggingface.co/docs/hub/models-downloading),
section "Downloading behind a proxy or firewall", explicitly lists this
hostname as a US CDN edge serving downloads over HTTPS443. Reviewed on
9 December 2026. Sidecar `redirect-endpoint-verification.json` records that
documentation check without changing the immutable observed receipt's
endpoint_unverified status. No provider-ownership claim is based only on a
hostname suffix. No model data was fetched through the browser.

**Finding:** current explicit STORAGE_HOSTS omits the observed, documented
host. This explains why the same guard would reject this route. The original
failed GET's exact hostname was not captured, so it remains an inference that
it used the same destination. Neither this HEAD nor provider documentation
proves payload availability, checksum correctness or Clay compatibility.

### Next implementation scope proposed, awaiting approval

Add only exact hostname `us.gcp.cdn.hf.co` to the checkpoint host allowlist.
Do not introduce a *.hf.co wildcard, add other unobserved provider endpoints,
remove existing guard entries or weaken HTTPS443, credential, redirect-count,
size/hash, restricted-deserialization, unused-key or strict-state gates.
Add synthetic acceptance for that host and rejection tests for lookalikes,
suffixes, HTTP, credentials and nonstandard ports; execute tests only on Modal.
Prepare a new C1 attempt-2 target/job and fresh hash-bound synthetic receipt
without touching existing attempt-1/test artifacts. Defaults must remain
nonexecuting/approval gated. No checkpoint, data/B2 access, GPU inference,
training or Git publication in this implementation step.

After passing full regression and isolated torch tests, present a fresh exact
single-transfer scope for approval; do not spend the earlier C1 permission
again. Weight size/SHA and all content gates stay unchanged. Unknown unused
checkpoint groups or restricted-object failures still stop the real run.
No executable source files changed in this diagnosis; last tests remain
693 regression tests and the prior 26 isolated checkpoint tests.

Earlier awaiting-HEAD-approval sections below are history, superseded here.

## Headers-only diagnostic prepared - 9 December 2026

User approved preparing and synthetically testing the diagnostic, not a real
network probe or another checkpoint download. Added
`src/models/clay_redirect_probe.py`, `clay_redirect_probe_job.py` and synthetic
tests. Existing checkpoint downloader and its approved-host list are unchanged.

Full Modal regression app `ap-fEK3l3bVCYfH2qJBzOJvhK`: **693 passed,
one unchanged torch module skipped, two existing fixture warnings, 44.59 s**.
All 15 new diagnostic cases passed using injected fake connections/responses:
missing approval, one HEAD/no body read/no follow, signed-data redaction,
unchanged host allowlist, invalid endpoints, ambiguous/missing/oversized
headers, nonredirect/405 refusal, relative Location and exception redaction.
The torch module was covered by the prior separate C1 suite, not rerun here.
Create-only verification transcription:
`results/scientific_design_review/clay-design-1.0.0/redirect-probe-verification.json`.
No real HEAD/GET request, weights, data/B2 access or fitting occurred.

Dry-run app `ap-x3AR1tDHkfjtsKLB3SRcJf` completed without spawning the probe
worker or contacting Hugging Face. Derived code image `im-dATYilDxdlXISJkw8UVggw`
reuses the frozen C0 dependency base; no package/source/weight downloads in build.
Implementation SHA256:
`a3d9752f89baa0c7928b297ea1bed13fc08d6724ad69d8bc293842a9554188ea`.
Runner SHA256:
`6b72b9191e57f0c86ac8b661c28be52d2bd3bb22e763cfa8151c0b5f113a6f7d`.

### Exact proposed network scope - awaiting approval

- Exactly one HEAD to the original immutable `WEIGHT_URL` in C1 below:
  `https://huggingface.co/made-with-clay/Clay/resolve/70200ebcccdf67bf2a0cb9984c77ddee26c10ed2/v1.5/clay-v1.5.ckpt`.
- Connect only to huggingface.co over certificate-verified HTTPS. No redirect
  following, GET fallback, retry/resume, alternative host request, proxy,
  credentials, secrets, B2, project inputs, model weights, fitting or GPU.
- One Modal worker: 0.25 CPU, 256 MiB, 60-second timeout, retries=0. Socket
  timeout 20 seconds. Expected worker time under one minute; build/startup
  additional. At the previously recorded proposal rates, requested CPU/RAM
  compute is about US$0.00023 at 60 seconds (under US$0.001), excluding build,
  control-plane/network/API costs; not a billing cap.
- Accepted response headers <=32 KiB; larger headers fail. Python's HTTP
  parser can receive more before this application-level validation: its
  built-in limits are 100 header lines with each line <=64 KiB. TLS/DNS and
  header traffic are not zero bytes or included in a measured billing cap.
  The code never invokes a response body read; a misbehaving server/socket
  buffer could nevertheless send/prefetch extra wire bytes. No checkpoint
  payload is requested via GET, saved or deserialized.
- Return status, sanitized HTTPS hostname/port and SHA256 of the raw Location
  value only. Never return signed paths/queries, complete Location or raw
  exception details. Reject malformed, ambiguous, credential-bearing,
  non-HTTPS and nonstandard-port targets. Observe an unlisted hostname without
  approving/contacting it. Close the response and connection on completion.
- On a nonredirect, 405, malformed response or connection error: save bounded
  failure receipt and stop. Do not retry or substitute GET.
- Create-only local output <=16 KiB:
  `results/scientific_design_review/clay-design-1.0.0/redirect-metadata-attempt-1.json`.
  Job/reservation saved before spawn; collect the same call after interruption.
  Existing output or reservation prevents duplicate execution. B2 outputs: none.
  The default CLI action is dry-run; both worker and run action require approval.

This observes the **current HEAD** destination. It cannot prove that the
earlier failed GET used the same address or establish endpoint ownership.
After observation, verify the actual hostname using official Hugging Face
documentation before proposing/testing any narrowly scoped allowlist fix.
Any second checkpoint GET needs a separate exact transfer approval. No host
change, weight retry, benchmark change or training is part of this diagnostic.

## Approved C1 attempt stopped safely - 9 December 2026

User approved the exact C1 transfer scope. App `ap-V4PWDLxA72x4fMNtft1KTe`,
call `fc-01M9DKTD1V2NTAX54ZKTMX0QEM`, returned `c1_failed` at
`bounded_checkpoint_transfer_and_hash`. Worker elapsed 3.997 seconds; app
startup/build time is additional. Python3.12.10, torch2.8.0+cu128, NVIDIA L4,
CUDA12.8, cuDNN91002 and driver620.70.06 were verified before transfer.
Current derived code image was `im-3DKGxMnzELnbQzHnTV9LOH`; original tested
C0 dependency base and tested implementation/runner hashes were unchanged.

The PermissionError detail hash
`60915ce7d23297856fb61162f40ef377633f895cd8ca90dbf50b64c38e4b4de4`
exactly matches the fixed guard message
`Checkpoint redirect outside explicit HTTPS host allowlist`. This establishes
a rejected redirect URL, not a model/torch/GPU failure. The rejected hostname
was deliberately not returned by the current receipt, so it is **unknown**;
do not guess which CDN host was used or broaden the allowlist on speculation.

Receipt reports **zero checkpoint body bytes received**, weight_verified=false,
zero model forwards/fits, project data or B2 reads/writes. Redirect/HTTP control
traffic occurred, so this is not a claim of zero network traffic/cost. No retry,
resume, alternative downloader, unsafe loading or host expansion was attempted.
Actual checkpoint contents, strict load and synthetic GPU compatibility remain
unverified. Baseline, exposed benchmark, design flags and all prior outputs
remain intact; no Git staging/commit/push.

Create-only saved receipt:
`results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-1/checkpoint-receipt.json`.
Keep its job and reservation; never reuse attempt-1. The approval was for one
attempt, not unlimited retries even though zero body bytes were reported.

**Proposed next step, not executed/approved:** a separate CPU-only Modal
redirect-metadata probe against the same immutable URL, using HEAD, no redirect
following, no checkpoint body read, no B2/secrets or GPU. Return only sanitized
scheme/hostname/status and a hash of the complete Location value, never signed
query strings. First identify and verify the endpoint against official Hugging
Face documentation, then propose/test the smallest justified allowlist change.
No second checkpoint GET is authorized by that metadata diagnosis. Prepare the
bounded probe implementation and its synthetic Modal tests before seeking the
corresponding network execution approval. Last code verification remains 678
regression tests and 26 targeted tests; this attempt changed no executable code.

The executor-ready and awaiting-first-transfer paragraphs below are earlier
history, superseded by this completed-attempt status.

## C1 executor verified synthetically - 9 December 2026

Implemented `src/models/clay_checkpoint.py` and `clay_checkpoint_job.py`.
Final targeted Modal app `ap-0uABiT4zt25cl3VXeNGpSi`, call
`fc-01M9DJ4R3NKD6GR9667XDTSF3Q`: **26 passed in 3.59 seconds**,
zero outbound attempts, real checkpoint bytes, B2 reads/writes or fits.
Create-only receipt: `results/scientific_design_review/clay-design-1.0.0/`
`checkpoint-synthetic-tests-attempt-5.json`. Derived tested image:
`im-foVEq0x4cnU1uUD7mBZy4S`; frozen C0 base unchanged. Only current code/tests
and CUBLAS determinism environment were added; no packages/sources reinstalled.

Implementation SHA256:
`be9168ea67dc335d3b66f22ab0d2817341c2f4dc1276a95e400642d722ee4b49`.
Runner SHA256:
`0045ce27724f65d15c74a9d0393240571ee9f226f7625bfe8a0cad2b09a84886`.
Remote module origin and implementation hash matched the submitted code.

Final full regression app `ap-BrLeiLqXHO66OtzIgmHcvb`: **678 passed, one
torch module skipped, two existing fixture warnings, 29.77 s**. The skipped
module was explicitly exercised in the 26-test Clay-image run above; do not
count the two suites as disjoint. Evidence transcription is preserved in
`checkpoint-regression-receipt.json` beside the targeted receipt. Targeted
receipt SHA256:
`8f2c2c8374b0502d13acfcac956774255c5315a0e1d508b10e2dfd486b36ca35`.

Tests exercise size/hash/truncation/create-only protection, redirect hosts,
loop/count limits, missing approval/schema tampering, actual torch restricted
loading and rejection of an unapproved custom object, exact encoder keys,
shapes/dtypes/nonfinite weights, unused-key refusal before strict load,
token/mask checks, malformed batch rejection, repeat/batch consistency and
input sensitivity. Torch tests run on the frozen C0 dependency image, not
locally or skipped as evidence. Driver query is tested with a bounded mock;
an actual L4 driver and real GPU forward remain untested until C1 execution.

### Approval-ready next operation (not executed)

The exact weight URL, size/hash, L4 resources, 900-second timeout and cost
estimate in C1 below remain unchanged: one **5,158,764,629-byte** body, no retry,
no resume, no B2 secret/input/output, no training. Only explicit HTTPS hosts
`huggingface.co`, `cdn-lfs.huggingface.co`, `cdn-lfs-us-1.huggingface.co`,
`cdn-lfs-eu-1.huggingface.co`, `cas-bridge.xethub.hf.co` are permitted, at most
four redirects; reject other endpoints rather than widening scope automatically.
No ambient proxy, credentials, compressed body or partial-content response.
Content-Length and full SHA must match before restricted deserialization.

**Important unresolved content gate:** approved unused-prefix allowlist is
empty. The actual checkpoint may contain decoder/teacher/training keys.
Restricted inspection records those keys and **stops before inference** with
`c1_restricted_inventory_requires_review`; this is not compatibility success.
Do not guess prefixes or fall back to unsafe pickle/loose loading. The
checkpoint may also stop at weights-only deserialization. A later revised run
could require a separately approved second complete transfer because this
scope deliberately does not retain weights persistently. Do not promise that
one download resolves every content gate. With no unresolved unused groups,
strict load and exactly six synthetic GPU invocations proceed as specified.

Both control plane and worker require an explicit approval flag; default action
is synthetic testing, not transfer. Control plane checks the current passing
test receipt and exact implementation/runner/schema hashes, reserves before
spawn and saves the call ID. Existing test attempts/reservations remain; the
first real run is `checkpoint-attempt-1`, not a reuse of any test attempt.
Create-only real receipt: `results/scientific_design_review/clay-design-1.0.0/`
`checkpoint-attempt-1/checkpoint-receipt.json`, <=1 MiB. No tensors/weights
return locally. All baselines, benchmark, raster/label outputs and design
execution=false flags remain unchanged.

Failure receipts record the failed gate/type, exception-detail hash (not signed
storage URLs), and bytes delivered to the downloader. A broken read/timeout
can consume additional unreported network bytes; these counts are not billing
measurements. Hard worker loss can lose the final receipt; preserve the job
reservation and do not automatically retry. Run `collect` on the saved call,
not a new spawn. No old output is overwritten or deleted.

Earlier test problems and corrective evidence are in `tracking/bugs_and_fixes.md`:
automatic mount shadowing, library path guard, and two synthetic fixture/
validation defects. Failed attempts 1-3 and passing pre-driver attempt-4 are
preserved. The final attempt-5 receipt supersedes them for execution readiness.
Actual checkpoint/GPU compatibility, labels and forecasting improvements remain
unverified. This document proposes the next scope; it does not approve it.

## C0 completed - 9 December 2026

User approved continuation of the source/dependency check. Modal app
`ap-DXm33m4FBEVAO1UErNuXjV`, call `fc-01M9DGKP6JF8J7FDWJ5C0PS9GS`,
passed in 11.47 seconds of worker time (package/source build additional).
Frozen tested image ID: **im-3C6XhG1n2xPXj7jdBiWgU4**.
Python 3.12.10; actual torch 2.8.0+cu128, CUDA build 12.8; CPU execution.
Direct pins installed successfully. All five source hashes matched.

The untrained 311,442,944-parameter encoder passed strict self-state loading
and one synthetic [1,6,128,128] forward, producing finite [1,257,1024] values.
All 256 spatial tokens retained original order; no masked tokens or gradients.
Zero invocation outbound connection attempts, model fits, pretrained weight
bytes or project/B2 reads/writes. This is not a real-checkpoint load test,
repeatability measurement or predictive evaluation.

Saved create-only files under
`results/scientific_design_review/clay-design-1.0.0/environment-attempt-1/`:

- `environment-receipt.json`, SHA256
  `a88aa59135a570bdfd766fe516eecfcbaa413ec1bf5caf5c159a5617b6f98dd4`.
- `encoder-state-schema.json`, 30,739 bytes, 265 keys; SHA256
  `bf1d0846a8feff6c8443719c2bc919e2308263ac6bf11a786558d93a76f5cb79`.
- `dependency-lock.txt`, 1,253 bytes; SHA256
  `ccf9fb35b0a7529b8106232b38e75963be3b30f67bf5d44012c110e897fe4f08`.

The last filename is historical: it contains the complete installed metadata
inventory, including Modal runtime overlays, **not an installable requirements
lock**. Follow-up app `ap-E4y14oYOVplh7a0pY5Kxoa` inspected the same image
without re-running the encoder, installing packages or reading sources/data.
Saved `environment-resolution.json` beside the attempt directory records unique
selected versions, duplicate origins and module locations. Python selects idna
3.21 and typing-extensions 4.16.0 from site-packages; Modal also carries metadata
for 3.10/4.13.2 under `/__modal/deps`. Do not combine both versions into pip input.
Resolved version-list SHA256:
`4bae98db6c87d835c517f66d7e41c9c59c7ce4e7e6f5aa8a51e12e5435ad5e83`.
Reuse the tested image by ID for C1; rebuilding from version lists is a new
environment, requiring another compatibility check. Wheel hashes are not locked.

Regression before C0: **663 passed**, two existing fixture warnings, 36.49 s;
app `ap-spATlkpmBS5vKQlcTFbbpC`. No checkpoint download is approved. C1 still
needs its tested executor, restricted-content gates and explicit transfer
approval; it has not run. Earlier proposal/future-tense C0 text below is history.

9 December 2026. This proposal implements the order in the Astra review in
`sentinel-research-roadmap.md`: check representation compatibility before any
image extraction, training or accuracy claim. No scope below has run. Existing
`clay_redesign_spec.yaml` execution flags stay false.

## Decision and stages

Separate the package/source smoke test (C0) from the 5.16 GB checkpoint test
(C1). C0 must produce a verified dependency/image lock before C1 can be marked
ready for execution approval. Neither needs B2, imagery or labels. Do not bind
the 288-case image pilot to a weight compatibility approval.

### C0: source and environment compatibility, no weights

Proposed isolated Modal Python 3.12 image: candidate direct pins torch 2.8.0,
torchvision 0.23.0, timm 1.0.15, einops 0.7.0, numpy 2.2.6, pytest 8.4.2.
These are candidate pins, not an installed/tested dependency lock. Resolve and
record all transitive packages and image digest on Modal, then use that frozen
image for C1. Package downloads/builds must be accounted separately from model
and project-data downloads. Current production image/dependencies stay intact.
The torch/vision pairing is listed by
[PyTorch](https://pytorch.org/get-started/previous-versions/); the pinned Clay
[package metadata](https://github.com/Clay-foundation/model/blob/f14e698f3c237cabf8d28dec669a362d66625381/pyproject.toml)
sets its minimum requirements but does not establish this combination works.

Read these five pinned public source/license files only, 39,112 bytes total:

| Path at code revision f14e698f3c237cabf8d28dec669a362d66625381 | Bytes | SHA256 |
|---|---:|---|
| claymodel/model.py | 19577 | ebf06103d64a8746509f8a4f900bbebf35eb4b54482bcaeecb953de0df81dcf1 |
| claymodel/backbone.py | 2308 | f9ef3e410be8736f60d55cb3a8ed6c2cdf3b4e7972fa4716d410618514d3a4bf |
| claymodel/factory.py | 4121 | 11dd00918a88fa076bea4739ce889233c0444ea459ebb2d38bb8bec90e1294c7 |
| claymodel/utils.py | 1757 | 007e4b8eede28f96132e3d5a34735fcf1fdb03a1940f3fa550689404549e63ca |
| LICENSE | 11349 | 27508a61f2f7bb6b49ea42a5ced81d3fcdb2b6707f3e76741c9f3886fd140d44 |

These source hashes were measured from HTTP response bytes during proposal
preparation; they are not model payload hashes. Package an empty local
`claymodel/__init__.py` in the isolated build; preserve the four source files
unchanged. Do not import upstream training module, install its broad training
environment or construct ClayMAE/teacher. Instantiate its `Encoder` directly:
dim 1024, depth 24, heads 16, dim_head 64, mlp_ratio 4, patch_size 8,
mask_ratio 0, shuffle false. Initialization is an architecture test only;
random parameters may not be reported as pretrained embeddings.

C0 gates: imports, dependency manifest, strict encoder state shape inventory,
one deterministic synthetic CPU forward with shape [1,6,128,128] ->
[1,257,1024], and token order/index checks. time/latlon are float32 [1,4]
zeros; waves is float32 six-element tensor; **GSD is a scalar torch tensor**
with value 10.0. The upstream utility calls `gsd.to(...)`, so a Python float
will fail. No teacher or model-hub downloads may occur after image build.
Use local source imports with offline cache settings and an outbound-request
guard during invocation. Treat an attempted external request as failure.

Proposed C0 worker: 2 CPUs, 8 GiB, CPU only, 300-second timeout, retries 0,
one worker. Expected 1-3 minutes after build; requested CPU/RAM compute roughly
US$0.003-0.008 at checked rates. Package build time/traffic is additional and
unmeasured. If CPU inference exceeds this timeout, report it before increasing
resources. New local create-only output directory:
`results/scientific_design_review/clay-design-1.0.0/environment-attempt-1/`.
Only `environment-receipt.json`, `dependency-lock.txt`, and
`encoder-state-schema.json`, <=1 MiB combined. No B2 output paths.

### C1: exact real checkpoint, synthetic inputs only

Prerequisites: C0 completed receipt and tested image lock, implemented executor
with tests/guards, and explicit approval for the exact checkpoint transfer.
No request for C1 approval should imply C0 is already passed.

| Workload field | Bound |
|---|---|
| Weight repository / revision | made-with-clay/Clay / 70200ebcccdf67bf2a0cb9984c77ddee26c10ed2 |
| File | v1.5/clay-v1.5.ckpt |
| Exact payload ceiling | 5,158,764,629 bytes; one complete GET, no automatic retry/resume |
| SHA256 | 21432069250b9b3f9a65ffd0071c5ad56b793247285ab0604edf7f531d4798d0 |
| Weight URL | https://huggingface.co/made-with-clay/Clay/resolve/70200ebcccdf67bf2a0cb9984c77ddee26c10ed2/v1.5/clay-v1.5.ckpt |
| Redirect handling | Bind the initial URL/revision; allow only bounded HTTPS Hugging Face storage redirects, reject arbitrary hosts/loops |
| Worker | Modal Python 3.12, 1 L4 GPU, 2 CPUs, 32 GiB RAM, batch size <=2 |
| Timeout / retry | 900 seconds, retries 0, one spawned call with saved ID |
| Project inputs | None; no B2 secret, raster, label or benchmark input |
| Remote storage | Unique temporary directory in worker; no Volume/deployment or persistent checkpoint copy |
| Returned output | Receipt and schema only, <=1 MiB; no weight/tensor payload |
| Local output directory | results/scientific_design_review/clay-design-1.0.0/checkpoint-attempt-1/ |
| B2 output paths | None |

Checkpoint bytes remain in the worker lifetime; do not explicitly delete or
overwrite user files. Stream SHA/size verification before loading. Do not call
unrestricted pickle fallback: use `torch.load(weights_only=True, map_location='cpu')`
and stop if the checkpoint requires additional object types. No blanket safe
global allowlisting. The complete file can include unused training state;
5.16 GB published size is not necessarily encoder size.

Require one tensor state mapping with encoder prefix `model.encoder.`; remove
that prefix and load every encoder key strictly. Record all unused keys and
their top-level prefixes. Expected non-encoder groups are decoder, teacher and
projection/training components, but the actual complete allowlist is unresolved
until restricted inspection. Unknown groups, missing encoder keys or shape
mismatches stop the run before inference. Do not rerun with loose loading.

Run exactly six encoder invocations: two repeated zero tensors, two repeated
fixed spatial/spectral ramps, two repeated batches containing both tensors
(eight sample evaluations total). The ramp is deterministic in normalized
space; it is not satellite data. Validate [N,257,1024], finite output, identity
token order 0-255, no masked tokens, repeat and single-vs-batch agreement
at atol/rtol 1e-5. Require zero and ramp outputs to differ by >1e-6 maximum
absolute difference; otherwise report a failed sensitivity check. Record
max differences, CUDA/driver/GPU/library versions and checkpoint load inventory.
Use inference mode, float32, no gradients; override upstream global matmul
precision to highest and disable TF32 for this equivalence test. No threshold,
calibration, head fitting, image feature generation or prediction metrics.

Proposed runtime 3-10 minutes including weight transfer/load; 15-minute worker
timeout. Download rate and startup are unmeasured, so this is an estimate.
Checked [Modal rates](https://modal.com/pricing) on 9 December 2026: L4
US$0.000206/s, CPU US$0.0000131/core/s, RAM US$0.00000222/GiB/s.
Requested worker compute at 2 CPUs/32 GiB/L4 is about US$0.055-0.182 for
3-10 minutes, about US$0.273 at 900 seconds. Builds, package downloads,
control-plane/test work and network/API charges are excluded; not a billing cap.
Do not silently switch to a larger GPU or retry a partially consumed transfer.

Reserve an attempt before spawn, save Modal FunctionCall ID, and collect that
same call after interruption. Output writes use create-only semantics. Validate
receipt status, source/checkpoint/config/image identities and hashes before
local save. Save failure status and consumed bytes if an invocation fails;
partial or lost receipts cannot be treated as unused transfer allowance.

## What this resolves and what remains

C0/C1 can resolve package, tensor, encoder-state and six-band/native-patch
compatibility. They cannot establish cloud robustness, label validity,
pretraining independence, predictive skill or permission for raster extraction.
The larger 128-pixel real-image footprints still need a fresh source-range
proposal; the existing smaller-window approval cannot be reused. D2 matched-date
DW and D3 independent reference validation remain separate approval scopes.

Current status: C0 source environment passed; C1 executor has passed targeted
synthetic Modal tests. The real checkpoint transfer is awaiting explicit approval.
Actual restricted content compatibility remains unknown; see the current C1
section at the top for fail-closed content gates. Earlier future-tense C0 text
above is retained as proposal history, not the current implementation status.
