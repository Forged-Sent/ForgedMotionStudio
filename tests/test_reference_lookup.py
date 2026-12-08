"""Exact lookup must retain research limits and reject untrusted cache evidence."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LIBRARY = Path(__file__).resolve().parents[1] / 'reference-library'
LOOKUP = runpy.run_path(str(LIBRARY / 'tools/lookup.py'))


class ReferenceLookupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='fms-lookup-')
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.root = self.repo / 'reference-library'
        (self.root / 'data').mkdir(parents=True)
        self.original = 'work/reference-media/assets/sample.jpg'
        self.preview = 'work/reference-media/previews/sample.png'
        self.original_hash = self.asset(self.original, b'original reference bytes')
        self.preview_hash = self.asset(self.preview, b'distinct preview bytes')
        self.ref = {
            'id': 'ref.one', 'owner_type': 'variation', 'owner_id': 'squat-one',
            'source_id': 'source.one', 'source_url': 'https://example.org/source',
            'media_url': 'https://example.org/image.jpg', 'organization': 'Publisher',
            'description': 'View is disputed; hidden thumb unresolved.',
            'view': 'front_oblique', 'phase': 'standing', 'verification': 'linked_uninspected',
            'visual_inspected': False, 'full_cycle_reviewed': False,
            'rights': 'External rights retained.', 'access_date': '2026-11-23',
            'local_media_status': 'cached', 'local_path': self.original,
            'preview_path': self.preview, 'local_sha256': self.original_hash,
            'observed_samples': [],
        }
        other = {**self.ref, 'id': 'ref.other', 'owner_id': 'squat-two'}
        grip_ref = {**self.ref, 'id': 'ref.grip', 'owner_type': 'grip', 'owner_id': 'head'}
        self.variation = {
            'id': 'squat-one', 'name': 'First squat', 'aliases': ['Shared name', 'Goblet example'],
            'family': 'squat', 'equipment': ['dumbbell'], 'grip_id': 'head',
            'equipment_configuration_ids': ['config.one'], 'reference_ids': ['ref.one'],
            'source_urls': ['https://example.org/source'], 'movement': {'basis': 'Unknown angles'},
            'movement_phases': [{'id': 'setup', 'description': 'Standing', 'basis': 'Text only'}],
            'missing_evidence': ['Hidden thumb', 'Human review'],
            'source_conflicts': ['Disputed hand contact'], 'conflict_review': 'Incomplete',
            'review_status': 'unreviewed', 'approval': 'unreviewed', 'reference_status': 'partial',
        }
        self.grip = {
            'id': 'head', 'name': 'Head support', 'reference_ids': ['ref.grip'],
            'supporting_variation_reference_ids': ['ref.one', 'ref.other'],
            'variation_ids': ['squat-one', 'squat-two'], 'missing_evidence': ['Hidden thumb'],
            'palm': 'Uncertain', 'source_urls': [], 'review_status': 'unreviewed',
        }
        self.rows = {
            'exercise-variations': [self.variation, {**self.variation, 'id': 'squat-two',
                                                  'name': 'Second squat', 'reference_ids': ['ref.other']}],
            'equipment': [{'id': 'dumbbell', 'name': 'Dumbbell', 'dimensions': None}],
            'equipment-configurations': [{'id': 'config.one', 'variation_id': 'squat-one',
                                          'equipment_id': 'dumbbell', 'adjustment_values': None}],
            'grip-archetypes': [self.grip], 'references': [self.ref, other, grip_ref],
            'sources': [{'id': 'source.one', 'url': 'https://example.org/source', 'rights': 'Retained'}],
            'local-media': [self.manifest(r) for r in (self.ref, other, grip_ref)],
        }
        self.write()

    def asset(self, name, content):
        target = self.repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return hashlib.sha256(content).hexdigest()

    def manifest(self, ref):
        return {**{key: ref[key] for key in ('owner_id', 'source_url', 'media_url', 'local_path', 'preview_path')},
                'reference_id': ref['id'], 'sha256': self.original_hash,
                'preview_sha256': self.preview_hash, 'status': 'cached',
                'preview_basis': 'Automatic indices; not semantic phases.'}

    def write(self):
        for name, rows in self.rows.items():
            (self.root / 'data' / (name + '.json')).write_text(json.dumps(rows), encoding='utf-8')

    def packet(self):
        return LOOKUP['packet_for']('squat-one', self.root)

    def test_exact_scope_and_known_relationships(self):
        packet = self.packet()
        self.assertEqual('squat-one', packet['variation']['id'])
        self.assertEqual(['dumbbell'], [e['id'] for e in packet['equipment']])
        self.assertEqual('head', packet['grip']['id'])
        self.assertEqual(['ref.one', 'ref.grip'], [r['id'] for r in packet['references']])
        self.assertNotIn('ref.other', [r['id'] for r in packet['references']])
        self.assertIsNone(packet['configurations'][0]['adjustment_values'])

    def test_original_and_preview_hashes_independently_verified(self):
        cache = self.packet()['references'][0]['cache']
        for kind, expected in [('original', self.original_hash), ('preview', self.preview_hash)]:
            self.assertEqual('available', cache[kind]['status'])
            self.assertEqual(expected, cache[kind]['sha256'])
            self.assertEqual(expected, cache[kind]['expected_sha256'])

    def test_missing_original_keeps_preview_and_source_fallback(self):
        (self.repo / self.original).unlink()
        packet = self.packet()
        self.assertEqual('missing', packet['references'][0]['cache']['original']['status'])
        self.assertEqual('available', packet['references'][0]['cache']['preview']['status'])
        markdown = LOOKUP['render_markdown'](packet, self.root)
        self.assertIn('unavailable locally (missing', markdown)
        self.assertIn('https://example.org/source', markdown)
        self.assertIn('https://example.org/image.jpg', markdown)

    def test_missing_preview_is_not_available(self):
        (self.repo / self.preview).unlink()
        self.assertEqual('missing', self.packet()['references'][0]['cache']['preview']['status'])

    def test_corruption_checked_for_both_files(self):
        for path in (self.original, self.preview):
            (self.repo / path).write_bytes(b'corruption')
        cache = self.packet()['references'][0]['cache']
        self.assertEqual(['hash_mismatch', 'hash_mismatch'], [c['status'] for c in cache.values()])
        self.assertNotEqual(cache['preview']['sha256'], cache['preview']['expected_sha256'])

    def test_absent_preview_hash_is_unrecorded_even_if_file_exists(self):
        for row in self.rows['local-media']:
            row.pop('preview_sha256')
        self.write()
        cache = self.packet()['references'][0]['cache']['preview']
        self.assertEqual('unrecorded', cache['status'])
        self.assertEqual(self.preview_hash, cache['sha256'])

    def test_inspection_disputes_and_human_status_not_promoted(self):
        packet = self.packet()
        self.assertFalse(packet['references'][0]['visual_inspected'])
        self.assertFalse(packet['references'][0]['full_cycle_reviewed'])
        self.assertEqual('unreviewed', packet['statuses']['approval'])
        self.assertEqual(['Disputed hand contact'], packet['limits']['source_conflicts'])
        self.assertIn('Hidden thumb', packet['limits']['missing_evidence'])
        self.assertIn('visual_inspected=False', LOOKUP['render_markdown'](packet, self.root))

    def test_markdown_groups_duplicates_without_erasing_different_limits(self):
        grip_ref = self.rows['references'][2]
        grip_ref.update(visual_inspected=True, verification='visually_inspected',
                        limitations='Only one frame inspected; no thumb-contact conclusion.')
        self.write()
        text = LOOKUP['render_markdown'](self.packet(), self.root)
        self.assertEqual(1, text.count('[Source](https://example.org/source)'))
        self.assertEqual(1, text.count(self.original_hash))
        self.assertIn('ref.one=variation/squat-one', text)
        self.assertIn('ref.grip=grip/head', text)
        self.assertIn('[ref.one] Inspection:', text)
        self.assertIn('[ref.grip] Inspection:', text)
        self.assertIn('visual_inspected=False', text)
        self.assertIn('visual_inspected=True', text)
        self.assertIn('Only one frame inspected; no thumb-contact conclusion.', text)
        self.assertIn('not counted as independent corroboration', text)

    def test_alias_ambiguity_returns_summaries_not_selected_packet(self):
        result = LOOKUP['search']('name', ' SHARED   NAME ', self.root)
        self.assertEqual(2, result['count'])
        self.assertNotIn('references', result['matches'][0])
        self.assertNotIn('movement_phases', result['matches'][0])
        self.assertEqual(2, LOOKUP['search']('equipment', 'dumbbell', self.root)['count'])
        self.assertEqual(2, LOOKUP['search']('grip', 'head', self.root)['count'])

    def test_unknown_ids_and_empty_search_fail_without_catalog_dump(self):
        for function, args in [('packet_for', ('unknown', self.root)),
                               ('search', ('name', ' ', self.root)),
                               ('search', ('equipment', 'unknown', self.root))]:
            with self.subTest(function=function, args=args), self.assertRaises(ValueError):
                LOOKUP[function](*args)

    def test_owner_and_source_mismatches_fail_closed(self):
        self.ref['owner_id'] = 'squat-two'
        self.write()
        with self.assertRaisesRegex(ValueError, 'owner mismatch'):
            self.packet()
        self.ref['owner_id'] = 'squat-one'
        self.ref['source_url'] = 'https://example.org/wrong'
        self.write()
        with self.assertRaisesRegex(ValueError, 'source mismatch'):
            self.packet()

    def test_stale_manifest_does_not_override_reference_metadata(self):
        self.rows['local-media'][0]['sha256'] = '0' * 64
        self.write()
        self.assertEqual('metadata_mismatch', self.packet()['references'][0]['cache']['original']['status'])

    def test_paths_cannot_escape_cache(self):
        for path in ('../outside', '/etc/passwd', 'C:/outside.jpg', 'C:outside.jpg',
                     'work/reference-media/../../outside.jpg', 'work\\reference-media\\sample.jpg',
                     'work/reference-media/assets/file.jpg:stream'):
            with self.subTest(path=path):
                self.assertEqual('unsafe_path', LOOKUP['cache_file'](path, None, self.root)['status'])
        # Simulate canonical symlink/junction resolution without requiring Windows symlink privileges.
        original_resolve = Path.resolve
        def resolving(path, *args, **kwargs):
            if path == self.repo / self.original:
                return self.repo / 'outside.jpg'
            return original_resolve(path, *args, **kwargs)
        with patch.object(Path, 'resolve', resolving):
            self.assertEqual('unsafe_path', LOOKUP['cache_file'](self.original, self.original_hash, self.root)['status'])

    def test_current_real_source_resolves_exact_dumbbell_grip(self):
        packet = LOOKUP['packet_for']('dumbbell-goblet-head-support')
        ref = next(r for r in packet['references'] if r['id'] == 'ref.293b4d1e67ae')
        self.assertEqual('ACE', ref['organization'])
        self.assertEqual('dumbbell-goblet-head-support', ref['owner_id'])
        self.assertEqual('dumbbell-goblet-head-support', packet['grip']['id'])
        self.assertEqual('dumbbell', packet['equipment'][0]['id'])

    def test_shaft_grip_does_not_invent_variation_or_phases(self):
        packet = LOOKUP['grip_packet_for']('vertical-dumbbell-shaft')
        self.assertIsNone(packet['variation'])
        self.assertIsNone(packet['movement'])
        self.assertEqual([], packet['movement_phases'])
        self.assertIn('no catalogued exercise variation', packet['scope'])
        self.assertTrue(all(r['owner_id'] == 'vertical-dumbbell-shaft' for r in packet['references']))
        self.assertIn('staff anecdote', packet['statuses']['confidence'])

    def test_unloaded_air_squat_remains_an_exact_variation_in_markdown(self):
        rendered = LOOKUP['render_markdown'](LOOKUP['packet_for']('air-squat'))
        self.assertIn('exact catalogued variation', rendered)
        self.assertIn('no equipment or configuration for this variation', rendered)
        self.assertNotIn('grip-only lookup', rendered)

    def test_cli_json_search_and_required_selector(self):
        script = str(LIBRARY / 'tools/lookup.py')
        result = subprocess.run([sys.executable, script, '--name', 'goblet', '--format', 'json'],
                                capture_output=True, text=True, check=True)
        payload = json.loads(result.stdout)
        self.assertGreater(payload['count'], 1)
        self.assertNotIn('references', result.stdout)
        absent = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(2, absent.returncode)
        self.assertEqual('', absent.stdout)


if __name__ == '__main__':
    unittest.main()
