import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_palm_closure import PalmDiagnostics, target, distribution, isolation_metrics
from hand_flexion_contours import profiles, closed_target
from hand_deformation_lab import SOURCE
from hand_reference_contours import hybrid


class ClosureParameterTests(unittest.TestCase):
    def test_nonfinite_and_empty_samples_fail_closed(self):
        for values in ([], [np.nan], [np.inf], [-np.inf], [[0.]]):
            with self.assertRaises(ValueError): distribution(values)

    def test_unchanged_isolation_threshold_and_invalid_inputs(self):
        base = np.zeros((3, 3)); posed = base.copy()
        regions = dict(hand=np.array([False, True, True]), thumb=np.array([False, True, False]))
        posed[0, 0] = 1e-5
        self.assertFalse(isolation_metrics(posed, base, regions)['passed'])
        posed[0, 0] = np.nextafter(1e-5, 0.)
        self.assertTrue(isolation_metrics(posed, base, regions)['passed'])
        posed[1, 0] = 1e-12
        self.assertFalse(isolation_metrics(posed, base, regions)['passed'])
        for value in (np.nan, np.inf, -np.inf):
            bad = base.copy(); bad[0, 0] = value
            with self.assertRaises(ValueError): isolation_metrics(bad, base, regions)
        with self.assertRaises(ValueError): isolation_metrics(base[:2], base, regions)

    def test_only_three_mcp_coordinates_change(self):
        base = closed_target(); proposed = target()
        changed = {name for name in base if base[name] != proposed[name]}
        self.assertEqual(changed, {'finger3-1.L', 'finger4-1.L', 'finger5-1.L'})
        for name in base:
            if '-1.' not in name: self.assertEqual(base[name], proposed[name])


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class PalmClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = profiles()[0]['plane']
        cls.diagnostic = PalmDiagnostics(cls.state)
        cls.baseline = cls.diagnostic.evaluate(closed_target())
        cls.candidate = cls.diagnostic.evaluate(target())

    def test_closure_reaches_each_finger_without_crossing(self):
        self.assertTrue(self.candidate['geometric_screen_pass'])
        self.assertEqual(self.candidate['crossings']['proper'], 0)
        self.assertEqual(self.candidate['crossings']['margin'], 0)
        for digit in (3, 4, 5):
            before = self.baseline['contact'][digit]
            after = self.candidate['contact'][digit]
            self.assertLess(after['terminal_mm']['minimum'], 2.)
            self.assertLess(after['pad_mm']['median'], before['pad_mm']['median'])
            self.assertLess(after['pad_mm']['p90'], before['pad_mm']['p90'])
        self.assertGreater(self.baseline['contact'][3]['terminal_mm']['minimum'], 4.)

    def test_small_gap_cannot_hide_penetration(self):
        excessive = closed_target(); excessive['finger2-1.L'] += 1
        result = self.diagnostic.evaluate(excessive)
        self.assertTrue(result['deformation']['passed'])
        self.assertLess(result['contact'][2]['terminal_mm']['minimum'], .2)
        self.assertGreater(result['crossings']['margin'], 0)
        self.assertFalse(result['geometric_screen_pass'])

    def test_thumb_unchanged_but_opposite_hand_leak_is_rejected(self):
        case, data, translations, runtime = self.state
        a = hybrid(case, data, translations, closed_target(), runtime)
        b = hybrid(case, data, translations, target(), runtime)
        protected = self.diagnostic.regions['thumb']
        np.testing.assert_array_equal(a[protected], b[protected])
        self.assertEqual(self.baseline['contact'][2], self.candidate['contact'][2])
        self.assertEqual(set(self.candidate['isolation']['vertices_over_tolerance']), {3247, 27129, 27150, 59399})
        self.assertGreater(self.candidate['isolation']['outside_max_component_m'], 5e-5)
        self.assertFalse(self.candidate['technical_pass'])

    def test_patch_selection_is_fixed_and_deduplicated(self):
        snapshot = self.diagnostic.regions_record()
        self.diagnostic.contact(hybrid(*self.state[:3], target(), self.state[3]))
        self.assertEqual(snapshot, self.diagnostic.regions_record())
        for ids in self.diagnostic.pads.values():
            self.assertEqual(len(ids), len(np.unique(self.diagnostic.weld[ids])))
        # Distribution exposes floating patch regions even near a touching sample.
        self.assertGreater(self.candidate['contact'][3]['pad_mm']['p90'], 5.)

    def test_nonfinite_diagnostic_surface_fails_closed(self):
        bad = self.diagnostic.rest.copy(); bad[0, 0] = np.nan
        with self.assertRaises(ValueError): self.diagnostic.contact(bad)

if __name__ == '__main__':
    unittest.main()
