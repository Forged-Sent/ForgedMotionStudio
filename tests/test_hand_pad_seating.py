import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_lab_validate import self_crossings
from hand_deformation_lab import SOURCE
from hand_mcp_web import run_folder
from hand_pad_seating import REPAIRED_RUN, candidate, repaired_state, source_clip, source_rows
from hand_palm_closure import PalmDiagnostics, isolation_metrics, target
from hand_reference_contours import hybrid


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class PadSeatingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, _ = repaired_state()
        cls.refined, cls.angles = candidate(cls.baseline)
        cls.diagnostic = PalmDiagnostics(cls.baseline)
        cls.before = hybrid(*cls.baseline[:3], target(), cls.baseline[3])
        cls.after = hybrid(*cls.refined[:3], cls.angles, cls.refined[3])

    def test_broader_pad_gaps_improve_without_crossings(self):
        before = self.diagnostic.contact(self.before)
        after = self.diagnostic.contact(self.after)
        for digit in before:
            for percentile in ('median', 'p90'):
                self.assertLess(after[digit]['pad_mm'][percentile], before[digit]['pad_mm'][percentile])
        crossings = self_crossings(self.after, self.diagnostic.faces, self.diagnostic.weld)
        self.assertEqual((crossings['proper'], crossings['margin']), (0, 0))

    @unittest.skipUnless(run_folder(REPAIRED_RUN).exists(), 'Repaired hand reference is not installed')
    def test_repaired_skin_and_isolation(self):
        folder, rows = source_rows()
        protected = source_clip(folder, rows['full-native'])
        weights = self.refined[3]['attributes']['WEIGHTS_0']
        np.testing.assert_array_equal(weights, protected.data['attributes']['WEIGHTS_0'])
        result = isolation_metrics(self.after, self.before, self.diagnostic.regions)
        self.assertTrue(result['passed'])
        self.assertEqual(result['outside_max_component_m'], 0.)
        self.assertEqual(result['thumb_max_component_m'], 0.)

    def test_interphalangeal_coordinates_and_axes_are_preserved(self):
        for joint, angle in target().items():
            if '-1.' in joint:
                continue
            self.assertEqual(self.angles[joint], angle)
            np.testing.assert_array_equal(self.refined[0]['axes'][joint], self.baseline[0]['axes'][joint])


if __name__ == '__main__':
    unittest.main()
