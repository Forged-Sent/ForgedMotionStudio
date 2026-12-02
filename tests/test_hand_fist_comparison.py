import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_fist_comparison import export_static, static_geometry
from libhand_fist_source import POSE_JOINTS, matching_frame, read_pose


class TestIndependentFistComparison(unittest.TestCase):
    def test_pose_formats_preserve_angle_order_and_reject_duplicates(self):
        pairs = {name: (index, .1, -.2) for index, name in enumerate(POSE_JOINTS)}
        xml = '<?xml version="1.0"?><opencv_storage><hand_joints>' + ''.join(
            f'<{name}>{bend} {side} {twist}</{name}>' for name, (bend, side, twist) in pairs.items())
        yaml = '%YAML:1.0\nhand_joints:\n' + ''.join(
            f'   {name}: [ {bend}, {side},\n       {twist} ]\n' for name, (bend, side, twist) in pairs.items())
        expected = read_pose((xml + '</hand_joints></opencv_storage>').encode())
        actual = read_pose(yaml.encode())
        for name, value in pairs.items():
            np.testing.assert_array_equal(expected[name], value)
            np.testing.assert_array_equal(actual[name], value)
        with self.assertRaises(ValueError):
            read_pose((yaml + '\n   root: [ 0, 0, 0 ]').encode())

    def test_frame_retains_radial_direction_when_matching_handedness(self):
        wrist, middle = np.array([0., 0., 0.]), np.array([0., 0., 2.])
        radial, ulnar, volar = np.array([1., 0., .2]), np.array([-1., 0., -.3]), np.array([0., 1., 0.])
        left = matching_frame(wrist, middle, radial, ulnar, volar)
        right = matching_frame(wrist, middle, ulnar, radial, volar)
        mirror = left @ right.T
        np.testing.assert_allclose(mirror @ right, left, atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(mirror), -1.)
        self.assertGreater(left[:, 2] @ volar, .999999)

    def test_static_export_retains_winding_and_rejects_overwrites(self):
        positions = np.array([[.12, 0, 0], [0, .1, 0], [0, 0, 0]])
        normals = np.tile([0., 0., 1.], (3, 1))
        triangles = np.array([[0, 1, 2]])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'pose.glb'
            export_static(path, positions, normals, triangles, 'closed')
            _, parity = static_geometry(path, triangles, positions, normals)
            self.assertTrue(parity['topology_and_winding_exact'])
            self.assertLess(parity['position_error_m'], 1e-5)
            with self.assertRaises(AssertionError):
                static_geometry(path, triangles[:, ::-1], positions, normals)
            with self.assertRaises(FileExistsError):
                export_static(path, positions, normals, triangles, 'closed')
