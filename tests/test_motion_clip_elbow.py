"""Cross-action elbow transfer and source screening are diagnostics only."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, masks, posed_vertices
from motion_clip_build import build_folder
from motion_clip_elbow import (CONTROLS, ELBOW_SHA, checked_elbow, elbow_skin, jacobian,
                               material_field, neighborhood, objective, patch)
from motion_clip_holdout import holdout, source
from motion_clip_rig import bind_body
from motion_clip_surface import tangent_map
from motion_clips import OUTPUT, PROFILES, encoded, pinned_glb


class ElbowTests(unittest.TestCase):
    def test_balanced_patch_excludes_distal_and_mixed_side_rows(self):
        names = ['upperarm02.L', 'lowerarm01.L', 'lowerarm01.R', 'wrist.L']
        attrs = dict(POSITION=np.array([[0., 0., 0.], [1., 0., 0.], [2., 0., 0.], [0., 0., 0.]]),
                     JOINTS_0=np.array([[1, 0, 2, 3], [0, 2, 1, 3], [0, 1, 3, 2], [1, 0, 2, 3]]),
                     WEIGHTS_0=np.array([[.4, .6, 0., 0.], [.7, .3, 0., 0.],
                                         [.3, .2, .5, 0.], [.4, .6, 0., 0.]]))
        skin = dict(names=names, attributes=attrs)
        weld, slots = patch(skin)
        np.testing.assert_array_equal(weld, [0, 1, 2, 0])
        np.testing.assert_array_equal(slots[[0, 3]], [[-1, 1, 0, 0]] * 2)
        self.assertFalse(slots[1:3].any())
        attrs['WEIGHTS_0'][3] = [.6, .4, 0., 0.]
        with self.assertRaisesRegex(ValueError, 'Split'):
            patch(skin)

    def test_sparse_transfer_is_direct_difference_including_shared_vertices(self):
        rng = np.random.default_rng(844)
        delta = rng.normal(size=(4, 6, 3))
        times = np.array([0, 0, 2, 3])
        ids = np.array([[0, 2, 3], [0, 3, 5], [2, 3, 4], [2, 1, 0]])
        coefficients = rng.normal(size=(4, 2, 3))
        step = rng.normal(size=6)
        sparse = jacobian(times, ids, coefficients, delta)
        direct = coefficients @ (delta * step[None, :, None])[times[:, None], ids]
        np.testing.assert_allclose((sparse @ step).reshape(4, 2, 3), direct, atol=1e-12)

    def test_area_gradient_sees_fold_even_when_area_magnitude_is_unchanged(self):
        base = np.array([[.3, .1, 0.], [2.1, 0., 0.]])
        a = np.array([[[1., 0., 0.], [0., -1., 0.]], [[1., 0., 0.], [0., .05, 0.]]])
        edge = (base, np.eye(6), np.array([True, False]))
        axis = np.array([[0., 0., 1.], [0., 0., 1.]])
        face = (a, np.tile(np.eye(6), (2, 1)))
        loss = objective(edge, face, axis, np.eye(6), 2., .01, 40)
        z = np.zeros(6)
        value, grad = loss(z)
        eps = np.eye(6) * 1e-6
        finite = [(loss(z + h)[0] - loss(z - h)[0]) / 2e-6 for h in eps]
        np.testing.assert_allclose(grad, finite, atol=1e-7)
        a[0, 1, 1] = 1.
        self.assertGreater(value, loss(z)[0] + 2.)

    def test_direct_poses_and_fixed_boundary(self):
        g, b = bind_body()
        skin = body(g, b)
        rows, pairs, faces, weld, slots = neighborhood(skin)
        self.assertEqual(np.count_nonzero(slots.any(axis=1)), 1015)
        self.assertTrue((~slots[rows].any(axis=1)).any())
        self.assertTrue(np.array_equal(slots[weld], slots))
        for side in 'LR':
            for label in ('hand', 'wrist_boundary'):
                self.assertFalse(slots[masks(skin, side)[label]].any())
        tri = skin['tri']
        self.assertEqual(len(faces), slots.any(axis=1)[tri].any(axis=1).sum())
        self.assertTrue(slots[rows][pairs].any(axis=(1, 2)).all())
        matrices = np.tile(np.eye(4), (2, 163, 1, 1))
        matrices[1, skin['names'].index('upperarm02.L'), :3, 3] = [.2, -.03, -.4]
        xyz = skin['attributes']['POSITION'][rows].astype(float)
        basis = tangent_map(xyz, faces)
        center, diff, normal = material_field(skin, matrices, rows, faces, basis, slots)
        np.testing.assert_allclose(np.linalg.norm(normal, axis=-1), 1., atol=1e-12)
        np.testing.assert_allclose(normal[0], normal[1], atol=1e-12)
        self.assertFalse(diff[0].any())
        self.assertFalse(diff[:, ~slots[rows].any(axis=1)].any())
        self.assertGreater(np.abs(diff).max(), .39)
        self.assertEqual(center.shape, diff.shape)

    def test_requires_contact_and_calibration_parents(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'push-up'
            with self.assertRaisesRegex(ValueError, 'contact controls'):
                build_folder(folder, elbow_path=folder, surface_path=folder)
            with self.assertRaisesRegex(ValueError, 'non-calibration'):
                holdout('unused', 'unused', key='crawl', surface_fit='unused', elbow_fit='unused')
            self.assertFalse(folder.exists())
            path = Path(tmp) / 'record'
            path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                checked_elbow(path)

    def test_other_actions_stay_out_of_both_calibrations_and_profiles(self):
        cases = [('walk', 80, 'Walk'), ('sprint', 66, 'Sprint'), ('meditate', 47, 'Meditate')]
        for key, index, name in cases:
            data, dense, receipt, _, _ = source(key)
            self.assertEqual((receipt['index'], receipt['clip']), (index, name))
            self.assertEqual(receipt['generation_state'], 'research-only')
            self.assertEqual(data['frames'], dense['frames'][::8])
            self.assertNotIn(key, PROFILES)
            self.assertNotIn(key, CONTROLS)
            self.assertFalse(receipt['public_ready'] or receipt['movement_approved'])


FIT = OUTPUT / 'c6-elbow-01/elbow-fit.json'
PARENT = OUTPUT / 'c5-20261215'


@unittest.skipUnless(FIT.is_file() and all((PARENT / k / 'diagnostic.glb').is_file() for k in CONTROLS),
                     'Local contact parents and elbow calibration unavailable')
class FrozenElbowTests(unittest.TestCase):
    def test_exact_two_parent_replay_and_rejection(self):
        record = checked_elbow(FIT)
        self.assertEqual(sha256(encoded(record) + b'\n').hexdigest(), ELBOW_SHA)
        self.assertEqual(record['controls'], CONTROLS)
        for key, pin in CONTROLS.items():
            g, b, _ = pinned_glb(PARENT / key / 'diagnostic.glb', pin)
            skin = body(g, b)
            fitted = elbow_skin(skin, record)
            with self.assertRaisesRegex(ValueError, 'Wrong elbow'):
                elbow_skin(fitted, record, transfer=True)
            world = Clip(g, b).world(.75)
            a, b = (posed_vertices(s, world) for s in (skin, fitted))
            self.assertGreater(np.max(np.abs(a - b)), .001)
            same = np.ones(len(a), bool)
            same[record['vertices']] = False
            np.testing.assert_array_equal(a[same], b[same])
            for side in 'LR':
                np.testing.assert_array_equal(a[masks(skin, side)['hand']], b[masks(skin, side)['hand']])
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            elbow_skin(skin, dict(record, public_ready=True))
