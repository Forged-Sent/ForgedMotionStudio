from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_grip_trajectory import SEATED_LIMIT, SeatedTrajectory
from hand_skin_support import COORDINATES


class SeatedTrajectoryTests(unittest.TestCase):
    def setUp(self):
        self.names = ['wrist.R', 'wrist.R', *[f'digit{i}.R' for i in range(15)]]
        self.neutral = (0., 0., 0., 1.)
        self.reference = self.clip({})
        self.fit = {'rotations_xyzw': dict.fromkeys(self.names[2:], self.neutral)}
        self.rig = SimpleNamespace(wrist='wrist.R', side='R')
        self.local_axes = [(name, np.array([0., 0., 1.])) for name in self.names]

    def clip(self, rotations):
        by_name = {name: i for i, name in enumerate(self.names)}
        return SimpleNamespace(by_name=by_name, tracks={}, local=lambda i, _: (None, rotations.get(i, self.neutral), None))

    def trajectory(self):
        with patch('hand_grip_trajectory.rotation_axes', return_value=self.local_axes):
            return SeatedTrajectory(self.reference, self.rig, self.fit)

    def test_exported_joint_quaternions_decode_to_the_same_signal(self):
        trajectory = self.trajectory()
        pose = {i: np.asarray(q, dtype='<f4') for i, q in trajectory.rotations(.19).items()}
        signal, angles = trajectory.measure(self.clip(pose), .51)
        self.assertAlmostEqual(signal, .19, places=7)
        self.assertEqual(list(angles), list(COORDINATES[2:]))
        self.assertEqual(len([x for x in angles.values() if x != 0.]), 15)

    def test_rejects_different_pose_or_extrapolation(self):
        trajectory = self.trajectory()
        with self.assertRaisesRegex(ValueError, 'outside'):
            trajectory.rotations(SEATED_LIMIT + .01)
        self.fit['rotations_xyzw']['digit0.R'] = Rotation.from_rotvec([0., .01, 0.]).as_quat()
        with self.assertRaisesRegex(ValueError, 'frozen skin'):
            self.trajectory()

    def test_rejects_a_single_off_axis_or_mismatched_joint(self):
        trajectory = self.trajectory()
        pose = trajectory.rotations(.19)
        joint = self.reference.by_name['digit0.R']
        pose[joint] = (Rotation.from_quat(pose[joint]) * Rotation.from_rotvec([0., .01, 0.])).as_quat()
        with self.assertRaisesRegex(ValueError, 'off its calibrated'):
            trajectory.measure(self.clip(pose), .6)
        pose[joint] = self.neutral
        with self.assertRaisesRegex(ValueError, 'leave the qualified'):
            trajectory.measure(self.clip(pose), .6)


if __name__ == '__main__':
    unittest.main()
