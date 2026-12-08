"""An anisotropic scale and joint animation must survive local basis conversion."""

from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from heatsy_thigh_basis import QUARTER_TURN, local_track


class ThighBasisTests(unittest.TestCase):
    def test_thigh_and_child_compensate_off_key_with_anisotropic_scale(self):
        identity = np.eye(3)
        keys = Rotation.from_rotvec([[.2, 0., 2.9], [.4, -.8, 2.5]]).as_quat()
        translation = np.array([.02, .41, -.03])
        scale = np.array([1., .96, 1.08])

        def matrix(t, rotations, s):
            result = np.eye(4)
            result[:3, :3] = Slerp([0, 1], Rotation.from_quat(rotations))(.37).as_matrix() * s
            result[:3, 3] = t
            return result

        original = matrix(translation, keys, scale)
        basis4 = np.eye(4)
        basis4[:3, :3] = QUARTER_TURN
        for before, after, target in ((identity, QUARTER_TURN, original @ basis4),
                                      (QUARTER_TURN, identity, basis4.T @ original)):
            actual = matrix(local_track(translation, 'translation', before, after),
                            local_track(keys, 'rotation', before, after),
                            local_track(scale, 'scale', before, after))
            np.testing.assert_allclose(actual, target, rtol=0., atol=1e-14)
