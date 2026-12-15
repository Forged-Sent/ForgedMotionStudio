import sys
from pathlib import Path
import unittest

import numpy as np
from scipy.interpolate import RBFInterpolator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from athlete_hand_surface import PARENT, articulation, asynchronous, hand_time
from hand_capabilities_validate import body, Clip, load
from hand_collision_candidates import incident_pairs
from hand_skin_basis import CorrectiveGroup, compress
from hand_skin_compact import weights_in_unit_interval
from hand_skin_support import COORDINATES, HandSkinSupport


class HandSkinBasisTests(unittest.TestCase):
    def test_incident_sphere_culling_keeps_pairs_across_different_triangle_sizes(self):
        triangles = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]],
                              [[.39, .4, -.1], [.4, .39, .1], [.41, .4, .1]],
                              [[0., 0., 5.], [1., 0., 5.], [0., 1., 5.]],
                              [[.2, .1, -1.], [.3, .2, 1.], [.2, .3, 1.]]])
        np.testing.assert_array_equal(incident_pairs(triangles, [np.array([0])]), [[0, 1], [0, 3]])
        np.testing.assert_array_equal(incident_pairs(triangles, [np.array([0]), np.array([1])]), [[0, 1], [0, 3]])

    def test_compact_weights_reproduce_signed_interpolation_and_constant_offset(self):
        signed = np.array([[-.2, .1, -.15], [.3, -.25, -.15], [.1, .2, -.15]])
        lower, span, values = weights_in_unit_interval(signed)
        np.testing.assert_array_equal(values[:, 2], 0.)
        self.assertTrue(((values >= 0.) & (values <= 1.)).all())
        for t in (0., .18, .52, .81, 1.):
            result = lower + span*((1.-t)*values[0] + t*values[1])
            expected = (1.-t)*signed[0] + t*signed[1]
            np.testing.assert_allclose(result, expected, atol=1e-16, rtol=0.)

    def test_compression_keeps_normal_only_positions_exactly_zero(self):
        positions = np.zeros((5, 3, 3))
        normals = np.zeros_like(positions)
        positions[:, 0, 0] = [0., .001, .0013, -.001, -.0011]
        normals[:, 1, 2] = [0., .25, .85, -.20, .13]
        ids, p, n, weights, error = compress(positions, normals)
        np.testing.assert_array_equal(ids, [0, 1])
        np.testing.assert_array_equal(p[:, 1], 0.)
        np.testing.assert_array_equal(n[:, 0], 0.)
        self.assertLess(error, 1e-12)
        np.testing.assert_allclose(np.einsum('ij,jkc->ikc', weights, p), positions[:, ids], atol=1e-9)

    def test_coupled_driver_zeros_at_a_single_axis_and_rejects_extrapolation(self):
        grid = np.indices((3, 3)).reshape(2, -1).T / 2.
        curve = RBFInterpolator(grid, (grid[:, 0]*grid[:, 1])[:, None], kernel='cubic', degree=1)
        group = CorrectiveGroup([0, 1], True, np.empty((1, 0, 3)), np.empty((1, 0, 3)),
                                np.array([], dtype=int), np.zeros(2), np.ones(2), np.ones(2), curve)
        np.testing.assert_array_equal(group.evaluate(np.array([[0., .71], [.34, 0.]])), 0.)
        self.assertAlmostEqual(group.evaluate(np.array([[.5, .5]]))[0, 0], .25)
        with self.assertRaisesRegex(ValueError, 'outside corrective construction domain'):
            group.evaluate(np.array([[1.01, .5]]))

    def test_held_out_clips_take_different_paths_and_loop_from_neutral(self):
        time = np.linspace(0., 4., 121, dtype='<f4')
        for mode in (articulation, asynchronous):
            poses = mode(time)
            self.assertFalse(np.array_equal(poses['L'], poses['R']))
            for track in poses.values():
                self.assertEqual(track.shape, (len(time), len(COORDINATES)))
                np.testing.assert_array_equal(track[[0, -1]], 0.)
        self.assertFalse(np.array_equal(articulation(time)['L'], asynchronous(time)['L']))
        mapped = hand_time(time)
        inactive = (time <= 1.) | (time >= 3.)
        for mode in (articulation, asynchronous):
            for track in mode(mapped).values():
                np.testing.assert_array_equal(track[inactive], 0.)

    @unittest.skipUnless(PARENT.exists(), 'Saved local MPFB athlete is unavailable')
    def test_four_weight_support_preserves_pinned_palm_and_distal_skin(self):
        g, b = load(PARENT)
        support = HandSkinSupport(Clip(g, b), body(g, b))
        weights, report = support.smoothed_weights()
        np.testing.assert_array_equal(weights > 0., support.weights > 0.)
        np.testing.assert_allclose(weights.sum(axis=1), 1., atol=2e-7, rtol=0.)
        for side, region in support.sides.items():
            np.testing.assert_array_equal(weights[region.distal], support.weights[region.distal])
            np.testing.assert_array_equal(weights[region.palm], support.weights[region.palm])
            self.assertGreater(report[side]['changed_rows'], 0)
            self.assertLessEqual(report[side]['maximum_weight_delta'], .21)


if __name__ == '__main__':
    unittest.main()
