"""Synthetic tests; project data and compute stay on Modal."""
import copy
import hashlib
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src.datasets import sentinel_evidence_audit as audit
from src.datasets.scientific_design_audit import encode
from src.labels.growth_labels import build_transition_labels
from src.models.logistic_baseline import parquet_bytes
from src.utils.io import load_config
from tests.unit.test_archive_publish import FakeClient


class ResponseClient(FakeClient):
    def get_object(self, **kwargs):
        response = super().get_object(**kwargs)
        item = self.objects[kwargs["Key"]]
        return {**response, "ContentLength": len(item["body"]), "VersionId": item["version"]}


@pytest.fixture
def fixture():
    config = copy.deepcopy(load_config("sentinel_evidence_audit"))
    label_config = copy.deepcopy(load_config("label"))
    trajectories = {"reversal": [.1,.5,.1,.5], "stable": [.2,.2,.2,.2],
                    "growth": [.1,.25,.4,.55], "missing": [None]*4}
    rows = []
    for grid_id, fractions in trajectories.items():
        for year, fraction in zip(config["epochs"], fractions):
            present = fraction is not None
            rows.append({"grid_id": grid_id, "epoch": year, "evidence_available": present,
                         "aoi_pixel_count": 10000 if present else 0,
                         "modal_built_pixel_count": round(fraction*10000) if present else 0,
                         "modal_built_fraction": fraction,
                         "mean_built_probability": fraction if present else np.nan,
                         "spatial_stddev_built_probability": .1 if present else np.nan,
                         "mean_temporal_stddev": .05 if present else np.nan,
                         "mean_valid_observation_count": 10.5 if present else np.nan,
                         "minimum_valid_observation_count": 5 if present else 0})
    evidence = pd.DataFrame(rows)
    config.update(expected_cells=4, expected_evidence_rows=16, expected_transition_rows=12)
    label_config["part5_2"].update(expected_cells=4, expected_rows=12)
    policy = {**label_config["part5_2"], "already_built_exclusion_pct": label_config["already_built_exclusion_pct"]}
    eligibility = evidence[["grid_id", "epoch"]].assign(model_eligible_cell=True)
    water = evidence[["grid_id", "epoch"]].assign(water_evidence_available=True,
        water_valid_pixel_count=10000, water_pixel_count=0, water_fraction=0.0)
    labels = build_transition_labels(evidence, eligibility, water, policy)
    client = ResponseClient()
    def add(key, body):
        sha = hashlib.sha256(body).hexdigest()
        return {"key": key, "bytes": len(body), "sha256": sha,
                "version_id": client.add(key, body, sha)}
    sources = {"evidence": add("fixture/evidence.parquet", parquet_bytes(evidence)),
               "labels": add("fixture/labels.parquet", parquet_bytes(labels))}
    for manifest, role in (("evidence_manifest", "evidence"), ("label_manifest", "labels")):
        sources[manifest] = add(f"fixture/{manifest}.json", encode({"outputs": [sources[role]]}))
    config["sources"] = sources
    config["maximum_source_bytes"] = sum(s["bytes"] for s in sources.values())
    return config, label_config, evidence, labels, client


def test_full_run_bounded_and_read_only(fixture, monkeypatch):
    config, lc, evidence, labels, client = fixture
    before = copy.deepcopy(client.objects)
    def no_fit(*args, **kwargs):
        raise AssertionError("No fitting allowed")
    monkeypatch.setattr("sklearn.linear_model.LogisticRegression.fit", no_fit)
    result = audit.run(client, "bucket", config, lc)
    assert result["source_bytes_read"] == config["maximum_source_bytes"]
    assert len(client.gets) == len(set(client.gets)) == 4
    assert result["b2_writes"] == result["model_fits"] == result["raster_payloads_read"] == 0
    assert client.objects == before and not client.puts
    assert all(s.closed for s in client.streams)
    assert len(encode(result)) < config["maximum_receipt_bytes"]
    assert result["diagnostics"]["reversals"][0]["groups"]["rise_drop"]["cells"] == 1
    assert result["diagnostics"]["reversals"][1]["groups"]["drop_rebound"]["cells"] == 1
    assert not result["independent_ground_truth_validated"]


@pytest.mark.parametrize("case", ["duplicate", "missing_year", "null_boolean", "fraction", "count", "support", "unsupported", "nonfinite"])
def test_invalid_evidence_rejected(fixture, case):
    config, lc, evidence, labels, _ = fixture
    if case == "duplicate": evidence.iloc[1] = evidence.iloc[0]
    if case == "missing_year": evidence.loc[evidence.epoch.eq(2024), "epoch"] = 2023
    if case == "null_boolean": evidence["evidence_available"] = evidence.evidence_available.astype(object); evidence.loc[0,"evidence_available"] = None
    if case == "fraction": evidence.loc[0,"modal_built_fraction"] = .8
    if case == "count": evidence.loc[0,"modal_built_pixel_count"] = 1.5
    if case == "support": evidence.loc[0,"minimum_valid_observation_count"] = 20
    if case == "unsupported": evidence.loc[evidence.grid_id.eq("missing"),"mean_built_probability"] = 0
    if case == "nonfinite": evidence.loc[0,"mean_built_probability"] = np.inf
    with pytest.raises(ValueError): audit.validate_frames(evidence, labels, config, lc)


@pytest.mark.parametrize("case", ["endpoint", "exclusion", "threshold", "cellset"])
def test_invalid_label_binding_rejected(fixture, case):
    config, lc, evidence, labels, _ = fixture
    if case == "endpoint":
        evidence.loc[0,"modal_built_fraction"] = .12
        evidence.loc[0,"modal_built_pixel_count"] = 1200
    if case == "exclusion": labels.loc[0,"excluded_analysis_ineligible"] = True
    if case == "threshold": labels["candidate_threshold_fraction"] = .05
    if case == "cellset": labels.loc[0,"grid_id"] = "unknown"
    with pytest.raises((ValueError, RuntimeError)): audit.validate_frames(evidence, labels, config, lc)


def test_empty_groups_zero_changes_and_order_invariance(fixture):
    config, lc, evidence, labels, _ = fixture
    a = audit.analyse(evidence, labels, config, lc)
    b = audit.analyse(evidence.sample(frac=1, random_state=3), labels.sample(frac=1, random_state=4), config, lc)
    assert a == b
    assert a["epochs"]["2020"]["unsupported_cells"] == 1
    pair = a["transitions"][0]["groups"]
    assert pair["large_decline"]["rows"] == 0
    assert pair["large_decline"]["changes"]["metrics"]["mean_built_probability"]["mean"] is None
    assert pair["eligible"]["sign_counts"]["modal_0_probability_0"] == 1
    assert pair["eligible"]["associations"]["mean_valid_observation_count"]["spearman"] is None


@pytest.mark.parametrize("operation", ["PutObject", "DeleteObject", "CopyObject", "ListObjectsV2"])
def test_guard_refuses_other_operations(fixture, operation):
    config, *_ = fixture
    with pytest.raises(PermissionError):
        audit.make_api_guard("bucket", config)(SimpleNamespace(name=operation), {"Bucket":"bucket"})


def test_guard_refuses_other_keys_buckets_and_rereads(fixture):
    config, *_ = fixture
    guard = audit.make_api_guard("bucket", config)
    model = SimpleNamespace(name="GetObject")
    params = {"Bucket":"bucket", "Key":config["sources"]["evidence"]["key"], "VersionId":"v1"}
    for bad in ({**params,"Bucket":"other"}, {**params,"Key":"other"}, {**params,"VersionId":None}):
        with pytest.raises(PermissionError): guard(model,bad)
    guard(model,params)
    with pytest.raises(PermissionError): guard(model,params)


@pytest.mark.parametrize("case", ["hash", "head", "version", "history", "manifest", "budget", "approval", "receipt"])
def test_io_and_authority_fail_closed(fixture, case):
    config, lc, _, _, client = fixture
    if case == "hash": client.corrupt_get = True
    if case == "head": client.bad_head = True
    if case == "version": config["sources"]["evidence_manifest"]["version_id"] = "changed"
    if case == "history": client.history.append(dict(client.history[0]))
    if case == "manifest": config["sources"]["evidence"]["sha256"] = "0"*64
    if case == "budget": config["maximum_source_bytes"] -= 1
    if case == "approval": config["execution_approved"] = False
    if case == "receipt": config["maximum_receipt_bytes"] = 1
    with pytest.raises((ValueError, PermissionError)): audit.run(client,"bucket",config,lc)
    assert not client.puts
