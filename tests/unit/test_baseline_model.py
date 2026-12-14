"""Synthetic-only tests; run on Modal, never train against production holdout."""
import copy
import hashlib
import json
import pickle

import numpy as np
import pandas as pd
import pytest
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src.models.base_trainer import (artifact_payloads, baseline_pipeline,
                                     evaluate_fold, evaluate_temporal_holdout, fit_training_fold,
                                     probability_metrics, save_new_bundle,
                                     spatial_cross_validate, validate_frame,
                                     validate_protocol)
from src.utils.io import load_config


@pytest.fixture
def config():
    return copy.deepcopy(load_config("model"))


@pytest.fixture
def sample():
    rows = []
    for fold in range(3):
        for cell in range(20):
            for start in (2018, 2020):
                positive = int(cell % 5 == 0)
                rows.append({"row_id": f"{fold}-{cell}-{start}", "grid_id": f"{fold}-{cell}",
                             "start_epoch": start, "end_epoch": start + 2,
                             "feature_epoch": start, "split": "training",
                             "growth_label": positive, "spatial_block": f"b{fold}",
                             "spatial_fold": fold, "signal": positive * 10.0 - 5.0,
                             "offset": float(fold * 50 + cell % 3)})
    return pd.DataFrame(rows)


@pytest.fixture
def memberships(sample):
    parts = []
    for fold in range(3):
        part = sample[["row_id", "grid_id"]].copy()
        part["fold"] = fold
        part["role"] = np.where(sample.spatial_fold.eq(fold), "validation", "train")
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


PREDICTORS = ["signal", "offset"]


def test_trainer_rejects_unscaled_features(sample, config):
    with pytest.raises(ValueError, match="pipeline"):
        fit_training_fold(LogisticRegression(), sample, PREDICTORS)
    with pytest.raises(ValueError, match="StandardScaler"):
        fit_training_fold(Pipeline([("classifier", LogisticRegression())]), sample, PREDICTORS)


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_trainer_rejects_nan_containing_matrix(sample, config, value):
    sample.loc[0, "signal"] = value
    with pytest.raises(ValueError, match="Nonfinite"):
        fit_training_fold(baseline_pipeline(config), sample, PREDICTORS)


def test_scaler_is_fitted_only_on_training_fold_and_template_is_not_reused(sample, config):
    train = sample.loc[sample.spatial_fold.ne(2)]
    template = baseline_pipeline(config)
    fitted = fit_training_fold(template, train, PREDICTORS)
    np.testing.assert_allclose(fitted.named_steps["scale"].mean_, train[PREDICTORS].mean())
    assert not np.allclose(fitted.named_steps["scale"].mean_, sample[PREDICTORS].mean())
    assert not hasattr(template.named_steps["scale"], "mean_")
    another = fit_training_fold(fitted, sample.loc[sample.spatial_fold.eq(2)], PREDICTORS)
    assert another is not fitted
    np.testing.assert_allclose(fitted.named_steps["scale"].mean_, train[PREDICTORS].mean())


def test_baseline_beats_trivial_majority_classifier(sample, memberships, config):
    # Deliberately separable fixture. This is not a promised real-data result.
    predictions, report = spatial_cross_validate(sample, memberships, PREDICTORS, config)
    metrics = report["out_of_fold"]["pooled"]
    assert metrics["model"]["average_precision"] > metrics["training_majority"]["average_precision"]
    assert metrics["model"]["f1"] > metrics["training_majority"]["f1"]
    assert metrics["model"]["brier_score"] < metrics["training_prevalence"]["brier_score"]
    assert len(predictions) == len(sample) and predictions.row_id.is_unique
    assert len(report["out_of_fold"]["transitions"]) == 2
    pooled = probability_metrics(predictions.growth_label, predictions.probability)
    assert metrics["model"] == pooled


def test_metrics_all_five_reported_and_in_valid_ranges():
    metrics = probability_metrics([0, 0, 1, 1], [0.1, 0.4, 0.6, 0.9])
    for key in ("average_precision", "pr_auc_trapezoid", "f1", "roc_auc", "brier_score"):
        assert 0 <= metrics[key] <= 1
    assert -1 <= metrics["cohen_kappa"] <= 1
    assert metrics["confusion_matrix"] == [[2, 0], [0, 2]]
    assert sum(b["count"] for b in metrics["calibration"]) == 4
    assert any(b["mean_probability"] is None for b in metrics["calibration"])
    json.dumps(metrics, allow_nan=False)


def test_ap_is_not_mislabeled_as_trapezoidal_pr_auc():
    result = probability_metrics([0, 1, 0, 1], [0.4, 0.3, 0.2, 0.1])
    assert result["average_precision"] != result["pr_auc_trapezoid"]


def test_negative_kappa_and_poor_model_results_are_reported():
    metrics = probability_metrics([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1])
    assert metrics["cohen_kappa"] == -1
    assert metrics["roc_auc"] == 0
    assert probability_metrics([0, 1], [0.1, 0.1])["single_predicted_class"]


def test_empty_fold_raises_not_silently_returns_zero(sample, config):
    with pytest.raises(ValueError, match="Empty"):
        fit_training_fold(baseline_pipeline(config), sample.iloc[:0], PREDICTORS)
    with pytest.raises(ValueError, match="Nonempty"):
        probability_metrics([], [])


@pytest.mark.parametrize("labels,probability", [([0, 0], [0.2, 0.3]),
    ([0, 1], [np.nan, 0.5]), ([0, 1], [0, 1.1]), ([0, 2], [0.2, 0.3]),
    ([0, 1], [0.1])])
def test_undefined_or_invalid_metrics_fail(labels, probability):
    with pytest.raises(ValueError):
        probability_metrics(labels, probability)


def test_reference_prevalence_comes_from_training_not_validation(sample, config):
    train = sample.loc[sample.spatial_fold.ne(2)]
    valid = sample.loc[sample.spatial_fold.eq(2)].copy()
    valid.loc[valid.index[:15], "growth_label"] = 1
    fitted = fit_training_fold(baseline_pipeline(config), train, PREDICTORS)
    predictions, _ = evaluate_fold(fitted, train, valid, PREDICTORS, config)
    assert predictions.reference_probability.eq(train.growth_label.mean()).all()
    assert train.growth_label.mean() != valid.growth_label.mean()


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "wrong_grid", "wrong_role", "holdout", "cell_fold"])
def test_membership_and_holdout_guards(sample, memberships, config, mutation):
    if mutation == "missing":
        memberships = memberships.iloc[1:]
    elif mutation == "duplicate":
        memberships = pd.concat([memberships, memberships.iloc[:1]])
    elif mutation == "wrong_grid":
        memberships.loc[0, "grid_id"] = "different"
    elif mutation == "wrong_role":
        memberships.loc[0, "role"] = "train"
    elif mutation == "holdout":
        sample.loc[0, "split"] = "temporal_holdout"
    else:
        sample.loc[0, "spatial_fold"] = 1
    with pytest.raises(ValueError):
        spatial_cross_validate(sample, memberships, PREDICTORS, config)


def test_buffer_excluded_records_are_not_fitted(sample, memberships, config):
    mask = memberships.fold.eq(0) & memberships.grid_id.eq("1-0")
    memberships.loc[mask, "role"] = "buffer_excluded"
    _, report = spatial_cross_validate(sample, memberships, PREDICTORS, config)
    assert report["folds"][0]["buffer_excluded_rows"] == 2
    assert report["folds"][0]["training_rows"] == 78


def test_leaking_cell_is_rejected_even_when_row_ids_differ(sample, config):
    train = sample.loc[sample.start_epoch.eq(2018)]
    valid = sample.loc[sample.start_epoch.eq(2020)]
    fitted = fit_training_fold(baseline_pipeline(config), train, PREDICTORS)
    with pytest.raises(ValueError, match="leakage"):
        evaluate_fold(fitted, train, valid, PREDICTORS, config)


def test_metadata_or_unapproved_features_cannot_be_used(sample):
    with pytest.raises(ValueError, match="allowlist"):
        validate_frame(sample, [*PREDICTORS, "growth_label"])
    sample["future_built_fraction"] = 0.9
    with pytest.raises(ValueError, match="schema"):
        validate_frame(sample, PREDICTORS)


def test_training_reference_cannot_be_changed_after_fitting(sample, config):
    train = sample.loc[sample.spatial_fold.ne(2)].copy()
    valid = sample.loc[sample.spatial_fold.eq(2)]
    fitted = fit_training_fold(baseline_pipeline(config), train, PREDICTORS)
    train.loc[train.index[0], "growth_label"] = 1 - train.iloc[0].growth_label
    with pytest.raises(ValueError, match="Reference training"):
        evaluate_fold(fitted, train, valid, PREDICTORS, config)


def test_temporal_evaluation_allows_same_cells_but_never_refits(sample, config):
    fitted = fit_training_fold(baseline_pipeline(config), sample, PREDICTORS)
    holdout = sample.loc[sample.start_epoch.eq(2020)].copy()
    holdout["row_id"] = "holdout-" + holdout.row_id
    holdout["start_epoch"] = 2022
    holdout["end_epoch"] = 2024
    holdout["feature_epoch"] = 2022
    holdout["split"] = "temporal_holdout"
    before = fitted.named_steps["classifier"].coef_.copy()
    predicted, report = evaluate_temporal_holdout(fitted, sample, holdout, PREDICTORS, config)
    assert len(predicted) == len(holdout) and report["pooled"]["model"]["rows"] == len(holdout)
    np.testing.assert_array_equal(before, fitted.named_steps["classifier"].coef_)
    with pytest.raises(ValueError, match="Only training"):
        fit_training_fold(baseline_pipeline(config), holdout, PREDICTORS)
    holdout["start_epoch"] = 2020
    holdout["feature_epoch"] = 2020
    with pytest.raises(ValueError, match="chronological"):
        evaluate_temporal_holdout(fitted, sample, holdout, PREDICTORS, config)


def test_nonconvergence_is_not_silent(sample, config):
    config["logistic_regression"]["max_iter"] = 1
    with pytest.raises(ConvergenceWarning):
        fit_training_fold(baseline_pipeline(config), sample, PREDICTORS)


def test_artifact_bundle_roundtrip_and_collision_protection(sample, config, tmp_path):
    fitted = fit_training_fold(baseline_pipeline(config), sample, PREDICTORS)
    source = {"synthetic": {"key": "synthetic_fixture", "bytes": 120,
                            "version_id": "fixture-v1", "sha256": "a" * 64}}
    bundle = artifact_payloads(fitted, PREDICTORS, {"synthetic_only": True}, config, source)
    manifest = json.loads(bundle["manifest.json"])
    assert manifest["predictors"] == PREDICTORS and "scikit-learn" in manifest["versions"]
    assert manifest["payloads"]["model.pkl"]["sha256"] == hashlib.sha256(bundle["model.pkl"]).hexdigest()
    # Safe only because this test just created these trusted bytes itself.
    restored = pickle.loads(bundle["model.pkl"])
    np.testing.assert_allclose(fitted.predict_proba(sample[PREDICTORS]),
                               restored.predict_proba(sample[PREDICTORS]))
    directory = save_new_bundle(tmp_path, "synthetic-run", bundle)
    before = (directory / "model.pkl").read_bytes()
    with pytest.raises(FileExistsError):
        save_new_bundle(tmp_path, "synthetic-run", bundle)
    assert (directory / "model.pkl").read_bytes() == before
    with pytest.raises(ValueError):
        save_new_bundle(tmp_path, "../unsafe", bundle)
    with pytest.raises(ValueError, match="identities"):
        artifact_payloads(fitted, PREDICTORS, {}, config, {})


def test_fixed_seed_reproduces_synthetic_predictions(sample, memberships, config):
    first, _ = spatial_cross_validate(sample, memberships, PREDICTORS, config)
    second, _ = spatial_cross_validate(sample, memberships, PREDICTORS, config)
    np.testing.assert_array_equal(first.probability, second.probability)


@pytest.mark.parametrize("key,value", [("classification_threshold", 0),
    ("classification_threshold", np.nan), ("calibration_bins", 1),
    ("calibration_bins", 2.5), ("primary_metric", "accuracy")])
def test_invalid_protocol_rejected(config, key, value):
    config[key] = value
    with pytest.raises(ValueError):
        validate_protocol(config)
