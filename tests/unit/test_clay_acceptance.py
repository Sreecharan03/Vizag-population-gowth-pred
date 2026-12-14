"""Synthetic A1-readiness tests (combined torch + rasterio image). No real imagery.

Passing these does NOT satisfy the real-image A1 gates G1-G7.
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip('torch')
from src.labels.sentinel_joint_support import daily_masks
from src.models.clay_acceptance import (COUNT_DETERMINED, DECODED, build_cube,
    check_mask_parity, configure_determinism, embed_dates, encode, footprints,
    mask_provenance, masked_value_invariance, parity_reference, perturb_invalid)
from src.models.clay_adapter import BANDS, MEAN, STD, patch_window, prepare_patch
from src.preprocessing.scl_mask import MaskPolicy
from src.utils.io import load_config

MASK = load_config('preprocessing')['mask']
DATES = ['2020-01-08T05:00:00Z', '2020-01-28T05:00:00Z', '2020-02-17T05:00:00Z',
         '2020-03-08T05:00:00Z', '2020-03-28T05:00:00Z']


class PatchEncoder(torch.nn.Module):
    """Deterministic stand-in returning Clay's (encoded, unmasked, masked, mask)."""
    def __init__(self):
        super().__init__()
        torch.manual_seed(7)
        self.patch = torch.nn.Conv2d(6, 1024, 8, stride=8)
        self.cls = torch.nn.Parameter(torch.randn(1, 1, 1024))
        self.eval().requires_grad_(False)

    def forward(self, cube):
        pixels = cube['pixels']
        assert cube['waves'].shape == (6,) and float(cube['gsd']) == 10.
        n = len(pixels)
        tokens = self.patch(pixels).flatten(2).transpose(1, 2)
        encoded = torch.cat((self.cls.expand(n, 1, 1024), tokens), 1)
        return (encoded, torch.arange(256).expand(n, 256),
                torch.empty(n, 0, dtype=torch.int64), torch.zeros(n, 256))


def patch(seed=0, acquired_at=DATES[0]):
    rng = np.random.default_rng(seed)
    raw = ((MEAN + rng.normal(0, 1, (132, 132, 6))*STD)/10000.).transpose(2, 0, 1).astype(np.float32)
    return dict(acquired_at=acquired_at, reflectance=raw,
                scl=np.full((132, 132), 4, np.uint8), aoi=np.ones((132, 132), bool),
                extent=np.ones((132, 132), bool))


def test_source_and_tensor_footprints_are_distinct():
    window = patch_window('EPSG32644_E1413_N3907', (10, 0, 706610, 0, -10, 1990390))
    spec = footprints(window)
    assert (spec['source_side_m'], spec['tensor_side_m']) == (1320, 1280)
    assert spec['source_shape_hw'] == [132, 132] and spec['tensor_shape_hw'] == [128, 128]
    normalized, valid, qc = prepare_patch(*(patch()[k] for k in ('reflectance', 'scl', 'aoi', 'extent')),
                                          bands=BANDS, mask_config=MASK)
    assert normalized.shape == (6, 128, 128) and valid.shape == (128, 128)
    assert qc['core']['pixels'] == 2500 and qc['context']['pixels'] == 128*128-2500
    with pytest.raises(ValueError, match='132x132'):
        build_cube(np.zeros((1, 6, 132, 132), np.float32), torch, 'cpu')
    with pytest.raises(ValueError):
        footprints(dict(window, height=128, width=128))
    with pytest.raises(ValueError):
        prepare_patch(normalized, np.full((128, 128), 4, np.uint8), valid, valid,
                      bands=BANDS, mask_config=MASK)


def provenance_records():
    return [dict(array_index=[ci, 2, 7], source='review-1.4.1 cell_date_statistics '
                 '(count-determined, not re-decoded)') for ci in range(12)]


def test_provenance_keeps_276_decoded_and_12_count_determined():
    labels, counts = mask_provenance((12, 3, 8), provenance_records())
    assert counts == {DECODED: 276, COUNT_DETERMINED: 12}
    assert (labels[:, 0] == DECODED).all()  # all 96 2020 slots are decoded
    valid = np.zeros((12, 3, 8, 50, 50), bool)
    assert parity_reference(valid, labels, (0, 0, 0)).shape == (50, 50)
    with pytest.raises(PermissionError):
        parity_reference(valid, labels, (3, 2, 7))
    with pytest.raises(ValueError, match='Duplicate'):
        mask_provenance((12, 3, 8), provenance_records()+provenance_records()[:1])
    with pytest.raises(ValueError, match='outside'):
        mask_provenance((12, 3, 8), [dict(array_index=[12, 2, 7], source='count-determined')])
    with pytest.raises(ValueError, match='not marked'):
        mask_provenance((12, 3, 8), [dict(array_index=[0, 2, 7], source='decoded')])


def test_real_saved_provenance_and_archive_placeholders():
    receipt_path = os.environ.get('CLAY_A1_COMPLETION_RECEIPT')
    archive_path = os.environ.get('CLAY_A1_MASK_ARCHIVE')
    if not receipt_path or not archive_path:
        pytest.skip('Pinned real evidence not mounted')
    receipt = json.loads(Path(receipt_path).read_bytes())
    with np.load(archive_path, allow_pickle=False) as archive:
        valid = archive['valid']
    labels, counts = mask_provenance(valid.shape[:3], receipt['final_date_provenance'])
    assert counts == {DECODED: receipt['decoded_mask_records'],
                      COUNT_DETERMINED: receipt['count_determined_mask_records']} \
        == {DECODED: 276, COUNT_DETERMINED: 12}
    # The decoded archive holds empty placeholders where masks were count-determined.
    assert not valid[labels == COUNT_DETERMINED].any()
    assert (labels[:, 0] == DECODED).all()


def test_adapter_core_matches_joint_support_masks_and_aoi():
    item = patch(1)
    item['scl'][39, 60] = 9            # halo cloud seed dilates into core row 41
    item['scl'][70:73, 70:73] = 8      # core cloud block
    item['scl'][95, 95] = 3            # context shadow, outside the core window
    item['reflectance'][2, 50, 50] = np.nan
    item['reflectance'][4, 60, 61] = -9999.
    item['aoi'][80:91, 41:45] = False   # AOI hole inside the core
    policy = MaskPolicy.from_mapping(MASK)
    joint = daily_masks(item['reflectance'][:, 39:93, 39:93], item['scl'][39:93, 39:93], policy)
    _, valid, _ = prepare_patch(item['reflectance'], item['scl'], item['aoi'], item['extent'],
                                bands=BANDS, mask_config=MASK)
    result = check_mask_parity(valid, joint['valid'], item['aoi'], item['extent'])
    assert result == dict(equal=True, mismatched_pixels=0)
    assert not joint['valid'][0, 19] and not joint['valid'][9, 9] and not joint['valid'][19, 20]
    reference = joint['valid'].copy(); reference[25, 25] = ~reference[25, 25]
    assert check_mask_parity(valid, reference, item['aoi'], item['extent'])['mismatched_pixels'] == 1


def test_encoder_interface_and_output_gates():
    encoder = PatchEncoder()
    tokens = encode(encoder, np.zeros((2, 6, 128, 128), np.float32), torch, 'cpu')
    assert tokens.shape == (2, 257, 1024) and tokens.dtype == np.float32
    with pytest.raises(ValueError):
        build_cube(np.full((1, 6, 128, 128), np.nan, np.float32), torch, 'cpu')
    with pytest.raises(ValueError):
        build_cube(np.zeros((1, 6, 128, 128), np.float64), torch, 'cpu')
    encoder.train()
    with pytest.raises(ValueError, match='frozen'):
        encode(encoder, np.zeros((1, 6, 128, 128), np.float32), torch, 'cpu')


def test_embed_dates_pools_accepted_and_abstains_below_four():
    encoder = PatchEncoder()
    patches = [patch(i, DATES[i]) for i in range(5)]
    patches[2]['scl'][41:60, 41:91] = 9   # cloud-rejected date
    result = embed_dates(encoder, patches, 2020, torch, 'cpu', MASK, BANDS)
    encoded = [row['encoded'] for row in result['per_date']]
    assert encoded == [True, True, False, True, True]
    assert result['vectors'].shape == (4, 2048) and result['aggregation']['evidence_available']
    np.testing.assert_array_equal(result['cell_vector'],
        result['vectors'].mean(axis=0, dtype=np.float64).astype(np.float32))
    assert result['per_date'][0]['pooled_valid_pixels'] == [2500, 13884]
    short = embed_dates(encoder, patches[:4], 2020, torch, 'cpu', MASK, BANDS)
    assert short['cell_vector'] is None
    assert short['aggregation']['reason'] == 'fewer_than_four_accepted_unique_dates'
    none = embed_dates(encoder, [patches[2]], 2020, torch, 'cpu', MASK, BANDS)
    assert none['vectors'].shape == (0, 2048) and none['cell_vector'] is None


def test_repeated_forward_is_bitwise_deterministic_on_cpu():
    settings = configure_determinism(torch, 'cpu')
    assert settings['deterministic_algorithms'] and settings['tf32'] is False
    encoder = PatchEncoder()
    pixels = prepare_patch(*(patch(3)[k] for k in ('reflectance', 'scl', 'aoi', 'extent')),
                           bands=BANDS, mask_config=MASK)[0][None]
    first, second = (encode(encoder, pixels, torch, 'cpu') for _ in range(2))
    assert hashlib.sha256(first.tobytes()).digest() == hashlib.sha256(second.tobytes()).digest()


def test_cuda_determinism_requires_cublas_workspace(monkeypatch):
    monkeypatch.delenv('CUBLAS_WORKSPACE_CONFIG', raising=False)
    with pytest.raises(RuntimeError):
        configure_determinism(torch, 'cuda')


def test_masked_values_cannot_change_tensor_or_tokens():
    encoder = PatchEncoder()
    item = patch(4)
    item['scl'][60:66, 60:66] = 9
    item['aoi'][100:132, :] = False
    item['extent'][:, :3] = False
    result = masked_value_invariance(encoder, item, torch, 'cpu', MASK, BANDS)
    assert result['passed'] and result['perturbed_pixels'] > 0
    # Sensitivity control: the same perturbation on a valid pixel must change tokens.
    changed = dict(item, reflectance=item['reflectance'].copy())
    changed['reflectance'][:, 45, 45] += 0.37
    base = prepare_patch(item['reflectance'], item['scl'], item['aoi'], item['extent'],
                         bands=BANDS, mask_config=MASK)[0]
    moved = prepare_patch(changed['reflectance'], changed['scl'], changed['aoi'],
                          changed['extent'], bands=BANDS, mask_config=MASK)[0]
    assert not np.array_equal(encode(encoder, base[None], torch, 'cpu'),
                              encode(encoder, moved[None], torch, 'cpu'))


def test_perturbation_never_validates_nonfinite_pixels():
    item = patch(5)
    item['reflectance'][:, 64, 64] = np.nan
    item['scl'][64, 64] = 9   # SCL-invalid too, so it is a perturbation target
    perturbed, touched = perturb_invalid(item, MASK)
    assert touched > 0
    assert np.isnan(perturbed['reflectance'][:, 64, 64]).all()


def test_real_clay_architecture_accepts_cube_and_is_repeatable_on_cpu():
    model = pytest.importorskip('claymodel.model')
    configure_determinism(torch, 'cpu')
    torch.manual_seed(0)
    encoder = model.Encoder(mask_ratio=0., patch_size=8, shuffle=False, dim=1024, depth=24,
                            heads=16, dim_head=64, mlp_ratio=4).eval().requires_grad_(False)
    pixels = prepare_patch(*(patch(6)[k] for k in ('reflectance', 'scl', 'aoi', 'extent')),
                           bands=BANDS, mask_config=MASK)[0][None]
    first, second = (encode(encoder, pixels, torch, 'cpu') for _ in range(2))
    assert first.shape == (1, 257, 1024) and np.isfinite(first).all()
    assert np.array_equal(first, second)
