"""Paired current-vintage DW diagnostics, not labels or model evaluation."""
import numpy as np

EPOCHS = (2020, 2022, 2024)
BANDS = ('full_mode', 'selected_mode', 'full_built_count', 'selected_built_count',
         'full_label_count', 'selected_label_count', 'full_ties', 'selected_ties')


def validate_cube(cube, full_acquisitions):
    if (not isinstance(cube, np.ndarray) or cube.shape != (50, 50)
            or cube.dtype.names != BANDS
            or any(cube.dtype.fields[k][0] != np.dtype('uint8') for k in BANDS)
            or type(full_acquisitions) is not int or not 8 <= full_acquisitions <= 64):
        raise ValueError('Unexpected pixel cube schema or acquisition budget')
    for subset, maximum in (('full', full_acquisitions), ('selected', 8)):
        mode, count, built, ties = (cube[f'{subset}_{k}'] for k in
                                   ('mode', 'label_count', 'built_count', 'ties'))
        valid = count > 0
        if (np.any(count > maximum) or np.any(built > maximum)
                or np.any(valid & (mode > 8)) or np.any(~valid & (mode != 255))
                or np.any(valid & ((ties < 1) | (ties > 9) | (ties > count)))
                or np.any(~valid & (ties != 0))):
            raise ValueError('Pixel classes, masks, support or tie counts inconsistent')
    if (np.any(cube['selected_label_count'] > cube['full_label_count'])
            or np.any(cube['selected_built_count'] > cube['full_built_count'])):
        raise ValueError('Selected subset support exceeds full-season support')


def diagnose_case(cubes, aoi_mask, full_acquisitions):
    """Compare matched supports; never silently use changing temporal denominators.

    AOI mask must be rasterized independently with the production grid and
    all_touched=False from the exact pinned boundary. Transport, metadata and
    geometry identities are the caller's separately tested responsibility.
    """
    if (set(cubes) != set(EPOCHS) or set(full_acquisitions) != set(EPOCHS)
            or not isinstance(aoi_mask, np.ndarray) or aoi_mask.shape != (50, 50)
            or aoi_mask.dtype != np.dtype('bool') or not aoi_mask.any()):
        raise ValueError('Missing epochs or invalid AOI mask')
    supports = {}
    for year in EPOCHS:
        validate_cube(cubes[year], full_acquisitions[year])
        supports[year] = (aoi_mask & (cubes[year]['full_label_count'] > 0)
                          & (cubes[year]['selected_label_count'] > 0))
    stable = np.logical_and.reduce([supports[y] for y in EPOCHS])
    summaries = []
    for year in EPOCHS:
        cube = cubes[year]
        for support_name, support in (('paired_epoch', supports[year]), ('paired_all_epochs', stable)):
            denominator = int(support.sum())
            row = dict(epoch=year, support=support_name, valid_pixels=denominator,
                       aoi_pixels=int(aoi_mask.sum()))
            for subset in ('full', 'selected'):
                row[f'{subset}_built_fraction'] = (float(np.count_nonzero(
                    support & (cube[f'{subset}_mode'] == 6))) / denominator if denominator else None)
                row[f'{subset}_tie_pixels'] = int(np.count_nonzero(support & (cube[f'{subset}_ties'] > 1)))
                row[f'{subset}_count_mask_disagreement_pixels'] = int(np.count_nonzero(
                    aoi_mask & ((cube[f'{subset}_label_count'] > 0) != (cube[f'{subset}_built_count'] > 0))))
            row['selected_minus_full_fraction'] = (row['selected_built_fraction']-row['full_built_fraction']
                                                    if denominator else None)
            summaries.append(row)
    return dict(status='paired_proxy_diagnostic_only', rows=summaries,
                common_all_epochs_pixels=int(stable.sum()),
                independent_truth_validated=False, label_dip_cause_established=False,
                training_authorized=False, original_labels_changed=False)
