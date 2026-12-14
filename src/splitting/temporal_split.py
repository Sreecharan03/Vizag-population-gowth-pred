"""Approved transitions only; later holdout rows never enter training CV."""
from __future__ import annotations

import pandas as pd


KEYS = ["grid_id", "start_epoch", "end_epoch"]


def assign_temporal_split(frame, training_pairs, holdout_pair):
    result = frame.copy()
    train = {tuple(map(int, p)) for p in training_pairs}
    test = tuple(map(int, holdout_pair))
    if test in train or any(a >= b for a, b in (*train, test)):
        raise ValueError("Temporal pair policy is overlapping or reversed")
    if max(end for _, end in train) > test[0]:
        raise ValueError("Training transition extends past holdout start")
    if result[KEYS].isna().any().any() or result[KEYS].duplicated().any():
        raise ValueError("Temporal row keys are missing or duplicated")
    pairs = list(map(tuple, result[["start_epoch", "end_epoch"]].to_numpy()))
    if any(p not in train | {test} for p in pairs):
        raise ValueError("Unexpected temporal transition")
    assigned = pd.Series(["training" if p in train else "temporal_holdout" for p in pairs],
                         index=result.index)
    if "split" in result and not result["split"].eq(assigned).all():
        raise ValueError("Source split contradicts temporal policy")
    result["split"] = assigned
    result["row_id"] = (result.grid_id.astype(str) + ":" + result.start_epoch.astype(str)
                        + ":" + result.end_epoch.astype(str))
    return result


def split_report(frame, minimum_rows, minimum_positives):
    reports = []
    for (split, start, end), rows in frame.groupby(["split", "start_epoch", "end_epoch"], sort=True):
        positive = int(rows.growth_label.sum())
        reports.append({"split": split, "start_epoch": int(start), "end_epoch": int(end),
                        "rows": len(rows), "unique_cells": int(rows.grid_id.nunique()),
                        "positives": positive, "negatives": len(rows) - positive,
                        "positive_fraction": positive / len(rows)})
    holdout = frame.loc[frame.split.eq("temporal_holdout")]
    warnings = []
    if len(holdout) < minimum_rows or int(holdout.growth_label.sum()) < minimum_positives:
        warnings.append("Temporal holdout below configured minimum row/positive count")
    return {"transitions": reports, "warnings": warnings,
            "overlapping_transition_keys": int(frame[KEYS].duplicated().sum()),
            "same_cell_across_time_is_intentional": True}
