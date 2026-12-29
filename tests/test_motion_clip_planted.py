"""Repeat a four-contact derivative without rewriting the original motion."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import load
from motion_clip_build import build_folder
from motion_clip_dense import boundary_probes
from motion_clip_distal import canonical_yaw, ray
from motion_clip_geometry import anatomy, patches, sampled_support
from motion_clip_planted import arm_turns, clock, extension_weight, hip_residual, refine, transition
from motion_clip_review import read
from motion_clip_rig import CanonicalRig, bind_body
from motion_clips import OUTPUT, PROFILES, open_pack


class PlantedTests(unittest.TestCase):
    def test_same_patch_count_cannot_hide_a_material_substitution(self):
        names = ('palm.L', 'palm.R', 'toe.L', 'toe.R')
        areas = {name: np.array([2*i, 2*i+1]) for i, name in enumerate(names)}
        fixed = {name: ids[:1].tolist() for name, ids in areas.items()}
        clip = Mock(gltf={'meshes': []}, duration=1.)
        skin = dict(attributes={})
        xyz = np.zeros((8, 3))
        xyz[1::2, 1] = .002
        moved = xyz.copy()
        moved[4:6, 1] = moved[4:6, 1][::-1]
        with patch('motion_clip_geometry.posed_vertices', side_effect=[xyz, moved]):
            with self.assertRaisesRegex(ValueError, 'toe.L at tick 1'):
                sampled_support(clip, skin, areas, 1, 'palm-toe-support', fixed=fixed)
        with self.assertRaisesRegex(ValueError, 'four stationary'):
            sampled_support(clip, skin, areas, 1, 'palm-toe-support', fixed={})

    def test_clock_retains_all_baked_times_and_only_densifies_the_boundary(self):
        values = [12., 12., 23., 80., 15., 5., 3.]
        plan = list(clock(values, 8))
        times = [t for t, _, _ in plan]
        self.assertEqual(times, sorted(set(times)))
        self.assertEqual([i for _, i, _ in plan if i is not None], list(range(49)))
        self.assertEqual(plan[0][2], plan[-1][2])
        for t, i, blend in plan:
            if 1/24 <= t <= 5/24:
                self.assertEqual(blend, (i, i, 0.))
            self.assertLessEqual(i or 0, 48)
        dense = boundary_probes(.25, 3072, 24)
        self.assertEqual(len(dense), 258)
        self.assertTrue(all(t in dense for t, i, _ in plan if i is None))
        for group in ([r for r in plan if 0 < r[0] < 1/24], [r for r in plan if 5/24 < r[0] < .25]):
            self.assertTrue(np.all(np.diff([0., *[r[2][2] for r in group], 1.]) > 0))

    def test_no_bridge_for_moving_start_interior_extension_or_incompatible_speeds(self):
        for values in ([13, 12, 24, 90, 9, 5, 3], [12, 12, 24, 90, 1, 5, 3],
                       [12, 12, 31, 90, 9, 5, 3], [12, 12, 15, 90, 9, 5, 3],
                       [12, 12, 24, 90, 6, 5, 3], [12, 12, 24, np.nan, 9, 5, 3]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                transition(values, 8)
        with self.assertRaises(ValueError):
            boundary_probes(.25, 3071, 24)

    def test_non_prone_and_straight_arm_have_no_unique_solution(self):
        with self.assertRaises(ValueError):
            hip_residual([0, 1, 0], [0, 0, 0], [0, 0, 1])
        vector = np.array([0., 1., 0.])
        with self.assertRaisesRegex(ValueError, 'elbow plane'):
            arm_turns(vector, vector, .5 * vector)

    def test_roll_distribution_preserves_reach_and_flexion(self):
        reach = np.array([0., -.25, .06])
        goal = np.array([0., -.248, np.sqrt(reach @ reach - .248**2)])
        forearm = np.array([.08, -.155, -.075])
        upper, lower = arm_turns(reach, goal, forearm)
        np.testing.assert_allclose(upper @ (reach - forearm) + lower @ forearm, goal, atol=1e-12)
        np.testing.assert_allclose(upper @ forearm, lower @ forearm, atol=1e-12)
        for matrix in (upper, lower):
            self.assertAlmostEqual(np.linalg.det(matrix), 1.)

    def test_near_extension_uses_both_rays_without_relaxing_the_swivel_bound(self):
        reach = np.array([0., -.6, 0.])
        forearm = np.array([.009, -.3, 0.])
        goal = np.array([0., -np.sqrt(.6**2 - .006**2), .006])
        with self.assertRaisesRegex(ValueError, 'Unbounded elbow'):
            arm_turns(reach, goal, forearm)
        upper, lower = arm_turns(reach, goal, forearm, stabilize=True)
        np.testing.assert_allclose(upper @ (reach - forearm) + lower @ forearm, goal, atol=1e-12)
        np.testing.assert_allclose(upper @ forearm, lower @ forearm, atol=1e-12)
        self.assertGreater(extension_weight(reach, forearm), .99)
        self.assertEqual(extension_weight(np.array([1., 1., 0.]), np.array([1., 0., 0.])), 0.)
        with self.assertRaisesRegex(ValueError, 'elbow plane'):
            arm_turns(reach, goal, reach / 2, stabilize=True)

    def test_source_path_is_exclusive_to_the_shaped_stationary_control(self):
        for key, options in [('jumping-jack', dict(planted_fit=True, distal_fit=True)),
                             ('push-up', dict(planted_fit=True)),
                             ('push-up', dict(planted_fit=True, distal_fit=True, ease_repeat=True))]:
            with self.subTest(key=key, options=options), self.assertRaises(ValueError):
                build_folder(Path(key), source_path=True, **options)
        with self.assertRaisesRegex(ValueError, 'unmodified source clock'):
            refine(None, None, None, None, None, None, None, ease=True, source_path=True)

    def test_crossed_profiles_and_incomplete_controls_refused_before_writing(self):
        for key, opts in [('push-up', dict(planted_fit=True)), ('jumping-jack', dict(planted_fit=True)),
                          ('push-up', dict(crossings_only=True)),
                          ('jumping-jack', dict(crossings_only=True, rolling_fit=True))]:
            with self.assertRaises(ValueError):
                build_folder(Path(key), **opts)


CONTROL = OUTPUT / 'c4-20261215/push-up'


@unittest.skipUnless((CONTROL / 'diagnostic.glb').is_file(), 'Local four-anchor control unavailable')
class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.data = load(CONTROL / 'diagnostic.glb')
        cls.parent = Clip(cls.doc, cls.data)
        cls.solve = read(CONTROL / 'retarget.json')['solve']
        cls.source = read(CONTROL / 'source.json')['samples']
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            doc, data = refine(folder, cls.doc, cls.data, CanonicalRig(*bind_body()),
                               PROFILES[CONTROL.name], cls.source, cls.solve)
        cls.clip = Clip(doc, data)
        cls.skin = body(doc, data)
        cls.areas = patches(cls.skin, 'palm-toe-support', False)

    def test_refuses_unknown_parent_before_measuring(self):
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            with self.assertRaisesRegex(ValueError, 'exact fitted control'):
                refine(folder, dict(self.doc, asset={}), self.data, None, None, None, None)

    def test_unchanged_skin_source_keys_and_flexion_range(self):
        for name, attr in body(self.doc, self.data)['attributes'].items():
            np.testing.assert_array_equal(self.skin['attributes'][name], attr)
        self.assertEqual(self.parent.tracks.keys(), self.clip.tracks.keys())
        for node, channels in self.parent.tracks.items():
            for path, (times, _, _) in channels.items():
                new, _, mode = self.clip.tracks[node][path]
                self.assertEqual(mode, 'LINEAR')
                self.assertTrue(set(times).issubset(new))
        self.assertEqual(len(self.solve['constraint']['contact_keys']), 112)
        for row in self.source[16::16]:
            actual = anatomy(self.clip.world(row['time_s']), self.clip, False)
            for side in 'LR':
                for joint in ('elbow_flexion_deg', 'knee_flexion_deg'):
                    self.assertAlmostEqual(actual['sides'][side][joint], row['sides'][side][joint], delta=.002)
        self.assertFalse(self.solve['planted_fit']['public_ready'])

    def test_exported_wrap_velocity_and_off_grid_contacts(self):
        def points(clip, t):
            return posed_vertices(self.skin, clip.world(t))
        def peak(x):
            return np.linalg.norm(x, axis=1).max()
        end = self.clip.duration
        self.assertGreater(peak(points(self.parent, 0) - points(self.parent, end)), .019)
        start = points(self.clip, 0)
        np.testing.assert_array_equal(start, points(self.clip, end))
        for dt in [1/3072, 1/6144]:
            incoming = (start - points(self.clip, end-dt)) / dt
            outgoing = (points(self.clip, dt) - start) / dt
            self.assertLess(peak(outgoing - incoming), .02)
        for t in [1/6144, 63/3072, .75, .7526041666666666, end-1/6144]:
            xyz = points(self.clip, t)
            for ids in self.areas.values():
                self.assertLess(abs(xyz[ids, 1].min()), .001)
            for a, b in [(5759, 22853), (16511, 42769)]:
                rest = self.skin['attributes']['POSITION']
                self.assertLess(np.linalg.norm(xyz[a]-xyz[b]), 2 * np.linalg.norm(rest[a]-rest[b]))

    def test_hip_midpoint_at_depth_matches_the_measured_source(self):
        world = self.clip.world(.75)
        def midpoint(name):
            return np.mean([np.asarray(world[self.clip.by_name[name+'.'+s]])[:3, 3] for s in 'LR'], axis=0)
        hip = hip_residual(*map(midpoint, ('upperarm01', 'upperleg01', 'foot')))
        self.assertAlmostEqual(hip, .0131954, delta=1e-5)
        self.assertAlmostEqual(hip, self.solve['planted_fit']['source_hip_m'], delta=1e-5)

    def test_source_path_keeps_the_hold_open_endpoints_and_original_four_patches(self):
        profile = PROFILES[CONTROL.name]
        source = Clip(*open_pack(profile.pack)[:2], profile.clip)
        solve = read(CONTROL / 'retarget.json')['solve']
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            doc, data = refine(folder, self.doc, self.data, CanonicalRig(*bind_body()),
                               profile, self.source, solve, source_path=True)
        clip = Clip(doc, data)
        self.assertEqual(solve['planted_fit']['playback'], 'single-play')
        self.assertEqual(solve['planted_fit']['transitions'], [])
        self.assertEqual(solve['constraint']['contact_keys'], [])
        self.assertEqual(solve['constraint']['joint_anchors_m'], self.solve['constraint']['joint_anchors_m'])
        self.assertFalse(solve['planted_fit']['movement_approved'])
        for side in 'LR':
            knots = clip.tracks[clip.by_name['lowerarm02.' + side]]['rotation'][0]
            self.assertEqual(knots, self.parent.tracks[self.parent.by_name['wrist.' + side]]['rotation'][0])

        def offset(action, world, names, suffixes):
            return hip_residual(*(np.mean([np.asarray(world[action.by_name[n+s]])[:3, 3]
                                            for s in suffixes], axis=0) for n in names))
        control = self.parent.world(0.)
        first = posed_vertices(self.skin, control)
        yaw = canonical_yaw(read(CONTROL / 'motion.json'))
        entry = self.clip.world(0.)
        for s in 'LR':
            # Compare the incoming ray to the CC0 take, separately from the
            # fixed palm orientation. A wrist roll cannot repair a bad reach.
            forearm = 'lowerarm01.' + s
            wrist = 'wrist.' + s
            src = yaw @ ray(source.world(0.), source, 'lowerarm_' + s.lower(), 'hand_' + s.lower())
            old = ray(entry, self.clip, forearm, wrist)
            new = ray(clip.world(0.), clip, forearm, wrist)
            self.assertLess(np.linalg.norm(new - src), np.linalg.norm(old - src))
        for i in [0, 1, 8, 84, 144, 179, 278, 292, 296]:
            t = i / 192
            world, reference = clip.world(t), source.world(t)
            actual = anatomy(world, clip, False)
            expected = anatomy(reference, source, True)
            for s in 'LR':
                self.assertAlmostEqual(actual['sides'][s]['elbow_flexion_deg'],
                                       expected['sides'][s]['elbow_flexion_deg'], delta=.002)
                wrist = 'wrist.' + s
                np.testing.assert_allclose(np.asarray(world[clip.by_name[wrist]])[:3, :3],
                                           np.asarray(control[self.parent.by_name[wrist]])[:3, :3],
                                           atol=1e-6, rtol=0.)
            self.assertAlmostEqual(offset(clip, world, ('upperarm01', 'upperleg01', 'foot'), ('.L', '.R')),
                                   offset(source, reference, ('upperarm', 'thigh', 'foot'), ('_l', '_r')), delta=1e-5)
            xyz = posed_vertices(self.skin, world)
            for name, ids in self.areas.items():
                old = ids[abs(first[ids, 1]) <= .001]
                np.testing.assert_array_equal(old, solve['planted_fit']['support_vertices'][name])
                np.testing.assert_array_equal(old, ids[abs(xyz[ids, 1]) <= .001])
                self.assertLess(np.linalg.norm((xyz[old] - first[old])[:, [0, 2]], axis=1).max(), .001)
        start = posed_vertices(self.skin, clip.world(0.))
        np.testing.assert_allclose(start, posed_vertices(self.skin, clip.world(1/24)), atol=1e-6)
        self.assertGreater(np.linalg.norm(xyz - start, axis=1).max(), .01)
