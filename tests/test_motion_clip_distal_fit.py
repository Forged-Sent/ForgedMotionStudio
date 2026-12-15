"""Check the four-contact entry and shared digit projection on real controls."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_capabilities_validate import Clip, body, posed_vertices, preservation
from heatsy_gltf import load
from motion_clip_build import build_folder
from motion_clip_distal_fit import CONTROLS, distal_skin, refine
from motion_clip_geometry import patches
from motion_clip_planted import transition
from motion_clip_shapes import Playback
from motion_clips import OUTPUT, PROFILES, pinned_glb


class EntryTests(unittest.TestCase):
    def test_integrated_speed_is_monotone_rejoins_the_same_ramp_and_stops_smoothly(self):
        values = [12., 12., 23., 80., 14., 5., 3.]
        before = transition(values, 64)
        after = transition(values, 64, ease=True)
        self.assertEqual(after[0], after[-1])
        self.assertEqual(after[24:], before[24:])
        fractions = [0., *[row[2] for row in after[1:64]], 1.]
        speed = np.diff(fractions) * 64
        self.assertTrue(np.all(speed > 0))
        self.assertLessEqual(speed.max(), 11/9 + 1e-12)
        self.assertLess(after[1][2], before[1][2] / 10)
        finer = transition(values, 128, ease=True)
        self.assertLess(finer[1][2], after[1][2] / 7)

    def test_rejects_nonflat_braking_and_shallow_ramp(self):
        for values in ([12, 12, 23, 80, 9, 5, 3], [12, 12, 21.01, 80, 14, 5, 3]):
            with self.assertRaisesRegex(ValueError, 'acceleration'):
                transition(values, 64, ease=True)

    def test_no_dispatch_without_both_parents(self):
        for key, options in [('push-up', dict(ease_repeat=True, planted_fit=True)),
                             ('push-up', dict(distal_fit=True)),
                             ('jumping-jack', dict(distal_fit=True, ease_repeat=True, toe_roll=True))]:
            with self.assertRaises(ValueError):
                build_folder(Path(key), **options)


BASE = OUTPUT / 'c10-20261215'


@unittest.skipUnless(all((BASE / k / 'diagnostic.glb').exists() for k in CONTROLS),
                     'Local shaped digit controls unavailable')
class DigitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {k: pinned_glb(BASE / k / 'diagnostic.glb', pin)[:2]
                      for k, pin in CONTROLS.items()}
        cls.parent = body(*cls.models['push-up'])
        cls.revised, cls.info = distal_skin(cls.parent)

    def test_shared_skin_and_exact_support_membership(self):
        self.assertEqual(self.info['rows'], {'toe.L': 113, 'toe.R': 112, 'finger.L': 0, 'finger.R': 59})
        self.assertEqual(self.info['retained_wrist_witnesses'], {'L': 0, 'R': 8})
        for key, model in self.models.items():
            skin = body(*model)
            revised, record = distal_skin(skin)
            self.assertEqual(record, self.info)
            preservation(revised, self.revised)
            policy = PROFILES[key].contact
            for k, ids in patches(skin, policy, False).items():
                np.testing.assert_array_equal(ids, patches(revised, policy, False)[k])

    def test_changed_seam_rejected(self):
        attrs = self.parent['attributes']
        weights = attrs['WEIGHTS_0'].copy()
        _, first, counts = np.unique(attrs['POSITION'], axis=0, return_index=True, return_counts=True)
        weights[first[counts > 1][0]] = 0.
        with self.assertRaisesRegex(ValueError, 'Split distal'):
            distal_skin(dict(self.parent, attributes=dict(attrs, WEIGHTS_0=weights)))

    def test_actual_swing_and_hold_skin_have_no_changed_outside_rows(self):
        changed = (self.parent['attributes']['WEIGHTS_0'] != self.revised['attributes']['WEIGHTS_0']).any(axis=1)
        for key, model in self.models.items():
            clip = Clip(*model)
            t = .750137 if key == 'push-up' else 785/3072
            world = clip.world(t)
            old, new = [posed_vertices(s, world) for s in (self.parent, self.revised)]
            np.testing.assert_array_equal(old[~changed], new[~changed])
            self.assertGreater(np.max(abs(old-new)), .0001)
            for ids in patches(self.parent, PROFILES[key].contact, False).values():
                self.assertEqual(old[ids, 1].min(), new[ids, 1].min())

    def test_real_planted_toes_stay_put_at_depth_and_off_grid(self):
        clip = Clip(*self.models['push-up'])
        for skin, corrected in [(self.parent, False), (self.revised, True)]:
            at = [posed_vertices(skin, clip.world(t)) for t in (0., .750137, .81123)]
            for key, ids in patches(skin, 'palm-toe-support', False).items():
                material = ids[at[0][ids, 1] <= .001]
                self.assertGreater(len(material), 20)
                for x in at[1:]:
                    self.assertTrue((abs(x[material, 1]) <= .001).all())
                    slip = np.linalg.norm((x-at[0])[material][:, [0, 2]], axis=1).max()
                    if corrected or key.startswith('palm'):
                        self.assertLess(slip, .00001)
                    else:
                        self.assertGreater(slip, .00009)

    def test_reject_wrong_clip_before_projection_and_reopen_jump_driver(self):
        with TemporaryDirectory(dir=OUTPUT) as root:
            folder = Path(root) / 'jumping-jack'
            folder.mkdir()
            with self.assertRaisesRegex(ValueError, 'exact fitted control'):
                refine(folder, *self.models['push-up'], {})
            doc, binary = load(BASE / folder.name / 'diagnostic.glb')
            revised = refine(folder, doc, bytearray(binary), {})
            preservation(body(*revised), self.revised)
            playback = Playback(Clip(*revised), body(*revised))
            self.assertEqual(playback.values.shape[1], 4)
