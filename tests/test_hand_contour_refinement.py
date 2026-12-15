import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_contour_refinement import SOURCE_RUN, inputs, make_target
from hand_mcp_web import run_folder
from hand_knuckle_creases import export_corrective, verify_carryover
from hand_lab_validate import LabClip, self_crossings
from hand_pad_seating import repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics


@unittest.skipUnless(run_folder(SOURCE_RUN).exists(), 'deform-knuckle-crease-01 hand fixture is not installed')
class ContourRefinementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder, rows = inputs()
        cls.closed = source_clip(folder, rows['full-native'])
        cls.cycle = source_clip(folder, rows['cycle-native'])
        cls.diagnostic = PalmDiagnostics(repaired_state()[0])
        cls.position, cls.normal, cls.delta, cls.frozen, cls.patches = make_target(
            cls.closed, cls.cycle.posed(0.), cls.diagnostic, 'balanced')

    def test_profile_moves_crown_and_shoulders_in_opposite_directions(self):
        for row in self.patches:
            sections = row['sections_mm']
            self.assertGreater(sections['crown']['offsets']['median'], 0.)
            self.assertLess(sections['proximal_shoulder']['offsets']['median'], 0.)
            self.assertLess(sections['distal_shoulder']['offsets']['median'], 0.)
            self.assertLess(sections['fold']['offsets']['median'], 0.)

    def test_residual_preserves_contact_and_avoids_closed_crossings(self):
        before = self.closed.posed(3.)
        after = before + self.delta
        np.testing.assert_array_equal(self.position[self.frozen], 0.)
        np.testing.assert_array_equal(self.normal[self.frozen], 0.)
        self.assertEqual(self.diagnostic.contact(before), self.diagnostic.contact(after))
        crossings = self_crossings(after, self.diagnostic.faces, self.diagnostic.weld)
        self.assertEqual((crossings['proper'], crossings['margin']), (0, 0))

    def test_export_keeps_first_pass_and_open_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cycle.glb'
            export_corrective(self.cycle, self.position, self.normal, True, path)
            candidate = LabClip(path)
            verify_carryover(self.cycle, candidate)
            for t in (0., 1.5, 4.5, 6.):
                np.testing.assert_array_equal(self.cycle.posed(t), candidate.posed(t))
            change = candidate.posed(3.) - self.cycle.posed(3.)
            np.testing.assert_allclose(change, self.delta, rtol=0., atol=1e-7)


if __name__ == '__main__':
    unittest.main()
