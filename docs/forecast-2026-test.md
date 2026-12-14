# Unseen-period test: 2024 ranking scored on 2026

Written 14 December 2026, **before any 2026 value was requested**. Approved by
the user ("okay please do") for all five steps.

## Question

Does the boosted tree saved from the Clay screen (`B_tree`, fitted on 2018→2020)
rank 2024→2026 growth usefully? No refit, no tuning, no label rule change.

The target is unchanged: Dynamic World January–March modal built fraction rising
by at least 0.10. It is a satellite proxy, not surveyed construction.

## Order, enforced by the runner

1. `test`: offline synthetic tests on Modal.
2. `rank`: reproduce the saved 2020 development probabilities; recompute 2022
   and 2024 from Earth Engine and compare with the stored labels; build 2024
   features; save and hash the ranking. No 2026 request.
3. `score`: only with that hashed ranking, fetch 2026 and score once.

Any failed gate stops the run. No automatic retry.

## Gates

- Saved development probabilities reproduced within 1e-9.
- AOI pixel count equals 15,353,996 and at least 99% of AOI pixels are valid.
- Stored 2022 built, 2022 water and 2024 built fractions: at least 99% of cells
  within 0.01 and mean absolute difference at most 0.002.

## Pass rule

Cells are issued from 2024 evidence only, with the original start-year rules.
Flag the top 10% by saved probability, ties broken by grid ID.

**Pass** requires both:

1. The growth rate among flagged cells is at least **2.0 times** the rate among
   all scored cells.
2. The 95% lower bound of that ratio is above 1.0 with both 2 km and 5 km block
   resampling (2,000 draws, seed 42).

Fewer than 30 growth cells in the scored population means **inconclusive**.
The five-index logistic model (`A`) is reported for comparison only.

A pass shows the ranking held up on one later period. It does not establish
physical construction, calibrated probabilities or a 2030 forecast.

## Scope

`sankar132095/main`, Python 3.12, 2 CPU, 8 GiB, 1,800 s timeout, no retries.
One pinned B2 label file (189,600 bytes), no B2 writes. Earth Engine label
tiles for 2022, 2024 and 2026 only. New files under
`results/scientific_design_review/forecast-2026-1.0.0/`, create-only.

## Result, 14 December 2026: pass

Appended after the run; the rules above are unchanged (their pre-run SHA-256 is
in each receipt). Tests: 7 passed. Saved 2020 scores and stored 2022/2024 labels
were reproduced with zero difference. One B2 read (189,600 bytes), no writes, no
fits. The first test command failed to reach the Modal server before anything
was created; it was run again once.

4,460 cells issued and scored; 63 grew (1.41%); 446 flagged.

| Model | Flagged cells that grew | Ratio to random | Growth cells found | AP |
|---|---:|---:|---:|---:|
| `B_tree` (pre-specified) | 23 (5.2%) | 3.65 | 36.5% | 0.073 |
| `A` (comparison) | 26 (5.8%) | 4.13 | 41.3% | 0.074 |

`B_tree` ratio, 95% interval: 2.15-4.99 (2 km blocks), 2.25-5.15 (5 km).
`A` was not behind `B_tree`; the difference was not tested and the pre-specified
model is kept. This is one period of a satellite proxy with few growth cells.

Evidence: `results/scientific_design_review/forecast-2026-1.0.0/`
(`rank-attempt-1.json`, `ranking-attempt-1.csv`, `score-attempt-1.json`,
`scored-cells-attempt-1.csv`). Ranking SHA-256
`faaf6ed5e76ab96b6dfd8fec0d0023fc124602a4cabc79a084ec6f7518991f4d`; scored cells
`6590c38f89501c05e7f0991e653b1d578e178bb82334be521ff3a4528b566ddf`.
