"""The batch wrapper may reuse only a receipt for current checked inputs."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from add_exercise_batch import prepare_batch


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
