"""Stress the original knee pivot and hold the transfer gate closed."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch as mock

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import body
import motion_clip_knee as knee
from motion_clip_flank import surface_domain, transport
from motion_clip_leg import patch
from motion_clip_leg_review import extend_joint, read_fit, replay
from motion_clip_rig import ATHLETE, bind_body
from motion_clip_strain import norm
from motion_clips import directory


class KneeTests(unittest.TestCase):
    def setUp(self):
        names = [n + '.' + s for s in 'LR' for n in ('upperleg02', 'lowerleg01', 'lowerleg02', 'foot', 'toe1-1')]
        inverse = np.tile(np.eye(4), (len(names), 1, 1))
        inverse[[1, 6], :3, 3] = [[-.15, -.52, -.03], [.15, -.52, -.03]]
        self.skin = dict(names=names, ibm=inverse)

    def test_mirrored_bend_uses_the_inverse_bind_pivot_and_whole_distal_chain(self):
        turns = [[0., 0., 0.], [103., 34., -36.], [55., 5.775, -1.44]]
        op = knee.stress(self.skin, turns)
        for side, i in [('L', 1), ('R', 6)]:
            pivot = np.linalg.inv(self.skin['ibm'][i])[:, 3]
            np.testing.assert_allclose(op[:, i] @ pivot, np.tile(pivot, (3, 1)), atol=1e-14)
            for j in range(i+1, i+4):
                np.testing.assert_array_equal(op[:, i], op[:, j])
            np.testing.assert_allclose(knee.angles(self.skin, op, side), turns, atol=1e-12)
            values = knee.drive(self.skin, op, side)
            np.testing.assert_array_equal(values[0], 0.)
            self.assertTrue((values[1] > 0).all())
            np.testing.assert_allclose(values[2, 2:], 0., atol=1e-14)

    def test_turn_is_local_and_unseen_axes_stay_visible(self):
        op = knee.stress(self.skin, [[-11., 45., -48.], [105., 35., -38.]])
        root = np.eye(4)
        root[:3, :3] = Rotation.from_rotvec([.7, -.8, .3]).as_matrix()
        root[:3, 3] = [1., 2., 3.]
        changed = root @ op
        changed[:, 6] = root
        np.testing.assert_allclose(knee.drive(self.skin, changed, 'L'), knee.drive(self.skin, op, 'L'), atol=1e-13)
        np.testing.assert_allclose(knee.drive(self.skin, changed, 'R'), 0., atol=1e-13)
        self.assertEqual(knee.envelope(self.skin, changed)['L']['outside'], 1)
        for turns in ([], [[180., 0., 0.]], [[1., np.nan, 0.]], [[0., 0.]]):
            with self.assertRaisesRegex(ValueError, 'sweep'):
                knee.stress(self.skin, turns)

    def test_no_silent_fallback_to_static_ankle(self):
        with self.assertRaisesRegex(ValueError, 'requires directional ankle'):
            replay('push-up', *(['missing'] * 6), knee='missing')

    def test_knee_refinement_preserves_subdivisions_inside_scalar_import_window(self):
        times = np.array([0., .001], '<f4')
        old = np.array([[0.], [.5]], '<f4')
        refined = np.array([0., .00025, .0005, .001], '<f4')
        weights = np.array([[.1], [.4], [.8], [.9]], '<f4')
        target = dict(POSITION=np.array([[.02, 0., 0.]]))
        with mock.object(knee, 'targets', return_value=[target]), \
                mock('motion_clip_leg_review.refine', return_value=(refined, weights)):
            clock, values, _ = extend_joint(None, self.skin, knee, {}, times, old, [])
        np.testing.assert_array_equal(clock, refined)
        np.testing.assert_array_equal(values[:, 1:], weights)
        np.testing.assert_array_equal(values[[0, -1], :1], old)


@unittest.skipUnless(ATHLETE.is_file(), 'Local MPFB bind required')
class KneeBindTests(unittest.TestCase):
    def test_original_weight_gradient_collapses_on_an_oblique_turn(self):
        skin = body(*bind_body())
        op = knee.stress(skin, [[101.303, 32.037, -35.794]])
        x, _ = transport(skin, np.array([7236, 49689]), op)
        self.assertLess(norm(x[0, 0] - x[0, 1]), .18)

    def test_off_grid_knee_transfer_and_fixed_neighbors(self):
        # Use an explicitly prepared, hash-checked calibration when available.
        # Do not repeat the optimizer inside the unit suite.
        path = directory('d23-knee-fit-01') / 'knee-fit.json'
        if not path.is_file():
            self.skipTest('Run calibrate-knee d23-knee-fit-01 for the optional geometry check')
        record = read_fit(path, knee.FIT_SHA)
        skin = body(*bind_body())
        targets = list(knee.targets(skin, record))
        op = knee.stress(skin, [[101.303, 32.037, -35.794], [119., 22., -21.], [55., 5.775, -1.44]])
        for side, start in [('L', 0), ('R', len(knee.MODES))]:
            weld, active = patch(skin, 'knee', side)
            rows, free, _, _, edges, lengths = surface_domain(skin, weld, active)
            center, linear = transport(skin, rows, op)
            delta = np.array([v['POSITION'][rows] for v in targets[start:start + len(knee.MODES)]])
            self.assertFalse(delta[:, ~free].any())
            offset = np.einsum('tk,kij->tij', knee.drive(skin, op, side), delta)
            x = center + 1000. * np.einsum('tnij,tnj->tni', linear, offset)
            ratio = norm(x[:, edges[:, 0]] - x[:, edges[:, 1]]) / lengths
            self.assertGreaterEqual(ratio.min(), .5)
            self.assertLessEqual(ratio.max(), 2.)
        skin['attributes']['WEIGHTS_0'][rows[~free][0], 0] += .01
        with self.assertRaisesRegex(ValueError, 'Different knee bind'):
            list(knee.targets(skin, record))
