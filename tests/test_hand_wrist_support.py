import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_wrist_build import ATHLETE, LANE
from hand_capabilities_validate import Clip, body, load, masks, posed_vertices
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_wrist_support import bake_wrist_support


CONTROL = LANE/'wrist-relaxed-cycle006'/'relaxed.glb'


@unittest.skipUnless(CONTROL.is_file(), 'Prepared relaxed athlete needed')
class WristSupportTests(unittest.TestCase):
    def test_wrist_skin_recovers_at_same_neutral_bones_and_digit_pose(self):
        document, blob = load(CONTROL)
        supported, revised, report = bake_wrist_support(document, blob)
        self.assertEqual(document, supported)
        control_skin, candidate = body(document, blob), body(supported, revised)
        original, weights = (skin['attributes']['WEIGHTS_0'] for skin in (control_skin, candidate))
        np.testing.assert_array_equal(original > 0., weights > 0.)
        points, tri = candidate['attributes']['POSITION'], candidate['tri']
        changed = (original != weights).any(axis=1)
        prepared = {side: prepare_deformation(points, tri, masks(control_skin, side)['wrist_boundary'])
                    for side in 'LR'}
        self.assertGreater(report['sides']['L']['vertices'], 0)
        self.assertGreater(report['sides']['R']['vertices'], 0)
        clip = Clip(document, blob)
        for time in (0., 1.288888931274414, 2., 3.3333332538604736, 4.):
            world = clip.world(time)
            before, after = (posed_vertices(skin, world) for skin in (control_skin, candidate))
            np.testing.assert_array_equal(before[~changed], after[~changed])
            for region in prepared.values():
                base, fixed = (measure_deformation(surface, region) for surface in (before, after))
                self.assertTrue(fixed['passed'])
                self.assertGreater(fixed['minimum'], base['minimum'] + .05)

    @unittest.skipUnless(ATHLETE.is_file(), 'Prepared rejected athlete needed')
    def test_requires_neutral_wrist_calibration_before_weight_changes(self):
        with self.assertRaisesRegex(ValueError, r'Expected calibrated neutral wrist\.L'):
            bake_wrist_support(*load(ATHLETE))
