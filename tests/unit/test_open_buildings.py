import numpy as np
import pandas as pd
import pytest

from src.labels import open_buildings as ob


@pytest.fixture(autouse=True)
def small_grid(monkeypatch):
    monkeypatch.setattr(ob, 'EXPECTED_CELLS', 4)


GRIDS = [f'EPSG32644_E{i}_N1' for i in range(4)]
# 2018, 2020, 2022 per cell. Cell 0 rises then drops in Dynamic World.
DW = [(0.1, 0.4, 0.1), (0.1, 0.3, 0.35), (0.2, 0.2, 0.2), (0.3, 0.3, 0.3)]
STEADY = [(0.1, 0.3, 0.32), (0.1, 0.3, 0.35), (0.2, 0.2, 0.2), (0.3, 0.3, 0.3)]


def cohort(values=DW):
    rows = []
    for grid, series in zip(GRIDS, values):
        for index, year in enumerate((2018, 2020)):
            start, end = series[index], series[index + 1]
            rows.append(dict(grid_id=grid, start_epoch=year, built_fraction_t1=start,
                             built_fraction_t2=end, built_evidence_t1=True,
                             built_evidence_t2=True, scorable=True,
                             growth_label=float(end - start >= 0.1 - 1e-9)))
    return pd.DataFrame(rows)


def records(values, count=100):
    return [dict(grid_id=g, year=y, count=count, p20=s[i], p35=s[i], p50=s[i])
            for g, s in zip(GRIDS, values) for i, y in enumerate(ob.YEARS)]


def run(values, count=100):
    table = ob.open_buildings_table(records(values, count), dict.fromkeys(GRIDS, 100), GRIDS)
    return ob.compare(ob.dynamic_world_table(cohort()), table)


def test_cell_square_uses_zero_anchor():
    ring = ob.cell_square('EPSG32644_E1442_N3898')
    assert ring[0] == (721000, 1949000) and ring[2] == (721500, 1949500) and ring[0] == ring[-1]
    with pytest.raises(ValueError):
        ob.cell_square('E1_N1')


def test_rank_auc_handles_ties_and_missing_class():
    assert ob.rank_auc([0, 1], [False, True]) == 1
    assert ob.rank_auc([1, 1], [False, True]) == 0.5
    assert ob.rank_auc([1, 2], [True, True]) is None


def test_steady_source_passes_and_reports_reversal():
    result = run(STEADY)
    assert result['decision'] == 'usable_as_candidate_second_source'
    assert result['dynamic_world_rise_then_drop']['ob_p50'] == pytest.approx(
        dict(cells=1, mean_change_2020_2022=0.02, also_fell=0))


def test_source_repeating_the_dip_is_rejected():
    result = run(DW)
    assert result['decision'] == 'second_source_not_supported'
    assert result['checks']['ob_p50_losses_small'] is False


def test_low_pixel_coverage_leaves_no_common_cells():
    with pytest.raises(ValueError, match='No cell'):
        run(STEADY, count=50)


def test_incomplete_records_and_bad_values_fail():
    pixels = dict.fromkeys(GRIDS, 100)
    with pytest.raises(ValueError, match='incomplete'):
        ob.open_buildings_table(records(STEADY)[:-1], pixels, GRIDS)
    bad = records(STEADY)
    bad[0]['p20'] = 1.5
    with pytest.raises(ValueError, match='outside'):
        ob.open_buildings_table(bad, pixels, GRIDS)


def test_shared_2020_mismatch_and_missing_cells_fail():
    frame = cohort()
    frame.loc[0, 'built_fraction_t2'] += 0.01
    with pytest.raises(ValueError, match='2020'):
        ob.dynamic_world_table(frame)
    with pytest.raises(ValueError, match='membership'):
        ob.dynamic_world_table(cohort().iloc[2:])


def test_unsupported_endpoint_is_not_scored():
    frame = cohort()
    frame.loc[0, 'built_evidence_t1'] = False
    assert np.isnan(ob.dynamic_world_table(frame).loc[GRIDS[0], 'dw_2018'])
