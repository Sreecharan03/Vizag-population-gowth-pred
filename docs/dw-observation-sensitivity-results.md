# Observation-set sensitivity: measured fixed-case results

Completed 11 December 2026. This closes the twelve-case **DW-only observation-set
comparison**, not all label diagnosis, training readiness or project completion.

## Question and method

Does using the eight acquisitions selected for Sentinel features, rather than
all eligible seasonal Dynamic World acquisitions, change the measured built
fraction and the numerical >=10-percentage-point growth status?

Retained the original twelve outcome-stratified cells, original source identities,
January–March windows, acquisition grouping and unchanged threshold. Each cell
uses its own canonical 500 m square / 10 m grid and pinned boundary mask.
The completed first cell's three NPY arrays were reused; eleven further cells
required 33 downloads. No easier cases were substituted. All twelve had
2,500 common supported pixels across 2020, 2022 and 2024. This fixed temporal
intersection is a diagnostic denominator, not a prospective issuance cohort.

## Results

| Transition | Scorable cases | Opposite sides of >=10pp rule |
|---|---:|---:|
|2020–2022|12|0|
|2022–2024|12|2|

The two differing numerical predicates are:

| Cell | 2022–2024 full-season change | Selected-eight-date change |
|---|---:|---:|
|EPSG32644_E1442_N3898|+14.16 pp|+8.76 pp|
|EPSG32644_E1457_N3893|+10.24 pp|+8.72 pp|

All four drop/rebound examples retain a 2020–2022 decline followed by a
2022–2024 increase under both observation sets. Thus observation selection
affects fraction estimates and some threshold decisions, but changing to the
selected dates alone does not eliminate these diagnostic dips.

This is **not** proof that either observation set is more accurate. Twelve
outcome-stratified examples cannot supply a citywide error rate. Dynamic World's
modal built class is a proxy, not surveyed construction. Water/already-built and
start-time eligibility were not rebuilt; these predicates are not replacement
production labels. Version metadata agreement does not prove immutable backend
pixels. No cause is assigned to cloud, ties, physical demolition or the encoder.

## Execution and provenance

- Offline acceptance: **93 passed in 13.39 s**, Modal Python 3.12.10, outbound 0.
  App `ap-voMlWeV90c6QXf9a6DEWaZ`, call `fc-01M9K2QAC8EAC50HGXBRJQ0EQW`.
- Tested and live image: `im-7iUiZIPWOP30DnlufE2Toa`.
- Live app `ap-GIGTgqvgupfUQktnk1lGuF`, call `fc-01M9K2T07RWP8Q5PKXAE083ZM7`.
  Worker time 42.203741396 s; all 72 planned operations completed: 6 metadata
  evaluations, 33 thumbnail creates, 33 pixel GETs. All HTTP 200; pixel bytes
  **669,504**, below the 1,081,344 cap. Auth/discovery/schema logged separately.
- Before/after metadata agree with each other and the earlier canary. The
  original canary and expansion are explicitly non-atomic snapshots.
- Offline saved-result audit: app `ap-QYzvcALfsBpdQYzlnBFNp9`, call
  `fc-01M9K2XPEMJWWTEV9T3Z3WYZ2H`, outbound 0. Validated hashes, request caps,
  fixed case order, all twelve saved-plan AOI counts, common support, exact
  integer thresholds and unscorable handling. No additional data requests.
- Zero B2 requests/writes, weight downloads, fits, production label changes or
  Git publication. Baseline, exposed benchmark and all old attempts preserved.

All paths below are under `results/scientific_design_review/clay-design-1.0.0/`:

| Artifact | SHA-256 |
|---|---|
|paired-dw-pixel-expansion-tests-attempt-1.json|`d3a0974365faea9577ca49b59422a6873bed00c3c4c461ac979ca9880606dea5`|
|paired-dw-pixel-expansion-attempt-1/receipt.json|`5858c87613e16cc59bae4215b2755ae83955ca73190012d2b8e152dd263b9e61`|
|paired-dw-pixel-expansion-attempt-1/summary.json|`a4a41d63247e43aaa3a40d2e8def1fb4cd60b4810b1cb7dee25c55360792f040`|
|paired-dw-expansion-review-attempt-1.json|`0404715fa6daa93f394ca4f50cdcb576698fd6243d60555784a7dbf905932a4f`|

## Decision and remaining gates

Preserve existing labels. Do not adopt selected dates as a purported fix or
train solely because this diagnostic completed. Next measure actual joint
Sentinel/SCL valid support on these same cases; DW support alone does not show
usable reflectance or cloud-free Sentinel pixels. Bind any new read scope before
execution. Resolve independent reference evidence or explicitly qualify a
proxy-only research claim; then finish Clay real-image acceptance and freeze
cohort, cutoff, spatial folds and operating criteria before controlled fitting.
The 2022 anomaly's cause and any predictive improvement remain unestablished.
