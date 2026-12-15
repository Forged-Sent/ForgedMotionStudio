"""Source preflight must never turn a geometric observation into a profile."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_screen import FLOOR_BAND_M, SUBDIVISIONS, clearance, palm_screen, rolling_screen, sample
from motion_clips import ADDON, PROFILES, open_pack
from hand_capabilities_validate import Clip, body


class ScreenTests(unittest.TestCase):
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
            if index == 50:
                planted = result['palm-toe-support']
                self.assertIsNone(planted['exclusion'])
                self.assertEqual(planted['four_in_band'], [])
                self.assertTrue(planted['penetrated'])
            if index == 59:
                self.assertTrue(all(v['exclusion'] for v in result.values()))
        self.assertEqual(PROFILES, original)
