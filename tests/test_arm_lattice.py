"""Material coordinates and signed fold derivatives used by the held-arm skin."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_arm_lattice import fold_gradient, tetra_binding
from hand_axillary_support import hinge_edges, signed_gradient
from hand_collar_swivel import SwivelField
from hand_forearm_collar import COLLAR
from hand_elbow_calibration import SHOULDER
from squat_pelvis_shape import signed_angles


class ArmLatticeTests(unittest.TestCase):
    def test_material_swivel_derivative_and_independent_collar(self):
        transforms = {i:np.eye(4) for i in range(4)}
        transforms[1][0, 3] = .017
        transforms[2][1, 3] = -.011
        moving = {i:m.copy() for i, m in transforms.items()}
        moving[3][0, 3] += .006
        attrs = {'POSITION':np.array([[.04, -.1, .02], [.06, -.2, .01]]),
                 'JOINTS_0':np.array([[1, 2, 0, 0], [3, 0, 0, 0]]),
                 'WEIGHTS_0':np.array([[.4, .6, 0, 0], [1., 0, 0, 0]])}
        model = {'g':{'nodes':[{'skin':0, 'mesh':0}], 'meshes':[{'primitives':[{}]}]}, 'b':b'',
                 'world':transforms, 'clip':SimpleNamespace(by_name={SHOULDER:0, COLLAR:3}),
                 'data':{'joints':list(transforms), 'ibm':np.tile(np.eye(4), (4, 1, 1)), 'attributes':attrs}}
        field = SwivelField(model, np.array([True, False]), [1, 2], np.array([0., 1., 0.]), moving)
        fraction, tangent = np.array([.25, .8]), np.array([.2, -.3])
        points, jacobian = field.evaluate(fraction, derivative=True)
        np.testing.assert_array_equal(points[1], attrs['POSITION'][1])
        h = 1e-5
        measured = (field.evaluate(fraction+h*tangent) - field.evaluate(fraction-h*tangent))/(2*h)
        np.testing.assert_allclose(jacobian@tangent, measured.ravel(), atol=1e-11, rtol=0)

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
