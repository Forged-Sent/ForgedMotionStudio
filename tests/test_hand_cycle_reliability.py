import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_cycle_reliability import interval_times, key_and_midpoint_times
from hand_knuckle_creases import frozen_vertices
from hand_lab_validate import self_crossings
from hand_mcp_isolation_probe import compare_coupling
from hand_pad_seating import repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics
from hand_deformation_lab import SOURCE
from hand_mcp_web import run_folder
from hand_phalanx_shape import SOURCE_RUN, boundary_taper, inputs, make_target


class AnimationCoverageTests(unittest.TestCase):
    def test_irregular_keys_include_each_neighbor_midpoint(self):
        actual = key_and_midpoint_times([0., .2, 1.])
        np.testing.assert_allclose(actual, [0., .1, .2, .6, 1.], rtol=0, atol=1e-15)

    def test_rejects_invalid_animation_keys(self):
        for keys in ([0.], [0., 0.], [1., 0.], [0., np.nan], [0., np.inf], [[0., 1.]]):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                key_and_midpoint_times(keys)

    def test_samples_each_interval_at_higher_density(self):
        keys = [0., .125, .75, 1.]
        phases = interval_times(keys, 8)
        self.assertEqual(len(phases), 25)
        np.testing.assert_array_equal(phases[::8], keys)
        self.assertTrue(np.all(np.diff(phases) > 0))
        with self.assertRaisesRegex(ValueError, 'representable'):
            interval_times([1., np.nextafter(1., 2.)], 8)


@unittest.skipUnless(SOURCE.parent.exists(), 'combined-bare hand fixture is not installed')
class CouplingTests(unittest.TestCase):
    def test_equal_middle_angle_is_not_equal_deformation(self):
        state, _ = repaired_state()
        result = compare_coupling(state, PalmDiagnostics(state))
        self.assertFalse(result['isolated']['passed'])
        self.assertTrue(result['coupled']['passed'])
        self.assertFalse(result['index_reset']['passed'])


@unittest.skipUnless(run_folder(SOURCE_RUN).exists(), 'deform-contour-refine-01 hand fixture is not installed')
class PreservedHandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, _ = repaired_state()
        cls.diagnostic = PalmDiagnostics(cls.state)
        folder, rows = inputs()
        cls.closed = source_clip(folder, rows['full-native'])
        cls.neutral = source_clip(folder, rows['cycle-native']).posed(0.)

    def test_contact_boundary_taper_is_weld_consistent(self):
        fixed = frozen_vertices(self.diagnostic)
        taper = boundary_taper(self.neutral, self.diagnostic, fixed)
        np.testing.assert_array_equal(taper[fixed], 0.)
        self.assertTrue(np.any((taper > 0) & (taper < 1)))
        self.assertTrue(np.all((taper >= 0) & (taper <= 1)))
        _, first = np.unique(self.diagnostic.weld, return_index=True)
        np.testing.assert_array_equal(taper, taper[first][self.diagnostic.weld])

    def test_shaft_candidate_keeps_contact_and_stays_clear_at_closure(self):
        positions, normals, delta, fixed, rows = make_target(self.closed, self.neutral, self.diagnostic, 'fold')
        self.assertEqual(len(rows), 4)
        self.assertGreater(np.max(np.linalg.norm(delta, axis=1)), .0003)
        np.testing.assert_array_equal(positions[fixed], 0.)
        np.testing.assert_array_equal(normals[fixed], 0.)
        before = self.closed.posed(3.)
        self.assertEqual(self.diagnostic.contact(before + delta), self.diagnostic.contact(before))
        crossing = self_crossings(before + delta, self.diagnostic.faces, self.diagnostic.weld)
        self.assertEqual((crossing['proper'], crossing['margin']), (0, 0))


if __name__ == '__main__':
    unittest.main()
