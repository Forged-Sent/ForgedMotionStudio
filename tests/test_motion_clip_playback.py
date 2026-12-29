"""Source clock regression tests against the untouched CC0 actions."""

from hashlib import sha256
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import accessor, save
from motion_clip_dense import check_browser, driver_probes, error, plan, summary
from motion_clip_geometry import patches
from motion_clip_playback import ANGLE_RAD, SCHEMA, band, chord_peak, extrema, key_neighbors, playback_copy, split
from motion_clip_review import BLENDER, LIMIT
from motion_clip_scene import check_comparisons, diagnostic_keys, diagnostic_times
from motion_clip_shapes import Playback, reversal_times
from motion_clip_source_native import component_prediction
from motion_clips import ADDON, BASIC, OUTPUT, PROFILES, ROOT, directory, encoded, open_pack, pinned_glb, rig_hash, write


def metadata(action):
    return dict(schema=SCHEMA, source_clip=action['name'], engineering='BLOCKED',
                animation_sha256=sha256(encoded(action)).hexdigest(), movement_approved=False,
                eligible_for_assessment=False, public_ready=False)


class ArcTests(unittest.TestCase):
    def test_body_and_shape_slots_have_independent_key_fingerprints(self):
        body_slot, shape_slot = [SimpleNamespace(identifier=k) for k in ('rig', 'driver')]
        action = SimpleNamespace(slots=[body_slot, shape_slot])
        def owner(slot):
            return SimpleNamespace(animation_data=SimpleNamespace(action=action, action_slot=slot))
        def curve(name):
            point = SimpleNamespace(co=(1., .5), interpolation='LINEAR')
            return SimpleNamespace(data_path=name, array_index=0, keyframe_points=[point])
        bags = {s.identifier: SimpleNamespace(fcurves=[curve(s.identifier)]) for s in action.slots}
        def snapshot():
            return diagnostic_keys(owner(body_slot), owner(shape_slot), lambda a, s: bags[s.identifier])
        before = snapshot()
        bags['driver'].fcurves[0].keyframe_points[0].interpolation = 'CONSTANT'
        self.assertEqual(before['body'], snapshot()['body'])
        self.assertNotEqual(before['shapes'], snapshot()['shapes'])
        bags['driver'].fcurves.clear()
        with self.assertRaisesRegex(ValueError, 'Missing diagnostic curves'):
            snapshot()
        with self.assertRaisesRegex(ValueError, 'separate body and shape'):
            diagnostic_keys(owner(body_slot), owner(body_slot), None)

    def test_near_key_probes_include_both_clocks_and_nonuniform_shape_times(self):
        reversal = float(np.float32(.1887938976))
        knots = {0., float(np.float32(1/24)), reversal, 1.25}
        clock = diagnostic_times(knots, 1.25, 24, 192)
        self.assertEqual(clock, sorted(set(clock)))
        self.assertEqual(len(clock), 4 * len(knots) - 2)
        self.assertEqual((clock[0], clock[-1]), (0., 1.25))
        for t in knots:
            for rate in (24, 192):
                for direction in (-1, 1):
                    probe = t + direction * .000099 / rate
                    self.assertEqual(probe in clock, 0 < probe < 1.25)

    def test_incomplete_diagnostic_clock_cannot_be_measured(self):
        for keys in (set(), {1.}, {0., .9}, {0., 1., np.nan}, {0., 1., 2.}):
            with self.assertRaises(ValueError):
                diagnostic_times(keys, 1., 24, 192)
        with self.assertRaises(ValueError):
            diagnostic_times({0., 1.}, 1., 24, 24)

    def test_chord_extremum_matches_direct_numerical_search(self):
        t = np.linspace(0., 1., 40001)
        for theta in (.00002, .01, .25, .407, math.pi/2):
            u, peak = chord_peak(theta)
            actual = np.arctan2(t * np.sin(theta), 1-t+t*np.cos(theta))
            self.assertAlmostEqual(peak, 2 * np.max(abs(t*theta - actual)), delta=1e-9)
            self.assertLess(u, .5)
        for x in [-.1, math.pi, np.nan]:
            with self.assertRaises(ValueError):
                chord_peak(x)

    def test_split_uses_stored_seconds_and_shortest_arc_with_opposite_sign(self):
        theta = .41
        first, last = np.float32(128.), np.float32(128.041667)
        q = np.array([[0., 0., 0., 1.], [0., 0., -np.sin(theta), -np.cos(theta)]], '<f4')
        clock, v, (count,) = split([first, last], q)
        self.assertLessEqual(chord_peak(theta/count)[1], ANGLE_RAD)
        self.assertGreater(chord_peak(theta/(count-1))[1], ANGLE_RAD)
        self.assertEqual(q.tobytes(), v[[0, -1]].tobytes())
        u = (clock[:-1].astype(float)-first)/(last-first)
        np.testing.assert_allclose(np.arctan2(v[:-1, 2], v[:-1, 3]), u * theta, atol=7e-8)
        with self.assertRaisesRegex(ValueError, 'Unrepresentable'):
            split([first, np.nextafter(first, last)], q)
        with self.assertRaisesRegex(ValueError, 'Non-unit'):
            split([first, last], q * 2)
        with self.assertRaisesRegex(ValueError, 'clock'):
            split([last, first], q)

    def test_identical_and_antipodal_rotations_need_no_extra_key(self):
        q = np.array([[0., 1., 0., 0.], [0., -1., 0., 0.], [0., -1., 0., 0.]], '<f4')
        clock, values, counts = split([0., 1., 2.], q)
        self.assertEqual(counts, [1, 1])
        self.assertEqual(values.tobytes(), q.tobytes())
        np.testing.assert_array_equal(clock, [0., 1., 2.])

    def test_near_key_and_signed_band_boundaries_are_not_rounded(self):
        k = float(np.float32(23 / 24))
        times = key_neighbors([0., k, 1.25], 1.25)
        for sign in (-1, 1):
            self.assertIn(k + sign * .0001 / 24, times)
            self.assertIn(k + sign * .0001 / 192, times)
        self.assertGreater(min(times), 0)
        self.assertLess(max(times), 1.25)
        self.assertEqual(list(map(band, [-.001001, -.001, .001, .001001])), [-1, 0, 0, 1])
        self.assertFalse(error(np.array([[1e-5, 0., 0.], [0., 0., 0.]]),
                               np.zeros((2, 3)), 1, ['p'], k)['passed'])

    def test_browser_does_not_accept_a_playback_copy_as_source(self):
        section = dict(clip='test', duration=1., vertices=1, joints=['p'], times=[0.])
        info = dict(section, source=True, playback=True, source_sha256='s', motion_sha256='m')
        with self.assertRaisesRegex(ValueError, 'playback'):
            check_browser(dict(inputs_sha256='a', errors=[], source=info),
                          dict(source=section, source_sha256='s', motion_sha256='m'), 'a')

    def test_scene_requires_complete_passing_replay_but_preserves_the_negative_control(self):
        rest = np.zeros((2, 3))
        failed = summary([error(rest + .001, rest, 1, ['p'], 0.)])
        ok = summary([error(rest, rest, 1, ['p'], 0.)])
        pairs = dict(ordinary_original=failed, native_original=ok, browser_original=ok, copy_original=ok,
                     native_copy=ok, browser_copy=ok, browser_native=ok)
        check_comparisons(pairs, [0.], 1e-5)
        for changed in (dict(pairs, native_original=failed),
                        dict(pairs, ordinary_original=dict(failed, status='PASS')),
                        dict(pairs, native_original=dict(ok, failures=7)), dict(native_original=ok)):
            with self.assertRaises(ValueError):
                check_comparisons(changed, [0.], 1e-5)
        with self.assertRaises(ValueError):
            check_comparisons(pairs, [0., 1.], 1e-5)


class PackedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.b, _ = open_pack(ADDON)
        cls.skin = body(cls.g, cls.b)

    def test_derivatives_preserve_binary_prefix_rig_and_all_authored_keys(self):
        for index, additional in ((40, 821), (50, 170)):
            action = self.g['animations'][index]
            source = dict(self.g, animations=[action])
            meta = metadata(action)
            g, b, edits = playback_copy(source, self.b, meta)
            self.assertEqual(sha256(encoded(action)).hexdigest(), meta['animation_sha256'])
            self.assertTrue(b.startswith(self.b))
            self.assertEqual(rig_hash(g, b), ADDON.rig_sha256)
            self.assertEqual(sum(e['added'] for e in edits), additional)
            changes = {e['sampler']: e for e in edits}
            new, = g['animations']
            self.assertEqual(new['channels'], action['channels'])
            for channel in action['channels']:
                i = channel['sampler']
                old, after = action['samplers'][i], new['samplers'][i]
                if i not in changes:
                    self.assertEqual(old, after)
                    continue
                self.assertEqual(channel['target']['path'], 'rotation')
                self.assertEqual(after.get('interpolation', 'LINEAR'), 'LINEAR')
                keys = np.cumsum([0, *changes[i]['intervals']])
                for field in ('input', 'output'):
                    self.assertEqual(accessor(g, b, after[field])[keys].tobytes(),
                                     accessor(source, self.b, old[field]).tobytes())
            clip = Clip(g, b)
            self.assertEqual(clip.duration, Clip(source, self.b).duration)
            self.assertEqual(clip.world(0.), clip.world(float(np.float32(1/24))))
            self.assertGreater(len(extrema(clip)), len(extrema(Clip(source, self.b))))

    def test_frozen_jump_off_grid_failure_and_repaired_component_playback(self):
        action = self.g['animations'][40]
        doc = dict(self.g, animations=[action])
        g, b, _ = playback_copy(doc, self.b, metadata(action))
        original = Clip(doc, self.b)
        times = [742/768, 2971/3072, 785/3072, .9671427408854167]
        names = sorted(self.skin['names'])
        probes = dict(clip=action['name'], samples=[dict(time=t, joints=names, vertices=7399) for t in times])
        def predict(model, blob):
            return np.frombuffer(component_prediction(model, blob, probes), '<f4').reshape(len(times), 7465, 3)
        before, after = predict(doc, self.b), predict(g, b)
        for i, t in enumerate(times):
            world = original.world(t)
            xyz = posed_vertices(self.skin, world)
            if i < 2:
                residual = np.linalg.norm(before[i, :7399] - xyz, axis=1)
                # Predict the native witnesses. Float32 import noise can swap
                # the ranking of neighboring tips in the component model.
                self.assertAlmostEqual(residual[[7379, 7383][i]]*1e6, (939.065, 949.687)[i], delta=2.)
                self.assertAlmostEqual(residual.max()*1e6, (939.065, 949.687)[i], delta=2.)
            heads = [np.asarray(world[original.by_name[n]])[:3, 3] for n in names]
            self.assertLess(np.linalg.norm(after[i] - np.vstack((xyz, heads)), axis=1).max(), 1e-5)

    def test_approval_wrong_identity_and_duplicate_channel_are_rejected(self):
        action = self.g['animations'][40]
        for change in (dict(movement_approved=True), dict(public_ready=0), dict(eligible_for_assessment=True),
                       dict(source_clip='Pushup'), dict(animation_sha256='0'*64)):
            with self.assertRaises(ValueError):
                playback_copy(dict(self.g, animations=[action]), self.b, dict(metadata(action), **change))
        base, blob, _ = open_pack(BASIC)
        bad = base['animations'][78]
        with self.assertRaisesRegex(ValueError, 'Duplicate channel'):
            playback_copy(dict(base, animations=[bad]), blob, metadata(bad))

    @unittest.skipUnless(BLENDER.is_file(), 'Pinned Blender 4.5 toolchain unavailable')
    def test_native_arc_and_near_key_failures_need_separate_corrections(self):
        action = self.g['animations'][40]
        original = dict(self.g, animations=[action]), self.b
        copy = playback_copy(*original, metadata(action))[:2]
        key = float(np.float32(23/24))
        times = [0., 785/3072, key - .000099/24, key, 742/768, 2971/3072, 1.25]
        section = plan(original, times, 66)
        clip = Clip(*original)
        expected = []
        for t in times:
            world = clip.world(t)
            heads = [np.asarray(world[clip.by_name[n]])[:3, 3] for n in section['joints']]
            expected.append(np.vstack((posed_vertices(self.skin, world), heads)))
        # This one right toe vertex crosses the band in stock playback.
        # One vertex alone gives no evidence for a full support triangle.
        sole = patches(self.skin, PROFILES['jumping-jack'].contact, True)['sole.R']
        def in_band(pose):
            return [int(i) for i in sole if band(float(pose[i, 1])) == 0]
        self.assertEqual(in_band(expected[1]), [4492])
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for model, fps, failures in ((original, 24, [1, 2, 4, 5]), (original, 192, [1, 4, 5]),
                                     (copy, 24, [2]), (copy, 192, [])):
            with self.subTest(copy=model is copy, fps=fps), TemporaryDirectory(dir=OUTPUT) as raw:
                dest = Path(raw)
                glb, job = dest / 'playback.glb', dest / 'dense-input.json'
                save(glb, *model)
                write(job, dict(playback=section, fps=fps, sha256=sha256(glb.read_bytes()).hexdigest()))
                subprocess.run([str(BLENDER), '-b', '--factory-startup', '--disable-autoexec', '-t', '2',
                                '--python-exit-code', '1', '-P', 'studio/motion_clip_dense.py', '--',
                                str(dest), sha256(job.read_bytes()).hexdigest()], check=True, cwd=ROOT,
                               timeout=120, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                poses = np.fromfile(dest / 'playback-native.f32', '<f4').reshape(len(times), 7465, 3)
                delta = np.linalg.norm(poses - expected, axis=2)
                self.assertTrue(np.isfinite(delta).all())
                self.assertEqual(in_band(poses[1]), [] if model is original else [4492])
                self.assertEqual(np.flatnonzero(delta.max(axis=1) >= LIMIT).tolist(), failures)
                if model is original:
                    self.assertEqual(int(np.argmax(delta[4])), 7379)
                    self.assertAlmostEqual(delta[4, 7379]*1e6, 939.065, delta=1.)


class ReversalTests(unittest.TestCase):
    def test_reversal_colliding_with_authored_second_is_rejected(self):
        times = np.array([1., np.nextafter(np.float32(1.), np.float32(2.))], '<f4')
        def evaluate(t):
            x = t.astype(float) - (1. + 1e-9)
            return np.maximum(0., np.column_stack((x, -x, x, -x)))
        with self.assertRaisesRegex(ValueError, 'Unrepresentable hinge'):
            reversal_times(times, evaluate(times), evaluate)

    def test_distinct_simultaneous_and_nonreversing_arms(self):
        times = np.array([0., 1.], '<f4')
        for left, right, count in ((.42, .62, 4), (.42, .4200001, 3), (.2, 1., 3), (1., 2., 2)):
            def evaluate(clock):
                x = clock.astype(float)
                return np.maximum(0., np.column_stack((x-left, left-x, x-right, right-x)))
            v = evaluate(times).astype('<f4')
            t, w = reversal_times(times, v, evaluate)
            self.assertEqual(len(t), count)
            np.testing.assert_array_equal(w, evaluate(t).astype('<f4'))
            np.testing.assert_array_equal(w[[0, -1]], v)

    @unittest.skipUnless((directory('c9-20261215') / 'push-up/diagnostic.glb').exists(),
                         'Requires private reversal export')
    def test_real_reversal_clock_replays_and_refuses_one_changed_second(self):
        pin = '3aa4190971e9b81f19b0da312142267dbc0c596e5eb1467cdabafba54add56f6'
        g, b, _ = pinned_glb(directory('c9-20261215') / 'push-up/diagnostic.glb', pin)
        play = Playback(Clip(g, b), body(g, b))
        self.assertEqual(len(play.times), 411)
        self.assertIn(580/3072, driver_probes((g, b), 3072))
        clock = g['animations'][0]['samplers'][-1]['input']
        view = g['bufferViews'][g['accessors'][clock]['bufferView']]
        raw = bytearray(b)
        raw[view['byteOffset'] + 93 * 4] ^= 1
        with self.assertRaisesRegex(ValueError, 'driver'):
            Playback(Clip(g, raw), body(g, raw))
