"""The fitted study cannot edit contact membership or approve a movement."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_wrist_fit import (CONTROLS, LABELED_CONTROLS, apply_fit, checked_fit, fitted_skin, limits,
                                   neighbors, objective, thumb_transfer)
from motion_clip_rig import bind_body
from hand_capabilities_validate import body


class WristStudyTests(unittest.TestCase):
    def test_thumb_transfer_is_same_side_and_conserves_mass_without_new_weights(self):
        skin = body(*bind_body())
        attrs = skin['attributes']
        names = np.array(skin['names'])[attrs['JOINTS_0']]
        self.assertEqual(CONTROLS.keys(), LABELED_CONTROLS.keys())
        for side in 'LR':
            transfer = thumb_transfer(skin, side)
            self.assertTrue(transfer.any())
            self.assertTrue(np.all(transfer.sum(axis=1) == 0))
            self.assertFalse(transfer[attrs['WEIGHTS_0'] == 0].any())
            self.assertEqual(set(names[transfer > 0]), {'finger1-2.' + side})
            self.assertLessEqual(set(names[transfer < 0]), {'metacarpal1.' + side, 'lowerarm01.' + side})
            self.assertFalse(np.any(transfer * thumb_transfer(skin, 'R' if side == 'L' else 'L')))

    def test_wrong_clip_or_fit_stops_before_retargeting(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'wrist-fit.json'
            with self.assertRaisesRegex(ValueError, 'variation'):
                checked_fit(path, 'air-squat')
            path.write_bytes(b'{"schema":"fms-wrist-fit/1","public_ready":true}')
            for key in CONTROLS:
                with self.assertRaisesRegex(ValueError, 'bytes'):
                    checked_fit(path, key)
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            fitted_skin(body(*bind_body()), dict(vertices=[0], weights=[[1, 0, 0, 0]]))

    def test_mass_at_cutoffs_and_fixed_neighbors(self):
        hand = np.array([.022, .49, .5, .51, .979, .7])
        palm = np.array([.012, .47, .4, .5, .7, .7])
        mass = 1 - hand
        fraction = np.array([0., 1., .5, .2, 0., .1])
        bounds = limits(hand, palm, palm, mass, fraction, np.arange(6) != 5, .35)
        self.assertEqual(bounds[5], (0., 0.))
        self.assertEqual(bounds[6], (0., 0.))
        self.assertEqual(bounds[11], (0., 0.))
        for upper in (0, 1):
            x, z = np.array(bounds)[:, upper].reshape(2, -1)
            for values, cutoff in [(hand, .02), (hand, .5), (hand, .98), (palm, .5)]:
                np.testing.assert_array_equal(values > cutoff, values + x > cutoff)
            self.assertTrue(np.all(mass - x >= 0) and np.all(palm + x >= 0))
            self.assertTrue(np.all(fraction + z >= 0) and np.all(fraction + z <= 1))

    def test_name_match_cannot_reuse_the_fit_on_another_animation(self):
        doc, binary = bind_body()
        doc['animations'] = [dict(name='push-up', channels=[], samplers=[])]
        original = bytes(binary)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'push-up'
            folder.mkdir()
            with self.assertRaisesRegex(ValueError, 'calibration control'):
                apply_fit(doc, binary, body(doc, binary), {}, folder)
            self.assertEqual(bytes(binary), original)
            self.assertFalse(list(folder.iterdir()))

    def test_welded_neighbors_and_bend_gradient(self):
        rest = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., -1., 0.]])
        faces = np.array([[0, 1, 2], [1, 0, 3]]).T
        np.testing.assert_array_equal(neighbors(faces), [[0], [1]])
        base = rest[None].copy()
        base[0, 3] = [0., .3, 1.]
        wrist, split = np.random.default_rng(33).normal(size=(2, 1, 4, 3))
        args = ((base, wrist, split), np.array([[0, 0], [2, 3]]), np.ones(2), faces,
                rest, np.full(4, .4), np.full(4, .45), (.515, 1.98), .125, .0002, .000003)
        original = objective(*args)
        loss = objective(*args, bend_cost=.1)
        x = np.array([.05, -.05, -.05, .05, .01, -.03, .04, -.05])
        value, gradient = loss(x)
        self.assertGreater(value, original(x)[0])
        step = 1e-6
        expected = [(loss(x + h)[0] - loss(x - h)[0]) / (2 * step) for h in np.eye(len(x)) * step]
        np.testing.assert_allclose(gradient, expected, rtol=1e-6, atol=1e-9)

    def test_edge_and_area_gradient_matches_central_differences(self):
        # A shortened edge and a small projected face, plus a stretched frame.
        rest = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        base = np.stack([rest * [.21, .4, 1.], rest * [2.4, 1., 1.]])
        wrist, split = np.random.default_rng(18).normal(size=(2, 2, 3, 3)) * .1
        edges = np.array([[0, 1, 2], [1, 2, 0]])
        lengths = np.array([1., np.sqrt(2), 1.])
        loss = objective((base, wrist, split), edges, lengths, np.arange(3)[:, None],
                         rest, np.full(3, .4), np.full(3, .45), (.515, 1.98), .125, .0002, .000003)
        x = np.array([.01, -.02, -.07, .12, -.02, .04])
        value, gradient = loss(x)
        self.assertGreater(value, .1)
        step = 1e-6
        expected = [(loss(x + h)[0] - loss(x - h)[0]) / (2 * step) for h in np.eye(len(x)) * step]
        np.testing.assert_allclose(gradient, expected, rtol=1e-6, atol=1e-9)
