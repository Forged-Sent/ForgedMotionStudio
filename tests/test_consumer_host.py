"""Cold-start and in-flight decisions, using only the synthetic cache fixture."""

from base64 import b64decode
from contextlib import redirect_stdout
from http.client import HTTPMessage
from io import BytesIO, StringIO
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_session import SessionFixture
import consumer_cache as cache
import consumer_decode as decode
import consumer_host as host
import consumer_session as session
from fns_crosswalk import DUMBBELLS
from squat_portable import digest, encoded, json_record


class HostTests(SessionFixture):
    def setUp(self):
        super().setUp()
        self.target = self.work / 'visit'
        self.inputs = (self.folder, self.pin, self.row, self.ids[0], self.workouts)
        self.initial = host.prepare(*self.inputs, self.target)
        self.key = self.initial['host_sha256']
        self.service = host.Host(self.target, self.key)

    def cold(self):
        return host.Host(self.target, self.key).status(self.folder)

    def test_record_has_no_paths_media_or_draft_and_two_separate_reviews_do_not_share_access(self):
        self.assertEqual(self.initial, self.cold())
        self.assertEqual(self.initial['session_sha256'], self.sha)
        self.assertEqual(self.initial['decision'], 'TECHNICAL_PREVIEW')
        self.assertEqual(self.initial['selection']['binding'], self.binding)
        self.assertEqual(self.initial['technique_review'], 'pending')
        self.assertFalse(any(v for k, v in self.initial['review'].items() if k.endswith('_approved')))
        record = (self.target / 'host.json').read_bytes()
        self.assertEqual(digest(record), self.key)
        self.assertEqual(json_record(record)['session'], json_record(self.raw))
        self.assertNotIn(str(self.work).encode(), record)
        self.assertNotIn(b'preview.mp4', record)
        other = self.work / 'second'
        key = host.prepare(*self.inputs, other)['host_sha256']
        self.assertNotEqual(key, self.key)
        with self.assertRaises(ValueError):
            host.Host(other, self.key)
        self.service.withdraw()
        self.assertEqual(self.cold()['decision'], 'TEXT_ONLY')
        self.assertNotIn('selection', self.cold())
        self.assertEqual(host.Host(other, key).status(self.folder)['decision'], 'TECHNICAL_PREVIEW')

    def test_withdrawal_is_terminal_even_after_cache_reinstallation_and_duplicate_requests(self):
        other = host.Host(self.target, self.key)
        with patch.object(cache, 'OfflineCache', side_effect=AssertionError('no cache access')):
            result = self.service.withdraw()
            self.assertEqual(result, other.withdraw())
            self.assertEqual(result['reason'], 'WITHDRAWN')
            self.assertEqual(other.resume(self.folder), (self.service.saved, None, 'WITHDRAWN'))
            self.assertEqual(self.cold()['reason'], 'WITHDRAWN')
        with self.assertRaises(ValueError):
            host.prepare(*self.inputs, self.target)
        cache.OfflineCache(self.folder, self.pin)
        self.assertEqual(self.cold()['reason'], 'WITHDRAWN')

    def test_missing_duplicate_wrong_marker_or_corrupt_host_cannot_issue_media(self):
        active = self.target / 'access'
        old = active.read_bytes()
        for value in (b'', old[:-1], old + b'!', bytes(x ^ 1 for x in old)):
            active.write_bytes(value)
            self.assertEqual(self.cold()['reason'], 'NOT_VERIFIED')
        active.unlink()
        self.assertEqual(self.cold()['reason'], 'NOT_VERIFIED')
        active.write_bytes(old)
        self.service.withdraw()
        extra = self.target / 'active'
        extra.write_bytes(old)
        self.assertEqual(self.cold()['reason'], 'NOT_VERIFIED')
        extra.unlink()
        other = self.target / 'host.json'
        data = json_record(other.read_bytes())
        for change in (dict(schema='bad'), dict(public_ready=True), dict(development_only=1),
                       dict(extra='grant'), dict(cache_sha256='0'*64), dict(session_sha256='f'*64),
                       dict(marker_sha256='not a digest'), dict(session=dict(data['session'], approved=True))):
            raw = encoded(dict(data, **change))
            other.write_bytes(raw)
            with self.subTest(change=change), self.assertRaises(ValueError):
                host.Host(self.target, digest(raw))
            self.assertEqual(self.service.resume(self.folder)[1:], (None, 'NOT_VERIFIED'))
        with self.assertRaises(ValueError):
            self.cold()

    def test_prepare_requires_original_row_and_separate_new_folder(self):
        for i, value in enumerate(['wrong', '0'*64, dict(self.row, equipment=DUMBBELLS), '0'*64, b'[]']):
            params = list(self.inputs)
            params[i] = Path(value) if i == 0 else value
            dest = self.work / 'refused'
            with self.subTest(i=i), self.assertRaises((ValueError, OSError)):
                host.prepare(*params, dest)
            self.assertFalse(dest.exists())
        for folder in (self.target, self.target / 'nested', self.folder / 'host', self.root / 'private'):
            with self.assertRaises(ValueError):
                host.prepare(*self.inputs, folder)
        with patch.object(host.Host, 'status', return_value={'decision':'TEXT_ONLY'}), self.assertRaises(ValueError):
            host.prepare(*self.inputs, self.work / 'unfinished')
        self.assertFalse((self.work / 'unfinished').exists())
        self.assertEqual(self.cold(), self.initial)

    def test_withdrawal_consumes_the_marker_renaming_files_cannot_revive_it(self):
        marker = self.target / 'access'
        old = marker.read_bytes()
        self.service.withdraw()
        self.assertEqual(marker.read_bytes(), b'withdrawn')
        for path in self.target.iterdir():
            self.assertNotIn(old, path.read_bytes())
        moved = marker.rename(self.target / 'active')
        self.assertEqual(self.cold()['reason'], 'NOT_VERIFIED')
        moved.rename(marker)
        self.assertEqual(self.cold()['reason'], 'WITHDRAWN')
        # A genuine active marker from a second installation is also insufficient.
        other = self.work / 'other'
        host.prepare(*self.inputs, other)
        marker.write_bytes((other / 'access').read_bytes())
        self.assertEqual(self.cold()['reason'], 'NOT_VERIFIED')

    def test_replacement_failure_does_not_claim_persistent_withdrawal(self):
        with patch.object(Path, 'replace', side_effect=OSError('busy')), self.assertRaises(OSError):
            self.service.withdraw()
        self.assertEqual(self.cold(), self.initial)
        self.service.withdraw()
        self.assertEqual(self.cold()['reason'], 'WITHDRAWN')

    def test_real_cache_checked_on_every_open_and_again_after_interruption(self):
        with patch.dict(decode.TIMELINES, {}, clear=True):
            self.assertEqual(self.service.resume(self.folder)[1:], (None, 'NOT_VERIFIED'))
        self.assertEqual(self.cold(), self.initial)
        (self.folder / self.ids[-1] / 'poster.png').write_bytes(b'bad')
        self.assertEqual(self.service.resume(self.folder)[1:], (None, 'NOT_VERIFIED'))
        self.service.withdraw()
        self.assertEqual(self.cold()['reason'], 'WITHDRAWN')

    def test_withdrawal_during_reconstruction_beats_validated_snapshot(self):
        original = session.resume

        def racing(*args):
            result = original(*args)
            self.assertIsNotNone(result[1])
            host.Host(self.target, self.key).withdraw()
            return result

        with patch.object(session, 'resume', side_effect=racing):
            self.assertEqual(self.service.resume(self.folder)[1:], (None, 'WITHDRAWN'))

    def request(self, path, method='POST', *, remove=None, headers=()):
        h = host.Workout.__new__(host.Workout)
        h.server = SimpleNamespace(host=self.service, folder=self.folder, visit='this visit',
                                   authority='127.0.0.1:8123')
        h.request_version = 'HTTP/1.1'
        h.requestline = f'{method} {path} HTTP/1.1'
        h.path, h.command, h.headers, h.wfile = path, method, HTTPMessage(), BytesIO()
        h.headers['Host'] = h.server.authority
        h.headers['Origin'] = 'http://' + h.server.authority
        h.headers['X-FMS-Visit'] = h.server.visit
        if remove:
            del h.headers[remove]
        for key, value in headers:
            h.headers[key] = value
        getattr(h, 'do_' + method)()
        head, body = h.wfile.getvalue().split(b'\r\n\r\n', 1)
        self.assertIn(b'Cache-Control: no-store', head)
        self.assertIn(b"frame-ancestors 'none'", head)
        self.assertIn(b'Content-Length: ' + str(len(body)).encode(), head)
        return int(head.split()[1]), body

    def test_loopback_page_never_contains_the_movie_and_cache_is_checked_after_page_load(self):
        status, html = self.request('/', 'GET')
        self.assertEqual(status, 200)
        self.assertIn(b'Original &lt;line&gt;', html)
        self.assertIn(b"connect-src 'self'", html)
        self.assertNotIn(b'unsafe-inline', html)
        self.assertNotIn(b'id="archive"', html)
        self.assertNotIn(str(self.work).encode(), html)
        self.assertNotIn(self.key.encode(), html)
        self.assertIn(b'startHostedSession(', html)
        _, (_, raw), _ = self.service.resume(self.folder)
        status, wire = self.request('/film')
        self.assertEqual(status, 200)
        self.assertEqual(b64decode(wire, validate=True), raw)
        self.assertNotIn(wire, html)
        self.assertEqual(self.request('/current'), (204, b''))
        with patch.dict(decode.TIMELINES, {}, clear=True):
            self.assertEqual(self.request('/film'), (409, b''))
        self.assertEqual(self.request('/withdraw'), (204, b''))
        for path in ('/film', '/current'):
            self.assertEqual(self.request(path), (410, b''))
        status, text = self.request('/', 'GET')
        self.assertEqual(status, 200)
        self.assertIn(b'Original &lt;line&gt;', text)
        for token in (b'createObjectURL', b'id="archive"', b'connect-src', b'startHostedSession', self.pin.encode()):
            self.assertNotIn(token, text)

    def test_foreign_stale_ambiguous_or_body_requests_cannot_read_or_withdraw(self):
        for path in ('/film', '/withdraw', '/current'):
            for key, value in [('Origin', 'http://localhost:8123'), ('Host', 'localhost:8123'),
                               ('X-FMS-Visit', 'another visit')]:
                self.assertEqual(self.request(path, remove=key), (403, b''))
                self.assertEqual(self.request(path, remove=key, headers=[(key, value)]), (403, b''))
                self.assertEqual(self.request(path, headers=[(key, value)]), (403, b''))
            for headers in [[('Content-Length', '7')], [('Transfer-Encoding', 'chunked')],
                            [('Content-Length', '0')]*2]:
                self.assertEqual(self.request(path, headers=headers), (403, b''))
            self.assertEqual(self.request(path, 'GET'), (404, b''))
        for path in ('/withdraw?film=other', '/..', '/host.json', '/active'):
            for method in ('GET', 'POST'):
                self.assertEqual(self.request(path, method), (404, b''))
        self.assertEqual(self.cold(), self.initial)

    def test_final_wire_check_prevents_delivery_after_encoding_race(self):
        original = host.b64encode

        def revoke(data):
            encoded_data = original(data)
            self.service.withdraw()
            return encoded_data

        with patch.object(host, 'b64encode', side_effect=revoke):
            self.assertEqual(self.request('/film'), (410, b''))

    def test_cli_requires_independent_pin_and_reports_terminal_text_only(self):
        def cli(*args, code=0):
            stream = StringIO()
            with redirect_stdout(stream), patch.object(sys, 'argv', ['consumer_host.py', *map(str, args)]):
                if code:
                    with self.assertRaises(SystemExit) as exit_code:
                        host.main()
                    self.assertEqual(exit_code.exception.code, code)
                else:
                    host.main()
            self.assertNotIn(str(self.work), stream.getvalue())
            return json_record(stream.getvalue())

        args = [self.target, '--host-sha256', self.key]
        status = ['status', *args, '--cache', self.folder]
        self.assertEqual(cli(*status), self.initial)
        self.assertEqual(cli('withdraw', self.target, '--host-sha256', '0'*64, code=1)['reason'], 'NOT_VERIFIED')
        self.assertEqual(cli(*status), self.initial)
        self.assertEqual(cli('withdraw', *args)['reason'], 'WITHDRAWN')
        self.assertEqual(cli(*status, code=1)['decision'], 'TEXT_ONLY')


if __name__ == '__main__':
    unittest.main()
