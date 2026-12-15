"""Geometry contracts for the static one-hand placement experiment."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_rigid_placement import (connected_contact_faces, feasible_shifts,
                                  patch_samples, projected_hull_gap)


class RigidPlacementGeometry(unittest.TestCase):
    def setUp(self):
        self.part = dict(left=-1., right=1., radius=np.sqrt(2.),
                         radial_normals=np.array([[1., 0.], [0., 1.], [-1., 0.], [0., -1.]]),
                         radial_offsets=np.ones(4))

    def test_clearance_and_penetration_change_axial_intervals_in_opposite_directions(self):
        points = np.array([[0., 0., 0.], [1., 3., 0.]])
        self.assertEqual(feasible_shifts(points, [self.part], (-3., 3.)), [(-3., -1.), (1., 3.)])
        self.assertEqual(feasible_shifts(points, [self.part], (-3., 3.), clearance=.1),
                         [(-3., -1.1), (1.1, 3.)])
        self.assertEqual(feasible_shifts(points, [self.part], (-3., 3.), depth=.25),
                         [(-3., -.75), (.75, 3.)])
        self.assertEqual(feasible_shifts(points, [self.part], (-3., 3.), depth=1.01), [(-3., 3.)])

    def test_roll_and_transverse_clearance_proof_uses_only_the_inscribed_circle(self):
        near = np.array([[0., .8, 0.]])
        self.assertEqual(feasible_shifts(near, [self.part], (-.5, .5), depth=.1, roll_allowance=0.), [])
        self.assertEqual(feasible_shifts(near, [self.part], (-.5, .5), depth=.1, roll_allowance=.15),
                         [(-.5, .5)])
        corner = np.array([[0., .8, .8]])
        self.assertEqual(feasible_shifts(corner, [self.part], (-.5, .5)), [])
        self.assertEqual(feasible_shifts(corner, [self.part], (-.5, .5), roll_allowance=0.), [(-.5, .5)])

    def test_projected_hulls_ignore_axial_separation(self):
        one = np.array([[[3., 0., 0.], [7., 1., 0.], [3., 0., 1.]]])
        two = one + np.array([20., 2., 0.])
        self.assertAlmostEqual(projected_hull_gap(one, two, np.eye(3)), 1.)

    def test_patch_corners_are_clamped_at_the_exposed_barrel(self):
        barrel = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
        patch = np.array([[[0., 1.002, -.1], [.1, 1.002, 0.], [1.003, 1.002, .1]]])
        distances, opposition, exposed = patch_samples(patch, np.array([[0., -1., 0.]]), barrel, 1.)
        np.testing.assert_allclose(distances[0], [.002, .002, np.hypot(.002, .003), .002])
        np.testing.assert_allclose(opposition, -1.)
        self.assertEqual(exposed[0].tolist(), [True, True, False, True])

    def test_patch_connects_welded_edges_and_excludes_vertex_only_neighbors(self):
        faces = np.array([[0, 1, 2], [0, 3, 4], [5, 6, 7], [7, 6, 8]])
        weld = np.array([0, 1, 2, 3, 4, 0, 1, 7, 8])
        groups = connected_contact_faces(faces, weld, np.ones(len(faces), dtype=bool))
        self.assertEqual(groups, [[0, 2, 3], [1]])
