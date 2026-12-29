import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe import SCHEMA, fingerprint, verify_recipe


class AnimationRecipeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.artifact = self.root / 'evidence.json'
        self.artifact.write_bytes(b'{"test":true}')
        self.file = fingerprint(self.artifact, self.root)
        self.variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
        self.pending = dict(
            schema=SCHEMA, variation_id=self.variation, rig=None, motion=None,
            equipment_contact=dict(implements={'dumbbell': 1}, surfaces=['right hand to handle'],
                                   coverage='unmeasured', status='NOT VERIFIED', evidence={}),
            source_rights=dict(status='pending', motion_license=None, evidence={}), outputs={},
            review=dict(engineering='BLOCKED', scope='Local exercise study', movement='pending',
                        appearance='pending', public_ready=False, evidence={}),
        )

    def test_pending_recipe_and_exact_variation(self):
        verify_recipe(self.pending, self.variation, self.root)
        with self.assertRaisesRegex(ValueError, 'variation or schema mismatch'):
            verify_recipe(self.pending, 'precor-rsl0204-biceps-curl', self.root)
        self.pending['review']['engineering'] = 'PASS'
        with self.assertRaisesRegex(ValueError, 'Engineering PASS requires'):
            verify_recipe(self.pending, self.variation, self.root)

    def test_full_cycle_and_consent_are_required_for_capture(self):
        record = copy.deepcopy(self.pending)
        record['motion'] = dict(kind='captured', duration_s=3, source=self.file)
        record['equipment_contact'].update(status='PASS', evidence={'contact': self.file})
        with self.assertRaisesRegex(ValueError, 'full-cycle evidence'):
            verify_recipe(record, self.variation, self.root)
        record['equipment_contact']['coverage'] = 'full-cycle'
        record['source_rights'].update(status='documented', motion_license='test grant', evidence={'grant': self.file})
        with self.assertRaisesRegex(ValueError, 'performer consent'):
            verify_recipe(record, self.variation, self.root)

    def test_engineering_preflight_reports_only_unsatisfied_requirements(self):
        record = self.pending
        record['rig'] = dict(id='mpfb', source=self.file)
        record['outputs']['glb'] = self.file
        record['review'].update(engineering='PASS', evidence={'readback': self.file})
        with self.assertRaisesRegex(
                ValueError, 'requires motion source, documented source rights, full-cycle contact evidence$'):
            verify_recipe(record, self.variation, self.root)

    def test_missing_evidence_names_its_recipe_field_and_relative_path(self):
        absent = dict(path='absent.json', sha256='0' * 64)
        cases = [
            ({'motion': dict(kind='synthetic', duration_s=3, source=absent)}, 'motion.source'),
            ({'equipment_contact': dict(self.pending['equipment_contact'], evidence={'floor': absent})},
             'equipment_contact.evidence.floor'),
            ({'source_rights': dict(status='documented', motion_license='test grant', evidence={'grant': absent})},
             'source_rights.evidence.grant'),
        ]
        for change, field in cases:
            with self.subTest(field=field), self.assertRaises(ValueError) as error:
                verify_recipe(dict(self.pending, **change), self.variation, self.root)
            self.assertEqual(str(error.exception), f'{field}: Missing file: absent.json')

    def test_changed_file_and_unsafe_path_are_rejected(self):
        self.pending['outputs']['sample'] = self.file
        verify_recipe(self.pending, self.variation, self.root)
        self.artifact.write_bytes(b'{"test":false}')
        with self.assertRaisesRegex(ValueError, 'File fingerprint mismatch'):
            verify_recipe(self.pending, self.variation, self.root)
        self.file['path'] = '../evidence.json'
        with self.assertRaisesRegex(ValueError, 'Invalid relative file path'):
            verify_recipe(self.pending, self.variation, self.root)
