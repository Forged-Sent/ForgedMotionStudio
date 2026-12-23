"""Actual MPFB shoulder witnesses, distinct from exercise or human acceptance."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from hand_cycle_validate import measure_deformation, prepare_deformation
from motion_clip_build import build_folder
from motion_clip_holdout import source
from motion_clip_rig import bind_body
from motion_clip_shoulder import checked_shoulder, control, objective, patch, seed, shoulder_skin
from motion_clip_strain import doubled_areas, failed, fixed_tracks, norm, shared_pairs, split_edge
from motion_clips import PROFILES, candidate, directory


class ShoulderTests(unittest.TestCase):
    def test_correct_number_of_edges_cannot_replace_the_frozen_identities(self):
        fabricated = {(i, i + 1) for i in range(50)}
        with self.assertRaisesRegex(ValueError, 'shared identities'):
            shared_pairs([fabricated, fabricated])

    def test_held_out_source_is_never_a_registered_exercise(self):
        data, dense, receipt, clip, _ = source()
        self.assertEqual((receipt['clip'], receipt['index'], receipt['targets']), ('Crawl', 11, 198))
        self.assertEqual(dense['frames'][::8], data['frames'])
        self.assertAlmostEqual(clip.duration, 41/24, places=6)
        self.assertEqual(receipt['generation_state'], 'research-only')
        self.assertFalse(receipt['public_ready'] or receipt['movement_approved'])
        self.assertNotIn('crawl-control', PROFILES)
        with self.assertRaises(ValueError):
            candidate('crawl-control')

    def test_real_crawl_shear_fails_area_even_with_three_ordinary_edges(self):
        # Face 10446 at 617/384 s, diagnostic 72ebfe97038aa6a6…
        # Freeze just its decoded witness so the test needs no private run folder.
        skin = body(*bind_body())
        rows = skin['tri'][10446]
        self.assertEqual(rows.tolist(), [30808, 58408, 35368])
        rest = skin['attributes']['POSITION'][rows].astype(float)
        posed = np.array([[-.17192336742, .14923482614, .44337724087],
                           [-.17365404671, .15159935058, .44809411649],
                           [-.17018225158, .14683420968, .43862352229]])
        face = np.array([[0, 1, 2]])
        ratio = doubled_areas(posed, face) / doubled_areas(rest, face)
        self.assertAlmostEqual(float(ratio[0]), .00164919, places=6)
        result = measure_deformation(posed, prepare_deformation(rest, face, np.ones(3, bool)))
        self.assertEqual((result['below_half'], result['over2']), (0, 0))
        self.assertEqual(result['triangles_below_tenth_area'], 1)
        self.assertFalse(result['passed'])

    def test_actual_bind_discontinuity_spans_co_moving_joint_slots(self):
        g, b = bind_body()
        skin = body(g, b)
        clip = Clip(g, b)
        a = skin['attributes']
        pair = [2823, 44200]
        slots = np.array(skin['names'])[a['JOINTS_0'][pair]]
        self.assertEqual(slots[:, 3].tolist(), ['breast.R', 'upperarm02.R'])
        mass = (np.isin(slots, ['upperarm01.R', 'upperarm02.R']) * a['WEIGHTS_0'][pair]).sum(axis=1)
        self.assertAlmostEqual(float(mass[1] - mass[0]), .21449055, places=6)
        rest = clip.world(0.)
        op = np.array([rest[i] for i in skin['joints']]) @ skin['ibm']
        direct, _, terms = split_edge(clip, skin, op[None], pair)
        length = norm(np.diff(a['POSITION'][pair].astype(float), axis=0))[0]
        self.assertAlmostEqual(length * 1000, 6.448055, places=5)
        self.assertLess(abs(float(norm(direct)[0]) - length), 1e-6)
        self.assertAlmostEqual(terms['upperarm01.R'][0], float(mass[1] - mass[0]), places=6)
        self.assertLess(max(norm(t[1]).max() for t in terms.values()), 1e-6)

    def test_split_accounts_for_nested_weight_changes_and_root_translation(self):
        skin = dict(joints=[2, 5, 9], names=['chest', 'shoulder', 'arm'],
                    attributes=dict(POSITION=np.array([[1., 0., 0.], [1., .01, 0.]]),
                                    JOINTS_0=np.array([[0, 1, 2, 0]] * 2),
                                    WEIGHTS_0=np.array([[.5, .25, .25, 0.], [.4, .1, .5, 0.]])))
        op = np.tile(np.eye(4), (2, 3, 1, 1))
        op[1, :, 0, 3] = [10, 11, 13]
        clip = type('Rig', (), {'parent': {5: 2, 9: 5}})
        direct, same, terms = split_edge(clip, skin, op, [0, 1])
        np.testing.assert_allclose(direct, [[0, .01, 0], [.6, .01, 0]], atol=1e-14)
        np.testing.assert_allclose(norm(same), .01)
        self.assertAlmostEqual(terms['shoulder'][1][1, 0], .1)
        self.assertAlmostEqual(terms['arm'][1][1, 0], .5)
        self.assertEqual(failed(np.array([.4999, .5, 2., 2.0001])).tolist(), [True, False, False, True])
        with self.assertRaises(ValueError):
            failed(np.array([np.nan]))

    def test_same_side_and_welded_patch_excludes_hand_foot_and_elbow(self):
        skin = body(*bind_body())
        a = skin['attributes']
        rows, weld, active, edges, ids, mass = patch(skin)
        pts = a['POSITION'][rows].astype(float)
        joints, weights = seed(pts, active, edges, ids, mass)
        labels = np.array(skin['names'])[joints]
        for name, sign in (('.L', 1), ('.R', -1)):
            side = np.char.endswith(labels, name)
            self.assertTrue(side.any())
            self.assertTrue((pts[active, 0][side.any(axis=1)] * sign > 0).all())
        self.assertFalse(np.char.startswith(labels, 'lowerarm').any())
        np.testing.assert_allclose(weights.sum(axis=1), 1.)
        self.assertTrue((weights >= 0).all())
        active_rows = np.isin(weld, rows[active])
        self.assertTrue(active_rows[[2823, 44200, 24225, 64702]].all())
        self.assertFalse(active_rows[[16053, 29115]].any())
        self.assertLess(np.sum(active_rows), 9000)

    def test_normalized_fit_gradient_with_fixed_boundary(self):
        rng = np.random.default_rng(742)
        edges = np.array([[0, 1], [1, 2], [2, 3]])
        initial = np.full((4, 4), .25)
        field = rng.normal(size=(3, 4, 4, 3))
        loss, decode, x, bounds = objective(field, initial, field[:, :, 1], edges,
                                             np.array([.2, .7, 4.]), np.array([False, True, True, True]))
        self.assertTrue(all(lo == hi for lo, hi in bounds[:4]))
        np.testing.assert_allclose(decode(x)[0], initial)
        _, gradient = loss(x)
        for i in range(4, len(x)):
            step = np.zeros_like(x)
            step[i] = 1e-5
            numeric = (loss(x + step)[0] - loss(x - step)[0]) / 2e-5
            self.assertAlmostEqual(numeric, gradient[i], delta=1e-5)

    def test_untrusted_fit_and_missing_control_fail_closed(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / 'fit.json'
            path.write_bytes(b'{"vertices":[],"public_ready":true}')
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                checked_shoulder(path)
            with self.assertRaisesRegex(ValueError, 'wrist fit'):
                build_folder(Path(scratch) / 'push-up', shoulder_path=path)
            with self.assertRaisesRegex(ValueError, 'Unregistered'):
                shoulder_skin({}, {})

    @unittest.skipUnless((directory('final-proof') / 'jumping-jack/diagnostic.glb').exists(),
                         'Requires the private frozen diagnostic controls')
    def test_real_exported_peak_and_counterfactual_on_each_clip(self):
        for key, pair, t, peak, driver, mm in (
            ('jumping-jack', [2823, 44200], 0., 9.233449, 'clavicle.R', 18.210),
            ('push-up', [24225, 64702], 37/24, 6.363253, 'spine01', 48.709),
        ):
            clip, skin = control(directory('final-proof') / key)
            fixed_tracks(clip, clip)
            world = clip.world(t)
            op = np.array([world[i] for i in skin['joints']]) @ skin['ibm']
            edge, same, terms = split_edge(clip, skin, op[None], pair)
            length = norm(np.diff(skin['attributes']['POSITION'][pair].astype(float), axis=0))[0]
            np.testing.assert_allclose(edge, np.diff(posed_vertices(skin, world)[pair], axis=0), atol=1e-12)
            self.assertAlmostEqual(float(norm(edge)[0] / length), peak, places=5)
            self.assertFalse(failed(norm(same) / length).any())
            self.assertAlmostEqual(float(norm(terms[driver][1])[0] * 1000), mm, delta=.002)
            doc = dict(clip.gltf, nodes=clip.gltf['nodes'][::-1])
            with self.assertRaisesRegex(ValueError, 'nodes'):
                fixed_tracks(clip, Clip(doc, clip.blob))
