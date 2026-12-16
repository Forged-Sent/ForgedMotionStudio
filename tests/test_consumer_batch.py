"""Exercise the real catalog, archive and offline library readers with tiny private-film stand-ins."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_bundle import KEY, fixture
import consumer_batch as batch
import consumer_bundle as bundle
import consumer_decode as decode
import consumer_library as library
import consumer_recipes as recipes
import consumer_source as source
import consumer_studio as studio
from exercise_variations import SQUAT
from fns_crosswalk import BODYWEIGHT, select_preview
from squat_portable import MAX_BYTES, digest, encoded, json_record
from squat_timing import build_id, recipe_for


class BatchFixture(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(bundle, 'ROOT', self.root))
        self.enterContext(patch.object(studio, 'ROOT', self.root))
        self.work = self.root / 'work'
        self.work.mkdir()
        self.binding = select_preview(*KEY)
        name = [self.binding['displayName'], self.binding['weightMode']]
        days = [dict(templateDay=i, sessionType=kind, exercises=[KEY[0]]) for i, kind in
                [(1, 'Core'), (6, 'Optional'), (7, 'Rest')]]
        lookup = dict(movements={KEY[0]: {BODYWEIGHT: name}}, days=days)
        self.enterContext(patch.object(library, 'LOOKUP_SHA256', digest(encoded(lookup))))
        self.enterContext(patch.object(library, 'project', return_value=lookup))
        self.pins = {}
        self.enterContext(patch.dict(source.STUDIES, {SQUAT: self.pins}))
        self.record, self.assets = fixture()
        self.record['build_id'] = build_id(recipe_for(4, 'counterbalance'))
        self.video = digest(self.assets['preview.mp4'])
        self.proof = dict(decoded=dict(registered=True, sha256=digest(b'frame table')))
        self.enterContext(patch.dict(decode.TIMELINES, {self.video: self.proof['decoded']['sha256']}))
        self.check = self.enterContext(patch.object(batch, 'verified_inputs', side_effect=self.decode))
        self.replay = self.enterContext(patch.object(bundle, 'probe_members', return_value=self.proof))
        self.prepare(3)

    def prepare(self, count):
        self.records = {}
        sources, rows = [], []
        for i in range(count):
            record = deepcopy(self.record)
            review = self.work / f'r{i}.zip'
            review.write_bytes(f'synthetic review {i}'.encode())
            poster = self.work / f'p{i}.png'
            poster.write_bytes(self.assets['poster.png'])
            pin = record['review_sha256'] = digest(review.read_bytes())
            self.pins[pin] = digest(encoded(record))
            self.records[pin] = record
            rows.append(recipes.recipe_for(self.binding, record))
            sources.append((pin, review, poster))
        book = recipes.catalog_for(rows)
        self.rows = book['recipes']
        self.ids = [r['film_id'] for r in self.rows]
        content = encoded(book)
        self.book = self.work / 'input.json'
        self.book.write_bytes(content)
        self.out = self.work / 'result'
        self.args = SimpleNamespace(out=self.out, recipes=(self.book, digest(content)), run=[], source=sources,
                                    model=[], all_models=False, limit_bytes=MAX_BYTES,
                                    movements=self.book, workouts=self.book)

    def decode(self, variation, archive, pin, still):
        self.assertEqual((variation, digest(archive), still), (SQUAT, pin, self.assets['poster.png']))
        return self.records[pin], self.assets, self.proof

    def read(self):
        return json_record((self.out / 'batch.json').read_bytes())

    def one_size(self):
        media = bundle.package(self.binding, self.rows[0]['source'], self.assets, False)[0]
        return len(bundle.stored_zip({digest(media) + '.zip': media}))


class BatchTests(BatchFixture):
    def test_identical_export_from_reversed_explicit_paths_and_installed_reviews(self):
        self.args.model = [self.ids[1]]
        result = batch.export(self.args)
        self.assertEqual(batch.verify(self.out, result['batch_sha256'], True), result)
        self.assertEqual(self.check.call_count, 3)
        self.assertEqual(self.replay.call_count, 6)
        self.args.source.reverse()
        self.args.out = self.work / 'reverse'
        self.assertEqual(batch.export(self.args), result)
        self.assertEqual(self.read()['models'], 1)
        self.assertEqual([f['include_model'] for f in self.read()['parts'][0]['films']], [False, True, False])
        run = '1' * 32
        parent = studio.StudioReviews([run]).roots[1] / self.record['build_id']
        parent.mkdir(parents=True)
        for pin, path, still in self.args.source:
            (parent / ('air-squat-front-' + pin[:16] + '.zip')).write_bytes(path.read_bytes())
            (parent / 'front-bottom.png').write_bytes(still.read_bytes())
        self.args.source, self.args.run, self.args.out = [], [run], self.work / 'installed'
        self.assertEqual(batch.export(self.args), result)
        self.assertNotIn(str(self.root).encode(), encoded(self.read()))

    def test_boundary_uses_the_exact_zip_size_and_never_splits_a_film(self):
        size = self.one_size()
        self.args.limit_bytes = size - 1
        with self.assertRaisesRegex(ValueError, 'One film'):
            batch.export(self.args)
        self.assertFalse(self.out.exists())
        self.args.limit_bytes = size
        result = batch.export(self.args)
        self.assertEqual((result['parts'], result['archive_bytes']), (3, 3 * size))
        record = self.read()
        self.assertEqual([p['folder'] for p in record['parts']], ['part-001', 'part-002', 'part-003'])
        self.assertEqual([c['preview_positions'][BODYWEIGHT] for c in record['coverage']],
                         [[[1, 1]], [[1, 1], [2, 1]]])
        self.assertEqual([c['approved_slots'] for c in record['coverage']], [0, 0])
        self.assertFalse(any(record['review'].values()) or record['public_ready'])
        self.assertEqual(record['technique_review'], 'pending')
        self.assertIsNone(batch.verify(self.out, result['batch_sha256'])['probe_sha256'])

    def test_one_hundred_distinct_synthetic_films_reopen_in_bounded_parts(self):
        self.prepare(100)
        self.args.all_models = True
        self.args.limit_bytes = 65000
        result = batch.export(self.args)
        self.assertEqual((result['films'], result['models'], result['distinct_variations']), (100, 100, 1))
        self.assertGreater(result['parts'], 1)
        self.assertEqual((self.check.call_count, self.replay.call_count), (100, 100))
        parts = self.read()['parts']
        self.assertEqual([f['film_id'] for p in parts for f in p['films']], self.ids)
        self.assertTrue(all(p['archive']['bytes'] <= self.args.limit_bytes for p in parts))
        self.assertEqual(set(result['probe_sha256']), set(self.ids))
        self.assertFalse(batch.verify(self.out, result['batch_sha256'])['public_ready'])

    def selection(self, **change):
        return SimpleNamespace(**dict(dict(day=1, slot=1, fourth_day='off', movement_id=KEY[0], equipment=KEY[1],
                                           film_id=self.ids[0], preview=None, write_preview=None), **change))

    def test_exact_slot_routes_all_parts_through_the_existing_single_page_writer(self):
        self.args.limit_bytes = self.one_size()
        pin = batch.export(self.args)['batch_sha256']
        for i, fid in enumerate(self.ids):
            page = self.work / f'preview-{i}.html'
            args = self.selection(day=2, fourth_day='on', film_id=fid, write_preview=page)
            result = batch.verify(self.out, pin, selection=args)
            part = self.read()['parts'][i]
            self.assertEqual(result['part'], part['folder'])
            self.assertEqual(result['selection']['library_sha256'], part['library_sha256'])
            self.assertEqual(result['selection']['film_id'], fid)
            self.assertEqual(digest(page.read_bytes()), result['preview']['player_sha256'])
            self.assertNotIn('model', [m['role'] for m in result['preview']['members']])
            args.write_preview, args.preview = None, page
            self.assertEqual(batch.verify(self.out, pin, selection=args), result)
            args.catalog = self.out / part['folder'] / 'library.json'
            args.zip = args.catalog.parent / part['archive']['path']
            args.catalog_sha256 = part['library_sha256']
            args.command, args.probe, args.player = 'select', False, None
            reference = library.run(args)
            for key in ('film', 'selection', 'preview'):
                self.assertEqual(result[key], reference[key])

    def test_no_partial_selection_or_page_for_wrong_setup_or_unopened_part_failure(self):
        self.args.limit_bytes = self.one_size()
        pin = batch.export(self.args)['batch_sha256']
        page = self.work / 'unexpected.html'
        for change in (dict(movement_id='Bodyweight Squat'), dict(equipment='Full Gym'), dict(day=2),
                       dict(slot=0), dict(day=3, fourth_day='on'), dict(film_id=self.ids[0][:16]),
                       dict(fourth_day='no'), dict(write_preview=self.out / 'other.html')):
            args = self.selection(**dict(dict(write_preview=page), **change))
            with self.subTest(change=change), self.assertRaises(ValueError):
                batch.verify(self.out, pin, selection=args)
        self.assertFalse((self.out / 'other.html').exists())
        (self.out / 'part-003' / 'preview.html').write_bytes(b'not the original')
        with self.assertRaisesRegex(ValueError, 'player'):
            batch.verify(self.out, pin, selection=self.selection(write_preview=page))
        self.assertFalse(page.exists())

    def test_model_selectors_source_sets_and_limits_fail_before_source_access(self):
        sources = self.args.source
        for change in [dict(source=sources[:-1]), dict(source=sources + sources[:1]),
                       dict(source=sources + [('0'*64, 'a', 'b')]), dict(run=['a'*32]),
                       dict(model=[self.ids[0][:16]]), dict(model=self.ids[:1]*2),
                       dict(model=[sources[0][0]]), dict(model=self.ids, all_models=True),
                       dict(limit_bytes=MAX_BYTES + 1), dict(limit_bytes=0), dict(limit_bytes=True)]:
            args = SimpleNamespace(**{**vars(self.args), **change})
            with self.subTest(change=change), patch.object(batch, 'inputs', side_effect=AssertionError), \
                    self.assertRaises(ValueError):
                batch.export(args)
        self.check.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_bad_last_review_or_poster_is_found_before_first_decode(self):
        pin = self.rows[-1]['source']['review_sha256']
        _, review, poster = next(s for s in self.args.source if s[0] == pin)
        for path, reason in [(poster, 'poster'), (review, 'review')]:
            original = path.read_bytes()
            for data, problem in [(b'wrong', 'changed'), (b'', 'changed'), (None, 'missing')]:
                if data is None:
                    path.unlink()
                else:
                    path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, 'Film 3.*' + reason + '-' + problem):
                    batch.export(self.args)
            path.write_bytes(original)
        self.check.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_replacement_after_preflight_and_changed_reprobe_never_expose_an_earlier_part(self):
        self.args.limit_bytes = self.one_size()
        pin = self.rows[-1]['source']['review_sha256']
        _, _, poster = next(s for s in self.args.source if s[0] == pin)

        def change_later(*args):
            poster.write_bytes(b'changed')
            return self.decode(*args)

        self.check.side_effect = change_later
        before = set(self.work.iterdir())
        with self.assertRaisesRegex(ValueError, 'Film 3.*poster-changed'):
            batch.export(self.args)
        self.assertEqual(self.check.call_count, 2)
        self.assertEqual(set(self.work.iterdir()), before)
        poster.write_bytes(self.assets['poster.png'])
        self.check.side_effect = self.decode
        self.replay.side_effect = [self.proof, self.proof, dict(self.proof, extra=True)]
        with self.assertRaisesRegex(ValueError, 'Reopened media'):
            batch.export(self.args)
        self.assertEqual(set(self.work.iterdir()), before)

    def test_foreign_source_and_missing_decoded_registration_block_the_batch(self):
        self.check.return_value = (self.rows[-1]['source'], self.assets, self.proof)
        self.check.side_effect = None
        with self.assertRaisesRegex(ValueError, 'Film 1.*source'):
            batch.export(self.args)
        self.assertFalse(self.out.exists())
        self.check.side_effect = self.decode
        result = batch.export(self.args)
        with patch.dict(decode.TIMELINES, {}, clear=True), self.assertRaisesRegex(ValueError, 'timeline'):
            batch.verify(self.out, result['batch_sha256'])
        with patch.dict(source.STUDIES, {SQUAT: {}}), self.assertRaisesRegex(ValueError, 'Unregistered'):
            batch.verify(self.out, result['batch_sha256'])

    def test_reissued_outer_hash_cannot_override_reconstructed_fields(self):
        self.args.limit_bytes = self.one_size()
        batch.export(self.args)
        original = self.read()
        self.replay.reset_mock()
        for path, change in [
            (('schema',), 'future'), (('parts',), original['parts'][::-1]), (('parts',), []),
            (('parts', 2), None), (('parts', 2), dict(original['parts'][0], folder='part-003')),
            (('parts', 2, 'folder'), '../private'), (('parts', 2, 'archive', 'sha256'), '../private'),
            (('parts', 1, 'films', 0, 'include_model'), True), (('parts', 1, 'films', 0, 'bytes'), 0),
            (('parts', 2, 'films', 0, 'film_id'), self.ids[0]), (('parts', 0, 'player_sha256'), 'f'*64),
            (('limit_bytes',), MAX_BYTES), (('limit_bytes',), True), (('distinct_variations',), 3),
            (('decoded_sha256', self.ids[1]), 'd'*64), (('public_ready',), True),
            (('technique_review',), 'approved'), (('coverage', 0, 'approved_slots'), 1),
            (('coverage', 1, 'preview_positions', 'Full Gym'), [[1, 1]]), (('action',), 'generate'),
            *[(('review', field), True) for field in recipes.human_gates()],
        ]:
            edited = deepcopy(original)
            row = edited
            for key in path[:-1]:
                row = row[key]
            row[path[-1]] = change
            data = encoded(edited)
            (self.out / 'batch.json').write_bytes(data)
            with self.subTest(path=path), self.assertRaises(ValueError):
                batch.verify(self.out, digest(data), True)
        self.replay.assert_not_called()

    def test_nonregular_or_redirected_member_is_rejected_before_open(self):
        self.out.mkdir()
        path = self.out / 'batch.json'
        path.mkdir()
        with patch.object(batch, 'read_limited', side_effect=AssertionError), self.assertRaisesRegex(
                ValueError, 'regular batch file'):
            batch.verify(self.out, '0'*64)
        with patch.object(Path, 'resolve', return_value=self.work / 'other'), \
                patch.object(studio, 'read_limited', side_effect=AssertionError), \
                self.assertRaisesRegex(studio.FilmProblem, 'location'):
            studio.checked_bytes(self.book, MAX_BYTES, self.args.recipes[1], 'review')

    def test_changed_zip_after_readback_cannot_reuse_verified_offsets(self):
        result = batch.export(self.args)
        self.replay.reset_mock()
        path = next((self.out / 'part-001').glob('*.zip'))
        before_probes = batch.probe_parts

        def replace_zip(*args):
            data = path.read_bytes()
            path.write_bytes(b'X' + data[1:])
            return before_probes(*args)

        with patch.object(batch, 'probe_parts', side_effect=replace_zip), \
                self.assertRaisesRegex(ValueError, 'library-changed'):
            batch.verify(self.out, result['batch_sha256'], True)
        self.replay.assert_not_called()

    def test_verify_checks_last_page_archive_extra_files_and_no_overwrite(self):
        self.args.limit_bytes = self.one_size()
        result = batch.export(self.args)
        final = self.out / 'part-003'
        self.replay.reset_mock()
        for path in [final / 'preview.html', final / 'library.json', next(final.glob('*.zip')),
                     self.out / 'recipes.json']:
            original = path.read_bytes()
            path.write_bytes(original[:-1])
            with self.assertRaises(ValueError):
                batch.verify(self.out, result['batch_sha256'], True)
            path.write_bytes(original)
        self.replay.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'fresh'):
            batch.export(self.args)
        self.assertEqual(batch.verify(self.out, result['batch_sha256'], True), result)
        (final / 'extra.html').write_bytes(b'other')
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            batch.verify(self.out, result['batch_sha256'])

    def test_cli_refuses_duplicate_single_value_before_io(self):
        argv = ['consumer_batch.py', 'verify', str(self.out), '--batch-sha256', '1'*64, '--probe', '--probe']
        output = StringIO()
        with patch.object(sys, 'argv', argv), patch.object(batch, 'read_limited', side_effect=AssertionError), \
                redirect_stdout(output), self.assertRaises(SystemExit) as exc:
            batch.main()
        self.assertEqual(exc.exception.code, 1)
        result = json_record(output.getvalue())
        self.assertFalse(result['public_ready'])
        self.assertEqual(result['integrity'], 'NOT VERIFIED')
        self.assertIn('Repeated option', result['error'])


if __name__ == '__main__':
    unittest.main()
