"""Synthetic-only tests for a zero-fit/zero-write descriptive review."""
import copy
import hashlib
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src.datasets import scientific_design_audit as audit
from src.labels.growth_labels import build_transition_labels
from src.models.logistic_baseline import parquet_bytes
from src.splitting.spatial_block_cv import build_memberships
from src.utils.io import load_config
from tests.unit.test_archive_publish import FakeClient


@pytest.fixture
def environment():
    config = copy.deepcopy(load_config("scientific_design_audit"))
    assembly = copy.deepcopy(load_config("dataset_assembly"))
    label_config = copy.deepcopy(load_config("label"))
    cells = pd.DataFrame([{"grid_id": f"g{x}-{y}", "easting_bin": x, "northing_bin": y}
                          for y in range(24) for x in range(6)])
    epochs = [2018, 2020, 2022, 2024]
    n = len(cells)
    assembly.update(expected_cells=n, expected_feature_rows=n*4, expected_label_rows=n*3)
    label_config["part5_2"].update(expected_cells=n, expected_rows=n*3)
    built, feature_rows = [], []
    for r in cells.itertuples():
        for i, year in enumerate(epochs):
            positive = r.easting_bin % 3 == 0
            fraction = 0.1+i*(0.15 if positive else 0.001)
            built.append({"grid_id": r.grid_id, "epoch": year,
                          "evidence_available": True, "modal_built_fraction": fraction})
            row = {"grid_id": r.grid_id, "epoch": year}
            for j, name in enumerate(assembly["feature_groups"]["satellite"]):
                row[name] = float(positive)*0.8-0.4+j*0.01+r.northing_bin*0.001
            row.update(population_total=100.0+r.easting_bin,
                       population_density_per_km2=(100.0+r.easting_bin)*4,
                       road_length_m=float(r.northing_bin+1)*10,
                       road_density_km_per_km2=float(r.northing_bin+1)*10/250,
                       amenity_count=r.easting_bin,
                       nearest_amenity_distance_m=100.0+r.northing_bin,
                       elevation_mean_m=float(r.northing_bin), slope_mean_degrees=float(r.easting_bin))
            feature_rows.append(row)
    built = pd.DataFrame(built)
    eligibility = built[["grid_id", "epoch"]].assign(model_eligible_cell=True)
    water = built[["grid_id", "epoch"]].assign(water_evidence_available=True,
        water_valid_pixel_count=2500, water_pixel_count=0, water_fraction=0.0)
    policy = {**label_config["part5_2"], "already_built_exclusion_pct": label_config["already_built_exclusion_pct"]}
    labels = build_transition_labels(built, eligibility, water, policy)
    features = pd.DataFrame(feature_rows)
    training = labels.loc[labels.split.eq("training"),
        ["grid_id", "start_epoch", "end_epoch", "split", "growth_label_candidate"]].copy()
    training["row_id"] = training.grid_id+":"+training.start_epoch.astype(str)
    training = training.rename(columns={"growth_label_candidate": "growth_label"})
    training = training.merge(features[["grid_id", "epoch", *assembly["feature_groups"]["satellite"]]],
        left_on=["grid_id", "start_epoch"], right_on=["grid_id", "epoch"], validate="many_to_one").rename(columns={"epoch": "feature_epoch"})
    assigned, memberships, stats = build_memberships(training, cells, assembly["spatial"], 2000)
    training = training.merge(assigned[["grid_id", "spatial_fold", "spatial_block"]], on="grid_id", validate="many_to_one")
    client = FakeClient()
    def add(key, body, **extra):
        digest = hashlib.sha256(body).hexdigest()
        return {"key": key, "bytes": len(body), "sha256": digest,
                "version_id": client.add(key, body, digest), **extra}
    specs = {"features": add("fixture/features.parquet", parquet_bytes(features)),
             "labels": add("fixture/labels.parquet", parquet_bytes(labels))}
    for name in ("features", "labels"):
        manifest_name = "feature_manifest" if name == "features" else "label_manifest"
        specs[manifest_name] = add(f"fixture/{manifest_name}.json", audit.encode({"outputs": [specs[name]]}))
    osm = {"outputs": [{"year": y, "timestamp": f"{y}-12-31T23:59:59Z", "feature_class": role}
                       for y in epochs for role in ("roads", "amenities")]}
    specs["osm_manifest"] = add("fixture/osm_manifest.json", audit.encode(osm))
    assembly["sources"].update(specs)
    outputs = [add("fixture/"+config["phase6_outputs"][role], parquet_bytes(frame), name=config["phase6_outputs"][role])
               for role, frame in (("training", training), ("memberships", memberships), ("cells", assigned))]
    phase6 = {"configuration": assembly, "outputs": outputs,
              "summary": {"spatial": {"block_size_m": 2000, "folds": stats}}}
    config["phase6_manifest"] = add("fixture/phase6.json", audit.encode(phase6))
    original_baseline = [add(f"baseline/{name}", b"preserved evidence", name=name) for name in
        ("model.pkl", "training_metadata.json", "E1_metrics.json", "oof.parquet", "holdout.parquet", "review.json")]
    baseline = {"outputs": original_baseline, "sources": {"phase6_manifest": config["phase6_manifest"]}}
    config["baseline_manifest"] = add("fixture/baseline.json", audit.encode(baseline))
    return client, config, assembly, label_config, labels, features, training, osm


def test_full_audit_never_fits_writes_or_downloads_baseline_payload(environment, monkeypatch):
    client, config, assembly, label_config, *_ = environment
    before = copy.deepcopy(client.objects)
    def forbidden(*args, **kwargs):
        raise AssertionError("Audit must not fit a model")
    monkeypatch.setattr("sklearn.linear_model.LogisticRegression.fit", forbidden)
    result = audit.run(client, "bucket", config, assembly, label_config)
    assert result["model_fits"] == result["b2_writes"] == 0
    assert not result["phase8_batch_started"] and not client.puts
    assert result["baseline_preserved"]["six_output_headers_verified"]
    assert all(not key.startswith("baseline/") for key in client.gets)
    assert client.objects == before
    assert len(result["sources"]) == 10
    assert not result["scientific_gates"]["full_label_audit_complete"]


def test_label_counts_common_cohort_and_no_claim_of_truth(environment):
    _, config, _, label_config, labels, *_ = environment
    result = audit.label_audit(labels, config, label_config)
    assert len(result["transitions"]) == 3 and result["common_eligible_cells"] == 144
    assert all(row["eligible"] == 144 and row["positive_labels"] == 48 for row in result["transitions"])
    assert not result["label_correctness_proven"] and not result["thresholds_changed"]
    assert not result["reference_imagery_examined"]


def test_reversals_are_diagnostics_not_automatic_relabels(environment):
    _, config, _, label_config, labels, *_ = environment
    labels = labels.copy()
    for idx, row in labels.loc[labels.grid_id.eq("g0-0")].iterrows():
        fractions = {2018: .1, 2020: .5, 2022: .1, 2024: .5}
        labels.loc[idx, ["built_fraction_t1", "built_fraction_t2"]] = [fractions[row.start_epoch], fractions[row.end_epoch]]
    labels["delta_built_fraction"] = labels.built_fraction_t2-labels.built_fraction_t1
    labels["negative_delta_flag"] = labels.delta_built_fraction.lt(0)
    labels["growth_label_candidate"] = labels.delta_built_fraction.ge(.1).astype("Int8")
    before = labels.copy(deep=True)
    result = audit.label_audit(labels, config, label_config)
    assert result["large_reversals"][0]["rise_then_drop_cells"] == 1
    assert result["large_reversals"][1]["drop_then_rebound_cells"] == 1
    pd.testing.assert_frame_equal(labels, before)


def test_shared_endpoint_inconsistency_is_rejected(environment):
    _, config, _, label_config, labels, *_ = environment
    labels = labels.copy()
    idx = labels.loc[labels.grid_id.eq("g0-0") & labels.start_epoch.eq(2020)].index[0]
    labels.loc[idx, "built_fraction_t1"] += .01
    labels.loc[idx, "delta_built_fraction"] -= .01
    with pytest.raises(ValueError, match="Shared endpoint"):
        audit.label_audit(labels, config, label_config)


def test_features_check_redundancy_without_target_conditioned_selection(environment):
    _, config, assembly, _, labels, features, training, _ = environment
    result = audit.feature_audit(features, labels, training, config, assembly)
    assert result["road_density_is_exact_rescaling_of_road_length"]
    assert result["high_training_only_spearman_pairs"]
    assert all(row["start_epoch"] in (2018, 2020) for row in result["high_training_only_spearman_pairs"])
    assert not result["outcome_conditioned_feature_selection_performed"]
    assert not result["candidate_feature_changes_authorized"]


def test_training_value_mismatch_is_not_silently_accepted(environment):
    _, config, assembly, _, labels, features, training, _ = environment
    training = training.copy()
    training.loc[0, assembly["feature_groups"]["satellite"][0]] += .01
    with pytest.raises(ValueError, match="Training feature values"):
        audit.feature_audit(features, labels, training, config, assembly)


def test_timestamp_audit_distinguishes_observation_from_publication(environment):
    _, config, assembly, *_, osm = environment
    result = audit.temporal_audit(osm, config, assembly)
    march = [row for row in result["cutoff_scenarios"] if row["scenario"] == "march_end"]
    december = [row for row in result["cutoff_scenarios"] if row["scenario"] == "december_end"]
    assert all(row["osm_days_after_cutoff"] == 275 for row in march)
    assert all(row["satellite_window_end_age_days"] == 275 for row in december)
    assert not result["forecast_cutoff_selected"] and not result["all_sources_historically_available_proven"]
    assert not result["prior_temporal_holdout_is_pristine"]


@pytest.mark.parametrize("operation", ["PutObject", "DeleteObject", "CopyObject", "CreateMultipartUpload"])
def test_read_only_api_guard_rejects_every_mutation(operation):
    with pytest.raises(PermissionError):
        audit.reject_mutating_api(SimpleNamespace(name=operation))


@pytest.mark.parametrize("key,value", [("phase8_batch_authorized", True),
    ("model_fits_authorized", True), ("b2_writes_authorized", True)])
def test_scope_cannot_silently_expand(environment, key, value):
    client, config, assembly, labels, *_ = environment
    config[key] = value
    with pytest.raises(PermissionError):
        audit.run(client, "bucket", config, assembly, labels)
    assert not client.gets and not client.puts


def test_corrupt_pinned_source_stops_audit(environment):
    client, config, assembly, labels, *_ = environment
    client.corrupt_get = True
    with pytest.raises(RuntimeError, match="hash mismatch"):
        audit.run(client, "bucket", config, assembly, labels)
    assert not client.puts


def test_changed_preserved_baseline_header_stops_audit(environment):
    client, config, assembly, labels, *_ = environment
    client.objects["baseline/model.pkl"]["sha256"] = "b"*64
    with pytest.raises(ValueError, match="Baseline output header identity"):
        audit.run(client, "bucket", config, assembly, labels)
    assert not client.puts


def test_missing_descriptive_values_are_explicit_null_not_nan(environment):
    _, config, *_ = environment
    result = audit.describe([np.nan, np.nan], config)
    assert result["missing"] == 2 and result["mean"] is None
    assert all(value is None for value in result["quantiles"].values())
    audit.encode(result)
