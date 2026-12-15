import io
import json
import os
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe_archive import digest, manifest, reopen
from curl_review import (FOLD_RECORDING, MAX_BYTES, VARIATION, browser_review, check_clip, check_model,
                         elbow_fold_witness, fold_recording_binding, load_review, sampled_deformation,
                         sampled_shoulder_transport, source_check)
from squat_review_archive import archive_bytes


class CurlReviewInputTests(unittest.TestCase):
    def test_installed_inputs_are_distinct_from_the_reviewed_archive(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'motion.json'
            record = dict(path=source.name, sha256=digest(b'original'))
            motion = dict(inputs=[record, record])
            self.assertIn('NOT VERIFIED', source_check(motion, None))
            self.assertIn('NOT VERIFIED', source_check(motion, root))
            source.write_bytes(b'original')
            self.assertIn('Verified 1 of 1', source_check(motion, root))
            source.write_bytes(b'changed')
            self.assertIn('NOT VERIFIED', source_check(motion, root))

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

    def test_rejects_empty_and_oversize_archives(self):
        for data in (b'', bytes(MAX_BYTES + 1)):
            with self.subTest(size=len(data)), self.assertRaisesRegex(ValueError, 'up to 32 MiB'):
                browser_review(data, '0' * 64)

    def test_fold_witness_reports_the_worst_failed_pose(self):
        geometry = {'elbow_material': {'added_fold_limit_deg': 10, 'added_fold_pass': False},
                    'samples': 3, 'measurements': []}
        for time, angle, passed in ((0, 0, True), (.5, 10.5, False), (1, 12.5, False)):
            geometry['measurements'].append({'time_s': time, 'elbow_material': {
                'maximum_added_fold_deg': angle, 'added_fold_pass': passed,
                'maximum_added_fold_faces': [7, 8]}})
        self.assertEqual(elbow_fold_witness(geometry), dict(time_s=1, added_deg=12.5, faces=[7, 8],
                                                           limit_deg=10, failed_samples=2, samples=3))
        geometry['measurements'][-1]['elbow_material']['added_fold_pass'] = True
        with self.assertRaisesRegex(ValueError, 'added_fold_pass'):
            elbow_fold_witness(geometry)
        geometry['measurements'][-1]['elbow_material']['added_fold_pass'] = False
        geometry['elbow_material']['added_fold_pass'] = True
        with self.assertRaisesRegex(ValueError, 'added_fold_pass'):
            elbow_fold_witness(geometry)
        self.assertIsNone(elbow_fold_witness({}))

    def test_fold_study_cannot_omit_between_key_poses(self):
        settings = dict(export_limit_deg=10., fit_subkeys_s=[])
        row = dict(time_s=0., strain_pass=True, crossings_pass=True, body_crossings={'proper': []},
                   added_seam_m=0., elbow_material=dict(maximum_added_fold_deg=0., added_fold_pass=True,
                                                       maximum_added_fold_faces=[1, 2], newly_opposed_faces=[]))
        samples = [dict(time_s=i / 256, trained=False, added_deg=0., strain_pass=True, minimum_edge_ratio=1.)
                   for i in range(1, 513)]
        between = dict(readings=samples, samples=len(samples), held_out=len(samples), failures=0,
                       passed=True, worst_fold=samples[0])
        geometry = dict(samples=1, measurements=[row], all_six_patches_pass=True, equipment_clearance_pass=True,
                        contact_pass=True, deformation_pass=True,
                        elbow_material=dict(added_fold_limit_deg=10., added_fold_pass=True, strain_pass=True,
                                            crossings_pass=True, no_new_opposed_corners=True),
                        elbow_fold_relaxation=dict(settings, added_seam_m=0., seam_pass=True, between_keys=between))
        motion = {'elbow_fold_relaxation': settings}
        self.assertIs(sampled_deformation(geometry, motion), True)
        samples[-1]['added_deg'] = 11.
        with self.assertRaisesRegex(ValueError, 'failures'):
            sampled_deformation(geometry, motion)
        samples.pop()
        with self.assertRaisesRegex(ValueError, 'Missing curl between-key'):
            sampled_deformation(geometry, motion)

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
        diagnostic = model['asset']['extras']['diagnostic']
        diagnostic['shoulder_transport_deg'] = 8.
        check_model(glb(model), expected, 8.)
        with self.assertRaisesRegex(ValueError, 'shoulder transport evidence'):
            check_model(glb(model), expected)
        model['nodes'][0]['children'] = []
        with self.assertRaisesRegex(ValueError, 'wrist attachment'):
            check_model(glb(model), expected, 8.)

    def test_shoulder_transport_requires_main_and_between_key_evidence(self):
        settings = dict(degrees=8., lateral_axis_world=[1, 0, 0], anchors_s=[0., 1.])
        shape = dict(minimum=.6, maximum=1.88, triangles_below_tenth_area=0, passed=True)
        sample = dict(strain=shape, sealed_added_deg=5., original_added_deg=6., passed=True,
                      rigid_surface_error_m=1e-7, joint_transport_error=1e-7, fixed_body_error_m=1e-7)
        main = [dict(sample, time_s=0., lateral_tool_m=-.33, newly_opposed_faces=[]),
                dict(sample, time_s=1., lateral_tool_m=-.23, newly_opposed_faces=[])]
        dense = [dict(sample, time_s=.5)]
        proof = dict(settings, readings=main, between_keys=dense, passed=True, lateral_span_m=.1,
                     source_lateral_span_m=.18, anchors=[dict(time_s=0.), dict(time_s=1.)])
        motion = {'shoulder_transport': settings}
        geometry = dict(shoulder_transport=proof, measurements=[
            dict(time_s=0., dumbbell_m=[-.33, 1, 0]), dict(time_s=1., dumbbell_m=[-.23, 1, 0])])
        self.assertIs(sampled_shoulder_transport(geometry, motion, [.5]), True)
        with self.assertRaisesRegex(ValueError, 'Missing curl shoulder transport poses'):
            sampled_shoulder_transport(geometry, motion, [.25, .5])
        with self.assertRaisesRegex(ValueError, 'tool span differs'):
            sampled_shoulder_transport(dict(geometry, shoulder_transport=dict(proof, lateral_span_m=.01)),
                                       motion, [.5])
        dense[0].update(original_added_deg=10.1, passed=False)
        with self.assertRaisesRegex(ValueError, 'field: passed'):
            sampled_shoulder_transport(geometry, motion, [.5])
        proof['passed'] = False
        self.assertIs(sampled_shoulder_transport(geometry, motion, [.5]), False)
        dense[0]['fixed_body_error_m'] = 1.1e-5
        with self.assertRaisesRegex(ValueError, 'pinned skin differs'):
            sampled_shoulder_transport(geometry, motion, [.5])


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
        self.assertEqual(reopen(self.data, VARIATION, self.expected), self.recipe)
        self.assertTrue(any('Local source match · NOT VERIFIED' in s for s in reply['checks']))
        self.assertEqual(reply['engineering'], 'BLOCKED')
        self.assertIs(reply['public_ready'], False)
        self.assertEqual(reply['archive_sha256'], self.expected)
        paths = {key: self.recipe['outputs'][role]['path'] for key, role in
                 (('glb', 'glb'), ('context', 'loop'), ('poster', 'poster'))}
        paths['geometry'] = self.recipe['equipment_contact']['evidence']['geometry']['path']
        paths['recipe'] = 'recipe.json'
        paths['manifest'] = 'manifest.json'
        self.assertEqual(set(reply['members']), paths.keys())
        for key, row in reply['members'].items():
            self.assertEqual(self.data[row['start']:row['start'] + row['bytes']], self.files[paths[key]])

    def test_clock_is_read_from_the_exported_binary(self):
        raw = self.files[self.recipe['outputs']['glb']['path']]
        motion = json.loads(self.files[self.recipe['motion']['source']['path']])
        model, start = check_model(raw, self.recipe['motion']['source']['sha256'],
                                   motion.get('shoulder_transport', {}).get('degrees'))
        check_clip(raw, model, start)
        first = model['animations'][0]['samplers'][0]
        clock = model['accessors'][first['input']]
        middle = start + model['bufferViews'][clock['bufferView']]['byteOffset'] + 32 * 4
        changed = raw[:middle] + pack('<f', .999) + raw[middle+4:]
        with self.assertRaisesRegex(ValueError, 'time grid'):
            check_clip(changed, model, start)
        first['interpolation'] = 'STEP'
        with self.assertRaisesRegex(ValueError, 'animation tracks'):
            check_clip(raw, model, start)

    def assert_denied(self, data, message):
        sha = digest(data)
        self.assertNotEqual(sha, self.expected)
        with self.assertRaisesRegex(ValueError, message):
            reopen(data, VARIATION, sha)
        # Unverified archives cannot schedule even a single local input read.
        with patch('curl_review.verify_file') as verify:
            with self.assertRaisesRegex(ValueError, message):
                browser_review(data, sha, source_root=Path.cwd())
            verify.assert_not_called()

    def test_read_only_session_snapshots_the_same_verified_archive(self):
        archive = Path(os.environ['FMS_CURL_REVIEW_ZIP'])
        selection, snapshot = load_review(archive, self.expected)
        self.assertEqual(snapshot, self.data)
        self.assertEqual(selection, browser_review(self.data, self.expected))
        with self.assertRaisesRegex(ValueError, 'fingerprint differs'):
            load_review(archive, '0' * 64)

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

    def reissue(self, *, edit_geometry=None, edit_capture=None, video=None, edit_camera=None,
                edit_report=None, edit_recipe=None):
        """Issue a new external fingerprint *and* refresh all dependent receipts."""
        recipe = self.recipe
        files = {k: v for k, v in self.files.items() if k != 'manifest.json'}
        evidence = recipe['review']['evidence']

        def read(name):
            return json.loads(files[evidence[name]['path']])

        def write(ref, data):
            files[ref['path']] = data
            ref['sha256'] = digest(data)

        def encode(value):
            return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()

        def update(name, value):
            # Preserve the original bytes of unaffected reports, including
            # Blender's line endings. A stray re-encoding also breaks the seal.
            if encode(read(name)) != encode(value):
                write(evidence[name], encode(value))

        geometry, view = read('geometry.json'), read('viewer_manifest')
        capture, native = read('capture/browser.json'), read('blender-parity.json')
        if edit_geometry:
            edit_geometry(geometry)
            update('geometry.json', geometry)
            recipe['equipment_contact']['evidence']['geometry'] = evidence['geometry.json']
            view['geometry_sha256'] = evidence['geometry.json']['sha256']
        if edit_camera:
            edit_camera(view['cases'][1])
        update('viewer_manifest', view)
        capture['manifest_sha256'] = native['manifest_sha256'] = evidence['viewer_manifest']['sha256']
        if video:
            write(recipe['outputs']['loop'], video)
            capture['video'].update(sha256=digest(video), bytes=len(video))
        if edit_capture:
            edit_capture(capture['video'])
        if edit_report:
            edit_report(capture)
        update('capture/browser.json', capture)
        update('blender-parity.json', native)
        update(FOLD_RECORDING, fold_recording_binding(
            capture['video'], read('motion.json'), evidence['geometry.json']['sha256'],
            evidence['viewer_manifest']['sha256'], recipe['outputs']['glb']['sha256'],
            evidence['capture/browser.json']['sha256']))
        receipt = read('viewer_receipt')
        receipt['manifest_sha256'] = evidence['viewer_manifest']['sha256']
        receipt['evidence'] = {name: evidence[name]['sha256'] for name in receipt['evidence']}
        update('viewer_receipt', receipt)
        if edit_recipe:
            edit_recipe(recipe, files)
        files['recipe.json'] = encode(recipe)
        files['manifest.json'] = encode(manifest(files, recipe))
        return archive_bytes(files)

    def test_reissuing_without_a_change_preserves_the_trusted_study(self):
        if FOLD_RECORDING not in self.recipe['review']['evidence']:
            self.skipTest('Requires the fold recording')
        data = self.reissue()
        self.assertEqual(browser_review(data, digest(data))['engineering'], 'BLOCKED')

    def test_reissued_claims_cannot_override_the_measured_study(self):
        for section, field, value in [('source_rights', 'redistribution', 'approved'),
                                      ('review', 'movement_approved', True),
                                      ('equipment_contact', 'anatomy', 'PASS')]:
            with self.subTest(field=field):
                recipe = json.loads(self.files['recipe.json'])
                recipe[section][field] = value
                self.assert_denied(self.reseal(None, None, recipe), 'recipe fields')
        for name, changes in [('viewer_receipt', dict(human_approval='PASS')), (FOLD_RECORDING, dict(frames=49))]:
            if name not in self.recipe['review']['evidence']:
                continue
            path = self.recipe['review']['evidence'][name]['path']
            row = dict(json.loads(self.files[path]), **changes)
            self.assert_denied(self.reseal(path, json.dumps(row).encode()), 'receipt fields')

    def test_reissued_roles_and_run_dependent_fields_are_constrained(self):
        if FOLD_RECORDING not in self.recipe['review']['evidence']:
            self.skipTest('Requires the fold recording')

        def move(recipe, files):
            ref = recipe['review']['evidence']['rig-calibration.json']
            files['elsewhere.json'] = files.pop(ref['path'])
            ref['path'] = 'elsewhere.json'

        def append(recipe, files):
            files['alternate.json'] = b'{"status":"PASS"}'
            recipe['review']['evidence']['alternate'] = dict(path='alternate.json', sha256=digest(files['alternate.json']))

        for edit in (move, append):
            self.recipe = json.loads(self.files['recipe.json'])
            self.assert_denied(self.reissue(edit_recipe=edit), 'roles or paths')
        self.recipe = json.loads(self.files['recipe.json'])
        self.assert_denied(self.reissue(edit_report=lambda c: c.update(seconds={'status': 'PASS'})), 'capture time')
        self.recipe = json.loads(self.files['recipe.json'])
        ref = self.recipe['review']['evidence']['wrist-mounted.glb.gltf.json']
        report = dict(json.loads(self.files[ref['path']]), uri='outputs/wrong.glb')
        self.files = dict(self.files)
        self.files[ref['path']] = json.dumps(report).encode()
        ref['sha256'] = digest(self.files[ref['path']])
        self.assert_denied(self.reissue(), 'different model path')

    def test_reissued_path_study_needs_authored_samples_and_actual_pad_witnesses(self):
        if self.expected != '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf':
            self.skipTest('Cycle 013 path study regression fixture')

        def remove_pose(geometry):
            for rows in (geometry['measurements'], geometry['shoulder_transport']['readings']):
                rows.remove(next(row for row in rows if row['time_s'] == 1/30))
            geometry['samples'] -= 1

        def index(geometry):
            row = next(row for row in geometry['measurements'] if row['time_s'] == .5)
            return row['pads']['index']

        cases = (
            ('off-grid pose', remove_pose, 'authored'),
            ('duplicate time', lambda g: g['measurements'][1].update(time_s=0.), 'authored'),
            ('false timestamp', lambda g: g['measurements'][2].update(time_s=False), 'authored'),
            ('failed pad', lambda g: index(g).update(passed=False, patch_faces=[]), 'index'),
            ('failed pad with faces', lambda g: index(g).update(passed=False), 'index'),
            ('changed area within limits', lambda g: index(g).update(patch_area_m2=.00004), 'trusted'),
            ('witness', lambda g: index(g)['nearest_sample'].update(gap_m=.001), 'witness'),
            ('shared patch', lambda g: g['shared_patch_faces']['middle'].pop(), 'shared'),
            ('solid', lambda g: g['measurements'][1]['entering_faces']['shaft'].append(1), 'equipment_pass'),
        )
        for label, mutate, message in cases:
            with self.subTest(label=label):
                self.recipe = json.loads(self.files['recipe.json'])
                changed = self.reissue(edit_geometry=mutate)
                self.assert_denied(changed, message)

    def test_reissued_camera_or_frame_hash_cannot_replace_a_trusted_capture(self):
        if FOLD_RECORDING not in self.recipe['review']['evidence']:
            self.skipTest('Requires the fold recording')
        for edit in (dict(edit_camera=lambda case: case.update(contextDistance=10.)),
                     dict(edit_capture=lambda video: video['frames_sha256'].reverse())):
            self.recipe = json.loads(self.files['recipe.json'])
            changed = self.reissue(**edit)
            self.assert_denied(changed, 'trusted')

    def test_reissued_path_study_with_real_previous_recording(self):
        prior = Path(os.environ['FMS_CURL_REVIEW_ZIP']).resolve().parents[1] / 'curl-profile-evening-012-first/review.zip'
        if not prior.is_file() or self.expected != '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf':
            self.skipTest('Requires both Cycle 012 and 013 archives')
        previous = prior.read_bytes()
        self.assertEqual(digest(previous), '2c050f54a2b875be6edd1390e2a43eb33aedb32645a0653d172f1c536b66815b')
        self.assertEqual(browser_review(previous, digest(previous))['engineering'], 'BLOCKED')
        with ZipFile(io.BytesIO(previous)) as bundle:
            old = bundle.read(json.loads(bundle.read('recipe.json'))['outputs']['loop']['path'])
        changed = self.reissue(video=old)
        self.assert_denied(changed, 'trusted')


if __name__ == '__main__':
    unittest.main()
