# Second-source check of the 2022 dip: Open Buildings Temporal

Status, 14 December 2026: **run complete; second source not supported.** See
Results at the end. No labels or models were changed.

## Question

Does an automated second source show the same 2022 drop as the Dynamic World
proxy, and does it broadly agree on where 2018–2020 growth happened? This
replaces no evidence and does not establish physical truth.

## Source

`GOOGLE/Research/open-buildings-temporal/v1`, band `building_presence`
([catalogue](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1),
[project page](https://sites.research.google/gr/open-buildings/temporal)).

- Annual layers 2016–2023, nominally 30 June, from about 32 Sentinel-2 images on
  both sides of that date. Effective resolution 4 m.
- Because of that window, it can be a label source only, never a predictor for
  the 31 March cutoff. Its June-to-June periods differ from January–March.
- Confidence is uncalibrated. The producer warns that values can be unstable
  between years. Buildings only.
- CC BY 4.0 or ODbL 1.0; attribution required.

## Method

For 2018, 2020 and 2022 and each of 6,371 boundary-clipped cells, compute on
Earth Engine at 4 m the share of pixels with presence at or above 0.20, 0.35 and
0.50, plus the pixel count. Those thresholds are our own sensitivity range, not
producer recommendations. A cell-year with under 90% pixel coverage is left
unsupported. Compare with the saved Dynamic World fractions on cells supported
by both sources in all three years.

## Decision rule, fixed before any value is seen

The source is a candidate second label source only if **all** hold, at every
threshold:

1. At least 90% of cells are comparable.
2. Mean building fraction does not fall from 2020 to 2022.
3. Total losses are under half of total gains for 2020–2022.
4. Its 2018–2020 change ranks Dynamic World growth cells above other cells with
   AUC at least 0.65.

These are research conventions. Failing means the source does not settle the
question. Passing permits a proposal for a new, versioned target; it does not
adopt one. A steadier series may simply reflect smoothing inside the producer's
model.

## Scope to be approved

| Item | Value |
|---|---|
| Worker | `sankar132095/main`, Python 3.12, 2 CPU, 4 GiB, no retries |
| Timeouts | Tests 300 s; comparison 3,600 s |
| Modal compute | At most about US$0.13 at the rates checked 7 December, excluding image build; expected runtime 5–30 minutes, not measured |
| Earth Engine | 3 layer-date lookups and 78 table requests of up to 250 cells; no image export; quota or charges under the account's terms, not estimated |
| Returned data | Numeric table, capped at 8 MiB |
| Inputs | Saved cohort table and buffered boundary, hash-pinned in the runner; no B2 access |
| Outputs | New files in `results/scientific_design_review/open-buildings-1.0.0/` |
| Protection | Create-only files and job reservation; comparison refuses to start without a passing test run on identical code |

A new Modal image is built from pinned packages; that build is not yet verified.

## Commands

```powershell
$env:MODAL_PROFILE='sankar132095'; $env:MODAL_ENVIRONMENT='main'
modal run --detach open_buildings_job.py --action test
modal run --detach open_buildings_job.py --action compare
```

On any error, stop and keep the evidence. A second attempt needs a new output
name and a decision.

## Results, 14 December 2026

8 tests passed on Modal (app `ap-Yrpij3W3qln4oDcYNJh4Ix`, call
`fc-01M9SQ20TDXF7XHRY5F10DSENP`). The comparison completed all 78 table
requests, with 6,368 comparable cells, no B2 access and no model fits.
Decision: `second_source_not_supported` (6 of 10 checks passed).

| Measure | DW | OB 0.20 | OB 0.35 | OB 0.50 |
|---|---:|---:|---:|---:|
| Mean built 2018 | 16.3% | 4.8% | 3.8% | 2.9% |
| Mean built 2022 | 19.0% | 5.2% | 4.0% | 3.0% |
| Cells rising 10 pp, 2018-2020 | 892 | 5 | 2 | 2 |
| Loss-to-gain 2020-2022 (below 0.5 passes) | 1.99 | 0.35 | 0.53 | 1.18 |
| AUC on DW growth 2018-2020 (0.65 passes) | n/a | 0.656 | 0.647 | 0.651 |

Building footprints cover far less land than the Dynamic World built class, so
a 10-point change almost never occurs and this series cannot replace the target.
Its nearly flat values do not show whether the 2022 dip is real. Thresholds were
not changed after seeing results.

Evidence in `results/scientific_design_review/open-buildings-1.0.0/`:
`compare-attempt-1.json` SHA-256
`03f688ce5c219d83bd515150b41090c36c83f823c0da12f0044409044a270c9e`;
`cells-attempt-1.csv` SHA-256
`97cf4e35368889adc51caf9a8d41c0a39555fd87dcf6d71dd5e2ff8212ce11cf`.
