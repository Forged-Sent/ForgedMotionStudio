"""Source preflight must never turn a geometric observation into a profile."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_screen import (FLOOR_BAND_M, SUBDIVISIONS, clearance, endpoint_screen,
                                palm_screen, rolling_screen, sample)
from motion_clips import ADDON, BASIC, PROFILES, open_pack
from hand_capabilities_validate import Clip, body


class ScreenTests(unittest.TestCase):
    def test_direct_repeat_is_strict_and_cannot_be_approved_by_coincident_endpoints(self):
        points = np.zeros((3, 3))
        self.assertEqual(endpoint_screen(points, points)['direct_repeat'], 'needs-review')
        end = points.copy()
        end[2, 1] = 1e-5
        result = endpoint_screen(points, end)
        self.assertEqual(result['direct_repeat'], 'incompatible')
        self.assertEqual(result['vertex'], 2)
        for bad in [end[:-1], end[:, :2], end * np.nan]:
            with self.assertRaisesRegex(ValueError, 'endpoint'):
                endpoint_screen(points, bad)

    def test_a_flight_between_keys_survives_and_penetration_is_reported(self):
        gaps = np.zeros((2 * SUBDIVISIONS + 1, 2))
        gaps[[1, -2]] = .02
        gaps[2] = -.01
        result = rolling_screen(gaps[::SUBDIVISIONS], lambda: gaps)
        self.assertIsNone(result['exclusion'])
        self.assertEqual(result['keys']['both_clear'], [])
        self.assertEqual(result['bake']['both_clear'], [[1, 1], [15, 15]])
        self.assertEqual(result['bake']['penetrated'], [[2, 2]])
        gaps[4, 0] = .002
        self.assertEqual(rolling_screen(gaps[::SUBDIVISIONS], lambda: gaps)['exclusion'], 'unilateral-subframe')

    def test_reject_mismatched_bake_and_invalid_minima(self):
        keys = np.zeros((2, 2))
        with self.assertRaisesRegex(ValueError, 'clock'):
            rolling_screen(keys, lambda: np.ones((9, 2)))
        for bad in ([[1., 0.]], [[1, 1], [np.nan, 1]], [[True, True], [False, False]], [[1], [0]]):
            with self.assertRaises(ValueError):
                clearance(bad)
        with self.assertRaises(ValueError):
            palm_screen([True, False], np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            palm_screen([1, 1], np.zeros((2, 4)))

    def test_unilateral_key_and_endpoint_preclude_bilateral_solve(self):
        keys = np.zeros((3, 2))
        keys[1, 0] = 2 * FLOOR_BAND_M
        self.assertEqual(rolling_screen(keys, self.fail)['exclusion'], 'unilateral-key')
        keys[-1] = .2
        self.assertEqual(rolling_screen(keys, self.fail)['exclusion'], 'boundary-clear')

    def test_four_contacts_are_distinct_from_palm_height_veto(self):
        gaps = np.zeros((3, 4))
        gaps[0, 1] = -3 * FLOOR_BAND_M
        gaps[1, 3] = .2
        result = palm_screen([True] * 3, gaps)
        self.assertIsNone(result['exclusion'])
        self.assertEqual(result['four_in_band'], [[2, 2]])
        self.assertEqual(result['penetrated'], [[0, 0]])
        gaps[0, 0] = 3 * FLOOR_BAND_M
        self.assertEqual(palm_screen([True] * 3, gaps)['exclusion'], 'palm-clear')
        self.assertEqual(palm_screen([True, False, True], gaps)['exclusion'], 'not-prone')

    def test_other_licensed_takes_do_not_supply_a_two_flight_repeat(self):
        g, b, _ = open_pack(BASIC)
        skin = body(g, b)
        for index, name, reason in [(32, 'Jump_Land', 'flight-count'),
                                    (33, 'Jump_Start', 'boundary-clear'),
                                    (80, 'Walk', 'unilateral-key')]:
            with self.subTest(clip=name):
                self.assertEqual(g['animations'][index]['name'], name)
                clip = Clip(g, b, index)
                row = sample(clip, skin, round(clip.duration * 24) + 1)['stance-flight']
                self.assertEqual(row['exclusion'], reason)
                self.assertNotIn('flight_clock', row)
                self.assertNotIn('source_endpoints', row)

    def test_measured_action_and_near_miss_are_not_registered_by_screening(self):
        g, b, _ = open_pack(ADDON)
        skin = body(g, b)
        original = dict(PROFILES)
        for index in (40, 50, 59):
            clip = Clip(g, b, index)
            result = sample(clip, skin, round(clip.duration * 24) + 1)
            if index == 40:
                rolling = result['stance-flight']
                self.assertIsNone(rolling['exclusion'])
                self.assertEqual(rolling['bake']['both_clear'], [[50, 142], [145, 238]])
                self.assertEqual(rolling['source_endpoints']['direct_repeat'], 'incompatible')
                self.assertAlmostEqual(rolling['source_endpoints']['seam_m'], .055977774, places=7)
                dense = rolling['flight_clock']
                self.assertEqual((dense['rate_hz'], dense['samples']), (3072, 3841))
                self.assertEqual(dense['phases']['airborne_ticks'], [[786, 2287], [2308, 3812]])
                self.assertIn([2288, 2307], dense['phases']['supported_ticks'])
                self.assertFalse(dense['tick_pass'])
                events = dense['clearance_crossings']
                self.assertEqual([e['patch'][-1] for e in events], list('RLRLLRLR'))
                self.assertEqual([e['entering'] for e in events], [True, True, False, False] * 2)
                for left, right in zip(events[::2], events[1::2], strict=True):
                    self.assertLess(left['after_s'], right['before_s'])
                self.assertGreater(dense['slip']['sole.L']['peak_m'], .02)
            if index == 50:
                planted = result['palm-toe-support']
                self.assertIsNone(planted['exclusion'])
                self.assertEqual(planted['four_in_band'], [])
                self.assertTrue(planted['penetrated'])
                self.assertEqual(planted['source_endpoints']['direct_repeat'], 'incompatible')
                self.assertAlmostEqual(planted['source_endpoints']['seam_m'], .021026, places=5)
            if index == 59:
                self.assertTrue(all(v['exclusion'] for v in result.values()))
                self.assertTrue(all('source_endpoints' not in v and 'flight_clock' not in v
                                    for v in result.values()))
        self.assertEqual(PROFILES, original)
