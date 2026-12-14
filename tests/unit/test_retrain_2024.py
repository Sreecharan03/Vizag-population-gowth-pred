import numpy as np
import pandas as pd

from src.labels import forecast_2026 as f
from src.models import retrain_2024 as r


def grid(e, n):
    return f'EPSG32644_E{e}_N{n}'


def test_training_rows_uses_start_rules_and_end_label():
    names = [grid(0, 0), grid(1, 0), grid(2, 0), grid(3, 0)]
    features = pd.DataFrame({'grid_id': names, 'epoch': 2018, 'aoi_fraction': 1.0,
                             'elevation_mean_m': 1.0, 'slope_mean_degrees': 1.0,
                             **{c: 0.1 for c in f.MEANS}, **{c: 1.0 for c in f.SUPPORT}})
    labels = pd.DataFrame({'grid_id': names, 'start_epoch': 2018,
                           'built_fraction_t1': [0.2, 0.2, 0.95, 0.2],
                           'built_fraction_t2': [0.35, 0.25, 0.99, 0.5],
                           'built_evidence_t1': True,
                           'built_evidence_t2': [True, True, True, False],
                           'water_fraction_t1': 0.0, 'water_evidence_t1': True})
    rows = r.training_rows(features, labels, 2018)
    assert list(rows.index) == names[:2]
    assert rows.growth.tolist() == [1, 0]


def table(new, old):
    names = [grid(e * 4, n * 4) for e in range(10) for n in range(10)]
    growth = np.arange(100) % 5 == 0
    return pd.DataFrame({'grid_id': names, 'built_2024': 0.2,
                         'built_2026': np.where(growth, 0.4, 0.2),
                         'saved_probability': old(growth),
                         'refit_2018_probability': old(growth),
                         'retrain_all_probability': new(growth)})


def noise(growth):
    return np.random.default_rng(1).random(len(growth))


def perfect(growth):
    return growth.astype(float)


def test_clear_gain_is_better_and_identical_is_not():
    good = r.compare(table(perfect, noise), replicates=200)
    assert good['decision'] == 'better' and good['arms']['retrain_all']['recall'] == 0.5
    same = r.compare(table(noise, noise), replicates=200)
    assert same['decision'] == 'improvement_not_established'
    assert same['average_precision_gain'] == 0
