"""Portable plan library tests with synthetic references only. No Flutter or native tools."""

from base64 import b64decode, b64encode
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_bundle import KEY, fixture, timeline_fixture
from test_fns_crosswalk import records
import consumer_bundle as bundle
import consumer_inventory as inventory
import consumer_library as library
import consumer_recipes as recipes
import consumer_source as source
from exercise_variations import SQUAT
import fns_crosswalk as fns
from squat_portable import digest, encoded


class PortableLibrary(unittest.TestCase):
    def setUp(self):
        self.movement, self.setup = KEY
        self.binding = fns.select_preview(*KEY)
        front, assets = fixture()
        self.enterContext(timeline_fixture(assets))
        side = deepcopy(front)
        side['review_sha256'] = digest(b'side')
        side['presentation']['camera'] = 'side'
        pins = {s['review_sha256']: digest(encoded(s)) for s in (front, side)}
        self.enterContext(patch.dict(source.STUDIES, {SQUAT: pins}))
        self.rows = [recipes.recipe_for(self.binding, s) for s in (front, side)]
        self.film = self.rows[0]['film_id']
        self.book = encoded(recipes.catalog_for(self.rows))
        self.pin = digest(self.book)
        self.media = [bundle.package(self.binding, s, assets, s is side)[0] for s in (front, side)]
        self.other = bundle.package(self.binding, front, assets, True)[0]
        names = records()
        self.movements = encoded(names)
        days = [dict(day=i, templateDay=1, sessionType='Core', exercises=[]) for i in range(1, 366)]
        days[0]['exercises'] = [['Pause Squat', self.movement], [self.movement, '2'], [self.movement, '3']]
        days[5].update(templateDay=6, sessionType='Optional', exercises=[[self.movement, '1']])
        days[6].update(templateDay=7, sessionType='Rest', exercises=[[self.movement, '1']])
        days[-1]['exercises'] = [['Push-Up', '1'], ['Farmer Carry', '2']]
        self.workouts = encoded(days)
        self.lookup = dict(movements={k: {s: [v['byEquipment'][s], v['weightByEquipment'][s]]
                                         for s in fns.SETUPS} for k, v in names.items()},
                           days=[dict(templateDay=d['templateDay'], sessionType=d['sessionType'],
                                      exercises=[e[0] for e in d['exercises']]) for d in days])
        self.enterContext(patch.object(fns, 'MOVEMENTS_SHA256', digest(self.movements)))
        self.enterContext(patch.object(inventory, 'WORKOUTS_SHA256', digest(self.workouts)))
        self.enterContext(patch.object(library, 'LOOKUP_SHA256', digest(encoded(self.lookup))))
        self.index, self.archive, _ = library.inspect_films(self.lookup, self.media, self.pin)
        self.raw = encoded(self.index)

    def read(self, data=None, raw=None):
        raw = self.raw if raw is None else raw
        return library.reopen(self.archive if data is None else data, raw, digest(raw))

    def test_projection_pins_all_pairs_and_excludes_prescriptions(self):
        self.assertEqual(library.project(self.movements, self.workouts), self.lookup)
        self.assertEqual(self.lookup['days'][0]['exercises'], ['Pause Squat', self.movement, self.movement])
        for m, w in [(self.movements + b' ', self.workouts), (self.movements, self.workouts + b' ')]:
            with self.assertRaises(ValueError):
                library.project(m, w)
        with patch.object(library, 'LOOKUP_SHA256', '0' * 64), self.assertRaises(ValueError):
            library.project(self.movements, self.workouts)

    def test_deterministic_unchanged_zips_and_offline_readback(self):
        index, plans = self.read()
        self.assertEqual(library.inspect_films(self.lookup, self.media[::-1], self.pin)[:2], (index, self.archive))
        self.assertEqual(len(plans), 2)
        self.assertEqual({p['film']['film_id'] for p in plans}, {r['film_id'] for r in self.rows})
        self.assertEqual({self.archive[p['start']:p['start'] + p['film']['bundle']['bytes']]
                          for p in plans}, set(self.media))
        self.assertEqual(sorted(len(p['members']) for p in plans), [9, 10])
        self.assertFalse(index['public_ready'])
        self.assertTrue(index['development_only'])
        self.assertEqual(index['profiles'], fns.profiles())
        self.assertEqual(index['candidates'], [fns.candidate(*k) for k in sorted(fns.CANDIDATES)])
        self.assertEqual(index['review'], recipes.human_gates())
        page = library.player_html(index, plans)
        for token in (b'/* LIBRARY */', b'/* READER */', b'localhost', b'C:/', b'G:/'):
            self.assertNotIn(token, page)
        for plan in plans:
            self.assertIn(plan['film']['film_id'].encode(), page)

    def test_slot_is_one_based_and_requires_explicit_match(self):
        index, _ = self.read()
        for day, slot, fourth in [(1, 2, False), (1, 3, True), (6, 1, True)]:
            self.assertEqual(library.select(index, day, slot, fourth, *KEY, self.film)['film_id'], self.film)
        for day, slot, fourth in [(0, 2, True), (1, 0, True), (1, 1, True), (1, 4, True),
                                  (6, 1, False), (7, 1, True), (366, 1, True), (365, 1, True),
                                  (True, 2, True), (1, 2.0, True), (1, 2, 1), (1, 2, None)]:
            with self.subTest(day=day, slot=slot, fourth=fourth), self.assertRaises(ValueError):
                library.select(index, day, slot, fourth, *KEY, self.film)
        for key in [('Bodyweight Squat', self.setup), ('Pause Squat', self.setup),
                    (self.movement, fns.FULL), (self.movement, ''), (self.movement, 'bodyweight only')]:
            with self.assertRaises(ValueError):
                library.select(index, 1, 2, False, *key, self.film)
        for identity in (None, '', '1' * 64, self.film[:16], digest(self.media[0])):
            with self.assertRaises(ValueError):
                library.select(index, 1, 2, False, *KEY, identity)
        for slot, movement in enumerate(('Push-Up', 'Farmer Carry'), 1):
            with self.assertRaisesRegex(ValueError, 'BLOCKED'):
                library.select(index, 365, slot, True, movement, fns.DUMBBELLS, self.film)

    def test_actual_active_slot_count_never_multiplies_by_number_of_cameras(self):
        for fourth in (False, True):
            tally = library.coverage(self.index, fourth)
            self.assertEqual(tally['active_slots'], 6 if fourth else 5)
            self.assertEqual(tally['train_days'], 364 if fourth else 363)
            self.assertEqual(tally['approved_slots'], 0)
            for setup, uses in tally['preview_positions'].items():
                self.assertEqual(uses, ([[1, 2], [1, 3]] + ([[6, 1]] if fourth else []))
                                 if setup == self.setup else [])

    def test_selection_receipt_preserves_plan_context_even_for_the_same_film(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            args = SimpleNamespace(command='select', catalog=root/'index', catalog_sha256=digest(self.raw),
                                   zip=root/'media', player=None, probe=False, preview=None, write_preview=None,
                                   movement_id=self.movement, equipment=self.setup, film_id=self.film)
            args.catalog.write_bytes(self.raw)
            args.zip.write_bytes(self.archive)
            for day, slot, fourth in [(1, 2, 'off'), (1, 3, 'off'), (6, 1, 'on')]:
                args.day, args.slot, args.fourth_day = day, slot, fourth
                result = library.run(args)
                self.assertEqual(result['selection'], dict(
                    schema='fms-consumer-selection/1', library_sha256=digest(self.raw), program='Forged',
                    day=day, slot=slot, fourth_day=fourth == 'on', binding=self.binding, film_id=self.film,
                    development_only=True, public_ready=False))

    def preview_args(self, film=None):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(bundle, 'ROOT', root))
        folder = root/'outputs'
        folder.mkdir()
        args = SimpleNamespace(command='select', catalog=root/'index', catalog_sha256=digest(self.raw),
                               zip=root/'media', player=None, probe=False, preview=None, write_preview=folder/'day.html',
                               day=1, slot=2, fourth_day='off', movement_id=self.movement,
                               equipment=self.setup, film_id=film or self.film)
        args.catalog.write_bytes(self.raw)
        args.zip.write_bytes(self.archive)
        return args

    def test_single_page_reopens_the_same_video_only_bundle_from_both_layouts(self):
        for i, row in enumerate(self.rows):
            args = self.preview_args(row['film_id'])
            result = library.run(args)
            page = args.write_preview.read_bytes()
            receipt = result['preview']
            self.assertEqual(receipt['schema'], 'fms-consumer-preview/1')
            self.assertEqual(receipt['selection'], result['selection'])
            self.assertIs(receipt['public_ready'], False)
            self.assertEqual(receipt['player_sha256'], digest(page))
            self.assertEqual(receipt['bytes'], len(page))
            self.assertIn(encoded(result['selection']), page)
            self.assertIn(row['film_id'].encode(), page)
            for token in (self.rows[1-i]['film_id'].encode(), b'Pause Squat', b'Farmer Carry',
                          b'Push-Up', b'templateDay', b'localhost', b'file:///', b'unsafe-inline'):
                self.assertNotIn(token, page)
            for tag, start in [(b'style', b'<style>'), (b'script', b'<script type="module">')]:
                content = page.split(start)[1].split(b'</' + tag + b'>')[0]
                pin = b64encode(hashlib.sha256(content).digest())
                self.assertIn(tag + b"-src 'sha256-" + pin + b"'", page)
            raw = b64decode(page.split(b'id="archive">')[1].split(b'</script>')[0], validate=True)
            original, _ = bundle.read_members(self.media[i])
            original.pop('manifest.json')
            expected, catalog = bundle.package(self.binding, row['source'], original, False)
            self.assertEqual(expected, raw)
            manifest, plan = bundle.reopen(raw, catalog, receipt['catalog_sha256'], *KEY)
            self.assertEqual(manifest['film_id'], row['film_id'])
            self.assertEqual(plan['members'], receipt['members'])
            self.assertEqual(plan['film']['bundle'], receipt['bundle'])
            self.assertEqual({item['path'] for item in plan['members']},
                             bundle.NOTICES | {'preview.mp4', 'poster.png', 'manifest.json'})
            args.preview, args.write_preview = args.write_preview, None
            self.assertEqual(library.run(args), result)

    def test_same_film_cannot_substitute_another_position_setup_or_library(self):
        args = self.preview_args()
        result = library.run(args)
        args.preview, args.write_preview = args.write_preview, None
        for changes in [dict(slot=3), dict(fourth_day='on'), dict(day=6, slot=1, fourth_day='on'),
                        dict(day=6, slot=1), dict(day=7, slot=1), dict(equipment=fns.FULL),
                        dict(movement_id='Bodyweight Squat'), dict(film_id=self.rows[1]['film_id']),
                        dict(catalog_sha256='0' * 64)]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                library.run(SimpleNamespace(**{**vars(args), **changes}))
        index, media, _ = library.inspect_films(self.lookup, [self.other, self.media[1]], self.pin)
        args.catalog.write_bytes(encoded(index))
        args.zip.write_bytes(media)
        args.catalog_sha256 = digest(encoded(index))
        self.assertNotEqual(args.catalog_sha256, result['library_sha256'])
        with self.assertRaisesRegex(ValueError, 'Page differs'):
            library.run(args)

    def test_page_identity_checks_code_context_and_data_no_overwrite(self):
        args = self.preview_args()
        library.run(args)
        page = args.write_preview.read_bytes()
        with self.assertRaises(FileExistsError):
            library.run(args)
        self.assertEqual(args.write_preview.read_bytes(), page)
        args.preview, args.write_preview = args.write_preview, None
        for edit in [page.replace(b'"day":1', b'"day":2'), page.replace(b'unapproved', b'approved'),
                     page.replace(b'id="archive">U', b'id="archive">A'), page + b'<script></script>',
                     page.replace(b'Private technical preview', b'Approved'), page[:-1]]:
            self.assertNotEqual(page, edit)
            args.preview.write_bytes(edit)
            with self.assertRaisesRegex(ValueError, 'Page differs'):
                library.run(args)

    def test_no_page_before_complete_members_probes_and_limits(self):
        args = self.preview_args()
        args.probe = True
        with patch.object(bundle, 'probe_members', side_effect=[{}, ValueError('decode')]):
            with self.assertRaisesRegex(ValueError, 'decode'):
                library.run(args)
        args.probe = False
        for limit in ('MAX_PREVIEW_ZIP', 'MAX_PLAYER'):
            with patch.object(library, limit, 1), self.assertRaisesRegex(ValueError, 'too large'):
                library.run(args)
        self.assertFalse(args.write_preview.exists())
        for key, value in [('slot', 1), ('player', args.zip), ('film_id', 'a'*64),
                           ('write_preview', args.write_preview.with_suffix('.txt')),
                           ('write_preview', args.catalog.parent/'elsewhere.html')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                library.run(SimpleNamespace(**{**vars(args), key: value}))
        self.assertFalse(any(args.write_preview.parent.iterdir()))
        self.assertFalse((args.catalog.parent/'elsewhere.html').exists())

    def test_unchosen_and_duplicate_film_validation(self):
        a, b = self.media
        for inputs in ([], [a], [b], [a, a], [a, self.other], [a, b, self.other], [a, b[:-1]]):
            with self.assertRaises(ValueError):
                library.inspect_films(self.lookup, inputs, self.pin)
        with patch.dict(source.STUDIES, {SQUAT: {self.rows[0]['source']['review_sha256']:
                                                 self.rows[0]['source_sha256']}}), self.assertRaises(ValueError):
            self.read()

    def test_rehashed_catalog_cannot_change_hidden_positions_or_equipment(self):
        for change in (lambda d: d['days'][-1]['exercises'].append(self.movement),
                       lambda d: d['days'][5].update(templateDay=5),
                       lambda d: d['days'][6].update(sessionType='Core'),
                       lambda d: d['movements'][self.movement].update({fns.FULL: ['Bodyweight Squat', 'required']}),
                       lambda d: d['movements']['Pause Squat'].pop(fns.HOME)):
            edited = deepcopy(self.index)
            change(edited['lookup'])
            self.assertNotEqual(edited['lookup'], self.lookup)
            for pin in [library.LOOKUP_SHA256, digest(encoded(edited['lookup']))]:
                with self.assertRaises(ValueError):
                    self.read(raw=encoded(dict(edited, lookup_sha256=pin)))

    def test_rehashed_metadata_approvals_paths_and_malformed_inputs(self):
        for change in [dict(schema='next'), dict(public_ready=True), dict(development_only=1),
                       dict(candidates=[]), dict(profiles={}), dict(technique_review='approved'),
                       dict(review=dict(recipes.human_gates(), safety_approved=True)),
                       dict(workouts_sha256='0' * 64), dict(movements_sha256='a' * 64),
                       dict(recipes_sha256='b' * 64), dict(extra=True), dict(films=[None]),
                       dict(films=self.index['films'][::-1]), dict(films=[]), dict(setups=[])]:
            with self.assertRaises(ValueError):
                self.read(raw=encoded(dict(self.index, **change)))
        for target, change in [('film', dict(status='APPROVED')), ('film', dict(public_ready=True)),
                               ('binding', dict(mapping='confirmed')), ('binding', dict(equipment=fns.FULL)),
                               ('bundle', dict(bytes=True)), ('bundle', dict(bytes=2**60)),
                               ('bundle', dict(path='../a.zip')), ('bundle', dict(path='C:/x.zip')),
                               ('bundle', dict(sha256='0' * 64))]:
            edited = deepcopy(self.index)
            row = edited['films'][-1]
            (row if target == 'film' else row[target]).update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.read(raw=encoded(edited))
        for raw in [b'{}', self.raw + b' ', b'{"films":[],' + self.raw[1:]]:
            with self.assertRaises(ValueError):
                self.read(raw=raw)

    def test_rehashed_outer_directory_and_payload_tamper(self):
        for i in [0, 10, 34, len(self.archive) // 2, -30, -1]:
            altered = bytearray(self.archive)
            altered[i] ^= 1
            edited = deepcopy(self.index)
            edited['archive'].update(sha256=digest(altered), path=digest(altered) + '.zip')
            with self.subTest(offset=i), self.assertRaises(ValueError):
                self.read(bytes(altered), encoded(edited))

    def test_bounds_and_external_pin_precede_parsing(self):
        with patch.object(library, 'json_record', side_effect=AssertionError):
            with self.assertRaises(ValueError):
                library.reopen(self.archive, self.raw, 'a' * 64)
            with patch.object(library, 'MAX_INDEX', len(self.raw) - 1), self.assertRaises(ValueError):
                self.read()
            with patch.object(library, 'MAX_BYTES', len(self.archive) - 1), self.assertRaises(ValueError):
                self.read()

    def test_failed_batch_or_media_probe_never_creates_a_destination(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name, data in [('moves', self.movements), ('plan', self.workouts), ('recipes', self.book),
                               ('a', self.media[0]), ('b', self.media[1])]:
                (root / name).write_bytes(data)
            args = SimpleNamespace(command='build', movements=root/'moves', workouts=root/'plan',
                                   recipes=[str(root/'recipes'), self.pin], out=root/'out', bundle=[root/'a'])
            with patch.object(bundle, 'probe_members', side_effect=[{}, ValueError('decode failure')]) as check:
                with self.assertRaisesRegex(ValueError, 'one ZIP'):
                    library.run(args)
                check.assert_not_called()
                args.bundle.append(root/'b')
                with self.assertRaisesRegex(ValueError, 'decode failure'):
                    library.run(args)
                self.assertEqual(check.call_count, 2)
            self.assertFalse(args.out.exists())
