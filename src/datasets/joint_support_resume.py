"""Exact final-pair scope and strict reuse of the 23-pair saved checkpoint."""
import json
from pathlib import Path
import numpy as np
from src.datasets.clay_decoder_probe import DecoderStore
from src.datasets.joint_support_inputs import verified
from src.datasets.joint_support_executor import numeric_masks
from src.labels.dw_pixel_diagnosis import EPOCHS

SCENE = 'S2B_MSIL2A_20240330T045659_N0510_R119_T44QQE_20240330T072508'
RECEIPT_PIN = 'a0816d0506e326fb68ffaa0f7bcd0679cbf5549630bc2dc7f26a587e8c15679f'
LOCK_PIN = '882308558dd483faaca6771e42a15025a90d7a7774bc829ae6a9befd68561c54'
MASK_PIN = 'da3e66a0c1fff4c10da4860fd37954f0df1fc7ed7c3fccfec0b934a417a4de31'


class FinalPairStore(DecoderStore):
    maximum_bytes = 50646331
    maximum_gets = 194
    maximum_heads = 2

    def __init__(self,client,scope,observer=None):
        sources = [s for s in scope['sources'] if s['scene_id'] == SCENE]
        if (len(sources) != 2 or {s['role'] for s in sources} != {'reflectance','scl'}
                or sum(s['candidate_bytes'] for s in sources) != self.maximum_bytes
                or sum(s['candidate_gets'] for s in sources) != self.maximum_gets):
            raise PermissionError('Final pair differs from approved saved envelope')
        super().__init__(client,dict(bucket='satilliate-images',sources=sources),observer)
        self.probed = False

    def probe(self):
        if self.probed: raise PermissionError('No repeated probe or retry')
        self.probed = True
        key = next(s['key'] for s in self.specs.values() if s['role'] == 'reflectance')
        self.head(key)
        # Failed attempt2 block. Cached for subsequent decoding, not an extra GET.
        self.block(key,481)


def validate_partial(scope,data,receipt,lock,body):
    if (receipt['status'] != 'joint_support_audit_failed'
            or receipt['recovered_checkpoint'] != dict(completed_scenes=23,scientific_completion=False)
            or receipt['artifacts']['source-lock.json']['sha256'] != LOCK_PIN
            or receipt['artifacts']['sentinel_support_masks.npz']['sha256'] != MASK_PIN
            or lock['scope'] != scope or lock['completed_scenes'] != 23 or lock['expected_scenes'] != 24
            or lock['partial'] is not True or lock['mask_configuration'] != data['preprocessing.yaml']['mask']):
        raise ValueError('Partial checkpoint scope/config/completion binding mismatch')
    arrays = numeric_masks(body); cases = data['plan.json']['selection']['selected']
    scenes = sorted({s['scene_id'] for s in scope['sources']},key=lambda scene:scene.split('_')[2])
    if len(scenes) != 24 or scenes[-1] != SCENE or len(lock['records']) != 276:
        raise ValueError('Resume scene population mismatch')
    expected_dates = {y:[] for y in EPOCHS}; expected = []
    old = {(r['grid_id'],r['scene_id']):r for r in data['prior.json']['cell_date_statistics']}
    for scene in scenes[:-1]:
        year = int(scene.split('_')[2][:4]); yi = EPOCHS.index(year); di = len(expected_dates[year])
        expected_dates[year].append(scene)
        for ci,case in enumerate(cases): expected.append((case['grid_id'],scene,year,[ci,yi,di]))
    if {str(y):v for y,v in expected_dates.items()} != lock['dates']:
        raise ValueError('Partial dates not exactly first23bound acquisitions')
    for row,(grid,scene,year,index) in zip(lock['records'],expected):
        if (row['grid_id'],row['scene_id'],row['epoch'],row['array_index']) != (grid,scene,year,index):
            raise ValueError('Partial records duplicated/reordered/misbound')
        at = tuple(index); previous = old[(grid,scene)]
        scl_counts = {str(i):int(np.count_nonzero(arrays['scl'][at] == i)) for i in range(12)}
        if (int(arrays['valid'][at].sum()) != row['valid_pixels'] or row['valid_pixels'] != previous['valid_pixels']
                or int(arrays['finite'][at].sum()) != row['finite_pixels']
                or 2500-row['finite_pixels'] != previous['nonfinite_or_nodata_pixels']
                or scl_counts != row['scl_counts'] or scl_counts != previous['scl_counts']):
            raise ValueError('Partial numeric masks do not reproduce bound daily evidence')
    if any(arrays[n][:,2,7].any() for n in arrays):
        raise ValueError('Missing-date placeholders contain uncommitted data')
    return dict(arrays=arrays,records=lock['records'],dates=expected_dates,lock=lock,
        mask_body=body,receipt_sha256=RECEIPT_PIN)


def load_resume(scope,data):
    root = Path('/opt/vizag-joint-resume')
    receipt = json.loads(verified(root/'receipt.json',RECEIPT_PIN))
    lock = json.loads(verified(root/'source-lock.json',LOCK_PIN))
    body = verified(root/'sentinel_support_masks.npz',MASK_PIN,3145728)
    return validate_partial(scope,data,receipt,lock,body)
