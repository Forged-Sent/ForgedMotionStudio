"""Fail closed on crossing identity swaps, pinned strain witnesses and local ridge failures."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_contact_alignment import case_data
from hand_elbow_held_audit import worktree_files
from hand_elbow_held_diagnose import ring_distances
from hand_elbow_held_reference import JOINT_SHA, held_gate, identities, support_box
from hand_elbow_surface import DEFAULT, SurfaceField, candidate_pairs, digest, output_path, read
from hand_elbow_surface_trial import hits


class RawGateTests(unittest.TestCase):
    def test_audit_requires_explicit_paths_for_a_rename_with_unstaged_edits(self):
        with patch('hand_elbow_held_audit.subprocess.check_output', return_value=b'RM new.md\0old.md\0'):
            with self.assertRaisesRegex(ValueError, 'user-files'):
                worktree_files()

    def test_crossing_pair_can_enter_while_another_persists_and_count_is_constant(self):
        fixed = np.array([[0., -.01, -.01], [0., .01, -.01], [0., 0., .01]])
        mobile = np.array([[-.001, 0., 0.], [.001, .002, 0.], [.001, 0., .003]])
        # Three separated neighborhoods: one persists, one clears, one enters.
        points = np.vstack([np.vstack((fixed, mobile + [offset, 0., 0.])) + [0., i*.1, 0.]
                            for i, offset in enumerate((0., 0., .003))])
        tri = np.arange(18).reshape(-1, 3)
        shifted = points.copy()
        shifted[9:12, 0] += .003
        shifted[15:18, 0] -= .003
        bound = abs(shifted-points)+1e-9
        changing = np.repeat(np.arange(6)[:, None]%2 == 1, 3, axis=1)
        swept = candidate_pairs(points, tri, np.arange(18), bound, bound, changing, np.zeros(6, bool))
        for before, after in zip(hits(points, tri, swept), hits(shifted, tri, swept)):
            self.assertEqual(len(before), len(after))
            self.assertEqual(identities(before, after),
                             dict(entered=[(4, 5)], persisted=[(0, 1)], cleared=[(2, 3)]))

    def test_passing_local_geometry_cannot_override_wider_or_raw_gates(self):
        good = dict(full_pass=True, swivel_boundary=dict(passed=True))
        self.assertTrue(held_gate([], good, dict(passed=True), True, 0., 0.))
        self.assertFalse(held_gate([], dict(good, swivel_boundary=dict(passed=False)),
                                   dict(passed=True), True, 0., 0.))
        for raw, local, grip, seam, fold in [([(0, 1)], True, True, 0., 0.),
                                             ([], False, True, 0., 0.), ([], True, False, 0., 0.),
                                             ([], True, True, .000001, 0.), ([], True, True, 0., 11.)]:
            self.assertFalse(held_gate(raw, good, dict(passed=local), grip, seam, fold))


@unittest.skipUnless((output_path(DEFAULT)/'joint.glb').exists(), 'Sealed local checkpoint unavailable')
class HeldCheckpointTests(unittest.TestCase):
    def test_welded_support_cannot_repair_remote_edges(self):
        folder = output_path(DEFAULT)
        self.assertEqual(digest(folder/'joint.glb'), JOINT_SHA)
        row = read(folder/'joint-measurement.json')
        field = SurfaceField()
        p = case_data(folder/'joint.glb')['posed']
        raw, margin = hits(p, field.tri, field.pairs)
        np.testing.assert_array_equal(raw, row['expanded']['raw'])
        self.assertEqual((len(raw), len(margin)), (33, 32))
        radius = support_box(field.weld, field.tri, raw)
        roots = np.unique(field.weld[field.tri[raw]])
        rings = ring_distances(field.weld[field.tri], roots)
        self.assertTrue((radius[roots] == 4.).all())
        self.assertTrue((radius[rings >= 5] == 0.).all())
        failures = row['boundary_witnesses']
        for name, count, minimum in [('compressed', 27, 19), ('stretched', 49, 26)]:
            welds = field.weld[np.array(failures[name])]
            self.assertEqual(len(welds), count)
            self.assertEqual(rings[welds].min(), minimum)
            self.assertTrue((radius[welds] == 0.).all())


if __name__ == '__main__':
    unittest.main()
