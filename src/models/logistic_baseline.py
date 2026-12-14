"""Approved E1-only execution with pinned inputs and create-only B2 outputs."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.datasets.phase6_job import read_verified
from src.models import base_trainer
from src.models.base_trainer import (artifact_payloads, baseline_pipeline,
                                     evaluate_temporal_holdout, fit_training_fold,
                                     score_predictions, spatial_cross_validate,
                                     validate_frame, validate_protocol)
from src.splitting.spatial_block_cv import build_memberships
from src.storage.archive_publish import _put_and_verify, require_new_keys


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def parquet_bytes(frame):
    stream = io.BytesIO()
    frame.to_parquet(stream, index=False, compression="zstd")
    return stream.getvalue()


def approved_protocol(config, model_config):
    approval = config["approval"]
    if (approval.get("phase6_gate_accepted") is not True
            or approval.get("production_training_approved") is not True
            or not approval.get("approval_text") or approval.get("approved_by") != "user"):
        raise PermissionError("Explicit Phase 6 gate and Part 7.2 run approvals required")
    validate_protocol(model_config)
    if (model_config["random_seed"] != 42 or model_config["classification_threshold"] != 0.5
            or model_config["calibration_bins"] != 10
            or model_config["logistic_regression"] != {
                "C": 1.0, "solver": "lbfgs", "max_iter": 2000, "class_weight": None}
            or model_config["evaluation"] != {
                "train_split": "training", "holdout_split": "temporal_holdout",
                "report_per_transition": True, "threshold_selection": "fixed_before_holdout",
                "calibration": "diagnostic_only_no_refitting"}):
        raise ValueError("Baseline protocol differs from approved frozen settings")
    return {**model_config, "contract_version": config["contract_version"],
            "production_training_approved": True}


def validate_dataset(frame, config, role):
    validate_frame(frame, config["predictors"])
    pairs = config["training_pairs"] if role == "training" else [config["holdout_pair"]]
    expected_split = "training" if role == "training" else "temporal_holdout"
    if (len(frame) != config[f"expected_{role}_rows"]
            or int(frame.growth_label.sum()) != config[f"expected_{role}_positives"]
            or not frame.split.eq(expected_split).all()
            or set(map(tuple, frame[["start_epoch", "end_epoch"]].drop_duplicates().values))
               != set(map(tuple, pairs))):
        raise ValueError(f"Frozen {role} row/label/transition contract differs")


def load_sources(client, bucket, config, assembly_config, *, include_holdout=False):
    """Preflight never downloads the holdout payload; production reads it only after fits."""
    body, manifest_identity = read_verified(client, bucket, config["source_manifest"])
    manifest = json.loads(body)
    if manifest.get("configuration") != assembly_config:
        raise ValueError("Pinned Phase 6 configuration drift")
    summary = manifest["summary"]
    if (summary["leakage_violations"] != 0
            or summary["experiments"][config["experiment"]]["predictors"] != config["predictors"]
            or assembly_config["primary_threshold_pct"] != 10):
        raise ValueError("Phase 6 leakage/predictor/label contract differs")
    records = manifest["outputs"]
    names = [r["name"] for r in records]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate Phase 6 output names")
    specs = {role: next(r for r in records if r["name"] == name)
             for role, name in config["source_names"].items()}
    if sum(r["bytes"] for r in specs.values()) + len(body) > config["maximum_source_bytes"]:
        raise ValueError("Source byte cap exceeded")
    frames, identities = {}, {"phase6_manifest": manifest_identity}
    for role, spec in specs.items():
        if role == "holdout" and not include_holdout:
            continue
        raw, identities[role] = read_verified(client, bucket, spec)
        frames[role] = (pd.read_parquet(io.BytesIO(raw)) if spec["key"].endswith(".parquet")
                        else json.loads(raw))
    validate_dataset(frames["training"], config, "training")
    if include_holdout:
        validate_dataset(frames["holdout"], config, "holdout")
    spatial = frames["spatial_report"]
    if (frames["leakage_report"].get("violations") != 0
            or spatial.get("status") != "passed" or spatial.get("cell_overlap_violations") != 0
            or spatial.get("selection_uses_holdout") is not False
            or spatial["buffer_m"] != assembly_config["spatial"]["buffer_m"]):
        raise ValueError("Phase 6 source review gates failed")
    minimal = frames["training"][["row_id", "grid_id", "start_epoch", "end_epoch", "split", "growth_label"]]
    assigned, regenerated, stats = build_memberships(
        minimal, frames["cells"][["grid_id", "easting_bin", "northing_bin"]],
        assembly_config["spatial"], spatial["block_size_m"])
    pd.testing.assert_frame_equal(
        regenerated.sort_values(["fold", "row_id"]).reset_index(drop=True),
        frames["memberships"].sort_values(["fold", "row_id"]).reset_index(drop=True))
    if len(stats) != config["expected_folds"] or stats != spatial["folds"]:
        raise ValueError("Regenerated spatial fold statistics differ")
    lookup = assigned.set_index("grid_id")
    for column in ("spatial_fold", "spatial_block"):
        if not np.array_equal(frames["training"][column].to_numpy(),
                              lookup.loc[frames["training"].grid_id, column].to_numpy()):
            raise ValueError("Training spatial assignment differs")
    return frames, identities, specs, manifest


def preflight(client, bucket, config, assembly_config, model_config):
    protocol = approved_protocol(config, model_config)
    require_new_keys(client, bucket, [*config["outputs"].values(), config["manifest_key"]])
    frames, sources, specs, manifest = load_sources(client, bucket, config, assembly_config)
    return {"status": "phase7_baseline_preflight_passed", "b2_writes": 0, "fits": 0,
            "holdout_payload_read": False, "training_rows": len(frames["training"]),
            "input_bytes_read": sum(r["bytes"] for r in sources.values()),
            "complete_source_set_bytes": sum(r["bytes"] for r in specs.values()) + config["source_manifest"]["bytes"],
            "predictors": config["predictors"], "folds": frames["spatial_report"]["folds"],
            "source_identities": sources, "holdout_identity": specs["holdout"],
            "output_keys": config["outputs"], "manifest_key": config["manifest_key"],
            "protocol": protocol, "approval": config["approval"],
            "limitations": manifest["configuration"]["limitations"]}


def scientific_review(metrics, limitations):
    assessments = []
    for evaluation_name, evaluation in (("spatial_oof", metrics["spatial_cv"]["out_of_fold"]),
                                        ("temporal_holdout", metrics["temporal_holdout"])):
        for period, report in [("pooled", evaluation["pooled"]), *[
                (f"{r['start_epoch']}-{r['end_epoch']}", r) for r in evaluation["transitions"]]]:
            model, reference = report["model"], report["training_prevalence"]
            flags = []
            if model["single_predicted_class"]:
                flags.append("single_predicted_class_at_frozen_0.5_threshold")
            if model["average_precision"] <= reference["average_precision"]:
                flags.append("average_precision_not_above_training_prevalence_reference")
            if model["brier_score"] >= reference["brier_score"]:
                flags.append("brier_not_better_than_training_prevalence_reference")
            assessments.append({"evaluation": evaluation_name, "period": period, "flags": flags,
                "average_precision_delta": model["average_precision"]-reference["average_precision"],
                "brier_improvement": reference["brier_score"]-model["brier_score"]})
    return {"technical_checks": "passed", "phase7_user_gate": "pending",
            "feature_scope": "E1 uses only satellite indices; population, OSM and DEM vintage caveats concern later experiments, not E1 predictors.",
            "interpretation": "Adverse scores are scientific findings, not altered or suppressed.",
            "assessments": assessments, "limitations": [*limitations,
                "Spatial CV is not forward-chaining: the pooled historical training transitions are spatially partitioned.",
                "No uncertainty intervals or field-verified label accuracy are established by this baseline.",
                "A two-year transition baseline does not validate a six-year 2030 forecast."],
            "phase8_automatically_authorized": False}


def calculate(client, bucket, config, assembly_config, model_config, checkpoint=None):
    protocol = approved_protocol(config, model_config)
    frames, sources, specs, manifest = load_sources(client, bucket, config, assembly_config)
    training, predictors = frames["training"], config["predictors"]
    if checkpoint:
        checkpoint({"status": "fitting_spatial_cv", "fits_planned": config["expected_folds"]+1,
                    "holdout_payload_read": False})
    oof, spatial_metrics = spatial_cross_validate(training, frames["memberships"], predictors, protocol)
    fitted = fit_training_fold(baseline_pipeline(protocol), training, predictors)
    if checkpoint:
        checkpoint({"status": "all_six_fits_complete_before_holdout_read", "fits_completed": config["expected_folds"]+1})
    raw, sources["holdout"] = read_verified(client, bucket, specs["holdout"])
    holdout = pd.read_parquet(io.BytesIO(raw))
    validate_dataset(holdout, config, "holdout")
    holdout_predictions, temporal_metrics = evaluate_temporal_holdout(fitted, training, holdout, predictors, protocol)
    metrics = {"experiment": config["experiment"], "spatial_cv": spatial_metrics,
               "temporal_holdout": temporal_metrics, "predictors": predictors,
               "fits_completed": config["expected_folds"]+1,
               "threshold_selected_on_holdout": False, "protocol": protocol}
    review = scientific_review(metrics, manifest["configuration"]["limitations"])
    bundle = artifact_payloads(fitted, predictors, metrics, protocol, sources)
    metadata = json.loads(bundle["manifest.json"])
    metadata["payloads"]["E1_metrics.json"] = metadata["payloads"].pop("metrics.json")
    metadata["run_configuration"] = config
    metadata["fitted_linear_state"] = base_trainer.fitted_linear_state(fitted)
    metadata["implementation_sha256"] = {
        "base_trainer": hashlib.sha256(Path(base_trainer.__file__).read_bytes()).hexdigest(),
        "logistic_baseline": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    payloads = {"model.pkl": bundle["model.pkl"], "training_metadata.json": json_bytes(metadata),
                "E1_metrics.json": bundle["metrics.json"],
                "spatial_oof_predictions.parquet": parquet_bytes(oof),
                "temporal_holdout_predictions.parquet": parquet_bytes(holdout_predictions),
                "scientific_review.json": json_bytes(review)}
    if (set(payloads) != set(config["outputs"])
            or sum(map(len, payloads.values())) + config["maximum_manifest_bytes"] > config["maximum_output_bytes"]):
        raise ValueError("Baseline payload inventory or 16 MiB byte cap failed")
    return payloads, metrics, sources, review


def build(client, bucket, config, assembly_config, model_config, *, checkpoint=None):
    approved_protocol(config, model_config)
    require_new_keys(client, bucket, [*config["outputs"].values(), config["manifest_key"]])
    payloads, metrics, sources, review = calculate(client, bucket, config, assembly_config, model_config, checkpoint)
    require_new_keys(client, bucket, [*config["outputs"].values(), config["manifest_key"]])
    verified = []
    for name, body in payloads.items():
        if checkpoint:
            checkpoint({"status": "publishing", "attempted_key": config["outputs"][name],
                        "verified_outputs": list(verified), "holdout_evaluated": True})
        verified.append({"name": name, **_put_and_verify(
            client, bucket, config["outputs"][name], body, config["contract_version"])})
    record = {"contract_version": config["contract_version"], "configuration": config,
              "sources": sources, "outputs": verified, "fits_completed": config["expected_folds"]+1,
              "scientific_review": review, "phase7_user_gate": "pending",
              "publication_policy": "cooperative_reservation_create_only_exact_version_readback_manifest_last"}
    body = json_bytes(record)
    if (len(body) > config["maximum_manifest_bytes"]
            or len(body)+sum(map(len, payloads.values())) > config["maximum_output_bytes"]):
        raise ValueError("Completion manifest exceeds approved cap")
    if checkpoint:
        checkpoint({"status": "publishing_manifest", "attempted_key": config["manifest_key"],
                    "verified_outputs": list(verified), "holdout_evaluated": True})
    identity = _put_and_verify(client, bucket, config["manifest_key"], body, config["contract_version"])
    return {"status": "baseline_published_user_scientific_gate_pending", "b2_writes": len(verified)+1,
            "outputs": verified, "manifest": identity,
            "total_bytes": sum(r["bytes"] for r in verified)+identity["bytes"],
            "spatial_oof_model_metrics": metrics["spatial_cv"]["out_of_fold"]["pooled"]["model"],
            "temporal_holdout_metrics": metrics["temporal_holdout"]["pooled"],
            "scientific_review": review, "fits_completed": config["expected_folds"]+1}


def review_published(client, bucket, config, assembly_config, model_config):
    """Recompute metrics from saved predictions, without refitting or unpickling."""
    from src.storage.archive_publish import exact_versions
    versions = exact_versions(client, bucket, config["manifest_key"])
    if len(versions) != 1 or not versions[0].get("IsLatest"):
        raise ValueError("Baseline completion manifest missing/ambiguous")
    head = client.head_object(Bucket=bucket, Key=config["manifest_key"], VersionId=versions[0]["VersionId"])
    if not 0 < head["ContentLength"] <= config["maximum_manifest_bytes"]:
        raise ValueError("Baseline manifest size invalid")
    spec = {"key": config["manifest_key"], "bytes": head["ContentLength"],
            "sha256": head["Metadata"]["sha256"], "version_id": versions[0]["VersionId"]}
    body, identity = read_verified(client, bucket, spec)
    record = json.loads(body)
    if record["configuration"] != config or len(record["outputs"]) != len(config["outputs"]):
        raise ValueError("Published baseline configuration/inventory drift")
    if {r["name"]: r["key"] for r in record["outputs"]} != config["outputs"]:
        raise ValueError("Published output keys differ")
    payloads = {r["name"]: read_verified(client, bucket, r)[0] for r in record["outputs"]}
    metrics, metadata = json.loads(payloads["E1_metrics.json"]), json.loads(payloads["training_metadata.json"])
    frames, sources, specs, source_manifest = load_sources(client, bucket, config, assembly_config, include_holdout=True)
    if record["sources"] != sources or metadata["sources"] != sources:
        raise ValueError("Published sources differ from pinned inputs")
    protocol = approved_protocol(config, model_config)
    if metrics["protocol"] != protocol or metadata["config"] != protocol:
        raise ValueError("Published training protocol differs")
    for name in ("model.pkl", "E1_metrics.json"):
        if metadata["payloads"][name] != {"bytes": len(payloads[name]), "sha256": hashlib.sha256(payloads[name]).hexdigest()}:
            raise ValueError("Training metadata payload hash mismatch")
    def validate_probabilities(predictions, training, state):
        from scipy.special import expit
        if state["classes"] != [0, 1] or state["training_rows_sha256"] != base_trainer._training_identity(training, config["predictors"]):
            raise ValueError("Saved linear model training identity differs")
        x = frames["holdout" if predictions.row_id.isin(frames["holdout"].row_id).all() else "training"].set_index("row_id")
        matrix = x.loc[predictions.row_id, config["predictors"]].to_numpy(dtype=float)
        expected = expit(((matrix-np.asarray(state["mean"]))/np.asarray(state["scale"]))
                         @ np.asarray(state["coefficients"]) + state["intercept"])
        np.testing.assert_allclose(predictions.probability, expected, rtol=1e-12, atol=1e-12)
        prevalence = float(training.growth_label.mean())
        if (not predictions.reference_probability.eq(prevalence).all()
                or not predictions.majority_probability.eq(float(prevalence >= 0.5)).all()):
            raise ValueError("Saved references do not use training-only labels")
    for role, name, expected in (
            ("training", "spatial_oof_predictions.parquet", metrics["spatial_cv"]["out_of_fold"]),
            ("holdout", "temporal_holdout_predictions.parquet", metrics["temporal_holdout"])):
        predictions = pd.read_parquet(io.BytesIO(payloads[name]))
        original = frames[role].set_index("row_id")
        if len(predictions) != len(original) or predictions.row_id.duplicated().any() or set(predictions.row_id) != set(original.index):
            raise ValueError("Saved prediction row inventory differs")
        aligned = original.loc[predictions.row_id]
        for column in ("grid_id", "growth_label", "start_epoch", "end_epoch"):
            if not np.array_equal(aligned[column].to_numpy(), predictions[column].to_numpy()):
                raise ValueError("Saved prediction identity/truth differs")
        if not np.array_equal(predictions.predicted_label.to_numpy(),
                              (predictions.probability >= protocol["classification_threshold"]).astype(int).to_numpy()):
            raise ValueError("Saved thresholded predictions differ")
        if score_predictions(predictions, protocol) != expected:
            raise ValueError("Recomputed saved-prediction metrics differ")
        if role == "training":
            for fold_report in metrics["spatial_cv"]["folds"]:
                fold = fold_report["fold"]
                part = predictions.loc[predictions.fold.eq(fold)]
                if not set(part.row_id) == set(frames["memberships"].loc[
                        frames["memberships"].fold.eq(fold) & frames["memberships"].role.eq("validation"), "row_id"]):
                    raise ValueError("Saved OOF fold identity differs")
                if score_predictions(part, protocol) != fold_report["evaluation"]:
                    raise ValueError("Recomputed fold metrics differ")
                train_ids = frames["memberships"].loc[
                    frames["memberships"].fold.eq(fold) & frames["memberships"].role.eq("train"), "row_id"]
                validate_probabilities(part, frames["training"].set_index("row_id", drop=False).loc[train_ids].reset_index(drop=True),
                                       fold_report["fitted_linear_state"])
        else:
            validate_probabilities(predictions, frames["training"], metadata["fitted_linear_state"])
    expected_review = scientific_review(metrics, source_manifest["configuration"]["limitations"])
    if json.loads(payloads["scientific_review.json"]) != expected_review or record["scientific_review"] != expected_review:
        raise ValueError("Scientific assessment differs")
    return {"status": "baseline_independent_metrics_review_passed_user_gate_pending", "b2_writes": 0,
            "model_refits": 0, "model_unpickled": False, "verified_outputs": len(payloads),
            "manifest": identity, "metrics": metrics, "scientific_review": expected_review}
