"""The static proof must cover intervals and admit unknown directions honestly."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_index_feasibility import angular_range, certify_flexion, distal_reach


class StaticIndexReach(unittest.TestCase):
    def test_angular_extrema_between_endpoints_and_across_wrap(self):
        coefficients = np.array([[3., 4.], [0., 2.], [2., 0.]])
        minimum, maximum = angular_range(coefficients, 1., 6.5)
        np.testing.assert_allclose(minimum, [1., 2.], atol=1e-12)
        np.testing.assert_allclose(maximum, [5., 6.], atol=1e-12)

    def test_feasible_reach_intervals_require_a_deformation_witness(self):
        axis = np.array([0., 0., 1.])
        forward = np.array([1., 0., 0.])
        edges = np.array([[7, 12]])
        moving = np.array([[.04, 0., 0.]])
        result = certify_flexion(axis, .03 * forward, forward, -.0294, edges,
                                 np.array([.12]), moving, moving, 15., 0.)
        self.assertTrue(result['excluded'])
        self.assertGreater(result['counts']['compression'], 0)
        self.assertGreater(result['counts']['reach'], 0)
        intervals = [row['delta_degrees'] for row in result['intervals']]
        self.assertEqual((intervals[0][0], intervals[-1][1]), (-180., 180.))
        self.assertEqual([a[1] for a in intervals[:-1]], [a[0] for a in intervals[1:]])
        self.assertTrue(all(row['edge'] == [7, 12] and row['ratio_upper'] < .5
                            for row in result['intervals'] if row['reason'] == 'compression'))

    def test_possible_pose_is_unresolved_when_no_edge_can_exclude_it(self):
        axis = np.array([0., 0., 1.])
        forward = np.array([1., 0., 0.])
        moving = np.array([[.04, 0., 0.]])
        result = certify_flexion(axis, .03 * forward, forward, -.0294, np.array([[7, 12]]),
                                 np.array([.04]), np.zeros_like(moving), moving, 0., 0.)
        self.assertFalse(result['excluded'])
        self.assertGreater(result['counts']['unresolved'], 0)

    def test_distal_ball_covers_the_weighted_point_with_joint_scale(self):
        data = dict(attributes=dict(POSITION=np.array([[.01, 0., 0.]]),
                                    JOINTS_0=np.array([[1, 2, 0, 0]]),
                                    WEIGHTS_0=np.array([[.2, .8, 0., 0.]])),
                    ibm=np.repeat(np.eye(4)[None], 3, axis=0))
        local = np.repeat(np.eye(4)[None], 3, axis=0)
        local[2, 0, 0], local[2, 0, 3] = 2, .025
        bound = distal_reach(data, [0], [0, 1, 2], np.eye(3), local)
        self.assertAlmostEqual(bound, .2 * .01 + .8 * (.025 + .02), places=6)
        data['attributes']['JOINTS_0'][0, 0] = 0
        with self.assertRaisesRegex(ValueError, 'Unexpected pad influences'):
            distal_reach(data, [0], [0, 1, 2], np.eye(3), local)
