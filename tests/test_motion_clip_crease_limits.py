"""An impossibility result must retain every feasible endpoint transfer."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_crease_limits import analyze, hull, upper_bound
from motion_clip_crease import SPRINT
from motion_clip_elbow import CONTROLS, checked_elbow, elbow_patch, elbow_skin
from motion_clip_rig import CanonicalRig, bind_body
from motion_clips import directory, pinned_glb
from hand_capabilities_validate import Clip, body, posed_vertices


class LimitTests(unittest.TestCase):
    def test_disconnected_feasible_region_includes_the_far_side(self):
        # A sign reversal passes again at z = -1.25. Trimming to the
        # component containing zero would falsely exclude the second lobe.
        v = np.array([[[.75, 0., 0.]]])
        d = np.array([[[1., 0., 0.]]])
        ends, _ = hull(v, d, [-2., 2.])
        np.testing.assert_allclose(ends, [-2., 1.25], atol=2e-9)
        ends, proof = hull(v, d, [-1., 1.])
        np.testing.assert_allclose(ends, [-.25, 1.], atol=2e-9)
        self.assertEqual(proof[0]['limit'], 'short')

    def test_keep_equal_thresholds_and_ignore_already_bad_neighbors(self):
        v = np.array([[[.1, 0., 0.], [.5, 0., 0.], [2., 0., 0.]]])
        d = np.array([[[1., 0., 0.]] * 3])
        ends, proof = hull(v, d, [-.3, .3])
        np.testing.assert_allclose(ends, [0., 0.], atol=2e-9)
        self.assertEqual({r['neighbor'] for r in proof}, {1, 2})
        self.assertEqual(hull(v, d*0., [-.3, .3]), ([-.3, .3], []))
        with self.assertRaisesRegex(ValueError, 'Invalid'):
            hull(v * np.nan, d, [-.3, .3])

    def test_random_brute_force_on_healthy_and_partly_failing_rings(self):
        rng = np.random.default_rng(53681)
        z = np.linspace(-1., 1., 1001)
        for _ in range(60):
            v = rng.normal(size=(4, 3, 3))
            d = rng.normal(size=v.shape) * 3
            lengths = np.linalg.norm(v[None] + z[:, None, None, None] * d[None], axis=-1)
            good = (lengths >= .5) & (lengths <= 2.)
            retained = z[(good | ~good[500]).all(axis=(1, 2))]
            (lo, hi), _ = hull(v, d, [-1., 1.])
            self.assertLessEqual(lo, retained.min())
            self.assertGreaterEqual(hi, retained.max())
            self.assertLessEqual(hi, 1.)
            self.assertGreaterEqual(lo, -1.)

    def test_corner_bound_allows_pose_specific_extrema(self):
        base = np.array([[.1, 0., 0.], [.3, 0., 0.]])
        da = np.array([[0., .2, 0.], [.5, 0., 0.]])
        db = np.array([[0., 0., .3], [.5, 0., 0.]])
        tick, limit, corners = upper_bound(base, da, db, [[-1., .3], [-.5, 1.]])
        self.assertEqual(tick, 0)
        self.assertAlmostEqual(limit, .14**.5)
        self.assertEqual(max(corners), limit)
        self.assertLess(limit, .5)

    def test_a_second_pose_can_preclude_an_isolated_fix(self):
        # Endpoint 1 must move right to open 0-1. At the second pose
        # this would shorten 1-2 below half length. Endpoint 0 is fixed.
        rest = np.array([[0., 0., 0.], [1., 0., 0.], [2., 0., 0.]])
        p = np.array([rest, rest])
        p[0, 1, 0] = .3
        p[1, 2, 0] = 1.55
        delta = np.zeros_like(p)
        delta[:, 1, 0] = 1.
        edges = np.array([[0, 1], [1, 2]])
        bounds = np.array([[0., 0.], [-.3, .3], [0., 0.]])
        labels = [('bend', 4), ('stride', 7)]
        for count, excluded in ((1, False), (2, True)):
            result, = analyze(p[:count], delta[:count], p[:count], rest, edges, bounds, labels[:count])
            self.assertEqual(result['excluded'], excluded)
        self.assertAlmostEqual(result['upper_bound'], .35)
        self.assertEqual(result['bound_clip'], 'bend')
        self.assertEqual(result['supporting_constraints'][-1]['clip'], 'stride')


FIT = directory('c7-crease-01') / 'elbow-fit.json'
PUSH = directory('c5-20261215') / 'push-up/diagnostic.glb'
STRIDE = directory('c6-transfer-01') / 'sprint-control/control.glb'


@unittest.skipUnless(all(f.is_file() for f in (FIT, PUSH, STRIDE)), 'Requires local crease inputs')
class FrozenLimitTests(unittest.TestCase):
    def test_two_endpoint_repair_is_excluded_by_actual_neighbors_on_two_clocks(self):
        # Restrict to the contributors of a single bound. No optimizer,
        # prior limit report or off-disk pose arrays are used.
        fit = checked_elbow(FIT)
        ids = np.array([5322, 53681, 53684, 60004, 59998, 5301, 59991, 22622])
        edges = np.array([[0, 1], [0, 2], [0, 3], [1, 4], [1, 5], [1, 6], [1, 7]])
        rest = CanonicalRig(*bind_body()).bind.points[ids]
        labels, samples = [], []
        for name, path, pin, ticks in (('push-up', PUSH, CONTROLS['push-up'], [185, 188, 244, 288, 410]),
                                       ('sprint-control', STRIDE, SPRINT, [0])):
            g, b, _ = pinned_glb(path, pin)
            clip, parent = Clip(g, b), body(g, b)
            fitted = elbow_skin(parent, fit, transfer=path == STRIDE)
            prepared, _, slots = elbow_patch(parent, fit)
            velocity = dict(prepared, attributes=dict(prepared['attributes'], WEIGHTS_0=slots))
            for tick in ticks:
                world = clip.world(tick / 384)
                samples.append([posed_vertices(s, world)[ids] for s in (fitted, velocity, parent)])
                labels.append((name, tick))
        # Even an extra full unit of transfer in either direction cannot
        # open this edge without moving more of its neighbors.
        bounds = np.tile([-1., 1.], (len(ids), 1))
        rows = analyze(*np.array(samples).transpose(1, 0, 2, 3), rest, edges, bounds, labels)
        result, = [r for r in rows if r['pair'] == [0, 1]]
        self.assertTrue(result['excluded'])
        self.assertEqual((result['bound_clip'], result['bound_tick']), ('push-up', 288))
        self.assertAlmostEqual(result['upper_bound'], .326315707, places=6)
        self.assertIn('sprint-control', {r['clip'] for r in result['supporting_constraints']})
