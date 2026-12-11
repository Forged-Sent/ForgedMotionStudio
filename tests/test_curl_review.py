import io
import json
import os
from pathlib import Path
from struct import pack
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe_archive import digest, manifest
from curl_review import VARIATION, browser_review, check_model
from squat_review_archive import archive_bytes


class CurlReviewInputTests(unittest.TestCase):
    def test_external_fingerprint_is_required(self):
        for missing in (None, '', '0' * 63):
            with self.subTest(expected=missing), self.assertRaisesRegex(ValueError, 'SHA-256 supplied'):
                browser_review(b'archive', missing)
        with self.assertRaisesRegex(ValueError, 'fingerprint differs'):
            browser_review(b'archive', '0' * 64)

    def test_malformed_zip_with_matching_fingerprint_is_rejected(self):
        data = b'not a review ZIP'
        with self.assertRaisesRegex(ValueError, 'required evidence'):
            browser_review(data, digest(data))

    def test_curl_glb_requires_bound_embedded_wrist_attachment(self):
        expected = '9' * 64
        model = {
            'asset': {'extras': {'diagnostic': {
                'variation': VARIATION, 'motion_sha256': expected, 'public_ready': False}}},
            'buffers': [{'byteLength': 4}],
            'nodes': [{'name': 'wrist.R', 'children': [1]}, {'name': 'Dumbbell'}],
        }

        def glb(document):
            metadata = json.dumps(document).encode()
            metadata += b' ' * (-len(metadata) % 4)
            return (pack('<4sIII4s', b'glTF', 2, len(metadata) + 32, len(metadata), b'JSON') +
                    metadata + pack('<I4s4s', 4, b'BIN\0', b'\0' * 4))

        check_model(glb(model), expected)
        with self.assertRaisesRegex(ValueError, 'motion_sha256'):
            check_model(glb(model), '8' * 64)
        with self.assertRaisesRegex(ValueError, 'own buffers'):
            check_model(glb({**model, 'images': [{'uri': 'skin.png'}]}), expected)
        model['nodes'][0]['children'] = []
        with self.assertRaisesRegex(ValueError, 'wrist attachment'):
            check_model(glb(model), expected)


@unittest.skipUnless(os.environ.get('FMS_CURL_REVIEW_ZIP'), 'Set FMS_CURL_REVIEW_ZIP to verify a sealed curl archive')
class SealedCurlArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Path(os.environ['FMS_CURL_REVIEW_ZIP']).read_bytes()
        cls.expected = os.environ['FMS_CURL_REVIEW_SHA256']
        with ZipFile(io.BytesIO(cls.data)) as bundle:
            cls.files = {name: bundle.read(name) for name in bundle.namelist()}

    def setUp(self):
        self.recipe = json.loads(self.files['recipe.json'])

    def reseal(self, path, replacement, recipe=None):
        files = {name: data for name, data in self.files.items() if name != 'manifest.json'}
        recipe = json.loads(files['recipe.json']) if recipe is None else recipe

        def replace_ref(row):
            if isinstance(row, dict):
                if row.get('path') == path and 'sha256' in row:
                    row['sha256'] = digest(replacement)
                for value in row.values():
                    replace_ref(value)

        if path is not None:
            files[path] = replacement
            replace_ref(recipe)
        files['recipe.json'] = json.dumps(recipe).encode()
        files['manifest.json'] = json.dumps(manifest(files, recipe)).encode()
        return archive_bytes(files)

    def test_exact_seal_preserves_the_veto_and_returns_verified_member_spans(self):
        reply = browser_review(self.data, self.expected)
        self.assertEqual(reply['engineering'], 'BLOCKED')
        self.assertIs(reply['public_ready'], False)
        self.assertEqual(reply['archive_sha256'], self.expected)
        paths = {key: self.recipe['outputs'][role]['path'] for key, role in
                 (('glb', 'glb'), ('context', 'loop'), ('poster', 'poster'))}
        paths['geometry'] = self.recipe['equipment_contact']['evidence']['geometry']['path']
        paths['recipe'] = 'recipe.json'
        self.assertEqual(set(reply['members']), paths.keys())
        for key, row in reply['members'].items():
            self.assertEqual(self.data[row['start']:row['start'] + row['bytes']], self.files[paths[key]])

    def test_rehashed_members_still_need_matching_model_motion_rig_review_and_rights(self):
        rig = self.recipe['rig']['source']['path']
        motion = self.recipe['motion']['source']['path']
        evidence = self.recipe['review']['evidence']
        calibration = evidence['rig-calibration.json']['path']
        validation = evidence['viewer_receipt']['path']
        rights = self.recipe['source_rights']['evidence']['HANDHOLD-MIT']['path']
        loop = self.recipe['outputs']['loop']['path']
        cases = (
            ('rig', rig, self.files[rig][:-4], 'sha256'),
            ('model', self.recipe['outputs']['glb']['path'], self.files[rig], 'sha256'),
            ('motion', motion, self.files[motion] + b' ', 'evidence'),
            ('calibration', calibration, self.files[calibration].replace(b'wrist.R', b'wrist.L'), 'wrist'),
            ('review', validation, self.files[validation].replace(b'"BLOCKED"', b'"PASS"'), 'status'),
            ('rights', rights, b'Different notice', 'component notice'),
            ('recording', loop, self.files[loop][:-4], 'sha256'),
        )
        for name, path, replacement, message in cases:
            with self.subTest(member=name):
                changed = self.reseal(path, replacement)
                with self.assertRaisesRegex(ValueError, 'fingerprint differs'):
                    browser_review(changed, self.expected)
                with self.assertRaisesRegex(ValueError, message):
                    browser_review(changed, digest(changed))

    def test_rehashed_recipe_cannot_promote_engineering(self):
        self.recipe['review']['engineering'] = 'PARTIAL'
        changed = self.reseal(None, None, self.recipe)
        with self.assertRaisesRegex(ValueError, 'engineering'):
            browser_review(changed, digest(changed))


if __name__ == '__main__':
    unittest.main()
