"""Source-only preflight and replay checks. Real rendering is a separate manual gate."""

from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_authoring import AuthoringFixture
import consumer_builds as builds
import consumer_inventory as inventory
import consumer_recipes as recipes
from exercise_variations import CARRY, SQUAT, capability
from squat_portable import digest, encoded, json_record


class BuildPlan(AuthoringFixture):
    def setUp(self):
        super().setUp()
        load = inventory.studio_inputs.side_effect

        def installed(key, profile):
            row = load(key, profile)
            if key == CARRY:
                cap = capability(key)
                row['source'].update(revision_sha256=cap['source_revision_sha256'], rig=cap['rig'])
                row['rights'].update(motion_license=cap['motion_license'])
            return row

        self.enterContext(patch.object(inventory, 'studio_inputs', side_effect=installed))
        self.live = self.enterContext(patch.object(builds, 'check_rebuild_inputs'))
        self.args.command = 'prepare'
        result, code = builds.execute(self.args)
        self.assertEqual(code, 0)
        self.options = json_record((self.folder / 'catalog.json').read_bytes())
        self.args.options = (self.folder, result['options_sha256'])
        self.choices = [dict(job, binding=b) for g in self.options['groups']
                        for job in g['jobs'] for b in g['bindings']]
        self.args.command, self.args.out = 'build', self.out
        self.save(self.choices)

    def save(self, choices, **extra):
        record = dict(schema=builds.PLAN, choices=choices, options_sha256=self.args.options[1],
                      review=recipes.human_gates(), technique_review='pending', development_only=True,
                      public_ready=False)
        raw = encoded(dict(record, **extra))
        path = self.work / 'plan.json'
        path.write_bytes(raw)
        self.args.plan = path, digest(raw)
        return raw

    def test_preflight_checks_every_binding_and_pins_the_complete_studio_request(self):
        self.args.command = 'check'
        with patch.object(builds, 'generate') as worker:
            result, code = builds.execute(self.args)
        self.assertEqual(code, 0)
        worker.assert_not_called()
        self.assertEqual((result['bindings'], result['builds'], result['distinct_variations']), (8, 6, 2))
        self.assertFalse(result['generated'] or result['consumer_export'] or result['public_ready'])
        self.assertEqual(self.live.call_count, 6)
        for job, call in zip(result['jobs'], self.live.call_args_list, strict=True):
            key = job['request']['variation_id']
            self.assertEqual(call.args, (job['request'], job['inputs_sha256']))
            self.assertEqual(job['requirements'], recipes.requirements(key))
            self.assertEqual(job['source_revision_sha256'], capability(key)['source_revision_sha256'])
            self.assertEqual(len(job['bindings']), 2 if key == CARRY else 1)
            self.assertEqual(job['status'], 'DIAGNOSTIC' if key == CARRY else 'TECHNICAL_PREVIEW')
        self.assertNotIn(str(self.root).encode(), encoded(result))

    def test_subsets_never_add_an_unselected_sibling_setup(self):
        self.save([self.choices[2], self.choices[-1]])
        first, last = builds.current(self.args)
        self.assertEqual(first['bindings'], [self.choices[2]['binding']])
        self.assertEqual(last['bindings'], [self.choices[-1]['binding']])
        self.assertEqual(last['request']['parameters'], dict(duration_s=2))
        self.assertEqual(last['request']['equipment'], {'dumbbell': 2})

    def test_reissued_plan_rejects_stale_mapping_inputs_rights_equipment_and_gates(self):
        alternatives = [
            ('binding', 'movementId', 'Dumbbell Farmer Carry'), ('binding', 'movementId', 'Farmer Carry '),
            ('binding', 'equipment', 'Bodyweight Only'), ('binding', 'mapping', 'confirmed'),
            ('binding', 'weightMode', 'optional'), ('request', 'variation_id', 'push-up'),
            ('request', 'equipment', {'dumbbell': True}), ('request', 'equipment', {'dumbbell': 1}),
            ('request', 'parameters', dict(duration_s=2.01)), ('request', 'capability_sha256', '0' * 64),
            ('requirements', 'family', 'squat'), ('requirements', 'required_surfaces', ['palm.L']),
            ('requirements', 'contact_profile', 'palm-toe-support'), (None, 'inputs_sha256', '1' * 64),
            (None, 'rights_sha256', '0' * 64), (None, 'source_revision_sha256', '0' * 64),
            (None, 'status', 'APPROVED'), (None, 'path', '../fake'), (None, 'run', 'a' * 32)]
        for parent, key, value in alternatives:
            rows = deepcopy(self.choices)
            last = rows[-1]
            (last[parent] if parent else last)[key] = value
            data = self.save(rows)
            with self.subTest(key=key), self.assertRaises(ValueError):
                builds.jobs_for(data, digest(data), self.options)
        for field in recipes.human_gates():
            data = self.save(self.choices, review=dict(recipes.human_gates(), **{field: True}))
            with self.assertRaises(ValueError):
                builds.jobs_for(data, digest(data), self.options)

    def test_order_decimal_ambiguity_limits_duplicates_and_schema_are_checked_before_dispatch(self):
        plan = self.save(self.choices)
        cases = [plan + b' ', plan.replace(b'1.6}', b'1.60000000000000001}'),
                 plan.replace(b'"choices":', b'"choices":[],"choices":'), b'{}', b'',
                 b'0' * (builds.MAX_PLAN + 1)]
        for rows in ([], self.choices[::-1], self.choices * 2, [None], self.choices * 13):
            cases.append(self.save(rows))
        for key, value in [('schema', 'unknown'), ('public_ready', True), ('technique_review', 'PASS'),
                           ('options_sha256', 'a' * 64), ('development_only', 1), ('path', 'local')]:
            cases.append(self.save(self.choices, **{key: value}))
        for raw in cases:
            with self.subTest(prefix=raw[:48]), self.assertRaises(ValueError):
                builds.jobs_for(raw, digest(raw), self.options)
        with self.assertRaises(ValueError):
            builds.jobs_for(plan, '0' * 64, self.options)

    def test_invalid_final_job_or_withdrawn_inputs_cannot_start_first_job(self):
        self.live.side_effect = [None] * 5 + [ValueError('missing stride')]
        with patch.object(builds, 'generate') as worker:
            with self.assertRaisesRegex(ValueError, 'missing stride'):
                builds.execute(self.args)
            self.assertEqual(self.live.call_count, 6)
            self.sources[CARRY]['missing_tools'] = ['blender']
            with self.assertRaisesRegex(ValueError, 'Catalog inputs'):
                builds.execute(self.args)
            self.assertFalse(self.out.exists())
            worker.assert_not_called()

    def test_nonselected_inputs_and_generated_html_are_part_of_the_snapshot(self):
        self.save(self.choices[:1])
        with patch.object(builds, 'generate') as worker:
            page = self.folder / 'index.html'
            data = page.read_bytes()
            self.assertNotIn(b"'unsafe-inline'", data)
            page.write_bytes(data.replace(b'Private development', b'Public  development'))
            with self.assertRaisesRegex(ValueError, 'Authoring file'):
                builds.execute(self.args)
            page.write_bytes(data)
            self.sources[CARRY]['checks'][0]['inputs_sha256'] = '0' * 64
            with self.assertRaises(ValueError):
                builds.execute(self.args)
            worker.assert_not_called()

    def test_missing_reader_cannot_be_offered_or_start_an_earlier_job(self):
        with patch.dict(builds.READERS, {CARRY: None}), patch.object(builds, 'generate') as worker:
            with self.assertRaises(ValueError):
                builds.execute(self.args)
            worker.assert_not_called()

    def test_mutating_returned_review_flags_cannot_change_installed_policy(self):
        with patch.object(builds, 'generate') as worker:
            self.args.command = 'check'
            result, _ = builds.execute(self.args)
            result['review']['movement_approved'] = True
            check, _ = builds.execute(self.args)
            self.assertEqual(check['review'], recipes.human_gates())
            worker.assert_not_called()

    def simulate(self):
        """Use distinct, known runs. Keep live catalog, grouping, write and receipt validation."""
        self.save([self.choices[0], self.choices[4], self.choices[5]])
        self.views = [dict(run=letter * 32, status='private', camera='side', archive_sha256=letter * 64,
                           alternate=dict(camera='front', archive_sha256=letter * 64)) for letter in 'ab']
        self.worker = self.enterContext(patch.object(builds, 'generate', side_effect=self.views))

        def reader(job, run):
            return dict(engineering='BLOCKED' if job['status'] == 'DIAGNOSTIC' else 'TECHNICAL_PREVIEW',
                        cameras={key: dict(archive_sha256=run * 2) for key in ('side', 'front')})

        self.enterContext(patch.dict(builds.READERS, {CARRY: reader, SQUAT: reader}))

    def test_receipt_reopens_every_unique_job_without_rendering_and_reports_diagnostic_exit(self):
        self.simulate()
        result, code = builds.execute(self.args)
        self.assertEqual((code, result['blocked'], result['builds'], result['bindings']), (2, 1, 2, 3))
        self.assertFalse(result['consumer_export'] or result['public_ready'] or any(result['review'].values()))
        self.args.command, self.args.reviews = 'verify', (self.out, result['reviews_sha256'])
        self.assertEqual(builds.execute(self.args), (result, code))
        self.assertEqual(self.worker.call_count, 2)
        self.args.reviews = self.out, 'a' * 64
        with self.assertRaisesRegex(ValueError, 'receipt SHA'):
            builds.execute(self.args)

    def test_recalculated_receipt_cannot_relabel_a_run_drop_a_view_or_change_engineering(self):
        self.simulate()
        builds.execute(self.args)
        self.args.command = 'verify'
        path = self.out / 'reviews.json'
        valid = json_record(path.read_bytes())
        for change in [
            lambda x: x.update(consumer_export=True),
            lambda x: x['review'].update(anatomy_approved=True),
            lambda x: x['reviews'].reverse(), lambda x: x['reviews'].pop(),
            lambda x: x['reviews'][1].update(run='../other'),
            lambda x: x['reviews'][1].update(run=x['reviews'][0]['run']),
            lambda x: x['reviews'][1]['job']['bindings'].pop(),
            lambda x: x['reviews'][1]['measurements'].update(engineering='PASS'),
            lambda x: x['reviews'][1]['measurements']['cameras'].pop('front'),
            lambda x: x['reviews'][0]['measurements']['cameras']['side'].update(archive_sha256='1' * 64),
        ]:
            record = deepcopy(valid)
            change(record)
            raw = encoded(record)
            path.write_bytes(raw)
            self.args.reviews = self.out, digest(raw)
            with self.assertRaises(ValueError):
                builds.execute(self.args)
        self.assertEqual(self.worker.call_count, 2)

    def test_changed_original_during_long_render_withholds_completed_receipt(self):
        self.simulate()
        self.live.side_effect = [None, None, ValueError('changed')]
        with self.assertRaisesRegex(ValueError, 'changed'):
            builds.execute(self.args)
        self.assertFalse(self.out.exists())

    def test_failed_job_interrupted_write_or_wrong_camera_never_publishes_a_batch(self):
        self.simulate()
        self.worker.side_effect = [self.views[0], ValueError('failed build')]
        with self.assertRaisesRegex(ValueError, 'failed build'):
            builds.execute(self.args)
        self.assertFalse(self.out.exists())
        self.worker.side_effect = self.views
        with patch.object(builds.batch, 'write', side_effect=OSError('interruption')), self.assertRaises(OSError):
            builds.execute(self.args)
        self.assertFalse(self.out.exists())
        self.views[1]['alternate']['archive_sha256'] = 'e' * 64
        self.worker.side_effect = self.views
        with self.assertRaisesRegex(ValueError, 'archive_sha256'):
            builds.execute(self.args)
        self.assertFalse(self.out.exists())

    def test_existing_target_is_refused_before_dispatch(self):
        self.out.mkdir()
        with patch.object(builds, 'generate') as worker, self.assertRaises(ValueError):
            builds.execute(self.args)
        worker.assert_not_called()
