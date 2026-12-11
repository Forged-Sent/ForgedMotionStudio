import unittest
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, sha
from hand_equipment_grip import ShaftGrip, proper
from hand_grip_adapter import solve_equipment_target
from hand_grip_rig import HandRig
from hand_grip_study import ATHLETE, EQUIPMENT, PINS, snapshot
from hand_rigid_placement import triangle_normals
from hand_shaft_contact import ShaftWall
from head_support_validate import equipment_triangles
from heatsy_gltf import load


class ShaftWallTests(unittest.TestCase):
    def setUp(self):
        quad = np.array([[-.02, -.02, 0.], [.02, -.02, 0.], [.02, .02, 0.], [-.02, .02, 0.]])
        self.faces = quad[[[0, 1, 2], [0, 2, 3]]]
        self.normals = triangle_normals(self.faces)[0]
        self.wall = ShaftWall(self.faces, np.array([80, 84]), self.normals, (-.010, .010))
        self.verts = np.array([[-.004, -.004, .001], [.004, -.004, .001], [.004, .004, .001],
                               [-.004, .004, .001], [0., 0., .001]])
        self.tri = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])

    def measure(self, shape, faces, weld):
        return self.wall.patch(shape, faces, np.arange(len(faces)), np.asarray(weld), .002)

    def test_welded_faces_use_original_wall_points_and_normals(self):
        points = np.vstack((self.verts, self.verts[4]))
        faces = self.tri.copy()
        faces[::2, 1] = 5
        patch = self.measure(points, faces, [0, 1, 2, 3, 4, 4])
        self.assertTrue(patch['passed'])
        self.assertEqual(patch['patch_faces'], [0, 1, 2, 3])
        witness = patch['least_opposed_sample']
        self.assertIn(witness['equipment_face_index'], (80, 84))
        self.assertEqual(witness['normal_dot'], -1.)
        self.assertAlmostEqual(witness['gap_m'], .001)
        self.assertEqual(witness['equipment_point'][2], 0.)

    def test_rejects_backface_and_hidden_shaft(self):
        for points, faces in ((self.verts, self.tri[:, ::-1]),
                              (self.verts + [.015, 0., 0.], self.tri)):
            with self.subTest(points=points.tolist()):
                patch = self.measure(points, faces, np.arange(len(points)))
                self.assertAlmostEqual(patch['closest']['gap_m'], .001)
                self.assertFalse(patch['passed'])
                self.assertEqual(patch['patch_faces'], [])

    def test_duplicate_triangles_cannot_inflate_patch(self):
        patch = self.measure(self.verts, np.repeat(self.tri[:1], 3, axis=0), np.arange(len(self.verts)))
        self.assertFalse(patch['passed'])
        self.assertEqual(patch['patch_faces'], [0])


@unittest.skipUnless((ATHLETE / 'open-neutral.glb').is_file(), 'Prepared MPFB calibration fixture required')
class GripReachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ATHLETE / 'open-neutral.glb'
        if sha(path) != PINS[path]:
            raise ValueError('Unexpected MPFB calibration fixture')
        source = Clip(*load(path))
        cls.seed = Clip(snapshot(source, {}), source.blob)
        cls.skin = body(source.gltf, source.blob)
        cls.rigs = [HandRig.from_skin(source, cls.skin, side) for side in ('L', 'R')]

    def test_rigid_rotated_equipment_target_reached_on_both_sides(self):
        world = self.seed.world(0.)
        for rig in self.rigs:
            with self.subTest(side=rig.side):
                wrist = proper(world[self.seed.by_name[rig.wrist]])
                shoulder = np.asarray(world[self.seed.by_name[rig.arm[0]]])[:3, 3]
                seat = np.eye(4)
                seat[:3, 3] = [0., .11, .004]
                seat[:3, :3] = Rotation.from_rotvec([.30, .10, -.09]).as_matrix()
                orbit = np.eye(4)
                orbit[:3, :3] = Rotation.from_rotvec([.04, -.08, .05]).as_matrix()
                orbit[:3, 3] = shoulder - orbit[:3, :3] @ shoulder
                result = solve_equipment_target(self.seed, rig, orbit @ wrist @ seat, seat)
                self.assertEqual(result.status, 'REACHABLE', result.reason)
                self.assertEqual(set(result.rotations), set(rig.arm[:-1]))
                np.testing.assert_allclose(result.wrist_world, orbit @ wrist, rtol=0, atol=1e-6)
                self.assertGreater(np.linalg.norm(result.wrist_world[:3, 3] - wrist[:3, 3]), .020)

    def test_wrong_orientation_at_reachable_position_has_no_rotations(self):
        rig = self.rigs[1]
        wrist = proper(self.seed.world(0.)[self.seed.by_name[rig.wrist]])
        reached = solve_equipment_target(self.seed, rig, wrist, np.eye(4))
        self.assertEqual(reached.status, 'REACHABLE', reached.reason)
        wrist[:3, :3] = Rotation.from_rotvec([.65, 0., 0.]).as_matrix() @ wrist[:3, :3]
        blocked = solve_equipment_target(self.seed, rig, wrist, np.eye(4))
        self.assertEqual((blocked.status, blocked.rotations), ('UNREACHABLE', {}))
        self.assertGreater(blocked.measurements['upper_length_error_m'], .02)

    def test_export_refuses_stale_reach_after_shoulder_moves(self):
        from athlete_grip_adapter_study import RIGHT, PINS as STUDY_PINS, STATIONS, assets, target

        files = (RIGHT / 'control.glb', RIGHT / 'supinated.glb', EQUIPMENT)
        if not all(path.is_file() for path in files):
            self.skipTest('Registered right held grip required')
        for path in files:
            self.assertEqual(sha(path), STUDY_PINS[path])
        shaft = ShaftGrip.from_triangles(equipment_triangles(*load(EQUIPMENT)))
        spec = STATIONS[1]
        rest = Clip(*load(ATHLETE / 'open-neutral.glb'))
        grip, seed, _ = assets(rest, shaft, spec)
        goal, _ = target(seed, grip, spec)
        solution = grip.place(seed, 'Dumbbell', goal)
        self.assertEqual(solution.status, 'REACHABLE', solution.reason)
        grip.export(seed, 'Dumbbell', solution, seated=True)

        changed = deepcopy(seed.gltf)
        shoulder = changed['nodes'][seed.by_name['upperarm01.R']]
        shoulder['translation'][1] += .050
        displaced = Clip(changed, seed.blob)
        self.assertEqual(grip.place(displaced, 'Dumbbell', goal).status, 'UNREACHABLE')
        with self.assertRaisesRegex(ValueError, 'no longer reaches'):
            grip.export(displaced, 'Dumbbell', solution, seated=True)


if __name__ == '__main__':
    unittest.main()
