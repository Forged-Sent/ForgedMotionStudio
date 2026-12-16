"""Source-only tests for the private Studio batch transfer. Exercise both ordinary archive readers."""

from http.client import HTTPMessage
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_authoring import AuthoringFixture
from test_fns_crosswalk import records
import consumer_authoring as author
import consumer_batch as batch
import consumer_bundle as bundle
import consumer_decode as decode
import consumer_library as library
import consumer_source as source
import consumer_studio_batch as transfer
from consumer_studio import FilmLibrary, FilmProblem
from exercise_variations import SQUAT
from serve import EXERCISE_BATCH, INPUT_PIN, SELECTION_PIN, Studio
from squat_portable import digest, encoded, json_record


class StudioBatchTests(AuthoringFixture):
    def setUp(self):
        super().setUp()
        self.args.movements = self.work / 'movements'
        self.args.movements.write_bytes(encoded(records()))
        self.args.workouts = self.work / 'workouts'
        self.args.workouts.write_bytes(b'plan')
        self.enterContext(patch.object(library, 'WORKOUTS_SHA256', digest(b'plan')))
        self.prepare_export()
        self.films = FilmLibrary(self.args.movements, *self.args.recipes)
        self.service = transfer.StudioBatch(self.films, self.args.workouts, *self.args.catalog)
        self.raw = self.args.selection[0].read_bytes()
        self.pin = self.args.selection[1]
        self.chosen = author.selection(self.raw, self.pin, self.service.snapshot())
        self.initial = set(self.work.iterdir())

    def deliver(self):
        return self.service.deliver(self.raw, self.pin)

    def handler(self, method='POST'):
        h = Studio.__new__(Studio)
        h.server = SimpleNamespace(review=None, server_port=8123, authoring=self.service)
        h.command = method
        h.path = EXERCISE_BATCH
        h.headers = HTTPMessage()
        h.headers['Host'] = '127.0.0.1:8123'
        h.headers['Origin'] = 'http://' + h.headers['Host']
        h.headers['Content-Type'] = 'application/json'
        h.headers['Content-Length'] = str(len(self.raw))
        h.headers[SELECTION_PIN] = self.pin
        h.rfile, h.wfile = BytesIO(self.raw), BytesIO()
        h.request_version = 'HTTP/1.1'
        self.enterContext(patch.object(h, 'log_request'))
        return h

    def test_catalog_head_and_download_match_measured_terminal_export_twice(self):
        for method in ('GET', 'HEAD'):
            h = self.handler(method)
            getattr(h, 'do_' + method)()
            headers, raw = h.wfile.getvalue().split(b'\r\n\r\n', 1)
            self.assertIn(b'Cache-Control: no-store', headers)
            self.assertIn(b'X-Authoring-SHA256: ' + self.service.pin.encode(), headers)
            self.assertEqual(raw, b'' if method == 'HEAD' else (self.folder / 'catalog.json').read_bytes())
        self.check.assert_not_called()
        first, receipt = self.deliver()
        self.assertEqual(self.check.call_count, 2)
        self.assertEqual(self.replay.call_count, 2)
        self.assertEqual(self.initial, set(self.work.iterdir()))
        h = self.handler()
        h.do_POST()
        headers, raw = h.wfile.getvalue().split(b'\r\n\r\n', 1)
        self.assertEqual(first, raw)
        self.assertIn(b'X-Film-Request: ' + self.pin.encode(), headers)
        self.assertIn(b'X-Film-SHA256: ' + digest(first).encode(), headers)
        self.assertIn(b'X-Batch-Films: 2', headers)
        self.assertIn(b'X-Batch-Models: 1', headers)
        self.assertEqual(self.initial, set(self.work.iterdir()))
        result = author.execute(self.args)['batch']
        self.assertEqual(result['batch_sha256'], receipt['X-Batch-SHA256'])
        files = {p.relative_to(self.out).as_posix(): p.read_bytes() for p in self.out.rglob('*') if p.is_file()}
        self.assertEqual(len(files), 5)
        self.assertEqual(raw, bundle.stored_zip(files))
        with ZipFile(BytesIO(raw)) as archive:
            self.assertEqual(archive.namelist(), sorted(files))

    def test_local_only_route_rejects_ambiguous_or_incomplete_selection(self):
        for case in ('origin', 'readonly', 'missing', 'wrong', 'duplicate', 'transfer', 'short', 'oversized',
                     'duplicate-size', 'mime', 'duplicate-type', 'query', 'input-header', 'unconfigured'):
            h = self.handler()
            if case == 'origin':
                h.headers.replace_header('Origin', 'https://example.invalid')
            if case == 'readonly':
                h.server.review = {}
            if case == 'missing':
                del h.headers[SELECTION_PIN]
            if case == 'wrong':
                h.headers.replace_header(SELECTION_PIN, 'f' * 64)
            if case == 'duplicate':
                h.headers[SELECTION_PIN] = self.pin
            if case == 'transfer':
                h.headers['Transfer-Encoding'] = 'chunked'
            if case == 'short':
                h.rfile = BytesIO(self.raw[:-1])
            if case == 'oversized':
                h.headers.replace_header('Content-Length', str(author.MAX_SELECTION + 1))
            if case == 'duplicate-size':
                h.headers['Content-Length'] = str(len(self.raw))
            if case == 'mime':
                h.headers.replace_header('Content-Type', 'application/zip')
            if case == 'duplicate-type':
                h.headers['Content-Type'] = 'application/json'
            if case == 'query':
                h.path += '?out=elsewhere'
            if case == 'input-header':
                h.headers[INPUT_PIN] = self.pin
            if case == 'unconfigured':
                h.server.authoring = None
            with self.subTest(case=case), patch.object(h, 'json_response') as refused:
                h.do_POST()
                self.assertIn(refused.call_args.args[0], (400, 403, 404, 422))
                self.assertFalse(h.wfile.getvalue())
        self.check.assert_not_called()

    def test_live_preview_headers_point_to_reopened_plans_and_exact_media_in_download(self):
        data, headers = self.deliver()
        def snapshot(kind):
            start = int(headers['X-' + kind + '-Start'])
            size = int(headers['X-' + kind + '-Bytes'])
            body = data[start:start + size]
            self.assertEqual(len(body), size)
            self.assertEqual(digest(body), headers['X-' + kind + '-SHA256'])
            return body

        media = snapshot('Library')
        with ZipFile(BytesIO(data)) as zipped:
            part, = json_record(zipped.read('batch.json'))['parts']
            catalog = zipped.read('part-001/library.json')
            self.assertEqual(media, zipped.read('part-001/' + part['archive']['path']))
            _, plans = library.reopen(media, catalog, part['library_sha256'])
        self.assertEqual(json.loads(snapshot('Plan')), plans)
        self.assertEqual({p['film']['film_id'] for p in plans}, self.chosen.keys())
        for p in plans:
            entry = p['film']['bundle']
            self.assertEqual(digest(media[p['start']:p['start'] + entry['bytes']]), entry['sha256'])

    def test_selection_must_be_exact_even_if_rehashed(self):
        self.assertRaises(ValueError, transfer.StudioBatch, self.films, self.args.workouts, self.folder, 'bad')
        for raw in (self.raw + b' ', b'{"films":[],' + self.raw[1:], b'x' * (author.MAX_SELECTION + 1),
                    self.raw.replace(b'Bodyweight Only', b'Full Gym'), self.raw.replace(b'true', b'1'),
                    self.raw.replace(b'"film_id"', b'"file"'), encoded(dict(json_record(self.raw), approved=True))):
            with self.subTest(raw=raw[:30]), self.assertRaisesRegex(FilmProblem, 'selection'):
                self.service.deliver(raw, digest(raw))
        self.check.assert_not_called()

    def test_unselected_original_error_preserves_exact_film_id_and_retry(self):
        row = self.rows[1]
        path = self.parent / ('air-squat-front-' + row['source']['review_sha256'][:16] + '.zip')
        original = path.read_bytes()
        path.unlink()
        self.assertEqual(digest(encoded(self.service.snapshot())), self.service.pin)
        for code in ('review-missing', 'review-changed'):
            h = self.handler()
            with patch.object(h, 'json_response') as reply:
                h.do_POST()
                reply.assert_called_once_with(422, dict(problem=code, film_id=row['film_id'],
                                                       integrity='NOT VERIFIED', public_ready=False))
            path.write_bytes(b'changed')
        self.check.assert_not_called()
        path.write_bytes(original)
        self.assertTrue(self.deliver()[0])

    def test_changed_setup_notice_policy_or_timeline_blocks_all_media(self):
        for path, code in ((self.folder / 'index.html', 'snapshot'), (self.folder / 'catalog.json', 'snapshot'),
                           (self.args.movements, 'movements'), (self.args.workouts, 'workouts'),
                           (self.book, 'recipes'), (self.parent / 'front-bottom.png', 'poster-changed')):
            original = path.read_bytes()
            path.write_bytes(b'different')
            with self.subTest(code=code), self.assertRaisesRegex(FilmProblem, code):
                self.deliver()
            path.write_bytes(original)
        for table in (source.STUDIES[SQUAT], decode.TIMELINES):
            with patch.dict(table, {}, clear=True), self.assertRaises(FilmProblem):
                self.deliver()
        with patch.object(author.shutil, 'which', return_value=None), self.assertRaisesRegex(FilmProblem, 'decoder'):
            self.deliver()
        self.check.assert_not_called()
        self.assertEqual(self.initial, set(self.work.iterdir()))

    def test_one_worker_and_no_partial_directory_after_a_failed_decode(self):
        with self.films.lock, self.assertRaisesRegex(FilmProblem, 'busy'):
            self.deliver()
        with patch.object(batch, 'verified_inputs', side_effect=OSError('private/path')):
            with self.assertRaisesRegex(FilmProblem, '^package$'):
                self.deliver()
        self.assertEqual(self.initial, set(self.work.iterdir()))
        self.assertTrue(self.deliver()[0])

    def test_late_withdrawal_suppresses_a_complete_download(self):
        pack = transfer.download

        def withdraw(*args):
            result = pack(*args)
            self.args.workouts.write_bytes(b'changed')
            return result

        with patch.object(transfer, 'download', side_effect=withdraw), self.assertRaisesRegex(FilmProblem, 'workouts'):
            self.deliver()
        self.assertEqual(self.replay.call_count, 2)
        self.assertEqual(self.initial, set(self.work.iterdir()))

    def test_every_final_member_is_bound_to_measured_readback(self):
        receipt = author.execute(self.args)['batch']
        for path in self.out.rglob('*'):
            if path.is_file():
                data = path.read_bytes()
                path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
                with self.subTest(name=path.name), self.assertRaisesRegex(ValueError, 'changed'):
                    transfer.download(self.out, receipt, self.chosen)
                path.write_bytes(data)
        with patch.object(bundle, 'MAX_DOWNLOAD', 16), self.assertRaisesRegex(FilmProblem, 'size'):
            transfer.download(self.out, receipt, self.chosen)
        with self.assertRaisesRegex(FilmProblem, 'size'):
            transfer.download(self.out, dict(receipt, parts=2), self.chosen)
        with self.assertRaisesRegex(ValueError, 'probes'):
            transfer.download(self.out, dict(receipt, probe_sha256=None), self.chosen)

    def test_wrong_model_or_probe_with_matching_totals_never_reaches_the_download(self):
        receipt = author.execute(self.args)['batch']
        other = {k: dict(v, include_model=not v['include_model']) for k, v in self.chosen.items()}
        self.assertEqual(sum(v['include_model'] for v in other.values()), receipt['models'])
        with self.assertRaisesRegex(ValueError, 'model choices'):
            transfer.download(self.out, receipt, other)
        probes = dict(receipt['probe_sha256'])
        probes[self.ids[1]] = probes.pop(self.ids[0])
        with self.assertRaisesRegex(ValueError, 'probes'):
            transfer.download(self.out, dict(receipt, probe_sha256=probes), self.chosen)
