"""Regression coverage for the isolated movement gates and portable channels."""

from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_grip_motion import ARCHIVE, GripMotion, KEYS, REGIONS, SAMPLE_TIMES, corridor, counts, crossing_ids, phase
from hand_lab_validate import LabClip


class GripMotionEnvelopeTests(unittest.TestCase):
    def test_quarter_degree_corridor_opens_and_returns_with_a_hold(self):
        self.assertEqual([corridor(phase(t)) for t in (0., .125, 1.875, 2.)], [(0., 1.)]*4)
        self.assertEqual(corridor(phase(1.)), (-.25, .975))
        self.assertEqual([phase(t) for t in KEYS], [phase(2.-t) for t in KEYS])
        self.assertGreater(len(set(SAMPLE_TIMES)-set(KEYS)), 100)
        with self.assertRaises(ValueError):
            corridor(1.001)

    def test_proper_crossing_preserves_the_original_triangle_ids(self):
        shaft = np.array([[[0., 0., 0.], [0., 1., 0.], [0., 0., 1.]]])
        hand = np.array([[-.001, .2, .3], [.001, .3, .3], [.001, .3, .4], [.002, .2, .3]])
        self.assertEqual(crossing_ids(hand, np.array([[1, 2, 3], [0, 1, 2]]), shaft), [(1, 0)])


@unittest.skipUnless((ARCHIVE/'index-candidate.glb').is_file(), 'Reviewed local grip fixture not installed')
class GripMotionFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = GripMotion()

    def test_export_decodes_four_weights_and_retains_the_static_contact_at_peak(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'motion.glb'
            self.study.append_motion(path)
            clip = LabClip(path)
            self.assertEqual(clip.values.shape, (len(KEYS), 4))
            np.testing.assert_array_equal(clip.values[:, :3], np.ones((len(KEYS), 3)))
            np.testing.assert_array_equal(clip.posed(0.), clip.posed(2.))
            moved = clip.posed(1.)
            self.assertGreater(np.linalg.norm(moved - clip.posed(0.), axis=1).max(), .0002)
            world = {i:np.asarray(mat) for i, mat in clip.clip.world(1.).items()}
            metrics = self.study.measure(moved, world)
            self.assertEqual(counts(metrics), REGIONS)
            self.assertTrue(metrics['passed'])
            self.assertEqual(metrics['wrist_forearm_world_change'], 0.)

    def test_index_pip_failure_has_exact_triangle_witnesses(self):
        _, world, points = self.study.pose('pip', .25)
        metrics = self.study.measure(points, world)
        events = metrics['failures']['proper_crossing_pairs']
        self.assertEqual(len(events), 5)
        self.assertEqual(len({(r['body_face'], r['equipment_face']) for r in events}), 5)
        self.assertEqual(metrics['penetration_m'], 0.)
        self.assertFalse(metrics['passed'])
