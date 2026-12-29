"""The independent family reader rejects stale, wrong and corrupt evidence."""

from io import BytesIO
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from exercise_family_acceptance import ARTIFACTS, check, decode_model, digest, encoded, native_gate, pinned, read, reopen_media
from exercise_family_acceptance import browser_gate, khronos_gate, main
from consumer_bundle import stored_zip
from exercise_review_check import check_batch


class FamilyAcceptanceTests(unittest.TestCase):
    def test_khronos_report_binds_exact_glb_and_retains_warning(self):
        glb_sha = digest(b'diagnostic GLB')
        warning = dict(severity=1, code='NODE_SKINNED_MESH_NON_ROOT', message='Skinned mesh is not root.',
                       pointer='/nodes/164')
        dispositions = {warning['code']: 'Accepted for local preview after browser parity.'}
        issues = dict(truncated=False, numErrors=0, numWarnings=1, numInfos=1, numHints=0,
                      messages=[warning, dict(severity=2, code='NODE_EMPTY', message='Empty node.')])
        report = dict(glb_sha256=glb_sha, mimeType='model/gltf-binary', status='PASS',
                      validatorVersion='2.0.0-dev.3.10', issues=issues, warning_dispositions=dispositions)
        measured = khronos_gate(report, glb_sha)
        self.assertEqual(measured['warnings'], [warning])
        self.assertEqual(measured['warning_dispositions'], dispositions)
        self.assertEqual((measured['numErrors'], measured['numWarnings'], measured['numInfos']), (0, 1, 1))

        for changes, error in (
            (dict(glb_sha256=digest(b'other GLB')), 'glb_sha256'),
            (dict(status='FAIL'), 'status'),
            (dict(warning_dispositions={}), 'warning disposition'),
            (dict(warning_dispositions={warning['code']: '  '}), 'warning disposition'),
        ):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, error):
                khronos_gate(dict(report, **changes), glb_sha)

        for changes, error in (
            (dict(truncated=True), 'untruncated'),
            (dict(truncated=0), 'untruncated'),
            (dict(messages=[]), 'Inconsistent'),
            (dict(messages={}), 'issue list'),
            (dict(messages=[dict(warning, severity=True)]), 'Malformed Khronos issue'),
            (dict(numErrors=0.0), 'Malformed Khronos severity counts'),
            (dict(numWarnings=True), 'Malformed Khronos severity counts'),
            (dict(numInfos=-1), 'Malformed Khronos severity counts'),
            (dict(numHints='0'), 'Malformed Khronos severity counts'),
            (dict(numWarnings=0, numInfos=2), 'Inconsistent'),
            (dict(numErrors=1, numWarnings=0, messages=[dict(warning, severity=0), issues['messages'][1]]),
             'contains errors'),
        ):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, error):
                khronos_gate(dict(report, issues=dict(issues, **changes)), glb_sha)

    def test_khronos_report_requires_its_own_pin(self):
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        path = folder / 'diagnostic.glb.gltf.json'
        data = b'{"status":"PASS"}'
        path.write_bytes(data)
        self.assertEqual(read(path, digest(data)), data)
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch: diagnostic.glb.gltf.json'):
            read(path, digest(b'other report'))

    def test_standalone_khronos_pin_is_opt_in(self):
        pin = digest(b'report')
        args = ['receiver', 'test', 'push-up', '--sha256', digest(b'manifest')]
        for options, expected in (([], None), (['--khronos-sha256', pin], pin)):
            stdout = BytesIO()
            with self.subTest(options=options), patch.object(sys, 'argv', args + options), \
                    patch('exercise_family_acceptance.check', return_value={}) as replay, \
                    patch('builtins.print', side_effect=lambda value: stdout.write(value.encode())):
                self.assertEqual(main(), 2)
                self.assertEqual(replay.call_args.kwargs['khronos_sha'], expected)

    def test_batch_refuses_reissued_manifest_with_stale_or_missing_evidence(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        scope = root / 'outputs' / 'factory29-test'
        source = scope / 'push-up'
        trial = scope / 'retarget' / 'push-up'
        source.mkdir(parents=True)
        trial.mkdir(parents=True)
        review = dict.fromkeys(('technique', 'appearance', 'safety', 'licensing', 'brand'), 'pending')
        current = dict(source_receipt=dict(registry_sha256='a' * 64), human_review=review)
        stale = dict(current, source_receipt=dict(registry_sha256='b' * 64))
        receipt = source / 'add-exercise.json'
        path = trial / 'family-retarget.json'
        manifest = dict(schema='fms-family-retarget/1', variation_id='push-up', validated_export=False,
                        public_ready=False, evidence_scope='diagnostic target geometry', human_review=review,
                        artifacts={})

        def receive(record, expected_error, *, manifest_pin=None, **changes):
            raw = encoded(record) + b'\n'
            receipt.write_bytes(raw)
            pin = digest(raw)
            data = encoded(dict(manifest, source_receipt=dict(path=receipt.relative_to(root).as_posix(),
                                                            sha256=pin), **changes))
            path.write_bytes(data)
            report, status = check_batch([], [], [('push-up', 'test', manifest_pin or digest(data), pin, None, None)])
            self.assertEqual((status, report['verified'], report['blocked']), (1, 0, 0))
            self.assertIs(report['public_ready'], False)
            row, = report['reviews']
            self.assertEqual(row['integrity'], 'NOT VERIFIED')
            self.assertIn(expected_error, row['error'])
            self.assertIs(row['public_ready'], False)
            self.assertNotIn('engineering', row)

        with patch('add_exercise.family_folder', return_value=source), \
                patch('add_exercise.family_recipe', return_value=current), \
                patch('exercise_family_acceptance.ROOT', root):
            receive(stale, 'Stale or wrong family source receipt')
            receive(current, 'Wrong diagnostic artifact set')
            artifacts = {name: dict(path=(trial / name).relative_to(root).as_posix(),
                                    sha256=digest(b'absent')) for name in ARTIFACTS}
            receive(current, 'motion.json', artifacts=artifacts)
            receive(current, 'Evidence fingerprint mismatch: family-retarget.json',
                    manifest_pin=digest(b'previous manifest'))
            for domain in review:
                with self.subTest(domain=domain):
                    receive(current, 'human_review', human_review=dict(review) | {domain: 'approved'})
            receive(current, 'public_ready', public_ready=True)
            receive(current, 'validated_export', validated_export=True)

    def test_shared_receiver_preserves_scoped_pass_and_blocked_exit(self):
        manifest_pin, source_pin = digest(b'manifest'), digest(b'source')
        result = dict(integrity='PASS', engineering='BLOCKED', gates={'native_parity': 'PASS'},
                      validated_export=False, public_ready=False)
        row = ('push-up', 'test', manifest_pin, source_pin, None, None)
        with patch('exercise_family_acceptance.check', return_value=result) as replay:
            report, status = check_batch([], [], [row])
        self.assertEqual((status, report['verified'], report['blocked']), (2, 1, 1))
        self.assertEqual({key: report['reviews'][0][key] for key in result}, result)
        replay.assert_called_once_with('test', 'push-up', manifest_pin, source_sha=source_pin,
                                       native_sha=None, media_sha=None)

    def test_independent_file_pin_refuses_changed_bytes(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        report = root / 'family-retarget.json'
        report.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            read(report, digest(b'original'))

    def test_manifest_member_requires_a_digest_before_reading(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        path = root / 'source-plan.json'
        reference = {'path': path.name}
        with patch('exercise_family_acceptance.ROOT', root), patch.object(Path, 'open') as opened:
            for bad in (None, '', '0' * 63, 'A' * 64, 42):
                with self.subTest(pin=bad), self.assertRaisesRegex(ValueError, 'lowercase SHA-256'):
                    pinned(path, dict(reference, sha256=bad))
            opened.assert_not_called()

    def test_geometry_decoder_consumes_the_checked_bytes(self):
        metadata = encoded({'asset': {'version': '2.0'}})
        metadata += b' ' * (-len(metadata) % 4)
        binary = b'\0\1\2\3'
        size = 28 + len(metadata) + len(binary)
        model = (struct.pack('<4sIII4s', b'glTF', 2, size, len(metadata), b'JSON') + metadata
                 + struct.pack('<I4s', len(binary), b'BIN\0') + binary)
        with patch.object(Path, 'read_bytes') as reread:
            document, payload = decode_model(model)
            self.assertEqual(document, {'asset': {'version': '2.0'}})
            self.assertEqual(bytes(payload), binary)
            reread.assert_not_called()
        for broken in (model[:-1], model[:8] + struct.pack('<I', size + 1) + model[12:] + b'\0',
                       model.replace(b'BIN\0', b'JSON')):
            with self.subTest(model=broken), self.assertRaisesRegex(ValueError, 'GLB'):
                decode_model(broken)

    def test_manifest_pin_does_not_make_a_stale_source_receipt_current(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        scope = root / 'outputs' / 'factory29-test'
        source = scope / 'push-up'
        trial = scope / 'retarget' / 'push-up'
        source.mkdir(parents=True)
        trial.mkdir(parents=True)
        receipt = source / 'add-exercise.json'
        receipt.write_bytes(encoded({'license': 'invalid'}) + b'\n')
        manifest = encoded(dict(schema='fms-family-retarget/1', variation_id='push-up', validated_export=False,
                                public_ready=False, evidence_scope='diagnostic target geometry',
                                source_receipt=dict(path=receipt.relative_to(root).as_posix(),
                                                    sha256=digest(receipt.read_bytes()))))
        (trial / 'family-retarget.json').write_bytes(manifest)
        with patch('add_exercise.family_folder', return_value=source), \
                patch('add_exercise.family_recipe') as rebuild, \
                self.assertRaisesRegex(ValueError, 'sha256'):
            check('test', 'push-up', digest(manifest), source_sha=digest(b'other source revision'))
        rebuild.assert_not_called()
        with patch('add_exercise.family_folder', return_value=source), \
                patch('add_exercise.family_recipe', return_value={'license': 'CC0-1.0'}), \
                patch('exercise_family_acceptance.ROOT', root), \
                self.assertRaisesRegex(ValueError, 'Stale or wrong family source receipt'):
            check('test', 'push-up', digest(manifest))

    def test_native_parity_recomputes_strict_threshold_and_requires_all_samples(self):
        plan = dict(samples=[dict(time=0, vertices=10), dict(time=1, vertices=10)])
        rows = [dict(time=t, vertices=10, joints=163, skin_m=0, joint_m=0, passed=True) for t in (0, 1)]
        report = dict(variation='push-up', public_ready=False, tolerance_m=1e-5, glb_sha256='g',
                      motion_sha256='m', samples_sha256='p', blender='4.5.11 LTS', status='PASS', samples=rows)
        args = (plan, 'g', 'm', 'p', 'push-up')
        self.assertEqual(native_gate(report, *args), 'PASS')
        rows[0].update(skin_m=1e-5, passed=False)
        report['status'] = 'FAIL'
        self.assertEqual(native_gate(report, *args), 'FAIL')
        for incorrect in (dict(status='unknown'), dict(samples=rows[:1]), dict(glb_sha256='other'),
                          dict(blender='4.4.0')):
            with self.subTest(incorrect=incorrect), self.assertRaises(ValueError):
                native_gate(dict(report, **incorrect), *args)
        rows[0].update(skin_m=float('nan'))
        with self.assertRaisesRegex(ValueError, 'finite'):
            native_gate(report, *args)

    def test_browser_report_requires_both_viewports_and_exact_bindings(self):
        plan = dict(samples=[dict(time=t, vertices=10) for t in (0, 1)])
        samples = [dict(time=t, pixels=pixels, vertices=10, joints=163, skin_m=0, joint_m=9.99e-6)
                   for pixels in (320, 960) for t in (0, 1)]
        playback = [dict(pixels=pixels, joints=163, endpoint_s=1) for pixels in (320, 960)]
        report = dict(variation='push-up', glb_sha256='g', samples_sha256='p', status='PASS', errors=[],
                      chromium='145.0.7632.6', samples=samples, playback=playback)
        args = (plan, 'g', 'p', 'push-up', 1)
        self.assertEqual(browser_gate(report, *args)['samples'], 4)
        cases = (
            (dict(glb_sha256='wrong'), 'glb_sha256'),
            (dict(samples_sha256='wrong'), 'samples_sha256'),
            (dict(status='unknown'), 'status'),
            (dict(errors=['page error']), 'errors'),
            (dict(samples=samples[:-1]), 'sample schedule'),
            (dict(samples=[samples[0], *samples[:-1]]), 'sample time'),
            (dict(samples=[*samples[:2], *samples[:2]]), 'pixels'),
            (dict(playback=playback[:1]), 'playback evidence'),
            (dict(playback=[playback[0], playback[0]]), 'pixels'),
            (dict(playback=[playback[0], dict(playback[1], endpoint_s=0.9)]), 'GLB clock'),
        )
        for changes, message in cases:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                browser_gate(dict(report, **changes), *args)
        for field in ('skin_m', 'joint_m'):
            for value in (-1e-9, 1e-5, 1.1e-5, float('nan'), float('inf'), False):
                bad = [dict(samples[0], **{field: value}), *samples[1:]]
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, 'parity|finite'):
                    browser_gate(dict(report, samples=bad), *args)

    def test_browser_evidence_requires_its_own_pin(self):
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        path = folder / 'browser.json'
        path.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch: browser.json'):
            read(path, digest(b'other report'))
        with patch('add_exercise.family_folder', return_value=folder), \
                self.assertRaisesRegex(ValueError, 'independent report SHA-256'):
            check('test', 'push-up', digest(b'manifest'), browser_run='capture', media_sha=digest(b'zip'))

    def setUp(self):
        self.binding = dict(variation_id='push-up', glb_sha256='g', motion_sha256='m',
                            source_receipt_sha256='r', manifest_sha256=digest(b'manifest'))
        self.clock = dict(fps=24, duration_s=37 / 24)
        self.poster = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 64, 64)
        self.capture = dict(schema='fms-family-capture/1', **self.binding, video_sha256=digest(b'video'),
                            poster_sha256=digest(self.poster),
                            view=dict(fps=24, frames=37, duration_s=37 / 24, width=64, height=64, poster_frame=0))

    def bundle(self, capture=None, **overrides):
        files = {'diagnostic.glb': b'model', 'recording.mp4': b'video', 'poster.png': self.poster,
                 'capture.json': encoded(self.capture if capture is None else capture)}
        return stored_zip(files | overrides)

    def test_zip_media_binds_exact_target_before_decode(self):
        with patch('consumer_source.measure_film', return_value={'decoded': {'sha256': 'decoded'}}) as decode:
            value = reopen_media(self.bundle(), b'model', self.binding, self.clock)
            self.assertEqual(value['frames'], 37)
            decode.assert_called_once_with(self.capture['view'], b'video', self.poster, audit=True, recipe_fps=24)
            decode.reset_mock()
            cases = (
                (self.bundle(dict(self.capture, variation_id='jumping-jack')), 'variation_id'),
                (self.bundle(dict(self.capture, source_receipt_sha256='stale')), 'source_receipt_sha256'),
                (self.bundle(dict(self.capture, manifest_sha256=digest(b'other manifest'))), 'manifest_sha256'),
                (self.bundle({key: value for key, value in self.capture.items() if key != 'manifest_sha256'}),
                 'manifest_sha256'),
                (self.bundle(**{'diagnostic.glb': b'wrong'}), 'wrong GLB'),
                (self.bundle(**{'recording.mp4': b'wrong'}), 'video_sha256'),
                (self.bundle(**{'../poster.png': self.poster}), 'directory'),
                (self.bundle(dict(self.capture, view=dict(self.capture['view'], frames=36))), 'frames'),
            )
            for data, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    reopen_media(data, b'model', self.binding, self.clock)
            decode.assert_not_called()

    def test_zip_crc_and_compression_fail_before_decode(self):
        intact = self.bundle()
        with patch('consumer_source.measure_film') as decode:
            with ZipFile(BytesIO(intact)) as archive:
                self.assertIsNone(archive.testzip())
                video = archive.getinfo('recording.mp4')
            payload = video.header_offset + 30 + len(video.filename) + len(video.extra)
            corrupted = intact[:payload] + b'X' + intact[payload + 1:]
            with self.assertRaisesRegex(BadZipFile, 'CRC.*recording.mp4'):
                reopen_media(corrupted, b'model', self.binding, self.clock)
            with self.assertRaisesRegex(ValueError, 'ZIP footer or size'):
                reopen_media(intact[:-1], b'model', self.binding, self.clock)
            decode.assert_not_called()
        compressed = BytesIO()
        with ZipFile(BytesIO(self.bundle())) as original, ZipFile(compressed, 'w', ZIP_DEFLATED) as changed:
            for name in original.namelist():
                changed.writestr(name, original.read(name))
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            reopen_media(compressed.getvalue(), b'model', self.binding, self.clock)


if __name__ == '__main__':
    unittest.main()
