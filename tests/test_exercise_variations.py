from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from exercise_variations import (CARRY, CURL, HIGH_BAR, REQUEST, ROOT, SQUAT, VARIATIONS, catalog,
                                 delivery, digest, open_package, validate_request)
from serve import Builds
from squat_timing import recipe_for


def selection(key, **parameters):
    item, = [row for row in catalog()['variations'] if row['variation_id'] == key]
    return dict(schema=REQUEST, variation_id=key, equipment=deepcopy(item['equipment']),
                capability_sha256=item['capability_sha256'], parameters=parameters)


class VariationContractTests(unittest.TestCase):
    def test_current_catalog_matches_exact_action_boundaries(self):
        self.assertEqual(catalog()['schema'], 'fms-exercise-catalog/1')
        self.assertEqual({r['variation_id']: r['action'] for r in catalog()['variations']},
                         {SQUAT:'generate', CARRY:'generate', CURL:'review_only', HIGH_BAR:'planned'})
        self.assertEqual(VARIATIONS[HIGH_BAR]['formats'], [])
        self.assertEqual(VARIATIONS[CURL]['parameters'], {})
        self.assertEqual(VARIATIONS[CARRY]['equipment'], {'dumbbell':2})
        self.assertTrue(all(not r['public_ready'] for r in catalog()['variations']))

    def test_only_supported_inputs_dispatch_to_real_adapters(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            for path in ('low-arm', 'counterbalance'):
                for seconds in (3, 4):
                    request = selection(SQUAT, duration_s=seconds, arm_path=path)
                    job = builds.start_exercise(request)
                    queue.assert_called_with(builds.execute, job['run'], seconds, path, request)
                    self.assertEqual(job['state'], 'queued')
                    self.assertEqual(recipe_for(seconds, path)['variation'], SQUAT)
            for seconds in (1.6, 2):
                request = selection(CARRY, duration_s=seconds)
                job = builds.start_exercise(request)
                queue.assert_called_with(builds.execute_animation, job['run'], seconds, request)
                self.assertNotEqual(builds.start_exercise(request)['run'], job['run'])
        self.assertEqual(builds.status('0'*32), {})

    def test_invalid_and_overclaimed_requests_never_enqueue(self):
        squat = selection(SQUAT, duration_s=3, arm_path='low-arm')
        carry = selection(CARRY, duration_s=2)
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            bad = [selection(HIGH_BAR), selection(CURL), dict(squat, variation_id='../air-squat'),
                   dict(carry, variation_id='unknown'), dict(carry, variation_id=SQUAT),
                   dict(carry, capability_sha256='a'*64), dict(carry, equipment={'dumbbell':1}),
                   dict(carry, equipment={'dumbbell':True}), dict(squat, equipment={'barbell':1}),
                   dict(squat, schema='fms-exercise-request/0'), dict(squat, engineering='PASS'),
                   dict(carry, parameters={'duration_s':3}), dict(carry, parameters={'duration_s':False}),
                   dict(carry, parameters={'duration_s':2,'arm_path':'low-arm'}),
                   dict(carry, path='../work'), dict(squat, parameters={'duration_s':3}),
                   selection(SQUAT, duration_s=3, arm_path='../counterbalance'),
                   selection(SQUAT, duration_s=3.0, arm_path='low-arm'),
                   selection(SQUAT, duration_s=2, arm_path='low-arm')]
            for item in bad:
                with self.subTest(request=item), self.assertRaises(ValueError):
                    builds.start_exercise(item)
            queue.assert_not_called()
            self.assertFalse(builds.jobs)

    def test_no_untrusted_name_or_foreign_run_can_supply_a_delivery(self):
        request = selection(CARRY, duration_s=1.6)
        for run in ('../output', 'c:/review', '0'*33, '0'*32):
            with self.subTest(run=run), self.assertRaises(ValueError):
                delivery(run, request, dict(run='carry-'+'1'*32, variation=CARRY, engineering='BLOCKED', public_ready=False))
        for key in (CURL, HIGH_BAR, 'unknown'):
            with self.assertRaises(ValueError):
                open_package(b'data', digest(b'data'), key)

    def test_prepared_carry_and_squat_archives_match_browser_byte_spans(self):
        fixtures = [(CARRY, ROOT/'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip'),
                    (CARRY, ROOT/'outputs/animation-recipes/carry-394e8aba833e4ac0/review.zip')]
        fixtures.extend((SQUAT, path) for path in (ROOT/'outputs/squat-builds').glob('*/air-squat-side-*.zip'))
        if not all(path.is_file() for _, path in fixtures) or len(fixtures) <= 2:
            self.skipTest('Prepared carry and squat packages unavailable')
        for key, path in fixtures:
            with self.subTest(file=path):
                data = path.read_bytes()
                known = digest(data)
                opened = open_package(data, known, key)
                self.assertEqual(opened['variation_id'], key)
                self.assertFalse(opened['public_ready'])
                validate_request(selection(key, **opened['parameters']))
                for member in opened['members'].values():
                    start = member['start']
                    self.assertEqual(digest(data[start:start+member['bytes']]), member['sha256'])
                with self.assertRaises(ValueError):
                    open_package(data, '0'*64, key)
                with self.assertRaises(ValueError):
                    open_package(data, known, CARRY if key == SQUAT else SQUAT)
