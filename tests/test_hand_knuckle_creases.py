import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from hand_mcp_web import run_folder
from hand_knuckle_creases import SOURCE_RUN, active_weight, export_corrective, inputs, make_target, package_comparison, verify_carryover
from hand_lab_validate import LabClip, self_crossings
from hand_pad_seating import repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics


class ActivationTests(unittest.TestCase):
    def test_activation_is_bounded_and_follows_closure(self):
        closing = [active_weight(t) for t in np.linspace(0., 3., 61)]
        opening = [active_weight(t) for t in np.linspace(3., 6., 61)]
        self.assertEqual(closing[0], 0.)
        self.assertEqual(closing[-1], 1.)
        self.assertTrue(any(0 < x < 1 for x in closing))
        self.assertTrue(np.all(np.diff(closing) >= 0.))
        np.testing.assert_allclose(closing, opening[::-1], rtol=0., atol=1e-12)


@unittest.skipUnless(run_folder(SOURCE_RUN).exists(), 'deform-pad-seating-01 hand fixture is not installed')
class KnuckleCreaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder, rows = inputs()
        cls.closed = source_clip(folder, rows['full-native'])
        cls.cycle = source_clip(folder, rows['cycle-native'])
        cls.diagnostic = PalmDiagnostics(repaired_state()[0])
        cls.position, cls.normal, cls.delta, cls.frozen, _ = make_target(
            cls.closed, cls.cycle.posed(0.), cls.diagnostic, 'defined')

    def test_closed_surface_preserves_pad_and_palm_geometry(self):
        before = self.closed.posed(3.)
        after = before + self.delta
        self.assertGreater(np.linalg.norm(self.delta, axis=1).max(), .0002)
        np.testing.assert_array_equal(self.position[self.frozen], 0.)
        np.testing.assert_array_equal(self.normal[self.frozen], 0.)
        self.assertEqual(self.diagnostic.contact(before), self.diagnostic.contact(after))
        crossings = self_crossings(after, self.diagnostic.faces, self.diagnostic.weld)
        self.assertEqual((crossings['proper'], crossings['margin']), (0, 0))

    def test_extra_target_preserves_source_payload_and_open_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cycle.glb'
            export_corrective(self.cycle, self.position, self.normal, True, path)
            candidate = LabClip(path)
            verify_carryover(self.cycle, candidate)
            for time in (0., 1.5, 4.5, 6.):
                np.testing.assert_array_equal(candidate.posed(time), self.cycle.posed(time))
            actual = candidate.posed(3.) - self.cycle.posed(3.)
            np.testing.assert_allclose(actual, self.delta, rtol=0., atol=1e-7)

    def test_changed_builder_does_not_publish_manifest(self):
        source, rows = inputs()
        with tempfile.TemporaryDirectory() as tmp:
            result = Path(tmp)/'comparison'
            builder = Path(tmp)/'builder.py'
            builder.write_text('before')

            def changing_builder(*args):
                builder.write_text('after')
                return make_target(*args)

            with (patch('hand_knuckle_creases.run_folder', return_value=result),
                  patch('hand_knuckle_creases.inspect.getfile', return_value=str(builder))):
                with self.assertRaisesRegex(ValueError, 'Comparison input changed during build'):
                    package_comparison('deform-test', [('full', 'full-native', 'defined', 'Closed')], {},
                                       lambda: (source, rows), changing_builder)

            self.assertTrue((result/'full-native.glb').is_file())
            self.assertFalse((result/'manifest.json').exists())


if __name__ == '__main__':
    unittest.main()
