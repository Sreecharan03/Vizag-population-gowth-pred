"""Synthetic-only manifest checks; never access B2 or EE."""
import copy
import hashlib
import json

import pytest

from src.labels.dw_historical_manifest import PREFIX, ROLES, verify_manifest


@pytest.fixture
def specimen():
    year = 2022
    asset = '20220103T045131_20220103T045526_T44QQE'
    grid = dict(crs='EPSG:32644', transform=[10, 0, 100000, 0, -10, 2000000],
                width=100, height=100)
    boundary = dict(key='example/boundary.geojson', version_id='boundary-version',
                    bytes=100, sha256='a'*64, aoi_pixels=9000)
    outputs = {r: dict(key=f'{PREFIX}{year}/dynamic_world_{year}_{r}.tif',
                       bytes=100, sha256='b'*64, strict_cog=True, qc={}) for r in ROLES}
    doc = dict(contract_version='5.1.1-dynamic-world-aoi-mask', epoch=year,
               source_collection='GOOGLE/DYNAMICWORLD/V1', tile='T44QQE',
               supersedes_contract='5.1.0-dynamic-world-v1', supersession_reason='AOI mask correction',
               boundary=boundary, grid=grid, outputs=outputs,
               window=dict(start='2022-01-01', end_exclusive='2022-04-01'),
               source_assets=[asset], source_asset_count=1, acquisition_count=1)
    return doc, copy.deepcopy(grid), copy.deepcopy(boundary), copy.deepcopy(outputs), [asset]


def run(specimen, change=None, raw=None, pin_change=None):
    doc, grid, boundary, outputs, catalog = copy.deepcopy(specimen)
    if change:
        change(doc)
    body = raw if raw is not None else json.dumps(doc, allow_nan=True).encode()
    pin = dict(key=f'{PREFIX}2022/dynamic_world_2022_pilot_manifest.json', version_id='pinned-v',
               bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    if pin_change:
        pin_change(pin)
    return verify_manifest(body, pin, 2022, grid, boundary, outputs, catalog)


def test_valid_does_not_claim_pixels_or_training(specimen):
    result = run(specimen)
    assert result['source_lists_equal'] is True
    for key in ('historical_pixel_equality_verified', 'label_dip_cause_established',
                'training_authorized', 'per_asset_algorithm_versions_recorded'):
        assert result[key] is False


def test_difference_is_reported_not_silently_repaired(specimen):
    specimen[-1].append('20220203T045131_20220203T045526_T44QQE')
    result = run(specimen)
    assert result['source_lists_equal'] is False
    assert result['current_only'] == [specimen[-1][-1]]
    assert result['historical_only'] == []


@pytest.mark.parametrize('change', [
    lambda d: d.update(epoch=True),
    lambda d: d.update(contract_version='5.1.0'),
    lambda d: d.update(source_collection='OTHER'),
    lambda d: d.update(tile='T44QQF'),
    lambda d: d.update(extra='unreviewed-schema'),
    lambda d: d.update(supersedes_contract='wrong'),
    lambda d: d.update(supersession_reason=''),
    lambda d: d['window'].update(end_exclusive='2022-04-02'),
    lambda d: d['grid'].update(width=True),
    lambda d: d['grid'].update(crs='EPSG:4326'),
    lambda d: d['grid']['transform'].__setitem__(0, 20),
    lambda d: d['grid']['transform'].__setitem__(2, float('inf')),
    lambda d: d['boundary'].update(version_id='different'),
    lambda d: d['boundary'].update(aoi_pixels=10001),
    lambda d: d['outputs'].pop('label_mode'),
    lambda d: d['outputs']['label_mode'].update(strict_cog=1),
    lambda d: d['outputs']['label_mode'].update(sha256='c'*64),
    lambda d: d['outputs']['label_mode'].update(bytes=True),
    lambda d: d['outputs']['label_mode'].update(key='../escape.tif'),
    lambda d: d['outputs']['label_mode'].update(qc=[]),
    lambda d: d.update(source_assets=[]),
    lambda d: d['source_assets'].append(d['source_assets'][0]),
    lambda d: d.update(source_asset_count=True),
    lambda d: d.update(source_asset_count=2),
    lambda d: d.update(acquisition_count=2),
    lambda d: d['source_assets'].__setitem__(0, '20220403T045131_20220403T045526_T44QQE'),
    lambda d: d['source_assets'].__setitem__(0, '20220230T045131_20220230T045526_T44QQE'),
    lambda d: d['source_assets'].__setitem__(0, '20220103T045131_20220103T045526_T44QQF'),
])
def test_reject_contract_faults(specimen, change):
    with pytest.raises(ValueError):
        run(specimen, change=change)


@pytest.mark.parametrize('change', [
    lambda p: p.update(sha256='0'*64), lambda p: p.update(bytes=1),
    lambda p: p.update(version_id=''), lambda p: p.update(version_id='null'),
    lambda p: p.update(key='latest.json'), lambda p: p.update(bytes=16385),
])
def test_reject_payload_or_pin_faults(specimen, change):
    with pytest.raises(ValueError):
        run(specimen, pin_change=change)


@pytest.mark.parametrize('raw', [b'{"epoch":2022,"epoch":2020}', b'[]', b'{"x":NaN}', b'not-json'])
def test_reject_bad_json_even_with_valid_hash(specimen, raw):
    with pytest.raises(ValueError):
        run(specimen, raw=raw)


def test_multiple_assets_one_acquisition_preserved(specimen):
    second = '20220103T045131_20220103T045626_T44QQE'
    specimen[-1].append(second)
    result = run(specimen, change=lambda d: (d['source_assets'].append(second),
                                            d.update(source_asset_count=2)))
    assert result['source_asset_count'] == 2
    assert result['acquisition_count'] == 1


@pytest.mark.parametrize('catalog', [[], ['duplicate', 'duplicate'], [None]])
def test_bad_comparison_inventory(specimen, catalog):
    altered = (*specimen[:-1], catalog)
    with pytest.raises(ValueError):
        run(altered)
