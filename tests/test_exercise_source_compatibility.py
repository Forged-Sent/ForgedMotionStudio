from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import exercise_source_compatibility as compatibility
import exercise_factory_batch as factory
import motion_clips


class ExerciseSourceCompatibilityTests(unittest.TestCase):
    def test_checked_packs_distinguish_exact_action_from_compatible_motion(self):
        reference = 'reference-library/exercises/plank/plank.md'
        support = ('forearm.L', 'forearm.R', 'toe.L', 'toe.R')
        for action, matches in (('Plank', 0), ('pushup', 0), ('Pushup', 1)):
            with self.subTest(action=action):
                report = compatibility.diagnose('plank', action, reference, support)
                self.assertEqual(report['exact_matches'], matches)
                self.assertEqual(report['status'], 'BLOCKED')
                self.assertEqual(report['target_rig']['joints'], 163)
                self.assertFalse(report['movement_approved'])
                self.assertFalse(report['public_ready'])
                base, addon = report['source_checks']
                self.assertEqual((base['actions_checked'], addon['actions_checked']), (87, 75))
                self.assertIsNone(base['match'])
                if matches:
                    self.assertEqual(addon['match']['index'], 50)
                    self.assertEqual(addon['match']['structure']['fps'], 24)
                else:
                    self.assertIsNone(addon['match'])

    def test_integrity_failure_prevents_a_compatibility_report(self):
        stdout, stderr = StringIO(), StringIO()
        with (
            patch.object(motion_clips, 'NOTICE_SHA', '0' * 64),
            patch.object(compatibility, 'bind_body') as bind,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            self.assertEqual(factory.main(['screen-source', 'plank', 'Plank']), 1)
        self.assertEqual(stdout.getvalue(), '')
        self.assertIn('Source rights notice invalid', stderr.getvalue())
        bind.assert_not_called()
