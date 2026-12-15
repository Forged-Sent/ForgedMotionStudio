"""Regression checks for the palm frame and the articulated transport evidence."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities import digest
from hand_cycle_validate import measure_deformation
from hand_grip_transport import PINS, PRIOR, PalmAttachment, TransportStudy, passing_prefix, skin_groups


class PalmAttachmentTests(unittest.TestCase):
    def test_fixed_local_palm_and_equipment_frames_follow_the_wrist(self):
        wrist = np.eye(4)
        palm, equipment = wrist.copy(), wrist.copy()
        palm[:3, 3] = [.02, .015, .06]
        equipment[:3, 3] = [.025, .04, .09]
        attachment = PalmAttachment.bind(wrist, palm, equipment)
        current = wrist.copy()
        current[:3, :3] = Rotation.from_euler('x', 20, degrees=True).as_matrix()
        current[:3, 3] = [.1, .5, -.2]
        scaled = current.copy()
        scaled[:3, :3] *= [1.02, .98, 1.]
        np.testing.assert_allclose(attachment.world_palm(scaled), current @ palm, atol=1e-12)
        np.testing.assert_allclose(attachment.world_equipment(scaled), current @ equipment, atol=1e-12)

    def test_zero_weight_joint_slots_cannot_change_crossing_groups(self):
        tri = np.array([[0, 1, 2], [3, 4, 5], [0, 3, 6], [3, 4, 6]])
        joints = np.array([[0, 1]]*3 + [[1, 0]]*4)
        weights = np.array([[1., 0.]]*6 + [[.5, .5]])
        groups = skin_groups(tri, joints, weights, {1})
        self.assertEqual([g.tolist() for g in groups], [[0], [1], [2, 3]])

    def test_sampled_interval_ends_at_first_failed_pose(self):
        rows = [dict(offset_degrees=angle, passed=flag) for angle, flag in ((0., True), (1., True), (5., False), (10., True))]
        self.assertEqual(passing_prefix(rows, 'passed'), 1.)
        self.assertIsNone(passing_prefix(rows[2:], 'passed'))


@unittest.skipUnless((PRIOR/'control.glb').is_file(), 'Reviewed MPFB transport fixture not installed')
class TransportFixtureTests(unittest.TestCase):
    def test_static_round_trip_and_loaded_elbow_deformation_remain_distinct(self):
        study = TransportStudy()
        with TemporaryDirectory() as temp:
            path = Path(temp)/'pose.glb'
            static = study.export_sample(path, 0.)
            self.assertEqual(digest(path), PINS['control.glb'])
            pose = study.export_sample(path, 20.)
        elbow = study.elbow
        np.testing.assert_array_equal(static['world'][elbow][:3, 3], pose['world'][elbow][:3, 3])
        wrist = np.linalg.norm(static['world'][study.wrist][:3, 3] - pose['world'][study.wrist][:3, 3])
        self.assertGreater(wrist, .08)
        moved = study.grip.study.local(pose['posed'], pose['world'][study.equipment])
        for pad in study.contact_ids.values():
            np.testing.assert_allclose(moved[pad], study.grip.control_local[pad], atol=1e-7, rtol=0)
        held = measure_deformation(static['posed'], study.transition)
        flexed = measure_deformation(pose['posed'], study.transition)
        self.assertEqual(held['triangles_below_tenth_area'], 0)
        self.assertGreater(flexed['triangles_below_tenth_area'], 0)
        self.assertGreater(flexed['below_half'], held['below_half'])
