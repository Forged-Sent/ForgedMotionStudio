"""Check one exact saved row, including revoked and interrupted private playback."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_batch import BatchFixture
import consumer_batch as batch
import consumer_cache as cache
import consumer_decode as decode
import consumer_library as library
import consumer_session as session
import consumer_source as source
from fns_crosswalk import BODYWEIGHT, DUMBBELLS
from squat_portable import digest, encoded, json_record


class SessionFixture(BatchFixture):
    def setUp(self):
        super().setUp()
        lookup = library.project.return_value
        # The same display name in another setup must not be enough.
        lookup['movements']['Goblet Squat'][DUMBBELLS] = ['Bodyweight Squat', 'none']
        library.LOOKUP_SHA256 = digest(encoded(lookup))
        self.text = 'Original <line> & </script> $archive'
        self.workouts = encoded([dict(day=i, exercises=[['Goblet Squat', self.text]]) for i in (1, 2, 3)])
        self.enterContext(patch.object(library, 'WORKOUTS_SHA256', digest(self.workouts)))
        self.folder = self.work / 'cache'
        self.pin = cache.install(self.out, batch.export(self.args)['batch_sha256'], self.folder)['cache_sha256']
        self.current = (self.folder, self.pin)
        self.reader = cache.OfflineCache(*self.current)
        self.row = dict(schema=cache.ROW, program='Forged', day=1, position=0, fourthDay=False,
                        movementId='Goblet Squat', equipment=BODYWEIGHT, movements_sha256=library.MOVEMENTS_SHA256,
                        workouts_sha256=library.WORKOUTS_SHA256)
        self.raw = session.begin(self.reader, self.row, self.ids[0], self.workouts)
        self.sha = digest(self.raw)


class SessionTests(SessionFixture):
    def test_roundtrip_keeps_only_one_original_plan_line_one_camera_and_no_model(self):
        saved, media, reason = session.resume(self.raw, self.sha, self.current)
        self.assertIsNone(reason)
        self.assertEqual(saved['row'], self.row)
        self.assertEqual(saved['prescription'], self.text)
        self.assertNotIn('approval', saved)
        self.assertFalse(saved['public_ready'])
        plan, data = media
        self.assertEqual(plan['workout'], self.reader.resolve(self.row, self.ids[0])['selection'])
        self.assertEqual(plan['workout']['slot'], 1)
        self.assertNotIn('model', [m['role'] for m in plan['members']])
        self.assertEqual(len(plan['members']), 9)
        self.assertEqual(digest(data), plan['film']['bundle']['sha256'])
        html = session.page(saved, media, reason)
        self.assertIn(b'Original &lt;line&gt; &amp; &lt;/script&gt; $archive', html)
        self.assertEqual(html.count(b'<script'), 2)
        self.assertNotIn(b'unsafe-inline', html)
        self.assertNotIn(b'localhost', html)
        self.assertNotIn(str(self.work).encode(), html)
        self.assertIn(self.ids[0].encode(), html)
        for other in self.ids[1:]:
            self.assertNotIn(other.encode(), html)
        self.assertEqual(html, session.page(*session.resume(self.raw, self.sha, self.current)))

    def test_missing_or_replaced_pin_returns_workout_only_without_reading_any_cache(self):
        with patch.object(cache, 'OfflineCache', side_effect=AssertionError('unexpected old file access')):
            for current, expected in [(None, 'WITHDRAWN'), ((self.folder, 'f'*64), 'CHANGED_CACHE')]:
                saved, media, reason = session.resume(self.raw, self.sha, current)
                self.assertEqual((media, reason), (None, expected))
                self.assertEqual(saved['row'], self.row)
                page = session.page(saved, media, reason)
                self.assertIn(b'Original &lt;line&gt;', page)
                self.assertIn(b'id="draft"', page)
                for token in [self.ids[0].encode(), self.pin.encode(), b'id="archive"', b'blob:video',
                              b'createObjectURL', b'preview.mp4', b'unsafe-inline', b'startSession(']:
                    self.assertNotIn(token, page)

    def test_removing_a_registration_after_save_vetoes_an_otherwise_identical_snapshot(self):
        for target in (source.STUDIES, decode.TIMELINES):
            with patch.dict(target, {}, clear=True):
                self.assertEqual(self.reader.resolve(self.row, self.ids[0])['decision'], 'TECHNICAL_PREVIEW')
                _, media, reason = session.resume(self.raw, self.sha, self.current)
                self.assertEqual((media, reason), (None, 'NOT_VERIFIED'))

    def test_interrupted_update_on_an_unselected_film_never_falls_back_to_old_bytes(self):
        path = self.folder / self.ids[-1] / 'poster.png'
        original = path.read_bytes()
        path.write_bytes(original[:-1])
        _, media, reason = session.resume(self.raw, self.sha, self.current)
        self.assertEqual((media, reason), (None, 'NOT_VERIFIED'))
        path.write_bytes(original)
        self.assertIsNotNone(session.resume(self.raw, self.sha, self.current)[1])

    def test_no_guessing_setup_or_optional_days_even_for_identical_exercise_text(self):
        for row in [dict(self.row, equipment=DUMBBELLS), dict(self.row, movementId='Bodyweight Squat'),
                    dict(self.row, day=2), dict(self.row, day=3, fourthDay=True), dict(self.row, position=True),
                    dict(self.row, program='Other'), dict(self.row, slot=1),
                    *[{k: v for k, v in self.row.items() if k != key} for key in self.row]]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                session.begin(self.reader, row, self.ids[0], self.workouts)
        for fid in [None, self.ids[0][:12], '0'*64]:
            with self.assertRaises(ValueError):
                session.begin(self.reader, self.row, fid, self.workouts)
        with self.assertRaises(ValueError):
            session.begin(self.reader, self.row, self.ids[0], self.workouts + b' ')
        optional = session.begin(self.reader, dict(self.row, day=2, fourthDay=True), self.ids[0], self.workouts)
        self.assertIsNotNone(session.resume(optional, digest(optional), self.current)[1])
        with self.assertRaises(ValueError):
            session.resume(optional, self.sha, self.current)

    def test_wrong_session_digest_or_forged_flags_do_not_even_supply_fallback_text(self):
        saved = json_record(self.raw)
        for change in [dict(schema='fms-consumer-session/2'), dict(public_ready=True), dict(development_only=1),
                       dict(displayName=7), dict(url='remote'), dict(movement_approved=True), dict(film_id=''),
                       dict(row=dict(self.row, position=0.0)), dict(row=dict(self.row, fourthDay=0)),
                       dict(row=dict(self.row, setup=BODYWEIGHT))]:
            changed = encoded(dict(saved, **change))
            for pin in (self.sha, digest(changed)):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    session.resume(changed, pin, None)
        for raw in (self.raw + b' ', b'{"row":null,' + self.raw[1:], b' ' * (session.MAX_SESSION+1)):
            with self.assertRaises(ValueError):
                session.resume(raw, digest(raw), None)
        for change in (dict(film_id=self.ids[1]), dict(cache_sha256='b'*64), dict(prescription='changed')):
            with self.assertRaises(ValueError):
                session.resume(encoded(dict(saved, **change)), self.sha, self.current)

    def test_reissued_digest_cannot_override_the_current_mapping_or_the_media_limits(self):
        saved = json_record(self.raw)
        for change in [dict(displayName='Another label'), dict(weightMode='required'),
                       dict(row=dict(self.row, equipment=DUMBBELLS)), dict(film_id='b'*64),
                       dict(row=dict(self.row, workouts_sha256='a'*64))]:
            raw = encoded(dict(saved, **change))
            self.assertEqual(session.resume(raw, digest(raw), self.current)[1:], (None, 'NOT_VERIFIED'))
        with patch.object(library, 'MAX_PREVIEW_ZIP', 128):
            self.assertEqual(session.resume(self.raw, self.sha, self.current)[1:], (None, 'NOT_VERIFIED'))
        with patch.object(library, 'MAX_PLAYER', 128), self.assertRaises(ValueError):
            session.page(*session.resume(self.raw, self.sha, self.current))

    def test_interruption_no_overwrite_and_no_fallback_writes_inside_an_install(self):
        path = self.work / 'day.html'
        with patch.object(session.os, 'link', side_effect=OSError('interrupted')), self.assertRaises(OSError):
            session.publish(path, b'page', '.html', self.folder)
        self.assertFalse(path.exists())
        session.publish(path, b'page', '.html', self.folder)
        for target in [path, self.folder / 'old.html', self.folder / self.ids[0] / 'old.html',
                       self.work / 'page.js', self.root / 'outside.html']:
            for other in [None, self.folder, self.work / 'new-cache']:
                with self.subTest(target=target), self.assertRaises((OSError, ValueError)):
                    session.publish(target, b'replaced', '.html', other)
        self.assertEqual(path.read_bytes(), b'page')
        cache.OfflineCache(*self.current)

    def cli(self, *args, success=True):
        output = StringIO()
        with redirect_stdout(output), patch.object(sys, 'argv', ['consumer_session.py', *map(str, args)]):
            if success:
                session.main()
            else:
                with self.assertRaises(SystemExit) as error:
                    session.main()
                self.assertEqual(error.exception.code, 1)
        self.assertNotIn(str(self.work), output.getvalue())
        result = json_record(output.getvalue())
        self.assertEqual(result['integrity'], 'PASS' if success else 'NOT VERIFIED')
        self.assertFalse(result['public_ready'])
        return result

    def test_cli_rechecks_current_decision_and_refuses_stale_html_or_ambiguous_trust(self):
        path, row, text = [self.work / (s + '.json') for s in ('session', 'row', 'workout')]
        row.write_bytes(encoded(self.row))
        text.write_bytes(self.workouts)
        start = self.cli('begin', self.folder, '--cache-sha256', self.pin, '--row', row, '--workouts', text,
                         '--film-id', self.ids[0], '--out', path)
        self.assertEqual(start['session_sha256'], self.sha)
        base = ['resume', path, '--session-sha256', self.sha]
        grant = ['--current', *self.current]
        out, withdrawn = self.work / 'view.html', self.work / 'withdrawn.html'
        ready = self.cli(*base, *grant, '--write-page', out)
        self.assertEqual(ready, self.cli(*base, *grant, '--page', out))
        self.assertEqual(ready['page_sha256'], digest(out.read_bytes()))
        fallback = self.cli(*base, '--write-page', withdrawn, success=False)
        self.assertEqual((fallback['decision'], fallback['reason']), ('TEXT_ONLY', 'WITHDRAWN'))
        self.assertNotIn('film', fallback)
        self.assertEqual(fallback, self.cli(*base, '--page', withdrawn, success=False))
        for args in [['--page', out], [*grant, '--page', withdrawn], [*grant, *grant],
                     ['--session-sha256', self.sha], [*grant, '--write-page', out]]:
            self.assertIn('error', self.cli(*base, *args, success=False))
        out.write_bytes(out.read_bytes() + b' ')
        self.assertIn('error', self.cli(*base, *grant, '--page', out, success=False))


if __name__ == '__main__':
    unittest.main()
