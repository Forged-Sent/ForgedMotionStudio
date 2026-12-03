"""Acceptance and constrained fitting contracts for the static grip probe."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_transverse_grip import connected_patch, shaft_faces, solve_bounded


class TransverseGripTests(unittest.TestCase):
    def test_closer_sample_cannot_displace_a_feasible_nonpenetrating_iterate(self):
        def score(angles):
            x = angles[0]
            return (x - 3.)**2, np.array([1. - x])
        chosen, report = solve_bounded(score, np.array([4.]), [(0., 5.)], 40)
        self.assertAlmostEqual(chosen[0], 1., places=6)
        self.assertGreaterEqual(report['selected_optimizer_constraints'][0], -1e-7)

    def test_infeasible_fit_keeps_violation_explicit(self):
        def score(angles):
            x = angles[0]
            return x*x, np.array([2. - abs(x - 4.)])
        chosen, report = solve_bounded(score, np.array([0.]), [(0., 1.)], 20)
        self.assertAlmostEqual(chosen[0], 1., places=6)
        self.assertLess(report['selected_optimizer_constraints'][0], 0.)

    def test_nearby_wrong_normal_cannot_form_a_contact_patch(self):
        points = np.array([[0, 1.001, 0], [.02, 1.001, 0], [.02, 1.001, .02],
                           [0, 1.001, .02], [0, 1.001, .04]])
        faces = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]])
        polygon = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
        args = (np.arange(3), np.arange(len(points)), points, points, polygon, .07, .002)
        accepted = connected_patch(faces, *args)
        rejected = connected_patch(faces[:, ::-1], *args)
        self.assertTrue(accepted['passed'])
        self.assertAlmostEqual(accepted['patch_maximum_m'], .001)
        self.assertFalse(rejected['passed'])
        self.assertEqual(rejected['patch_faces'], [])

    def test_lateral_shaft_excludes_caps_and_head_faces(self):
        triangles = np.array([[[.07, 0, 0], [-.07, 0, 0], [.07, .01, 0]],
                              [[.075, 0, 0], [.075, .01, 0], [.075, 0, .01]],
                              [[.07, 0, 0], [.12, 0, 0], [.07, .03, 0]]])
        self.assertEqual(shaft_faces(triangles).tolist(), [0])
