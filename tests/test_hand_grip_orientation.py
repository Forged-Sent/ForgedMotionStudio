from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_grip_orientation import (BIND, EQUIPMENT, HANDHOLD, HOLDS, NOTICE, PINS, QUALITY_SOURCE,
                                       setup_hold, verify_captures, verify_quality)
from hand_capabilities_validate import Clip
from hand_equipment_grip import ShaftGrip
from hand_grip_orientation import PalmRoll, bake_held_roll
from head_support_validate import equipment_triangles
from heatsy_gltf import load


class PalmRollTests(unittest.TestCase):
    def test_projected_direction_preserves_rail_and_equipment_seat(self):
        wrist = np.eye(4)
        wrist[:3, 3] = [.3, .9, .2]
        seat = np.eye(4)
        seat[:3, 3] = [.02, .11, 0.]
        roll = PalmRoll(wrist, np.array([0., 1., 0.]), np.array([1., 0., 0.]), seat)
        angle = roll.angle_for([0., 4., 2.])
        self.assertAlmostEqual(angle, -np.pi / 2.)
        tool_world = roll.equipment_at(angle)
        result = tool_world @ np.linalg.inv(seat)
        np.testing.assert_allclose(result[:3, 3], wrist[:3, 3], atol=1e-12, rtol=0.)
        np.testing.assert_allclose(result[:3, 1], roll.forearm_axis_world, atol=1e-12, rtol=0.)
        np.testing.assert_allclose(result[:3, 0], [0., 0., 1.], atol=1e-12, rtol=0.)

    def test_refuses_palm_parallel_to_rail_and_nonfinite_roll(self):
        roll = PalmRoll(np.eye(4), np.array([0., 1., 0.]), np.array([1., 0., 0.]), np.eye(4))
        with self.assertRaisesRegex(ValueError, 'parallel'):
            roll.angle_for([0., -1., 0.])
        with self.assertRaisesRegex(ValueError, 'finite axial roll'):
            roll.equipment_at(np.nan)

    def test_clock_rejected_before_asset_use(self):
        with self.assertRaisesRegex(ValueError, 'increasing times'):
            bake_held_roll(None, None, '', [0., 1., 1.], [0., .4, .1])

    @unittest.skipUnless(BIND.is_file() and EQUIPMENT.is_file(), 'Prepared MPFB fixture required')
    def test_left_roll_keys_move_forearms_with_one_original_grip(self):
        from athlete_grip_adapter_study import PAIR, PINS
        from hand_capabilities_validate import sha

        sources = (BIND, EQUIPMENT, PAIR / 'control-0400ms.glb', PAIR / 'paired-0400ms.glb')
        if any(not path.is_file() for path in sources):
            self.skipTest('Prepared neutral left grip required')
        for path in sources:
            self.assertEqual(sha(path), PINS[path])
        shaft = ShaftGrip.from_triangles(equipment_triangles(*load(EQUIPMENT)))
        grip, seed, _, rail, _, supinated, _, _ = setup_hold(Clip(*load(BIND)), shaft, 'left-supinated')
        clip = Clip(*bake_held_roll(seed, grip, 'Dumbbell', [0., 1., 2.], [0., supinated, 0.]))
        wrist, tool = (clip.by_name[name] for name in ('wrist.L', 'Dumbbell'))
        self.assertEqual([name for name in clip.by_name if name.startswith('Dumbbell')], ['Dumbbell'])
        self.assertEqual(set(clip.tracks), {clip.by_name[joint] for joint in grip.rig.arm[:-1]})
        self.assertEqual(clip.world(0.), clip.world(2.))
        for time, angle in ((0., 0.), (1., supinated)):
            self.assertEqual(clip.local(wrist, time), seed.local(wrist, 0.))
            np.testing.assert_allclose(clip.world(time)[tool], rail.equipment_at(angle), atol=1e-6, rtol=0.)
            for joint, quat in grip.digit_rotations.items():
                np.testing.assert_array_equal(clip.local(clip.by_name[joint], time)[1], quat)


class GripEvidenceTests(unittest.TestCase):
    def test_refuses_a_browser_report_without_captures(self):
        with patch('athlete_grip_orientation.read', return_value={'screenshots': []}):
            with self.assertRaisesRegex(ValueError, 'every matched view'):
                verify_captures(Path('.'))

    def test_refuses_a_pinned_handhold_report_without_scores(self):
        glb_digest, geometry_digest = '1' * 64, '2' * 64
        quality = dict(schema='fms-handhold-shaft-wrench/1', revision=HANDHOLD, license_sha256=PINS[NOTICE],
                       geometry_sha256=geometry_digest, real_contact_forces='NOT VERIFIED',
                       upstream=QUALITY_SOURCE, cases={
                           name: dict(glb_sha256=glb_digest, scores=[], gravity_in_equipment=[0., -1., 0.])
                           for name in HOLDS})
        geometry = dict(cases={name: dict(glb_sha256=glb_digest, world_from_equipment=np.eye(4))
                               for name in HOLDS})
        with self.assertRaisesRegex(ValueError, 'sensitivity probes'):
            verify_quality(quality, geometry, geometry_digest)


if __name__ == '__main__':
    unittest.main()
