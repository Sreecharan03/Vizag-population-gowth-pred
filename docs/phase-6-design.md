# Phase 6: dataset assembly and split design

Implementation checkpoint: 2 December 2026. Production and scientific review passed;
the explicit user gate remains pending. See [the completion record](phase-6-completion.md).

## Approved inputs and execution

Run all calculations and regression tests on Modal Python 3.12 in profile `sankar132095`,
environment `main`. B2 is persistent storage. Local execution only sends source/configuration,
receives small receipts, and decodes the remotely generated review PNG. Existing files are
preserved. No training, staging, commit, push or source-raster changes are included.

Six pinned inputs total 6,851,736 bytes: Phase 4.4 table and manifest, Phase 5.2 table and
manifest, fixed grid, and historical OSM manifest. The read-only preflight verified SHA-256,
exact versions, row counts, manifest bindings and dated OSM records. See
`results/phase6/contract-6.0.0/part6-preflight.json`.

## Part 6.1: scope of the leakage gate

Every allowlisted predictor has a source-epoch declaration. Each model row joins the Phase 4
table on `(grid_id, start_epoch)` and requires `feature_epoch == start_epoch`. Dynamic predictor
source epochs must be no later than the transition start. Static elevation/slope use the
Copernicus GLO-30 terrain assumption (main acquisition 2011–2015). Unknown/future epochs,
unregistered predictors, target endpoints, deltas, QA diagnostics and nonfinite predictor values
fail the gate. IDs, coordinates, fold IDs and transition metadata are not predictors.

This is **retrospective reference-epoch validation**, not proof of historical publication-time
availability. Limitations are carried in every production contract:

- WorldPop R2025A retrospectively models historical years; its covariate vintages are not
  independently established here.
- OSM snapshots are December 31; satellite/Dynamic World composites represent January–March.
  They share reference years but not precise observation dates.
- Frozen Phase 5 exclusions inherit all-epoch support eligibility, including later observation
  availability. This is a fixed research cohort, not a prospective eligibility rule.
- Static DEM is a research terrain assumption, not a time-specific reconstruction of surfaces.
- Population-growth columns have structural 2018/zero-denominator nulls. They are excluded from
  the primary experiment allowlists; no fill values are invented to increase training rows.

These qualifications must remain visible when later model results are presented. A genuine
as-of-date forecasting backtest would require a separate approved source-vintage contract.

## Part 6.2: temporal split

Training transitions: 2018→2020 and 2020→2022. Final temporal holdout: 2022→2024.
The unique sample key is `(grid_id, start_epoch, end_epoch)`, not just `grid_id`: the same
location can appear in different historical transitions. No transition key overlaps splits.
Excluded Phase 5 rows remain in a cohort audit and never acquire training targets.

## Part 6.3: buffered spatial validation

Spatial CV uses training transitions only. Every cell has a stable fold across transitions.
Metric cell centres are derived from verified 500 m grid bins; full square centres avoid
ambiguous clipped-boundary centroids. Super-grid blocks are partitioned into five contiguous
northing bands, balancing the cumulative count of training records rather than the number of
block rows. Band boundaries use record counts only, not class values. No super-grid block or
cell is divided between validation and training.

Candidate block sizes, evaluated in advance order, are 2, 3, 4 and 5 km. The first candidate
meeting declared size and class-support checks is retained. Selection never reads temporal
holdout labels or model scores. Memberships explicitly mark `train`, `validation`, and
`buffer_excluded`; training cells are at least 500 m from the validation band edges.
Fold sizes, positive/negative counts, each training transition and rare-class warnings are
reported. These distances reduce adjacent-cell contamination but do not establish that all
spatial autocorrelation has been removed; the distance is not fitted to a variogram.

## Part 6.4: nested ablation feature sets

| Experiment | Allowed predictors | Count |
|---|---|---:|
| E1 satellite-only | Five filtered index means | 5 |
| E2 plus population | E1 + population total and density | 7 |
| E3 plus roads/accessibility | E2 + road length/density, amenity count, nearest-amenity distance | 11 |
| E4 full | E3 + elevation and slope | 13 |

Each experiment documents its own row count and excluded row IDs. No across-experiment
intersection silently deletes additional data. Missing-value imputation, scaling, resampling,
class balancing, feature selection and fitting are not performed in Phase 6. Later preprocessing
must be fitted within each training fold only.

## Outputs and publication

Eight experiment training/holdout Parquets, spatial-cell and CV-membership Parquets, cohort
audit, four JSON reports, split-summary CSV and spatial-fold PNG: 17 payloads, plus one manifest.
Data: `vizag-geoai/v2/derived/datasets/contract-6.0.0/`.
Reports: `vizag-geoai/v2/results/phase6/contract-6.0.0/`.
Manifest: `vizag-geoai/v2/manifests/dataset_assembly_manifest.contract-6.0.0.json`.

The source contract caps reads at 16 MiB and new outputs at 64 MiB. Before publication, the
full suite and no-write calculation must pass. The publisher holds a cooperative Modal
reservation, rejects any existing current/historical destination version, disables automatic
request retries, verifies exact-version readback for each payload and writes the manifest last.
An ambiguous/partial publication stops and preserves the ledger; it is never blindly replayed.
External writers must honour the namespace reservation; ordinary PUT is not an atomic
create-if-absent guarantee.

The independent read-only review reopens every pinned published version and recomputes the
tables/reports from pinned Phase 4/5 inputs. Semantic Parquet equality and report equality are
required. The configuration and implementation fingerprints are retained in the manifest.

## Required user gate

Technical completion and scientific review do not automatically authorize Phase 7. As required
by plan.md, the user must review the zero-violation report (with the scope caveats above), the
split sizes and spatial map before model training begins. This gate remains pending until then.

## Primary references

- Scikit-learn grouping guidance: https://scikit-learn.org/stable/modules/cross_validation.html
- Spatial CV research: https://arxiv.org/abs/2005.14263
- Copernicus DEM acquisition description: https://doi.org/10.5270/ESA-c5d3d65
