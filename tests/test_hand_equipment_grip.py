from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip
from hand_equipment_grip import RegisteredSurface, ShaftGrip, equipment_triangles_at, proper
from hand_grip_study import EQUIPMENT, PINS
from hand_capabilities_validate import sha
from heatsy_gltf import load


def skin(side, vertices, faces):
    joints = np.zeros((len(vertices), 4), dtype=int)
    weights = np.zeros_like(joints, dtype=float)
    weights[:, 0] = 1.
    return dict(names=['wrist.' + side], tri=faces, attributes={
        'POSITION': vertices, 'JOINTS_0': joints, 'WEIGHTS_0': weights})


class GripRegistrationTests(unittest.TestCase):
    def setUp(self):
        # Two adjoining faces use separate exported vertices at one seam.
        self.rest = np.array([[.1, .1, .1], [.1, .12, .1], [.12, .1, .1],
                              [.1, .1, .1], [.1, .12, .12]])
        self.faces = np.array([[0, 1, 2], [3, 2, 4]])
        self.mirror = np.diag([-1., 1., 1., 1.])
        self.mirror[1, 3] = -.004
        self.donor = SimpleNamespace(tracks={})
        self.source = skin('L', self.rest, self.faces)
        self.reflected = self.rest @ self.mirror[:3, :3] + self.mirror[:3, 3]
        self.order = np.array([4, 0, 2, 1, 3])
        self.target_faces = np.argsort(self.order)[self.faces[:, [2, 1, 0]]]

    def register(self, target, donor_points=None):
        return RegisteredSurface.bind(self.donor, self.source, self.rest if donor_points is None else donor_points,
                                      'L', target, 'R', self.mirror)

    def test_mirror_maps_reordered_exports_and_uv_splits(self):
        target = skin('R', self.reflected[self.order], self.target_faces)
        result = self.register(target)
        self.assertEqual(result.correspondence['welds'], 4)
        self.assertEqual(result.correspondence['faces'], 2)
        np.testing.assert_allclose(self.rest[result.source_rows], self.rest[self.order[result.target_rows]])

    def test_registration_rejects_same_winding_and_changed_landmark(self):
        vertices = self.reflected[self.order]
        with self.assertRaisesRegex(ValueError, 'topology or winding'):
            self.register(skin('R', vertices, self.target_faces[:, [2, 1, 0]]))
        vertices[0, 2] += .001
        with self.assertRaisesRegex(ValueError, 'unique welded rest correspondence'):
            self.register(skin('R', vertices, self.target_faces))

    def test_registration_rejects_an_open_source_seam(self):
        split = self.rest.copy()
        split[3, 2] += .001
        with self.assertRaisesRegex(ValueError, 'separated seam'):
            self.register(skin('R', self.reflected[self.order], self.target_faces), split)

    def test_wrist_matrix_rejects_nonrigid_placement(self):
        with self.assertRaises(ValueError):
            proper(np.diag([1.02, 1., 1., 1.]))


@unittest.skipUnless(EQUIPMENT.is_file(), 'Local catalog dumbbell required')
class ExactShaftTests(unittest.TestCase):
    def test_catalog_shaft_uses_real_lateral_faces_and_distinct_heads(self):
        self.assertEqual(sha(EQUIPMENT), PINS[EQUIPMENT])
        asset = Clip(*load(EQUIPMENT))
        triangles = equipment_triangles_at(asset, 'Dumbbell')
        geometry = ShaftGrip.from_triangles(triangles)
        self.assertEqual(len(geometry.shaft_ids), 48)
        self.assertAlmostEqual(geometry.exposed_half_m, .0705, places=7)
        np.testing.assert_array_equal(geometry.mirror(), np.diag([-1., 1., 1., 1.]))
        enlarged = ShaftGrip.from_triangles(triangles * 1.02)
        with self.assertRaisesRegex(ValueError, 'Embedded equipment differs'):
            enlarged.check_mesh(asset, 'Dumbbell')


if __name__ == '__main__':
    unittest.main()
