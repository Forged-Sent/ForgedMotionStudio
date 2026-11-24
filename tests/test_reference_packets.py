"""Non-destructive packet boundaries and stale-evidence detection."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

LIBRARY = Path(__file__).resolve().parents[1] / 'reference-library'
sys.path.insert(0, str(LIBRARY / 'tools'))
spec = importlib.util.spec_from_file_location('prepare_goblet', LIBRARY / 'tools/prepare_goblet.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
sys.path.pop(0)


class ReferencePacketTests(unittest.TestCase):
    def test_missing_failed_and_stale_capture_are_rejected(self):
        prepare.require_current_capture({'status': 'PASS', 'glb_sha256': 'current'}, 'current')
        for report, glb in [({}, 'current'), ({'status': 'FAIL', 'glb_sha256': 'current'}, 'current'),
                            ({'status': 'PASS', 'glb_sha256': 'old'}, 'current'), ({'status': 'PASS'}, None)]:
            with self.assertRaisesRegex(ValueError, 'missing, failed or stale'):
                prepare.require_current_capture(report, glb)

    def test_exact_three_and_no_shaft_visuals(self):
        plan = json.loads((LIBRARY / 'packets/goblet-development.json').read_text())
        packets = [(prepare.packet_for if e['selector'] == 'variation' else prepare.grip_packet_for)(e['id']) for e in plan['packets']]
        prepare.validate_plan(plan, packets)
        shaft = next(p for p in packets if p['variation'] is None)
        self.assertEqual(shaft['grip']['id'], 'vertical-dumbbell-shaft')
        self.assertTrue(shaft['limits']['grip_missing_evidence'])
        bad = deepcopy(plan)
        bad['packets'][0]['comparisons'][0]['reference_id'] = shaft['references'][0]['id']
        with self.assertRaisesRegex(ValueError, 'another packet'):
            prepare.validate_plan(bad, packets)
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            prepare.validate_plan(plan, list(reversed(packets)))

    def test_output_cannot_replace_baselines(self):
        with self.assertRaises(ValueError):
            prepare.output_path(LIBRARY, LIBRARY.parent / 'outputs/equipment-library')
        self.assertTrue(prepare.output_path(LIBRARY).is_relative_to(LIBRARY.parent / 'work/reference-media/packets'))

    def test_stale_bytes_missing_becomes_available_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp); root = repo / 'reference-library'; root.mkdir()
            out = prepare.output_path(root); out.mkdir(parents=True)
            source = repo / 'source.png'; source.write_bytes(b'original')
            manifest = {'inputs': {'source.png': prepare.digest(source), 'missing.png': None}, 'outputs': {}, 'packets': []}
            path = out / 'manifest.json'
            path.write_text(json.dumps(manifest))
            self.assertEqual(prepare.check(root)['status'], 'PASS')
            source.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Stale packet'):
                prepare.check(root)
            source.write_bytes(b'original'); (repo / 'missing.png').write_bytes(b'new evidence')
            with self.assertRaisesRegex(ValueError, 'missing.png'):
                prepare.check(root)
            manifest['inputs'] = {'../escape': None}; path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'escapes'):
                prepare.check(root)

    def test_unverified_original_never_used_for_sheet(self):
        ref = {'cache': {'original': {'path': 'bad.jpg', 'status': 'hash_mismatch'}, 'preview': {'path': 'ok.png', 'status': 'missing'}}}
        self.assertIsNone(prepare.local_source(ref, LIBRARY.parent))
        ref['cache']['preview']['status'] = 'available'
        self.assertEqual(prepare.local_source(ref, LIBRARY.parent), LIBRARY.parent / 'ok.png')


if __name__ == '__main__':
    unittest.main()
