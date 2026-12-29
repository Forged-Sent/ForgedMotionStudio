from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from exercise_research import DATA, indexed, research_index
from exercise_research_sources import observation
from exercise_variations import SQUAT, catalog, request_for, validate_request
from serve import EXERCISE_RESEARCH, Studio


class ExerciseResearchTests(unittest.TestCase):
    def test_exact_evidence_and_no_new_capabilities(self):
        raw = (DATA / 'exercise-variations.json').read_bytes()
        source = {r['id']: r for r in json.loads(raw)}
        refs = {r['id']: r for r in json.loads((DATA / 'references.json').read_bytes())}
        before = catalog()
        research = research_index()
        self.assertEqual(research['variations_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(research['schema'], 'fms-exercise-research/1')
        rows = research['variations']
        self.assertEqual((len(rows), len(research['families']), len(research['equipment'])), (139, 91, 43))
        self.assertEqual([r['id'] for r in rows], list(source))
        self.assertEqual(sum(r['inspected_references'] > 0 for r in rows), 38)
        self.assertEqual(set(source) & {r['variation_id'] for r in before['variations']}, {SQUAT})
        request = request_for(SQUAT, dict(duration_s=4, arm_path='low-arm'))
        for row in rows:
            item = source[row['id']]
            inspected = sum(refs[rid]['visual_inspected'] for rid in item['reference_ids'])
            self.assertEqual(row, dict({k: item[k] for k in ('id', 'name', 'aliases', 'family', 'equipment',
                'reference_ids', 'reference_status', 'review_status', 'missing_evidence', 'source_conflicts')},
                inspected_references=inspected))
            with self.assertRaises(ValueError):
                validate_request(row)
            if row['id'] != SQUAT:
                with self.assertRaises(ValueError):
                    validate_request(dict(request, variation_id=row['id']))
        self.assertEqual(before, catalog())

    def test_duplicate_records_and_keys_are_refused(self):
        for raw in (b'[{"id":"a"},{"id":"a"}]', b'[{"id":"a","id":"b"}]', b'[{"id":"../a"}]'):
            with self.assertRaises(ValueError):
                indexed(raw)

    def test_historical_assessment_requires_its_exact_source_and_glb_pin(self):
        identity = {'profile': {'variation_id': 'push-up'}}
        target = 'a' * 64
        accepted = dict(schema='assessment', integrity='PASS', engineering='BLOCKED',
                        validated_export=False, public_ready=False,
                        human_review=dict(movement='pending', appearance='pending'),
                        request=dict(schema='recipe', source=identity, validated_export=False,
                                     public_ready=False),
                        gates={'mpfb_contact': True}, export={'outputs': {'glb': {'sha256': target}}})
        stale = deepcopy(accepted)
        stale['request']['source'] = {'profile': {'variation_id': 'jumping-jack'}}
        missing = dict(accepted, export={})
        malformed = dict(accepted, export={'outputs': {'glb': {'sha256': 'invalid'}}})
        intake = SimpleNamespace(ASSESSMENT='assessment', SCHEMA='recipe', folder=lambda *_: Path('.'))
        for record, expected in ((accepted, target), (stale, None), (missing, None), (malformed, None)):
            raw = json.dumps(record).encode()
            pin = hashlib.sha256(raw).hexdigest()
            with self.subTest(expected=expected, record=record), patch.dict(sys.modules, add_exercise=intake), \
                    patch('exercise_research_sources.STUDIES', {'push-up': ('history', pin)}), \
                    patch.object(Path, 'open', return_value=BytesIO(raw)):
                self.assertEqual(observation(identity), None if expected is None else
                                 dict(sha256=pin, target_glb_sha256=target, gates=record['gates']))

    def test_reject_stale_or_promoted_source_evidence(self):
        read = Path.read_bytes
        for file, changes in [
            ('exercise-variations', [dict(reference_status='complete'), dict(action='generate'),
                dict(review_status='approved'), dict(approval='approved'), dict(human_approved=True),
                dict(full_cycle_verified=True), dict(missing_evidence=[]), dict(family='push-up'),
                dict(reference_ids=['ref.543f04ef593d'])]),
            ('references', [dict(owner_type='grip'), dict(visual_inspected='true'), dict(full_cycle_reviewed=True),
                dict(source_url='unrelated'), dict(visual_inspected=True, media_url=None)]),
        ]:
            path = DATA / (file + '.json')
            original = json.loads(read(path))
            for change in changes:
                modified = deepcopy(original)
                modified[0].update(change)
                with self.subTest(file=file, change=change), patch.object(Path, 'read_bytes',
                        lambda p: json.dumps(modified).encode() if p == path else read(p)), self.assertRaises(ValueError):
                    research_index()

    def test_unavailable_index_does_not_disclose_paths_or_change_the_catalog(self):
        handler = Studio.__new__(Studio)
        handler.path = EXERCISE_RESEARCH
        handler.server = SimpleNamespace(review=None)
        before = catalog()
        with patch.object(handler, 'local_host', return_value=True), patch.object(handler, 'json_response') as reply, \
                patch('exercise_research.research_index', side_effect=OSError('private path')):
            handler.do_GET()
            reply.assert_called_once_with(422, {'error':'Could not verify the local research index.'})
            reply.reset_mock()
            handler.server.review = {}
            handler.do_GET()
            self.assertEqual(reply.call_args.args[0], 404)
        self.assertEqual(catalog(), before)
