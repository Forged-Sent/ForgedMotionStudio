"""Pose-space elbow controls, coupling, off-grid playback and exact immutable inputs."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation
from hand_cycle_validate import measure_deformation, prepare_deformation
from motion_clip_corrective import NAMES, SAMPLES, drive, energy, region, stretch_cost, vector_map
from motion_clip_driver import audit, compare, refine, switches
from motion_clip_elbow import CONTROLS, CORRECTIVE_SHA, checked_elbow, elbow_digest, elbow_skin
from motion_clip_holdout import PACK_ONLY, source
from motion_clip_rig import bind_body
from motion_clip_shapes import Playback, append_shapes, verify_derivative
from motion_clip_strain import fixed_tracks, norm
from motion_clips import BASIC, PROFILES, directory, encoded, pinned_glb


class FieldTests(unittest.TestCase):
    def test_changes_in_bend_are_subdivided_once_per_interval(self):
        times = np.arange(4)
        v = np.array([[1., 0., 0., 1.], [0., .5, .1, 0.], [0., 0., .3, 0.], [1., 0., 0., .1]])
        np.testing.assert_array_equal(switches(times, v), [0, 2])
        v[2, :2] = .1
        with self.assertRaisesRegex(ValueError, 'signed driver'):
            switches(times, v)
        with self.assertRaisesRegex(ValueError, 'Unexpected diagnostic'):
            audit('unused', 'unused', '../outside', '0'*64, 'unused')

    def test_separate_drivers_are_pose_based_and_neutral_at_bind(self):
        skin = body(*bind_body())
        op = np.tile(np.eye(4), (3, 163, 1, 1))
        a, b, c = [skin['names'].index(n + '.L') for n in ('upperarm01', 'lowerarm01', 'wrist')]
        x, y, z = np.linalg.inv(skin['ibm'])[[a, b, c], :3, 3]
        axis = np.cross(y-x, z-y)
        op[1:, b, :3, :3] = Rotation.from_rotvec(np.array([[.7], [-1.1]]) * axis / norm(axis)).as_matrix()
        expected = [[0, 0, 0, 0], [.5, 0, 0, 0], [0, 1, 0, 0]]
        np.testing.assert_allclose(drive(skin, op), expected, atol=1e-7)
        global_turn = Rotation.from_rotvec([.4, -.6, .1]).as_matrix()
        op[:, :, :3, :3] = global_turn @ op[:, :, :3, :3]
        np.testing.assert_allclose(drive(skin, op), expected, atol=1e-7)

    def test_whole_patch_is_welded_and_disjoint_from_contact_rows(self):
        skin = body(*bind_body())
        weld, active = region(skin)
        self.assertEqual((int(active.sum()), len(np.unique(weld[active]))), (2010, 1678))
        np.testing.assert_array_equal(active, active[weld])
        for side in 'LR':
            fixed = masks(skin, side)
            self.assertFalse(active[fixed['wrist_boundary'] | fixed['hand']].any())
        broken = deepcopy(skin)
        i = np.flatnonzero(active)[0]
        broken['attributes']['JOINTS_0'][i, 0] = skin['names'].index('wrist.L')
        with self.assertRaisesRegex(ValueError, 'influence'):
            region(broken)

    def test_displacement_derivatives_couple_modes_points_and_neighbors(self):
        rng = np.random.default_rng(75270)
        ids = np.array([[0, 1, 2], [1, 3, 2], [1, 3, 2]])
        t = np.array([1, 1, 0])
        m = np.array([[0, 1, 1, 0], [1, 0, 0, 1]])
        linear = rng.normal(size=(2, 4, 3, 3))
        z = rng.normal(size=(2, 4, 3))
        basis = rng.normal(size=(3, 2, 3))
        jac = vector_map(t, ids, basis, linear, m)
        points = np.einsum('tnij,tnj->tni', linear, z[m, np.arange(4)])
        np.testing.assert_allclose(jac @ z.ravel(), (basis @ points[t[:, None], ids]).ravel(), atol=1e-12)

    def test_hidden_shear_with_three_healthy_lengths(self):
        # The opposite corners stay separated, even as the altitude vanishes.
        t = np.array([[[1., .1, 0.], [-.8, .1, 0.]]])
        x, y = t[0]
        lengths = [norm(x), norm(y), norm(y-x)/np.sqrt(2.)]
        self.assertTrue(all(.5 < value < 2 for value in lengths))
        self.assertGreater(norm(np.cross(x, y)), .1)
        self.assertGreater(stretch_cost(t, False)[0], .1)

    def test_coupled_energy_gradient_including_high_shear_and_final_anchor(self):
        rng = np.random.default_rng(5322)
        z = rng.normal(size=12) * .02
        edge = np.array([[.18, 0., 0.], [2.15, 0., 0.]]), rng.normal(size=(6, 12)) * .03
        planes = np.array([[[1., 0., 0.], [0., .09, 0.]], [[1., 0., 0.], [0., -.13, 0.]],
                           [[2.4, .2, 0.], [0., 1., 0.]]])
        face = (planes, rng.normal(size=(18, 12)) * .04, np.array([[0., 0., 1.]] * 3),
                np.array([[0, 1], [1, 2]]), np.array([.63, .87]))
        for anchor in (None, np.ones_like(z) * .1):
            loss = energy(edge, face, np.eye(4), .06, anchor)
            numerical = [(loss(z + h)[0] - loss(z - h)[0]) / 2e-7 for h in np.eye(len(z))*1e-7]
            np.testing.assert_allclose(loss(z)[1], numerical, atol=1e-7)

    def test_held_out_swim_idle_requires_both_exact_hashes(self):
        data, dense, receipt, _, _ = source('idle')
        self.assertEqual((receipt['index'], receipt['clip'], receipt['asset']), (68, 'Swim_Idle', None))
        self.assertEqual(data['source_sha256'], BASIC.sha256)
        self.assertEqual((receipt['animation_sha256'], sha256(encoded(data) + b'\n').hexdigest()), PACK_ONLY['idle'])
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertFalse(receipt['public_ready'] or receipt['movement_approved'])
        self.assertNotIn('idle-control', SAMPLES)
        self.assertNotIn('idle', PROFILES)
        with patch.dict(PACK_ONLY, idle=('0'*64, PACK_ONLY['idle'][1])):
            with self.assertRaisesRegex(ValueError, 'pack-only'):
                source('idle')


FIT = directory('c8-shape-02') / 'elbow-fit.json'
PARENT = directory('c5-20261215')
BATCH = directory('c8-20261215')
if not (BATCH / 'jumping-jack/diagnostic.glb').is_file():
    BATCH = directory('c8-direct-01')
PINS = {
    'push-up': 'd0b9c912615e3626c9acd9aa3248b398f1f7d3c649b46b93da55105f651a10c8',
    'jumping-jack': '58e5efdd739596a4da921b4ccc36263c7e24c490674146e269786678f99f0678',
}


@unittest.skipUnless(FIT.is_file() and all((PARENT / k / 'diagnostic.glb').exists() for k in CONTROLS),
                     'Requires the frozen elbow field and private parents')
class FrozenFieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = checked_elbow(FIT)
        g, b, _ = pinned_glb(PARENT / 'push-up/diagnostic.glb', CONTROLS['push-up'])
        cls.original = Clip(g, b)
        cls.skin = elbow_skin(body(g, b), cls.record)
        from motion_clip_shoulder import replace_skin
        doc, blob = deepcopy(g), bytearray(b)
        replace_skin(doc, blob, body(g, b), cls.skin)
        cls.parent = Clip(deepcopy(doc), bytes(blob))
        cls.entry = append_shapes(doc, blob, cls.skin, cls.record)
        cls.clip = Clip(doc, bytes(blob))
        cls.playback = Playback(cls.clip, cls.skin, cls.record)

    def test_exact_base_tracks_and_zero_unanimated_weights(self):
        self.assertEqual(elbow_digest(self.record), CORRECTIVE_SHA)
        self.assertEqual(self.entry['targets'], NAMES)
        self.assertEqual(self.entry['samples'], 409)
        self.assertTrue(self.clip.blob.startswith(self.parent.blob))
        self.assertEqual(self.clip.gltf['meshes'][0]['weights'], [0.] * 4)
        self.assertEqual(self.clip.tracks, self.original.tracks)
        with self.assertRaisesRegex(ValueError, 'Unexpected morph'):
            fixed_tracks(self.original, self.clip)
        verify_derivative(self.original, self.clip, self.record)
        preservation(body(self.clip.gltf, self.clip.blob), self.skin)

    def test_negative_controls_for_receipt_driver_and_parent(self):
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            elbow_skin(self.skin, dict(self.record, offsets_m=[]))
        with self.assertRaisesRegex(ValueError, 'Missing corrective'):
            Playback(self.parent, self.skin, self.record)
        doc = deepcopy(self.clip.gltf)
        doc['animations'][0]['samplers'][-1]['interpolation'] = 'STEP'
        with self.assertRaisesRegex(ValueError, 'binding'):
            Playback(Clip(doc, self.clip.blob), self.skin, self.record)
        raw = bytearray(self.clip.blob)
        raw[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'driver'):
            Playback(Clip(self.clip.gltf, raw), self.skin, self.record)
        with self.assertRaisesRegex(ValueError, 'control'):
            verify_derivative(self.original, Clip(self.clip.gltf, raw), self.record)
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            self.playback.require_fixed([5322, 53681])

    def test_rebake_preserves_keys_and_reduces_error_at_the_measured_switch(self):
        t, v, changes = refine(self.clip, self.playback)
        self.assertEqual((len(t), len(changes)), (439, 2))
        old = self.playback.times, self.playback.values
        np.testing.assert_array_equal(v[np.searchsorted(t, old[0])], old[1])
        errors = compare(self.clip, self.playback, np.array([580/3072, 1.2657877802848816]),
                         dict(parent=old, refined=(t, v)))
        self.assertGreater(errors['parent']['peak_m'], 18e-6)
        self.assertLess(errors['refined']['peak_m'], 2e-6)

    def test_depth_and_off_grid_correct_crease_without_moving_fixed_rows(self):
        skin = self.skin
        active = self.playback.active
        prepared = prepare_deformation(skin['attributes']['POSITION'].astype(float), skin['tri'], active)
        for time in (.75, 6031/6144, 1.0506184895833333):
            world = self.clip.world(time)
            old = posed_vertices(skin, world)
            new = self.playback.posed(world, time)
            np.testing.assert_array_equal(new[~active], old[~active])
            self.assertFalse(measure_deformation(old, prepared)['passed'])
            self.assertTrue(measure_deformation(new, prepared)['passed'])
            self.assertLess(norm(new-old).max(), .005)
            if time == .75:
                i, j = 5322, 53681
                rest = skin['attributes']['POSITION'].astype(float)
                self.assertLess(norm(old[i]-old[j]) / norm(rest[i]-rest[j]), .327)
                self.assertGreater(norm(new[i]-new[j]) / norm(rest[i]-rest[j]), .55)

    @unittest.skipUnless(all((BATCH / k / 'diagnostic.glb').exists() for k in PINS), 'Requires both exports')
    def test_both_real_exports_preserve_original_controls(self):
        for key, pin in PINS.items():
            clip = Clip(*pinned_glb(BATCH / key / 'diagnostic.glb', pin)[:2])
            before = Clip(*pinned_glb(PARENT / key / 'diagnostic.glb', CONTROLS[key])[:2])
            verify_derivative(before, clip, self.record)
            self.assertEqual(len(clip.gltf['animations'][0]['channels']), 65 if key == 'push-up' else 61)
            self.assertEqual(len(clip.gltf['skins'][0]['joints']), 163)
            self.assertFalse(clip.gltf['asset']['extras']['diagnostic']['movement_approved'])
