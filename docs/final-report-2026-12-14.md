# Forecasting urban growth over Visakhapatnam: final results

14 December 2026

## Summary

A model fitted on 2018→2020 was used, without refitting, to rank 500 m cells from
2024 information. The ranking was saved before any 2026 value was requested and
then scored once.

- **It did better than chance.** 23 of the 446 highest-ranked cells grew (5.2%),
  against 1.4% of all ranked cells: 3.65 times the base rate. The pass rule, set
  beforehand, asked for at least 2.0.
- **It is a shortlist, not a prediction of individual cells.** About 19 in 20
  shortlisted cells did not grow, and 40 of the 63 cells that grew were not
  shortlisted.
- **"Growth" is a satellite estimate**, not surveyed construction, and the number
  of cells it marks swings widely between periods.

## What was predicted

The study area is Visakhapatnam's municipal boundary with a surrounding buffer,
divided into 6,371 cells of 500 m. A cell counts as growing when its built-up
share rises by at least 0.10 (10 percentage points) over two years. Built-up
share is the fraction of the cell classed as built by Dynamic World, using the
most frequent class for January–March.

## Test on a later period

Inputs for the model: five satellite index averages, built and water share at the
start, terrain, and built share of neighbouring cells. The model is a boosted
decision tree. Cells already at least 90% built, at least half water, or without
enough data were not ranked; 4,460 cells were.

| Measure | Boosted tree (chosen beforehand) | Simpler model (comparison) |
|---|---:|---:|
| Shortlisted cells that grew | 23 of 446 (5.2%) | 26 of 446 (5.8%) |
| Times the base rate of 1.4% | 3.65 | 4.13 |
| Share of all growth cells found | 36.5% | 41.3% |
| Average precision | 0.073 | 0.074 |

The 95% interval for the tree's ratio is 2.15–4.99 when resampling 2 km blocks
and 2.25–5.15 with 5 km blocks. The simpler model is a logistic regression on the
five satellite indices only. It did no worse; the difference between the two was
not tested. Average precision is a ranking score, not a percentage accuracy.

## Results from earlier periods

These use different cells, training data or targets, so they should not be read
as a trend against the test above.

**Image foundation model (Clay).** Models were trained on 2018→2020 and compared
on 2020→2022, where 136 of 4,062 cells grew.

| Inputs and model | Average precision | Shortlisted that grew | Growth found |
|---|---:|---:|---:|
| Satellite indices, logistic | 0.064 | 7.6% | 22.8% |
| Plus built, water, terrain, neighbours, logistic | 0.069 | 8.1% | 24.3% |
| Same inputs, boosted tree | 0.089 | 9.6% | 28.7% |
| Clay image features, logistic | 0.072 | 7.4% | 22.1% |

Clay added value was not established: every uncertainty interval for its
difference from the other three included zero.

**First baseline.** A logistic model on satellite indices, tested on 2022→2024,
had average precision 0.293 against a base rate of 0.166. At its probability
threshold of 0.5 it found only 7 of 746 growth cells, and its probabilities were
less accurate than a constant guess. That period has been examined already and is
no longer an untouched test.

## Main weakness: the growth measure is unstable

| Period | Cells in the count | Cells marked as grown |
|---|---:|---:|
| 2018→2020 | 4,558 | 19.4% |
| 2020→2022 | 4,495 | 3.3% |
| 2022→2024 | 4,504 | 16.6% |
| 2024→2026 | 4,460 | 1.4% |

Across 2018→2020→2022, 258 cells rose and then fell by at least 10 points; across
2020→2022→2024, 167 fell and then recovered. Real buildings rarely behave this
way. The cause has not been established. Until it is, the built-up estimates for
individual years, especially 2022, should be treated with caution.

A second source, Google's Open Buildings Temporal, was checked. It could not
settle the question: it measures building footprints only, which cover 3–5% of
the area against 16–20% for the Dynamic World built class, so a 10-point rise
almost never occurs in it. It failed 4 of 10 preset checks and was not used.

## What can and cannot be claimed

Supported:

- The saved ranking held up on one later period of the satellite estimate.

Not supported:

- That a shortlisted cell will grow, or that the model's scores are calibrated
  probabilities.
- That the growth is real construction on the ground. No field or independent
  reference check was made.
- A forecast to 2028 or 2030.
- That the same performance will recur. The test covers one period with only 63
  growth cells.

One data-handling issue affects later experiments that added road and population
data: the check for future information compares years only, so inputs dated after
the 31 March cutoff passed it. The models in the two tables above do not use
those inputs.

## Recommended next steps

1. Check a sample of cells against independent imagery or ground knowledge to
   learn whether the marked growth is real. This matters more than a new model.
2. Fix the date check before reusing road or population inputs.
3. For a forward forecast, build 2026 inputs, save the 2026→2028 ranking now, and
   score it when 2028 imagery is complete.
4. Do not tune any model on the 2026 results and then report them as a test.

## Where the evidence is

| Item | Location |
|---|---|
| 2026 test, rule and result | `docs/forecast-2026-test.md` |
| Ranking and scored cells | `results/scientific_design_review/forecast-2026-1.0.0/` |
| Clay comparison | `docs/clay-controlled-screen.md` |
| First baseline | `docs/phase-7.2-baseline.md` |
| Label stability | `docs/scientific-design-review.md` |
| Open Buildings check | `docs/open-buildings-comparison-plan.md` |
| Results map | `sites/vizag-growth-demo/dist/forecast.html` |
