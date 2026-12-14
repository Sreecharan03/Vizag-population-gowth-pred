import numpy as np
import pandas as pd
import pytest

from src.labels import forecast_2026 as f


def grid(e, n):
    return f'EPSG32644_E{e}_N{n}'


def test_cell_raster_uses_pixel_centres_and_top_down_rows():
    ids = f.cell_raster([grid(0, 0), grid(1, 1)], width=100, height=100, left=0, top=1000)
    assert ids[0, 99] == 2 and ids[99, 0] == 1 and ids[0, 0] == 0


def test_aggregate_fractions_nodata_and_unmapped_pixels():
    mode = np.array([[6, 0, 255, 1]], 'uint8')
    inside = np.array([[True, True, True, False]])
    ids = np.array([[1, 1, 1, 0]])
    out = f.aggregate(mode, inside, ids, [grid(0, 0)])
    assert out.iloc[0].to_dict() == dict(valid_pixels=2, built=0.5, water=0.5)
    with pytest.raises(ValueError, match='no grid'):
        f.aggregate(mode, np.ones((1, 4), bool), ids, [grid(0, 0)])


def test_reproduction_gate():
    stored = pd.Series([0.1, 0.2], index=['a', 'b'])
    assert f.reproduction(stored.copy(), stored)['passed']
    assert not f.reproduction(stored + 0.02, stored)['passed']
    with pytest.raises(ValueError, match='support'):
        f.reproduction(pd.Series([np.nan, 0.2], index=['a', 'b']), stored)


def test_features_issue_rules_and_neighbours():
    names = [grid(0, 0), grid(1, 0), grid(5, 5)]
    rows = pd.DataFrame({'grid_id': names, 'aoi_fraction': 1.0,
                         **{c: 0.1 for c in f.MEANS}, **{c: 1.0 for c in f.SUPPORT}})
    built = pd.Series([0.2, 0.95, 0.3], index=names)
    water = pd.Series([0.0, 0.0, 0.6], index=names)
    out = f.build_features(rows, built, water)
    assert out.issued.tolist() == [True, False, False]
    assert out.loc[grid(0, 0), 'neighbour_built_mean'] == 0.95
    assert np.isnan(out.loc[grid(5, 5), 'neighbour_built_mean'])


def test_top_flags_break_ties_by_order():
    assert f.top_flags(np.ones(20)).tolist() == [True, True] + [False] * 18


def ranking(good=True):
    names = sorted(grid(e * 4, n * 4) for e in range(20) for n in range(20))
    growth = np.arange(400) % 5 == 0
    probability = np.where(growth, 0.9, 0.1) if good else np.where(growth, 0.1, 0.9)
    frame = pd.DataFrame(dict(grid_id=names, built_2024=0.1,
                              B_tree_probability=probability, A_probability=0.5))
    return frame, pd.Series(np.where(growth, 0.4, 0.1), index=names)


def test_score_pass_fail_and_inconclusive():
    frame, future = ranking()
    result, _ = f.score(frame, future, replicates=200)
    assert result['decision'] == 'pass' and result['arms']['B_tree']['lift'] == pytest.approx(5)
    bad, future = ranking(good=False)
    assert f.score(bad, future, replicates=200)[0]['decision'] == 'fail'
    none = pd.Series(0.1, index=future.index)
    assert f.score(frame, none, replicates=200)[0]['decision'] == 'inconclusive'


def test_missing_future_value_is_not_a_negative():
    frame, future = ranking()
    future.iloc[0] = np.nan
    result, _ = f.score(frame, future, replicates=200)
    assert result['scored_cells'] == 399 and result['issued_cells'] == 400
