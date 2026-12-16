"""Flank calibration, independent controls, combined clocks and guarded export."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch as mock

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import masks
from motion_clip_build import build_folder
from motion_clip_corrective import region
from motion_clip_driver import interpolate
from motion_clip_elbow import checked_elbow
from motion_clip_flank import domain, drive, energy, jacobian, patch, ramp
from motion_clip_flank_audit import audit, compare, probes
from motion_clip_flank_review import INTERVALS, control, export, refine
from motion_clip_holdout import PACK_ONLY, source
from motion_clip_review import retarget
from motion_clip_strain import norm
from motion_clips import ADDON, PROFILES, directory, encoded


class FlankTests(unittest.TestCase):
    def test_comparison_reports_new_failures_even_when_total_strain_count_is_flat(self):
        rows = np.arange(3)
        prepared = rows, np.array([[0, 1], [0, 2]]), np.ones(2), np.array([[0, 1, 2]]), np.array([.5])
        x = np.array([[0., 0., 0.], [2.01, 0., 0.], [0., .5, 0.]])
        y = np.array([[0., 0., 0.], [2., 0., 0.], [.45, .04, 0.]])
        record, before, after = compare(x, y, prepared)
        self.assertEqual(record['before']['edges'], record['after']['edges'])
        self.assertEqual((record['new_edges'], record['new_faces']), (1, 1))
        np.testing.assert_array_equal(before, [True, False])
        np.testing.assert_array_equal(after, [False, True])
        y[2, 1] = np.nan
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            compare(x, y, prepared)

    def test_audit_keeps_actual_keys_midpoints_and_independent_probes(self):
        t = np.array([0., .190123, .64, 1.], dtype='<f4')
        clock = probes(t)
        self.assertTrue((np.diff(clock) > 0).all())
        self.assertTrue(set(t) <= set(clock))
        self.assertTrue(set((t[1:].astype(float) + t[:-1]) * .5) <= set(clock))
        self.assertTrue(set(np.arange(385)/384) <= set(clock))
        self.assertGreaterEqual(len(clock), 385+65)
        with TemporaryDirectory() as tmp, mock('motion_clips.OUTPUT', Path(tmp).resolve()):
            with self.assertRaisesRegex(ValueError, 'Unknown flank study'):
                audit('check', '../unknown', 'review', 'prior', 'elbow', 'field')
            self.assertFalse(directory('check').exists())

    def test_activation_is_relative_mirrored_and_quiet_at_the_rotation_cut(self):
        names = ['spine01', 'shoulder01.L', 'upperarm01.L', 'shoulder01.R', 'upperarm01.R']
        skin = dict(names=names)
        matrices = np.tile(np.eye(4), (4, len(names), 1, 1))
        for i, sign in [(1, 1.), (3, -1.)]:
            matrices[1, i, :3, :3] = Rotation.from_rotvec([0, 0, sign*.55]).as_matrix()
            matrices[1, i+1, :3, :3] = Rotation.from_rotvec([0, 0, sign*1.7]).as_matrix()
            matrices[2, i+1, :3, :3] = Rotation.from_rotvec([1., 0, 0]).as_matrix()
            matrices[3, i+1, :3, :3] = Rotation.from_rotvec([np.pi, 0, 0]).as_matrix()
        left = drive(skin, matrices, 'L')
        self.assertTrue((left[1, :2] > 0).all() and left[2, 2] > 0)
        self.assertFalse(left[[0, 3]].any() or left[1, 2] or left[2, :2].any())
        matrices[:, :, :3, :3] = Rotation.from_rotvec([.2, -.7, .3]).as_matrix() @ matrices[:, :, :3, :3]
        np.testing.assert_allclose(left, drive(skin, matrices, 'R'), atol=1e-12)
        y = ramp(np.linspace(-.1, 1.1, 2001))
        self.assertTrue(y[0] == 0 and y[-1] == 1 and np.all(np.diff(y) >= 0))

    def test_sparse_map_sums_both_lift_modes_and_retains_fixed_corners(self):
        rng = np.random.default_rng(17)
        ids = np.array([[0, 1, 2], [1, 2, 3], [2, 3, 0]])
        free = np.array([True, False, True, True])
        linear = rng.normal(size=(3, 3, 3, 3))
        values = rng.random((3, 2))
        basis = rng.normal(size=(3, 2, 3))
        z = rng.normal(size=(4, 2, 3))
        z[~free] = 0
        step = np.einsum('tm,tkmi->tki', values, z[ids])
        xyz = np.einsum('tkij,tkj->tki', linear, step)
        matrix = jacobian(ids, basis, linear, values, free)
        np.testing.assert_allclose(matrix @ z[free].ravel(), (basis @ xyz).ravel(), atol=1e-12)

    def test_strain_signed_face_and_adjacent_fold_gradients(self):
        rng = np.random.default_rng(791)
        edge = np.array([[.25, 0., 0.], [0., 2.35, 0.]]), rng.normal(size=(6, 12)) * .1
        planes = np.array([[[1., 0., 0.], [.1, .095, 0.]], [[1., 0., 0.], [0., -.2, .5]],
                           [[1., .5, .1], [0., .1, -.4]]])
        face = (planes, rng.normal(size=(18, 12))*.08, np.array([[0., 0., 1.]] * 3),
                np.array([[0, 1], [1, 2]]), np.array([.78, .68]))
        z = rng.normal(size=12)*.05
        for anchor in (None, z*.6):
            loss = energy(edge, face, np.eye(2), .02, anchor)
            numerical = [(loss(z+h)[0]-loss(z-h)[0])/2e-7 for h in np.eye(12)*1e-7]
            np.testing.assert_allclose(loss(z)[1], numerical, atol=1e-7)

    def test_nonlinear_driver_retains_packed_parent_keys_and_subdivides_curvature(self):
        t = np.array([0., .190123, .64, 1.], dtype='<f4')
        fun = lambda x: np.column_stack((x**2, x))
        times, values = refine(t, fun, [.08, .003])
        self.assertGreater(len(times), len(t))
        np.testing.assert_array_equal(times[np.searchsorted(times, t)], t)
        q = np.linspace(0., 1., 503)
        self.assertLess((abs(interpolate(times, values, q)-fun(q)) @ [.08, .003]).max(), 2.01e-6)
        with self.assertRaisesRegex(ValueError, 'clock'):
            refine(np.zeros(4), fun, [.08, .003])
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            refine(t, lambda x: fun(x)*np.nan, [.08, .003])

    def test_victory_is_a_pack_only_control_with_both_source_and_motion_pins(self):
        data, dense, receipt, _, _ = source('victory')
        self.assertEqual((receipt['index'], receipt['clip'], receipt['asset']), (65, 'Victory', None))
        self.assertEqual(data['source_sha256'], ADDON.sha256)
        self.assertEqual((receipt['animation_sha256'], sha256(encoded(data)+b'\n').hexdigest()), PACK_ONLY['victory'])
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertFalse(receipt['movement_approved'] or receipt['public_ready'])
        self.assertNotIn('victory', PROFILES)
        self.assertEqual(set(INTERVALS), {'jumping-jack', 'push-up'})
        with mock.dict(PACK_ONLY, victory=(PACK_ONLY['victory'][0], '0'*64)):
            with self.assertRaisesRegex(ValueError, 'pack-only motion'):
                source('victory')

    def test_unregistered_or_changed_parent_cannot_create_study(self):
        with TemporaryDirectory() as tmp, mock('motion_clips.OUTPUT', Path(tmp).resolve()):
            folder = directory('prior') / 'push-up'
            folder.mkdir(parents=True)
            (folder / 'diagnostic.glb').write_bytes(b'bad')
            for key in ('push-up', '../unknown', 'sprint-control'):
                with self.assertRaises(ValueError):
                    export('new', key, 'prior', 'unused', 'unused')
            self.assertFalse(directory('new').exists())

    def test_older_registered_elbow_refused_before_first_member_or_motion_write(self):
        inputs = {'push-up': b'p', 'jumping-jack': b'j'}
        with TemporaryDirectory() as tmp, mock('motion_clips.OUTPUT', Path(tmp).resolve()), \
                mock('motion_clip_review.inventory_inputs', return_value=inputs), \
                mock('motion_clip_review.generate') as generate, mock('motion_clip_build.measure_source') as measure, \
                mock('motion_clip_wrist_fit.checked_fit'), mock('motion_clip_shoulder.checked_shoulder'), \
                mock('motion_clip_surface.checked_surface'), mock('motion_clip_build.checked_fit'), \
                mock('motion_clip_build.checked_shoulder'), mock('motion_clip_build.checked_surface'):
            old = directory('older') / 'elbow-fit.json'
            old.parent.mkdir()
            data = b'{}\n'
            old.write_bytes(data)
            with mock('motion_clip_elbow.REGISTERED', (sha256(data).hexdigest(),)):
                self.assertEqual(checked_elbow(old), {})
                for options in [dict(toe_roll=True), dict(toe_roll=True, distal_fit=True)]:
                    with self.assertRaisesRegex(ValueError, 'frozen elbow'):
                        retarget('out', 'inventory', 'a'*64, [], 'wrist', shoulder_fit='shoulder',
                                 surface_fit='surface', elbow_fit='older', planted_fit=True,
                                 crossings_only=True, **options)
                with self.assertRaisesRegex(ValueError, 'frozen elbow'):
                    build_folder(directory('out')/'push-up', old, surface_path=old, shoulder_path=old,
                                 elbow_path=old, planted_fit=True, distal_fit=True)
            generate.assert_not_called()
            measure.assert_not_called()
            self.assertFalse(directory('out').exists())


JUMP = 'c11-direct-01'
PUSH = 'c11-20261215'
ELBOW = 'c8-shape-02'


@unittest.skipUnless(all((directory(run) / key / 'diagnostic.glb').is_file()
                         for run, key in zip((JUMP, PUSH), INTERVALS)) and
                     (directory(ELBOW) / 'elbow-fit.json').is_file(), 'Local C11 controls unavailable')
class RealFlankTests(unittest.TestCase):
    def test_expanded_domain_is_welded_and_avoids_elbow_wrist_and_support(self):
        _, playback = control(JUMP, 'jumping-jack', ELBOW)
        skin = playback.skin
        for side in 'LR':
            weld, active = patch(skin, side)
            self.assertFalse((active & region(skin)[1]).any())
            self.assertFalse((active & masks(skin, side)['wrist_boundary']).any())
            self.assertTrue((skin['attributes']['POSITION'][active, 1] < 1.12).any())
            np.testing.assert_array_equal(active, active[weld])
            rows, free, *_ = domain(skin, side)
            self.assertTrue((~free).any())
            np.testing.assert_array_equal(rows[free], np.unique(weld[active]))
        self.assertTrue(patch(skin, 'R')[1][49496])
        self.assertFalse(patch(skin, 'R')[1][58453])

    def test_original_patch_cannot_span_fixed_endpoints_even_at_twice_rest_length(self):
        clip, play = control(JUMP, 'jumping-jack', ELBOW)
        skin = play.skin
        chain = [49496, 60766, 22868, 60754, 31668, 60753, 40591, 60738, 53177, 58430, 48723,
                 58396, 44284, 58399, 39846, 58373, 44278, 58397, 35283, 58174, 35279, 58394,
                 44283, 58447, 35380, 58453]
        weld, _ = patch(skin, 'R')
        faces = weld[skin['tri']]
        pairs = np.stack([faces, np.roll(faces, 1, axis=1)], axis=-1).reshape(-1, 2)
        for u, v in zip(chain, chain[1:]):
            self.assertTrue((((pairs[:, 0] == u) & (pairs[:, 1] == v)) |
                             ((pairs[:, 0] == v) & (pairs[:, 1] == u))).any())
        rest = norm(np.diff(skin['attributes']['POSITION'][chain].astype(float), axis=0))
        self.assertGreaterEqual(rest.min(), .0005)
        end = play.posed(clip.world(clip.duration), clip.duration)
        distance = norm(end[chain[0]] - end[chain[-1]])
        self.assertAlmostEqual(rest.sum(), .21553268443, places=8)
        self.assertGreater(distance, 2.23 * rest.sum())
