import copy
import pytest
from src.datasets.clay_range_review import summarize_ranges


def fixture():
    cells = [{'grid_id': f'EPSG32644_E{east}_N3996'} for east in range(1400, 1412)]
    sources, plans, logs, rasters = [], [], [], []
    for year in (2020, 2022, 2024):
        for day in range(1, 9):
            scene = f'S2A_MSIL2A_{year}010{day}T050000_x'
            for role in ('reflectance', 'scl'):
                key = f'{scene}_{role}'
                sources.append({'key': key, 'version_id': 'v1', 'bytes': 300000,
                                'epoch': year, 'scene_id': scene, 'role': role})
                windows = [{'grid_id': c['grid_id'],
                    'source_window': [(int(c['grid_id'].split('_')[1][1:])*500+250-660-700000)//10,
                                      109, 132, 132], 'outside_source_pixels': 0} for c in cells]
                plans.append({'key': key, 'version_id': 'v1', 'execution_authorized': False,
                    'complete_decoder_budget': False, 'whole_raster_hash_reverified': False,
                    'windows': windows, 'block_bytes': 262144, 'tile_ranges': [[290000, 290099]],
                    'block_indices': [1], 'compressed_bytes': 100, 'aligned_bytes': 37856,
                    'range_requests': 1, 'sparse_tile_indices': []})
                rasters.append({'key': key, 'version_id': 'v1', 'transform': [10, 0, 700000, 0, -10, 2000000]})
                logs.append({'key': key, 'version_id': 'v1', 'start': 0, 'end': 4095,
                             'reserved_bytes': 4096, 'completed_bytes': 4096})
    return {'sources': sources, 'cells': cells}, plans, {
        'status': 'p1_metadata_complete_primary_ranges_only', 'gate': 'completed',
        'transport': {'ranges': logs}}, {'rasters': rasters}


def test_complete_saved_metadata_candidate_not_execution():
    data = fixture(); original = copy.deepcopy(data)
    result = summarize_ranges(*data)
    assert result['physical_cell_date_records'] == 288 and result['raster_windows'] == 576
    assert result['full_candidate_payload_bytes'] == 48*300000
    assert result['full_candidate_range_gets'] == 96
    assert result['first_scene_probe']['candidate_payload_bytes'] == 600000
    assert not result['pixel_execution_approved'] and not result['decoder_request_coverage_proven']
    assert data == original


@pytest.mark.parametrize('fault', ['status', 'version', 'window', 'range', 'accounting', 'approval', 'membership'])
def test_saved_metadata_drift_rejected(fault):
    lock, plans, receipt, old = fixture()
    if fault == 'status': receipt['status'] = 'failed'
    if fault == 'version': plans[0]['version_id'] = 'v2'
    if fault == 'window': plans[0]['windows'][0]['source_window'][0] += 1
    if fault == 'range': plans[0]['tile_ranges'][0][1] = 300000
    if fault == 'accounting': plans[0]['aligned_bytes'] += 1
    if fault == 'approval': plans[0]['execution_authorized'] = True
    if fault == 'membership': plans.pop()
    with pytest.raises(ValueError): summarize_ranges(lock, plans, receipt, old)
