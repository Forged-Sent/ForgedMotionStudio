"""Source-only checks for the exact variation union, settings and batch selection."""

from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_batch import BatchFixture
from test_consumer_bundle import KEY
from test_fns_crosswalk import audit_fixture, records
import consumer_authoring as author
import consumer_batch as batch
import consumer_decode as decode
import consumer_inventory as inventory
import consumer_recipes as recipes
import consumer_studio as studio
from exercise_variations import (CARRY, CURL, HIGH_BAR, SOURCES, SQUAT, SourceProblem, capability,
                                 catalog, validate_request)
from squat_portable import digest, encoded, json_record


class AuthoringFixture(BatchFixture):
    def setUp(self):
        super().setUp()
        self.record.update(renderer={'capture_sha256': digest(b'capture')}, tools={'recording': 'test'})
        self.prepare(3)
        self.report = audit_fixture(encoded(records()))
        self.enterContext(patch.object(author, 'crosswalk', return_value=self.report))
        self.refs = {k: dict(name='Air squat', equipment=[], family=k)
                     for k in (SQUAT, 'push-up', 'jumping-jack', 'air-squat-pause')}
        self.refs[SQUAT]['family'] = 'squat'
        self.enterContext(patch.object(author, 'research_rows', return_value=({}, self.refs)))
        self.enterContext(patch.object(inventory, 'fingerprint', return_value=dict(sha256='0' * 64)))
        self.enterContext(patch.object(inventory, 'check_local_sources'))
        self.enterContext(patch.object(inventory, 'clip_inputs', side_effect=OSError('private/path')))
        self.enterContext(patch.object(author.shutil, 'which', return_value='tool'))
        self.sources = {}
        for key, paths in [(SQUAT, ['low-arm', 'counterbalance']), (CARRY, [None])]:
            checks = [dict(arm_path=p, input_count=12, inputs_sha256=digest(encoded(p)), state='checked')
                      for p in paths]
            self.sources[key] = dict(schema=SOURCES, variation_id=key, checks=checks, missing_tools=[],
                                     capability_sha256=capability(key)['capability_sha256'])
        self.enterContext(patch.object(inventory, 'local_sources', side_effect=self.sources.get))
        # Stub the installed carry's scientific dependencies, never the request validator.
        real = inventory.studio_inputs

        def inputs(key, profile):
            if key == CARRY:
                return dict(scope='mock installation', requirements=recipes.requirements(key),
                            source=dict(builder=self.sources[key]), rights=dict(motion_license='test'))
            return real(key, profile)

        self.enterContext(patch.object(inventory, 'studio_inputs', side_effect=inputs))
        self.parent = studio.StudioReviews().roots[0] / self.record['build_id']
        self.parent.mkdir(parents=True)
        for pin, path, still in self.args.source:
            (self.parent / ('air-squat-front-' + pin[:16] + '.zip')).write_bytes(path.read_bytes())
            (self.parent / 'front-bottom.png').write_bytes(still.read_bytes())
        self.folder = self.work / 'catalog'
        self.args.command = 'build'
        self.args.out = self.folder
        self.args.diagnostic = []

    def index(self):
        raw = encoded(recipes.catalog_for(self.rows))
        return author.compile_catalog(b'movements', b'workouts', (raw, digest(raw)), [])[0]

    def request(self, index, *ids):
        return dict(schema=author.SELECTION, catalog_sha256=digest(encoded(index)),
                    films=[dict(film_id=fid, variation_id=SQUAT, movementId=KEY[0], equipment=KEY[1],
                                include_model=(i == 0)) for i, fid in enumerate(ids)])

    def prepare_export(self):
        result = author.execute(self.args)
        self.args.catalog = (self.folder, result['catalog_sha256'])
        self.args.command = 'verify'
        self.assertEqual(author.execute(self.args), result)
        self.args.command = 'export'
        self.args.out = self.out
        choice = self.work / 'choice.json'
        index = json_record((self.folder / 'catalog.json').read_bytes())
        raw = encoded(self.request(index, self.ids[0], self.ids[2]))
        choice.write_bytes(raw)
        self.args.selection = (choice, digest(raw))


class Authoring(AuthoringFixture):
    def test_union_preserves_nonresearch_profiles_and_no_alias_inherits_a_builder(self):
        before = catalog()
        index = self.index()
        rows = index['variations']
        self.assertEqual(set(rows), self.refs.keys() | {CARRY, CURL, HIGH_BAR})
        self.assertEqual([k for k, r in rows.items() if r['settings']], [SQUAT, CARRY])
        self.assertEqual(rows['air-squat-pause']['mapping'], 'unmapped')
        self.assertIsNone(rows['air-squat-pause']['profile'])
        self.assertEqual(rows['jumping-jack']['profile']['scope'], 'NOT VERIFIED')
        self.assertEqual(rows[CARRY]['status'], 'DIAGNOSTIC')
        self.assertEqual(rows[CURL]['status'], 'REVIEW_ONLY')
        self.assertEqual(rows[HIGH_BAR]['status'], 'PLANNED')
        self.assertEqual(index['slots'][KEY[0]], dict(standard=1, fourth_day=2))
        self.assertEqual(len(index['pairs']), 872)
        self.assertEqual(index['summary']['mappings'], dict(candidate=11, confirmed=0, unmapped=861))
        self.assertEqual(index['summary']['checked_settings'], 6)
        self.assertEqual(index['summary']['selectable_variations'], 1)
        self.assertEqual(index['films'][0]['renderer'], self.record['renderer'])
        self.assertEqual(index['films'][0]['contact_samples'], 241)
        self.assertEqual(index['films'][0]['media_sha256']['preview.mp4'], self.video)
        for row in rows.values():
            self.assertFalse(row['public_ready'])
            if row['profile']:
                self.assertFalse(any(row['profile']['review'].values()))
            for item in row['settings']:
                self.assertEqual(validate_request(item['request']), item['request'])
        self.assertNotIn(b'private/path', encoded(index))
        self.assertNotIn(str(self.root).encode(), encoded(index))
        self.assertEqual(catalog(), before)
        self.check.assert_not_called()

    def test_equipment_disagreement_aborts_instead_of_silently_merging(self):
        self.refs[SQUAT]['equipment'] = ['barbell']
        with self.assertRaisesRegex(ValueError, 'equipment disagree'):
            self.index()
        self.refs[SQUAT].update(equipment=[], family='carry')
        with self.assertRaisesRegex(ValueError, 'families disagree'):
            self.index()

    def test_direct_compilation_cannot_claim_rehashed_film_or_rights(self):
        for field in ('film_id', 'rights_sha256', 'source_sha256'):
            book = deepcopy(recipes.catalog_for(self.rows))
            book['recipes'][-1][field] = '0' * 64
            raw = encoded(book)
            with self.assertRaises(ValueError):
                author.compile_catalog(b'movements', b'workouts', (raw, digest(raw)), [])

    def test_cold_parent_and_missing_clip_never_count_as_checked_inputs(self):
        self.sources[SQUAT]['checks'][0].update(state='prepare', input_count=0, inputs_sha256=None)
        policy = dict(family='push', contact_profile='palm-toe-support', equipment={},
                      required_surfaces=['palm.L', 'palm.R', 'toe.L', 'toe.R'])
        with patch.object(author, 'declared_contacts', side_effect=lambda k, _: policy if k == 'push-up' else None):
            index = self.index()
        self.assertEqual(index['summary']['checked_settings'], 4)
        cold = index['variations'][SQUAT]['settings'][0]
        self.assertEqual(cold['problem'], 'prepare')
        self.assertIsNone(cold['request'])
        clip = index['variations']['push-up']['profile']
        self.assertEqual(clip['requirements'], policy)
        self.assertEqual(clip['scope'], 'NOT VERIFIED')
        self.assertFalse(clip.get('source'))

    def test_sealed_contact_pass_never_replaces_engineering_rights_or_mapping(self):
        self.args.diagnostic = [(CURL, 'review.zip', '1' * 64)]
        record = dict(archive_sha256='1' * 64, engineering='BLOCKED', contact='PASS',
                      motion_license=None, rights='pending')
        with patch.object(inventory, 'check_zip', return_value=record):
            receipt = author.execute(self.args)
        self.assertEqual(receipt['summary']['diagnostic_reviews'], 1)
        index = json_record((self.folder / 'catalog.json').read_bytes())
        row = index['variations'][CURL]
        self.assertEqual(row['profile']['diagnostics'], [record])
        self.assertEqual(row['profile']['private_export'], 'BLOCKED')
        self.assertEqual(row['mapping'], 'unmapped')
        self.assertEqual(row['settings'], [])
        self.args.command, self.args.diagnostic = 'verify', []
        self.args.catalog = (self.folder, receipt['catalog_sha256'])
        with self.assertRaisesRegex(ValueError, 'inputs'):
            author.execute(self.args)

    def test_unchanged_inputs_but_missing_run_or_decoder_is_not_selectable(self):
        first, *others = self.rows
        pin = first['source']['review_sha256']
        missing = self.parent / ('air-squat-front-' + pin[:16] + '.zip')
        missing.unlink()
        index = self.index()
        self.assertEqual(index['summary']['selectable_films'], len(others))
        self.assertEqual(index['films'][0]['problem'], 'review-missing')
        raw = encoded(self.request(index, first['film_id']))
        with self.assertRaisesRegex(ValueError, 'review-missing'):
            author.selection(raw, digest(raw), index)
        missing.write_bytes(b'changed')
        self.assertEqual(self.index()['films'][0]['problem'], 'review-changed')
        with patch.object(author.shutil, 'which', return_value=None):
            self.assertEqual(self.index()['summary']['selectable_films'], 0)
        (self.parent / 'front-bottom.png').write_bytes(b'wrong')
        self.assertEqual(self.index()['films'][-1]['problem'], 'poster-changed')

    def test_unavailable_sources_keep_requirements_and_block_only_the_affected_choices(self):
        self.sources[CARRY]['missing_tools'] = ['blender']
        self.sources[SQUAT]['checks'][1].update(state='unavailable', problem='counterbalance')
        index = self.index()
        self.assertEqual(index['summary']['checked_settings'], 2)
        self.assertEqual(index['summary']['selectable_films'], 3)
        for key, row in index['variations'].items():
            for item in row['settings']:
                self.assertEqual(bool(item['request']), item['parameters'].get('arm_path') == 'low-arm')
        with patch.object(inventory, 'check_local_sources', side_effect=SourceProblem('notices')):
            index = self.index()
            self.assertEqual(index['summary']['selectable_films'], 0)
            self.assertEqual(index['summary']['checked_settings'], 0)
            self.assertEqual(index['films'][0]['problem'], 'notices')
            self.assertEqual(index['variations'][SQUAT]['profile']['requirements'], recipes.requirements(SQUAT))

    def test_catalog_without_films_is_useful_and_grants_no_selection(self):
        self.args.recipes = None
        result = author.execute(self.args)
        self.assertEqual(result['summary']['checked_settings'], 6)
        self.assertEqual(result['summary']['catalog_films'], 0)
        self.assertFalse(result['public_ready'])

    def test_only_a_pinned_canonical_explicit_set_can_select_media(self):
        index = self.index()
        choice = self.request(index, *self.ids)
        raw = encoded(choice)
        self.assertEqual(list(author.selection(raw, digest(raw), index)), self.ids)
        with self.assertRaises(ValueError):
            author.selection(raw, '0' * 64, index)
        altered = [raw + b' ', raw.replace(b'"films":', b'"films":[],"films":'),
                   b'x' * (author.MAX_SELECTION + 1), encoded(dict(choice, schema='unknown')),
                   encoded(dict(choice, catalog_sha256='0' * 64)), encoded(dict(choice, public_ready=True))]
        items = choice['films']
        for bad in ([], items[::-1], items * 2, [None], [items[0]] * 101):
            altered.append(encoded(dict(choice, films=bad)))
        for field, value in (('film_id', '0' * 64), ('movementId', 'Bodyweight Squat'), ('equipment', 'Full Gym'),
                             ('variation_id', CARRY), ('include_model', 1), ('path', '../file'), ('approved', True)):
            bad = deepcopy(choice)
            bad['films'][-1][field] = value
            altered.append(encoded(bad))
        for data in altered:
            with self.subTest(data=data[:80]), self.assertRaises(ValueError):
                author.selection(data, digest(data), index)

    def test_selected_subset_is_a_real_reopenable_batch_with_exact_model_choices(self):
        self.prepare_export()
        result = author.execute(self.args)
        self.assertEqual(self.check.call_count, 2)
        receipt = result['batch']
        self.assertEqual(batch.verify(self.out, receipt['batch_sha256'], True), receipt)
        self.assertEqual([r['film_id'] for r in self.read()['parts'][0]['films']], self.ids[::2])
        self.assertEqual([r['include_model'] for r in self.read()['parts'][0]['films']], [True, False])
        self.assertFalse(result['public_ready'] or receipt['public_ready'])

    def test_unselected_changes_stale_catalog_and_edited_page_abort_before_batch(self):
        self.prepare_export()
        for path in (self.folder / 'catalog.json', self.folder / 'index.html', self.args.selection[0],
                     self.parent / ('air-squat-front-' + self.rows[1]['source']['review_sha256'][:16] + '.zip')):
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError):
                author.execute(self.args)
            path.write_bytes(original)
        extra = self.folder / 'extra.txt'
        extra.write_bytes(b'x')
        with self.assertRaises(ValueError):
            author.execute(self.args)
        extra.unlink()
        self.refs[SQUAT]['name'] = 'A revision'
        with self.assertRaises(ValueError):
            author.execute(self.args)
        self.assertFalse(self.out.exists())
        self.check.assert_not_called()

    def test_timeline_or_policy_withdrawal_vetoes_the_whole_book(self):
        self.prepare_export()
        for registry in (decode.TIMELINES, recipes.CONTACT_CHECKS):
            with patch.dict(registry, {}, clear=True), self.assertRaises(ValueError):
                author.execute(self.args)
        self.check.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_changed_files_during_export_reach_the_existing_batch_preflight(self):
        self.prepare_export()
        exporter = batch.export_book

        def race(*args):
            (self.parent / 'front-bottom.png').write_bytes(b'wrong')
            return exporter(*args)

        with patch.object(batch, 'export_book', side_effect=race), self.assertRaisesRegex(ValueError, 'poster-changed'):
            author.execute(self.args)
        self.check.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_interrupted_catalog_write_has_no_partial_destination_or_overwrite(self):
        with patch.object(batch, 'write', side_effect=[None, OSError('interrupted')]), self.assertRaises(OSError):
            author.execute(self.args)
        self.assertFalse(self.folder.exists())
        author.execute(self.args)
        with self.assertRaises(ValueError):
            author.execute(self.args)
