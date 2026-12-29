"""The batch wrapper may reuse only a receipt for current checked inputs."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from add_exercise_batch import prepare_batch
from exercise_family_recipe import SCHEMA as FAMILY_SCHEMA, blocked_quality, family_contract
from squat_portable import encoded


class AddExerciseBatchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.inputs = {key: dict(normalized_sha256=sha256(key.encode()).hexdigest())
                       for key in ('push-up', 'jumping-jack')}
        self.recipe = Mock(side_effect=self.inputs.__getitem__)
        self.progress = []

    def prepare(self, *keys, run='test-batch'):
        return prepare_batch(run, keys, profiles=self.inputs, folder=lambda run, key: self.root / run / key,
                             recipe=self.recipe, progress=self.progress.append)

    def test_exact_selection_is_checked_before_any_recipe_or_disk_io(self):
        for keys in ((), ('pushup',), ('push-up', 'push-up'), ('air-squat',)):
            with self.subTest(keys=keys), self.assertRaisesRegex(ValueError, 'exact'):
                self.prepare(*keys)
        self.recipe.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_rerun_rechecks_each_source_and_reuses_exact_receipt(self):
        keys = ('push-up', 'jumping-jack')
        first = self.prepare(*keys)
        second = self.prepare(*keys)
        self.assertEqual(self.recipe.call_count, 4)
        self.assertEqual(first['status'], 'PASS')
        self.assertEqual(second['status'], 'PASS')
        self.assertIs(second['public_ready'], False)
        self.assertIs(second['validated_export'], False)
        for key, initial, reused in zip(keys, first['rows'], second['rows']):
            self.assertEqual(initial['status'], 'prepared')
            self.assertEqual(reused, dict(initial, status='reused'))
            self.assertEqual(reused['variation_id'], key)
            raw = (self.root / reused['receipt']).read_bytes()
            self.assertEqual(reused['recipe_sha256'], sha256(raw).hexdigest())
        self.assertIn('[2/2] jumping-jack: checking source and rights', self.progress)
        self.assertIn('[2/2] jumping-jack: receipt reused', self.progress)

    def test_stale_receipt_is_retained_and_other_row_finishes(self):
        first, = self.prepare('push-up')['rows']
        path = self.root / first['receipt']
        before = path.read_bytes()
        self.inputs['push-up']['normalized_sha256'] = 'f' * 64
        report = self.prepare('push-up', 'jumping-jack')
        stale, good = report['rows']
        self.assertEqual(report['status'], 'PARTIAL')
        self.assertEqual(stale['status'], 'error')
        self.assertEqual(stale['phase'], 'receipt')
        self.assertIn('fresh run ID', stale['error'])
        self.assertNotIn('recipe_sha256', stale)
        self.assertEqual(good['status'], 'prepared')
        self.assertEqual(path.read_bytes(), before)

    def test_source_failure_never_serves_a_previous_receipt(self):
        self.prepare('push-up')
        self.recipe.side_effect = OSError('Unavailable source')
        report = self.prepare('push-up')
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual(report['rows'], [
            dict(variation_id='push-up', status='error', phase='source', error='Unavailable source'),
        ])

    def test_family_batch_refuses_modified_quality_and_retains_receipt(self):
        key = 'push-up'
        record = self.inputs[key]
        record.update(schema=FAMILY_SCHEMA, variation_id=key, contract=dict(policy='palm-toe-support'),
                      quality=blocked_quality('palm-toe-support'), validated_export=False, public_ready=False)
        run = 'test-family'
        output = 'factory28-' + run

        def prepare():
            return prepare_batch(run, [key], profiles=self.inputs, recipe=self.recipe,
                                 folder=lambda _run, variation: self.root / output / variation,
                                 receipt_run=output, progress=self.progress.append)

        result = prepare()
        self.assertEqual(result['schema'], 'fms-add-exercise-batch/2')
        self.assertEqual(result['status_scope'], 'receipt_integrity')
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['engineering'], 'BLOCKED')
        row, = result['rows']
        self.assertEqual(row['quality']['engineering'], 'BLOCKED')
        path = self.root / row['receipt']
        self.assertEqual(prepare()['rows'][0]['status'], 'reused')
        for status in ('PASS', 'unknown'):
            edited = dict(record, quality=dict(record['quality'], engineering=status))
            raw = encoded(edited) + b'\n'
            path.write_bytes(raw)
            rejected = prepare()
            self.assertEqual(rejected['status'], 'FAIL')
            self.assertEqual(rejected['rows'][0]['phase'], 'receipt')
            self.assertNotIn('quality', rejected['rows'][0])
            self.assertEqual(path.read_bytes(), raw)
        record['quality']['engineering'] = 'unknown'
        rejected = prepare()
        self.assertEqual(rejected['rows'][0]['phase'], 'source')
        self.assertNotIn('quality', rejected['rows'][0])


    def test_diagnostic_batch_consumes_only_current_family_receipts(self):
        for key, policy in (('push-up', 'palm-toe-support'), ('jumping-jack', 'stance-flight')):
            self.inputs[key].update(schema=FAMILY_SCHEMA, variation_id=key, contract=dict(policy=policy),
                                    quality=blocked_quality(policy), validated_export=False, public_ready=False)

        def diagnose(path, record, expected):
            self.assertEqual(path.read_bytes(), expected)
            self.assertEqual(self.inputs[path.parent.name], record)
            return dict(quality=dict(record['quality'], playback='FAIL'))

        retarget = Mock(side_effect=diagnose)

        def batch():
            return prepare_batch('run', list(self.inputs), profiles=self.inputs, recipe=self.recipe,
                                 folder=lambda _run, key: self.root / 'factory29-run' / key,
                                 receipt_run='factory29-run', retarget=retarget, progress=self.progress.append)

        first = batch()
        self.assertEqual(first['status'], 'PASS')
        self.assertEqual(first['status_scope'], 'diagnostic_integrity')
        self.assertEqual(first['engineering'], 'BLOCKED')
        row = first['rows'][0]
        self.assertEqual(row['quality']['playback'], 'FAIL')
        path = self.root / row['receipt']
        original = path.read_bytes()
        self.assertEqual(self.inputs['push-up']['quality']['playback'], 'NOT VERIFIED')

        self.inputs['push-up']['normalized_sha256'] = 'f' * 64
        retarget.reset_mock()
        second = batch()
        self.assertEqual(second['status'], 'PARTIAL')
        self.assertEqual(second['rows'][0]['phase'], 'receipt')
        self.assertEqual(second['rows'][1]['status'], 'reused')
        self.assertEqual(retarget.call_count, 1)
        self.assertEqual(path.read_bytes(), original)

        retarget.side_effect = ValueError('Invalid normalized action')
        third = batch()
        self.assertEqual(third['status'], 'FAIL')
        self.assertEqual(third['rows'][1]['phase'], 'retarget')
        self.assertNotIn('diagnostic', third['rows'][1])
        self.assertNotIn('quality', third['rows'][1])


class FamilyContractTests(unittest.TestCase):
    def setUp(self):
        self.profile = dict(family='push', contact='palm-toe-support', constraint='stationary-palm-toe',
                            required_surfaces=['palm.L', 'palm.R', 'toe.L', 'toe.R'], forearm_twist_share=0.,
                            toe_extension_limit_deg=36., free_finger_rays=False)
        self.clock = dict(fps=24, duration_s=1.5416666269302368)

    def test_solver_contract_binds_exact_clock_and_support(self):
        result = family_contract(self.profile, self.clock, {}, None)
        self.assertEqual(result['support']['floor'], self.profile['required_surfaces'])
        self.assertEqual(result['support']['bench'], [])
        self.assertEqual(result['constraint'], 'stationary-palm-toe')
        self.assertEqual(family_contract(self.profile, self.clock, {}, result['parameters']), result)
        self.assertEqual(result['required_evidence']['artifacts'], ['GLB', 'MP4', 'PNG', 'ZIP'])

    def test_unsupported_policy_or_equipment_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'contact policy'):
            family_contract(dict(self.profile, contact='kneeling'), self.clock, {}, None)
        for equipment in ({'bench': 1}, {'dumbbell': 0}, []):
            with self.subTest(equipment=equipment), self.assertRaisesRegex(ValueError, 'implements'):
                family_contract(self.profile, self.clock, equipment, None)

    def test_unknown_parameters_retime_and_float_boolean_substitution_are_refused(self):
        settings = family_contract(self.profile, self.clock, {}, None)['parameters']
        for changes in (dict(pause_s=1), dict(playback='hold'), dict(duration_s=1.5), dict(fps=24.0),
                        dict(free_finger_rays=0), dict(toe_extension_limit_deg=37.0)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                family_contract(self.profile, self.clock, {}, dict(settings, **changes))
        for seconds in (0, '1.5', True, float('inf'), float('nan')):
            with self.subTest(duration_s=seconds), self.assertRaisesRegex(ValueError, 'source clock'):
                family_contract(self.profile, dict(self.clock, duration_s=seconds), {}, None)
