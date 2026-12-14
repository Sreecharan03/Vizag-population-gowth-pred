import copy
import pytest
from src.labels.observation_diagnosis import diagnose_observations


def fixture():
    selected = [{'grid_id': f'EPSG32644_E{1400+i}_N3996', 'group': 'drop_rebound' if i == 0 else 'stable'} for i in range(12)]
    sources, stats, panels = [], [], []
    for epoch in (2020, 2022, 2024):
        for day in range(1, 9):
            scene = f'S2A_MSIL2A_{epoch}010{day}T050000_N0500_R001_T44QQE_x'
            for role in ('reflectance', 'scl'):
                sources.append({'key': scene+'_'+role, 'version_id': 'v1', 'bytes': 100,
                                'scene_id': scene, 'epoch': epoch, 'role': role})
            for i, case in enumerate(selected):
                missing = 2500 if i == 0 and epoch == 2022 and day == 1 else 100 if i == 0 and epoch == 2020 and day == 2 else 0
                rejected = 400 if missing == 100 else 0
                valid = 2500-missing-rejected
                hist = {str(k): 0 for k in range(12)}
                hist['4'], hist['9'] = 2500-rejected, rejected
                stats.append({'grid_id': case['grid_id'], 'epoch': epoch, 'scene_id': scene,
                    'acquisition': f'{epoch}010{day}T050000', 'cell_pixels': 2500, 'valid_pixels': valid,
                    'valid_fraction': valid/2500, 'nonfinite_or_nodata_pixels': missing, 'scl_counts': hist})
        panels.extend({'grid_id': c['grid_id'], 'epoch': epoch, 'group': c['group']} for c in selected)
    return {'selection': {'selected': selected}}, {'scene_sources': sources}, {
        'source_identities': copy.deepcopy(sources), 'cells': panels, 'cell_date_statistics': stats}


def test_full_d1_saved_records_exclusive_support_no_relabel_or_pixels():
    inputs = fixture(); original = copy.deepcopy(inputs)
    result = diagnose_observations(*inputs)
    assert result['cell_date_rows_validated'] == 288 and len(result['cell_year_rows']) == 36
    epoch2020 = result['epochs'][0]
    assert epoch2020['source_missing_pixel_dates'] == 100
    assert epoch2020['source_finite_mask_rejected_pixel_dates'] == 400
    assert epoch2020['pixel_date_denominator'] == 240000
    assert result['cell_year_rows'][1]['any_source_finite_dates'] == 7
    assert result['cell_year_rows'][1]['fully_source_missing_dates'] == ['20220101T050000']
    assert result['labels_changed'] is False and result['b2_reads'] == 0
    assert not result['independent_ground_truth_validated']
    assert inputs == original


@pytest.mark.parametrize('fault', ['duplicate_date', 'missing_row', 'source_version', 'source_duplicate',
    'epoch', 'acquisition', 'fraction', 'counts', 'histogram', 'panel', 'group'])
def test_d1_source_schema_and_denominator_gates(fault):
    plan, preflight, saved = fixture()
    if fault == 'duplicate_date': saved['cell_date_statistics'][-1] = copy.deepcopy(saved['cell_date_statistics'][0])
    if fault == 'missing_row': saved['cell_date_statistics'].pop()
    if fault == 'source_version': saved['source_identities'][0]['version_id'] = 'v2'
    if fault == 'source_duplicate': saved['source_identities'].append(copy.deepcopy(saved['source_identities'][0]))
    if fault == 'epoch': saved['cell_date_statistics'][0]['epoch'] = 2022
    if fault == 'acquisition': saved['cell_date_statistics'][0]['acquisition'] = '20200401T050000'
    if fault == 'fraction': saved['cell_date_statistics'][0]['valid_fraction'] = .99
    if fault == 'counts': saved['cell_date_statistics'][0]['nonfinite_or_nodata_pixels'] = 1
    if fault == 'histogram': saved['cell_date_statistics'][0]['scl_counts']['4'] -= 1
    if fault == 'panel': saved['cells'].pop()
    if fault == 'group': saved['cells'][0]['group'] = 'invented'
    with pytest.raises(ValueError): diagnose_observations(plan, preflight, saved)
