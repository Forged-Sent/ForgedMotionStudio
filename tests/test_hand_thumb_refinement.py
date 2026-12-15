import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_pad_seating import source_clip
from hand_thumb_opposition import OPPOSITION_FOLDER, ThumbRig, opposition_checkpoint
from hand_thumb_refinement import (REFINED_ANGLES, SETTLE_BOUNDS, SIDE_WINDOW, WEB_CENTER_MM,
                                   settle, side_aperture, thumb_keys, web_delta)
from heatsy_gltf import accessor


class TestThumbRefinement(unittest.TestCase):
    def test_refinement_is_late_symmetric_and_held_at_closure(self):
        start, end = SETTLE_BOUNDS
        self.assertEqual(settle(start), 0.)
        self.assertEqual(settle(6. - start), 0.)
        self.assertEqual(settle(end), 1.)
        self.assertEqual(settle(3.), 1.)
        self.assertEqual(settle(6.), 0.)
        times = np.linspace(0., 3., 150)
        amounts = [settle(float(time)) for time in times]
        self.assertTrue(np.all(np.diff(amounts) >= 0.))
        np.testing.assert_allclose(amounts, [settle(float(6. - time)) for time in times], atol=1e-14)

    def test_corrective_keeps_a_welded_pad_neighbor_and_outside_vertices_fixed(self):
        pose = np.tile(WEB_CENTER_MM, (7, 1))
        pose[6, 1] += 40.
        rig = SimpleNamespace(in_hand_frame=lambda coords: coords, mass=np.full((7, 3), .2),
                              weld=np.array([0, 0, 1, 1, 2, 3, 4]), web=np.ones(7, bool),
                              affected=np.ones(7, bool), outside=np.array([False]*5 + [True, False]),
                              axis_frame=np.eye(3))
        checks = SimpleNamespace(rig=rig, pads=[3])
        result = web_delta(pose, checks)
        np.testing.assert_array_equal(result[0], result[1])
        np.testing.assert_array_equal(result[[2, 3, 5, 6]], np.zeros((4, 3)))
        self.assertGreater(np.linalg.norm(result[4]), 0.)
        self.assertLess(np.linalg.norm(result, axis=1).max(), .001)

    def test_aperture_uses_matched_camera_depth_and_window(self):
        view = dict(target=[0., 0., 0.], direction=[0., 0., 1.], distance=.48)
        left, top, right, bottom = SIDE_WINDOW
        screen = np.array([[left-4, top-4], [right+4, top-4], [right+4, bottom+4], [left-4, bottom+4]])
        scale = .48 * np.tan(np.deg2rad(35/2)) / 320
        surface = np.c_[(screen - 320) * [scale, -scale], np.zeros(4)]
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        self.assertEqual(side_aperture(surface, faces, view, np.array([0., 1., 0.])), 0.)
        hidden = surface + [0., 0., -.3]
        self.assertEqual(side_aperture(hidden, faces, view, np.array([0., 1., 0.])),
                         (right-left)*(bottom-top))

    @unittest.skipUnless((OPPOSITION_FOLDER/'manifest.json').exists(), 'Passing local MPFB checkpoint required')
    def test_submitted_keys_keep_the_passing_approach_and_open_positions(self):
        rows, _ = opposition_checkpoint()
        control = source_clip(OPPOSITION_FOLDER, rows['cycle-native'])
        rig = ThumbRig(control, rows['cycle-native'])
        edited = thumb_keys(rig, REFINED_ANGLES)
        unchanged = np.array([settle(float(time)) == 0. for time in control.times])
        animation = control.g['animations'][0]
        for column, node in enumerate(rig.nodes):
            channel = next(item for item in animation['channels'] if item['target'] == dict(node=node, path='rotation'))
            old = accessor(control.g, control.b, animation['samplers'][channel['sampler']]['output'])
            np.testing.assert_array_equal(edited[unchanged, column], old[unchanged])
            self.assertGreater(np.max(abs(edited[~unchanged, column] - old[~unchanged])), .001)
