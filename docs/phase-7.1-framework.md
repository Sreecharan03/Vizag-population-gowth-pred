# Phase 7.1 — training framework, not a prediction result

## Scope

This part provides the reusable training/evaluation machinery required by `plan.md`.
Only synthetic examples are fitted during tests, on Modal Python 3.12. No Phase 6
training table or temporal-holdout table is loaded or fitted in this part. No B2
objects are written. Phase 7.2 production fitting remains separate and requires
the Phase 6 user-review gate and an approved run proposal.

In plain language: we have built and tested the examination system, not yet
measured how well the model predicts growth in Visakhapatnam.

## Frozen baseline protocol

Configuration: `configs/model.yaml`. The initial logistic baseline uses seed 42,
`C=1`, `lbfgs`, at most 2,000 iterations, no class weighting, and a fixed 0.5
decision threshold. The 10-percentage-point **label threshold** from Phase 5 is
different from this 0.5 **model probability threshold**. Neither is selected by
looking at temporal-holdout scores. Ten fixed bins provide calibration diagnostics;
this framework does not fit a probability calibrator on evaluation rows.

## Safeguards implemented

| Concern | Enforced behaviour |
|---|---|
| Preprocessing leakage | Clone a fresh pipeline for each fold; learn scaling from that training subset only |
| Target/identifier leakage | Explicit ordered predictor allowlist; reject metadata predictors and unexpected dataset columns |
| Bad inputs | Reject duplicate rows/cell-transitions, missing metadata, nonfinite predictors and invalid labels |
| Split integrity | Validate complete fold memberships and cell identities; exclude buffer roles; reject spatial cell overlap and temporal-holdout rows |
| Temporal evaluation | Score without refitting; allow repeated cells across time, but reject overlapping training/holdout periods |
| Wrong training reference | Fingerprint training rows; references must use exactly the rows that fitted the model |
| Silent optimisation failure | Treat logistic convergence warnings as errors |
| Empty/single-class evaluation | Fail clearly rather than invent a zero or silently report undefined ranking metrics |
| Weak model | Report one-class predictions and genuine poor metrics; never force a real-data win |
| Model persistence | Save scaler and classifier together, parameters, package versions, predictor order, config, source identities and payload hashes |
| Overwrite | Create a new run directory exclusively; existing runs fail; partial failures retain evidence rather than deleting files |

The framework verifies frozen buffer **roles**; it does not recompute distances.
Production execution must first verify the version-pinned Phase 6 manifest and
membership bytes whose 500 m spatial gap was independently reviewed.
The generic predictor allowlist is caller-supplied; Part 7.2 must obtain the exact
E1 list from the verified Phase 6 contract, not infer predictors from numeric columns.

## What will be reported

Average precision is primary. Trapezoidal precision–recall AUC is reported under
a separate name: the two definitions are not interchangeable. Also report F1,
ROC-AUC, Cohen's kappa, Brier score, accuracy, balanced accuracy, precision, recall,
confusion matrices, class support and fixed-bin calibration. Kappa may legitimately
be negative. Calibration is descriptive, not a guarantee of future reliability.

Each fold and each time transition is reported separately. Pooled out-of-fold
metrics are recomputed from one prediction per training row, not presented as
an unlabelled mean of fold scores. References use training-label prevalence and
the training-majority class, never the validation-label prevalence.

The planned `test_baseline_beats_trivial_majority_classifier` uses deliberately
separable synthetic data. A real baseline failing to beat a trivial reference
is an adverse scientific finding, not automatic proof of a software bug. The
plan's broad upstream-bug wording must not be used to alter labels or chase
holdout scores; any resulting production-protocol change needs review.

## Evidence and limitations

Initial Modal run `ap-LY6hIwifQMLPQ8QYkMl9ve`: **486 passed, one failure** in
the static path checker. It misread a filename-safety character list; the fix
retains the checker and expresses the characters individually. See the bug log.
Corrected interim run `ap-0SiQfZEp3znjUu4E8FaxIW`: **488 passed**, one existing
synthetic all-NaN warning. Final run
[ap-4pUrBk203amvXSCm7aAjWz](https://modal.com/apps/sankar132095/main/ap-4pUrBk203amvXSCm7aAjWz):
**489 passed**, one existing warning, in **16.70 seconds** on Modal Python 3.12.
This includes 35 new framework test cases and all 454 prior regression cases.
The final run includes the chronological holdout test. Modal's existing background
thread shutdown notice is not a failed test. Part 7.1 is complete; Part 7.2 is not started.

No trained production artifact, measured prediction accuracy, calibrated future
forecast or 2030 map is claimed. Phase 6's retrospective-release, within-year
alignment, cohort-selection and unmeasured-autocorrelation limitations remain
in force. See [Phase 6 evidence](phase-6-completion.md).

## Production hand-off, not execution approval

Part 7.2 should propose one E1 logistic baseline: five spatial-fold fits and one
final fit on 9,053 training rows, followed by the locked 4,504-row temporal holdout.
No hyperparameter search is included. Before execution, freeze the source
versions, evaluation protocol, dependency versions, output keys and create-only
publication procedure; present cost/runtime and obtain approval. Real-data fits
and scientific interpretation belong to that part, not this synthetic test pass.

## Technical references

- [scikit-learn: preventing leakage with pipelines](https://scikit-learn.org/stable/common_pitfalls.html).
- [Average precision definition and its distinction from trapezoidal integration](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html).
- [Persistence security and compatible-version requirements](https://scikit-learn.org/stable/model_persistence.html).

Pickle files must never be loaded from an untrusted source. The only unpickling
in this part is a remote test round-trip of bytes created by that same test.
