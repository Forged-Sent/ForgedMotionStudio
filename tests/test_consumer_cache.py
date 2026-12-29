"""Plain-file installation and exact app row selection, without app data or a decoder."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_batch import BatchFixture
import consumer_batch as batch
import consumer_bundle as bundle
import consumer_cache as cache
import consumer_decode as decode
import consumer_library as library
import consumer_recipes as recipes
import consumer_source as source
from fns_crosswalk import BODYWEIGHT, DUMBBELLS, SETUPS
from squat_portable import digest, encoded, json_record


class CacheTests(BatchFixture):
    def setUp(self):
        super().setUp()
        lookup = library.project.return_value
        # Same labels at adjacent positions. Never use the label for matching.
        lookup['days'][0]['exercises'] = ['Pause Squat', 'Goblet Squat', 'Farmer Carry', 'Push-Up']
        lookup['movements'] = {
            key: {setup: ['Bodyweight Squat', 'none'] for setup in SETUPS}
            for key in lookup['days'][0]['exercises']}
        lookup['movements']['Farmer Carry'][DUMBBELLS] = ['Dumbbell Farmer Carry', 'required']
        lookup['movements']['Farmer Carry'][BODYWEIGHT] = ['Loaded Backpack Carry', 'required']
        for setup in SETUPS:
            lookup['movements']['Push-Up'][setup] = ['Push-Up', 'none']
        library.LOOKUP_SHA256 = digest(encoded(lookup))
        self.args.limit_bytes = self.one_size()
        self.folder = self.work / 'cache'
        self.row = dict(schema=cache.ROW, program='Forged', day=1, position=1, fourthDay=False,
                        movementId='Goblet Squat', equipment=BODYWEIGHT, movements_sha256=library.MOVEMENTS_SHA256,
                        workouts_sha256=library.WORKOUTS_SHA256)

    def installed(self):
        self.batch_pin = batch.export(self.args)['batch_sha256']
        self.result = cache.install(self.out, self.batch_pin, self.folder)
        self.pin = self.result['cache_sha256']
        return cache.OfflineCache(self.folder, self.pin)

    def test_no_models_zip_or_html_are_needed_and_the_install_is_partition_independent(self):
        reader = self.installed()
        self.assertEqual(reader.verify(), {k: v for k, v in self.result.items() if k != 'batch_sha256'})
        self.assertEqual(reader.verify(True)['probes'], dict.fromkeys(self.ids, self.proof))
        self.assertFalse(any(reader.verify()['review'].values()))
        self.assertEqual(self.result['bytes'], sum(p.stat().st_size for p in self.folder.rglob('*') if p.is_file()))
        self.assertEqual(len(self.read()['parts']), 3)
        self.args.limit_bytes, self.args.all_models = bundle.MAX_BYTES, True
        self.args.out = self.work / 'with-models'
        other = batch.export(self.args)
        self.assertEqual((other['models'], other['parts']), (3, 1))
        second = self.work / 'second'
        self.assertEqual(cache.install(self.args.out, other['batch_sha256'], second)['cache_sha256'], self.pin)
        expected = {'cache.json'} | {fid + '/' + name for fid in self.ids for name in cache.FILES}
        for root in [self.folder, second]:
            self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}, expected)
            for path in expected:
                self.assertEqual((root / path).read_bytes(), (self.folder / path).read_bytes())
        for fid in self.ids:
            match, files = reader.open_film(self.row, fid)
            self.assertEqual((match['decision'], match['selection']['slot']), ('TECHNICAL_PREVIEW', 2))
            self.assertEqual(match['selection']['library_sha256'], self.result['library_sha256'])
            film = match['film']
            self.assertEqual(film['files'][0]['role'], 'video')
            self.assertFalse(film['public_ready'])
            self.assertEqual(film['technique_review'], 'pending')
            self.assertTrue(film['development_only'])
            self.assertNotIn('model.glb', files)
            self.assertEqual(json_record(files['manifest.json'])['source']['files_sha256']['model.glb'],
                             digest(self.assets['model.glb']))
            for m in film['files']:
                folder, path = m['path'].split('/', 1)
                self.assertEqual((folder, digest(files[path]), len(files[path])), (fid, m['sha256'], m['bytes']))
                self.assertEqual(files[path], (self.folder / m['path']).read_bytes())

    def test_choices_text_and_blockers_never_return_media_or_choose_a_default(self):
        self.prepare(1)
        reader = self.installed()
        choices = reader.resolve(self.row)
        self.assertEqual(choices['decision'], 'CHOOSE_FILM')
        self.assertEqual([item['film_id'] for item in choices['choices']], self.ids)
        self.assertNotIn(b'preview.mp4', encoded(choices))
        for pos, key, setup, reason in [
            (0, 'Pause Squat', BODYWEIGHT, 'UNMAPPED'), (1, 'Goblet Squat', DUMBBELLS, 'UNMAPPED'),
            (2, 'Farmer Carry', DUMBBELLS, 'DIAGNOSTIC'), (2, 'Farmer Carry', BODYWEIGHT, 'UNMAPPED'),
            (3, 'Push-Up', BODYWEIGHT, 'DIAGNOSTIC')]:
            row = dict(self.row, position=pos, movementId=key, equipment=setup)
            result = reader.resolve(row)
            self.assertEqual((result['decision'], result['reason']), ('TEXT_ONLY', reason))
            self.assertFalse({'film', 'choices', 'selection', 'files'} & result.keys())
            with self.assertRaises(ValueError):
                reader.open_film(row, self.ids[0])
        with self.assertRaises(ValueError):
            reader.open_film(self.row, None)
        with self.assertRaises(ValueError):
            reader.open_film(self.row, self.ids[0][:16])

    def test_strict_plan_revisions_position_types_inactive_and_legacy_rows(self):
        reader = self.installed()
        optional = dict(self.row, day=2, position=0)
        self.assertEqual(reader.resolve(dict(optional, fourthDay=True), self.ids[0])['selection']['slot'], 1)
        for other in [optional, dict(optional, day=3, fourthDay=True),
                      *[{k: v for k, v in self.row.items() if k != field} for field in self.row],
                      *(dict(self.row, **change) for change in [
                          dict(schema='fms-fns-row/2'), dict(program='Other'), dict(position=True),
                          dict(position=1.0), dict(position=0), dict(position=4), dict(position=-1), dict(day=0),
                          dict(day=True), dict(fourthDay=1), dict(day=4), dict(movementId='Bodyweight Squat'),
                          dict(equipment='bodyweight only'), dict(equipment=BODYWEIGHT + ' '), dict(equipment=None),
                          dict(workouts_sha256='f'*64), dict(movements_sha256='0'*64), dict(approved=True),
                          dict(displayName='Bodyweight Squat'), dict(slot=2), dict(session='earlier')])]:
            for film in (None, self.ids[0]):
                with self.subTest(other=other, film=film), self.assertRaises(ValueError):
                    reader.resolve(other, film)

    def test_after_open_only_the_checked_snapshot_can_play(self):
        reader = self.installed()
        receipt = reader.verify()
        receipt['review']['movement_approved'] = True
        self.assertFalse(any(reader.resolve(self.row)['review'].values()))
        self.assertEqual(reader.verify()['cache_sha256'], self.pin)
        match, files = reader.open_film(self.row, self.ids[0])
        match['film']['review']['public_ready'] = True
        match['selection']['binding']['mapping'] = 'confirmed'
        match['row']['position'] = 0
        files.clear()
        (self.folder / self.ids[0] / 'preview.mp4').write_bytes(b'replaced')
        other, media = reader.open_film(self.row, self.ids[0])
        self.assertEqual(media['preview.mp4'], self.assets['preview.mp4'])
        self.assertEqual(other['film']['binding']['mapping'], 'candidate')
        self.assertFalse(other['film']['review']['public_ready'])
        with self.assertRaises(ValueError):
            cache.OfflineCache(self.folder, self.pin)

    def test_every_missing_or_changed_unselected_member_and_extra_file_refused(self):
        self.installed()
        folder = self.folder / self.ids[-1]
        for name in sorted(cache.FILES):
            path = folder / name
            raw = path.read_bytes()
            path.unlink()
            with self.subTest(name=name), self.assertRaises(ValueError):
                cache.OfflineCache(self.folder, self.pin)
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with self.subTest(name=name), self.assertRaises(ValueError):
                cache.OfflineCache(self.folder, self.pin)
            path.write_bytes(raw)
        for path in [folder / 'model.glb', folder / 'licenses/extra', self.folder / 'index.html']:
            path.write_bytes(b'extra')
            with self.assertRaises(ValueError):
                cache.OfflineCache(self.folder, self.pin)
            path.unlink()
        with patch.object(source, 'STUDIES', {}), self.assertRaises(ValueError):
            cache.OfflineCache(self.folder, self.pin)
        with patch.dict(decode.TIMELINES, {}, clear=True), self.assertRaises(ValueError):
            cache.OfflineCache(self.folder, self.pin)

    def test_rehashed_catalog_cannot_change_the_plan_paths_policy_or_film(self):
        self.installed()
        path = self.folder / 'cache.json'
        original = json_record(path.read_bytes())
        for keys, value in [
            (('schema',), 'fms-consumer-cache/2'), (('technique_review',), 'approved'),
            (('program',), 'Other'), (('development_only',), False), (('public_ready',), True),
            (('library_sha256',), 'a'*64), (('workouts_sha256',), 'b'*64),
            (('lookup', 'days', 0, 'exercises', 0), 'Goblet Squat'),
            (('candidates', 0, 'mapping'), 'confirmed'), (('films', 0, 'film_id'), '../redirect'),
            (('films', 0, 'film_id'), self.ids[-1]), (('films', 0, 'status'), 'APPROVED'),
            (('films', 1, 'files', 0, 'path'), '../preview.mp4'), (('films', 2, 'files', 0, 'bytes'), True),
            (('films', 2, 'rights_sha256'), 'a'*64), (('films', 2, 'decoded_sha256'), 'c'*64),
            (('films', 0, 'source_sha256'), '0'*64), (('films', 0, 'binding', 'equipment'), DUMBBELLS),
            *[(('films', 0, 'review', gate), True) for gate in recipes.human_gates()],
            *[(('review', gate), True) for gate in recipes.human_gates()]]:
            changed = deepcopy(original)
            item = changed
            for key in keys[:-1]:
                item = item[key]
            item[keys[-1]] = value
            raw = encoded(changed)
            path.write_bytes(raw)
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                cache.OfflineCache(self.folder, digest(raw))

    def test_exact_size_budget_and_oversized_catalog_fail_closed(self):
        self.installed()
        size = 3 * (self.one_size() - batch.ZIP_END) + batch.ZIP_END
        with patch.object(cache, 'MAX_BYTES', size):
            cache.OfflineCache(self.folder, self.pin)
        with patch.object(cache, 'MAX_BYTES', size - 1):
            with self.assertRaises(ValueError):
                cache.OfflineCache(self.folder, self.pin)
            with self.assertRaises(ValueError):
                cache.install(self.out, self.batch_pin, self.work / 'over')
            self.assertFalse((self.work / 'over').exists())
        with patch.object(cache, 'MAX_INDEX', 128), self.assertRaises(ValueError):
            cache.OfflineCache(self.folder, self.pin)

    def test_no_overwrite_or_partial_install_after_late_failure(self):
        self.installed()
        for path in (self.folder, self.out / 'new', self.root / 'outside'):
            with self.assertRaises(ValueError):
                cache.install(self.out, self.batch_pin, path)
        before = set(self.work.iterdir())
        target = self.work / 'interrupted'
        with patch.object(cache, 'reopen', side_effect=ValueError('late rejection')), self.assertRaises(ValueError):
            cache.install(self.out, self.batch_pin, target)
        self.assertEqual(set(self.work.iterdir()), before)
        (self.out / 'part-003' / 'preview.html').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            cache.install(self.out, self.batch_pin, target)
        self.assertFalse(target.exists())
        cache.OfflineCache(self.folder, self.pin)

    def test_exact_page_requires_the_same_row_pin_and_source(self):
        self.installed()
        row = self.work / 'row.json'
        row.write_bytes(encoded(self.row))
        page = self.work / 'slot.html'
        args = SimpleNamespace(command='resolve', folder=self.folder, cache_sha256=self.pin, row=row,
                               film_id=self.ids[0], write_preview=page, preview=None)
        match = cache.run(args)
        self.assertEqual(match['preview']['player_sha256'], digest(page.read_bytes()))
        args.preview, args.write_preview = page, None
        self.assertEqual(cache.run(args), match)
        row.write_bytes(encoded(dict(self.row, day=2, position=0, fourthDay=True)))
        with self.assertRaises(ValueError):
            cache.run(args)
        args.preview, args.write_preview = None, self.folder / 'other.html'
        with self.assertRaises(ValueError):
            cache.run(args)
        args.write_preview, args.film_id = self.work / 'other.html', None
        with self.assertRaises(ValueError):
            cache.run(args)
        self.assertFalse(args.write_preview.exists())

    def test_cli_refuses_duplicate_row_fields_and_repeated_options_without_a_path(self):
        self.installed()
        row = self.work / 'request.json'
        row.write_bytes(b'{"position":0,' + encoded(self.row)[1:])
        argv = ['consumer_cache.py', 'resolve', str(self.folder), '--cache-sha256', self.pin, '--row', str(row)]
        for extra in [[], ['--row', str(row)], ['--film-id', self.ids[0], '--film-id', self.ids[1]]]:
            output = StringIO()
            with patch.object(sys, 'argv', argv + extra), redirect_stdout(output), self.assertRaises(SystemExit):
                cache.main()
            result = json_record(output.getvalue())
            self.assertEqual((result['integrity'], result['decision']), ('NOT VERIFIED', 'TEXT_ONLY'))
            self.assertFalse(result['public_ready'])
            self.assertNotIn(str(row), output.getvalue())


if __name__ == '__main__':
    unittest.main()
