import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_oriented_skin import OrientedPatch


class SplitSkin:
    rest = np.array([[0., 0., 0.], [.002, 0., 0.], [.001, .001, 0.], [.001, .001, 0.]])
    tri = np.array([[0, 1, 2], [0, 1, 3]])
    first = np.array([0, 1, 2])
    weld = np.array([0, 1, 2, 2])

    def whole_welds(self, mask):
        return np.bincount(self.weld, weights=mask) == np.bincount(self.weld)


class OrientedHandSkinTests(unittest.TestCase):
    def test_backwards_face_cannot_pass_from_its_unsigned_area(self):
        skin = SplitSkin()
        movable = np.array([False, False, True, True])
        posed = skin.rest.copy()
        posed[movable, 1] = -.0004
        # All three edge lengths exceed half of rest and unsigned face area
        # is .4x. Its winding is nevertheless on the wrong side of the fold.
        patch = OrientedPatch(skin, movable, edge_floor=.55, area_floor=.16)
        result, _ = patch.project(posed, np.broadcast_to(np.eye(3), (4, 3, 3)))
        np.testing.assert_array_equal(result[~movable], posed[~movable])
        np.testing.assert_array_equal(result[2], result[3])
        self.assertGreaterEqual(result[2, 1] / skin.rest[2, 1], .16 - 1e-5)

    def test_projection_tracks_the_blended_skin_frame(self):
        skin = SplitSkin()
        movable = np.array([False, False, True, True])
        patch = OrientedPatch(skin, movable, edge_floor=.55, area_floor=.16)
        posed = skin.rest * [1., -.4, 1.]
        rotated = np.array([[0., 0., 1.], [0., 1., 0.], [-1., 0., 0.]])
        shift = np.array([.06, 1.55, -.051])
        ref, _ = patch.project(posed, np.broadcast_to(np.eye(3), (4, 3, 3)))
        result, _ = patch.project(posed @ rotated.T + shift, np.broadcast_to(rotated, (4, 3, 3)))
        np.testing.assert_allclose(result, ref @ rotated.T + shift, rtol=0., atol=1e-9)

    def test_split_weld_cannot_be_corrected_partially(self):
        with self.assertRaisesRegex(ValueError, 'complete movable welds'):
            OrientedPatch(SplitSkin(), np.array([False, False, True, False]))
