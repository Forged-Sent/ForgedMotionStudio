"""The opt-in roll preserves source timing and cannot silently approve a loop."""

from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices, preservation
from heatsy_gltf import load
from motion_clip_build import build_folder
from motion_clip_excursion import excursions
from motion_clip_geometry import patches
from motion_clip_reel import coverage, sample_clock
from motion_clip_review import read
from motion_clip_rig import CanonicalRig, bind_body
from motion_clip_shapes import Playback
from motion_clip_toe_roll import refine, rising_cue, rolling_offsets
from motion_clips import OUTPUT, PROFILES


class RollTests(unittest.TestCase):
    def test_loaded_rise_recovers_the_measured_peak_and_falling_cue(self):
        values = [0, 0, .00001, 1, 2, 3, 4, 3.9, 2]
        start, peak, angles = rising_cue(values, .4)
        self.assertEqual((start, peak), (1, 6))
        np.testing.assert_array_equal(angles[peak:], values[peak:])
        self.assertAlmostEqual(angles[2]/values[2], .4)
        self.assertTrue((np.diff(angles[start:peak+1]) > 0).all())
        self.assertTrue((angles <= values).all())

    def test_unresolved_or_invalid_source_is_rejected(self):
        for cue in ([0, 1, 2, 3], [0, 1, .2, 3, 0], [1, 2, 3, 0], [0, 0, 1, 0],
                    [0, 0, 0, 0], [-1, 1, 2, 0], [0, np.nan, 2, 0], [0, np.inf, 2, 0]):
            with self.assertRaises(ValueError):
                rising_cue(cue, .5)
        for ratio in (0, -1, 1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                rising_cue([0, 1, 2, 0], ratio)

    def test_both_old_and_new_witnesses_constrain_motion(self):
        before = np.zeros((2, 3, 3))
        before[:, 1:, 1] = .003
        after = before.copy()
        after[:, :2, 1] = [.004, .002]
        after[:, 2, 1] = .005
        after[1, :, 2] = [.0002, .0006, .06]
        result = rolling_offsets(before, after)
        np.testing.assert_allclose(result, [[0., -.002, 0.], [0., -.002, -.0004]])
        np.testing.assert_array_equal(result, rolling_offsets(before[:, ::-1], after[:, ::-1]))

    def test_no_persistent_point_means_no_fit(self):
        points = np.zeros((2, 2, 3))
        points[0, 0, 1] = points[1, 1, 1] = .002
        with self.assertRaisesRegex(ValueError, 'persistent'):
            rolling_offsets(points, points)
        for invalid in (np.nan, .0011, -.0011):
            points[0, :, 1] = invalid
            with self.assertRaises(ValueError):
                rolling_offsets(points, points)

    def test_no_unfitted_or_planted_route(self):
        for key in ('push-up', 'jumping-jack'):
            with self.assertRaisesRegex(ValueError, 'Toe roll'):
                build_folder(Path(key), toe_roll=True)
        with self.assertRaisesRegex(ValueError, 'rolling-sole'):
            build_folder(Path('push-up'), toe_roll=True, elbow_path=Path('x'), surface_path=Path('x'),
                         crossings_only=True)


CONTROL = OUTPUT / 'c9-20261215/jumping-jack'


@unittest.skipUnless((CONTROL / 'diagnostic.glb').exists(), 'Pinned two-flight control unavailable')
class ExportedRollTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = load(CONTROL / 'diagnostic.glb')
        cls.before = Clip(*cls.parent)
        cls.source = read(CONTROL / 'source.json')
        cls.solve = read(CONTROL / 'retarget.json')['solve']
        cls.original = deepcopy(cls.solve['constraint'])
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            dest = Path(tmp) / CONTROL.name
            dest.mkdir()
            new = refine(dest, *cls.parent, CanonicalRig(*bind_body()), PROFILES[CONTROL.name],
                         cls.source['samples'], cls.solve, read(CONTROL / 'elbow-fit.json'))
        cls.after = Clip(*new)
        cls.skin = body(*new)
        cls.playback = Playback(cls.after, cls.skin, read(CONTROL / 'elbow-fit.json'))

    def test_rejects_another_parent_before_any_fit(self):
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            dest = Path(tmp) / CONTROL.name
            dest.mkdir()
            with self.assertRaisesRegex(ValueError, 'exact fitted control'):
                refine(dest, dict(self.parent[0], asset={}), self.parent[1], None, None, None, None, None)

    def test_levers_include_blend_and_ancestors(self):
        for side, foot in self.solve['toe_roll']['feet'].items():
            self.assertAlmostEqual(foot['source_lever_m'], .01191363, places=7)
            self.assertAlmostEqual(foot['target_lever_m'], .02640640, places=7)
            self.assertAlmostEqual(foot['ratio'], .457166, places=5)
            self.assertEqual((foot['start'], foot['peak']), (32, 48))
            before = self.original['toe_extensions_deg']
            after = self.solve['constraint']['toe_extensions_deg']
            self.assertEqual([i for i in range(len(before)) if before[i][side] != after[i][side]],
                             list(range(33, 48)))

    def test_no_skin_arm_driver_endpoint_or_landing_edits(self):
        preservation(self.skin, body(*self.parent))
        self.assertEqual(self.solve['toe_roll']['flex_keys'], [])
        self.assertEqual(self.solve['constraint']['contact_keys'], self.original['contact_keys'])
        self.assertEqual(self.before.tracks.keys(), self.after.tracks.keys())
        prior = Playback(self.before, self.skin)
        np.testing.assert_array_equal(self.playback.values, prior.values)
        np.testing.assert_array_equal(self.playback.times, prior.times)
        for node, channels in self.before.tracks.items():
            name = self.before.nodes[node]['name']
            for path, (times, old, mode) in channels.items():
                t, new, interp = self.after.tracks[node][path]
                self.assertEqual((times, mode), (t, interp))
                self.assertEqual(old[:33], new[:33])
                self.assertEqual(old[72:], new[72:])
                if name.startswith('toe'):
                    self.assertEqual(old[48:], new[48:])
                elif (name, path) != ('root', 'translation') and not name.startswith(('upperleg01.', 'foot.')):
                    self.assertEqual(old, new)
        ends = [self.playback.posed(self.after.world(t), t) for t in (0., self.after.duration)]
        self.assertAlmostEqual(np.linalg.norm(ends[0] - ends[1], axis=1).max(), .0585288167)

    def test_previous_failure_window_and_both_active_sets(self):
        areas = patches(self.skin, 'stance-flight', False)
        ids = np.concatenate(list(areas.values()))
        skin = dict(self.skin, attributes={k: v[ids] for k, v in self.skin['attributes'].items()})
        ticks = np.arange(512, 787)
        old, new = [np.stack([posed_vertices(skin, clip.world(i/3072)) for i in ticks])
                    for clip in (self.before, self.after)]
        for rows in areas.values():
            def peak(samples, mask):
                t, v = np.nonzero((abs(mask[:, :, 1]) <= .001) & np.isin(ids, rows)[None, :])
                return excursions(t, ids[v], samples[t, v][:, [0, 2]])['diameter']['distance_m']
            self.assertGreater(peak(old, old), .001)
            self.assertLess(peak(new, new), .0008)
            self.assertLess(peak(new, old), .001)
            foot = new[:, np.isin(ids, rows)]
            self.assertGreater(foot[:, :, 1].min(), 0)
            self.assertGreater(foot[-1, :, 1].min(), .001)
            self.assertLess(foot[-2, :, 1].min(), .001)
            # Keep the original whole-stance veto on the raised heel.
            heel = foot[0, :, 1].argmin()
            self.assertGreater(np.linalg.norm((foot[-3, heel]-foot[0, heel])[[0, 2]]), .006)

    def test_video_clock_does_not_imply_a_terminal_landing(self):
        geometry = read(CONTROL / 'geometry.json')
        frames = sample_clock(self.source, geometry)
        regular = coverage(frames[:-1:16])
        self.assertEqual(regular['frames'], 30)
        self.assertEqual(regular['last_pose_s'], 29/24)
        self.assertNotIn('landing2', regular['events'])
        self.assertEqual(coverage(frames)['events'],
                         dict(takeoff1=98, landing1=286, takeoff2=288, landing2=477))
        self.assertEqual(coverage(frames)['strain_failures'], 481)
        geometry['samples'][477]['time_s'] = 1.25
        with self.assertRaises(ValueError):
            sample_clock(self.source, geometry)
        with self.assertRaises(ValueError):
            sample_clock(self.source, dict(geometry, samples=geometry['samples'][:-1]))
