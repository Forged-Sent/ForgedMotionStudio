import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe import SCHEMA, fingerprint
from animation_recipe_archive import CURL, digest, package, reopen
from squat_review_archive import archive_bytes


class AnimationRecipeArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.variation = 'archive-binding-fixture'
        files = {}
        for name in ('rig.glb', 'motion.json', 'contact.json', 'model.glb', 'loop.mp4', 'notice.txt'):
            asset = self.root/name
            # This test isolates member/recipe bindings. The capture tools verify media contents.
            asset.write_bytes(name.encode())
            files[name] = fingerprint(asset, self.root)
        recipe = dict(
            schema=SCHEMA, variation_id=self.variation,
            rig=dict(id='mpfb-default-163', source=files['rig.glb']),
            motion=dict(kind='synthetic', duration_s=2, source=files['motion.json']),
            equipment_contact=dict(implements={'dumbbell': 1}, surfaces=['right palm to shaft'], coverage='sampled',
                                   status='BLOCKED', evidence={'geometry': files['contact.json']}),
            source_rights=dict(status='pending', motion_license=None, evidence={'notice': files['notice.txt']}),
            outputs=dict(glb=files['model.glb'], loop=files['loop.mp4']),
            review=dict(engineering='BLOCKED', scope='Internal lift', movement='pending',
                        appearance='pending', public_ready=False, evidence={'geometry': files['contact.json']}),
        )
        source = self.root/'source-recipe.json'
        source.write_text(json.dumps(recipe), encoding='utf-8')
        self.data = package(source, self.variation, self.root)
        self.assertEqual(self.data, package(source, self.variation, self.root))

    def test_envelope_fixture_cannot_be_sealed_as_a_real_curl(self):
        source = self.root/'source-recipe.json'
        recipe = json.loads(source.read_bytes())
        recipe['variation_id'] = CURL
        source.write_text(json.dumps(recipe), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'coverage'):
            package(source, CURL, self.root)

    def test_reopen_reads_only_packaged_bytes_and_keeps_the_measured_verdict(self):
        for member in self.root.iterdir():
            member.unlink()
        reopened = reopen(self.data, self.variation, digest(self.data))
        self.assertEqual(reopened['equipment_contact']['status'], 'BLOCKED')
        self.assertEqual(reopened['review']['engineering'], 'BLOCKED')
        self.assertIs(reopened['review']['public_ready'], False)
        with self.assertRaisesRegex(ValueError, 'variation or schema mismatch'):
            reopen(self.data, 'air-squat')
        with self.assertRaisesRegex(ValueError, 'fingerprint differs'):
            reopen(self.data, self.variation, '0' * 64)

    def test_archive_rejects_missing_or_changed_contact_model_motion_rig_and_notices(self):
        with ZipFile(io.BytesIO(self.data)) as archive:
            exact = {name: archive.read(name) for name in archive.namelist()}
        for name in ('contact.json', 'model.glb', 'motion.json', 'rig.glb', 'notice.txt'):
            with self.subTest(member=name):
                removed = {file: data for file, data in exact.items() if file != name}
                with self.assertRaisesRegex(ValueError, 'missing recipe members'):
                    reopen(archive_bytes(removed), self.variation)
                with self.assertRaisesRegex(ValueError, 'member differs'):
                    reopen(archive_bytes({**exact, name: b'changed'}), self.variation)
        updated = json.loads(exact['manifest.json'])
        updated['approval']['contact'] = 'PASS'
        with self.assertRaisesRegex(ValueError, 'manifest differs'):
            reopen(archive_bytes({**exact, 'manifest.json': json.dumps(updated).encode()}), self.variation)
