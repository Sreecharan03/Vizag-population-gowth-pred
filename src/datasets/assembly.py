"""Explicit feature ablations, past-only joins and row-level accounting."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.features.leakage_check import audit_predictors
from src.splitting.temporal_split import assign_temporal_split, split_report


def prepare_rows(features, labels, config):
    if features[["grid_id", "epoch"]].isna().any().any() or features[["grid_id", "epoch"]].duplicated().any():
        raise ValueError("Feature keys are missing/duplicate")
    if (len(features) != config["expected_feature_rows"] or len(labels) != config["expected_label_rows"]
            or features.grid_id.nunique() != config["expected_cells"]
            or labels.grid_id.nunique() != config["expected_cells"]):
        raise ValueError("Dataset input coverage mismatch")
    if set(features.grid_id) != set(labels.grid_id):
        raise ValueError("Feature and label cell sets differ")
    for start, end, _ in ((a, b, None) for a, b in [*config["training_pairs"], config["holdout_pair"]]):
        subset = labels.loc[labels.start_epoch.eq(start) & labels.end_epoch.eq(end)]
        if len(subset) != config["expected_cells"]:
            raise ValueError("A transition does not cover every grid cell")
    source = assign_temporal_split(labels, config["training_pairs"], config["holdout_pair"])
    if (not source.candidate_threshold_fraction.eq(config["primary_threshold_pct"] / 100).all()
            or source.loc[~source.label_eligible, "growth_label_candidate"].notna().any()):
        raise ValueError("Label threshold or exclusion contract mismatch")
    eligible = source.loc[source.label_eligible].copy()
    if (eligible.growth_label_candidate.isna().any()
            or not eligible.growth_label_candidate.isin([0, 1]).all()):
        raise ValueError("Eligible labels must be binary/nonmissing")
    # Only approved features are read into the model row. No label endpoints,
    # deltas, unfiltered diagnostics, coordinates or QA flags are predictors.
    allowed = [c for group in config["feature_groups"].values() for c in group]
    if len(allowed) != len(set(allowed)):
        raise ValueError("Feature groups overlap")
    feature_view = features[["grid_id", "epoch", *allowed]].rename(columns={"epoch": "feature_epoch"})
    meta = eligible[["row_id", "grid_id", "start_epoch", "end_epoch", "split", "growth_label_candidate"]]
    joined = meta.merge(feature_view, left_on=["grid_id", "start_epoch"],
                        right_on=["grid_id", "feature_epoch"], how="left", validate="many_to_one")
    if joined.feature_epoch.isna().any() or not joined.feature_epoch.eq(joined.start_epoch).all():
        raise ValueError("Missing start-epoch feature join")
    joined = joined.rename(columns={"growth_label_candidate": "growth_label"})
    joined["growth_label"] = joined.growth_label.astype("int8")
    cohort = source[["row_id", "grid_id", "start_epoch", "end_epoch", "split", "label_eligible",
                     "excluded_missing_evidence", "excluded_analysis_ineligible",
                     "excluded_already_built", "excluded_majority_water"]].copy()
    cohort["model_row_retained"] = cohort.label_eligible
    return joined, cohort


def assemble_experiments(joined, config):
    datasets, reports, leakage = {}, {}, {}
    base = ["row_id", "grid_id", "start_epoch", "end_epoch", "feature_epoch", "split", "growth_label"]
    for name, groups in config["experiments"].items():
        predictors = [c for g in groups for c in config["feature_groups"][g]]
        numeric = joined[predictors].apply(pd.to_numeric, errors="raise")
        complete = np.isfinite(numeric).all(axis=1)
        table = joined.loc[complete, [*base, *predictors]].sort_values(
            ["start_epoch", "end_epoch", "grid_id"]).reset_index(drop=True)
        if table.empty:
            raise ValueError(f"No usable rows for {name}")
        provenance = {c: ({"mode": "static", "latest_observation_epoch": 2015,
                           "basis": "Copernicus GLO-30 static terrain assumption"}
                          if c in config["feature_groups"]["terrain"]
                          else {"mode": "epoch_column", "column": "feature_epoch",
                                "basis": "verified source table at transition start epoch"})
                      for c in predictors}
        leakage[name] = audit_predictors(table, predictors, provenance)
        datasets[name] = table
        splits = split_report(table, config["minimum_holdout_rows"], config["minimum_holdout_positives"])
        reports[name] = {"predictors": predictors, "predictor_count": len(predictors),
                         "rows": len(table), "eligible_label_rows": len(joined),
                         "dropped_missing_feature_rows": int((~complete).sum()),
                         "dropped_row_ids": joined.loc[~complete, "row_id"].tolist(), **splits}
    return datasets, reports, leakage
