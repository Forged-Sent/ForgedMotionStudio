"""Day context is text. It cannot widen an existing single-film grant."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_batch import BatchFixture
import consumer_batch as batch
import consumer_cache as cache
import consumer_day as day
import consumer_decode as decode
import consumer_host as host
import consumer_library as library
import consumer_session as session
from fns_crosswalk import BODYWEIGHT, DUMBBELLS
from squat_portable import digest, encoded, json_record


class DayTests(BatchFixture):
    def setUp(self):
        super().setUp()
        lookup = library.project.return_value
        # Duplicate visible names, repeated IDs and a diagnostic candidate.
        lookup['movements']['Goblet Squat'][DUMBBELLS] = ['Bodyweight Squat', 'none']
        lookup['movements']['Other'] = {BODYWEIGHT: ['Bodyweight Squat', 'optional']}
        lookup['movements']['Push-Up'] = {BODYWEIGHT: ['Push-Up', 'none']}
        exercises = [['Other', '<script> $day & "note"'], ['Goblet Squat', 'Second'],
                     ['Goblet Squat', 'Third'], ['Push-Up', 'Fourth']]
        self.plan = encoded([dict(day=1, week=1, minutes=20, sessionType='Core', exercises=exercises,
                                  warmup=[['Other', 'never ship me']])])
        lookup['days'][0]['exercises'] = [entry[0] for entry in exercises]
        library.LOOKUP_SHA256 = digest(encoded(lookup))
        self.enterContext(patch.object(library, 'WORKOUTS_SHA256', digest(self.plan)))
        root = self.work / 'cache'
        pin = cache.install(self.out, batch.export(self.args)['batch_sha256'], root)['cache_sha256']
        self.cache = root, pin
        self.row = dict(schema=cache.ROW, program='Forged', day=1, position=1, fourthDay=False,
                        movementId='Goblet Squat', equipment=BODYWEIGHT, movements_sha256=library.MOVEMENTS_SHA256,
                        workouts_sha256=library.WORKOUTS_SHA256)
        self.path = self.work / 'day'
        self.result = host.prepare(*self.cache, self.row, self.ids[0], self.plan, self.path, include_day=True)
        self.key = self.result['host_sha256']
        self.service = host.Host(self.path, self.key)

    def page(self, service=None):
        service = service or self.service
        return session.page(*service.resume(self.cache[0]), host='visit', day=service.day)

    def test_day_has_exactly_one_launch_in_the_selected_position_even_for_duplicate_keys(self):
        data = (self.path / 'host.json').read_bytes()
        self.assertEqual(digest(data), self.key)
        self.assertEqual(self.result['schema'], day.SCHEMA)
        self.assertEqual(self.result['day_sha256'], digest(encoded(self.service.day)))
        self.assertEqual(self.result['exercises'], 4)
        self.assertFalse(self.result['public_ready'])
        self.assertEqual(self.result['selection']['slot'], 2)
        html = self.page()
        rows = html.split(b'<li>')[1:]
        self.assertEqual(len(rows), 4)
        self.assertEqual([b'id="showFilm"' in r for r in rows], [False, True, False, False])
        self.assertIn(b'&lt;script&gt; $day &amp; &quot;note&quot;', rows[0])
        self.assertIn(b'startWorkoutDay(', html)
        self.assertIn(b'id="viewer"', html)
        self.assertEqual(html.count(b'<script'), 1)
        self.assertNotIn(b'unsafe-inline', html)
        for token in ('never ship me', 'model.glb', 'id="archive"', self.ids[1], self.ids[2], str(self.work)):
            self.assertNotIn(token.encode(), html + data)
        with self.assertRaises(ValueError):
            session.page(*self.service.resume(self.cache[0]), day=self.service.day)

    def test_text_only_day_keeps_all_exercises_and_independent_notes_without_player_or_payload(self):
        with patch.dict(decode.TIMELINES, {}, clear=True):
            missing = self.page()
        self.service.withdraw()
        with patch.object(cache, 'OfflineCache', side_effect=AssertionError('stale media read')):
            cold = self.page(host.Host(self.path, self.key))
        for html in (missing, cold):
            self.assertEqual(html.count(b'<textarea'), 4)
            for i in range(4):
                self.assertIn(f'id="set-{i}"'.encode(), html)
            for token in (b'id="showFilm"', b'<video', b'<dialog', b'connect-src', b'createObjectURL',
                          self.ids[0].encode(), b'preview.mp4', b'startHostedSession'):
                self.assertNotIn(token, html)
        self.assertIn(b'could not be verified', missing)
        self.assertIn(b'was withdrawn', cold)

    def test_wrong_day_position_or_equipment_cannot_publish_a_host(self):
        fresh = self.work / 'other'
        for changes in (dict(position=True), dict(position=0), dict(movementId='Bodyweight Squat'),
                        dict(position=3, movementId='Push-Up'), dict(day=2), dict(equipment=DUMBBELLS)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                host.prepare(*self.cache, dict(self.row, **changes), self.ids[0], self.plan, fresh, include_day=True)
        with self.assertRaises(ValueError):
            host.prepare(*self.cache, self.row, self.ids[0], self.plan + b' ', fresh, include_day=True)
        self.assertFalse(fresh.exists())

    def test_externally_pinned_text_and_current_lookup_are_both_required(self):
        record = self.path / 'host.json'
        initial = json_record(record.read_bytes())
        for change in ('name', 'weight', 'order', 'short', 'long', 'prescription'):
            data = deepcopy(initial)
            items = data['day']['exercises']
            if change == 'name':
                items[0]['displayName'] = 'Changed'
            elif change == 'weight':
                items[0]['weightMode'] = 'required'
            elif change == 'order':
                items[0], items[3] = items[3], items[0]
            elif change == 'short':
                items.pop()
            elif change == 'long':
                items.append(items[0])
            else:
                items[0]['prescription'] += '!'
            record.write_bytes(encoded(data))
            with self.assertRaises(ValueError):
                host.Host(self.path, self.key)
            self.assertIsNone(self.service.resume(self.cache[0])[1])
            if change != 'prescription':
                repinned = host.Host(self.path, digest(encoded(data)))
                self.assertEqual(repinned.resume(self.cache[0])[1:], (None, 'NOT_VERIFIED'))

    def test_closed_record_rejects_wrong_schema_overrides_new_urls_and_mismatched_selected_text(self):
        record = self.path / 'host.json'
        base = json_record(record.read_bytes())
        for update in (dict(schema=host.SCHEMA), dict(schema='unknown'), dict(public_ready=True),
                       dict(day=dict(self.service.day, minutes=False)), dict(day=dict(self.service.day, url='/')),
                       dict(day=None), dict(day=dict(self.service.day, sessionType='Rest')),
                       dict(day=dict(self.service.day, exercises=[]))):
            data = encoded(dict(base, **update))
            record.write_bytes(data)
            with self.assertRaises(ValueError):
                host.Host(self.path, digest(data))
        for update in (dict(prescription='Third'), dict(film_id=self.ids[1]), dict(movementId='Other'),
                       dict(displayName=' '), dict(weightMode='optional'), dict(prescription='x'*day.MAX_DAY)):
            data = deepcopy(base)
            data['day']['exercises'][1].update(update)
            record.write_bytes(encoded(data))
            with self.assertRaises(ValueError):
                host.Host(self.path, digest(encoded(data)))


if __name__ == '__main__':
    unittest.main()
