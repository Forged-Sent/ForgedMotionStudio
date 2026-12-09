import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from squat_knee_bisector import posterior_weights


class KneeBisectorTests(unittest.TestCase):
    def test_third_bone_is_preserved_and_anterior_skin_stays_pinned(self):
        names = ['upperleg02.L', 'lowerleg01.L', 'upperleg02.R', 'lowerleg01.R', 'upperleg01.L']
        original_joints = np.array([[0, 1, 4, 0], [0, 1, 4, 0], [2, 3, 0, 0]], dtype='u1')
        original_mass = np.array([[.5, .375, .125, 0], [.5, .375, .125, 0], [.25, .75, 0, 0]], dtype='f4')
        data = dict(names=names, joints=list(range(len(names))), ibm=np.repeat(np.eye(4)[None], len(names), axis=0),
                    attributes=dict(POSITION=np.array([[0, 0, -.05], [0, 0, .05], [0, 0, -.05]]),
                                    JOINTS_0=original_joints, WEIGHTS_0=original_mass))
        joints, mass = posterior_weights(data, 0.)
        np.testing.assert_array_equal(joints, original_joints)
        np.testing.assert_array_equal(mass, original_mass)
        joints, mass = posterior_weights(data, 1.)
        np.testing.assert_array_equal(joints, [[0, 1, 4, 5], original_joints[1], [2, 3, 6, 0]])
        np.testing.assert_array_equal(mass[1], original_mass[1])
        self.assertEqual(mass[0, 2], original_mass[0, 2])
        np.testing.assert_allclose(mass[[0, 2], :2] + [[mass[0, 3]/2], [mass[2, 2]/2]],
                                   original_mass[[0, 2], :2], atol=3.e-8, rtol=0)
        np.testing.assert_allclose(mass.sum(1), 1., atol=6.e-8, rtol=0)
