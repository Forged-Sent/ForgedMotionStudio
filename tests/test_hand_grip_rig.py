import copy
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, sha
from hand_grip_rig import HandRig, solve_wrist
from hand_grip_study import ATHLETE, PINS, influencing_rotations, opened_angles, snapshot
from heatsy_gltf import load


@unittest.skipUnless((ATHLETE/'open-neutral.glb').is_file(), 'Prepared wrist export required')
class GripRigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ATHLETE/'open-neutral.glb'
        if sha(path) != PINS[path]:
            raise ValueError('Unexpected MPFB hand input')
        cls.document, cls.binary = load(path)
        cls.clip = Clip(cls.document, cls.binary)
        cls.skin = body(cls.document, cls.binary)
        cls.rigs = {side: HandRig.from_skin(cls.clip, cls.skin, side) for side in ('L', 'R')}

    def test_named_wrist_and_independent_thumb_chain_match_both_inverse_binds(self):
        bind = dict(zip(self.skin['names'], np.linalg.inv(self.skin['ibm'].astype(float)), strict=True))
        for side, rig in self.rigs.items():
            self.assertEqual(rig.wrist, 'wrist.' + side)
            self.assertEqual(rig.joints[rig.wrist]['parent'], 'lowerarm02.' + side)
            self.assertEqual(rig.joints[rig.chains['thumb'][0]]['parent'], rig.wrist)
            self.assertEqual(rig.joints[rig.chains['index'][0]]['parent'], 'metacarpal1.' + side)
            self.assertGreater(np.linalg.norm(rig.pivot('metacarpal1.' + side)), .035)
            for name, entry in rig.joints.items():
                np.testing.assert_allclose(bind[rig.wrist] @ entry['wrist_from_joint'], bind[name], atol=1e-10)
        changed = copy.deepcopy(self.document)
        for name in ('wrist.L', 'metacarpal1.L'):
            i = self.clip.by_name[name]
            other = 'metacarpal1.L' if name == 'wrist.L' else 'wrist.L'
            changed['nodes'][i]['name'] = other
        with self.assertRaisesRegex(ValueError, 'Expected MPFB skin joint wrist.L'):
            HandRig.from_skin(Clip(changed, self.binary), body(changed, self.binary), 'L')

    def test_reachable_target_keeps_neutral_local_wrist_and_forearm_lengths(self):
        clip, rig = self.clip, self.rigs['R']
        world = clip.world(0.)
        before = np.array([world[clip.by_name[n]] for n in rig.arm])
        position = before[-1, :3, 3] + [-.037, .027, .009]
        result = solve_wrist(clip, world, rig, position, [0., 0., 1.], before[1, :3, 3])
        self.assertEqual(result.status, 'REACHABLE', result.reason)
        after_world = Clip(snapshot(clip, result.rotations), self.binary).world(0.)
        after = np.array([after_world[clip.by_name[n]] for n in rig.arm])
        np.testing.assert_allclose(after[-1, :3, 3], position, rtol=0, atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(np.diff(after[:, :3, 3], axis=0), axis=1),
                                   np.linalg.norm(np.diff(before[:, :3, 3], axis=0), axis=1), rtol=0, atol=1e-6)
        np.testing.assert_allclose(result.rotations[rig.wrist], rig.wrist_rest.as_quat(), rtol=0, atol=1e-12)
        blocked = solve_wrist(clip, world, rig, position + [0., -1., 0.], [0., 0., 1.], before[1, :3, 3])
        self.assertEqual((blocked.status, blocked.rotations), ('UNREACHABLE', {}))

    def test_digit_conversion_carries_calibrated_axis_and_rejects_extra_input(self):
        rig = self.rigs['L']
        angles = opened_angles(rig)
        name = rig.chains['middle'][1]
        delta = rig.joints[name]['neutral'].inv() * Rotation.from_quat(rig.rotations(angles)[name])
        axis = rig.joints[name]['wrist_from_joint'][:3, :3] @ delta.as_rotvec()
        target = np.asarray(rig.fingers['middle']['dofs'][1][0]['axis']) * angles[name][0]
        np.testing.assert_allclose(axis, target, rtol=0, atol=1e-7)
        with self.assertRaisesRegex(ValueError, 'Wrong Handhold joint names'):
            rig.rotations({**angles, 'metacarpal1.L': [0.]})

    def test_palm_guard_recovers_active_mixed_influences(self):
        rig = self.rigs['R']
        active = opened_angles(rig)
        self.assertEqual(influencing_rotations(self.skin, rig, {21791}, active),
                         ['finger2-1.R', 'finger3-1.R'])


if __name__ == '__main__':
    unittest.main()
