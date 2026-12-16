"""Rolling support is a constrained derivative, never an exercise approval."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import load
from motion_clip_build import build_folder
from motion_clip_geometry import patches, patch_slip
from motion_clip_landing import leg_turns, patch_offsets, phase_offsets, refine
from motion_clip_review import capture_archive, read
from motion_clip_rig import CanonicalRig, bind_body
from motion_clips import OUTPUT, PROFILES


class LandingTests(unittest.TestCase):
    def test_stationary_or_disconnected_material_does_not_pull_the_ankle(self):
        points = np.zeros((5, 2, 3))
        points[2, 1, 1] = .002
        points[3:, 1, 0] = .01
        np.testing.assert_array_equal(patch_offsets(points), np.zeros((3, 2)))
        points[2, 1, 1] = 0
        self.assertGreater(np.linalg.norm(patch_offsets(points)), 0)

    def test_offsets_follow_both_horizontal_axes_and_ignore_vertex_order(self):
        points = np.zeros((7, 5, 3))
        points[:, :, 0] = np.arange(7)[:, None] * .00021
        points[:, :, 2] = np.arange(7)[:, None] * -.00014
        points[:2, 0, 1] = .01
        correction = patch_offsets(points)
        np.testing.assert_array_equal(correction[0], 0)
        np.testing.assert_allclose(correction, patch_offsets(points[:, ::-1]), atol=1e-14)
        self.assertLess(np.linalg.norm(points[-1, 1, [0, 2]] + correction[-1]), .001)

    def test_incomplete_or_nonfinite_input_cannot_be_fitted(self):
        for value in (.002, -.002, np.inf, np.nan):
            points = np.zeros((5, 2, 3))
            points[1, :, 1] = value
            with self.assertRaises(ValueError):
                patch_offsets(points)
        with self.assertRaises(ValueError):
            patch_offsets(np.zeros((4, 2, 3)))
        with self.assertRaisesRegex(ValueError, 'takeoffs'):
            phase_offsets([], np.arange(3), {}, {})

    def test_flex_reaches_an_unequal_height_without_scaling_or_mirroring(self):
        hip, knee, foot = np.array([[0., 1., 0.], [0., .6, .2], [0., .2, 0.]])
        goal = foot + [0., .0001, 0.]
        upper, lower = leg_turns(hip, knee, foot, goal)
        bend = hip + upper @ (knee - hip)
        np.testing.assert_allclose(bend + lower @ (foot - knee), goal, atol=1e-12)
        self.assertGreater(bend[2], 0.)
        for turn in (upper, lower):
            self.assertAlmostEqual(np.linalg.det(turn), 1.)
        with self.assertRaisesRegex(ValueError, 'Unreachable'):
            leg_turns(hip, knee, foot, foot - [0., 1., 0.])

    def test_solver_requires_the_fitted_rolling_profile(self):
        for key in ['jumping-jack', 'push-up']:
            with self.assertRaisesRegex(ValueError, 'rolling-sole'):
                build_folder(Path(key), rolling_fit=True)

    def test_mobile_recording_and_frame_are_both_bound_to_the_companion_zip(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            frame = folder / 'capture/frames-320/0000.png'
            frame.parent.mkdir(parents=True)
            video = folder / 'preview-320.mp4'
            video.write_bytes(b'video')
            frame.write_bytes(b'frame')
            mobile = dict(sha256=sha256(b'video').hexdigest(), frame_hashes=[sha256(b'frame').hexdigest()])
            record = capture_archive(folder, {}, [], True, mobile)
            self.assertEqual(record['members'], 2)
            self.assertEqual(capture_archive(folder, {}, [], False, mobile), record)
            for path in [frame, video]:
                saved = path.read_bytes()
                path.write_bytes(b'other')
                with self.assertRaises(ValueError):
                    capture_archive(folder, {}, [], False, mobile)
                path.write_bytes(saved)


CONTROL = OUTPUT / 'c3-20261215/jumping-jack'


@unittest.skipUnless((CONTROL / 'diagnostic.glb').is_file(), 'Local pinned rolling control unavailable')
class RealLandingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.binary = load(CONTROL / 'diagnostic.glb')
        cls.solve = read(CONTROL / 'retarget.json')['solve']
        cls.before = Clip(cls.doc, cls.binary)
        cls.skin = body(cls.doc, cls.binary)
        cls.areas = patches(cls.skin, 'stance-flight', False)
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            new, data = refine(folder, cls.doc, cls.binary, CanonicalRig(*bind_body()),
                               PROFILES[CONTROL.name], read(CONTROL / 'source.json')['samples'], cls.solve)
        cls.after = Clip(new, data)
        for name, attr in cls.skin['attributes'].items():
            np.testing.assert_array_equal(body(new, data)['attributes'][name], attr)

    def test_rejects_altered_parent_before_solving(self):
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            with self.assertRaisesRegex(ValueError, 'exact fitted control'):
                refine(folder, dict(self.doc, asset={}), self.binary, None, None, None, None)

    def test_no_stitch_retiming_or_toe_substitution(self):
        self.assertEqual(self.before.tracks.keys(), self.after.tracks.keys())
        for node, channels in self.before.tracks.items():
            for path, (clock, old, mode) in channels.items():
                times, new, interp = self.after.tracks[node][path]
                self.assertEqual((times, interp, new[0], new[-1]), (clock, mode, old[0], old[-1]))
                if not self.before.nodes[node]['name'].startswith(('upperleg01.', 'lowerleg01.', 'foot.', 'root')):
                    self.assertEqual(old, new)
        start, end = [posed_vertices(self.skin, self.after.world(t)) for t in (0., 1.25)]
        self.assertAlmostEqual(np.linalg.norm(end - start, axis=1).max(), .058528817, places=8)

    def test_crossings_only_keeps_horizontal_goals_and_control_slip(self):
        solve = read(CONTROL / 'retarget.json')['solve']
        with TemporaryDirectory(dir=OUTPUT) as tmp:
            folder = Path(tmp) / CONTROL.name
            folder.mkdir()
            new, data = refine(folder, self.doc, self.binary, CanonicalRig(*bind_body()),
                               PROFILES[CONTROL.name], read(CONTROL / 'source.json')['samples'], solve,
                               crossings_only=True)
        vertical = Clip(new, data)
        fit = solve['rolling_fit']
        self.assertTrue(fit['crossings_only'])
        self.assertEqual(fit['events'], self.solve['rolling_fit']['events'])
        for offsets in fit['ankle_offsets_m'].values():
            np.testing.assert_array_equal(np.asarray(offsets)[:, [0, 2]], 0.)
        for event in fit['events']:
            t = np.mean(event['source_bracket_s'])
            xyz = posed_vertices(self.skin, vertical.world(t))
            self.assertLess(abs(xyz[self.areas[event['patch']], 1].min() - .001), 1e-6)
        # No horizontal intervention in the previously regressed reversal.
        for tick in [546, 559, 606]:
            before, after = [posed_vertices(self.skin, c.world(tick/3072)) for c in (self.before, vertical)]
            np.testing.assert_array_equal(before, after)

    def test_preserves_source_splits_and_resolves_real_slip_witnesses(self):
        fit = self.solve['rolling_fit']
        self.assertEqual(len(fit['events']), 8)
        for event in fit['events']:
            t = np.mean(event['source_bracket_s'])
            xyz = posed_vertices(self.skin, self.after.world(t))
            self.assertLess(abs(xyz[self.areas[event['patch']], 1].min() - .001), 1e-6)
        split = posed_vertices(self.skin, self.after.world(.751147146))
        self.assertGreater(split[self.areas['sole.L'], 1].min(), .00105)
        self.assertLess(split[self.areas['sole.R'], 1].min(), .00095)
        ids = np.array([30159, 54663])
        subset = dict(self.skin, attributes={k: a[ids] for k, a in self.skin['attributes'].items()})
        for clip, passed in [(self.before, False), (self.after, True)]:
            samples = (posed_vertices(subset, clip.world(i/3072)) for i in range(540, 670))
            trace = patch_slip({'L': ids[:1], 'R': ids[1:]}, samples, 3072)
            for patch in trace['patches'].values():
                self.assertEqual(patch['passed'], passed)
