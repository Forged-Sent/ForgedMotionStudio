from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_curl_shoulder import ANCHORS, weights
from athlete_shoulder_transition import diffuse, rest_graph


class ShoulderTransitionTests(unittest.TestCase):
    def test_diffusion_transports_neighbor_influences_and_conserves_mass(self):
        points = np.array([[0., 0., 0.], [1., 0., 0.], [1., 1., 0.], [0., 1., 0.]])
        triangles = np.array([[0, 1, 2], [0, 2, 3]])
        laplacian, distance, area = rest_graph(points, triangles)
        np.testing.assert_allclose(laplacian @ np.ones(4), 0.)
        self.assertAlmostEqual(distance[0, 2], np.sqrt(2.))
        np.testing.assert_allclose(area.sum(), 1.)
        original = np.array([[1., 0.], [0., 1.], [0., 1.], [1., 0.]])
        field = diffuse(laplacian, area, original, np.array([1, 2]), .5)
        np.testing.assert_allclose(field.sum(axis=1), 1.)
        self.assertTrue((field > 0.).all())
        np.testing.assert_array_equal(original[[0, 3]], [[1., 0.], [1., 0.]])

    def test_three_frozen_coefficients_close_the_lift_and_return(self):
        np.testing.assert_array_equal(weights(ANCHORS), np.eye(3))
        times = np.linspace(0., 2., 129)
        field = weights(times)
        np.testing.assert_array_equal(field, field[::-1])
        np.testing.assert_allclose(field.sum(axis=1), 1.)
        self.assertTrue(np.all((0. <= field) & (field <= 1.)))


if __name__ == '__main__':
    unittest.main()
