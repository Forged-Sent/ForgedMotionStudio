import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from hand_capabilities_validate import POSITION_TOLERANCE_M
from hand_opposition_experiment import DEFAULT_ANGLES
from hand_opposition_validate import OppositionChecks, compare_reference, verify_tracks
from hand_thumb_export import export_pair, rewrite_tracks, save_new
from hand_thumb_opposition import SOURCE_RUN, ThumbRig, source, thumb_amount
from hand_thumb_web import append_web_repair
from hand_lab_validate import LabClip
from hand_mcp_web import run_folder


class ThumbTimingTests(unittest.TestCase):
    def test_amount_stays_bounded_through_closure_and_release(self):
        times = np.linspace(0., 6., 5761)
        amount = np.array([thumb_amount(float(t)) for t in times])
        self.assertTrue(np.all((amount >= 0.) & (amount <= 1.)))
        self.assertEqual(amount[0], 0.)
        self.assertEqual(amount[2880], 1.)
        self.assertEqual(amount[-1], 0.)
        self.assertTrue(np.all(np.diff(amount[:2881]) >= -1e-13))
        np.testing.assert_allclose(amount, amount[::-1], atol=1e-13, rtol=0.)


@unittest.skipUnless((run_folder(SOURCE_RUN)/'manifest.json').is_file(), 'Pinned rounded-knuckle output required')
class ExistingThumbRigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder, rows, cls.clip = source()
        cls.rig = ThumbRig(cls.clip, rows['cycle-native'])
        cls.input = folder/rows['cycle-native']['glb']
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.control, cls.raw, cls.candidate, cls.correction = export_pair(
            cls.rig, cls.input, DEFAULT_ANGLES, cls.folder, True)

    def test_residual_repairs_the_real_wrist_leak(self):
        checks = OppositionChecks(self.rig, self.correction['wrist_vertices'])
        before = self.control.posed(3.)
        raw = checks.geometry(before, self.raw.posed(3.), True)
        fixed = checks.geometry(before, self.candidate.posed(3.), True)
        self.assertFalse(raw['passed'])
        self.assertGreater(raw['outside_m'], POSITION_TOLERANCE_M)
        self.assertEqual((raw['crossings']['proper'], raw['crossings']['margin']), (0, 0))
        self.assertTrue(fixed['passed'])
        self.assertTrue(fixed['pads_exact'])
        self.assertLess(fixed['outside_m'], POSITION_TOLERANCE_M)
        self.assertTrue(compare_reference(self.raw, self.rig, DEFAULT_ANGLES, True)['passed'])

    def test_residual_adds_no_movement_outside_its_weld_groups(self):
        frozen = np.ones(len(self.rig.rest), dtype=bool)
        frozen[self.correction['wrist_vertices']] = False
        np.testing.assert_array_equal(self.raw.posed(3.)[frozen], self.candidate.posed(3.)[frozen])
        proof = verify_tracks(self.control, self.raw, self.candidate, self.rig)
        self.assertTrue(proof['original_morph_coefficients_exact'])

    def test_skeletal_animation_changes_only_thumb_and_preserves_open(self):
        document, binary, _ = rewrite_tracks(self.clip, self.rig, DEFAULT_ANGLES, False)
        path = self.folder/'test-bare-closure.glb'
        save_new(path, document, binary)
        clip = LabClip(path)
        np.testing.assert_array_equal(clip.posed(0.), self.clip.posed(0.))
        np.testing.assert_array_equal(clip.posed(0.), clip.posed(6.))
        for joint in ('wrist.L', 'metacarpal1.L', 'finger2-1.L', 'finger2-2.L', 'finger2-3.L'):
            node = clip.clip.by_name[joint]
            self.assertEqual(self.clip.clip.local(node, 3.), clip.clip.local(node, 3.))
        thumb_travel = self.rig.in_hand_frame(clip.posed(3.)[self.rig.tip].mean(axis=0))[0]
        original = self.rig.in_hand_frame(self.clip.posed(3.)[self.rig.tip].mean(axis=0))[0]
        self.assertGreater(original - thumb_travel, 40.)

    def test_mixed_web_compression_repair_is_local_and_inactive_at_endpoints(self):
        folder = self.folder/'web'
        folder.mkdir()
        control, raw, wrist, correction = export_pair(self.rig, self.input, DEFAULT_ANGLES, folder, False)
        checks = OppositionChecks(self.rig, correction['wrist_vertices'])
        middle = 1.916666666666667
        failures = []
        for t in (1.833333333333333, middle, 2.066666666666667):
            measured = checks.geometry(control.posed(t), wrist.posed(t), True)
            self.assertFalse(measured['web']['passed'])
            self.assertEqual(measured['crossings']['proper'], 0)
            failures.append(dict(time=t, **measured))
        corrected, target = append_web_repair(wrist, checks, failures, folder/'web-corrected.glb')
        self.assertEqual(len(target['selected_vertices']), 4)
        self.assertTrue(checks.geometry(control.posed(middle), corrected.posed(middle), True)['passed'])
        for t in (0.,3.,6.):
            np.testing.assert_array_equal(wrist.posed(t), corrected.posed(t))
        self.assertTrue(verify_tracks(control, raw, corrected, self.rig)['nonthumb_tracks_exact'])
