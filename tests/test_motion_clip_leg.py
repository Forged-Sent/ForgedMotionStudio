"""Regression checks for shared MPFB lower-body fields and the transfer veto."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch as mock

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_corrective import operators_at, region
from motion_clip_flank import jacobian, transport
from motion_clip_flank_review import INTERVALS, calibration
from motion_clip_holdout import PACK_ONLY, source
from motion_clip_leg import PAIRS, ankle_domain, ankle_fit, bend, coverage, drive, patch
from motion_clip_leg_review import PINS, ankle_skin, packed_clock, read_fit, run
from motion_clip_strain import norm
from motion_clips import BASIC, PROFILES, directory, encoded


class LegTests(unittest.TestCase):
    def test_fixed_corner_jacobian_maps_one_weight_transfer_per_point(self):
        ids = np.array([[0, 1], [1, 2]])
        basis = np.array([[[-1., 1.]], [[-1., 1.]]])
        free = np.array([True, False, True])
        field = np.arange(12.).reshape(2, 2, 3, 1)
        mapping = jacobian(ids, basis, field, np.ones((2, 1)), free)
        np.testing.assert_array_equal(mapping @ [.25, -.5], np.r_[-.25*np.arange(3), -.5*np.arange(9, 12)])

    def test_crowded_new_knots_redistributed_without_losing_an_existing_pair(self):
        knots = np.array([0., .005, .00503, .012], '<f4')
        refined = np.sort(np.r_[knots, np.array([.0001, .002, .00501, .009], '<f4')])
        result = packed_clock(knots, refined)
        np.testing.assert_array_equal(result[np.searchsorted(result, knots)], knots)
        self.assertEqual((np.diff(result) < .01/24).sum(), 1)
        self.assertIn(np.float32(.009), result)
        with self.assertRaisesRegex(ValueError, 'knot'):
            packed_clock(knots, refined[refined != knots[1]])

    def setUp(self):
        names = sorted({n + side if n.endswith('.') else n for pairs in PAIRS.values()
                        for pair in pairs for n in pair for side in 'LR'})
        self.skin = dict(names=names)
        self.idx = names.index
        self.ops = np.tile(np.eye(4), (2, len(names), 1, 1))

    def test_nearest_rotation_must_cover_arm_and_shoulder_in_the_same_pose(self):
        op = self.ops
        shoulder, arm = self.idx('shoulder01.L'), self.idx('upperarm01.L')
        op[0, shoulder, :3, :3] = Rotation.from_rotvec([.5, 0., 0.]).as_matrix()
        op[1, arm, :3, :3] = op[0, shoulder, :3, :3]
        actual = op.copy()
        actual[1, shoulder] = op[0, shoulder]
        info = coverage(self.skin, op, actual)
        self.assertFalse(info['flank']['covered'])
        self.assertAlmostEqual(info['flank']['maximum_deg'], np.degrees(.5))
        self.assertTrue(info['ankle']['covered'])
        self.assertTrue(coverage(self.skin, op, op)['flank']['covered'])

    def test_asynchronous_legs_can_transfer_but_one_unsupported_side_blocks_the_region(self):
        op = self.ops
        left, right = self.idx('foot.L'), self.idx('foot.R')
        op[1, [left, right], :3, :3] = Rotation.from_rotvec([.5, 0., 0.]).as_matrix()
        actual = op.copy()
        actual[:, right] = op[::-1, right]
        self.assertTrue(coverage(self.skin, op, actual)['ankle']['covered'])
        actual[1, right, :3, :3] = Rotation.from_rotvec([-.2, 0., 0.]).as_matrix()
        self.assertFalse(coverage(self.skin, op, actual)['ankle']['covered'])

    def test_mirrored_hip_modes_preserve_flexion_sum_and_knee_is_relative(self):
        op = self.ops
        for side, sign in zip('LR', (1, -1)):
            op[1, self.idx('upperleg01.' + side), :3, :3] = Rotation.from_rotvec(
                [-20., 0., sign * 11.], degrees=True).as_matrix()
            op[1, self.idx('lowerleg01.' + side), :3, :3] = Rotation.from_rotvec(
                [40., 0., 0.], degrees=True).as_matrix()
        expected = bend(self.skin, op, 'knee', 'L')
        op[:, :, :3, :3] = Rotation.from_rotvec([.3, -.9, .2]).as_matrix() @ op[:, :, :3, :3]
        np.testing.assert_allclose(bend(self.skin, op, 'knee', 'R'), expected)
        self.assertGreater(expected[1, 0], .5)
        for side in 'LR':
            np.testing.assert_allclose(bend(self.skin, op, 'hip', side), [[0., 0.], [.25, .25]])
        disabled = drive(self.skin, op, dict(flank=False, knee=False, hip=False))
        self.assertFalse(disabled.any())

    def test_new_stress_action_cannot_be_used_as_training_or_an_exercise(self):
        data, dense, receipt, _, _ = source('land')
        self.assertIsNone(receipt['asset'])
        self.assertEqual((receipt['index'], receipt['clip']), (32, 'Jump_Land'))
        self.assertEqual(data['source_sha256'], BASIC.sha256)
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertEqual((receipt['animation_sha256'], sha256(encoded(data)+b'\n').hexdigest()), PACK_ONLY['land'])
        self.assertIn('land-control', PINS)
        self.assertNotIn('land-control', INTERVALS)
        self.assertNotIn('land-control', PROFILES)
        self.assertFalse(receipt['movement_approved'] or receipt['public_ready'])

    def test_foreign_fit_and_ambiguous_audit_fail_before_output(self):
        with TemporaryDirectory() as tmp, mock('motion_clips.OUTPUT', Path(tmp).resolve()):
            path = directory('private') / 'fit.json'
            path.parent.mkdir()
            path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'Changed study fit'):
                read_fit(path, '0'*64)
            for args in [('audit', 'push-up', None), ('export', '../bad', None),
                         ('export', 'push-up', 'other')]:
                with self.assertRaises(ValueError):
                    run(args[0], 'new', args[1], study=args[2])
            self.assertFalse(directory('new').exists())


JUMP, PUSH, ELBOW = 'c11-direct-01', 'c11-20261215', 'c8-shape-02'


@unittest.skipUnless(all((directory(run_id) / key / 'diagnostic.glb').is_file()
                         for run_id, key in zip((JUMP, PUSH), INTERVALS)) and
                     (directory(ELBOW) / 'elbow-fit.json').is_file(), 'Local MPFB controls unavailable')
class RealLegTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skin, cls.ops = calibration(JUMP, PUSH, ELBOW)

    def test_ankle_repro_fixes_compression_without_reassigning_any_support(self):
        skin, ops = self.skin, self.ops
        record = ankle_fit(skin, ops)
        revised = ankle_skin(skin, record)
        ids = np.array([10217, 62703])
        rest = norm(np.diff(skin['attributes']['POSITION'][ids].astype(float), axis=0))[0]

        def ratio(model):
            xyz = transport(model, ids, ops)[0]
            return norm(xyz[:, 1] - xyz[:, 0]) * .001 / rest

        self.assertAlmostEqual(ratio(skin)[36], .200093, places=5)
        self.assertGreater(ratio(revised).min(), .53)
        self.assertLess(ratio(revised).max(), 2.)
        changed = (skin['attributes']['WEIGHTS_0'] != revised['attributes']['WEIGHTS_0']).any(1)
        self.assertGreater(changed.sum(), 0)
        self.assertGreater(skin['attributes']['POSITION'][changed, 1].min(), .055)
        weights = revised['attributes']['WEIGHTS_0']
        np.testing.assert_array_equal(weights, weights[region(skin)[0]])
        with self.assertRaisesRegex(ValueError, 'parent'):
            ankle_skin(revised, record)
        record['weights'][0][0] = -1.
        with self.assertRaisesRegex(ValueError, 'exchange'):
            ankle_skin(skin, record)

    def test_leg_patches_are_welded_disjoint_and_leave_elbow_and_toes_fixed(self):
        skin = self.skin
        prepared, _, _ = ankle_domain(skin)
        weld, active = region(skin)
        rows = prepared[0][prepared[1]]
        active |= np.isin(weld, rows)
        for part in ('knee', 'hip'):
            for side in 'LR':
                _, free = patch(skin, part, side)
                self.assertTrue(free.any())
                self.assertFalse((active & free).any())
                np.testing.assert_array_equal(free, free[weld])
                active |= free
        attrs = skin['attributes']
        toe = np.array([n.startswith('toe') for n in skin['names']])[attrs['JOINTS_0']]
        self.assertFalse(toe[active].any())
