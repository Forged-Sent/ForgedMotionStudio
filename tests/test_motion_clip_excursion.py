"""A point may reverse while remaining close to the place it entered."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_excursion import endpoint_step, excursions


class ExcursionTests(unittest.TestCase):
    def test_travel_includes_reversals_but_not_missing_samples(self):
        result = excursions([0, 1, 2, 5, 6], [8]*5,
                            [[0., 0.], [.0004, .0004], [0., 0.], [1., 0.], [1., .0001]])
        self.assertEqual(result['runs'], 2)
        self.assertTrue(result['within_limit'])
        self.assertEqual(result['paths_over_slip_distance'], 1)
        self.assertAlmostEqual(result['longest_path']['distance_m'], .0008*np.sqrt(2))
        self.assertEqual(result['longest_path']['end'], 2)

    def test_restart_only_measures_the_same_material_in_band_at_both_ends(self):
        first = np.array([[0., .001, 0.], [0., .00101, 0.], [0., 0., 0.]])
        last = np.array([[.003, -.001, .004], [1., 0., 0.], [1., -.002, 0.]])
        step = endpoint_step([8, 5, 12], first, last)
        self.assertEqual(step, dict(shared_vertices=1, above_limit=1, horizontal_m=.005, vertex=8))
        self.assertIsNone(endpoint_step([5, 12], first[1:], last[1:])['horizontal_m'])
        with self.assertRaises(ValueError):
            endpoint_step([8], first, last)

    def test_unordered_samples_can_pass_entry_and_fail_within_the_same_run(self):
        result = excursions([6, 4, 5], [7, 7, 7], [[0., -.0006], [0., 0.], [0., .0007]])
        self.assertAlmostEqual(result['entry']['distance_m'], .0007)
        self.assertAlmostEqual(result['diameter']['distance_m'], .0013)
        self.assertEqual([result['diameter'][k] for k in ('vertex', 'start', 'end')], [7, 5, 6])
        self.assertFalse(result['within_limit'])

    def test_gaps_reset_only_the_departing_row(self):
        result = excursions([0, 1, 2, 0, 2], [9, 9, 9, 4, 4],
                            [[0., 0.], [0., .0006], [0., .001], [0., 0.], [0., .03]])
        self.assertEqual((result['active_rows'], result['runs']), (2, 3))
        self.assertEqual(result['diameter']['vertex'], 9)
        self.assertTrue(result['within_limit'])
        self.assertIsNone(result['translation_bound'])

    def test_relative_drift_bound_uses_only_overlapping_intervals(self):
        ticks = np.array([1, 2, 3, 2, 3, 4])
        positions = np.array([[3., 4.], [0., 0.], [.0018, .0024], [0., 0.], [0., 0.], [2., 2.]])
        for points in [positions, positions + ticks[:, None] * [.001, -.003]]:
            bound = excursions(ticks, [30]*3 + [31]*3, points)['translation_bound']
            self.assertEqual((bound['start'], bound['end']), (2, 3))
            self.assertAlmostEqual(bound['lower_bound_m'], .0015)

    def test_bounding_box_is_not_the_diameter_and_blocks_do_not_reset(self):
        points = np.zeros((130, 2))
        points[65] = [-.00045, 0.]
        points[70] = [0., .0007]
        points[128] = [.00045, 0.]
        result = excursions(np.arange(130), np.zeros(130, dtype=int), points)
        self.assertTrue(result['within_limit'])
        self.assertEqual(result['diameter'], dict(start=65, end=128, vertex=0, distance_m=.0009))

    def test_no_vacuous_success_or_duplicate_observations(self):
        self.assertFalse(excursions(np.array([], int), np.array([], int), np.empty((0, 2)))['within_limit'])
        for ticks, points in [([1, 1], [[1., 1.], [1., 1.]]), ([1, 2], [[0., np.nan], [1., 1.]])]:
            with self.assertRaises(ValueError):
                excursions(ticks, [2, 2], points)
