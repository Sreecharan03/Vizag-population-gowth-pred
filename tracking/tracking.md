# Vizag GeoAI — Tracking Hub

**Read this file FIRST in any new session.** This directory is the
persistent memory of the project — a set of files that let a brand-new LLM session, with zero conversation
history, pick up exactly where the last session left off with no manual re-explanation from the user.

[`../plan.md`](../plan.md) at repo root is the *static* operating manual — what to build and how. The files
in this directory are the *dynamic* record of what has actually happened. If the two ever disagree,
`plan.md` is authoritative on *what to build*; this directory is authoritative on *what's been done so far*.

## Current Status Snapshot

**Latest — 7 December 2026:** the individual-date review has completed, including
collection, verification of all 36 saved panel hashes and visual inspection.
Receipt: `results/scientific_design_review/review-1.4.1/patch-review-receipt.json`;
1,837,790,536 read bytes, 7,019 range requests, 288 cell-date statistics, zero
B2 writes/fits. Regression: 617 passed. Do not rerun or recollect this job.
Four reversal cases remain unresolved; four cells have only four nonempty
selected dates in 2024. Training remains paused pending the explicit scientific
claim/evaluation gate in [the final review](../docs/sentinel-individual-date-review.md).
Older checkpoints below describe prior stages.

**7 December checkpoint:** corrected image run and all 12 panels reviewed;
350,145,520 bytes, 1,339 requests, 36 cell-year checks passed, no B2 writes/fits.
Four reversal cases remain unresolved. Phase 8 paused; the metadata-only review
row below is historical. See [completed findings](../docs/sentinel-image-review-findings.md).

| Field | Value |
|---|---|
| Last updated | 2026-12-07 |
| Compute | Modal only — profile `sankar132095`, environment `main`; local checkout is source/control-plane only |
| Persistent storage | Backblaze B2 only; Modal container disk is ephemeral scratch |
| Tests | **602 passed, two existing warnings**, 34.46 seconds on Modal; run `ap-RzWJvdBTvoFHAvv4JDDJBx`. Corrected patch run completed; visual findings documented. |
| Phase 0 (scaffolding) | **All 5 parts done** — repo init, path resolution, logging+validation, geospatial stack + B2 connectivity, full storage layer (backends/manifest/guard/evict). Implementation complete; formal Gate checklist walk-through with the user hasn't happened as a distinct step, but every item on it is independently satisfied (see `progress.md`). |
| Phase 1 (boundary & config) | **Fully complete, Gate confirmed.** Part 1.1: real GVMC boundary from OpenStreetMap (relation 17493324, 625.15 km²), cross-checked exact match against B2's existing copy, user confirmed `results/phase1_boundary_check.png` 2026-10-10 ("yes"). Part 1.2: `temporal.yaml` (epochs `[2018,2020,2022,2024]` — confirmed against the real B2 inventory, not assumed), `grid.yaml` (500 m), `label.yaml` (5/10/20%, primary 10%). |
| Phase 2 (B2 inventory) | **Fully complete, Gate confirmed.** 6/6 parts done. 2.1 (out of order, ahead of Phase 1): full real inventory, 1,474 objects, 205.85 GB — confirms A1. 2.2: real tile requirements via MGRS — only `T44QQE` strictly required; DEM/WorldCover/OSM confirmed missing (then). 2.3: 86/86 raw scenes integrity-audited OK. 2.4: fetched DEM+WorldCover+OSM, 9/9 verified, uploaded to B2, local preserved. 2.5: re-confirmed zero Sentinel-2 gaps. 2.6: manifests backed up to B2, resume-drill proven by test. **A1–A5 all confirmed** (A5 — B2 pricing — confirmed 2026-10-10: user on a paid plan, pricing accepted). |
| Phase 3 (preprocessing) | **Complete: 8/8 and user gate-confirmed (2026-11-10).** Review evidence and the affected-index-only outlier rule are approved. Original rasters remain unchanged; Part 4.2 subsequently implemented the policy. |
| Phase 4 (grid & features) | **Complete: 4/4 technically complete.** Contract 4.4.0 contains 25,484 cell-year rows, 69 columns, all 6,371 cells and four epochs; 6,355 cells are model-eligible and 16 remain explicitly ineligible. |
| Phase 5 (labels) | **Complete; gate confirmed 2026-11-14.** Corrected Dynamic World contract 5.1.1 produced four AOI-masked epochs and 25,484 cell-year evidence rows. Contract 5.2.0 produced 19,113 endpoint-only transition rows with auditable exclusions. Contract 5.3.0 compared 5%/10%/20%; the user explicitly confirmed 10 percentage points as primary. Phase 6 gate subsequently accepted 2026-12-02. |
| Phase 6 (datasets/splits) | **4/4 complete; gate accepted 2026-12-02** through the approved Part 7.2 proposal, with retrospective qualifications retained. Four experiments each contain 9,053 training and 4,504 holdout rows; five contiguous 2 km block folds use a 500 m buffer. All 18 B2 objects were independently reviewed. See `docs/phase-6-completion.md`. |
| Phase 7 (baseline) | **2/2 technically complete; user gate pending.** Six E1 fits; seven create-only outputs, 441,432 bytes. Independent zero-write/no-refit review passed. Holdout AP 0.2929, ROC 0.7084, F1 0.0184, recall 7/746 (0.94%); Brier 0.1450 worse than reference 0.1409. Not forecast-ready. No Phase 8 execution authorized. See `docs/phase-7.2-baseline.md`. |
| Scientific-design review | **Cell-evidence audit and image-review metadata plan complete 2026-12-06; Phase 8 on hold.** Latest run `ap-l9XgBIRPrhLLS1O0cqRiJC`: nine payloads, 3,987,644 bytes, 15 raster HEAD identities; zero raster payload reads/B2 writes/fits. Selected 12 cases including four matched stable comparisons. Eight Sentinel dates per epoch are subsets of DW date sets. Cause of 2022 dip remains unresolved. Receipt 52,032 bytes; next bounded raster-transfer/visual gate, not training. See `docs/sentinel-image-review-proposal.md`. |
| Git repo? | Reconnected safely on 2026-11-04. Local `main` is attached to `origin/main`; remote is `https://github.com/Sreecharan03/Vizag-population-gowth-pred.git`. The user approved documenting and publishing the recovered checkpoint on 2026-11-06. |
| B2 / storage config | **Fully confirmed.** Bucket `satilliate-images`, endpoint `https://s3.us-east-005.backblazeb2.com`, read scope verified against real data. Studio budget: **150 GB max** in `configs/storage.yaml` — everything beyond that stays in B2 only. |
| Infrastructure version | **0.2.0** — Modal compute + B2 persistent storage migration remotely verified |
| Standing rules (persistent memory, apply every session) | Use verified geographic sources; follow one-part approvals and explicit transfer approval; preserve B2 and local files. User authorized this checkpoint's commit/push on 2026-11-09; follow latest instructions for future releases. |

Full detail: [`progress.md`](progress.md).

## Files in this directory

| File | What's in it |
|---|---|
| [`overview.md`](overview.md) | Condensed project overview: pipeline, constraints, phase list |
| [`architecture.md`](architecture.md) | Technical architecture: storage tiers, backend abstraction, repo layout, config status, decisions log |
| [`progress.md`](progress.md) | Phase-by-phase status table and per-part completion log |
| [`changelog.md`](changelog.md) | Reverse-chronological log of decisions and completed parts |
| [`bugs_and_fixes.md`](bugs_and_fixes.md) | Bug log (symptom/root cause/fix) + known plan-level risks to watch for |
| [`open_questions.md`](open_questions.md) | Unconfirmed assumptions/config values only the user can supply — never guess these |
| [`md_index.md`](md_index.md) | Index of every markdown file in the whole repo |
| [`handoff.md`](handoff.md) | Step-by-step instructions for a new/cold session: what to read, what rules to follow, what to update before reporting back |

**Recommended read order for a new session:** this file → `overview.md` → `progress.md` →
`architecture.md` → `open_questions.md` → `handoff.md` → then `../plan.md` in full.

**[`../README.md`](../README.md)** is the human-facing summary (status table, setup instructions, repo
layout) — created 2026-10-10. Keep it in sync whenever a phase's status changes (see `handoff.md` §3).

## Update rule

At the end of every approved "part" (per `plan.md` Section 0's PROPOSE→WAIT→IMPLEMENT→TEST→REPORT→WAIT
loop), and any time a bug is hit/fixed, a config value is confirmed, or a plan deviation is discussed:
update the relevant child file(s) listed above. Treat this as an implicit last step of every REPORT. Full
checklist of what to update is in [`handoff.md`](handoff.md) Section 3.
