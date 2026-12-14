import numpy as np
import pandas as pd
import pytest
from src.models.spatial_uncertainty import analyze, paired_rows


def fixture():
    rows = []
    for name in ['logistic', 'hist_gradient_boosting']:
        for i in range(60):
            grid = f'EPSG32644_E{1400+i*10}_N3900'
            p = .2 if i % 2 else .1
            rows.append(dict(grid_id=grid, row_id=grid+'_2022_2024', model=name,
                start_epoch=2022, end_epoch=2024, scorable=True, growth_label=i%2,
                probability=p, frozen_threshold=.15, predicted_growth=p>=.15))
    return pd.DataFrame(rows)


def test_identical_candidates_have_exact_zero_paired_uncertainty():
    result, blocks = analyze(fixture(), replicates=30)
    for scale in result['scales']:
        for metric in scale['summary']['difference'].values():
            assert metric['estimate'] == 0 and metric['interval_95'] == [0, 0]
    assert blocks.rows.sum() == 120
    assert analyze(fixture(), replicates=30)[0] == result


def test_mismatched_cells_fail_closed():
    data = fixture()
    data.loc[0, 'growth_label'] = 1
    with pytest.raises(ValueError, match='Unpaired'):
        paired_rows(data)


def test_grid_centres_follow_existing_500m_contract():
    _, xy = paired_rows(fixture())
    np.testing.assert_array_equal(xy[0], [700250, 1950250])
