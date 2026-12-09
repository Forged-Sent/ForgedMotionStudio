"""Material coordinates and signed fold derivatives used by the held-arm skin."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_arm_lattice import fold_gradient, tetra_binding
from hand_axillary_support import hinge_edges, signed_gradient
from squat_pelvis_shape import signed_angles


class ArmLatticeTests(unittest.TestCase):
    def test_signed_fold_derivative_across_flat_hinge_and_split_seam(self):
        triangles = np.array([[0, 1, 2], [4, 5, 3]])
        weld = np.array([0, 1, 2, 3, 1, 0])
        hinges = np.array([[0, 1]])
        common = hinge_edges(triangles, weld, hinges)
        direction = np.array([[.2, .3, -.7], [0., .6, .2], [-.4, 0., .1], [.5, -.2, 0.]])[weld]
        for depth in (0., .004, -.004):
            points = np.array([[0., 0., 0.], [.02, 0., 0.], [.002, .01, 0.], [.001, -.016, depth]])[weld]
            derivative, = signed_gradient(points, triangles, hinges, common)
            predicted = np.sum(derivative*direction[triangles.ravel()])
            step = 1e-8
            plus, minus = (signed_angles(points+s*direction, triangles, hinges, common)[0] for s in (step, -step))
            self.assertAlmostEqual(predicted, (plus-minus)/(2*step), places=5)

    def test_shared_face_weights_are_continuous_and_reconstruct_rest(self):
        points = np.array([[-.25, .45, .45], [-.25, .45+1e-9, .45], [-.25, .45, .45+1e-9],
                           [0., .5, 1.], [.000000001, .5, 1.], [-.000000001, .5, 1.]])
        anchors, slots, weights = tetra_binding(points, 1.)
        np.testing.assert_allclose(np.sum(weights, axis=1), 1., atol=1e-15)
        self.assertTrue(np.all(weights >= 0))
        np.testing.assert_allclose(np.einsum('ns,nsd->nd', weights, anchors[slots]), points, atol=1e-15)
        # A scrambled scalar at each handle catches wrong tetra face diagonals
        # that would also reconstruct a linear field perfectly at rest.
        scalar = np.sin(anchors @ [2., 3., 5.])
        values = np.sum(scalar[slots]*weights, axis=1)
        np.testing.assert_allclose(values[[0, 0, 3, 3]], values[[1, 2, 4, 5]], rtol=0, atol=4e-9)

    def test_fold_gradient_on_shared_edge_matches_centered_difference(self):
        points = np.array([[0., 0., 0.], [.02, 0., .004], [.002, .01, 0.], [.001, -.016, .007]])
        tri = np.array([[0, 1, 2], [1, 0, 3]])
        direction = np.array([[.2, .3, -.7], [0., .6, .2], [-.4, 0., .1], [.5, -.2, 0.]])

        def evaluate(p):
            t = p[tri]
            cross = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
            length = np.linalg.norm(cross, axis=1)
            normals = cross/length[:, None]
            a, b = normals
            return np.arctan2(np.linalg.norm(np.cross(a, b)), a@b), normals, length

        _, normals, lengths = evaluate(points)
        grad, = fold_gradient(points, tri, normals, lengths, np.array([[0, 1]]))
        predicted = np.sum(grad * direction[tri.ravel()])
        step = 1e-7
        measured = (evaluate(points+step*direction)[0]-evaluate(points-step*direction)[0])/(2*step)
        self.assertAlmostEqual(predicted, measured, places=6)
