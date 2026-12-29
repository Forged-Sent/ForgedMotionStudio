from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import carry_preflight as carry
from exercise_variations import CARRY, local_sources


class CarryPreflightTests(unittest.TestCase):
    def test_exact_current_inputs_are_isolated_from_live_route(self):
        receipt = carry.preflight(carry.SCHEMA, 1.6)
        self.assertEqual(receipt['status_scope'], 'input_integrity')
        self.assertEqual(receipt['status'], 'PASS')
        self.assertEqual(receipt['engineering'], 'BLOCKED')
        self.assertEqual(receipt['human_review'], 'PENDING')
        self.assertFalse(receipt['public_ready'])
        self.assertEqual(len(receipt['inputs']), 103)
        self.assertEqual(receipt['inputs_sha256'], carry.digest(carry.encoded(receipt['inputs'])))
        current = next(row for row in receipt['inputs'] if row['path'] == carry.VERIFIER)
        historical = next(row for row in receipt['parent_tools'] if row['path'] == carry.VERIFIER)
        self.assertEqual(current, carry.fingerprint(carry.ROOT/carry.VERIFIER))
        self.assertNotEqual(current, historical)
        self.assertEqual(local_sources(CARRY)['checks'][0]['state'], 'unavailable')

    def test_wrong_version_and_clock_do_not_read_inputs(self):
        with patch.object(carry, 'checked_inputs') as inputs:
            for version, seconds in (('fms-carry-stride/4', 1.6), (carry.SCHEMA, float('nan')), (carry.SCHEMA, 3)):
                with self.subTest(version=version, seconds=seconds), self.assertRaises(ValueError):
                    carry.preflight(version, seconds)
            inputs.assert_not_called()

    def test_changed_inputs_cannot_derive_a_new_version(self):
        original = Path.read_bytes
        targets = (carry.ROOT/carry.VERIFIER, carry.PARENT/'motion.json', carry.PACKET,
                   carry.ROOT/'studio/carry_loaded_geometry.py')
        for target in targets:
            def changed(path):
                return original(path) + (b' ' if path == target else b'')

            with self.subTest(target=target.name), patch.object(Path, 'read_bytes', changed):
                with self.assertRaisesRegex(ValueError, 'fingerprint mismatch|registered version'):
                    carry.preflight(carry.SCHEMA, 2)
