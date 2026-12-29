"""Keep a split-roll study separate from the two pinned diagnostic parents."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import load
from motion_clip_forearm import redistribute, study
from motion_clip_rig import CanonicalRig, bind_body
from motion_clips import OUTPUT


class ForearmTests(unittest.TestCase):
    def test_offset_pivot_needs_swing_and_wrist_counterturn(self):
        neutral = Rotation.from_quat([[0., 0., 0., 1.]])
        current = Rotation.from_rotvec([[0., .01, 0.]])
        hand = Rotation.from_rotvec([[1., 0., .2]])
        upper = np.array([.008, .14, 0.])
        lower = np.array([-.008, .14, 0.])
        target = current.apply(upper + lower)
        self.assertGreater(np.linalg.norm(upper + current.apply(lower) - target), 1e-5)
        distal, wrist, record = redistribute(neutral, current, hand, Rotation.identity(), upper, lower)
        np.testing.assert_allclose(upper + distal.apply(lower), target, atol=1e-12)
        np.testing.assert_allclose((distal*wrist).as_matrix(), (current*hand).as_matrix(), atol=1e-12)
        self.assertLess(record['radial_error_m'], 1e-12)

    def test_cannot_force_unreachable_wrist(self):
        neutral = Rotation.from_quat([[0., 0., 0., 1.]])
        with self.assertRaisesRegex(ValueError, 'preserve wrist'):
            redistribute(neutral, Rotation.from_rotvec([[.2, 0., 0.]]), neutral, Rotation.identity(),
                         np.array([0., .14, 0.]), np.array([0., .14, 0.]))


@unittest.skipUnless(all((OUTPUT / run / 'push-up/diagnostic.glb').is_file()
                         for run in ('c4-20261215', 'c5-20261215')), 'Local planted parents unavailable')
class SplitExportTests(unittest.TestCase):
    def test_swapped_parents_refused_before_export(self):
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            with patch('motion_clip_forearm.directory',
                       side_effect=lambda name: Path(tmp) if name == 'trial' else OUTPUT / name):
                with self.assertRaisesRegex(ValueError, 'Unexpected GLB bytes'):
                    study('trial', 'c5-20261215', 'c4-20261215', 'push-up')
                self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_actual_wrist_and_elbow_controls(self):
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            with patch('motion_clip_forearm.directory',
                       side_effect=lambda name: Path(tmp) if name == 'trial' else OUTPUT / name):
                study('trial', 'c4-20261215', 'c5-20261215', 'push-up')
                g, b = load(Path(tmp) / 'push-up/diagnostic.glb')
        clip, mesh = Clip(g, b), body(g, b)
        self.assertFalse(g['asset']['extras']['diagnostic']['movement_approved'])
        rig = CanonicalRig(*bind_body())
        points = posed_vertices(mesh, clip.world(.75))
        for p, q in [(5265, 59961), (16019, 66502), (5759, 22853), (16511, 42769)]:
            length = np.linalg.norm(points[p]-points[q]) / np.linalg.norm(rig.bind.points[p]-rig.bind.points[q])
            self.assertTrue(.5 <= length <= 2)
        for side in 'LR':
            self.assertIn('rotation', clip.tracks[clip.by_name['lowerarm02.' + side]])
        np.testing.assert_array_equal(posed_vertices(mesh, clip.world(0)),
                                      posed_vertices(mesh, clip.world(clip.duration)))
