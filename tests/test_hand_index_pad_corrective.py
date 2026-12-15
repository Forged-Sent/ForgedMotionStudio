"""Tests for the localized pad taper and its independent triangle checks."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_index_pad_corrective import ANCHOR_CLEARANCE_M, intact_shape, local_shape, pad_strength


class LocalizedIndexPadTests(unittest.TestCase):
    def test_taper_vanishes_at_both_fixed_boundaries(self):
        radius = .008
        near = ANCHOR_CLEARANCE_M
        self.assertEqual(pad_strength(np.array(0.), radius, near, .003), 0.)
        self.assertEqual(pad_strength(np.array(radius), radius, .003, .003), 0.)
        self.assertEqual(pad_strength(np.array(radius*1.1), radius, .003, .003), 0.)
        self.assertEqual(pad_strength(np.array(0.), radius, .003, .003), 1.)
        self.assertLess(pad_strength(np.array(radius*.999), radius, .003, .003), 1e-8)

    def test_taper_respects_the_signed_clearance_envelope(self):
        original = np.linspace(ANCHOR_CLEARANCE_M, .012, 256)
        strength = pad_strength(np.zeros_like(original), .008, original, .002998)
        displacement = strength*.001198
        self.assertTrue(np.all(original-displacement>=ANCHOR_CLEARANCE_M-1e-12))

    def test_a_reversed_face_fails_even_with_unchanged_edge_lengths(self):
        held = np.array([[0.,0.,0.],[.002,0.,0.],[0.,.002,0.]])
        modified = held.copy()
        modified[2,1] *= -1
        checked = local_shape(held, held, modified, np.array([[0,1,2]]), np.array([False,False,True]))
        self.assertEqual(checked['min_edge_ratio'], 1.)
        self.assertEqual(checked['min_triangle_area_ratio'], 1.)
        self.assertEqual(checked['faces_reversed'], 1)
        self.assertFalse(intact_shape(checked))
