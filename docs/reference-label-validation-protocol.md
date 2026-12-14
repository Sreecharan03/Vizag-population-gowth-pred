# Independent reference-label validation: Step 2 design

Date: 3 December 2026. Status: **design prepared, no sampling or imagery execution**.
The user requested the next logical step after the completed read-only audit.
This document does not authorize transfers, annotation, label changes or training.
Phase 8 remains on hold. Existing baseline and labels remain evidence.

Follow-up: [source-discovery findings](reference-imagery-source-discovery.md).
Official source routes were checked, but no exact-AOI dated reference inventory
was obtained. Interactive catalogue access/licensed-source metadata is the next
gate; no reference source has been certified.

## 1. Question and scope

In plain language: before changing the prediction model, check whether the
historical examples called “growth” actually show that much additional built land.
The Step 1 audit found period shifts and reversals, not proof of incorrect labels.

The assessment unit is a **cell-transition**, not an individual building or image.
Assess 2018–2020, 2020–2022 and 2022–2024 separately. The primary population is
the frozen eligible cohort in each period, not the intersection across all years.
Excluded cells require a separate eligibility assessment; results here cannot
validate their exclusion or establish accuracy over all Visakhapatnam land.

The published target is `BF(t2) - BF(t1) >= 0.10`, an absolute ten-percentage-point
change, not ten percent relative growth. BF is built modal-class pixel count
divided by valid AOI pixel count. A full 500 m square is 25 ha, so 0.10 corresponds
to 2.5 ha only for that full footprint. Edge-cell denominators are smaller.
Verify pinned raster masks, pixel-centre selection, CRS/transform and cell IDs
before interpretation; never substitute the full square for an AOI-clipped cell.

Reference imagery estimates physical built cover. Dynamic World uses a seasonal
per-pixel modal class. A single-date photo is not identical to a seasonal mode:
document this construct difference and within-season construction explicitly.
Do not silently redefine either target or the built class.

## 2. Reference-source gate: quality before quantity

Preferred evidence: licensed, dated, sufficiently detailed orthorectified imagery
from an independent sensor/provider, covering both endpoints within the respective
January–March windows. Provider, asset ID, acquisition date or date interval,
resolution, CRS, positional accuracy, cloud/shadow, licence and access provenance
must be recorded. Availability in this AOI and all four years is **not verified**.
No commercial purchase, browser export or imagery redistribution is authorized.

Reference hierarchy, not a claim that any source is already sufficient:

| Evidence | Permitted interpretation |
|---|---|
| Independently acquired detailed imagery with verified dates and rights | Candidate reference after resolution, alignment and semantic review |
| Historical Google Earth imagery | Potential human-viewed corroboration only; verify date ranges and usage rights. No scraping, assumed export licence or automatic ground-truth designation |
| Landsat Collection 2 surface reflectance | Independent 30 m sensor corroboration; not automatically detailed enough to resolve a ten-point change in mixed cells |
| Existing Sentinel-2 imagery and Dynamic World confidence/support | Useful internal consistency evidence; shared sensor means not fully independent reference truth |
| WorldCover or another automated land-cover map | Cross-product agreement, not independently verified ground truth |

No image provider has been selected. A generic basemap or imagery dated outside
the endpoint window cannot silently stand in for the required reference.
If only an outside-window image exists, record the offset and intervening-change
uncertainty; classify as temporally insufficient unless bracketing evidence
supports the endpoint. Do not assume absence of change between acquisition dates.
If references are unavailable, report feasibility failure and narrow the claims;
do not substitute conveniently visible cells for the random sample.

## 3. Probability sample and separate diagnostics

Proposed feasibility pilot: **60 cell-transitions**, ten drawn uniformly without
replacement from each of six strata: three periods × mapped growth/non-growth.
This is a reference-availability and interpretation pilot, **not** a precise
accuracy estimate or a new model test set. Draw on Modal only, using pinned source
identities, canonical sorted row IDs and a recorded seed fixed before selection.
Save population size, draw order, sample size and inclusion probability `n_h/N_h`.
Do not search seeds for nicer locations. Keep each period's sample separate;
shared cells/endpoints may be reused as evidence but are not independent repeats.

Known primary-stratum populations from the audit:

| Period | Mapped growth | Mapped non-growth | Eligible total |
|---|---:|---:|---:|
| 2018–2020 | 884 | 3,674 | 4,558 |
| 2020–2022 | 147 | 4,348 | 4,495 |
| 2022–2024 | 746 | 3,758 | 4,504 |

Random selection gives every eligible unit positive inclusion probability; it
does not guarantee every neighbourhood or coastal subtype appears. Review spatial
coverage without swapping cells. If geographic or near-threshold strata are needed,
revise and freeze the probability design before the confirmatory sample.

Separately inspect up to **12 diagnostic trajectories** selected by a declared
rule from the 258 rise/drop and 167 drop/rebound candidates. Include all three
endpoint dates. Keep these outside population accuracy estimates unless a unit
was independently drawn into the probability sample. Do not call diagnostic
counts evidence of real demolition or classifier failure in advance.

Possible later scale: **600 cell-transitions, 100 per stratum**, not yet approved.
This is an illustrative workload, not a power-derived final sample. With 100
independent observations, a worst-case binomial 95% half-width is about 9.8 points
before finite-population correction; this does not promise recall precision.
Rare true growth among mapped negatives can require many more negatives to
estimate omissions. Use pilot feasibility/variance and a prespecified precision
objective to freeze final allocation before drawing the confirmatory sample.
Keep protocol-development pilot results separate from confirmatory inference
unless a statistically valid combined design is specified beforehand.

## 4. Interpretation protocol

1. Calibrate the rubric on separate practice cells. Adopt the published Dynamic
   World built-class definition as the starting semantic reference; resolve roads,
   paved industrial areas, construction, bare soil, ports and mixed pixels in an
   explicit codebook before scoring. Buildings alone are not the target.
2. Two qualified interpreters independently review paired dates, blinded to mapped
   labels, probabilities, model predictions and reversal flags. Keep a separate
   ID-to-stratum key. Dates/location context remain visible. An LLM annotation is
   not a substitute for independent qualified reference interpretation.
3. Estimate endpoint built area on the exact analysis support, preferably by
   delineation and consistent 10 m-grid occupancy rules. Include lower/upper
   plausible fractions for unresolved boundaries, mixed pixels and obscuration;
   retain the evidence and method, not an unjustified exact percentage.
4. Let endpoints be `[L1,U1]` and `[L2,U2]`. The conservative change interval is
   `[L2-U1, U2-L1]`. Reference growth requires its lower bound `>=0.10`;
   reference non-growth requires its upper bound `<0.10`. Otherwise it is
   **threshold-ambiguous**. These bounds are interpretation uncertainty, not
   statistical 95% confidence intervals. Temporal/semantic failure is separately
   `unassessable`, not a forced negative.
5. Adjudicate disagreements using a third qualified reviewer; retain both original
   annotations and adjudication, including unresolved cases. Shared practice and
   adjudication do not turn correlated judgments into independent ground truth.

Example only: endpoint ranges `[0.20,0.22]` and `[0.34,0.36]` imply a 12–16 point
increase, definitely above the ten-point rule. `[0.20,0.24]` and `[0.31,0.35]`
imply 7–15 points, so the threshold label is uncertain. These are not Vizag results.

## 5. Analysis, nonresponse and uncertainty

Report availability, ambiguity and interpreter disagreement by period and stratum
first. No silent dropping or convenience replacement of cloudy/undated cases.
Retain their original inclusion probabilities. Report full-population conservative
bounds under unresolved classifications; assess any response-adjustment assumptions
explicitly. Complete-case accuracy alone describes only assessable cases and is
not automatically valid for the full eligible population.

For a completely resolved stratified sample, estimate each period's cell-count
error matrix by `p_ij = sum_h (N_h/N) * mean_h(I(mapped=i,reference=j))`.
Mapped-growth precision is `p_11/(p_10+p_11)`; reference-growth recall is
`p_11/(p_01+p_11)`. Report denominators, counts and design-consistent 95% intervals;
undefined ratios remain undefined. Stratified finite-population variance or a
documented design-consistent ratio/bootstrap procedure must account for unequal
sampling weights. Do not attach ordinary unweighted binomial intervals to pooled
oversampled classes. Analyse periods separately; any pooled analysis must account
for repeat cells across periods.

Cell-count accuracy is not land-area accuracy. An area-weighted estimate would
require the exact clipped support area and corresponding design-weighted
estimators. Do not report the unweighted average BF as city built-up percentage.
These metrics assess the **proxy labels**, not the logistic model's forecasting
accuracy. The already-viewed 2022–2024 benchmark cannot become a fresh holdout.

## 6. Records and fail-closed execution design

Required sample fields: protocol/hash, source versions/hashes, row/grid ID, period,
stratum, N_h, n_h, seed, draw rank, inclusion probability, analysis support identity.
Required reference fields: provider/asset/date range/rights, source hash where
lawfully obtainable, resolution/alignment/coverage, endpoint fraction bounds,
interpretation method, reviewer IDs, independent judgments, adjudication/reason,
reference status, and internal-consistency versus independent-evidence tier.

Future generated files must be new/create-only, never added to training by default:
sample manifest, blinded review packets, annotation table, adjudication table,
weighted report and completion receipt. No writes to existing contracts or baseline.
No B2 output paths are authorized by this design; freeze a new namespace in the
execution proposal only after source rights and sample workload are known.

Before any execution, present exact pinned B2 input keys/versions/bytes, external
asset sizes or enforceable staged limits, request/readback overhead, Modal worker
resources/timeout, allowed operations, local receipt caps, output keys, maximum
new bytes, runtime/cost, stop conditions and overwrite protections for approval.
Never guess exact transfer bytes from a nominal image size. For unknown sizes,
seek a bounded metadata-only discovery approval first, not an open-ended download.

Validation tests before data access must cover deterministic sampling, no duplicate
units, complete positive-probability frame, weights/stratum sizes, blinding,
mask/CRS/date checks, ambiguous thresholds, missing references, weighted estimates,
undefined metrics and create-only guards. Run tests/processing on Modal Python 3.12.
Stop/report authentication, source mismatch, date/rights failures or budget excess;
preserve partial evidence and do not retry into an occupied namespace.

## 7. Workload and decision gates

This design step: **zero Modal jobs, zero B2 bytes, zero image downloads, zero fits**;
local documentation only. Public documentation was consulted, not project imagery.

For planning only, at 10–20 minutes per transition per interpreter, 60 paired-date
units × two interpreters require **20–40 person-hours**, plus acquisition checks,
practice and adjudication. A 600-unit exercise could require **200–400 person-hours**
before those additions. These are assumptions, not measured timings or commitments.
Image licence, human-review and later Modal costs remain unpriced; no “few cents”
claim is appropriate for the complete reference study.

Gates, in order:

1. Verify an accessible, appropriately licensed reference source with sufficient
   dates/resolution. If none is available, report the limitation; do not certify labels.
2. Approve a bounded metadata/sample-preparation proposal, then implement/test it.
3. Run the approved feasibility pilot and obtain qualified human interpretation.
4. Freeze precision targets, final sampling allocation and analysis before the
   confirmatory study. Label-quality acceptance criteria must be agreed before
   results are revealed, not invented to pass the existing data.
5. Review label validity, source uncertainty and any required versioned corrections.
   Then decide exact forecast cutoff/horizon and leakage-safe validation before
   proposing boosted-tree/TabPFN training. No guaranteed model accuracy follows.

## Research supporting the design

- [Olofsson et al., 2014](https://doi.org/10.1016/j.rse.2014.02.015): probability sampling,
  higher-quality reference evidence, design-consistent estimates and uncertainty.
  [Accessible author paper copy](https://samv.elearning.unipd.it/pluginfile.php/175898/mod_resource/content/0/articolo_oloffson.pdf).
- [Dynamic World catalogue](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1):
  Sentinel-2-derived probabilistic classification and class descriptions; not surveyed truth.
- [Google Earth imagery-date guidance](https://support.google.com/earth/answer/6327779):
  imagery can have date ranges; displayed dates are not always an exact acquisition date.
- [USGS Landsat surface reflectance](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance):
  30 m products; independence of sensor does not establish adequacy for this reference task.

Sample sizes, fraction-bound rules and the proposed gate sequence above are this
project's **design proposals**, not numerical requirements prescribed by those sources.
