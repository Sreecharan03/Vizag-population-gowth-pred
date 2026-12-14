"""Phase 6 adversarial leakage, temporal and buffered-spatial gates."""
import copy

import numpy as np
import pandas as pd
import pytest

from src.datasets.assembly import assemble_experiments, prepare_rows
from src.features.leakage_check import audit_predictors
from src.splitting.temporal_split import assign_temporal_split, split_report
from src.splitting.spatial_block_cv import assign_blocks, build_memberships, select_spatial_plan


def predictor_frame():
    return pd.DataFrame({"grid_id": ["a", "b"], "start_epoch": [2018, 2020],
                         "feature_epoch": [2018, 2020], "ndvi_filtered_mean": [.3, .5]})


def test_leakage_check_fails_build_when_feature_epoch_after_label_t1():
    frame = predictor_frame()
    frame.loc[0, "feature_epoch"] = 2020
    with pytest.raises(ValueError, match="ndvi_filtered_mean"):
        audit_predictors(frame, ["ndvi_filtered_mean"],
                         {"ndvi_filtered_mean": {"mode": "epoch_column", "column": "feature_epoch"}})


def test_leakage_check_requires_provenance_for_every_predictor():
    with pytest.raises(ValueError, match="provenance"):
        audit_predictors(predictor_frame(), ["ndvi_filtered_mean"], {})


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_leakage_check_rejects_unknown_epoch(bad):
    frame = predictor_frame()
    frame["feature_epoch"] = frame["feature_epoch"].astype(float)
    frame.loc[0, "feature_epoch"] = bad
    with pytest.raises(ValueError, match="source epoch"):
        audit_predictors(frame, ["ndvi_filtered_mean"],
                         {"ndvi_filtered_mean": {"mode": "epoch_column", "column": "feature_epoch"}})


def test_target_and_diagnostics_cannot_enter_predictors():
    frame = predictor_frame().assign(delta_built_fraction=.2)
    with pytest.raises(ValueError, match="Forbidden"):
        audit_predictors(frame, ["delta_built_fraction"],
                         {"delta_built_fraction": {"mode": "epoch_column", "column": "feature_epoch"}})


def test_static_feature_cannot_claim_a_future_observation():
    frame = predictor_frame().rename(columns={"ndvi_filtered_mean": "elevation_mean_m"})
    with pytest.raises(ValueError, match="source epoch"):
        audit_predictors(frame, ["elevation_mean_m"],
                         {"elevation_mean_m": {"mode": "static", "latest_observation_epoch": 2024}})


def test_temporal_split_no_row_appears_in_both_train_and_test():
    frame = pd.DataFrame({"grid_id": ["a"]*3, "start_epoch": [2018, 2020, 2022],
                          "end_epoch": [2020, 2022, 2024]})
    result = assign_temporal_split(frame, [[2018, 2020], [2020, 2022]], [2022, 2024])
    assert result.split.tolist() == ["training", "training", "temporal_holdout"]
    assert not set(result.loc[result.split.eq("training"), "row_id"]) & set(
        result.loc[result.split.eq("temporal_holdout"), "row_id"])


def test_wrong_or_duplicate_temporal_source_fails_closed():
    frame = pd.DataFrame({"grid_id": ["a"], "start_epoch": [2022], "end_epoch": [2024],
                          "split": ["training"]})
    with pytest.raises(ValueError, match="contradicts"):
        assign_temporal_split(frame, [[2018, 2020]], [2022, 2024])
    frame = pd.concat([frame, frame])
    with pytest.raises(ValueError, match="duplicated"):
        assign_temporal_split(frame, [[2018, 2020]], [2022, 2024])


def test_minimum_holdout_size_warning_triggers_below_threshold():
    frame = pd.DataFrame({"grid_id": ["a"], "start_epoch": [2022], "end_epoch": [2024],
                          "split": ["temporal_holdout"], "growth_label": [1]})
    assert split_report(frame, 100, 20)["warnings"]


def spatial_fixture():
    cells = pd.DataFrame([{"grid_id": f"c{x}_{y}", "easting_bin": x, "northing_bin": y}
                          for y in range(40) for x in range(6)])
    training = pd.DataFrame([{"row_id": f"{r.grid_id}:{epoch}", "grid_id": r.grid_id,
                             "start_epoch": epoch, "end_epoch": epoch+2,
                             "split": "training", "growth_label": int(r.easting_bin % 3 == 0)}
                            for r in cells.itertuples() for epoch in (2018, 2020)])
    config = {"folds": 5, "cell_size_m": 500, "block_sizes_m": [2000, 3000],
              "minimum_block_size_m": 2000, "maximum_block_size_m": 5000,
              "buffer_m": 500, "minimum_validation_rows": 1,
              "minimum_validation_positives": 1, "maximum_fold_size_ratio": 5,
              "imbalance_warning_fraction": .05}
    return cells, training, config


def test_spatial_block_assignment_is_deterministic_across_reruns():
    cells, _, _ = spatial_fixture()
    pd.testing.assert_frame_equal(assign_blocks(cells, 2000, 5),
                                  assign_blocks(cells.sample(frac=1, random_state=7), 2000, 5))


def test_spatial_block_size_within_configured_bounds():
    cells, training, config = spatial_fixture()
    with pytest.raises(ValueError, match="bounds"):
        build_memberships(training, cells, config, 1000)


def test_irregular_geometry_balances_counts_instead_of_equal_height_bands():
    cells, training, config = spatial_fixture()
    # Strongly varying row density is analogous to the real coastal AOI.
    cells = cells.loc[(cells.northing_bin.between(8, 31)) | cells.easting_bin.eq(0)]
    training = training.loc[training.grid_id.isin(cells.grid_id)]
    a, _, _ = build_memberships(training, cells, config, 2000)
    flipped = training.assign(growth_label=1-training.growth_label)
    b, _, _ = build_memberships(flipped, cells, config, 2000)
    pd.testing.assert_frame_equal(a, b)
    # Exact same weights give exact same assignments even after row shuffling.
    c, _, _ = build_memberships(training.sample(frac=1, random_state=9), cells, config, 2000)
    pd.testing.assert_frame_equal(a, c)


def test_spatial_folds_keep_cells_together_and_buffer_neighbors():
    cells, training, config = spatial_fixture()
    assigned, memberships, stats = build_memberships(training, cells, config, 2000)
    assert assigned.groupby("spatial_block").spatial_fold.nunique().max() == 1
    validation = memberships.loc[memberships.role.eq("validation")]
    assert validation.row_id.value_counts().eq(1).all()
    assert len(validation) == len(training)
    xy = assigned.set_index("grid_id")
    for fold, rows in memberships.groupby("fold"):
        tr = set(rows.loc[rows.role.eq("train"), "grid_id"])
        va = set(rows.loc[rows.role.eq("validation"), "grid_id"])
        assert not tr & va
        distances = np.abs(xy.loc[list(tr), "y_m"].to_numpy()[:, None]
                           - xy.loc[list(va), "y_m"].to_numpy()[None, :]) - 500
        assert distances.min() >= config["buffer_m"]
    assert any(s["buffer_excluded_rows"] for s in stats)


def test_temporal_holdout_is_refused_by_spatial_selection():
    cells, training, config = spatial_fixture()
    training.loc[0, "split"] = "temporal_holdout"
    with pytest.raises(ValueError, match="holdout"):
        select_spatial_plan(training, cells, config)


def test_spatial_candidate_fails_when_validation_has_no_positive_class():
    cells, training, config = spatial_fixture()
    training["growth_label"] = 0
    with pytest.raises(ValueError, match="No spatial"):
        select_spatial_plan(training, cells, config)


def experiment_fixture():
    features = pd.DataFrame({"grid_id": ["a", "b"]*3, "epoch": [2018, 2018, 2020, 2020, 2022, 2022],
                             "ndvi_filtered_mean": [.1, .2, .3, .4, .5, .6],
                             "population_total": [10, 20, 30, 40, 50, 60],
                             "elevation_mean_m": [5.0]*6})
    labels = pd.DataFrame([{"grid_id": c, "start_epoch": a, "end_epoch": b,
                            "split": split, "label_eligible": True, "growth_label_candidate": 1,
                            "candidate_threshold_fraction": .1,
                            **{f"excluded_{r}": False for r in ("missing_evidence", "analysis_ineligible",
                                                                 "already_built", "majority_water")}}
                           for c in ("a", "b") for a, b, split in (
                               (2018, 2020, "training"), (2020, 2022, "training"),
                               (2022, 2024, "temporal_holdout"))])
    config = {"expected_feature_rows": 6, "expected_label_rows": 6, "expected_cells": 2,
              "training_pairs": [[2018, 2020], [2020, 2022]], "holdout_pair": [2022, 2024],
              "primary_threshold_pct": 10, "minimum_holdout_rows": 1, "minimum_holdout_positives": 1,
              "feature_groups": {"satellite": ["ndvi_filtered_mean"], "population": ["population_total"],
                                 "terrain": ["elevation_mean_m"]},
              "experiments": {"E1": ["satellite"], "E2": ["satellite", "population"],
                              "E4": ["satellite", "population", "terrain"]}}
    return features, labels, config


def test_each_experiment_dataset_has_documented_row_count():
    features, labels, config = experiment_fixture()
    features.loc[0, "population_total"] = np.nan
    joined, _ = prepare_rows(features, labels, config)
    datasets, reports, _ = assemble_experiments(joined, config)
    assert len(datasets["E1"]) == 6
    assert len(datasets["E2"]) == 5
    assert reports["E2"]["dropped_missing_feature_rows"] == 1
    assert len(reports["E2"]["dropped_row_ids"]) == 1


def test_join_uses_start_epoch_and_never_label_endpoints():
    features, labels, config = experiment_fixture()
    labels["built_fraction_t2"] = .99
    labels["delta_built_fraction"] = .88
    joined, _ = prepare_rows(features, labels, config)
    datasets, _, audits = assemble_experiments(joined, config)
    row = datasets["E1"].query("grid_id == 'a' and start_epoch == 2018").iloc[0]
    assert row.ndvi_filtered_mean == .1
    assert "delta_built_fraction" not in row and "built_fraction_t2" not in row
    assert audits["E1"]["violations"] == 0


def test_unapproved_threshold_and_duplicate_feature_keys_are_rejected():
    features, labels, config = experiment_fixture()
    labels["candidate_threshold_fraction"] = .05
    with pytest.raises(ValueError, match="threshold"):
        prepare_rows(features, labels, config)
    labels["candidate_threshold_fraction"] = .1
    with pytest.raises(ValueError, match="duplicate"):
        prepare_rows(pd.concat([features, features.iloc[:1]]), labels, config)
