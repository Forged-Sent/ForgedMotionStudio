"""The low-arm control passes its own gates but lacks the new arm sequence."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from squat_contact import OUT as CONTACT
from squat_counterbalance import generate
from squat_counterbalance_measure import measure
from squat_timing import MODEL


@unittest.skipUnless(CONTACT.exists(), 'MPFB low-arm contact export is not installed')
class CounterbalanceTests(unittest.TestCase):
    def test_control_alone_cannot_pass_the_exported_arm_gate(self):
        report = measure(CONTACT / MODEL)
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['max_supporting_joint_delta_m'], 0)
        for side in ('L', 'R'):
            for cue in ('shallow_trails', 'lowered_reaches', 'forearm_lowers_again'):
                self.assertFalse(report['checks'][side + '_' + cue])

    def test_backswing_preserves_every_supporting_pose_channel(self):
        source = (CONTACT / 'squat-contact.json').read_bytes()
        parent = json.loads(source)
        candidate = generate(source)
        for a, b in zip(parent['frames'], candidate['frames'], strict=True):
            self.assertEqual(a.keys(), b.keys())
            for key in a.keys() - {'dirs'}:
                self.assertEqual(a[key], b[key], key)
            self.assertEqual(a['dirs'].keys(), b['dirs'].keys())
            for bone in a['dirs']:
                if not bone.startswith(('upper_arm.', 'forearm.', 'hand.')):
                    self.assertEqual(a['dirs'][bone], b['dirs'][bone], bone)
