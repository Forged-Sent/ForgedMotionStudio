"""Loopback controls with tiny local stand-ins. No FNS checkout, media, decoder or network."""
from copy import deepcopy
from http.client import HTTPMessage
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_bundle import KEY, fixture, timeline_fixture
import consumer_bundle as bundle
import consumer_recipes as recipes
import consumer_source as source
import consumer_studio as films
from exercise_variations import SQUAT, SourceProblem
from fns_crosswalk import select_preview
from serve import EXERCISE_FILMS, Studio
from squat_portable import digest, encoded, json_record
from squat_timing import build_id, recipe_for


class StudioFilms(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(films, 'ROOT', self.root))
        self.source, self.assets = fixture()
        self.enterContext(timeline_fixture(self.assets))
        self.source['build_id'] = build_id(recipe_for(4, 'counterbalance'))
        self.binding = select_preview(*KEY)
        pins = {self.source['review_sha256']: digest(encoded(self.source))}
        self.enterContext(patch.dict(source.STUDIES, {SQUAT: pins}))
        self.recipe = recipes.recipe_for(self.binding, self.source)
        raw = encoded(recipes.catalog_for([self.recipe]))
        self.library = films.FilmLibrary(self.root / 'moves', self.root / 'book', digest(raw), ['9' * 32])
        self.library.movements.write_bytes(b'movement data')
        self.library.recipes.write_bytes(raw)
        self.crosswalk = self.enterContext(patch.object(films, 'crosswalk', return_value={'pairs': [self.binding]}))
        self.decode = self.enterContext(patch.object(films, 'verified_inputs',
                                                     return_value=(self.source, self.assets, {})))
        self.enterContext(patch.object(films.shutil, 'which', return_value='decoder'))
        self.sources = self.enterContext(patch.object(films, 'check_local_sources'))
        directory = self.library.roots[1] / self.source['build_id']
        directory.mkdir(parents=True)
        self.review = directory / ('air-squat-front-' + self.source['review_sha256'][:16] + '.zip')
        self.review.write_bytes(b'test review')
        self.poster = directory / 'front-bottom.png'
        self.poster.write_bytes(self.assets['poster.png'])
        self.choice, = self.library.listing()['films']
        self.request = dict(action='export', selection=self.choice, include_model=False)
        self.check = dict(self.request, action='check')

    def refused(self, reason, request=None):
        with self.assertRaises(films.FilmProblem) as caught:
            self.library.deliver(self.request if request is None else request)
        self.assertEqual(str(caught.exception), reason)

    def test_single_download_is_deterministic_and_contains_unmodified_cli_files(self):
        for model in (True, False):
            request = dict(self.request, include_model=model)
            data, headers = self.library.deliver(request)
            self.assertEqual((data, headers), self.library.deliver(request))
            expected, _ = bundle.delivery_files(self.binding, self.source, self.assets, model, self.recipe)
            with ZipFile(BytesIO(data)) as archive:
                self.assertEqual(archive.namelist(), sorted(expected))
                self.assertEqual({name: archive.read(name) for name in expected}, expected)
            manifest, plan = bundle.reopen(expected[headers['X-Film-Bundle'] + '.zip'], expected['catalog.json'],
                                           headers['X-Film-Catalog'], *KEY)
            self.assertEqual(bundle.verify_player(plan, expected['preview.html']), headers['X-Film-Player'])
            self.assertEqual(manifest['film_id'], self.choice['film_id'])
            self.assertIs(manifest['public_ready'], False)
            self.assertEqual(any(row['role'] == 'model' for row in plan['members']), model)

    def test_no_browser_paths_setup_fallback_or_timing_substitution(self):
        for path, replacement in (
            ('binding.equipment', 'Full Gym'), ('binding.movementId', 'Bodyweight Squat'),
            ('binding.variation_id', 'push-up'), ('binding.mapping', 'confirmed'),
            ('request.parameters.duration_s', 4.0), ('request.parameters.arm_path', 'low-arm'),
            ('camera', 'side'), ('review_sha256', '3'*64), ('film_id', '0'*64),
            ('recipes_sha256', 'f'*64), ('files_sha256', {'poster.png': 'd'*64}),
            ('path', '../../new'), ('public_ready', True),
        ):
            bad = deepcopy(self.request)
            row = bad['selection']
            while '.' in path:
                first, path = path.split('.', 1)
                row = row[first]
            row[path] = replacement
            self.refused('selection', bad)
        for change in ({'include_model': 1}, {'include_model': None}, {'action': 'generate'},
                       {'action': 'review', 'include_model': True}, {'setup': 'Bodyweight Only'}):
            self.refused('selection', dict(self.request, **change))
        self.decode.assert_not_called()

    def test_original_review_can_open_without_a_still_but_export_requires_it(self):
        self.poster.unlink()
        self.assertEqual(self.library.deliver(dict(self.request, action='review')), (b'test review', {}))
        self.refused('poster-missing')
        self.poster.write_bytes(b'wrong camera')
        self.refused('poster-changed')
        self.decode.assert_not_called()
        self.poster.write_bytes(self.assets['poster.png'])
        self.library.deliver(self.request)
        self.decode.assert_called_once_with(SQUAT, b'test review', self.source['review_sha256'],
                                            self.assets['poster.png'])

    def test_input_check_binds_the_exact_post_without_delivering_or_decoding(self):
        raw = encoded(self.check)
        server = self.handler(raw)
        server.do_POST()
        headers, data = server.wfile.getvalue().split(b'\r\n\r\n', 1)
        self.assertIn(b'200 OK', headers)
        self.assertIn(b'Cache-Control: no-store', headers)
        self.assertIn(b'application/json', headers)
        self.assertEqual(json_record(data), dict(schema='fms-film-inputs/1', public_ready=False,
                                                 export_problem=None, request_sha256=digest(raw)))
        self.sources.assert_called_once_with(SQUAT)
        self.decode.assert_not_called()
        self.refused('selection', self.check)

    def test_check_separates_opening_from_each_export_dependency_and_recovers(self):
        def expect(problem):
            self.assertEqual(self.library.check(self.check),
                             dict(schema='fms-film-inputs/1', public_ready=False, export_problem=problem))
            self.assertEqual(self.library.deliver(dict(self.request, action='review')), (b'test review', {}))
            self.decode.assert_not_called()

        self.poster.unlink()
        expect('poster-missing')
        self.poster.write_bytes(b'wrong angle')
        expect('poster-changed')
        self.poster.write_bytes(self.assets['poster.png'])
        for missing in ('ffprobe', 'ffmpeg'):
            with patch.object(films.shutil, 'which', side_effect=lambda tool: None if tool == missing else tool):
                expect('decoder')
        for failure, code in [(SourceProblem('notices'), 'notices'), (SourceProblem('squat-motion'), 'motion'),
                              (OSError('C:/private'), 'verification')]:
            self.sources.side_effect = failure
            expect(code)
        self.sources.side_effect = None
        expect(None)

    def test_check_refuses_stale_selection_ambiguous_files_and_missing_reviews(self):
        def blocked(problem, **changes):
            with self.assertRaises(films.FilmProblem) as caught:
                self.library.check(dict(self.check, **changes))
            self.assertEqual(str(caught.exception), problem)
        for bad in [dict(include_model=True), dict(include_model=0), dict(action='export'), dict(path='other'),
                    dict(selection=dict(self.choice, camera='side')), dict(public_ready=True)]:
            blocked('selection', **bad)
        with self.library.lock:
            blocked('busy')
        other = self.library.roots[0] / self.review.parent.name / self.review.name
        other.parent.mkdir()
        other.write_bytes(b'test review')
        blocked('ambiguous')
        other.unlink()
        self.review.write_bytes(b'wrong')
        blocked('review-changed')
        self.review.unlink()
        blocked('review-missing')
        self.library.recipes.unlink()
        blocked('recipes')
        self.crosswalk.side_effect = ValueError('private')
        blocked('movements')
        self.sources.assert_not_called()
        self.decode.assert_not_called()

    def test_source_check_confers_no_reuse_after_inputs_change(self):
        self.assertIsNone(self.library.check(self.check)['export_problem'])
        self.poster.write_bytes(b'stale')
        self.refused('poster-changed')
        self.review.write_bytes(b'stale')
        self.refused('review-changed', dict(self.request, action='review'))
        self.refused('review-changed')
        self.review.write_bytes(b'test review')
        self.poster.write_bytes(self.assets['poster.png'])
        self.assertIsNone(self.library.check(self.check)['export_problem'])
        self.decode.side_effect = SourceProblem('notices')
        self.refused('notices')
        self.decode.assert_called_once()

    def test_missing_changed_or_ambiguous_original_is_never_replaced(self):
        self.review.write_bytes(b'other')
        self.refused('review-changed')
        self.review.write_bytes(b'')
        self.refused('review-changed')
        other = self.library.roots[0] / self.review.parent.name / self.review.name
        other.parent.mkdir()
        other.write_bytes(b'test review')
        self.refused('ambiguous')
        other.unlink()
        self.review.unlink()
        self.refused('review-missing')
        self.decode.assert_not_called()

    def test_each_click_rechecks_movements_and_all_recipe_bytes(self):
        self.library.deliver(self.request)
        self.crosswalk.side_effect = ValueError('C:/private')
        self.refused('movements')
        self.crosswalk.side_effect = None
        self.library.recipes.write_bytes(self.library.recipes.read_bytes() + b' ')
        self.refused('recipes')
        self.library.recipes.unlink()
        self.refused('recipes')
        self.assertEqual(self.decode.call_count, 1)

    def test_problem_groups_hide_local_paths_and_failure_releases_worker(self):
        for error, code in [(SourceProblem('notices'), 'notices'), (SourceProblem('squat-motion'), 'motion'),
                            (OSError('C:/private'), 'verification'), (ValueError('wrong clock'), 'verification')]:
            self.decode.side_effect = error
            self.refused(code)
        self.decode.side_effect = None
        with patch.object(films.shutil, 'which', return_value=None):
            self.refused('decoder')
        with patch.object(films, 'delivery_files', side_effect=ValueError('C:/private')):
            self.refused('package')
        with self.library.lock:
            self.refused('busy')
        self.library.deliver(self.request)

    def test_only_distinct_run_ids_and_complete_hashes(self):
        for pin, runs in [('0'*63, []), ('a'*64, ['../out']), ('b'*64, ['1'*32]*2)]:
            with self.assertRaises(ValueError):
                films.FilmLibrary('moves', 'book', pin, runs)

    def handler(self, data, command='POST'):
        server = Studio.__new__(Studio)
        server.server = SimpleNamespace(review=None, server_port=8765, films=self.library)
        server.command = command
        server.path = EXERCISE_FILMS
        server.headers = HTTPMessage()
        server.headers['Host'] = '127.0.0.1:8765'
        server.headers['Origin'] = 'http://' + server.headers['Host']
        server.headers['Content-Type'] = 'application/json'
        server.headers['Content-Length'] = str(len(data))
        server.rfile = BytesIO(data)
        server.wfile = BytesIO()
        server.request_version = 'HTTP/1.1'
        self.enterContext(patch.object(server, 'log_request'))
        return server

    def test_post_binds_exact_body_and_response_hash_with_no_cache(self):
        raw = encoded(self.request)
        server = self.handler(raw)
        server.do_POST()
        headers, data = server.wfile.getvalue().split(b'\r\n\r\n', 1)
        self.assertIn(b'200 OK', headers)
        self.assertIn(b'Cache-Control: no-store', headers)
        self.assertIn(b'X-Film-Request: ' + digest(raw).encode(), headers)
        self.assertIn(b'X-Film-SHA256: ' + digest(data).encode(), headers)
        self.assertEqual(data, self.library.deliver(self.request)[0])

    def test_http_rejects_nonlocal_read_only_ambiguous_or_oversize_requests(self):
        raw = encoded(self.request)
        for issue in ('duplicate-length', 'foreign', 'read-only', 'duplicate-key', 'oversize', 'unconfigured',
                      'query', 'truncated', 'pinned-build', 'transfer'):
            bad = self.handler({'duplicate-key': b'{"action":"review",' + raw[1:],
                                'oversize': b' '*2049}.get(issue, raw))
            if issue == 'foreign':
                bad.headers.replace_header('Origin', 'https://example.invalid')
            elif issue == 'duplicate-length':
                bad.headers['Content-Length'] = str(len(raw))
            elif issue == 'read-only':
                bad.server.review = {}
            elif issue == 'unconfigured':
                bad.server.films = None
            elif issue == 'query':
                bad.path += '?setup=Full'
            elif issue == 'truncated':
                bad.rfile = BytesIO(raw[:-1])
            elif issue == 'pinned-build':
                bad.headers['X-Exercise-Inputs-SHA256'] = '0'*64
            elif issue == 'transfer':
                bad.headers['Transfer-Encoding'] = 'chunked'
            with self.subTest(issue=issue), patch.object(bad, 'json_response') as reply:
                bad.do_POST()
                self.assertIn(reply.call_args.args[0], (400, 403, 404, 422))
                self.assertFalse(bad.wfile.getvalue())
        self.decode.assert_not_called()
