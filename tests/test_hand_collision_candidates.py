import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_collision_candidates import grouped_pairs
from hand_lab_validate import self_crossings


class CollisionBroadPhaseTests(unittest.TestCase):
    def compare(self, triangles, weld=None):
        points = np.asarray(triangles, dtype=float).reshape(-1, 3)
        faces = np.arange(len(points)).reshape(-1, 3)
        weld = np.arange(len(points)) if weld is None else np.asarray(weld)
        original = self_crossings(points, faces, weld)
        grouped = self_crossings(points, faces, weld, broad_phase=grouped_pairs)
        self.assertEqual((grouped['proper'], grouped['margin']), (original['proper'], original['margin']))
        return grouped

    def test_detects_intersection_across_radius_buckets(self):
        triangles = [[[-1, -1, 0], [1, -1, 0], [0, 1, 0]],
                     [[-.1, 0, -.12], [.1, 0, .12], [.1, .16, -.12]],
                     [[9, 9, 9], [11, 9, 9], [10, 11, 9]]]
        self.assertGreater(self.compare(triangles)['margin'], 0)

    def test_retains_welded_adjacency_exclusion(self):
        triangles = [[[-1, -1, 0], [1, -1, 0], [0, 1, 0]],
                     [[-1, -1, 0], [.1, 0, .12], [.1, .16, -.12]]]
        self.assertGreater(self.compare(triangles)['proper'], 0)
        weld = [0, 1, 2, 0, 4, 5]
        self.assertEqual(self.compare(triangles, weld)['proper'], 0)

    def test_matches_legacy_counts_with_many_triangle_sizes(self):
        rng = np.random.default_rng(685)
        radius = np.exp(rng.uniform(-4, 1, size=(180, 1, 1)))
        triangles = rng.uniform(-1, 1, (180, 1, 3)) + radius * rng.normal(0, .25, (180, 3, 3))
        self.assertGreater(self.compare(triangles)['proper'], 0)


if __name__ == '__main__':
    unittest.main()
