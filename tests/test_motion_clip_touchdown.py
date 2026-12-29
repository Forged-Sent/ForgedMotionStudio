"""Source-clock crossings and material support after morph-before-skin playback."""

from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import motion_clip_touchdown as landing
from hand_capabilities_validate import Clip, body
from heatsy_gltf import save
from motion_clip_geometry import patches
from motion_clip_sampled import check_study, surface_reader
from motion_clip_sampler import morph_track
from motion_clip_wrist import EXPORTS, PARENTS, planted_patches
from motion_clips import CONTACTS, directory, pinned_glb


class LandingTests(unittest.TestCase):
    def setUp(self):
        self.clock = np.arange(10, dtype=float)
        self.gaps = np.array([0, 0, 4, 4, 0, 0, 4, 4, 0, 0]) * .001
        self.right = self.gaps * .5

        def read(t):
            points = np.zeros((2, 3))
            points[:, 1] = [np.interp(t, self.clock, v) for v in (self.gaps, self.right)]
            return points

        self.source = SimpleNamespace(rows={'L': [0], 'R': [1]}, read=read,
                                      heights=lambda p, s: np.array([.003, p[int(s == 'R'), 1], .004]))

    def test_separate_subframe_crossings_inside_shared_intervals(self):
        pairs = landing.events(self.clock, self.source)
        self.assertEqual(list(pairs), [1, 3, 5, 7])
        for side, expected in [('L', [1.25, 3.75, 5.25, 7.75]), ('R', [1.5, 3.5, 5.5, 7.5])]:
            events = [row[side] for row in pairs.values()]
            np.testing.assert_allclose([e['time_s'] for e in events], expected, rtol=0., atol=1e-9)
            self.assertEqual([e['entering_flight'] for e in events], [True, False, True, False])
            self.assertEqual([e['region'] for e in events], ['forefoot'] * 4)

    def test_one_sided_open_and_missing_flights_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unordered'):
            landing.events(self.clock[::-1], self.source)
        self.right[6] = 0.
        with self.assertRaisesRegex(ValueError, 'Unresolved'):
            landing.events(self.clock, self.source)
        self.right[:] = self.gaps
        self.right[-1] = self.gaps[-1] = .002
        with self.assertRaisesRegex(ValueError, 'open'):
            landing.events(self.clock, self.source)
        self.right[6:] = self.gaps[6:] = 0.
        with self.assertRaisesRegex(ValueError, 'two distinct'):
            landing.events(self.clock, self.source)

    def test_readback_requires_both_brackets_and_the_same_regional_minimum(self):
        brackets = [dict(patch='sole.' + side, tick=i, entering=i % 2 == 0, boundary='clear',
                         before_s=i + .2, after_s=i + .3)
                    for i in range(4) for side in 'LR']
        expected = [dict(brackets[0], boundary='below'), *brackets]
        surface = SimpleNamespace(read=lambda t: None, heights=lambda p, s: np.array([.004, .001, .003]))
        wrong = SimpleNamespace(read=surface.read, heights=lambda p, s: np.array([.001, .004, .003]))
        rows = landing.compare_crossings(expected, brackets, surface, surface)
        self.assertEqual([r['region'] for r in rows], ['forefoot'] * 8)
        with self.assertRaisesRegex(ValueError, 'Different sole region'):
            landing.compare_crossings(expected, brackets, surface, wrong)
        with self.assertRaisesRegex(ValueError, 'penetration'):
            landing.compare_crossings(expected, expected, surface, surface)
        for change in (dict(patch='sole.R'), dict(before_s=.200000001), dict(entering=False)):
            altered = [dict(brackets[0], **change), *brackets[1:]]
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'inconsistent field'):
                landing.compare_crossings(expected, altered, surface, surface)

    def test_signed_pitch_with_a_changing_lowest_vertex_and_hard_cap(self):
        heel = np.array([[0., 0., -.1], [0., .0001, -.08]])
        forefoot = np.array([[0., 0., .12]])
        axis = np.array([1., 0., 0.])
        for target in (-.004, .004):
            angle = landing.pitch(heel, forefoot, axis, target)
            up = Rotation.from_rotvec(axis * angle).as_matrix()[1]
            self.assertAlmostEqual((heel @ up).min() - (forefoot @ up).min(), target, places=9)
            self.assertEqual((heel @ up).argmin(), int(target > 0))
        with self.assertRaisesRegex(ValueError, 'Unreachable'):
            landing.pitch(heel, forefoot, axis, .05)

    def test_face_height_needs_all_three_vertices_and_nonzero_projection(self):
        p = np.array([[0., 0., 0.], [1., .0001, 0.], [2., 0., 0.], [0., .0009, 1.]])
        faces = np.array([[0, 1, 2], [0, 1, 3]])
        self.assertEqual(landing.face_height(p, faces), .0009)
        with self.assertRaisesRegex(ValueError, 'No supporting'):
            landing.face_height(p, faces[:1])

    def test_seating_preserves_interpolated_center_with_bounded_compensation(self):
        clock = np.array([.5, .6])
        for key in (0, 1):
            steps = landing.seat(clock, [.53, .55], key, .0003)
            self.assertAlmostEqual(steps[key], -.0003)
            self.assertAlmostEqual(np.interp(.54, clock, steps), 0.)
        for crossings in ([.499, .51], [.501, .502]):
            with self.assertRaisesRegex(ValueError, 'Unbounded'):
                landing.seat(clock, crossings, 0, .0003)

    def test_unknown_study_cannot_enter_sampled_comparison(self):
        with self.assertRaisesRegex(ValueError, 'pinned touchdown'):
            check_study(dict(schema='fms-touchdown-study/1', movement_approved=True),
                        dict(touchdown=True), landing.KEY, landing.EXPORT_SHA)


class OriginalSupportTests(unittest.TestCase):
    def setUp(self):
        names = CONTACTS['palm-toe-support']
        self.areas = {name: np.arange(4*i, 4*i+4) for i, name in enumerate(names)}
        self.fixed = {name: rows[:3].tolist() for name, rows in self.areas.items()}
        self.triangles = np.array(list(self.fixed.values()))
        self.start = np.tile([[0., .0001, 0.], [.01, .0001, 0.], [0., .0001, .00005],
                              [.01, .002, .01]], (4, 1))

    def check(self, end):
        return planted_patches(self.areas, self.triangles, self.fixed, [self.start, end])

    def test_all_four_original_areas_and_fixed_anchors(self):
        end = self.start.copy()
        end[:, 0] += .00007
        result = self.check(end)
        self.assertEqual(result['samples'], 2)
        self.assertEqual(len(result['patches']), 4)
        for row in result['patches'].values():
            self.assertEqual((row['faces'], row['rows']), (1, 3))
            self.assertAlmostEqual(row['min_projected_m2'], 2.5e-7)
            self.assertAlmostEqual(row['max_drift_m'], .00007)

    def test_equal_count_substitution_and_collapsed_support_fail_on_each_patch(self):
        for name, rows in self.areas.items():
            end = self.start.copy()
            end[rows[2:]] = end[rows[2:][::-1]]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Changed original'):
                self.check(end)
            end = self.start.copy()
            end[rows[2], 2] = 0.
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Lost projected'):
                self.check(end)

    def test_tighter_limits_hold_even_inside_the_floor_band(self):
        for axis, shift in [(0, .000081), (1, .000003), (1, -.000203)]:
            end = self.start.copy()
            end[12:15, axis] += shift
            with self.subTest(shift=shift), self.assertRaisesRegex(ValueError, 'four-support'):
                self.check(end)

    def test_missing_patch_and_missing_time_span_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete planted'):
            planted_patches(self.areas, self.triangles, self.fixed, [self.start])
        del self.fixed['toe.L']
        with self.assertRaisesRegex(ValueError, 'two palms'):
            self.check(self.start)


class ShapedReplayTests(unittest.TestCase):
    @unittest.skipUnless((directory('d23-wrist-07') / 'jumping-jack/diagnostic.glb').is_file() and
                         (directory('c11-direct-01') / 'jumping-jack/source.json').is_file(),
                         'Local rolling parent and original receipt unavailable')
    def test_rebuild_transfers_the_two_landings_and_keeps_the_open_endpoints(self):
        key = landing.KEY
        parent = directory('d23-wrist-07') / key / 'diagnostic.glb'
        old = Clip(*pinned_glb(parent, EXPORTS[key])[:2])
        model, _, record = landing.build('d23-wrist-07', 'c11-direct-01')
        with patch.object(Path, 'write_bytes') as output:
            save('diagnostic.glb', *model)
        output.assert_called_once()
        digest = sha256(output.call_args.args[0]).hexdigest()
        self.assertEqual(digest, landing.EXPORT_SHA)
        clip = Clip(*model)
        record['glb_sha256'] = digest
        check_study(record, clip.gltf['asset']['extras']['diagnostic'], key, digest)
        before, after = [surface_reader(c, morph_track(c)) for c in (old, clip)]
        for t in (0., clip.duration):
            np.testing.assert_array_equal(before(t), after(t))
        self.assertGreater(np.linalg.norm(after(0.) - after(clip.duration), axis=1).max(), .05)
        soles = landing.Soles(clip, False)
        expected = ['toe', 'forefoot', 'heel', 'heel']
        self.assertEqual(len(record['events']), len(expected))
        for event, region in zip(record['events'], expected, strict=True):
            for side in 'LR':
                t = event['feet'][side]['time_s']
                heights = soles.heights(after(t)[soles.ids], side)
                self.assertEqual(landing.REGIONS[heights.argmin()], region)
                self.assertAlmostEqual(heights.min(), landing.FLOOR_BAND_M, delta=1e-7)

    @unittest.skipUnless((directory('d23-wrist-07') / 'push-up/diagnostic.glb').is_file() and
                         (directory('d23-path-04') / 'push-up/retarget.json').is_file(),
                         'Local planted parent and wrist study unavailable')
    def test_shaped_pushup_keeps_parent_motion_and_original_support_through_depth(self):
        key = 'push-up'
        parent = directory('d23-path-04') / key
        study = directory('d23-wrist-07') / key
        old = Clip(*pinned_glb(parent / 'diagnostic.glb', PARENTS[key])[:2])
        model = pinned_glb(study / 'diagnostic.glb', EXPORTS[key])[:2]
        clip, skin = Clip(*model), body(*model)
        self.assertEqual(clip.tracks, old.tracks)
        fit = landing.read(parent / 'retarget.json')['solve']['planted_fit']
        areas = patches(skin, 'palm-toe-support', False)
        rows = np.concatenate(list(areas.values()))
        full = surface_reader(clip, morph_track(clip))
        subset = surface_reader(clip, morph_track(clip), rows)
        times = [0., 1/24, fit['source_depth_s'], 179/192, clip.duration]
        for t in times:
            np.testing.assert_array_equal(subset(t), full(t)[rows])
        self.assertLess(np.linalg.norm(full(0.) - full(1/24), axis=1).max(), landing.LIMIT)
        self.assertGreater(np.linalg.norm(full(0.) - full(clip.duration), axis=1).max(), .019)
        result = planted_patches(areas, skin['tri'], fit['support_vertices'], map(subset, times))
        self.assertEqual({k: row['faces'] for k, row in result['patches'].items()},
                         {'palm.L': 14, 'palm.R': 14, 'toe.L': 26, 'toe.R': 26})


if __name__ == '__main__':
    unittest.main()
