"""Crossings are supplemental evidence. They cannot approve a contact."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_events import FLOOR_BAND_M, crossings, patch_reader, probe_intervals, state
from motion_clip_flight import check_bilateral
from motion_clip_geometry import Clip, body, patches
from motion_clips import PROFILES, open_pack


class EventTests(unittest.TestCase):
    def test_original_second_takeoff_is_unilateral_between_bilateral_ticks(self):
        profile = PROFILES['jumping-jack']
        g, b, _ = open_pack(profile.pack)
        skin = body(g, b)
        read = patch_reader(Clip(g, b, profile.clip), skin, patches(skin, profile.contact, True))

        def within_tick(fraction):
            return read((2307 + fraction) / 3072)

        endpoints = {key: [within_tick(i)[key] for i in (0, 1)] for key in ('sole.L', 'sole.R')}
        for side in endpoints.values():
            self.assertEqual([state(v) for v in side], ['in_band', 'clear'])
        left, right = crossings(dict(rate_hz=1, samples=2, gaps_m=endpoints), within_tick)
        self.assertEqual([left['patch'], right['patch']], ['sole.L', 'sole.R'])
        self.assertAlmostEqual(left['before_s'], .15645, delta=.0001)
        self.assertAlmostEqual(right['before_s'], .89160, delta=.0001)
        gaps = within_tick((left['after_s'] + right['before_s']) / 2)
        self.assertGreater(gaps['sole.L'], FLOOR_BAND_M + 50e-6)
        self.assertLess(gaps['sole.R'], FLOOR_BAND_M - 50e-6)
        with self.assertRaisesRegex(ValueError, 'Unilateral'):
            check_bilateral(dict(gaps_m=gaps, flight=False, clearance_m=0.))

    def test_non_linear_crossings_can_hide_a_split_inside_one_tick(self):
        # Both regular ticks agree. Each sole crosses at a different time.
        def moving(a, b):
            return lambda t: {side: FLOOR_BAND_M + .0002 * (t*t - turn*turn)
                              for side, turn in [('L', a), ('R', b)]}

        readers = dict(source=moving(.2, .8), mpfb=moving(.5, .5))
        events = []
        for read in readers.values():
            gaps = {k: [read(t)[k] for t in (0., 1.)] for k in ('L', 'R')}
            events.extend(crossings(dict(rate_hz=1, samples=2, gaps_m=gaps), read))
        for row, expected in zip(events, [.2, .8, .5, .5], strict=True):
            self.assertTrue(row['entering'])
            self.assertEqual(row['boundary'], 'clear')
            self.assertLessEqual(row['before_s'], expected)
            self.assertGreaterEqual(row['after_s'], expected)
            self.assertLessEqual(row['after_s'] - row['before_s'], 2**-16)
        probes = probe_intervals(events, readers)
        self.assertEqual(len(probes), 2)
        for row in probes:
            self.assertTrue(row['clear_mismatch'])
            self.assertEqual(row['split'], dict(source=True, mpfb=False))

    def test_penetration_and_clearance_have_distinct_inclusive_boundaries(self):
        def height(t):
            return {'palm': FLOOR_BAND_M * (2 - 4*t)}
        trace = dict(rate_hz=1, samples=2, gaps_m={'palm': [height(t)['palm'] for t in (0., 1.)]})
        clear, below = crossings(trace, height)
        self.assertEqual((clear['boundary'], clear['entering'], clear['after_s']), ('clear', False, .25))
        self.assertEqual((below['boundary'], below['entering'], below['before_s']), ('below', True, .75))
        self.assertEqual(state(FLOOR_BAND_M), state(-FLOOR_BAND_M))
        self.assertEqual(state(FLOOR_BAND_M), 'in_band')
        with self.assertRaisesRegex(ValueError, 'disagree'):
            crossings(trace, lambda t: height(1-t))
        with self.assertRaisesRegex(ValueError, 'height trace'):
            crossings(dict(trace, samples=3), height)
        with self.assertRaises(ValueError):
            state(float('nan'))

    def test_absence_of_sign_change_does_not_certify_continuity(self):
        def height(t):
            return {'toe': 8 * FLOOR_BAND_M * t * (1-t)}
        self.assertEqual(crossings(dict(rate_hz=1, samples=2, gaps_m={'toe': [0., 0.]}), height), [])
        self.assertEqual(state(height(.5)['toe']), 'clear')
        self.assertEqual(probe_intervals([], {}), [])
