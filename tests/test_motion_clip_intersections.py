"""Regression checks for self-contact changes on the actual skinned surface."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from motion_clip_intersections import differences, hits, summarize


class IntersectionTests(unittest.TestCase):
    def setUp(self):
        # Only face 0 is in the moving patch. The other two are outside.
        self.xyz = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0],
                             [.2, .2, -1.], [.2, .2, 1.], [1., .2, 1.],
                             [.5, .1, 1.], [.5, .1, 2.], [.5, .2, 1.]])
        self.faces = np.arange(9).reshape(3, 3)

    def read(self):
        return hits(self.xyz, self.faces, self.faces, [np.array([0])])

    def test_pairs_outside_the_patch_and_changed_identity_at_equal_total(self):
        a = self.read()
        self.assertEqual(a['confirmed'], [(0, 1)])
        self.assertEqual(a['margin'], [[0, 1]])
        self.faces[[1, 2]] = self.faces[[2, 1]]
        b = self.read()
        result = differences(a, b)
        self.assertEqual(result['confirmed'], dict(before=1, after=1, introduced=[(0, 2)], resolved=[(0, 1)]))
        summary = summarize([dict(time_s=.5, changes=result)])
        self.assertEqual(summary['confirmed']['introduced'], 1)
        self.assertEqual(summary['confirmed']['peak_time_s'], .5)

    def test_disagreement_is_retained_in_both_directions(self):
        with patch('motion_clip_intersections.interval_crossings', return_value=[]):
            report = self.read()
            self.assertEqual(report['confirmed'], [])
            self.assertEqual(report['segments_only'], [(0, 1)])
        with patch('motion_clip_intersections.crossing_flags',
                   return_value=(np.array([False]), np.array([False]))):
            self.assertEqual(self.read()['intervals_only'], [(0, 1)])

    def test_welded_corner_is_separate_from_a_disjoint_pair(self):
        self.xyz[3] = self.xyz[0]
        self.xyz[4:6] = [[.2, .2, 1.], [.4, .2, -1.]]
        weld = self.faces.copy()
        weld[1, 0] = 0
        result = hits(self.xyz, self.faces, weld, [np.array([0])])
        self.assertEqual(result['confirmed'], [])
        self.assertEqual(result['corner'], [[0, 1]])

    def test_nonfinite_and_empty_input_cannot_look_clear(self):
        self.xyz[2, 1] = np.nan
        with self.assertRaisesRegex(ValueError, 'Invalid'):
            self.read()
        with self.assertRaisesRegex(ValueError, 'Missing'):
            summarize([])
