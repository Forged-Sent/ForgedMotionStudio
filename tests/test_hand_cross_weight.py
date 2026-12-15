import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_cross_weight import SOURCE_RUN, VERTICES, corrected_weights, patch_glb
from hand_lab_validate import LabClip
from hand_mcp_web import run_folder
from hand_palm_closure import isolation_metrics
from hand_capabilities_validate import masks


@unittest.skipUnless(run_folder(SOURCE_RUN).exists(), 'deform-palm-02 hand fixture is not installed')
class CrossWeightRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = run_folder(SOURCE_RUN)
        cls.previous = LabClip(folder / 'full-original.glb')
        cls.candidate = LabClip(folder / 'full-native.glb')
        with tempfile.TemporaryDirectory() as tmp:
            for variant, clip in [('original', cls.previous), ('native', cls.candidate)]:
                name = f'full-{variant}.glb'
                source = folder / name
                output = Path(tmp) / name
                changes = patch_glb(source, clip, output)
                old, new = source.read_bytes(), output.read_bytes()
                if variant == 'native':
                    cls.changes = changes
                    cls.original_bytes, cls.repaired_bytes = old, new
                setattr(cls, f'repaired_{variant}', LabClip(output))

    def test_exact_weight_slots_only(self):
        self.assertEqual(self.candidate.g, self.repaired_native.g)
        expected = bytearray(self.original_bytes)
        start = len(self.original_bytes) - len(self.candidate.b) + 3406032
        rows = self.repaired_native.data['attributes']['WEIGHTS_0']
        for change in self.changes:
            offset = start + change['vertex'] * 16 + change['slot'] * 4
            expected[offset:offset + 4] = rows[change['vertex'], change['slot']].tobytes()
        self.assertEqual(expected, self.repaired_bytes)
        diff = np.argwhere(rows != self.candidate.data['attributes']['WEIGHTS_0'])
        self.assertEqual(diff.tolist(), [[int(i), j] for i in VERTICES for j in (0, 3)])

    def test_repairs_isolation_and_preserves_all_other_vertices(self):
        regions = masks(self.candidate.data, 'L')
        old = self.candidate.posed(3.)
        new = self.repaired_native.posed(3.)
        before = isolation_metrics(old, self.previous.posed(3.), regions)
        after = isolation_metrics(new, self.repaired_original.posed(3.), regions)
        self.assertFalse(before['passed'])
        self.assertTrue(after['passed'])
        self.assertEqual(after['outside_max_component_m'], 0.)
        self.assertEqual(np.flatnonzero(np.any(new != old, axis=1)).tolist(), VERTICES.tolist())

    def test_rejects_changed_source_weight(self):
        data = self.candidate.data
        values = data['attributes']['WEIGHTS_0'].copy()
        values[VERTICES[0], 3] *= .5
        modified = {**data, 'attributes': {**data['attributes'], 'WEIGHTS_0': values}}
        with self.assertRaisesRegex(ValueError, 'weights differ'):
            corrected_weights(modified)

    def test_same_four_fingerprints_in_reindexed_skin(self):
        data = self.candidate.data
        row_indices = [3, 0, 4, 2]
        reindexed = {name: np.zeros((5, 4), dtype=values.dtype) for name, values in data['attributes'].items()
                     if name in ('WEIGHTS_0', 'JOINTS_0')}
        for name, values in reindexed.items():
            values[row_indices] = data['attributes'][name][VERTICES]
        moved = {**data, 'attributes': reindexed}
        np.testing.assert_array_equal(corrected_weights(moved, vertices=row_indices), corrected_weights(data))
        with self.assertRaisesRegex(ValueError, 'weights differ'):
            corrected_weights(moved, vertices=[0, 3, 4, 2])


if __name__ == '__main__':
    unittest.main()
