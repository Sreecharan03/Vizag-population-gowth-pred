"""Descriptive, read-only scientific review. Never fits or selects a model."""
from __future__ import annotations

from datetime import date
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.datasets.phase6_job import read_verified
from src.labels.growth_labels import manifest_output_identity, validate_transition_labels
from src.models.base_trainer import METADATA, validate_frame
from src.splitting.spatial_block_cv import build_memberships
from src.storage.archive_publish import exact_versions


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def assert_read_only_policy(config):
    if (config["approval"].get("execution_approved") is not True
            or config.get("phase8_batch_authorized") is not False
            or config.get("model_fits_authorized") is not False
            or config.get("b2_writes_authorized") is not False):
        raise PermissionError("Audit requires explicit approval and zero training/write authority")


def reject_mutating_api(model, **kwargs):
    if model.name not in {"ListObjectVersions", "HeadObject", "GetObject"}:
        raise PermissionError(f"Read-only audit refused API: {model.name}")


def describe(values, config):
    values = pd.to_numeric(pd.Series(values), errors="raise").astype(float)
    array = values.to_numpy()
    finite = array[np.isfinite(array)]
    return {"rows": len(array), "missing": int(np.isnan(array).sum()),
            "nonfinite_nonmissing": int((~np.isfinite(array) & ~np.isnan(array)).sum()),
            "mean": float(finite.mean()) if finite.size else None,
            "stddev": float(finite.std()) if finite.size else None,
            "quantiles": {str(q): float(np.quantile(finite, q)) if finite.size else None
                          for q in config["quantiles"]}}


def label_audit(labels, config, label_config):
    policy = {**label_config["part5_2"],
              "already_built_exclusion_pct": label_config["already_built_exclusion_pct"]}
    validate_transition_labels(labels, policy)
    threshold = label_config["primary_threshold_pct"]/100
    if not labels.candidate_threshold_fraction.eq(threshold).all():
        raise ValueError("Published label threshold differs from frozen rule")
    endpoint_parts = []
    for role, epoch in (("t1", "start_epoch"), ("t2", "end_epoch")):
        endpoint_parts.append(labels[["grid_id", epoch, f"built_fraction_{role}"]].rename(
            columns={epoch: "epoch", f"built_fraction_{role}": "built_fraction"}))
    endpoints = pd.concat(endpoint_parts, ignore_index=True)
    for _, group in endpoints.groupby(["grid_id", "epoch"], sort=False):
        if group.built_fraction.nunique(dropna=False) != 1:
            raise ValueError("Shared endpoint differs between adjacent transitions")
    endpoints = endpoints.drop_duplicates(["grid_id", "epoch"])
    finite = endpoints.built_fraction.dropna()
    if not np.isfinite(finite).all() or not finite.between(0, 1).all():
        raise ValueError("Endpoint built fractions outside valid range")
    eligible_sets = [set(g.loc[g.label_eligible, "grid_id"])
                     for _, g in labels.groupby(["start_epoch", "end_epoch"])]
    common = set.intersection(*eligible_sets)
    transitions = []
    for (start, end), group in labels.groupby(["start_epoch", "end_epoch"], sort=True):
        eligible = group.loc[group.label_eligible]
        common_rows = eligible.loc[eligible.grid_id.isin(common)]
        positives = int(eligible.growth_label_candidate.sum())
        transitions.append({"start_epoch": int(start), "end_epoch": int(end),
            "role": str(group.split.iloc[0]), "all_cells": len(group),
            "eligible": len(eligible), "positive_labels": positives,
            "positive_fraction": positives/len(eligible) if len(eligible) else None,
            "negative_delta_all_cells": int(group.delta_built_fraction.lt(0).sum()),
            "negative_delta_eligible": int(eligible.delta_built_fraction.lt(0).sum()),
            "large_negative_delta_eligible": int(eligible.delta_built_fraction.le(-config["reversal_magnitude"]).sum()),
            "delta_eligible": describe(eligible.delta_built_fraction, config),
            "start_fraction_eligible": describe(eligible.built_fraction_t1, config),
            "end_fraction_eligible": describe(eligible.built_fraction_t2, config),
            "near_label_threshold": {str(window): int((eligible.delta_built_fraction-threshold).abs().le(window).sum())
                                     for window in config["threshold_distance_windows"]},
            "exclusions": {name: int(group[name].sum()) for name in group if name.startswith("excluded_")},
            "common_eligible_cells": len(common_rows),
            "common_eligible_positives": int(common_rows.growth_label_candidate.sum()),
            "common_eligible_positive_fraction": float(common_rows.growth_label_candidate.mean()) if len(common_rows) else None})
    wide = endpoints.pivot(index="grid_id", columns="epoch", values="built_fraction")
    reversals = []
    epochs = sorted(wide.columns)
    for a, b, c in zip(epochs, epochs[1:], epochs[2:]):
        before, after = wide[b]-wide[a], wide[c]-wide[b]
        drop_rebound = before.le(-config["reversal_magnitude"]) & after.ge(config["reversal_magnitude"])
        rise_drop = before.ge(config["reversal_magnitude"]) & after.le(-config["reversal_magnitude"])
        examples = []
        candidates = wide.loc[drop_rebound | rise_drop].copy()
        candidates["severity"] = np.minimum(before.abs(), after.abs()).loc[candidates.index]
        for grid_id, row in candidates.sort_values(["severity"], ascending=False).head(config["maximum_diagnostic_examples"]).iterrows():
            examples.append({"grid_id": str(grid_id), "fractions": {str(year): float(row[year]) for year in (a, b, c)},
                             "pattern": "drop_then_rebound" if drop_rebound.loc[grid_id] else "rise_then_drop"})
        reversals.append({"epochs": [int(a), int(b), int(c)], "drop_then_rebound_cells": int(drop_rebound.sum()),
                          "rise_then_drop_cells": int(rise_drop.sum()), "examples": examples,
                          "interpretation": "Diagnostic candidates only; not confirmed label errors or a probability sample."})
    return {"transitions": transitions, "common_eligible_cells": len(common),
            "endpoints_by_epoch_all_supported_cells": {str(epoch): describe(group.built_fraction, config)
                for epoch, group in endpoints.groupby("epoch")}, "large_reversals": reversals,
            "label_correctness_proven": False, "thresholds_changed": False,
            "uncertainty_rasters_examined": False,
            "reference_imagery_examined": False,
            "eligibility_is_all_epoch_research_cohort": True}


def feature_audit(features, labels, training, config, assembly_config):
    predictors = [p for group in assembly_config["feature_groups"].values() for p in group]
    if (len(features) != assembly_config["expected_feature_rows"]
            or features[["grid_id", "epoch"]].duplicated().any()
            or set(features.epoch) != set(y for pair in [*assembly_config["training_pairs"], assembly_config["holdout_pair"]] for y in pair)):
        raise ValueError("Feature row/key/epoch contract differs")
    validate_frame(training, assembly_config["feature_groups"]["satellite"])
    lookup = features.set_index(["grid_id", "epoch"])
    if (features.grid_id.nunique() != assembly_config["expected_cells"]
            or set(features.grid_id) != set(labels.grid_id)
            or any(group.grid_id.nunique() != assembly_config["expected_cells"] for _, group in features.groupby("epoch"))):
        raise ValueError("Feature/label cell coverage differs")
    aligned = lookup.loc[pd.MultiIndex.from_arrays([training.grid_id, training.start_epoch])]
    for column in assembly_config["feature_groups"]["satellite"]:
        if not np.array_equal(training[column].to_numpy(), aligned[column].to_numpy()):
            raise ValueError("Training feature values differ from source assembly")
    expected_labels = labels.loc[labels.split.eq("training") & labels.label_eligible].set_index(
        ["grid_id", "start_epoch", "end_epoch"])
    actual_keys = pd.MultiIndex.from_frame(training[["grid_id", "start_epoch", "end_epoch"]])
    if set(actual_keys) != set(expected_labels.index) or not np.array_equal(
            training.growth_label.to_numpy(), expected_labels.loc[actual_keys, "growth_label_candidate"].to_numpy(dtype=int)):
        raise ValueError("Training target rows differ from original eligible labels")
    # No target-conditioned feature selection, MI, tuning or holdout optimisation.
    profiles = {str(epoch): {name: describe(group[name], config) for name in predictors}
                for epoch, group in features.groupby("epoch", sort=True)}
    correlation_rows = []
    for epoch in sorted(training.start_epoch.unique()):
        ids = training.loc[training.start_epoch.eq(epoch), "grid_id"]
        source = features.loc[features.epoch.eq(epoch) & features.grid_id.isin(ids), predictors]
        correlation = source.corr(method="spearman")
        for i, name in enumerate(predictors):
            for other in predictors[i+1:]:
                value = correlation.loc[name, other]
                if pd.notna(value) and abs(value) >= config["high_absolute_spearman"]:
                    correlation_rows.append({"start_epoch": int(epoch), "first": name, "second": other,
                                             "spearman": float(value), "training_rows_only": True})
    cell_area_km2 = (assembly_config["spatial"]["cell_size_m"]/1000)**2
    road_relation = bool(np.allclose(features.road_density_km_per_km2,
                                     features.road_length_m/1000/cell_area_km2, rtol=1e-10, atol=1e-10))
    other = [name for name in features if name not in {"grid_id", "epoch", *predictors}]
    return {"source_columns": len(features.columns), "approved_predictors": predictors,
            "predictor_groups": assembly_config["feature_groups"], "other_columns_not_automatically_predictors": other,
            "numeric_profiles_by_epoch": profiles, "high_training_only_spearman_pairs": correlation_rows,
            "road_density_is_exact_rescaling_of_road_length": road_relation,
            "rescaling_basis": "full 500 m cell area 0.25 km2; source contract 4.3.1",
            "current_E1_uses_only_five_cell_means": True,
            "current_sets_use_start_built_fraction": False,
            "start_built_fraction_is_available_in_label_endpoints_not_approved_as_predictor": True,
            "candidate_feature_changes_authorized": False,
            "outcome_conditioned_feature_selection_performed": False}


def temporal_audit(osm_manifest, config, assembly_config):
    records = osm_manifest["outputs"]
    if isinstance(records, dict):
        records = list(records.values())
    years = sorted(set(y for pair in [*assembly_config["training_pairs"], assembly_config["holdout_pair"]] for y in pair))
    observations = []
    for year in years:
        dated = [row for row in records if row.get("year") == year]
        if len(dated) != 2 or {r.get("feature_class") for r in dated} != {"roads", "amenities"}:
            raise ValueError("Dated OSM snapshot inventory differs")
        times = {row["timestamp"] for row in dated}
        if times != {f"{year}-{config['osm_observation_month_day']}T23:59:59Z"}:
            raise ValueError("OSM timestamps differ from source policy")
        for scenario in config["cutoff_scenarios"]:
            cutoff = date.fromisoformat(f"{year}-{scenario['month_day']}")
            osm_date = date.fromisoformat(next(iter(times))[:10])
            satellite_end = date.fromisoformat(f"{year}-{config['satellite_observation_window']['end']}")
            observations.append({"year": year, "scenario": scenario["name"], "forecast_cutoff": cutoff.isoformat(),
                "osm_observation_date": osm_date.isoformat(), "osm_days_after_cutoff": max(0, (osm_date-cutoff).days),
                "osm_observation_after_cutoff": osm_date > cutoff,
                "satellite_window_end_age_days": (cutoff-satellite_end).days,
                "worldpop_release_year_after_cutoff_year": config["worldpop_publication_year"] > year,
                "historical_worldpop_covariate_vintages_verified": False})
    return {"cutoff_scenarios": observations, "forecast_cutoff_selected": False,
            "observation_dates_are_not_publication_dates": True,
            "all_sources_historically_available_proven": False,
            "pooled_spatial_cv_is_forward_chaining": config["prior_pooled_spatial_cv_is_forward_chaining"],
            "prior_temporal_holdout_is_pristine": not config["prior_holdout_already_viewed"],
            "two_year_targets_validate_six_year_2030_probabilities": False}


def run(client, bucket, config, assembly_config, label_config):
    assert_read_only_policy(config)
    phase6_raw, phase6_identity = read_verified(client, bucket, config["phase6_manifest"])
    phase6 = json.loads(phase6_raw)
    if phase6["configuration"] != assembly_config:
        raise ValueError("Pinned Phase 6 config drift")
    baseline_raw, baseline_identity = read_verified(client, bucket, config["baseline_manifest"])
    baseline = json.loads(baseline_raw)
    specs = {role: assembly_config["sources"][role] for role in config["phase6_source_roles"]}
    for role, name in config["phase6_outputs"].items():
        matches = [r for r in phase6["outputs"] if r["name"] == name]
        if len(matches) != 1:
            raise ValueError("Required Phase 6 output missing/duplicate")
        specs[role] = matches[0]
    if (sum(r["bytes"] for r in specs.values()) + len(phase6_raw) + len(baseline_raw)
            > config["maximum_source_bytes"]):
        raise ValueError("Read-only audit source cap exceeded")
    frames, identities = {}, {"phase6_manifest": phase6_identity, "baseline_manifest": baseline_identity}
    for role, spec in specs.items():
        body, identities[role] = read_verified(client, bucket, spec)
        frames[role] = pd.read_parquet(io.BytesIO(body)) if spec["key"].endswith(".parquet") else json.loads(body)
    for name, manifest_name in (("features", "feature_manifest"), ("labels", "label_manifest")):
        recorded = manifest_output_identity(frames[manifest_name], specs[name]["key"])
        if any(recorded[field] != specs[name][field] for field in ("bytes", "sha256")):
            raise ValueError("Upstream manifest/table identity mismatch")
    minimal = frames["training"][["row_id", "grid_id", "start_epoch", "end_epoch", "split", "growth_label"]]
    block_size = phase6["summary"]["spatial"]["block_size_m"]
    _, memberships, stats = build_memberships(minimal, frames["cells"][["grid_id", "easting_bin", "northing_bin"]],
                                             assembly_config["spatial"], block_size)
    pd.testing.assert_frame_equal(memberships.sort_values(["fold", "row_id"]).reset_index(drop=True),
        frames["memberships"].sort_values(["fold", "row_id"]).reset_index(drop=True))
    if stats != phase6["summary"]["spatial"]["folds"]:
        raise ValueError("Reconstructed spatial folds differ from frozen source")
    if (len(baseline["outputs"]) != 6 or len({r["key"] for r in baseline["outputs"]}) != 6
            or baseline["sources"]["phase6_manifest"]["sha256"] != phase6_identity["sha256"]):
        raise ValueError("Preserved baseline source/output inventory differs")
    # Headers/version history only: do not download model binaries or prediction tables.
    for spec in baseline["outputs"]:
        versions = exact_versions(client, bucket, spec["key"])
        if len(versions) != 1 or not versions[0].get("IsLatest") or versions[0]["VersionId"] != spec["version_id"]:
            raise ValueError("Baseline output version changed")
        head = client.head_object(Bucket=bucket, Key=spec["key"], VersionId=spec["version_id"])
        if (head.get("VersionId") != spec["version_id"] or head["ContentLength"] != spec["bytes"]
                or head["Metadata"].get("sha256") != spec["sha256"]):
            raise ValueError("Baseline output header identity changed")
    report = {"status": "read_only_tabular_audit_executed_scientific_gates_open", "contract_version": config["contract_version"],
        "b2_writes": 0, "model_fits": 0, "phase8_batch_started": False,
        "source_bytes_read": sum(s["bytes"] for s in identities.values()), "sources": identities,
        "baseline_preserved": {"manifest_exact_hash_verified": True, "six_output_headers_verified": True,
                               "output_payload_hashes_recomputed": False, "model_binary_downloaded": False},
        "labels": label_audit(frames["labels"], config, label_config),
        "features": feature_audit(frames["features"], frames["labels"], frames["training"], config, assembly_config),
        "temporal": temporal_audit(frames["osm_manifest"], config, assembly_config),
        "spatial": {"frozen_memberships_reconstructed": True, "fold_count": len(stats),
                    "buffer_m": assembly_config["spatial"]["buffer_m"],
                    "autocorrelation_range_measured": False, "patch_footprints_audited": False},
        "scientific_gates": {"independent_reference_label_validation": "not_done",
             "forecast_cutoff_and_horizon": "requires_decision", "model_comparison": "not_authorized_yet",
             "full_label_audit_complete": False},
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "configuration": config}
    if len(encode(report)) > config["maximum_receipt_bytes"]:
        raise ValueError("Audit receipt exceeds 1 MiB cap")
    return report
