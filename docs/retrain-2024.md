# Retraining on growth up to 2024

Written 14 December 2026, before any retrained model was fitted or scored.

## Question

Does the same boosted tree do better on 2024→2026 when it learns from
2018→2020, 2020→2022 and 2022→2024 instead of 2018→2020 alone?

## Arms

| Arm | Training |
|---|---|
| `saved` | The frozen Clay-screen tree (Clay-matched 2018→2020 cells) |
| `refit_2018` | Same settings, all issued 2018→2020 cells. Control for the cohort change |
| `retrain_all` | Same settings, all issued cells of the three periods |

Same inputs, start-year rules and hyperparameters. No search. Two fits.

## Gates

- The saved tree reproduces its saved 2024 probabilities within 1e-9.
- Training rows: 4,566 for 2018; 4,504 with 147 growth cells for 2020.

## Rule

`retrain_all` counts as better than `saved` only if its average precision is at
least 0.01 higher and the paired 95% lower bound of that difference is above zero
with both 2 km and 5 km block resampling (2,000 draws, seed 42). Otherwise the
improvement is not established.

2026 has already been seen, so this is not a fresh test. No change is made to the
model after the scores are read.

## Data and protection

One pinned B2 label file (189,600 bytes), no B2 writes. Earth Engine 2024 label
tiles only, for the 2024 water input; the stored 2024 built fractions must be
reproduced. No 2026 request: outcomes come from the saved scored table. New files
under `results/scientific_design_review/retrain-2024-1.0.0/`, create-only.
