import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_curl_material import ANCHORS, material_weights
from hand_elbow_material import arc_centres


class ElbowMaterialTests(unittest.TestCase):
    def test_arc_extends_along_both_original_bone_directions(self):
        tangent, axis = np.array([1., 0., 0.]), np.array([0., 0., 1.])
        width, angle = .09, np.deg2rad(120.)
        extension = np.array([-.03, .02])
        centres, frames = arc_centres(tangent, axis, width, angle, np.array([0., 1.]), extension)
        distal = np.array([np.cos(angle), np.sin(angle), 0.])
        np.testing.assert_allclose(centres, [(-width + extension[0]) * tangent, (width + extension[1]) * distal])
        np.testing.assert_allclose(frames.apply(tangent), [tangent, distal])

    def test_material_weights_are_local_and_repeat_on_the_return(self):
        np.testing.assert_array_equal(material_weights(ANCHORS)[0], 0.)
        np.testing.assert_array_equal(material_weights(ANCHORS)[1:], np.eye(len(ANCHORS) - 1))
        times = np.linspace(0., 2., 129)
        mirrored = material_weights(times)
        np.testing.assert_array_equal(mirrored, mirrored[::-1])
        np.testing.assert_array_equal(mirrored[times <= .5], 0.)
        self.assertTrue(np.all(mirrored >= 0.))
        self.assertTrue(np.all(mirrored.sum(axis=1) <= 1.))


if __name__ == '__main__':
    unittest.main()
