"""Exercise-specific replay must survive independent reissuance controls."""

from io import BytesIO
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe_archive import digest, manifest, read_members
from exercise_review_check import CARRY, CURL, SQUAT, check_batch
from exercise_variations import ROOT
from squat_portable import encoded
from squat_review_archive import archive_bytes


class ReviewBatchTests(unittest.TestCase):
    def test_missing_scientific_dependencies_preserve_the_batch_report(self):
        with patch.dict(sys.modules, {'add_exercise': None}):
            report, code = check_batch([], [('jumping-jack', 'absent', '0' * 64)])
        self.assertEqual(code, 1)
        self.assertEqual(report['reviews'][0]['integrity'], 'NOT VERIFIED')
        self.assertIn('add_exercise', report['reviews'][0]['error'])

    def test_invalid_entries_are_isolated_and_report_no_verdict(self):
        with self.assertRaises(ValueError):
            check_batch([], [])
        report, code = check_batch([(SQUAT, 'unused', ''), ('push-up', 'unused', '0' * 64)],
                                   [('jumping-jack', '../outside', '0' * 64)])
        self.assertEqual((code, report['verified'], len(report['reviews'])), (1, 0, 3))
        for row in report['reviews']:
            self.assertEqual(row['integrity'], 'NOT VERIFIED')
            self.assertNotIn('engineering', row)
            self.assertIs(row['public_ready'], False)

    def test_relabelled_curl_cannot_open_as_squat_even_with_a_matching_new_digest(self):
        path = os.environ.get('FMS_CURL_REVIEW_ZIP')
        if not path:
            self.skipTest('Prepared curl unavailable')
        with ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist() if name != 'manifest.json'}
        recipe = dict(json.loads(files['recipe.json']), variation_id=SQUAT)
        files['recipe.json'] = encoded(recipe)
        files['manifest.json'] = encoded(manifest(files, recipe))
        fake = archive_bytes(files)
        # All generic file and manifest checks pass. The exercise reader must fail.
        read_members(fake, SQUAT, digest(fake))
        with patch.object(Path, 'open', return_value=BytesIO(fake)):
            report, code = check_batch([(SQUAT, 'relabelled.zip', digest(fake))], [])
        self.assertEqual((code, report['verified']), (1, 0))
        self.assertNotIn('outputs', report['reviews'][0])

    def test_clock_variants_are_one_exercise_and_a_wrong_pin_does_not_hide_a_good_review(self):
        root = ROOT/'outputs/animation-recipes'
        cases = [(CARRY, root/'carry-cycle005-review/review.zip',
                  '011f39190f28d1a34ae06ea521ab0a4b043509f94001d5a01c7b5d643b0fa263'),
                 (CARRY, root/'carry-b54d8776cd97462a/review.zip',
                  '2e7fe0564f21721a85987133bee83ee61395b8d8aeb2d5f03b1802cf5c51caba')]
        if not all(path.is_file() for _, path, _ in cases):
            self.skipTest('Prepared legacy strides unavailable')
        report, code = check_batch(cases, [])
        self.assertEqual((code, report['verified'], report['blocked'], report['distinct_variations']), (2, 2, 2, 1))
        self.assertIs(report['public_ready'], False)
        report, code = check_batch([(CURL, cases[0][1], '0' * 64), cases[1]], [])
        self.assertEqual((code, report['verified'], report['blocked']), (1, 1, 1))
