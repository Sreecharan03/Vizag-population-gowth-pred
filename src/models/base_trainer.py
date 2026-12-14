"""Fold-local fitting and honest probability evaluation; no production IO."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import pickle
import platform
import warnings

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, auc,
                             balanced_accuracy_score, brier_score_loss,
                             cohen_kappa_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score,
                             recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


METADATA = ("row_id", "grid_id", "start_epoch", "end_epoch", "feature_epoch",
            "split", "growth_label", "spatial_block", "spatial_fold")


def validate_protocol(config):
    if (not np.isfinite(config["classification_threshold"])
            or not 0 < config["classification_threshold"] < 1
            or isinstance(config["calibration_bins"], bool)
            or not isinstance(config["calibration_bins"], int)
            or config["calibration_bins"] < 2):
        raise ValueError("Invalid threshold/calibration protocol")
    if config["primary_metric"] != "average_precision":
        raise ValueError("Primary metric must be explicitly average_precision")
    if not isinstance(config["random_seed"], int):
        raise ValueError("Explicit integer random seed required")
    settings = config["logistic_regression"]
    if (settings["C"] <= 0 or settings["max_iter"] < 1
            or settings["solver"] != "lbfgs" or settings["class_weight"] is not None):
        raise ValueError("Unsupported frozen baseline hyperparameters")
    return config


def baseline_pipeline(config):
    validate_protocol(config)
    return Pipeline([("scale", StandardScaler()),
                     ("classifier", LogisticRegression(
                         **config["logistic_regression"], random_state=config["random_seed"]))])


def validate_frame(frame, predictors):
    if (not predictors or len(predictors) != len(set(predictors))
            or set(predictors) & set(METADATA)):
        raise ValueError("Predictors must be a unique explicit non-metadata allowlist")
    expected = set(METADATA) | set(predictors)
    if set(frame.columns) != expected or frame.columns.duplicated().any():
        raise ValueError("Dataset schema differs from the frozen predictor allowlist")
    if frame.empty:
        raise ValueError("Empty fold/dataset")
    if frame[list(METADATA)].isna().any().any() or frame.row_id.duplicated().any():
        raise ValueError("Missing metadata or duplicate row IDs")
    if frame[["grid_id", "start_epoch", "end_epoch"]].duplicated().any():
        raise ValueError("Duplicate cell transition")
    if (not frame.feature_epoch.eq(frame.start_epoch).all()
            or not frame.end_epoch.gt(frame.start_epoch).all()):
        raise ValueError("Predictor epoch/transition mismatch")
    if not frame.growth_label.isin([0, 1]).all():
        raise ValueError("Targets must be binary")
    values = frame[list(predictors)].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite predictor matrix: no silent imputation")
    return frame[list(predictors)], frame.growth_label.to_numpy(dtype=int)


def _binary(y):
    values = np.asarray(y)
    if values.ndim != 1 or not len(values) or not np.isin(values, [0, 1]).all():
        raise ValueError("Nonempty binary labels required")
    if len(np.unique(values)) != 2:
        raise ValueError("Both classes required; ranking metrics are undefined otherwise")
    return values.astype(int)


def _training_identity(frame, predictors):
    ordered = frame.sort_values("row_id")[[*METADATA, *predictors]]
    body = pd.util.hash_pandas_object(ordered, index=False).to_numpy().tobytes()
    return hashlib.sha256(body).hexdigest()


def probability_metrics(y, probability, *, threshold=0.5, bins=10):
    y = _binary(y)
    p = np.asarray(probability, dtype=float)
    if (p.shape != y.shape or not np.isfinite(p).all()
            or np.any((p < 0) | (p > 1)) or not 0 < threshold < 1
            or not isinstance(bins, int) or isinstance(bins, bool) or bins < 2):
        raise ValueError("Invalid probabilities or evaluation protocol")
    predicted = (p >= threshold).astype(int)
    precision, recall, _ = precision_recall_curve(y, p)
    index = np.minimum((p * bins).astype(int), bins - 1)
    calibration = []
    ece = 0.0
    for number in range(bins):
        selected = index == number
        count = int(selected.sum())
        mean = float(p[selected].mean()) if count else None
        observed = float(y[selected].mean()) if count else None
        if count:
            ece += count / len(y) * abs(mean - observed)
        calibration.append({"lower": number / bins, "upper": (number + 1) / bins,
                            "count": count, "mean_probability": mean,
                            "observed_fraction": observed})
    return {"rows": len(y), "positives": int(y.sum()), "prevalence": float(y.mean()),
            "threshold": threshold, "average_precision": float(average_precision_score(y, p)),
            "pr_auc_trapezoid": float(auc(recall, precision)),
            "roc_auc": float(roc_auc_score(y, p)),
            "f1": float(f1_score(y, predicted, zero_division=0)),
            "precision": float(precision_score(y, predicted, zero_division=0)),
            "recall": float(recall_score(y, predicted, zero_division=0)),
            "accuracy": float(accuracy_score(y, predicted)),
            "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
            "cohen_kappa": float(cohen_kappa_score(y, predicted)),
            "brier_score": float(brier_score_loss(y, p)),
            "confusion_matrix": confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
            "single_predicted_class": bool(len(np.unique(predicted)) == 1),
            "expected_calibration_error": float(ece), "calibration": calibration}


def fit_training_fold(template, frame, predictors):
    """Clone before fitting; scaling is learned only from this training subset."""
    x, y = validate_frame(frame, predictors)
    _binary(y)
    if not frame.split.eq("training").all():
        raise ValueError("Only training rows may fit a model")
    if not isinstance(template, Pipeline):
        raise ValueError("A preprocessing pipeline is required; unscaled estimators rejected")
    if isinstance(template.steps[-1][1], LogisticRegression):
        if (len(template.steps) != 2
                or not isinstance(template.steps[0][1], StandardScaler)):
            raise ValueError("Logistic regression requires fold-local StandardScaler")
    fitted = clone(template)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        fitted.fit(x, y)
    if set(fitted.classes_) != {0, 1} or not hasattr(fitted, "predict_proba"):
        raise ValueError("Binary probability estimator required")
    fitted.vizag_training_sha256_ = _training_identity(frame, predictors)
    return fitted


def score_predictions(predictions, config):
    options = {"threshold": config["classification_threshold"],
               "bins": config["calibration_bins"]}
    def report(rows):
        return {name: probability_metrics(rows.growth_label, rows[column], **options)
                for name, column in (("model", "probability"),
                                     ("training_prevalence", "reference_probability"),
                                     ("training_majority", "majority_probability"))}
    return {"pooled": report(predictions), "transitions": [
        {"start_epoch": int(start), "end_epoch": int(end), **report(rows)}
        for (start, end), rows in predictions.groupby(["start_epoch", "end_epoch"], sort=True)]}


def fitted_linear_state(fitted):
    """JSON-safe state for independently checking logistic predictions without unpickling."""
    return {"mean": fitted.named_steps["scale"].mean_.tolist(),
            "scale": fitted.named_steps["scale"].scale_.tolist(),
            "coefficients": fitted.steps[-1][1].coef_[0].tolist(),
            "intercept": float(fitted.steps[-1][1].intercept_[0]),
            "classes": fitted.classes_.tolist(),
            "training_rows_sha256": fitted.vizag_training_sha256_}


def evaluate_fold(fitted, training, validation, predictors, config):
    validate_protocol(config)
    validate_frame(training, predictors)
    validate_frame(validation, predictors)
    if not training.split.eq("training").all() or not validation.split.eq("training").all():
        raise ValueError("Spatial CV cannot consume temporal holdout rows")
    if set(training.row_id) & set(validation.row_id) or set(training.grid_id) & set(validation.grid_id):
        raise ValueError("Spatial train/validation leakage")
    return _evaluate_predictions(fitted, training, validation, predictors, config)


def evaluate_temporal_holdout(fitted, training, holdout, predictors, config):
    """Score an already fitted model; caller must control one-time holdout access."""
    validate_protocol(config)
    validate_frame(training, predictors)
    validate_frame(holdout, predictors)
    if (not training.split.eq("training").all()
            or not holdout.split.eq("temporal_holdout").all()
            or len(holdout[["start_epoch", "end_epoch"]].drop_duplicates()) != 1
            or training.end_epoch.max() > holdout.start_epoch.min()
            or set(training.row_id) & set(holdout.row_id)):
        raise ValueError("Invalid chronological holdout boundary")
    # A cell may recur through time; banning repeated cell IDs here would
    # incorrectly turn the temporal evaluation into a spatial-only holdout.
    return _evaluate_predictions(fitted, training, holdout, predictors, config)


def _evaluate_predictions(fitted, training, validation, predictors, config):
    x, _ = validate_frame(validation, predictors)
    _, train_y = validate_frame(training, predictors)
    if list(fitted.feature_names_in_) != list(predictors):
        raise ValueError("Fitted feature order differs")
    if fitted.vizag_training_sha256_ != _training_identity(training, predictors):
        raise ValueError("Reference training rows differ from the fitted model")
    positive_index = list(fitted.classes_).index(1)
    result = validation[["row_id", "grid_id", "start_epoch", "end_epoch", "growth_label"]].copy()
    result["probability"] = fitted.predict_proba(x)[:, positive_index]
    prevalence = float(train_y.mean())
    result["reference_probability"] = prevalence
    result["majority_probability"] = float(prevalence >= 0.5)
    result["predicted_label"] = (result.probability >= config["classification_threshold"]).astype(int)
    return result, score_predictions(result, config)


def spatial_cross_validate(frame, memberships, predictors, config, template=None):
    """Consume complete Phase 6 roles, including explicit buffer exclusions."""
    validate_protocol(config)
    validate_frame(frame, predictors)
    if not frame.split.eq("training").all():
        raise ValueError("Temporal holdout is forbidden in spatial CV")
    if (set(memberships.columns) != {"row_id", "grid_id", "fold", "role"}
            or memberships.isna().any().any()
            or memberships[["row_id", "fold"]].duplicated().any()
            or not memberships.role.isin(["train", "validation", "buffer_excluded"]).all()):
        raise ValueError("Invalid/duplicate CV memberships")
    folds = sorted(frame.spatial_fold.unique())
    if len(folds) < 2 or set(folds) != set(memberships.fold):
        raise ValueError("Membership fold set differs from dataset")
    if frame.groupby("grid_id").spatial_fold.nunique().max() != 1:
        raise ValueError("A cell spans multiple spatial folds")
    template = baseline_pipeline(config) if template is None else template
    predictions, reports = [], []
    indexed = frame.set_index("row_id", drop=False)
    for fold in folds:
        roles = memberships.loc[memberships.fold.eq(fold)].set_index("row_id")
        if set(roles.index) != set(indexed.index):
            raise ValueError("Incomplete membership rows")
        aligned = roles.loc[indexed.index]
        if not np.array_equal(aligned.grid_id.to_numpy(), indexed.grid_id.to_numpy()):
            raise ValueError("Membership grid identity mismatch")
        validation_mask = aligned.role.eq("validation").to_numpy()
        if not np.array_equal(validation_mask, indexed.spatial_fold.eq(fold).to_numpy()):
            raise ValueError("Validation roles differ from frozen spatial assignment")
        train = indexed.loc[aligned.role.eq("train").to_numpy()].reset_index(drop=True)
        valid = indexed.loc[validation_mask].reset_index(drop=True)
        fitted = fit_training_fold(template, train, predictors)
        predicted, metrics = evaluate_fold(fitted, train, valid, predictors, config)
        predicted["fold"] = int(fold)
        predictions.append(predicted)
        fold_report = {"fold": int(fold), "training_rows": len(train),
                       "buffer_excluded_rows": int(aligned.role.eq("buffer_excluded").sum()),
                       "evaluation": metrics}
        if isinstance(fitted.steps[-1][1], LogisticRegression):
            fold_report["fitted_linear_state"] = fitted_linear_state(fitted)
        reports.append(fold_report)
    oof = pd.concat(predictions, ignore_index=True)
    if len(oof) != len(frame) or oof.row_id.duplicated().any():
        raise ValueError("OOF predictions do not cover each training row exactly once")
    return oof, {"folds": reports, "out_of_fold": score_predictions(oof, config),
                 "aggregation": "pooled OOF metrics recomputed, not a mean of fold scores"}


def artifact_payloads(fitted, predictors, metrics, config, source_identities):
    """Prepare in-memory bytes only. Pickles are trusted-code artifacts, not safe input."""
    validate_protocol(config)
    if list(fitted.feature_names_in_) != list(predictors) or not source_identities:
        raise ValueError("Exact predictors and source identities required")
    for source in source_identities.values():
        if (not {"key", "version_id", "bytes", "sha256"} <= set(source)
                or source["bytes"] <= 0 or len(source["sha256"]) != 64):
            raise ValueError("Incomplete source identity")
    def encode(value):
        return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    payloads = {"model.pkl": pickle.dumps(fitted, protocol=5), "metrics.json": encode(metrics)}
    manifest = {"contract_version": config["contract_version"], "predictors": list(predictors),
                "config": config, "sources": source_identities, "python": platform.python_version(),
                "versions": {name: importlib.metadata.version(name)
                             for name in ("scikit-learn", "numpy", "scipy", "pandas")},
                "model_parameters": fitted.steps[-1][1].get_params(deep=False),
                "training_rows_sha256": fitted.vizag_training_sha256_,
                "warning": "Never unpickle untrusted bytes; reload requires compatible package versions.",
                "payloads": {name: {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
                             for name, body in payloads.items()}}
    payloads["manifest.json"] = encode(manifest)
    if sum(map(len, payloads.values())) > 32 * 1024 * 1024:
        raise ValueError("Model artifact bundle exceeds 32 MiB cap")
    return payloads


def save_new_bundle(parent, run_name, payloads):
    """Create an exclusive run directory; never overwrite or clean up artifacts."""
    if not run_name or run_name in {".", ".."} or any(c in run_name for c in ("/", "\\", ":")):
        raise ValueError("Run name must be one directory component")
    if set(payloads) != {"model.pkl", "metrics.json", "manifest.json"}:
        raise ValueError("Unexpected artifact bundle")
    destination = parent / run_name
    destination.mkdir(exist_ok=False)
    for name, body in payloads.items():
        with (destination / name).open("xb") as stream:
            stream.write(body)
    return destination
