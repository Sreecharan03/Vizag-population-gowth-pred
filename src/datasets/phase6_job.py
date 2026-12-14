"""Modal-only Phase 6 orchestration with bounded, version-pinned B2 IO."""
from __future__ import annotations

import hashlib
import io
import json

from src.labels.growth_labels import manifest_output_identity
from src.storage.archive_publish import exact_versions


def read_verified(client, bucket, spec):
    versions = exact_versions(client, bucket, spec["key"])
    if len(versions) != 1 or not versions[0].get("IsLatest") or "Size" not in versions[0]:
        raise RuntimeError(f"Source is not unique/current: {spec['key']}")
    version = versions[0]["VersionId"]
    if spec.get("version_id", version) != version:
        raise RuntimeError(f"Pinned version changed: {spec['key']}")
    response = client.get_object(Bucket=bucket, Key=spec["key"], VersionId=version)
    try:
        body = response["Body"].read(int(spec["bytes"]) + 1)
    finally:
        response["Body"].close()
    digest = hashlib.sha256(body).hexdigest()
    if (len(body) != spec["bytes"] or digest != spec["sha256"]
            or int(versions[0]["Size"]) != len(body)):
        raise RuntimeError(f"Source bytes/hash mismatch: {spec['key']}")
    return body, {**spec, "version_id": version}


def load_inputs(client, bucket, config):
    import pandas as pd
    if sum(s["bytes"] for s in config["sources"].values()) > config["maximum_source_bytes"]:
        raise RuntimeError("Phase 6 input cap exceeded")
    payloads, identities = {}, {}
    for name, spec in config["sources"].items():
        payloads[name], identities[name] = read_verified(client, bucket, spec)
    for role in ("feature", "label"):
        manifest = json.loads(payloads[role + "_manifest"])
        table = identities["features" if role == "feature" else "labels"]
        record = manifest_output_identity(manifest, table["key"])
        if any(record[field] != table[field] for field in ("bytes", "sha256")):
            raise RuntimeError(f"{role} manifest does not pin its table")
    osm = json.loads(payloads["osm_manifest"])
    records = osm.get("outputs", [])
    if isinstance(records, dict):
        records = list(records.values())
    for epoch in (2018, 2020, 2022, 2024):
        selected = [r for r in records if r.get("year") == epoch]
        if (len(selected) != 2 or {r.get("feature_class") for r in selected} != {"roads", "amenities"}
                or any(r.get("timestamp") != f"{epoch}-12-31T23:59:59Z" for r in selected)):
            raise RuntimeError(f"Historical OSM epoch provenance mismatch: {epoch}")
    grid = json.loads(payloads["grid"])
    cells = pd.DataFrame([{"grid_id": r["properties"]["grid_id"],
                           "easting_bin": r["properties"]["easting_bin"],
                           "northing_bin": r["properties"]["northing_bin"]}
                          for r in grid["features"]])
    features = pd.read_parquet(io.BytesIO(payloads["features"]))
    labels = pd.read_parquet(io.BytesIO(payloads["labels"]))
    if (len(features) != config["expected_feature_rows"]
            or len(labels) != config["expected_label_rows"]
            or len(cells) != config["expected_cells"]):
        raise RuntimeError("Phase 6 input row contract mismatch")
    return features, labels, cells, identities


def preflight(client, bucket, config):
    features, labels, cells, identities = load_inputs(client, bucket, config)
    return {"status": "phase6_read_only_preflight_passed", "b2_writes": 0,
            "input_bytes": sum(s["bytes"] for s in identities.values()),
            "feature_columns": list(features.columns),
            "label_columns": list(labels.columns),
            "feature_nulls": {k: int(v) for k, v in features.isna().sum().items() if v},
            "grid_columns": list(cells.columns), "sources": identities,
            "limitations": config["limitations"]}


def _json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _parquet(frame):
    out = io.BytesIO()
    frame.to_parquet(out, index=False, compression="zstd")
    return out.getvalue()


def output_keys(config):
    keys = {f"{name}/{split}.parquet": config["output_prefix"] + f"{name}/{split}.parquet"
            for name in config["experiments"] for split in ("training", "temporal_holdout")}
    for name in ("spatial_cells.parquet", "cv_memberships.parquet", "cohort_audit.parquet"):
        keys[name] = config["output_prefix"] + name
    for name in ("leakage_report.json", "temporal_split_report.json", "spatial_cv_report.json",
                 "experiment_report.json", "split_summary.csv", "spatial_folds.png"):
        keys[name] = config["report_prefix"] + name
    return keys


def compute_payloads(client, bucket, config):
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.datasets.assembly import prepare_rows, assemble_experiments
    from src.splitting.spatial_block_cv import select_spatial_plan
    from src.storage.guard import check_budget

    check_budget(config["maximum_source_bytes"] + config["maximum_output_bytes"])
    features, labels, cells, identities = load_inputs(client, bucket, config)
    joined, cohort = prepare_rows(features, labels, config)
    datasets, experiments, leakage = assemble_experiments(joined, config)
    # Split selection is frozen on E1 training rows, never holdout labels.
    baseline = datasets["E1_satellite_only"]
    training = baseline.loc[baseline.split.eq("training")]
    assigned, memberships, spatial = select_spatial_plan(training, cells, config["spatial"])
    if not set(joined.grid_id).issubset(set(assigned.grid_id)):
        raise RuntimeError("Spatial grid does not cover every retained row")
    payloads, summaries = {}, []
    for name, table in datasets.items():
        table = table.merge(assigned[["grid_id", "spatial_block", "spatial_fold"]],
                            on="grid_id", validate="many_to_one")
        predictors = experiments[name]["predictors"]
        allowed = {"row_id", "grid_id", "start_epoch", "end_epoch", "feature_epoch", "split",
                   "growth_label", "spatial_block", "spatial_fold", *predictors}
        if set(table.columns) != allowed:
            raise RuntimeError("Model table contains an undeclared column")
        if not set(table.loc[table.split.eq("training"), "row_id"]).issubset(set(training.row_id)):
            raise RuntimeError("Experiment introduced rows outside the baseline CV plan")
        for split in ("training", "temporal_holdout"):
            part = table.loc[table.split.eq(split)].reset_index(drop=True)
            payloads[f"{name}/{split}.parquet"] = _parquet(part)
        for row in experiments[name]["transitions"]:
            summaries.append({"experiment": name, **row})
    reports = {
        "leakage_report.json": {"status": "passed", "violations": 0,
            "experiments": leakage, "limitations": config["limitations"],
            "future_target_columns_allowed_as_predictors": False,
            "historical_publication_availability_proven": False},
        "temporal_split_report.json": {name: {k: value for k, value in report.items()
            if k in {"transitions", "warnings", "overlapping_transition_keys", "same_cell_across_time_is_intentional"}}
            for name, report in experiments.items()},
        "spatial_cv_report.json": spatial,
        "experiment_report.json": {"experiments": experiments,
            "metadata_not_predictors": ["row_id", "grid_id", "start_epoch", "end_epoch", "feature_epoch",
                                         "split", "growth_label", "spatial_block", "spatial_fold"],
            "excluded_source_columns": sorted(set(features.columns) - {
                c for cols in config["feature_groups"].values() for c in cols}),
            "preprocessing_fitted": False, "resampling_applied": False,
            "imputation_applied": False, "limitations": config["limitations"]}}
    for name, value in reports.items():
        payloads[name] = _json_bytes(value)
    payloads["spatial_cells.parquet"] = _parquet(assigned)
    payloads["cv_memberships.parquet"] = _parquet(memberships)
    payloads["cohort_audit.parquet"] = _parquet(cohort)
    payloads["split_summary.csv"] = pd.DataFrame(summaries).to_csv(index=False).encode()
    fig, ax = plt.subplots(figsize=(8, 8), constrained_layout=True)
    scatter = ax.scatter(assigned.x_m, assigned.y_m, c=assigned.spatial_fold,
                         marker="s", s=8, cmap="tab10", vmin=0, vmax=9, linewidths=0)
    ax.set_aspect("equal")
    ax.set_xlabel("Easting (m, EPSG:32644)")
    ax.set_ylabel("Northing (m, EPSG:32644)")
    ax.set_title(f"Phase 6: five contiguous folds; {spatial['block_size_m']} m blocks")
    fig.colorbar(scatter, ax=ax, ticks=range(config["spatial"]["folds"]), label="Validation fold")
    image = io.BytesIO()
    fig.savefig(image, format="png", dpi=150)
    plt.close(fig)
    payloads["spatial_folds.png"] = image.getvalue()
    if (set(payloads) != set(output_keys(config)) or not all(payloads.values())
            or sum(map(len, payloads.values())) + 2*1024*1024 > config["maximum_output_bytes"]):
        raise RuntimeError("Output inventory or byte cap gate failed")
    summary = {"status": "phase6_calculation_validated_gate_pending", "contract_version": config["contract_version"],
               "cohort_rows": len(cohort), "label_eligible_rows": len(joined),
               "excluded_label_rows": int((~cohort.label_eligible).sum()),
               "experiments": experiments, "leakage_violations": 0,
               "spatial": spatial, "payload_count": len(payloads),
               "payload_bytes": sum(map(len, payloads.values())),
               "phase6_user_gate": "pending", "model_training_started": False,
               "limitations": config["limitations"]}
    return payloads, summary, identities


def build(client, bucket, config, *, publish=False, checkpoint=None):
    from src.storage.archive_publish import _put_and_verify, require_new_keys
    keys = output_keys(config)
    require_new_keys(client, bucket, [*keys.values(), config["manifest_key"]])
    payloads, summary, sources = compute_payloads(client, bucket, config)
    if not publish:
        return {**summary, "b2_writes": 0, "proposed_keys": keys, "sources": sources}
    require_new_keys(client, bucket, [*keys.values(), config["manifest_key"]])
    verified = []
    for name, body in payloads.items():
        if checkpoint:
            checkpoint({"status": "publishing", "attempted_key": keys[name], "outputs": verified})
        identity = _put_and_verify(client, bucket, keys[name], body, config["contract_version"])
        verified.append({"name": name, **identity})
    # Freeze configuration and implementation fingerprints with the exact sources.
    from pathlib import Path
    from src.datasets import assembly
    from src.features import leakage_check
    from src.splitting import spatial_block_cv, temporal_split
    implementation = {module.__name__: hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
                      for module in (assembly, leakage_check, spatial_block_cv, temporal_split)}
    manifest = {"contract_version": config["contract_version"], "sources": sources,
                "outputs": verified, "summary": summary, "configuration": config,
                "implementation_sha256": implementation, "phase6_user_gate": "pending",
                "publication_policy": "create_only_exact_version_readback_manifest_last"}
    manifest_body = _json_bytes(manifest)
    if sum(len(b) for b in payloads.values()) + len(manifest_body) > config["maximum_output_bytes"]:
        raise RuntimeError("Manifest would exceed publication byte cap")
    if checkpoint:
        checkpoint({"status": "publishing_manifest", "attempted_key": config["manifest_key"], "outputs": verified})
    final = _put_and_verify(client, bucket, config["manifest_key"], manifest_body, config["contract_version"])
    return {**summary, "outputs": verified, "manifest": final, "sources": sources,
            "b2_writes": len(verified)+1, "total_bytes": sum(x["bytes"] for x in verified)+final["bytes"]}


def review(client, bucket, config):
    """Reopen every exact version and independently recompute from pinned sources."""
    import pandas as pd
    versions = exact_versions(client, bucket, config["manifest_key"])
    if len(versions) != 1 or not versions[0].get("IsLatest") or "Size" not in versions[0]:
        raise RuntimeError("Phase 6 completion manifest is missing/ambiguous")
    response = client.get_object(Bucket=bucket, Key=config["manifest_key"], VersionId=versions[0]["VersionId"])
    try:
        body = response["Body"].read(2*1024*1024 + 1)
    finally:
        response["Body"].close()
    digest = hashlib.sha256(body).hexdigest()
    if len(body) > 2*1024*1024 or response.get("Metadata", {}).get("sha256") != digest:
        raise RuntimeError("Manifest bytes/hash gate failed")
    manifest = json.loads(body)
    if manifest.get("configuration") != config:
        raise RuntimeError("Published Phase 6 configuration drift")
    keys = output_keys(config)
    recorded = manifest.get("outputs", [])
    if len(recorded) != len(keys) or {i["key"] for i in recorded} != set(keys.values()):
        raise RuntimeError("Published Phase 6 output inventory differs from contract")
    recomputed, summary, identities = compute_payloads(client, bucket, config)
    if manifest.get("sources") != identities or manifest.get("summary") != summary:
        raise RuntimeError("Published Phase 6 sources/summary differ from recomputation")
    for identity in recorded:
        saved, actual = read_verified(client, bucket, identity)
        name = identity["name"]
        expected = recomputed[name]
        if name.endswith(".parquet"):
            pd.testing.assert_frame_equal(pd.read_parquet(io.BytesIO(saved)), pd.read_parquet(io.BytesIO(expected)))
        elif name.endswith(".json"):
            if json.loads(saved) != json.loads(expected):
                raise RuntimeError(f"Recomputed report differs: {name}")
        elif saved != expected:
            raise RuntimeError(f"Recomputed output differs: {name}")
    return {**summary, "status": "phase6_scientific_review_passed_user_gate_pending",
            "verified_outputs": len(recorded), "b2_writes": 0,
            "manifest": {"key": config["manifest_key"], "version_id": versions[0]["VersionId"],
                         "sha256": digest, "bytes": len(body)},
            "split_summary_csv": recomputed["split_summary.csv"].decode(),
            "review_map_b64": __import__("base64").b64encode(recomputed["spatial_folds.png"]).decode()}
