"""Exercise glTF key ownership and the stock/sampled distinction."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_sampled import check_study, probes, run
from motion_clip_sampler import ImportedSampler, converted_keys, interval, morph_track
from motion_clip_dense import error
from motion_clips import ADDON, Clip, open_pack


class SamplerTests(unittest.TestCase):
    def test_scalar_decoder_keeps_the_pushup_subframe_key(self):
        # The stock import dropped the middle timestamp from Cycle 007.
        clock = np.array([[0.], [1.2657254934310913], [1.26575], [1.5]], dtype=np.float32)
        weights = np.array([[0.], [.7], [.2], [0.]], dtype=np.float32)
        clip = SimpleNamespace(duration=1.5, blob=b'', gltf={
            'animations': [{'channels': [{'target': {'path': 'weights', 'node': 0}, 'sampler': 0}],
                            'samplers': [{'input': 0, 'output': 1}]}],
            'meshes': [{'primitives': [{'targets': [{}]}], 'extras': {'targetNames': ['wrist']},
                        'weights': [0.]}],
            'nodes': [{'mesh': 0, 'skin': 0}],
        })
        with patch('motion_clip_sampler.accessor', side_effect=[clock, weights]):
            track = morph_track(clip)
        pose = ImportedSampler.__new__(ImportedSampler)
        pose.duration, pose.tracks, pose.morph = clip.duration, [], track
        shape = SimpleNamespace()
        pose.shapes = [shape]
        a, b = track[0][1:3]
        self.assertEqual(a, 1.2657254934310913)
        pose.seek(a)
        self.assertAlmostEqual(shape.value, .7)
        pose.seek(a + (b - a) / 4)
        self.assertAlmostEqual(shape.value, .575)
        with patch('motion_clip_sampler.accessor', side_effect=[clock, weights[[0, 2, 3]]]):
            with self.assertRaisesRegex(ValueError, 'Invalid diagnostic shape sampler'):
                morph_track(clip)

    def test_local_arc_and_crowded_shape_keys_keep_independent_clocks(self):
        # Exercise the pose writer without requiring a Blender install.
        bone = SimpleNamespace()
        start, end = Mock(), Mock()
        pose = ImportedSampler.__new__(ImportedSampler)
        pose.duration = 1.
        pose.tracks = [(bone, 'rotation_quaternion', [0., 1.], 'LINEAR', [start, end]),
                       (bone, 'location', [0., .5, 1.], 'STEP', [1, 2, 3])]
        pose.shapes = [SimpleNamespace(), SimpleNamespace()]
        pose.morph = ([0., .25, .25002, 1.], np.array([[0., 0.], [1., 0.], [0., 1.], [0., 0.]]),
                      ['flex', 'twist'])
        pose.seek(.250005)
        start.slerp.assert_called_once_with(end, .250005)
        self.assertIs(bone.rotation_quaternion, start.slerp.return_value)
        self.assertEqual(bone.location, 1)
        np.testing.assert_allclose([s.value for s in pose.shapes], [.75, .25], atol=1e-10)
        pose.seek(1.)
        self.assertIs(bone.rotation_quaternion, end)
        self.assertEqual(bone.location, 3)
        pose.seek(.25)
        self.assertEqual([s.value for s in pose.shapes], [1., 0.])
        with self.assertRaisesRegex(ValueError, 'outside'):
            pose.seek(float('nan'))

    def test_original_seconds_not_frame_snap_or_nominal_times(self):
        key = float(np.float32(23/24))
        times = [0., key, key + 2e-5, 1.]
        self.assertEqual(interval(times, 'STEP', key), (1, 0.))
        self.assertEqual(interval(times, 'STEP', np.nextafter(key, 0)), (0, 0.))
        self.assertEqual(interval(times, 'LINEAR', 1.), (3, 0.))
        self.assertEqual(interval(times[1:], 'LINEAR', 0.), (0, 0.))
        self.assertAlmostEqual(interval(times, 'LINEAR', key + 1e-5)[1], .5, places=10)
        self.assertLess(interval(times, 'LINEAR', key - .000099/24)[1], 1.)
        with self.assertRaises(ValueError):
            interval(times, 'CUBICSPLINE', key)

    def test_crowded_morph_pair_gets_independent_quarters(self):
        clip = SimpleNamespace(tracks={1: {'rotation': ([0., .5, 1.], [], 'LINEAR')}}, duration=1.)
        a, b = .63, .63004
        times = probes(clip, ([0., a, b, 1.], None, None))
        self.assertTrue({a, b, a + .25*(b-a), a + .75*(b-a), .5 - .000099/24, .5 + .000099/24} <= set(times))

    def test_near_key_body_probes_stay_inside_a_crowded_interval(self):
        clock = [float(t) for t in np.array([0., .5, .5000005, 1.], dtype=np.float32)]
        clip = SimpleNamespace(tracks={1: {'rotation': (clock, [], 'LINEAR')}}, duration=1.)
        a, b = clock[1:3]
        offset = (b - a) / 8
        self.assertIn(b - offset, probes(clip, None))
        self.assertIn(a + offset, probes(clip, None))
        self.assertNotIn(a + .000099 / 24, probes(clip, None))
        self.assertNotIn(b - .000099 / 24, probes(clip, None))

    def test_import_must_preserve_each_key_when_two_share_a_rounded_frame(self):
        clock = [0., 23., 23. + .00005, 24.]
        def curve(times):
            return SimpleNamespace(mute=False, modifiers=[], keyframe_points=[
                SimpleNamespace(co=SimpleNamespace(x=t, y=i), interpolation='LINEAR')
                for i, t in enumerate(times)
            ])

        np.testing.assert_array_equal(converted_keys([curve(clock)], clock, 'LINEAR'), [[0], [1], [2], [3]])
        with self.assertRaisesRegex(ValueError, 'Missing or changed imported bone keys'):
            converted_keys([curve([0., 23., 24.])], clock, 'LINEAR')

    def test_missing_retimed_or_changed_bone_keys_rejected(self):
        def key(t):
            return SimpleNamespace(co=SimpleNamespace(x=t, y=1.), interpolation='LINEAR')
        curve = SimpleNamespace(mute=False, modifiers=[], keyframe_points=[key(0.), key(1.)])
        np.testing.assert_array_equal(converted_keys([curve], [0., 1.], 'LINEAR'), [[1.], [1.]])
        for curves, clock, mode in [([None], [0., 1.], 'LINEAR'), ([curve], [0., .99], 'LINEAR'),
                                    ([curve], [0., 1.], 'STEP'), ([curve], [0., 0.], 'LINEAR')]:
            with self.assertRaises(ValueError):
                converted_keys(curves, clock, mode)

    def test_arc_failure_and_both_sides_are_probed_on_the_real_pack(self):
        g, b, _ = open_pack(ADDON)
        clip = Clip(dict(g, animations=[g['animations'][40]]), b)
        self.assertIsNone(morph_track(clip))
        times = probes(clip, None)
        key = float(np.float32(23/24))
        self.assertTrue({742/768, 2971/3072, key, key - .000099/24, key + .000099/24} <= set(times))

    def test_indexed_threshold_stays_strict_for_both_mesh_and_heads(self):
        origin = np.zeros((2, 3))
        for i in (0, 1):
            moved = origin.copy()
            moved[i, 0] = 1e-5
            self.assertFalse(error(moved, origin, 1, ['head'], 0.)['passed'])

    def test_unpaired_review_or_digest_never_dispatches_a_different_probe(self):
        for review, pin in [('study', None), (None, '0' * 64)]:
            with self.assertRaisesRegex(ValueError, 'paired review pin'):
                run('unused', 'jumping-jack', review, pin)

    def test_study_cannot_drop_the_knee_pin_or_claim_approval(self):
        from motion_clip_flank_review import FIT_SHA, UNAPPROVED
        from motion_clip_leg_review import PINS, LEG_SHA, ankle_field, knee_field

        key, digest = 'takeoff-control', 'a' * 64
        meta = dict(variation=key, parent_sha256=PINS[key], held_out=True, flank_fit_sha256=FIT_SHA,
                    leg_fit_sha256=LEG_SHA, ankle_fit_sha256=ankle_field.FIT_SHA, ankle_mode='directional',
                    knee_fit_sha256=knee_field.FIT_SHA, knee_mode='directional', generation_state='research-only',
                    contacts='unqualified', **UNAPPROVED)
        record = dict(meta, schema='fms-knee-study/1', glb_sha256=digest, rig_joints=163, ankle_rows=0)
        check_study(record, meta, key, digest)
        for change in (dict(schema='fms-ankle-study/1'), dict(knee_mode='static'), dict(held_out=False),
                       dict(knee_fit_sha256='0' * 64), dict(public_ready=True), dict(movement_approved=0)):
            with self.assertRaises(ValueError):
                check_study(dict(record, **change), meta, key, digest)
        del record['knee_fit_sha256']
        with self.assertRaises(ValueError):
            check_study(record, meta, key, digest)
