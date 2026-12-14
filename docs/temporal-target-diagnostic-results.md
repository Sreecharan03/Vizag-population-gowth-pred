# Temporal and target diagnosis after the Clay comparison

Completed 14 December 2026 on Modal `sankar132095/main`. This closes the saved-table
diagnostic, not physical-label validation or production forecasting readiness.

## 1. Why the models struggled

The training and development periods differ substantially. We measured the
differences rather than attributing them to the algorithm or silently changing
the labels. A growth label still means an absolute increase of at least 0.10
in Dynamic World's estimated built fraction. It is not independently surveyed
construction.

| Same screening protocol | Training 2018–2020 | Development 2020–2022 |
|---|---:|---:|
| Matched cells | 3,961 | 4,062 |
| Growth-positive cells | 777 | 136 |
| Positive-label frequency | 19.62% | 3.35% |
| Mean built-fraction change | +5.00 percentage points | −1.06 percentage points |
| Cells with decline of at least 10 percentage points | 50 | 286 |

These are different period-specific eligible populations. To check membership
effects, we also compared exactly **3,852 common locations**. Their positive-label
frequency still fell from **18.93% (729 cells)** to **3.48% (134 cells)**.
Mean estimated built-fraction change was +4.67 pp and −0.99 pp respectively.
The shared 2020 built fraction matched exactly between the two transition tables
(maximum absolute discrepancy zero).

Thus changing cell membership alone cannot explain the label-frequency change.
This does not identify its cause. The common-location intersection uses both
periods retrospectively; it is a diagnostic, not a new prospective cohort.

## 2. The satellite inputs also changed

Across the period-specific matched populations, development mean minus training
mean, divided by training standard deviation, was:

| Input | Shift in training standard deviations |
|---|---:|
| BSI: bare-soil spectral index | −1.457 |
| NDBI: built-up spectral index | −1.170 |
| MNDWI: modified water spectral index | +0.872 |
| NDVI: vegetation spectral index | +0.614 |

A standard deviation is a measure of spread. These figures describe how far the
input averages moved relative to their earlier spread. They are not accuracy
scores or causal tests. These feature comparisons do not hold cell membership
fixed; acquisition, processing, season, physical change and composition remain
possible contributors. Do not choose a radiometric correction from this table.

## 3. What the performance numbers actually mean

Average precision (AP) depends on the frequency of positive labels. Therefore,
training-fold AP around 0.53 and later-period AP around 0.07–0.09 cannot be
interpreted as a pure algorithm failure of that magnitude.

As a descriptive sensitivity only, we reweighted the saved development labels
to the training prevalence without fitting anything. Tree AP became 0.3862 and
Clay AP 0.3371 under that artificial weighting. **These are not improved model
results, not accuracy, and not comparable to the mean training-fold AP.** The
real development AP remains 0.0889 for the tree and 0.0717 for Clay.

The saved probabilities are also overconfident on average: mean prediction is
10.02% for the tree and 15.61% for Clay against 3.35% observed positives.
Their Brier errors are 0.04297 and 0.06981. Lower Brier is better. A constant
prediction equal to the *known-afterwards* development prevalence has Brier
0.03236; that hindsight reference is not an available forecast. A constant
training-prevalence prediction has Brier 0.05883. Neither ranking nor probability
quality currently establishes readiness for deployment.

## 4. Decision: preserve the evidence; do not launch another blind search

The numerical Clay compatibility repair and the predeclared four-arm comparison
are complete. Clay's added value was not established. This diagnostic confirms
material period differences, not a physical explanation or a repaired target.

The next scientific dependency is **independent, dated reference interpretation
on fixed cases**, followed by a justified choice between a qualified satellite-
proxy research product and a physically validated construction-growth target.
Use the existing `docs/reference-label-validation-protocol.md` for reference
validation, not model predictions as ground truth. No new reference collection,
relabeling, threshold tuning or model training was executed here.

If authoritative independent references cannot be obtained, the defensible
deliverable is a retrospective proxy-label research prototype with explicit
limitations—not a reliable future-construction predictor. Do not claim the full
project complete or spend on another architecture as if this gap were resolved.

## 5. Execution evidence and protections

- App: `ap-k4RaABxkBBq9faSmN5QHqU`.
- Function call: `fc-01M9SKNX9H1B74XH0TVWS2YN8W`.
- Runner: `temporal_target_diagnostic_job.py`; Python 3.12 cached environment.
- Receipt: `results/scientific_design_review/temporal-target-diagnostic-1.0.0/attempt-1.json`.
- Receipt SHA-256: `87e50ad03eecc276c928a408aefda0e37a570e0a08b48fcea7470b7ee798dcd6`.
- Status passed. Four synthetic/weighting gates passed; exact row/label alignment,
  frozen cohort hash, original AP reproduction and shared-2020 identity passed.
- Source assets were byte-hash pinned before Modal execution. No scientific
  computation or tests ran locally. This was not a full regression suite.
- Zero outbound attempts, B2 requests/writes, checkpoint requests or model fits.
- No 2022–2024 exposed benchmark scoring, label edits, model changes, output
  replacement, deletion, Git staging/commit/push or deployment.

This is descriptive evidence, not an independent physical-truth audit or a
causal explanation of the 2022 label dip. All old artifacts remain intact.
