# Forecast evaluation review 2.0.0

> **13 December reconciliation:** see `forecast-completion-route-and-clay-acceptance.md`.
> Corrections, measured offline: full input footprint is 1,320 m (132 px read
> with SCL halo), not 1,280 m; existing folds are full-width northing bands; the
> required cell-edge gap is 1,320 m = 3 cell rows; out-of-AOI context makes at
> least 669/6,371 cells abstain; 2018 imagery is not yet pinned. This draft and
> its pinned config are otherwise unchanged (config hash `4d29c638...`).

13 December 2026. **Draft for scientific decisions, not training approval.**
Machine-readable counterpart: `configs/forecast_evaluation_review.json`.
This continues the Astra roadmap; it does not rewrite existing data or models.

## 1. Evidence already established

The joint seasonal-support diagnostic is complete on the original 12 diagnostic
cells. Receipt SHA-256:
`8ef968b2435e85f29a42e4787c79b7a99a944d78a1db085a2403f71198ea687a`.
276 masks were decoded; the last 12 validity masks were uniquely determined by
their pinned 0-or-2500 valid counts, not independently re-decoded. Those masks
are sufficient for that diagnostic; they do not reconstruct six-band images,
per-pixel SCL values, or Clay inputs. Do not relabel this as successful recovery
of the failing reflectance object.

At the production minimum of four valid dates, none of the diagnostic growth
predicates changes relative to DW-only support. Two full-vs-selected-date
decisions still disagree for 2022–2024. Four dip/rebound examples persist and
four cells have exactly four supported 2024 acquisitions. This is not a random
citywide reference study or proof of the physical cause of the dip.

The 503 cause is unresolved. Earlier text that it “will recur” is too strong:
the saved evidence shows repeated failures, not certainty about a future read.
Future authorised reads need bounded safe request-ID/Date/Retry-After capture
and may encounter the same service issue; no new read is part of this step.

## 2. Prediction question and allowed claim

Predict a two-year change in the **Dynamic World seasonal modal built-class
fraction** for a 500 m cell: positive when the absolute change is at least
0.10. Keep declines as negatives and missing endpoint evidence as unscorable,
never a fabricated negative. Preserve original labels and original baselines.

Recommendation: finish an explicitly **exploratory satellite-proxy forecasting
project** while independent reference feasibility is unresolved. This is not
permission to call the labels physical construction truth or probabilities
deployment-ready. Claim-scope approval remains an open decision.

January–March acquisitions end at April 1, 00:00 UTC, exclusive. This is a
retrospective acquisition-time experiment: it does not prove that imagery,
derived products or pretrained weights were historically published, ingested
and processed by that instant. Strict historical-as-published claims require
separate timestamp evidence. A two-year evaluation does not validate 2030.

## 3. Cohort and feature manifest

Use the already implemented `proxy_comparison.build_cohort` rules as the common
start-time baseline: AOI support, finite five-index inputs, at least 50% usable
support per index, start built/water evidence, built fraction below 90%, water
fraction below 50%. Do not silently reuse the all-year eligibility flag.

Retain every candidate with issued/scorable/abstained flags and reasons. Image
support or unavailable embeddings may cause abstention, not quiet removal of
hard cells. Report coverage and model comparisons on identical declared subsets;
also report the full issued population. Label-endpoint support belongs only to
scoring. Do not select the training cohort using future image quality.

Every input manifest needs name, role (`predictor`, `eligibility`, `outcome`),
latest acquisition time, explicit endpoint use, release qualification, and
checkpoint pretraining qualification where applicable. `available_at` is
additionally mandatory for a historical-publication-time claim. The new
`check_feature_timing` guard rejects future acquisitions and unqualified claims.
It validates supplied provenance; it cannot establish that timestamps are true.

Do not add same-year December OSM, retrospective WorldPop as historically
available, endpoint imagery/support, or same-year full-year embeddings to this
March-cutoff model. Contextual ablations require their own defensible timing
contracts; they are not rescued merely because the source tables exist.

## 4. Comparisons that identify where signal comes from

| Arm | Purpose | Current status |
|---|---|---|
| A | Five satellite means, same-cohort logistic and constant controls | Preserve existing results; a new matched fit still needs its own scope |
| B | Compact predeclared starting-state and spatial features | Exact feature list/radius still to be frozen; no silent addition of starting BF |
| C | Frozen Clay core/context image representations + small regularised head | Synthetic compatibility passed; real-image acceptance and exact head/search pending |
| D | B+C only after C adds reproducible signal | Conditional, not an automatic fusion architecture |

The 128×128 six-band tensor spans 1,280 m at 10 m resolution. Its 500 m core is
pixels [39:89] on each axis; context extends 390 m beyond each side. The existing
adapter specifies a 132×132 source window for its two-pixel mask halo, fixed
normalisation, no resizing and no extra pretrained mask band. Reuse the pinned
adapter contract; do not declare these engineering gates scientifically proven.
Pretraining may postdate or overlap historical evaluation. Record this as
retrospective transfer, not a magically leakage-free historical deployment.

## 5. Temporal and spatial separation

2018–2020 is development training with training-only internal preprocessing and
spatial folds. 2020–2022 is the forward development stress test. Both have
already been inspected. 2022–2024 stays an **exposed diagnostic archive**, not
an untouched test to repeatedly optimise. Never train on a later transition
to evaluate an earlier one. Record every new benchmark view in a fresh receipt.

Existing spatial design: five contiguous 2 km block folds with a nominal 500 m
cell-footprint buffer. It is not automatically valid for larger image contexts.
Two 1,280 m patches can overlap when their 500 m cells are separated by 500 m:
the two 390 m extensions consume 780 m of separation. Recompute memberships
using actual full patch footprints, require non-overlap and retain at least a
500 m *patch-to-patch* gap for the proposed image comparison. A sufficient
axis-aligned cell-edge gap is 1,280 m (500 + 390 + 390); verify actual geometry,
including rounding to the grid, rather than reusing old memberships by name.
This larger exclusion can reduce sample/class counts; fail rather than invent
fold scores when a required class disappears.

`assert_disjoint_contexts` checks tiny planned/synthetic projected footprint
lists; it is not a replacement for a citywide spatial-index implementation.
Keep all dates of a cell together. If neighbourhood features extend farther
than Clay contexts, the largest input footprint controls separation.

A genuinely untouched later period or external region is needed for a
confirmatory improvement claim. Its data, labels, rights and costs are unknown.
Without it, the completed project must call revised-model results exploratory.
Do not manufacture a fresh test by reshuffling already inspected cells.

## 6. Selection and meaningful success

Average precision is primary, accompanied by prevalence, threshold precision/
recall, counts, Brier/calibration, coverage/abstentions and paired spatial
uncertainty. Report periods separately. Training-only preprocessing/PCA and
hyperparameter selection must stay inside appropriate folds. Learned dimension
reduction is not allowed to see validation or archive inputs during fitting.

Do not choose a new probability cutoff, hyperparameter budget, required
precision or review-capacity percentage here: these are unresolved choices,
not values to invent to pass current results. A future proposal must specify
one small tuning allowance and shared selection rules before fitting. Thresholds
come from development/OOF predictions only. Report both prespecified 2 km/5 km
uncertainty scales; resampling fixed predictions is not spatial-held-out fitting.

Model promotion needs a predeclared useful precision/recall or review-capacity
requirement, convincing uncertainty evidence, qualified label validity, acceptable
coverage and calibrated probabilities. An AP point estimate alone is insufficient.

## 7. Reference sample, not an LLM-generated answer

Keep `reference-label-validation-protocol.md` as the proposed reference design:
60 feasibility cell-transitions, ten in each of three periods × two mapped
classes, recorded seed/inclusion probabilities, no convenient replacements.
This is a feasibility pilot, not an accuracy-powered confirmatory sample.
Do not sample until the frame/cohort version and a usable dated/licensed source
are fixed. Source availability and qualified independent reviewers remain
unverified; independent labels cannot be completed by a coding agent alone.

Blinded independent endpoint interpretations need fraction bounds, explicit
ambiguous/unassessable statuses and adjudication. The 12 diagnostic cases remain
separate from probability-sample accuracy estimates. If no adequate reference
exists, narrow claims rather than certify construction from shared-sensor maps.

## 8. Exact scope completed by this implementation

Only a draft JSON contract, data-free guard functions, synthetic tests, this
review and an offline Modal receipt. Profile **sankar132095**, environment
**main**, Python **3.12**; no changes to the machine's global Modal profile.
One no-secret worker: 2 CPU/2 GiB, 300 s limit, test child 180 s, retries zero.
Cached image plus the four new implementation/config files; zero B2/EE reads,
weight downloads, model fits, label replacement or publication. Create-only
receipt under `results/scientific_design_review/forecast-review-2.0.0/`, <=1 MiB.
Expected worker seconds to a few minutes, compute of order cents or less,
excluding image/startup/API costs; not a billing cap. No new scientific dataset
statistics are computed. Tests demonstrate guards, not model usefulness.

## 9. Remaining decisions and completion route

Five unresolved decisions: proxy-vs-physical claim; genuinely new confirmation
versus exploratory reporting; reference-source/reviewer feasibility; operational
utility requirement; and exact image-context/feature/head/tuning specification.
The review guard cannot turn these into approvals by editing a status string.

After those decisions: bounded B2/encoder real-image acceptance proposal with
safe diagnostics, then a measured embedding canary, matched feature generation,
controlled fitting/evaluation, conditional explanations and an honest map demo.
New transfer/weights/fitting/output scopes need distinct approval. Do not mark
the project complete or predict an accuracy percentage while these gates remain.

## Acceptance record — 13 December 2026

**46 targeted tests passed in 0.12 s** on Modal Python 3.12.10,
`sankar132095/main`; no outbound attempts or attached secrets. These are new
contract/timing/context-geometry tests, not a new full-suite regression run.
App `ap-03nJrEU83owJCN5fkLRhKY`, call `fc-01M9QH1EVDAZH2PRZNFRXN8S86`,
image `im-oRSJyvcic1V9jUXXctjNOA`. All four local/remote source/config hashes
matched; reused isolation helpers matched the completed support receipt.
The review correctly returned `draft_reviewed_not_approved` with five open
decisions and no training, weights or B2 authority.

Receipt: `results/scientific_design_review/forecast-review-2.0.0/protocol-review-attempt-1.json`,
SHA-256 `7c79c1216c4624be90d1f4320aa7b3c98b7b08aa0a8202c153a41ad5f585d230`.
Do not rerun its occupied job/output. Baselines, labels and all prior outputs
remain unchanged. No Git publication or model-performance improvement occurred.
