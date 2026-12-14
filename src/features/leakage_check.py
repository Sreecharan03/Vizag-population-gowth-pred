"""Fail closed when any model predictor lacks start-time provenance."""
from __future__ import annotations

import numpy as np
import pandas as pd


def audit_predictors(frame, predictors, provenance):
    """Check *each* predictor's declared source epoch against each row's t1.

    This is a retrospective reference-epoch check, not proof that a later
    published modeled product was available historically.
    """
    if not predictors or len(set(predictors)) != len(predictors):
        raise ValueError("Predictors must be a nonempty unique allowlist")
    if set(provenance) != set(predictors):
        raise ValueError("Every predictor needs exactly one provenance declaration")
    cutoff = pd.to_numeric(frame["start_epoch"], errors="raise")
    if cutoff.isna().any() or not np.isfinite(cutoff).all():
        raise ValueError("Start-epoch cutoff is missing/nonfinite")
    checked = []
    for column in predictors:
        if (column not in frame or column in {"growth_label", "start_epoch", "end_epoch", "grid_id"}
                or any(word in column for word in ("_t2", "delta", "label", "eligible", "diagnostic"))):
            raise ValueError(f"Forbidden/missing predictor: {column}")
        spec = provenance[column]
        if spec.get("mode") == "epoch_column":
            source = pd.to_numeric(frame[spec["column"]], errors="raise")
        elif spec.get("mode") == "static":
            source = pd.Series(spec["latest_observation_epoch"], index=frame.index)
        else:
            raise ValueError(f"Unknown provenance policy: {column}")
        bad = source.isna() | ~np.isfinite(source) | source.gt(cutoff)
        if bad.any():
            example = frame.loc[bad, ["grid_id", "start_epoch"]].iloc[0].to_dict()
            raise ValueError(f"Future/unknown source epoch for {column}: {example}")
        values = pd.to_numeric(frame[column], errors="raise")
        if not np.isfinite(values).all():
            raise ValueError(f"Missing/nonfinite predictor: {column}")
        checked.append({"feature": column, "rows_checked": len(frame),
                        "source_epoch_min": int(source.min()),
                        "source_epoch_max": int(source.max()), "violations": 0,
                        "provenance": spec})
    return {"status": "passed", "rows_checked": len(frame), "violations": 0,
            "scope": "reference_epoch_not_historical_publication_availability",
            "features": checked}
