"""Contiguous northing bands of super-grid blocks, with a metric gap.

    Block selection uses training labels only, never the temporal holdout.
    A cell has one spatial fold across all historical transitions.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def assign_blocks(cells, size_m, folds, cell_size_m=500, weights=None):
    if (size_m < cell_size_m or size_m % cell_size_m or folds < 2
            or cells.grid_id.duplicated().any()):
        raise ValueError("Invalid spatial grid/block policy")
    result = cells.sort_values("grid_id").reset_index(drop=True).copy()
    for name in ("easting_bin", "northing_bin"):
        values = pd.to_numeric(result[name], errors="raise")
        if not np.isfinite(values).all() or not values.eq(np.floor(values)).all():
            raise ValueError("Grid bins must be finite integers")
    # Full-cell centres, not clipped polygon centroids: exact deterministic ties.
    result["x_m"] = (result.easting_bin + .5) * cell_size_m
    result["y_m"] = (result.northing_bin + .5) * cell_size_m
    bx = np.floor(result.x_m / size_m).astype("int64")
    by = np.floor(result.y_m / size_m).astype("int64")
    bands = sorted(by.unique())
    if len(bands) < folds:
        raise ValueError("Not enough northing block rows for contiguous folds")
    # Equal numbers of northing rows are not equal numbers of observations in
    # an irregular coastal AOI. Use only training-record counts, not their y.
    weight = (pd.Series(1.0, index=result.index) if weights is None
              else result.grid_id.map(weights).fillna(0.0))
    if not np.isfinite(weight).all() or weight.lt(0).any() or weight.sum() <= 0:
        raise ValueError("Invalid spatial balance weights")
    totals = weight.groupby(by).sum().reindex(bands)
    cumulative = totals.cumsum().to_numpy()
    mapping, first = {}, 0
    for fold in range(folds):
        if fold == folds-1:
            end = len(bands)
        else:
            last_index = len(bands) - (folds-fold)
            candidates = np.arange(first, last_index+1)
            target = cumulative[-1] * (fold+1)/folds
            end = int(candidates[np.argmin(np.abs(cumulative[candidates]-target))])+1
        mapping.update({int(b): fold for b in bands[first:end]})
        first = end
    result["spatial_fold"] = by.map(mapping).astype("int64")
    result["block_y"] = by
    result["spatial_block"] = bx.astype(str) + ":" + by.astype(str)
    return result


def build_memberships(training, cells, config, size_m):
    if not training.split.eq("training").all():
        raise ValueError("Spatial CV received temporal-holdout rows")
    if not config["minimum_block_size_m"] <= size_m <= config["maximum_block_size_m"]:
        raise ValueError("Spatial block size outside configured bounds")
    assigned = assign_blocks(cells, size_m, config["folds"], config["cell_size_m"],
                             weights=training.grid_id.value_counts())
    rows = training.merge(assigned, on="grid_id", validate="many_to_one", how="left")
    if rows.spatial_fold.isna().any() or rows.row_id.duplicated().any():
        raise ValueError("Spatial membership join missing/duplicate cells")
    memberships, reports = [], []
    for fold in range(config["folds"]):
        validation = rows.spatial_fold.eq(fold)
        if not validation.any():
            raise ValueError("Empty spatial validation fold")
        block_rows = assigned.loc[assigned.spatial_fold.eq(fold), "block_y"]
        lower = int(block_rows.min()) * size_m
        upper = (int(block_rows.max()) + 1) * size_m
        # Conservative gap from whole block-band edges, applied to both epochs.
        outside = ((rows.y_m + config["cell_size_m"] / 2 <= lower - config["buffer_m"])
                   | (rows.y_m - config["cell_size_m"] / 2 >= upper + config["buffer_m"]))
        train_mask = ~validation & outside
        role = np.where(validation, "validation", np.where(train_mask, "train", "buffer_excluded"))
        memberships.append(pd.DataFrame({"row_id": rows.row_id, "grid_id": rows.grid_id,
                                         "fold": fold, "role": role}))
        stats = {"fold": fold, "block_size_m": size_m, "buffer_m": config["buffer_m"]}
        for label, mask in (("train", train_mask), ("validation", validation)):
            sample = rows.loc[mask]
            positives = int(sample.growth_label.sum())
            stats.update({f"{label}_rows": len(sample), f"{label}_positives": positives,
                          f"{label}_negatives": len(sample) - positives,
                          f"{label}_positive_fraction": positives / len(sample) if len(sample) else 0.0,
                          f"{label}_cells": int(sample.grid_id.nunique())})
        stats["buffer_excluded_rows"] = int((role == "buffer_excluded").sum())
        stats["by_transition"] = []
        for (start, end), sub in rows.groupby(["start_epoch", "end_epoch"]):
            index = sub.index
            for label, mask in (("train", train_mask), ("validation", validation)):
                sample = rows.loc[index[mask.loc[index]]]
                positive = int(sample.growth_label.sum())
                stats["by_transition"].append({"role": label, "start_epoch": int(start),
                    "end_epoch": int(end), "rows": len(sample), "positives": positive,
                    "negatives": len(sample)-positive})
        if set(rows.loc[train_mask, "grid_id"]) & set(rows.loc[validation, "grid_id"]):
            raise ValueError("Spatial train/validation cell overlap")
        reports.append(stats)
    return assigned, pd.concat(memberships, ignore_index=True), reports


def select_spatial_plan(training, cells, config):
    candidates = []
    for size in config["block_sizes_m"]:
        assigned, memberships, stats = build_memberships(training, cells, config, size)
        counts = [s["validation_rows"] for s in stats]
        ratio = max(counts) / min(counts)
        valid = (ratio <= config["maximum_fold_size_ratio"] and all(
            s["validation_rows"] >= config["minimum_validation_rows"]
            and s["validation_positives"] >= config["minimum_validation_positives"]
            and s["validation_negatives"] > 0 and s["train_positives"] > 0
            and s["train_negatives"] > 0 for s in stats))
        candidates.append({"block_size_m": size, "passes": valid,
                           "validation_size_ratio": ratio, "folds": stats})
        if valid:
            warnings = [f"Fold {s['fold']} validation positive fraction below 5%"
                        for s in stats if s["validation_positive_fraction"] < config["imbalance_warning_fraction"]]
            for stat in stats:
                for row in stat["by_transition"]:
                    if (row["role"] == "validation" and row["rows"]
                            and row["positives"] / row["rows"] < config["imbalance_warning_fraction"]):
                        warnings.append(f"Fold {stat['fold']} {row['start_epoch']}-{row['end_epoch']} "
                                        f"has {row['positives']}/{row['rows']} validation positives")
            return assigned, memberships, {"status": "passed", "block_size_m": size,
                "folds": stats, "candidates": candidates, "warnings": warnings,
                "selection_uses_holdout": False, "cell_overlap_violations": 0,
                "band_balance": "training_record_counts_only_not_class_values",
                "buffer_m": config["buffer_m"], "partition": "contiguous_northing_block_bands"}
    raise ValueError(f"No spatial block candidate meets gates: {candidates}")
