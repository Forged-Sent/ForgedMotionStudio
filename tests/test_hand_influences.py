"""Regression checks for read-only influence evidence, including export seams."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_influences import dense_weights, subtree, neighborhood, edge_measurements, assert_frozen, fresh_output, sha


class HandInfluenceTests(unittest.TestCase):
    def test_output_slug_is_confined_and_existing_evidence_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as folder, patch('hand_capabilities.LANE', Path(folder)):
            destination = fresh_output('closure-influences-final')
            self.assertEqual(destination, Path(folder) / 'closure-influences-final')
            self.assertFalse(destination.exists())
            destination.mkdir()
            with self.assertRaises(FileExistsError):fresh_output('closure-influences-final')
            for value in ('../old-proof', '', 'bad/path', 'C:/outside', 'a'*62):
                with self.assertRaises(ValueError):fresh_output(value)

    def test_repeated_skin_slots_accumulate_and_unrelated_branch_is_zero(self):
        dense = dense_weights([[0, 0, 1, 2]], [[.2, .3, .5, 0]], 3)
        np.testing.assert_array_equal(dense, [[.5, .5, 0]])
        self.assertEqual(subtree(1, {1: 0, 2: 0, 3: 1, 4: 3}), {1, 3, 4})
        self.assertEqual(dense[:, [False, False, True]].sum(), 0)
        with self.assertRaises(ValueError):
            dense_weights([[3]], [[1]], 3)

    def test_seam_wedges_include_both_incident_surfaces_without_welding(self):
        rest = np.array([[0., 0, 0], [1., 0, 0], [0., 1, 0], [0., 0, 0], [-1., 0, 0]])
        triangles = np.array([[0, 1, 2], [3, 2, 4]])
        original = rest.copy()
        aliases, faces, vertices, edges = neighborhood(rest, triangles, 0)
        np.testing.assert_array_equal(aliases, [0, 3])
        np.testing.assert_array_equal(faces, [0, 1])
        np.testing.assert_array_equal(vertices, np.arange(5))
        self.assertEqual(len(edges), 6)
        np.testing.assert_array_equal(rest, original)

    def test_gradient_units_and_zero_length_edge_are_explicit(self):
        rest = np.array([[0., 0, 0], [.002, 0, 0], [0., 0, 0]])
        posed = rest * 1.5
        dense = np.array([[1., 0], [.25, .75], [1., 0]])
        rows = edge_measurements(rest, posed, dense, np.array([[0, 1], [0, 2]]), ['A', 'B'])
        self.assertAlmostEqual(rows[0]['weight_l1_per_rest_mm'], .75)
        self.assertAlmostEqual(rows[0]['length_ratio'], 1.5)
        self.assertEqual(rows[0]['signed_weight_changes'], {'A': -.75, 'B': .75})
        self.assertIsNone(rows[1]['length_ratio'])
        self.assertIsNone(rows[1]['weight_l1_per_rest_mm'])

    def test_changed_input_cannot_receive_frozen_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'input';path.write_bytes(b'original')
            snapshot = {path: sha(path)}
            assert_frozen(snapshot)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):assert_frozen(snapshot)


if __name__ == '__main__':
    unittest.main()
