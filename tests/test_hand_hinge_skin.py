import unittest
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_hinge_skin import hinge_surface, rounded_hinge


class HingeSkinTests(unittest.TestCase):
    def test_fillet_joins_both_rigid_rays(self):
        axis, direction = np.array([0., 0., 1.]), np.array([1., 0., 0.])
        angle, width = np.deg2rad(65.), .020
        spin = Rotation.from_rotvec(axis * angle)
        offsets = np.array([[-.040, .003, .001], [-width, .004, .002],
                            [width, .004, .002], [.040, .003, .001]])
        rounded = rounded_hinge(offsets, axis, direction, angle, width)
        np.testing.assert_allclose(rounded[:2], offsets[:2], atol=1e-14, rtol=0.)
        np.testing.assert_allclose(rounded[2:], spin.apply(offsets[2:]), atol=1e-14, rtol=0.)
        eps = 1e-7
        at_joins = np.array([-width, width])[:, None] * direction
        tangent = (rounded_hinge(at_joins + eps*direction, axis, direction, angle, width)
                   - rounded_hinge(at_joins - eps*direction, axis, direction, angle, width)) / (2*eps)
        np.testing.assert_allclose(tangent, np.array([direction, spin.apply(direction)]), atol=3e-6, rtol=0.)

    def test_a_pinned_split_vertex_excludes_its_whole_weld(self):
        rest = np.array([[0., -.002, .004], [0., -.002, .004], [.004, 0., .007], [0., .041, .003]])
        matrices = np.array([np.eye(4)]*3)
        matrices[2, 1, 3] = -.020
        skin = dict(names=('parent', 'hinge', 'tip'), ibm=matrices, joints=(4, 5, 6))
        hinge = np.eye(4)
        hinge[:3, :3] = Rotation.from_rotvec([0., 0., .9]).as_matrix()
        world = {4: np.eye(4), 5: hinge, 6: hinge @ np.linalg.inv(matrices[2])}
        weld = np.array([0, 0, 1, 2])
        support = SimpleNamespace(
            rest=rest, joints=np.tile([0, 1, 2, 0], (4, 1)),
            weights=np.array([[.5, .5, 0., 0.]]*3 + [[0., 0., 1., 0.]]),
            weld=weld, whole_welds=lambda eligible: np.bincount(weld, weights=eligible) == np.bincount(weld))
        points = (rest + rest @ hinge[:3, :3].T)*.5
        points[-1] = rest[-1] @ hinge[:3, :3].T
        revised, active = hinge_surface(skin, world, points, support, skin['names'], np.array([0]), .020, .003)
        np.testing.assert_array_equal(active, [False, False, True, False])
        np.testing.assert_array_equal(revised[~active], points[~active])
        self.assertGreater(np.linalg.norm(revised[2] - points[2]), .001)
        hinge[0, 3] = .002
        with self.assertRaisesRegex(ValueError, 'preserve the calibrated pivot'):
            hinge_surface(skin, world, points, support, skin['names'], np.array([0]), .020, .003)


if __name__ == '__main__':
    unittest.main()
