"""Fixed banks, clearance, remaining compression and exact replay of the elbow experiment."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, masks, posed_vertices
from hand_elbow_diagnostics import crossing_flags
from hand_upper_limb_reference import interval_crossings
from motion_clip_crease import INTERVALS, SPRINT, adjacent, expanded, objective, separation
from motion_clip_elbow import CONTROLS, CREASE_SHA, checked_elbow, elbow_digest, elbow_skin, patch as old_patch
from motion_clip_holdout import PACK_ONLY, source, witnesses
from motion_clip_rig import bind_body
from motion_clip_shoulder import control
from motion_clip_strain import GEOMETRY, failed, fixed_tracks, norm, split_edge
from motion_clips import BASIC, PROFILES, directory, encoded, pinned_glb


class CreaseTests(unittest.TestCase):
    def test_pack_only_control_is_not_a_profile_or_a_training_pose(self):
        data, dense, receipt, _, _ = source('swim')
        self.assertEqual((receipt['clip'], receipt['index'], receipt['asset']), ('Swim_Fwd', 67, None))
        self.assertEqual(data['source_sha256'], BASIC.sha256)
        self.assertEqual((receipt['animation_sha256'], sha256(encoded(data) + b'\n').hexdigest()), PACK_ONLY['swim'])
        self.assertEqual(data['frames'], dense['frames'][::8])
        self.assertEqual(receipt['generation_state'], 'research-only')
        self.assertFalse(receipt['movement_approved'] or receipt['public_ready'])
        self.assertNotIn('swim', PROFILES)
        self.assertNotIn('swim-control', INTERVALS)
        self.assertIn('sprint-control', INTERVALS)
        with patch.dict(PACK_ONLY, swim=('0' * 64, PACK_ONLY['swim'][1])):
            with self.assertRaisesRegex(ValueError, 'pack-only'):
                source('swim')

    def test_spare_slot_and_fixed_wrist(self):
        skin = body(*bind_body())
        prepared, weld, slots = expanded(skin)
        active = slots.any(axis=1)
        # The bare athlete has additional pure arm rows. The frozen shoulder
        # fit already mixes some of those points with the torso.
        self.assertEqual((int(active.sum()), len(np.unique(weld[active]))), (2010, 1678))
        self.assertFalse(old_patch(skin)[1][6103].any())
        attrs = skin['attributes']
        indices = prepared['attributes']['JOINTS_0']
        self.assertFalse(((indices != attrs['JOINTS_0']) & (attrs['WEIGHTS_0'] > 0)).any())
        self.assertEqual(np.array(skin['names'])[indices[6103, :2]].tolist(), ['lowerarm01.R', 'upperarm02.R'])
        np.testing.assert_array_equal(slots[6103], [-1, 1, 0, 0])
        np.testing.assert_array_equal(slots, slots[weld])
        np.testing.assert_array_equal(slots.sum(axis=1), 0)
        for side in 'LR':
            distal = masks(skin, side)
            self.assertFalse(active[distal['hand'] | distal['wrist_boundary']].any())

    def test_identity_cannot_supply_a_separation_plane(self):
        skin = body(*bind_body())
        p = np.zeros((2, 3))
        with self.assertRaisesRegex(ValueError, 'Missing flexed'):
            separation(skin, np.tile(np.eye(4), (1, 163, 1, 1)), p, p[None], p[None],
                       np.ones(2, bool), initial=True)

    def test_fold_and_plane_gradients_accumulate_at_shared_faces_and_rows(self):
        rng = np.random.default_rng(29115)
        z = np.array([.12, -.05, .09, .04])
        directions = np.eye(4) * 1e-7
        e = (np.array([[.2, 0., 0.], [2.1, 0., 0.]]), rng.normal(size=(6, 4)) * .04,
             np.array([True, False]), np.array([False, True]))
        faces = np.array([[0, 1, 2], [2, 1, 3], [3, 1, 4]])
        neighbors = adjacent(faces).T
        np.testing.assert_array_equal(neighbors, [[0, 1], [1, 2]])
        tangents = np.array([[[1., 0., 0.], [0., .05, 0.]], [[1., 0., 0.], [0., -.05, .05]],
                             [[1., 0., 0.], [0., .3, .02]]])
        f = (tangents, rng.normal(size=(18, 4)) * .03, np.array([[0., 0., 1.]] * 3), neighbors)
        plane = (np.array([1, 1, 3]), np.array([-.5, -.4, .2]), np.array([.8, -.5, -.2]))
        for stage in range(3):
            loss = objective(e, f, plane, np.eye(4), stage, 3., .02)
            finite = [(loss(z + h)[0] - loss(z - h)[0]) / 2e-7 for h in directions]
            np.testing.assert_allclose(loss(z)[1], finite, atol=1e-7)


FIT = directory('c7-crease-01') / 'elbow-fit.json'
OLD = directory('c6-elbow-01') / 'elbow-fit.json'
PARENT = directory('c5-20261215')
EXPORTED = directory('c7-20261215')
PINS = {
    'jumping-jack': '6e4585e1ba0c7cc421e83ee3e944c0b37ca9cf98687bc3e8155db24568ee1ad7',
    'push-up': '36cd79567a2adf0bec660280e6886bd5c3871004ba5fd1ab8d1a056deb2b2be8',
}


@unittest.skipUnless(FIT.is_file() and OLD.is_file() and
                     all((PARENT / key / 'diagnostic.glb').is_file() for key in CONTROLS),
                     'Requires the frozen private elbow fields and contact controls')
class FrozenCreaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = checked_elbow(FIT)
        g, b, _ = pinned_glb(PARENT / 'push-up/diagnostic.glb', CONTROLS['push-up'])
        cls.clip = Clip(g, b)
        cls.parent = body(g, b)
        cls.before = elbow_skin(cls.parent, checked_elbow(OLD))
        cls.after = elbow_skin(cls.parent, cls.record)

    @unittest.skipUnless(all((EXPORTED / k / 'diagnostic.glb').exists() and
                             (directory('final-proof') / k / 'diagnostic.glb').exists() and
                             (directory('c1-isolation') / (k + '.json')).exists() for k in PINS),
                         'Requires the three private export and isolation runs')
    def test_original_shared_edges_on_every_exported_clock(self):
        pairs = witnesses('c1-isolation')
        ids = np.unique(pairs)
        self.assertEqual((len(pairs), len(ids)), (50, 83))
        for key, pin in PINS.items():
            original = directory('final-proof') / key
            raw = (original / 'geometry.json').read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), GEOMETRY[key])
            report = json.loads(raw)
            times = [r['time_s'] for r in report['samples'] + report['holdouts']]
            self.assertEqual(len(times), 498 if key == 'jumping-jack' else 602)
            g, b, _ = pinned_glb(EXPORTED / key / 'diagnostic.glb', pin)
            revised = Clip(g, b), body(g, b)
            pg, pb, _ = pinned_glb(PARENT / key / 'diagnostic.glb', CONTROLS[key])
            parent = body(pg, pb)
            fixed_tracks(Clip(pg, pb), revised[0])
            for attr in ('JOINTS_0', 'WEIGHTS_0'):
                np.testing.assert_array_equal(parent['attributes'][attr][ids],
                                              revised[1]['attributes'][attr][ids])
            # Historical failures use POSITION as denominator. The ordinary
            # full-body acceptance gate uses the reconstructed bind separately.
            for old, (clip, skin) in ((True, control(original)), (False, revised)):
                transforms = []
                for t in times:
                    world = clip.world(t)
                    transforms.append(np.stack([world[i] for i in skin['joints']]) @ skin['ibm'])
                operators = np.stack(transforms)
                lengths, equal = [], []
                for pair in pairs:
                    a, b = skin['attributes']['POSITION'][pair].astype(float)
                    edge, same, _ = split_edge(clip, skin, operators, pair)
                    lengths.append(norm(edge) / norm(b - a))
                    equal.append(norm(same) / norm(b - a))
                ratios = np.array(lengths)
                if old:
                    self.assertTrue(((ratios > 2.).sum(axis=0) == 46).all())
                    self.assertTrue(((ratios < .5).sum(axis=0) == 4).all())
                    self.assertFalse(failed(np.array(equal)).any())
                else:
                    self.assertFalse(failed(ratios).any())

    def test_fixed_banks_and_nonlocal_piercing_at_depth(self):
        # All six points of this pair were immobile in the two-bone fit.
        pairs = np.array([[11050, 28392], [75212, 75573]])
        tri = self.parent['tri']
        _, weld, slots = expanded(self.parent)
        active = slots.any(axis=1)
        self.assertEqual((int(active.sum()), len(np.unique(weld[active]))), (1794, 1524))
        self.assertFalse(old_patch(self.parent)[1][tri[pairs[0]]].any())
        world = self.clip.world(.75)
        x, y, z = [posed_vertices(s, world) for s in (self.parent, self.before, self.after)]
        np.testing.assert_array_equal(x[tri[pairs[0]]], y[tri[pairs[0]]])
        self.assertGreater(norm(z[6103] - x[6103]), .010)
        self.assertAlmostEqual(float(self.after['attributes']['WEIGHTS_0'][6103, 1]), .10805097, places=7)
        for points, expected in ((y, pairs.tolist()), (z, [])):
            np.testing.assert_equal(pairs[crossing_flags(points, tri, pairs)[0]].tolist(), expected)
            self.assertEqual([list(p) for p in interval_crossings(points, tri, pairs)], expected)

    def test_new_regression_and_recovered_edge_are_both_real_weight_gradients(self):
        # The parent flattens partway through flexion and reopens at depth.
        # Evaluate each extremum at its own clock, including the off-grid miss.
        for pair, time, minimum, old_time, old_min in (
                ([16053, 29115], .75, .503951, 431/384, .035601),
                ([16074, 24804], 6031/6144, .450141, None, None),
                ([53684, 59998], .75, .314628, 149/384, .162521)):
            world = self.clip.world(time)
            operators = np.stack([world[j] for j in self.parent['joints']]) @ self.parent['ibm']
            length = norm(np.diff(self.parent['attributes']['POSITION'][pair].astype(float), axis=0))[0]
            old = norm(np.diff(posed_vertices(self.parent, world)[pair], axis=0))[0] / length
            self.assertGreater(old, .5)
            if old_time is not None:
                prior = posed_vertices(self.parent, self.clip.world(old_time))[pair]
                self.assertAlmostEqual(float(norm(prior[1] - prior[0]) / length), old_min, places=5)
            edge, same, terms = split_edge(self.clip, self.after, operators[None], pair)
            self.assertAlmostEqual(float(norm(edge)[0] / length), minimum, places=5)
            self.assertGreater(norm(same)[0] / length, .5)
            self.assertTrue(any(k.startswith('lowerarm01.') for k in terms))

    def test_exact_replay_and_rejection(self):
        self.assertEqual(elbow_digest(self.record), CREASE_SHA)
        self.assertEqual(self.record['sprint_sha256'], SPRINT)
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            elbow_skin(self.parent, dict(self.record, sprint_sha256='0' * 64))
        with self.assertRaises(ValueError):
            elbow_skin(self.after, self.record, transfer=True)
        for key, pin in CONTROLS.items():
            g, b, _ = pinned_glb(PARENT / key / 'diagnostic.glb', pin)
            parent = body(g, b)
            revised = elbow_skin(parent, self.record)
            bind = Clip(dict(g, animations=[]), b).world(0.)
            before, after = (posed_vertices(s, bind) for s in (parent, revised))
            self.assertLess(norm(after - before).max(), 1e-6)
            keep = np.ones(len(before), bool)
            keep[self.record['vertices']] = False
            for time in (0., .75):
                world = Clip(g, b).world(time)
                np.testing.assert_array_equal(posed_vertices(parent, world)[keep], posed_vertices(revised, world)[keep])
