# Next Modal audit: stored cell evidence

Prepared 3 December 2026. User approved implementation, tests and this exact
four-object audit scope. Scope is frozen in `configs/sentinel_evidence_audit.yaml`;
`execution_approved: true`. Model training requires a separate scientific decision.
This is the next step in [the research roadmap](sentinel-research-roadmap.md).

Question: do the 2020–2022 declines and reversals coincide with changes in
Dynamic World built probabilities, temporal variation or observation support?

## Exact workload

Four B2 payloads from `satilliate-images`, exact keys/hashes in the config:

| Input | Bytes |
|---|---:|
| Phase 5.1 cell evidence | 923,926 |
| Its manifest | 5,614 |
| Phase 5.2 transition labels | 189,600 |
| Their manifest | 5,935 |
| Total successful payload reads | **1,125,075** |

Object metadata/version-list and HTTP overhead are additional. Only these four
payloads may each be read once; no unbudgeted payload rereads are permitted.
The two manifests must be verified before their respective table reads.
Only these four
keys may be accessed; no recursive source-manifest traversal. No raster, model,
new Earth Engine request or external imagery is included. Tables are processed
in Modal memory, never locally. No B2 output paths: zero writes.

One Python 3.12 worker in `sankar132095/main`: 2 CPU, 4 GiB, 600-second timeout,
zero automatic retries. Expected wall time 2–5 minutes including startup; payload
processing should be small. At published rates, 2 CPU plus 4 GiB for 120–300 s is
approximately $0.004–$0.011 of worker compute, before builds/tests/network/storage
transactions and account-specific billing. Budget a few cents, not a billing cap.
[Modal pricing checked](https://modal.com/pricing).

One new aggregate receipt, at most 1 MiB:
`results/scientific_design_review/audit-1.1.0/cell-evidence-audit.json`.
Refuse an existing receipt before launching and use exclusive creation afterward.
Existing audit-1.0.0 and the baseline remain untouched.

## Provenance and structural gates

1. Scope guard permits only ListObjectVersions, HeadObject and GetObject for the
   four allowed keys in the configured bucket. Validate the aggregate byte budget
   before payload reads. No fit, calibration, feature selection or relabelling.
2. Resolve evidence manifest/table versions from unique current object histories;
   their hashes and lengths are already recorded locally but version IDs are not.
   Read explicit VersionIds and require hash/length matches. Frozen label objects
   must also match their recorded VersionIds. Do not invent missing version IDs.
3. Read manifests first; require each to bind its expected table size/hash and
   recorded version when present. Reject ambiguity, delete markers, mismatches or
   missing sources. Bound reads and record actual bytes; no unbounded body read.
4. Require 25,484 evidence and 19,113 transition rows, all expected epoch/pair keys,
   exact 6,371-cell membership, no duplicates and consistent evidence flags.
5. Validate finite/ranged probabilities and temporal deviations, integer counts,
   positive support for supported rows, min observations <= mean observations,
   count bounds and built-count/valid-count equality to modal fraction. Unsupported
   cells retain zero counts/null metrics according to the original contract.
   Supported observation counts must satisfy 1 <= minimum <= mean <= 64.
   Fraction comparisons use absolute tolerance 1e-10 and zero relative tolerance;
   do not use this tolerance to move the frozen label decision boundary.
6. Match both endpoint fractions and availability to the frozen labels before
   diagnostic analysis. Revalidate the existing ten-point label rule and report
   denominators; no corrective writes if a check fails.
   Check exclusion flags and null-label consistency. All joins validate one-to-one
   endpoint keys; an epoch's eligible start/end cohorts remain transition-specific.

## Measurements and interpretation

- Per-epoch distributions of fraction, built probability, spatial/temporal
  variation, observation counts and AOI support; report unsupported rows explicitly.
- Per-transition paired changes for all supported cells and original eligible
  cohorts. Common eligible cells remain a separate descriptive comparison.
- Describe mapped growth, large negative changes (<= -0.10), near-threshold
  changes (distance <= 0.01 from +0.10), and remaining eligible cases. These
  diagnostic groups may overlap; do not sum them as a partition.
- Reproduce rise/drop and drop/rebound membership from complete supported
  trajectories (each leg >=0.10 magnitude). Compare their evidence against other
  supported trajectories, retaining all three endpoint years.
- Report sign agreement between modal-fraction and built-probability changes,
  preserving zeros separately, plus descriptive support/variation associations.
  No causal inference, p-value search, automatic cutoff or quality filtering.
- Return at most 12 examples for each three-epoch window, combining both reversal
  types and sorting by grid ID; at most 24 records overall. Examples are diagnostic,
  not representative accuracy samples. The same cell may appear in both windows.

Mean built probability is the spatial mean of per-pixel temporal medians; it is
not the probability that a cell label is correct. Temporal standard deviation
measures variation rather than calibrated error. Neither replaces modal fraction.
Shared Sentinel inputs prevent independent ground-truth claims. The audit may
identify an inconsistency or suggest image inspection; it cannot certify physical
growth, prove an algorithm is best, or approve Phase 8.

## Implementation and verification before production

Reuse existing verified-read/manifest helpers where their contracts match. Add
focused synthetic tests for corrupt provenance, extra/missing/duplicate keys,
unsupported evidence, bad counts, endpoint mismatches, group overlap, flat/zero
changes, all-missing groups, three-epoch reversals and forbidden operations.
Run tests on Modal without B2 access; run the audit only after those pass and the
user approves this exact transfer scope. Stop/report the first execution error.

Implementation: `src/datasets/sentinel_evidence_audit.py`, synthetic tests in
`tests/unit/test_sentinel_evidence_audit.py`, and Modal action
`sentinel-cell-evidence-audit`. Execution evidence is recorded below when available.
The prior 520-test success belongs to the preceding implementation.

GPT-6 Astra reviewed the four-source scope and verified the byte total. Its review
added explicit transition-specific cohorts, numerical tolerances, support bounds,
no payload rereads and a fixed diagnostic example limit. No model winner is implied.

## Completed execution: 6 December 2026

- Modal regression [ap-xWMHeJOIfS3cbzutm2NDGf](https://modal.com/apps/sankar132095/main/ap-xWMHeJOIfS3cbzutm2NDGf):
  **547 passed in 32.51 seconds**, including 27 new audit tests. Two synthetic-test
  warnings: existing all-NaN median and intentional invalid-count dtype assignment.
- Real audit [ap-WXZvEkLRhbmQZMJCZr43pG](https://modal.com/apps/sankar132095/main/ap-WXZvEkLRhbmQZMJCZr43pG):
  **1,125,075 bytes**, four verified objects, zero B2 writes/model fits/raster reads.
  Structural, count, mask-availability, label and endpoint checks passed.
- Receipt: `results/scientific_design_review/audit-1.1.0/cell-evidence-audit.json`,
  **616,854 bytes**, SHA-256
  `9dfc3e408f2c4e633fcf5000f19bafd36497a93c3d368af0deca59fc1cdeec4c`.
  Resolved exact source versions are retained in the receipt. Do not rerun into it.
- Executor SHA-256 recorded in receipt matches the current file:
  `111c33d5d158efdff5f9d9d06dfcebfe4d78ea3d440b74cbe19fc69ee1f42503`.
- Earlier test run completion could not be recovered after its terminal session
  expired; the new regression established evidence. The real audit succeeded on
  its first invoked attempt. No data correction or Git publication was performed.

### Findings and what they mean

All four years retain 6,368 supported cells and three unsupported slivers. These
statistics are unweighted cell summaries, not city-area measurements.

| Year | Mean modal built fraction | Mean built probability | Mean observation support |
|---|---:|---:|---:|
| 2018 | 0.1632 | 0.1310 | 13.54 |
| 2020 | 0.1994 | 0.1542 | 15.35 |
| 2022 | 0.1901 | 0.1469 | 14.79 |
| 2024 | 0.2210 | 0.1665 | 13.26 |

Among 4,495 eligible 2020–2022 cells, 1,983 have negative modal-fraction change.
Of those, **1,829 also have decreasing built probability**; 154 have increasing
probability. The eligible paired-change Spearman correlation is **0.8415** for
fraction versus probability, but only **0.0617** for fraction versus observation
count. Both probability and categorical summaries thus contain the dip; this
cannot be attributed solely to applying the final ten-point growth threshold.
These measures share inputs and do not independently establish real demolition.

For the **167 drop/rebound cells**, the means follow:

| Evidence | 2020 | 2022 | 2024 |
|---|---:|---:|---:|
| Modal built fraction | 0.4965 | 0.3121 | 0.5105 |
| Built probability | 0.2976 | 0.2144 | 0.3008 |
| Observation support | 13.74 | 12.66 | 11.41 |

Probability and fraction recover in 2024 while observation support falls further.
This does not support a simple explanation in which fewer observations alone
produce the 2022 dip. It does not rule out observation timing/quality, spatial
heterogeneity or other effects. Reversal cells have higher temporal variation
than the other-supported group, but groups differ in built cover and were selected
using their trajectories; this is not a causal comparison or calibrated error rate.

Next: bounded inspection of stored Sentinel/Dynamic World image patches and their
acquisition/compositing provenance for declared diagnostic/comparison cases.
No image bytes were part of this approved audit. Forecast design and model choice
remain open; neither this receipt nor the test pass authorizes an accuracy claim.
