"""Production orchestration tested against synthetic tables and fake versioned B2."""
import copy
import hashlib
import io
import json

import numpy as np
import pandas as pd
import pytest

from src.models import logistic_baseline as job
from src.splitting.spatial_block_cv import build_memberships
from src.utils.io import load_config
from tests.unit.test_archive_publish import FakeClient


@pytest.fixture
def environment():
    config = copy.deepcopy(load_config("baseline_training"))
    assembly = copy.deepcopy(load_config("dataset_assembly"))
    model = copy.deepcopy(load_config("model"))
    cells = pd.DataFrame([{"grid_id": f"g{x}-{y}", "easting_bin": x, "northing_bin": y}
                          for y in range(24) for x in range(6)])
    assembly["spatial"]["folds"] = config["expected_folds"] = 3
    rows = []
    for r in cells.itertuples():
        for start in (2018, 2020, 2022):
            label = int(r.easting_bin % 3 == 0)
            row = {"row_id": f"{r.grid_id}:{start}", "grid_id": r.grid_id,
                   "start_epoch": start, "end_epoch": start+2, "feature_epoch": start,
                   "growth_label": label, "split": "temporal_holdout" if start == 2022 else "training"}
            row.update({p: label*0.8-0.4+i*0.01+r.northing_bin*0.001
                        for i, p in enumerate(config["predictors"])})
            rows.append(row)
    all_rows = pd.DataFrame(rows)
    minimal = all_rows.loc[all_rows.split.eq("training"),
                           ["row_id", "grid_id", "start_epoch", "end_epoch", "split", "growth_label"]]
    assigned, memberships, stats = build_memberships(minimal, cells, assembly["spatial"], 2000)
    all_rows = all_rows.merge(assigned[["grid_id", "spatial_fold", "spatial_block"]], on="grid_id", validate="many_to_one")
    training = all_rows.loc[all_rows.split.eq("training")].reset_index(drop=True)
    holdout = all_rows.loc[all_rows.split.eq("temporal_holdout")].reset_index(drop=True)
    for role, frame in (("training", training), ("holdout", holdout)):
        config[f"expected_{role}_rows"] = len(frame)
        config[f"expected_{role}_positives"] = int(frame.growth_label.sum())
    source_frames = {"training": training, "holdout": holdout, "memberships": memberships,
                     "cells": assigned, "spatial_report": {"status": "passed", "folds": stats,
                         "selection_uses_holdout": False, "cell_overlap_violations": 0,
                         "block_size_m": 2000, "buffer_m": assembly["spatial"]["buffer_m"]},
                     "leakage_report": {"violations": 0}}
    client = FakeClient()
    records = []
    for role, name in config["source_names"].items():
        value = source_frames[role]
        body = job.parquet_bytes(value) if isinstance(value, pd.DataFrame) else job.json_bytes(value)
        key = "fixture/" + name
        digest = hashlib.sha256(body).hexdigest()
        version = client.add(key, body, digest)
        records.append({"name": name, "key": key, "bytes": len(body), "sha256": digest, "version_id": version})
    manifest = {"configuration": assembly, "summary": {"leakage_violations": 0,
        "experiments": {config["experiment"]: {"predictors": config["predictors"]}}}, "outputs": records}
    body = job.json_bytes(manifest)
    key = "fixture/phase6_manifest.json"
    digest = hashlib.sha256(body).hexdigest()
    config["source_manifest"] = {"key": key, "bytes": len(body), "sha256": digest,
                                  "version_id": client.add(key, body, digest)}
    return client, config, assembly, model, source_frames


def test_readonly_preflight_reconstructs_buffer_and_never_reads_holdout(environment):
    client, config, assembly, model, _ = environment
    result = job.preflight(client, "bucket", config, assembly, model)
    assert result["b2_writes"] == result["fits"] == 0
    assert not result["holdout_payload_read"] and not client.puts
    assert "fixture/"+config["source_names"]["holdout"] not in client.gets
    assert len(result["folds"]) == 3


def test_build_is_manifest_last_and_independently_reviewed_without_refits(environment, monkeypatch):
    client, config, assembly, model, _ = environment
    original = copy.deepcopy(client.objects)
    checkpoints = []
    result = job.build(client, "bucket", config, assembly, model, checkpoint=lambda s: checkpoints.append(s))
    assert result["b2_writes"] == 7 and result["fits_completed"] == 4
    assert client.puts[-1] == config["manifest_key"]
    assert all(client.objects[k] == v for k, v in original.items())
    assert result["total_bytes"] <= config["maximum_output_bytes"]
    # A reviewer must not fit any model or load any pickle.
    def forbidden(*args, **kwargs):
        raise AssertionError("Review attempted refitting or unpickling")
    monkeypatch.setattr(job, "fit_training_fold", forbidden)
    monkeypatch.setattr(job, "spatial_cross_validate", forbidden)
    monkeypatch.setattr("pickle.loads", forbidden)
    reviewed = job.review_published(client, "bucket", config, assembly, model)
    assert reviewed["verified_outputs"] == 6 and reviewed["b2_writes"] == 0
    assert not reviewed["model_unpickled"] and reviewed["model_refits"] == 0
    assert reviewed["scientific_review"]["phase7_user_gate"] == "pending"


def test_holdout_is_opened_only_after_every_fit(environment, monkeypatch):
    client, config, assembly, model, _ = environment
    completed = []
    real_read = job.read_verified
    def read(*args):
        if args[2]["key"] == "fixture/"+config["source_names"]["holdout"]:
            assert "all_six_fits_complete_before_holdout_read" in completed
        return real_read(*args)
    monkeypatch.setattr(job, "read_verified", read)
    job.calculate(client, "bucket", config, assembly, model,
                  checkpoint=lambda s: completed.append(s["status"]))
    assert not client.puts


@pytest.mark.parametrize("gate", ["phase6_gate_accepted", "production_training_approved"])
def test_missing_approval_prevents_any_source_access(environment, gate):
    client, config, assembly, model, _ = environment
    config["approval"][gate] = False
    with pytest.raises(PermissionError):
        job.build(client, "bucket", config, assembly, model)
    assert not client.puts and not client.gets


def test_frozen_threshold_cannot_change(environment):
    client, config, assembly, model, _ = environment
    model["classification_threshold"] = 0.2
    with pytest.raises(ValueError, match="frozen"):
        job.preflight(client, "bucket", config, assembly, model)
    assert not client.gets


@pytest.mark.parametrize("kind", ["current", "historical_marker"])
def test_existing_or_deleted_destination_stops_before_fit(environment, kind):
    client, config, assembly, model, _ = environment
    key = config["outputs"]["model.pkl"]
    if kind == "current":
        client.add(key, b"preserve", "a"*64)
    else:
        client.markers.append({"Key": key, "VersionId": "deleted-version", "IsLatest": True})
    with pytest.raises(FileExistsError):
        job.build(client, "bucket", config, assembly, model)
    assert not client.puts and not client.gets


def test_source_hash_corruption_stops_without_publication(environment):
    client, config, assembly, model, _ = environment
    client.corrupt_get = True
    with pytest.raises(RuntimeError, match="hash mismatch"):
        job.preflight(client, "bucket", config, assembly, model)
    assert not client.puts


def test_modified_membership_is_rejected_even_with_valid_object_hash(environment):
    client, config, assembly, model, _ = environment
    key = "fixture/"+config["source_names"]["memberships"]
    frame = pd.read_parquet(io.BytesIO(client.objects[key]["body"]))
    frame.loc[0, "role"] = "train"
    body = job.parquet_bytes(frame)
    # Tampering without changing the pinned manifest must fail on its SHA first.
    client.objects[key]["body"] = body
    with pytest.raises(RuntimeError):
        job.preflight(client, "bucket", config, assembly, model)
    assert not client.puts


def test_failed_put_stops_without_retry_and_preserves_ambiguous_object(environment):
    client, config, assembly, model, _ = environment
    client.fail_put = True
    with pytest.raises(ConnectionError, match="ambiguous"):
        job.build(client, "bucket", config, assembly, model)
    assert client.puts == [config["outputs"]["model.pkl"]]
    assert config["outputs"]["model.pkl"] in client.objects
    assert config["manifest_key"] not in client.objects


def test_input_and_output_caps_stop_without_writes(environment):
    client, config, assembly, model, _ = environment
    config["maximum_source_bytes"] = 1
    with pytest.raises(ValueError, match="Source byte cap"):
        job.preflight(client, "bucket", config, assembly, model)
    config["maximum_source_bytes"] = 1001634
    config["maximum_output_bytes"] = 1
    with pytest.raises(ValueError, match="byte cap"):
        job.build(client, "bucket", config, assembly, model)
    assert not client.puts


def test_poor_scores_remain_reported_not_forced_to_pass(environment):
    client, config, assembly, model, _ = environment
    _, metrics, _, _ = job.calculate(client, "bucket", config, assembly, model)
    for section in (metrics["spatial_cv"]["out_of_fold"], metrics["temporal_holdout"]):
        for row in [section["pooled"], *section["transitions"]]:
            row["model"]["single_predicted_class"] = True
            row["model"]["average_precision"] = 0.0
            row["model"]["brier_score"] = 1.0
    report = job.scientific_review(metrics, [])
    assert all(len(r["flags"]) == 3 for r in report["assessments"])
    assert not report["phase8_automatically_authorized"]


def test_prediction_tampering_is_rejected_by_independent_review(environment):
    client, config, assembly, model, _ = environment
    job.build(client, "bucket", config, assembly, model)
    key = config["outputs"]["temporal_holdout_predictions.parquet"]
    client.objects[key]["body"] = b"corrupt"
    with pytest.raises(RuntimeError, match="hash mismatch"):
        job.review_published(client, "bucket", config, assembly, model)
