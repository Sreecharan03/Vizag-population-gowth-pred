"""Bounded descriptive audit of stored cell evidence; no fitting or publication."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.labels.growth_labels import manifest_output_identity, validate_transition_labels
from src.storage.archive_publish import exact_versions

METRICS = (
    "modal_built_fraction", "mean_built_probability", "spatial_stddev_built_probability",
    "mean_temporal_stddev", "mean_valid_observation_count",
    "minimum_valid_observation_count", "aoi_pixel_count",
)
FLOAT_METRICS = METRICS[:5]
COUNTS = ("aoi_pixel_count", "modal_built_pixel_count", "minimum_valid_observation_count")
ROLES = {"evidence_manifest", "evidence", "label_manifest", "labels"}


def validate_policy(config):
    if (config.get("execution_approved") is not True
            or config.get("b2_writes_authorized") is not False
            or config.get("model_fits_authorized") is not False):
        raise PermissionError("Approved read-only, zero-fit scope required")
    sources = config["sources"]
    if (set(sources) != ROLES or len({s["key"] for s in sources.values()}) != 4
            or sum(s["bytes"] for s in sources.values()) != config["maximum_source_bytes"]):
        raise ValueError("Audit requires exact four-source byte budget")


def make_api_guard(bucket, config):
    allowed = {s["key"] for s in config["sources"].values()}
    gets = set()

    def guard(model, params, **kwargs):
        name = model.name
        if name not in {"ListObjectVersions", "HeadObject", "GetObject"}:
            raise PermissionError("Audit refused API operation")
        key = params.get("Prefix") if name == "ListObjectVersions" else params.get("Key")
        if params.get("Bucket") != bucket or key not in allowed:
            raise PermissionError("Audit refused bucket/key outside scope")
        if name in {"HeadObject", "GetObject"} and not params.get("VersionId"):
            raise PermissionError("Audit requires explicit version")
        if name == "GetObject":
            if key in gets or "Range" in params:
                raise PermissionError("Audit refused payload reread/range")
            gets.add(key)
    return guard


def read_once(client, bucket, spec):
    versions = exact_versions(client, bucket, spec["key"])
    if (len(versions) != 1 or not versions[0].get("IsLatest")
            or versions[0].get("Size") != spec["bytes"]):
        raise ValueError("Source version history/size changed")
    version = versions[0]["VersionId"]
    if spec.get("version_id", version) != version:
        raise ValueError("Pinned version changed")
    head = client.head_object(Bucket=bucket, Key=spec["key"], VersionId=version)
    if head.get("VersionId") != version or head["ContentLength"] != spec["bytes"]:
        raise ValueError("Source header mismatch")
    response = client.get_object(Bucket=bucket, Key=spec["key"], VersionId=version)
    try:
        if response.get("ContentLength") != spec["bytes"] or response.get("VersionId") != version:
            raise ValueError("Source response identity mismatch")
        body = response["Body"].read(spec["bytes"])
    finally:
        response["Body"].close()
    if len(body) != spec["bytes"] or hashlib.sha256(body).hexdigest() != spec["sha256"]:
        raise ValueError("Source payload hash/length mismatch")
    return body, {**spec, "version_id": version}


def require_bool(frame, columns):
    for name in columns:
        if frame[name].isna().any() or not pd.api.types.is_bool_dtype(frame[name]):
            raise ValueError(f"Invalid boolean evidence: {name}")


def validate_frames(evidence, labels, config, label_config):
    required = {"grid_id", "epoch", "evidence_available", *METRICS, *COUNTS}
    if not required.issubset(evidence):
        raise ValueError("Evidence schema missing required columns")
    if (len(evidence) != config["expected_evidence_rows"]
            or evidence[["grid_id", "epoch"]].isna().any().any()
            or evidence[["grid_id", "epoch"]].duplicated().any()
            or set(evidence.epoch) != set(config["epochs"])):
        raise ValueError("Evidence row/key/epoch contract mismatch")
    ids = set(evidence.grid_id)
    if len(ids) != config["expected_cells"]:
        raise ValueError("Evidence cell count mismatch")
    if any(set(group.grid_id) != ids for _, group in evidence.groupby("epoch")):
        raise ValueError("Evidence epoch cell-set mismatch")
    require_bool(evidence, ["evidence_available"])
    supported = evidence.evidence_available
    for name in COUNTS:
        values = evidence[name].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any() or (values != np.floor(values)).any():
            raise ValueError("Evidence count must be finite nonnegative integer")
    if (not supported.eq(evidence.aoi_pixel_count.gt(0)).all()
            or evidence.modal_built_pixel_count.gt(evidence.aoi_pixel_count).any()
            or evidence.loc[~supported, list(COUNTS)].ne(0).any().any()):
        raise ValueError("Evidence support/count consistency failed")
    if not evidence.loc[~supported, list(FLOAT_METRICS)].isna().all().all():
        raise ValueError("Unsupported evidence must retain null metrics")
    valid = evidence.loc[supported]
    if not np.isfinite(valid[list(FLOAT_METRICS)].to_numpy(dtype=float)).all():
        raise ValueError("Supported evidence contains nonfinite metrics")
    if any(not valid[name].between(0, 1).all() for name in FLOAT_METRICS[:4]):
        raise ValueError("Probability/fraction/variation outside range")
    if (not valid.minimum_valid_observation_count.ge(1).all()
            or valid.minimum_valid_observation_count.gt(valid.mean_valid_observation_count).any()
            or valid.mean_valid_observation_count.gt(config["maximum_observations"]).any()):
        raise ValueError("Observation support outside contract")
    tolerance = {"atol": config["absolute_fraction_tolerance"],
                 "rtol": config["relative_fraction_tolerance"], "equal_nan": True}
    if not np.allclose(valid.modal_built_fraction,
                       valid.modal_built_pixel_count / valid.aoi_pixel_count, **tolerance):
        raise ValueError("Modal fraction differs from counts")
    policy = {**label_config["part5_2"],
              "already_built_exclusion_pct": label_config["already_built_exclusion_pct"]}
    # Validate flags before the helper performs inversion or boolean indexing.
    # Null/object-typed flags must fail here, not inside Pandas arithmetic.
    bools = ["built_evidence_t1", "built_evidence_t2", "water_evidence_t1",
             "model_eligible_cell", "label_eligible", "negative_delta_flag",
             "excluded_missing_evidence", "excluded_analysis_ineligible",
             "excluded_already_built", "excluded_majority_water"]
    require_bool(labels, bools)
    validate_transition_labels(labels, policy)
    if (len(labels) != config["expected_transition_rows"]
            or labels[["grid_id", "start_epoch", "end_epoch"]].isna().any().any()
            or set(map(tuple, labels[["start_epoch", "end_epoch"]].drop_duplicates().to_numpy()))
            != set(map(tuple, config["transitions"]))):
        raise ValueError("Transition contract mismatch")
    threshold = label_config["primary_threshold_pct"] / 100
    if not labels.candidate_threshold_fraction.eq(threshold).all():
        raise ValueError("Frozen threshold mismatch")
    expected_flags = {
        "excluded_missing_evidence": ~(labels.built_evidence_t1 & labels.built_evidence_t2 & labels.water_evidence_t1),
        "excluded_analysis_ineligible": ~labels.model_eligible_cell,
        "excluded_already_built": labels.built_fraction_t1.ge(label_config["already_built_exclusion_pct"] / 100),
        "excluded_majority_water": labels.water_fraction_t1.ge(policy["water_fraction_exclusion_threshold"]),
    }
    if any(not labels[name].equals(flag) for name, flag in expected_flags.items()):
        raise ValueError("Exclusion flags inconsistent")
    if not labels.label_eligible.equals(~labels[list(expected_flags)].any(axis=1)):
        raise ValueError("Eligibility inconsistent with exclusions")
    if not labels.negative_delta_flag.equals(labels.delta_built_fraction.lt(0)):
        raise ValueError("Negative-change flags inconsistent")
    indexed = evidence.set_index(["grid_id", "epoch"])
    for (start, end), group in labels.groupby(["start_epoch", "end_epoch"]):
        if set(group.grid_id) != ids:
            raise ValueError("Transition cell-set mismatch")
        for suffix, epoch in (("t1", start), ("t2", end)):
            selected = indexed.loc[pd.MultiIndex.from_arrays([group.grid_id, [epoch]*len(group)])]
            if (not np.allclose(group[f"built_fraction_{suffix}"], selected.modal_built_fraction, **tolerance)
                    or not np.array_equal(group[f"built_evidence_{suffix}"], selected.evidence_available)):
                raise ValueError("Published endpoint evidence mismatch")


def summarise(frame, config):
    from src.datasets.scientific_design_audit import describe
    return {"rows": len(frame), "metrics": {name: describe(frame[name], config) for name in METRICS}}


def association(a, b):
    finite = np.isfinite(a) & np.isfinite(b)
    a, b = a[finite], b[finite]
    return {"paired_rows": len(a), "spearman": float(a.corr(b, method="spearman"))
            if len(a) >= 3 and a.nunique() > 1 and b.nunique() > 1 else None}


def paired_summary(start, end, config):
    delta = end[list(METRICS)] - start[list(METRICS)]
    modal, prob = delta.modal_built_fraction, delta.mean_built_probability
    finite = modal.notna() & prob.notna()
    signs = {f"modal_{a}_probability_{b}": int(((np.sign(modal) == a) & (np.sign(prob) == b) & finite).sum())
             for a in (-1, 0, 1) for b in (-1, 0, 1)}
    return {"rows": len(start), "start": summarise(start, config), "end": summarise(end, config),
            "changes": summarise(delta, config), "sign_counts": signs,
            "associations": {name: association(modal, delta[name]) for name in
                ("mean_built_probability", "mean_temporal_stddev", "mean_valid_observation_count")}}


def analyse(evidence, labels, config, label_config):
    validate_frames(evidence, labels, config, label_config)
    epochs = {int(y): g.set_index("grid_id").sort_index() for y, g in evidence.groupby("epoch")}
    eligible_sets = [set(g.loc[g.label_eligible, "grid_id"]) for _, g in labels.groupby(["start_epoch", "end_epoch"])]
    common = set.intersection(*eligible_sets)
    transitions = []
    threshold = label_config["primary_threshold_pct"] / 100
    for (a, b), group in labels.groupby(["start_epoch", "end_epoch"], sort=True):
        group = group.set_index("grid_id").sort_index()
        supported = group.built_evidence_t1 & group.built_evidence_t2
        eligible = group.label_eligible
        growth = eligible & group.growth_label_candidate.eq(1).fillna(False)
        decline = eligible & group.delta_built_fraction.le(-config["reversal_magnitude"])
        near = eligible & (group.delta_built_fraction-threshold).abs().le(config["near_threshold_distance"])
        masks = {"all_supported": supported, "eligible": eligible,
                 "mapped_growth": growth, "large_decline": decline, "near_threshold": near,
                 "remaining_eligible": eligible & ~(growth | decline | near),
                 "common_eligible": pd.Series(group.index.isin(common), index=group.index)}
        groups = {}
        for name, mask in masks.items():
            ids = group.index[mask]
            groups[name] = paired_summary(epochs[a].loc[ids], epochs[b].loc[ids], config)
        transitions.append({"start_epoch": int(a), "end_epoch": int(b),
                            "groups_overlap": True, "groups": groups})
    reversals = []
    years = config["epochs"]
    for a, b, c in zip(years, years[1:], years[2:]):
        supported = epochs[a].evidence_available & epochs[b].evidence_available & epochs[c].evidence_available
        d1 = epochs[b].modal_built_fraction-epochs[a].modal_built_fraction
        d2 = epochs[c].modal_built_fraction-epochs[b].modal_built_fraction
        mag = config["reversal_magnitude"]
        rise_drop, drop_rebound = supported & d1.ge(mag) & d2.le(-mag), supported & d1.le(-mag) & d2.ge(mag)
        groups = {}
        for name, mask in {"rise_drop": rise_drop, "drop_rebound": drop_rebound,
                           "other_supported": supported & ~(rise_drop | drop_rebound)}.items():
            ids = mask.index[mask]
            groups[name] = {"cells": len(ids), "epochs": {str(y): summarise(epochs[y].loc[ids], config) for y in (a,b,c)},
                            "first_leg": paired_summary(epochs[a].loc[ids], epochs[b].loc[ids], config),
                            "second_leg": paired_summary(epochs[b].loc[ids], epochs[c].loc[ids], config)}
        sample_ids = sorted(rise_drop.index[rise_drop | drop_rebound])[:config["maximum_examples_per_three_epoch_window"]]
        examples = [{"grid_id": str(i), "type": "rise_drop" if rise_drop.loc[i] else "drop_rebound",
                     "endpoints": {str(y): {name: float(epochs[y].loc[i, name]) for name in METRICS} for y in (a,b,c)}} for i in sample_ids]
        reversals.append({"years": [a,b,c], "groups": groups, "diagnostic_examples": examples})
    if sum(len(r["diagnostic_examples"]) for r in reversals) > config["maximum_examples_total"]:
        raise ValueError("Diagnostic example cap exceeded")
    return {"epochs": {str(y): {"unsupported_cells": int((~g.evidence_available).sum()),
             "supported": summarise(g.loc[g.evidence_available], config)} for y,g in epochs.items()},
            "transitions": transitions, "reversals": reversals, "common_eligible_cells": len(common)}


def run(client, bucket, config, label_config):
    from src.datasets.scientific_design_audit import encode
    validate_policy(config)
    frames, identities = {}, {}
    for manifest_role, table_role in (("evidence_manifest", "evidence"), ("label_manifest", "labels")):
        raw, identities[manifest_role] = read_once(client, bucket, config["sources"][manifest_role])
        manifest = json.loads(raw)
        spec = dict(config["sources"][table_role])
        recorded = manifest_output_identity(manifest, spec["key"])
        if any(recorded[k] != spec[k] for k in ("bytes", "sha256")):
            raise ValueError("Manifest/table binding mismatch")
        if recorded.get("version_id"):
            if spec.get("version_id", recorded["version_id"]) != recorded["version_id"]:
                raise ValueError("Manifest/table version mismatch")
            spec["version_id"] = recorded["version_id"]
        raw, identities[table_role] = read_once(client, bucket, spec)
        frames[table_role] = pd.read_parquet(io.BytesIO(raw))
    report = {"status": "cell_evidence_audit_complete_scientific_review_open",
              "contract_version": config["contract_version"], "b2_writes": 0, "model_fits": 0,
              "raster_payloads_read": 0, "sources": identities,
              "source_bytes_read": sum(s["bytes"] for s in identities.values()),
              "diagnostics": analyse(frames["evidence"], frames["labels"], config, label_config),
              "independent_ground_truth_validated": False, "labels_modified": False,
              "interpretation": {
                  "mean_built_probability": "Spatial mean of temporal median built probabilities; not cell-label confidence",
                  "temporal_stddev": "Temporal variation, not calibrated classification error",
                  "associations": "Descriptive; do not establish cause or label correctness",
                  "example_sampling": "Grid-ID-sorted diagnostics; not a probability sample",
                  "training_authorized_by_result": False},
              "configuration": config,
              "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if len(encode(report)) > config["maximum_receipt_bytes"]:
        raise ValueError("Receipt exceeds approved size cap")
    return report
