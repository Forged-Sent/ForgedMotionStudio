"""Check dihedral relaxation on a folded, split-vertex surface."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_elbow_fold import ElbowFoldRelaxation
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles


class ElbowFoldTest(unittest.TestCase):
    def test_relaxation_preserves_pins_and_welds(self):
        bind = np.array([[-1., -1., 0.], [1., -1., 0.], [1., 1., 0.], [-1., 1., 0.],
                         [0., 0., 0.], [0., 0., 0.]])
        triangles = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 5], [3, 0, 5]])
        field = SimpleNamespace(tri=triangles, first=np.arange(5), weld=np.array([0, 1, 2, 3, 4, 4]),
                                mobile=np.array([False, False, False, False, True, True]))
        seed = bind.copy()
        seed[4:, 2] = .7
        solver = ElbowFoldRelaxation(field, bind)
        self.assertGreater(fold_angles(seed, triangles, solver.fold_pairs).max(), MAX_FOLD_INCREASE_DEG)

        result, _ = solver.fit(bind, seed)

        np.testing.assert_array_equal(result[:4], seed[:4])
        np.testing.assert_array_equal(result[4], result[5])
        self.assertLess(fold_angles(result, triangles, solver.fold_pairs).max(), MAX_FOLD_INCREASE_DEG)


if __name__ == '__main__':
    unittest.main()
