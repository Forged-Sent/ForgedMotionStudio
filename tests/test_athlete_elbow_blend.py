import unittest
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from athlete_elbow_blend import SOURCE, SOURCE_SHA, smooth_elbows, weighted_binary
from hand_capabilities_validate import body, sha
from heatsy_gltf import load


@unittest.skipUnless(SOURCE.is_file(), 'Prepared relaxed MPFB export required')
class ElbowBlendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha(SOURCE) != SOURCE_SHA:
            raise ValueError('Unexpected relaxed athlete fixture')
        cls.document, cls.binary = load(SOURCE)
        cls.skin = body(cls.document, cls.binary)

    def test_zero_strength_preserves_exact_source_bytes(self):
        weights, _, _ = smooth_elbows(self.skin, strength=0.)
        self.assertEqual(weighted_binary(self.document, self.binary, self.skin, weights), self.binary)

    def test_blend_is_limited_to_same_two_bone_influences(self):
        weights, weld, _ = smooth_elbows(self.skin)
        before = self.skin['attributes']['WEIGHTS_0']
        changed = np.any(weights != before, axis=1)
        self.assertEqual(int(changed.sum()), 1015)
        np.testing.assert_array_equal(weights > 0, before > 0)
        for i in np.flatnonzero(changed):
            indices = self.skin['attributes']['JOINTS_0'][i, weights[i] > 0]
            names = {self.skin['names'][j] for j in indices}
            self.assertIn(names, ({'upperarm02.L', 'lowerarm01.L'}, {'upperarm02.R', 'lowerarm01.R'}))
        representative = np.unique(weld[changed], return_index=True)[1]
        self.assertEqual(len(representative), 867)
        np.testing.assert_allclose(weights.sum(axis=1), before.sum(axis=1), rtol=0, atol=2e-7)


if __name__ == '__main__':
    unittest.main()
