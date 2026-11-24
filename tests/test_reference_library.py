"""Research metadata must not silently promote uninspected or mismatched evidence."""
import json
import contextlib
import io
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

LIBRARY = Path(__file__).resolve().parents[1] / 'reference-library'
BUILD = runpy.run_path(str(LIBRARY / 'tools' / 'build.py'))
VALIDATE = runpy.run_path(str(LIBRARY / 'tools' / 'validate.py'))['validate']


class ResearchEvidenceContracts(unittest.TestCase):
    def _build(self, root):
        main = BUILD['main']
        globals_ = main.__globals__
        previous = globals_['ROOT']
        try:
            globals_['ROOT'] = root
            with contextlib.redirect_stdout(io.StringIO()):
                main()
        finally:
            globals_['ROOT'] = previous

    def test_configured_build_preserves_every_existing_generated_byte(self):
        with tempfile.TemporaryDirectory(prefix='fms-reference-build-') as tmp:
            target = Path(tmp) / 'reference-library'
            shutil.copytree(LIBRARY, target)
            before = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()}
            self._build(target)
            after = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()}
            self.assertEqual(before.keys(), after.keys())
            self.assertEqual([], [str(p) for p in before if before[p] != after[p]])
            self._build(target)
            self.assertEqual(after, {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()})

    def test_rebuild_snapshot_does_not_redate_research(self):
        with tempfile.TemporaryDirectory(prefix='fms-reference-dates-') as tmp:
            target = Path(tmp) / 'reference-library'
            shutil.copytree(LIBRARY, target)
            path = target / 'build-config.json'
            config = json.loads(path.read_text(encoding='utf-8'))
            config['research_snapshot_date'] = '2026-11-24'
            path.write_text(json.dumps(config), encoding='utf-8')
            batch = target / 'batches' / (config['batches'][0]['id'] + '.json')
            rows = json.loads(batch.read_text(encoding='utf-8'))
            rows[0]['access_date'] = '2026-11-22'
            rows[0]['references'][0]['access_date'] = '2026-11-21'
            batch.write_text(json.dumps(rows), encoding='utf-8')
            self._build(target)
            variations = json.loads((target / 'data/exercise-variations.json').read_text(encoding='utf-8'))
            refs = json.loads((target / 'data/references.json').read_text(encoding='utf-8'))
            changed = next(v for v in variations if v['id'] == rows[0]['id'])
            self.assertEqual('2026-11-22', changed['access_date'])
            self.assertEqual('2026-11-21', next(r for r in refs if r['id'] == changed['reference_ids'][0])['access_date'])
            self.assertEqual('2026-11-23', variations[1]['access_date'])
            self.assertNotIn('2026-11-24', {r['access_date'] for r in refs})

    def test_invalid_batch_configuration_is_rejected_before_writes(self):
        with tempfile.TemporaryDirectory(prefix='fms-reference-config-') as tmp:
            target = Path(tmp)
            original = json.loads((LIBRARY / 'build-config.json').read_text(encoding='utf-8'))
            for mutate in (
                lambda c: c['batches'].append(dict(c['batches'][0])),
                lambda c: c['batches'][0].update(id='../unlisted'),
                lambda c: c['batches'][0].update(research_date='2026-02-30'),
            ):
                config = json.loads(json.dumps(original))
                mutate(config)
                (target / 'build-config.json').write_text(json.dumps(config), encoding='utf-8')
                with self.assertRaises(ValueError):
                    self._build(target)
                self.assertEqual(['build-config.json'], [p.name for p in target.iterdir()])

    def test_negative_wording_is_not_visual_inspection(self):
        check = BUILD['is_visually_inspected']
        self.assertFalse(check({'verification': 'not_visually_inspected'}))
        self.assertFalse(check({'verification': 'page_text'}))
        self.assertTrue(check({'verification': 'visually_inspected_sampled_frames', 'visual_inspected': True}))
        with self.assertRaises(ValueError):
            check({'verification': 'page_text', 'visual_inspected': True})
        with self.assertRaises(ValueError):
            check({'verification': 'visually_inspected', 'visual_inspected': 'false'})

    def _mutated_errors(self, filename, mutate):
        with tempfile.TemporaryDirectory(prefix='fms-reference-test-') as tmp:
            target = Path(tmp)
            shutil.copytree(LIBRARY / 'data', target / 'data')
            path = target / 'data' / filename
            records = json.loads(path.read_text(encoding='utf-8'))
            mutate(records)
            path.write_text(json.dumps(records), encoding='utf-8')
            return VALIDATE(target)

    def test_unresolved_equipment_alternative_is_rejected(self):
        errors = self._mutated_errors('exercise-variations.json', lambda rows: next(v for v in rows if v['id'] == 'dumbbell-goblet-head-support').update(reference_status='research_required'))
        self.assertTrue(any('unresolved variation' in e for e in errors), errors)

    def test_missing_alternative_member_is_rejected(self):
        errors = self._mutated_errors('equipment-alternative-groups.json', lambda rows: rows[0]['variation_ids'].append('nonexistent-squat'))
        self.assertTrue(any('unknown alternative member' in e for e in errors), errors)

    def test_mismatched_source_is_rejected(self):
        errors = self._mutated_errors('references.json', lambda rows: rows[0].update(source_url='https://example.com/incorrect-variation'))
        self.assertTrue(any('source' in e and 'mismatch' in e for e in errors), errors)

    def test_current_research_relationships(self):
        self.assertEqual([], VALIDATE())

    def test_future_completion_and_approval_require_an_evidence_contract(self):
        for field, value, message in (
            ('reference_status', 'complete', 'unjustified completion'),
            ('review_status', 'approved', 'unexpected approval'),
        ):
            errors = self._mutated_errors('exercise-variations.json', lambda rows: rows[0].update({field: value}))
            self.assertTrue(any(message in e for e in errors), errors)
        for value in (True, None, '', 0):
            errors = self._mutated_errors('references.json', lambda rows: rows[0].update(full_cycle_reviewed=value))
            self.assertTrue(any('full-cycle review' in e for e in errors), errors)
        errors = self._mutated_errors('coverage.json', lambda record: record.update(complete_variations=1))
        self.assertTrue(any('unjustified complete coverage' in e for e in errors), errors)

    def test_generated_local_path_must_match_manifest(self):
        errors = self._mutated_errors('references.json', lambda rows: next(r for r in rows if r.get('local_path')).update(local_path='C:/outside/nonexistent.jpg', local_sha256='0' * 64))
        self.assertTrue(any('local manifest mismatch for local_path' in e for e in errors), errors)
        self.assertTrue(any('local manifest mismatch for local_sha256' in e for e in errors), errors)


if __name__ == '__main__':
    unittest.main()
