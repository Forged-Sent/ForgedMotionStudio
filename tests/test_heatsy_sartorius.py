"""An aggregate pair count cannot override an independently reconstructed rigid tip."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from heatsy_sartorius_crossings import box_candidates, crossing_pairs
from heatsy_sartorius_measure import check_fixed_cap_pairs
from heatsy_shared_result import exact_rest_hits
from heatsy_interface_clearance import edge_certificate


class FixedTipTests(unittest.TestCase):
    def test_independent_corner_travel_requires_twice_the_cap_allowance(self):
        triangle = np.array([[-.005, -.005, 0.], [.005, -.005, 0.], [0., .005, 0.]])
        segment = np.array([[0., 0., -.00003], [0., 0., .00009]])
        proof = edge_certificate(triangle, segment)
        self.assertAlmostEqual(proof['radius_mm'], .030)
        self.assertGreater(proof['minimum_parameter'], 1e-6)
        self.assertGreater(proof['determinant_floor_m3'], 1e-12)
        # The same proper intersection is reachable from its boundary when
        # the two sides can independently spend ten micrometres each.
        segment[0, 2] = -.000019
        with self.assertRaisesRegex(ValueError, 'could leave the interior'):
            edge_certificate(triangle, segment)
        segment[:, 0] = .02
        with self.assertRaisesRegex(ValueError, 'strict intersection'):
            edge_certificate(triangle, segment)

    def test_complete_neighborhood_finds_opposite_edge_at_a_shared_corner(self):
        points = np.array([[0,0,0], [1,0,0], [0,1,0], [.2,.2,-.01], [.2,.2,.01],
                           [0,0,1], [4,0,0], [5,0,0], [4,1,0]], dtype=float)
        tri = np.array([[0,1,2], [0,3,4], [0,1,5], [6,7,8]])
        found = crossing_pairs(points, tri, np.array([0]), complete=True, include_corners=True)
        self.assertEqual(found['shared_corner'], {(0,1)})
        self.assertEqual(found['shared_corner_margin_0_1mm'], {(0,1)})
        self.assertEqual(found['proper'], set())
        for height, over_margin in ((1/8192, True), (1/16384, False)):
            points[[3,4], 2] = [-height, height]
            hit, = exact_rest_hits(points, tri[[0,1]])
            self.assertEqual(hit['edge'], [3,4])
            self.assertEqual(hit['t'], '1/2')
            self.assertEqual(hit['over_0_1mm'], over_margin)

    def test_surface_partition_keeps_every_overlapping_box(self):
        points = np.random.default_rng(72).normal(size=(240, 3))
        tri = np.arange(len(points)).reshape(-1, 3)
        subset = np.arange(1, len(tri), 2)
        low, high = points[tri].min(axis=1), points[tri].max(axis=1)
        reference = {(i,j) for i in subset for j in range(len(tri))
                     if np.all(low[i] <= high[j]) and np.all(high[i] >= low[j])}
        self.assertEqual(set(map(tuple, box_candidates(points, tri, subset))), reference)

    def test_check_both_pair_sets_by_face_identity(self):
        metrics = ('proper', 'margin_0_1mm')
        standing = {'difference': {key: {'incoming': {'count': 1}} for key in metrics}}
        pairs = {key: {'incoming': [[10, 20, 95, 103]]} for key in metrics}
        proof = {key: {'incoming': [{'faces': [10, 20]}]} for key in metrics}
        check_fixed_cap_pairs(standing, pairs, proof)
        for key in metrics:
            with self.subTest(metric=key), self.assertRaisesRegex(ValueError, 'pair identities'):
                replaced = {**pairs, key: {'incoming': [[10, 21, 95, 103]]}}
                check_fixed_cap_pairs(standing, replaced, proof)
