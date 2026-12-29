"""Research provenance and diagnostic intake must never authorize generation."""

from copy import deepcopy
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import add_exercise as intake
import exercise_research_sources as sources
import motion_clips
from exercise_research import DATA, research_index
from exercise_variations import SQUAT, catalog, request_for, validate_request


class RecipePreflightTests(unittest.TestCase):
    def test_batch_source_gate_rejects_missing_and_corrupt_glb_bytes(self):
        import exercise_factory_batch as factory

        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        source = root / 'source.glb'
        original_reader = motion_clips.pinned_glb
        with patch.object(motion_clips, 'pinned_glb',
                          side_effect=lambda _path, sha: original_reader(source, sha)), \
                patch.object(intake, 'ROOT', root):
            for state in ('unreadable', 'invalid'):
                with self.subTest(state=state), redirect_stdout(StringIO()) as stdout, \
                        redirect_stderr(StringIO()) as stderr:
                    if state == 'invalid':
                        source.write_bytes(b'glTF corrupt fixture')
                    self.assertEqual(factory.main(['prepare-batch', 'test', 'push-up', '--dry-run']), 1)
                    row, = json.loads(stdout.getvalue())['rows']
                    self.assertEqual((row['status'], row['phase']), ('error', 'source'))
                    self.assertIn(f'Motion source pack {state}', stderr.getvalue())
                    self.assertFalse((root / 'outputs' / 'factory29-test').exists())

    def test_batch_without_family_flag_replays_legacy_receipt(self):
        record = dict(schema=intake.SCHEMA, normalized_sha256='a' * 64)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        path = root / 'add-exercise.json'
        path.write_bytes(intake.encoded(record) + b'\n')
        with patch.object(sys, 'argv', ['add_exercise.py', 'prepare-batch', 'test', 'push-up']), \
                patch.object(intake, 'recipe', return_value=record), \
                patch.object(intake, 'folder', return_value=root), \
                redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()):
            self.assertEqual(intake.main(), 0)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report['schema'], 'fms-add-exercise-batch/1')
        self.assertEqual(report['rows'][0]['status'], 'reused')

    def test_cli_lists_exact_diagnostic_choices_and_rejects_an_alias_before_preparation(self):
        with patch.object(sys, 'argv', ['add_exercise.py', 'list']), \
                patch.object(intake, 'recipe') as recipe, redirect_stdout(StringIO()) as stdout:
            self.assertEqual(intake.main(), 0)
            recipe.assert_not_called()
        report = json.loads(stdout.getvalue())
        self.assertEqual(report['source_status'], 'unchecked')
        self.assertIs(report['validated_export'], False)
        self.assertIs(report['public_ready'], False)
        self.assertEqual([(row['variation_id'], row['clip'], row['contact'], row['grip'])
                          for row in report['choices']], [
            ('jumping-jack', 'Jumping Jacks', 'stance-flight', 'no-hand-load'),
            ('push-up', 'Pushup', 'palm-toe-support', 'palm-support'),
        ])
        self.assertTrue(all(row['generation_state'] == 'diagnostic' and row['equipment'] == []
                            for row in report['choices']))
        with patch.object(sys, 'argv', ['add_exercise.py', 'prepare-batch', 'new', 'push-up', 'Pushup']), \
                patch.object(intake, 'recipe') as recipe, redirect_stderr(StringIO()) as stderr:
            with self.assertRaises(SystemExit) as error:
                intake.main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn("invalid choice: 'Pushup'", stderr.getvalue())
            recipe.assert_not_called()

    def test_missing_contacts_stop_before_source_lookup(self):
        with patch.dict(motion_clips.CONTACTS, {'palm-toe-support': ()}), \
                patch.object(motion_clips, 'references') as references:
            with self.assertRaisesRegex(ValueError, 'required surfaces for push-up'):
                motion_clips.candidate('push-up')
            references.assert_not_called()

    def test_source_and_rights_failures_identify_the_input(self):
        for error, state in [(FileNotFoundError('private path'), 'unreadable'),
                             (ValueError('Unexpected bytes'), 'invalid')]:
            with self.subTest(state=state), patch.object(motion_clips, 'pinned', side_effect=error), \
                    patch.object(motion_clips, 'pinned_glb') as glb:
                with self.assertRaisesRegex(ValueError, f'Source rights notice {state}'):
                    motion_clips.open_pack(motion_clips.ADDON)
                glb.assert_not_called()
            with self.subTest(state=state), patch.object(motion_clips, 'pinned'), \
                    patch.object(motion_clips, 'pinned_glb', side_effect=error):
                with self.assertRaisesRegex(ValueError, f'Motion source pack {state}'):
                    motion_clips.open_pack(motion_clips.ADDON)

    def test_prepare_reports_failed_preflight_without_writing_a_receipt(self):
        with TemporaryDirectory() as tmp, patch.object(intake, 'folder', return_value=Path(tmp) / 'new'), \
                patch.object(intake, 'recipe', side_effect=ValueError('Missing required surfaces')), \
                patch.object(sys, 'argv', ['add_exercise.py', 'prepare', 'new', 'push-up']), \
                redirect_stderr(StringIO()) as stderr:
            self.assertEqual(intake.main(), 1)
            self.assertIn('push-up: recipe preparation failed: Missing required surfaces', stderr.getvalue())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_check_reports_rejected_evidence_without_reporting_integrity_pass(self):
        args = ['add_exercise.py', 'check', 'new', 'push-up', '--review', 'review',
                '--sha256', 'a' * 64, '--native', 'native', '--native-sha256', 'b' * 64]
        for error in (ValueError('Review ZIP fingerprint differs'), PermissionError('Evidence unavailable')):
            with self.subTest(error=error), patch.object(sys, 'argv', args), \
                    patch.object(intake, 'assess', side_effect=error), \
                    redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()) as stderr:
                self.assertEqual(intake.main(), 1)
                self.assertEqual(stdout.getvalue(), '')
                self.assertIn(f'push-up: evidence check failed: {error}', stderr.getvalue())


class ExerciseIntakeTests(unittest.TestCase):
    def test_rigid_seam_bound_distinguishes_translation_rotation_and_pose(self):
        points = [[0., 0., 0.], [0., 1., 0.], [0., 2., 0.]]
        aligned = [[3., 3., 0.], [4., 3., 0.], [5., 3., 0.]]
        for other in [points, aligned]:
            row = intake.loop_witness(points, other)
            self.assertEqual(row['rigid_seam_lower_bound_m'], 0.)
            self.assertNotEqual(*row['vertices'])
        aligned[-1][0] += .08
        self.assertAlmostEqual(intake.loop_witness(points, aligned)['rigid_seam_lower_bound_m'], .04)
        for other in (points[:2], [[float('nan'), 0., 1.]] * 3, [[1., 0.]] * 3):
            with self.assertRaises(ValueError):
                intake.loop_witness(points, other)

    def test_endpoint_witness_uses_plan_times_and_exact_surface_bytes(self):
        import struct
        with TemporaryDirectory() as tmp, patch.object(intake, 'ROOT', Path(tmp)):
            path = Path(tmp) / 'source-plan.json'
            rows = []
            for index, length in enumerate([1., 1.5]):
                surface = path.with_name(f'source-sample-{index}-surface.f32')
                data = struct.pack('<6f', 0., 0., 0., length, 0., 0.)
                surface.write_bytes(data)
                rows.append(dict(time=index * 37 / 24, surface=surface.name, vertices=2,
                                 sha256=sha256(data).hexdigest()))

            def measure():
                raw = intake.encoded(dict(samples=rows, duration_s=1.5416666269302368, fps=24))
                path.write_bytes(raw)
                record = dict(path=path.name, sha256=sha256(raw).hexdigest())
                return intake.endpoint_evidence(path.parent, path.name, record)

            self.assertEqual(measure()['rigid_seam_lower_bound_m'], .25)
            rows[-1]['time'] = 1.5416666269302368
            with self.assertRaisesRegex(ValueError, 'endpoints'):
                measure()
            rows[-1]['time'] = 37 / 24
            surface.write_bytes(b'\0' * len(data))
            with self.assertRaisesRegex(ValueError, 'surface'):
                measure()

    @classmethod
    def setUpClass(cls):
        cls.index = research_index()
        cls.refs = sources.provenance(cls.index)
        cls.recipes = {key: intake.recipe(key) for key in motion_clips.PROFILES}

    def test_exact_provenance_without_third_party_media(self):
        refs = json.loads((DATA / 'references.json').read_bytes())
        actual = {r['id']: r for r in refs if r['owner_type'] == 'variation'}
        self.assertEqual(self.refs.keys(), actual.keys())
        self.assertEqual(len(self.refs), 170)
        self.assertEqual(len({r['source_id'] for r in self.refs.values()}), 147)
        for rid, row in self.refs.items():
            original = actual[rid]
            self.assertEqual(row['owner_id'], original['owner_id'])
            self.assertEqual(row['organization'], original['organization'])
            self.assertEqual(row['view'], original['view'] if original['visual_inspected'] else None)
            self.assertFalse(row.keys() & {'media_url', 'source_url', 'local_path', 'preview_path', 'action'})
        for field, value in [('owner_type', 'grip'), ('owner_id', 'jumping-jack'),
                             ('rights', 'CC0-1.0'), ('source_url', 'unrelated'), ('visual_inspected', False)]:
            altered = deepcopy({r['id']: r for r in refs})
            altered['ref.543f04ef593d'][field] = value
            with self.subTest(field=field), patch.object(sources, 'indexed', side_effect=[
                    altered, sources.indexed((DATA / 'sources.json').read_bytes()),
                    sources.indexed((DATA / 'local-media.json').read_bytes(), 'reference_id')]), self.assertRaises(ValueError):
                sources.provenance(self.index)

    def test_exact_motion_join_and_immutable_normalization(self):
        before = catalog()
        data = sources.with_sources(self.index)
        self.assertEqual(data['variations'], self.index['variations'])
        motions = {m['variation_id']: m for m in data['motions']}
        self.assertEqual(motions.keys(), {'jumping-jack', 'push-up'})
        cases = [
            ('jumping-jack', 'Jumping Jacks', 40, 31, ['sole.L', 'sole.R'],
             '38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c'),
            ('push-up', 'Pushup', 50, 38, ['palm.L', 'palm.R', 'toe.L', 'toe.R'],
             'a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca'),
        ]
        for key, name, index, frames, surfaces, normalized in cases:
            row, request = motions[key], self.recipes[key]
            self.assertEqual((row['clip'], row['index'], row['surfaces']), (name, index, surfaces))
            self.assertEqual(row['reference_evidence'], request['source']['evidence'])
            self.assertEqual((request['frames'], request['normalized_sha256']), (frames, normalized))
            self.assertEqual((row['source_sha256'], row['notice_sha256'], row['license']),
                             (motion_clips.ADDON.sha256, motion_clips.NOTICE_SHA, 'CC0-1.0'))
            self.assertEqual(row['generation_state'], 'diagnostic')
            self.assertIs(row['movement_approved'], False)
            self.assertIs(request['public_ready'], False)
            self.assertIs(request['validated_export'], False)
            self.assertEqual(request['human_review'], dict(movement='pending', appearance='pending'))
            self.assertNotIn('action', row)
            valid = request_for(SQUAT, {'arm_path': 'low-arm', 'duration_s': 3})
            for data in (request, row, dict(valid, variation_id=key)):
                with self.assertRaises(ValueError):
                    validate_request(data)
        self.assertEqual(before, catalog())

    def test_source_loss_does_not_drop_references_or_disclose_paths(self):
        for error in [ImportError('private tool'), OSError('private path'), ValueError('wrong rights')]:
            with patch.object(intake, 'open_pack', side_effect=error):
                data = sources.with_sources(self.index)
            self.assertIsNone(data['motions'])
            self.assertEqual(data['references'], self.refs)
            self.assertNotIn(str(error), json.dumps(data))

    def test_wrong_family_and_ambiguous_reverse_mapping(self):
        key = 'jumping-jack'
        profile = motion_clips.PROFILES[key]
        with patch.dict(motion_clips.PROFILES, {key: replace(profile, family='push')}), \
                self.assertRaisesRegex(ValueError, 'family'):
            intake.source(key, self.index, self.refs, {})
        for legacy in [True, False]:
            raw = json.loads(intake.LIBRARY_PATH.read_bytes())
            alias = dict(next(a for a in raw['assets'] if a['id'] == profile.asset), id='motion/cc0/second-id')
            if legacy:
                alias['file'] += '#' + alias.pop('clip')
            raw['assets'].append(alias)
            with self.subTest(legacy=legacy), patch.object(intake, 'LIBRARY_PATH') as path, \
                    self.assertRaisesRegex(ValueError, 'ambiguous'):
                path.read_bytes.return_value = json.dumps(raw).encode()
                intake.source(key, self.index, self.refs, {})

    def test_registry_and_catalog_cannot_promote_or_reclassify_a_clip(self):
        read = Path.read_bytes
        for asset_id, changes in [
            ('motion/cc0/pack-index', {'license': 'private'}),
            ('motion/cc0/pack-index', {'commercial_use': False}),
            ('motion/cc0/pack-index', {'source': 'Unverified replacement pack'}),
            ('motion/cc0/pushup', {'commercial_use': False}),
            ('motion/cc0/pushup', {'generation_state': 'validated export'}),
            ('motion/cc0/pushup', {'source': 'Different animation supplier'}),
            ('motion/cc0/pushup', {'license_note': 'No derivatives'}),
            ('motion/cc0/pushup', {'movement_approved': True}),
        ]:
            raw = json.loads(read(intake.LIBRARY_PATH))
            next(a for a in raw['assets'] if a['id'] == asset_id).update(changes)
            # Emulate the same edited registry in both the asset library and byte checker.
            data = json.dumps(raw).encode()
            with self.subTest(asset=asset_id, changes=changes), patch.object(Path, 'read_bytes',
                    lambda p: data if p == intake.LIBRARY_PATH else read(p)), \
                    patch.object(Path, 'read_text', return_value=data.decode()):
                with self.assertRaises(ValueError):
                    motion_clips.candidate('push-up')
                with self.assertRaises(ValueError):
                    intake.source('push-up', self.index, self.refs, {})

        for changes in [{'validated_export': True}, {'family': 'jumping-jack'}, {'full_cycle_reviewed': True},
                        {'full_cycle_verified': True}, {'capability_sha256': 'a' * 64},
                        {'reference_status': 'approved'}, {'missing_evidence': []}, {'reference_ids': []}]:
            variations = json.loads(read(intake.CATALOG))
            next(v for v in variations if v['id'] == 'push-up').update(changes)
            families = DATA / 'exercise-families.json'
            groups = json.loads(read(families))
            if 'family' in changes:
                next(g for g in groups if g['id'] == 'push-up')['variation_ids'].remove('push-up')
                next(g for g in groups if g['id'] == changes['family'])['variation_ids'].append('push-up')
            altered = {intake.CATALOG: json.dumps(variations).encode(), families: json.dumps(groups).encode()}
            with self.subTest(changes=changes), patch.object(Path, 'read_bytes',
                    lambda p: altered[p] if p in altered else read(p)):
                with self.assertRaises(ValueError):
                    motion_clips.candidate('push-up')
                with self.assertRaises(ValueError):
                    intake.source('push-up', research_index(), self.refs, {})

    def test_gate_summary_is_read_from_the_exact_checked_report(self):
        path = intake.ROOT / 'outputs' / 'example' / 'geometry.json'
        raw = intake.encoded(dict(mpfb_contact=False))
        expected = dict(path='outputs/example/geometry.json', sha256=sha256(raw).hexdigest())
        with patch.object(Path, 'read_bytes', side_effect=[raw, b'{"mpfb_contact":true}']) as reader:
            self.assertIs(intake.checked_report(path, expected)['mpfb_contact'], False)
            reader.assert_called_once()
            with self.assertRaisesRegex(ValueError, 'sha256'):
                intake.checked_report(path, expected)

    def test_inventory_cannot_accept_unchecked_assets_outside_the_two_profiles(self):
        raw = intake.LIBRARY_PATH.read_bytes()
        for name, changes in [('Walk', {'license': 'restricted'}), ('Walk', {'commercial_use': False}),
                              ('Crawl', {'rig': 'other'}), ('Meditate', {'source': 'Another source'}),
                              ('Sprint', {'public_ready': True}), ('Jog', {'clip': 'Unknown'}),
                              ('Jog', 'alias'), ('Walk', 'legacy'), ('Crawl', 'delete')]:
            registry = json.loads(raw)
            assets = registry['assets']
            row = next(a for a in assets if a.get('clip') == name)
            if changes == 'delete':
                assets.remove(row)
            elif isinstance(changes, str):
                alias = dict(row, id='motion/cc0/alternate')
                if changes == 'legacy':
                    alias['file'] += '#' + alias.pop('clip')
                assets.insert(0, alias)
            else:
                row.update(changes)
            with self.subTest(clip=name, changes=changes), TemporaryDirectory() as tmp:
                read = Path.read_bytes
                with patch.object(Path, 'read_bytes', lambda p:
                        intake.encoded(registry) if p == intake.LIBRARY_PATH else read(p)), patch.object(
                        motion_clips, 'OUTPUT', Path(tmp)), patch.object(motion_clips, 'open_pack',
                        side_effect=AssertionError('Sampling before validating asset rows')), self.assertRaises(ValueError):
                    motion_clips.inventory('negative')
                self.assertFalse((Path(tmp) / 'negative').exists())

    def test_direct_source_and_studio_reject_conflicting_evidence(self):
        read = Path.read_bytes
        for file, key, changes in [
                ('exercise-families', 'jumping-jack', {'variation_ids': ['jumping-jack', 'push-up']}),
                ('exercise-families', 'jumping-jack', {'reference_status': 'approved'}),
                ('grip-archetypes', 'palm-support', {'reference_status': 'human-approved'}),
                ('exercise-variations', 'incline-push-up', {'validated_export': True}),
                ('exercise-variations', 'incline-push-up', {'grip_id': 'no-hand-load'}),
                ('references', 'ref.543f04ef593d', {'source_id': 'unrelated'}),
                ('references', 'ref.543f04ef593d', {'organization': 'Unrelated'}),
                ('references', 'ref.543f04ef593d', {'organization': 'StrengthLog / Other'}),
                ('references', 'ref.543f04ef593d', {'local_sha256': 'a' * 64}),
                ('references', 'ref.543f04ef593d', {'reference_status': 'complete'}),
                ('references', 'ref.543f04ef593d', {'human_approved': True}),
                ('references', 'ref.543f04ef593d', {'rights': 'CC0-1.0'}),
                ('references', 'ref.543f04ef593d', {'full_cycle_verified': True}),
                ('references', 'ref.543f04ef593d', {'media_url': 'different'}),
                ('references', 'ref.8947c4a1f892', {'visual_inspected': True, 'view': 'front'})]:
            path = DATA / (file + '.json')
            rows = {r['id']: r for r in json.loads(read(path))}
            rows[key].update(changes)
            if changes.get('visual_inspected'):
                # The aggregate still reports 38. A link alone cannot establish a visual.
                rows['ref.543f04ef593d']['visual_inspected'] = False
            changed = intake.encoded(list(rows.values()))
            with self.subTest(file=file, key=key, changes=changes), patch.object(Path, 'read_bytes',
                    lambda p: changed if p == path else read(p)):
                with self.assertRaises(ValueError):
                    motion_clips.candidate('push-up')
                with self.assertRaises(ValueError):
                    sources.with_sources(research_index())

    def test_coverage_cannot_promote_or_change_research_counts(self):
        path = DATA / 'coverage.json'
        read = Path.read_bytes
        for field, value in [('human_approved', False), ('complete_variations', 139), ('partial_variations', 0)]:
            raw = json.loads(read(path))
            raw[field] = value
            with self.subTest(field=field), patch.object(Path, 'read_bytes',
                    lambda p: intake.encoded(raw) if p == path else read(p)), self.assertRaises(ValueError):
                research_index()

    def test_selected_source_binds_same_evidence_as_developer_recipe(self):
        for key, recipe in self.recipes.items():
            _, receipt = motion_clips.selected(motion_clips.candidate(key))
            self.assertEqual(receipt['reference_evidence'], recipe['source']['evidence'])

    def test_reject_recipe_substitution_before_reading_an_export(self):
        expected = self.recipes['push-up']
        with TemporaryDirectory() as tmp, patch.object(intake, 'recipe', return_value=expected):
            out, review, native = [Path(tmp) / name / 'push-up' for name in ('out', 'review', 'native')]
            out.mkdir(parents=True)
            for change in [
                    {'source': self.recipes['jumping-jack']['source']}, {'validated_export': True},
                    {'public_ready': 0}, {'action': 'generate'}, {'retarget': 'PASS'},
                    {'human_review': {'movement': 'approved', 'appearance': 'approved'}},
                    {'source': dict(expected['source'], license='MIT')},
                    {'source': dict(expected['source'], notice={'sha256': '0' * 64})},
                    {'source': dict(expected['source'], evidence={})},
                    {'normalized_sha256': 'f' * 64}]:
                with self.subTest(field=list(change)), self.assertRaisesRegex(ValueError, 'recipe differs'):
                    (out / 'add-exercise.json').write_bytes(intake.encoded({**expected, **change}) + b'\n')
                    intake.assess(out, review, 'a' * 64, native, 'b' * 64)
            for name in ['pushup', 'Pushup', 'air-squat', 'incline-push-up', '../push-up']:
                with self.assertRaises(ValueError):
                    intake.folder('legal-run', name)
            with self.assertRaises(ValueError):
                intake.folder('../bad', 'push-up')

    def test_pinned_assessment_cannot_follow_another_id_or_override_a_gate(self):
        request = self.recipes['jumping-jack']
        target = 'a' * 64
        valid = dict(schema=intake.ASSESSMENT, request=request, engineering='BLOCKED', integrity='PASS',
                     validated_export=False, human_review=request['human_review'], public_ready=False,
                     gates={'source_blender': 'FAIL', 'rotation_control': 'PASS'},
                     export={'outputs': {'glb': {'sha256': target}}})
        with TemporaryDirectory() as tmp, patch.object(intake, 'folder', return_value=Path(tmp)):
            path = Path(tmp) / 'assessment.json'
            for changes in [{}, {'engineering': 'PASS'}, {'validated_export': True},
                            {'request': self.recipes['push-up']}, {'human_review': {}}, {'public_ready': 0}]:
                raw = intake.encoded({**valid, **changes})
                path.write_bytes(raw)
                with patch.dict(sources.STUDIES, {'jumping-jack': ('test', sha256(raw).hexdigest())}):
                    result = sources.observation(request['source'])
                    if changes:
                        self.assertIsNone(result)
                    else:
                        self.assertEqual(result['gates'], valid['gates'])
                        self.assertEqual(result['target_glb_sha256'], target)
                    path.write_bytes(raw + b' ')
                    self.assertIsNone(sources.observation(request['source']))


if __name__ == '__main__':
    unittest.main()
