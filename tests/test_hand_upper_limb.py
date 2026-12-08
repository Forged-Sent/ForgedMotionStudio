"""Independent plane intersections, material projection and fixed-target rig mechanics."""

from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_elbow_recovery import joint_world, write_world_rotation
from hand_grip_transport import rigid_frame
from hand_upper_limb_reference import interval_crossings, reference_edges
from hand_upper_limb_support import CHAIN, CHECKPOINT, fixed_distal_support, load_checkpoint, unit


class UpperLimbGeometryTests(unittest.TestCase):
    def test_plane_line_intervals_discriminate_overlap_and_nearby_separated_sheet(self):
        # Both vertical triangles straddle the horizontal plane. Only one line
        # segment overlaps the horizontal triangle's interior.
        a = np.array([[0., 0., 0.], [.02, 0., 0.], [0., .02, 0.]])
        b = np.array([[.004, .002, -.002], [.004, .002, .002], [.004, .008, .002]])
        mesh = np.vstack((a, b, b+[0, .017, 0], a+[0, 0, .0001]))
        pairs = np.array([[0, 1], [0, 2], [0, 3]])
        self.assertEqual(interval_crossings(mesh, np.arange(12).reshape(-1, 3), pairs), [[0, 1]])

    def test_material_reference_has_zero_residual_under_rigid_motion_with_pinned_corner(self):
        bind = np.array([[.01, .02, .03], [.02, .04, .04], [.015, .01, .06]])
        held = Rotation.from_rotvec([.7, -.5, .2]).apply(bind)+[.3, -.1, .6]
        matrix, target = reference_edges(bind, held, np.array([[0, 1, 2]]), np.array([-1, 0, 1]), 2)
        np.testing.assert_allclose(target, 0., atol=1e-12)
        self.assertEqual(matrix.shape, (3, 2))


@unittest.skipUnless((CHECKPOINT/'witnesses.json').exists(), 'Local held checkpoint unavailable')
class UpperLimbRigTests(unittest.TestCase):
    def test_finite_chord_predictions_on_real_gltf_hierarchy(self):
        case, _, witnesses = load_checkpoint()
        study = SimpleNamespace(base=case, names=case['clip'].by_name)
        report = fixed_distal_support(case, witnesses)
        self.assertEqual(report['distal_constraint_rank'], 6)
        self.assertLess(report['tangent_common_progress']['both'], .000001)
        elbow = study.names['lowerarm01.L']
        modes = list(report['finite_distal_chords'])
        # A wrist lock also admits trunk rotation. Check why those modes were
        # excluded from the local architecture even though the wrist stays put.
        neck_travel_mm = {'spine02': 37.00685, 'spine01': 20.36594, 'breast.L': 0.}
        for name, elbow_travel in [('spine02', 11.87217), ('spine01', 12.26144), ('breast.L', 0.)]:
            distal = case['world'][study.names[CHAIN[-1]]][:3, 3]
            axis = unit(distal-case['world'][study.names[name]][:3, 3])
            modes.append(dict(root=name, end=CHAIN[-1], axis_world=axis,
                              elbow_travel_at_6deg_mm=elbow_travel))
        for mode in modes:
            doc = deepcopy(case['g'])
            rot = Rotation.from_rotvec(np.array(mode['axis_world'])*np.deg2rad(6))
            for joint, adjustment in ((mode['root'], rot), (mode['end'], Rotation.identity())):
                base = rigid_frame(case['world'][study.names[joint]])
                write_world_rotation(study, doc, joint, adjustment*Rotation.from_matrix(base[:3, :3]))
            world = joint_world(doc, case['b'])
            for name in (mode['end'], 'wrist.L', 'finger2-3.L', 'Dumbbell'):
                i = study.names[name]
                np.testing.assert_allclose(world[i], case['world'][i], rtol=0., atol=1e-6)
            distance = np.linalg.norm(world[elbow][:3, 3]-case['world'][elbow][:3, 3])
            self.assertAlmostEqual(1000*distance, mode['elbow_travel_at_6deg_mm'], delta=.001)
            neck = study.names['neck01']
            neck_distance = np.linalg.norm(world[neck][:3, 3]-case['world'][neck][:3, 3])
            self.assertAlmostEqual(1000*neck_distance, neck_travel_mm.get(mode['root'], 0.), delta=.001)
