"""Consumer integrity controls. Run with --real EXPORT CATALOG_SHA to repeat on private bytes."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
import consumer_bundle as bundle
import consumer_decode as decode
import consumer_source as source
from exercise_variations import SQUAT, VARIATIONS, capability, request_for
from fns_crosswalk import BODYWEIGHT, FULL, select_preview
from squat_portable import digest, encoded, json_record


KEY = ('Goblet Squat', BODYWEIGHT)
REAL = None


def fixture():
    """Tiny stand-ins isolate the container. These bytes cannot pass the actual source check."""
    assets = {name: ('test-' + name).encode() for name in bundle.ROLES}
    row = capability(SQUAT)
    record = dict(schema='fms-consumer-source/1', review_sha256=digest(b'test review'),
                  request=request_for(SQUAT, dict(arm_path='counterbalance', duration_s=4)),
                  rig=row['rig'], source_revision_sha256=row['source_revision_sha256'],
                  motion=dict(sha256='0' * 64, license='MIT'), evidence=dict(
                      contact='PASS', gltf_errors=0, contact_profile=source.PLANTED,
                      samples=241, recording=source.RECORDING_SCHEMA,
                      sha256={'sole-motion.json': '1' * 64, 'strict-motion.json': '2' * 64}),
                  rights=dict(motion_license='MIT', reference=dict(rights_review='unreviewed', included_media=False),
                              notices_sha256={name: digest(assets[name]) for name in bundle.NOTICES}),
                  presentation=dict(camera='front', fps=30, duration_s=4, frames=120),
                  approval=dict(technical='PASS', movement='unapproved', anatomy='unapproved',
                                redistribution='unreviewed', public_ready=False),
                  blocker=row['blocker'], files_sha256={k: digest(v) for k, v in assets.items()})
    return record, assets


def timeline_fixture(assets):
    return patch.dict(decode.TIMELINES, {digest(assets['preview.mp4']): digest(b'test timeline')})


class ConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binding = select_preview(*KEY)
        if REAL:
            directory, expected = REAL
            cls.catalog = (directory / 'catalog.json').read_bytes()
            if digest(cls.catalog) != expected:
                raise ValueError('Wrong real catalog')
            cls.data = next(directory.glob('*.zip')).read_bytes()
        else:
            record, assets = fixture()
            # Only this test class recognizes the synthetic source fingerprint.
            pins = patch.dict(source.STUDIES, {SQUAT: {record['review_sha256']: digest(encoded(record))}})
            pins.start()
            cls.addClassCleanup(pins.stop)
            cls.enterClassContext(timeline_fixture(assets))
            cls.data, cls.catalog = bundle.package(cls.binding, record, assets, True)
        cls.manifest, cls.plan = bundle.reopen(cls.data, cls.catalog, digest(cls.catalog), *KEY)
        cls.source = cls.manifest['source']
        cls.files, _ = bundle.read_members(cls.data)
        cls.assets = {name: value for name, value in cls.files.items() if name != 'manifest.json'}
        if 'model.glb' not in cls.assets:
            raise ValueError('Use an export with a model for the full tamper controls')

    def reject(self, data, catalog=None):
        # Reissue the envelope hashes, so failures exercise the inner checks too.
        if catalog is None:
            catalog = encoded(bundle.catalog_for(self.manifest, data))
        with self.assertRaises(ValueError):
            bundle.reopen(data, catalog, digest(catalog), *KEY)

    def test_offline_roundtrip_and_reproducible_media_only_variant(self):
        self.assertEqual(bundle.package(self.binding, self.source, self.assets, True), (self.data, self.catalog))
        self.assertEqual(self.manifest['schema'], 'fms-consumer-bundle/1')
        self.assertEqual(self.manifest['status'], 'TECHNICAL_PREVIEW')
        self.assertIs(self.manifest['public_ready'], False)
        self.assertEqual(self.manifest['binding'], self.binding)
        self.assertEqual(self.manifest['files'][0]['mime'], 'video/mp4')
        self.assertEqual(self.plan['film']['bundle']['path'], digest(self.data) + '.zip')
        self.assertEqual(len(self.plan['members']), len(self.files))
        for member in self.plan['members']:
            start = member['start']
            content = self.data[start:start + member['bytes']]
            self.assertEqual(content, self.files[member['path']])
            self.assertEqual(digest(content), member['sha256'])
        alt, index = bundle.package(self.binding, self.source, self.assets, False)
        manifest, plan = bundle.reopen(alt, index, digest(index), *KEY)
        self.assertEqual(manifest['film_id'], self.manifest['film_id'])
        self.assertNotIn('model', {m['role'] for m in plan['members']})
        self.assertNotEqual(self.catalog, index)
        self.reject(alt, self.catalog)
        self.reject(self.data, index)
        for text in [self.catalog, self.files['manifest.json'], bundle.player_html(self.plan)]:
            self.assertNotRegex(text.lower(), rb'localhost|127\.0\.0\.1|\b[a-z]:[/\\]|file:///|password=|token=')

    def test_missing_and_tampered_binary_and_notice_members(self):
        for name in self.assets:
            with self.subTest(missing=name):
                self.reject(bundle.stored_zip({k: v for k, v in self.files.items() if k != name}))
            with self.subTest(changed=name):
                changed = self.files[name]
                modified = bytes([changed[0] ^ 1]) + changed[1:]
                self.reject(bundle.stored_zip({**self.files, name: modified}))
        self.reject(bundle.stored_zip(self.assets))

    def test_invalid_paths_duplicate_files_compression_and_header_mismatch(self):
        for path in ['../preview.mp4', 'media/../preview.mp4', '/preview.mp4', 'C:/preview.mp4',
                     'media\\preview.mp4', 'https://localhost/preview.mp4', 'PREVIEW.MP4']:
            bad = dict(self.files)
            bad[path] = bad.pop('preview.mp4')
            with self.subTest(path=path):
                self.reject(bundle.stored_zip(bad))
        for duplicate in (True, False):
            stream = BytesIO()
            with ZipFile(stream, 'w', compression=0 if duplicate else ZIP_DEFLATED) as archive:
                for key, data in self.files.items():
                    archive.writestr(key, data)
                if duplicate:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore', UserWarning)
                        archive.writestr('manifest.json', self.files['manifest.json'])
            self.reject(stream.getvalue())
        self.reject(self.data.replace(b'preview.mp4', b'changed.mp4', 1))
        self.reject(self.data + b'extra')
        self.reject(self.data[:-1])
        self.reject(b'prefix' + self.data)

    def test_rewritten_manifest_cannot_relabel_provenance_licensing_or_review(self):
        view = self.source['presentation']
        other_camera = 'front' if view['camera'] == 'side' else 'side'
        other_duration = 3 if view['duration_s'] == 4 else 4
        for path, value in [
            (('schema',), 'fms-consumer-bundle/2'), (('public_ready',), True), (('ready',), True),
            (('development_only',), False), (('status',), 'APPROVED'), (('review', 'movement_approved'), True),
            (('review', 'redistribution_approved'), True), (('review', 'appearance_approved'), 1),
            (('review', 'artwork_approved'), True), (('review', 'anatomy_approved'), True),
            (('review', 'safety_approved'), True), (('binding', 'mapping'), 'confirmed'),
            (('binding', 'movementId'), 'Tempo Squat'), (('binding', 'equipment'), FULL),
            (('movements_sha256',), '1' * 64), (('source', 'motion', 'sha256'), '2' * 64),
            (('source', 'review_sha256'), '3' * 64), (('source', 'review_sha256'), []),
            (('source', 'rights', 'notices_sha256', 'ATTRIBUTION.md'), '3' * 64),
            (('source', 'evidence', 'contact'), 'BLOCKED'), (('source', 'approval', 'public_ready'), True),
            (('source', 'request', 'parameters', 'duration_s'), other_duration),
            (('source', 'presentation', 'fps'), 25), (('source', 'presentation', 'camera'), other_camera),
            (('source', 'request', 'equipment'), {'barbell': 1}),
            (('files', 0, 'mime'), 'text/html'), (('files', 0, 'path'), '../preview.mp4'),
            (('files', 0, 'bytes'), 1), (('film_id',), '4' * 64)]:
            bad = deepcopy(self.manifest)
            parent = bad
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            bad['source_sha256'] = digest(encoded(bad['source']))
            with self.subTest(path=path):
                self.assertNotEqual(encoded(bad), self.files['manifest.json'])
                data = bundle.stored_zip({**self.files, 'manifest.json': encoded(bad)})
                self.reject(data, encoded(bundle.catalog_for(bad, data)))

    def test_even_rehashed_media_must_match_independent_source(self):
        for name in ('preview.mp4', 'model.glb', 'poster.png', 'licenses/MPFB-LICENSE.md'):
            bad = deepcopy(self.manifest)
            content = b'substitute'
            bad['source']['files_sha256'][name] = digest(content)
            bad['source_sha256'] = digest(encoded(bad['source']))
            member, = [item for item in bad['files'] if item['path'] == name]
            member.update(bytes=len(content), sha256=digest(content))
            with self.subTest(name=name):
                data = bundle.stored_zip({**self.files, name: content, 'manifest.json': encoded(bad)})
                self.reject(data, encoded(bundle.catalog_for(bad, data)))

    def test_canonical_json_and_catalog_revision_are_required(self):
        for raw in [self.files['manifest.json'] + b'\n', b'{"status":"APPROVED",' + self.files['manifest.json'][1:],
                    b'{"invalid":NaN}', b'{}']:
            self.reject(bundle.stored_zip({**self.files, 'manifest.json': raw}))
        with self.assertRaisesRegex(ValueError, 'catalog fingerprint'):
            bundle.reopen(self.data, self.catalog, '9' * 64, *KEY)
        for key, value in [('schema', 'future'), ('public_ready', True), ('movements_sha256', 'f' * 64),
                           ('development_only', False), ('films', []), ('approved', True)]:
            self.reject(self.data, encoded({**json_record(self.catalog), key:value}))
        index = json_record(self.catalog)
        index['films'][0]['bundle']['path'] = 'G:/private.zip'
        self.reject(self.data, encoded(index))

    def test_wrong_workout_keys(self):
        for pair in [('Goblet Squat', FULL), ('Goblet Squat', 'Bodyweight'), ('Bodyweight Squat', BODYWEIGHT),
                     ('Push-Up', BODYWEIGHT), ('Farmer Carry', 'Dumbbells Only'), ('UNKNOWN', BODYWEIGHT)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                bundle.reopen(self.data, self.catalog, digest(self.catalog), *pair)

    def inspection_proof(self):
        if REAL:
            return bundle.probe_members(self.data, self.plan)
        video = digest(self.assets['preview.mp4'])
        table = dict(schema='fms-decoded-timeline/1', video_sha256=video, time_base='1/15360',
                     width=512, height=512, pixel_format='yuv420p',
                     frames=[[i*512, 512, digest(str(i).encode())] for i in range(120)])
        pin = digest(encoded(table))
        self.enterContext(patch.dict(decode.TIMELINES, {video: pin}))
        return dict(decoded=dict(registered=True, sha256=pin, timeline=table))

    def inspection_folder(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(bundle, 'ROOT', root))
        path = root / 'work'
        path.mkdir()
        return path

    def test_inspection_is_separate_and_bound_to_the_complete_reopened_zip(self):
        plain = bundle.player_html(self.plan)
        proof = self.inspection_proof()
        decoded = proof['decoded']
        page = bundle.player_html(self.plan, inspection=decoded)
        self.assertEqual(bundle.player_html(self.plan), plain)
        self.assertNotIn(b'function inspectionClock', plain)
        self.assertNotIn(b'function readPlanes', plain)
        self.assertNotIn(b'unsafe-inline', page)
        self.assertNotIn(b'/* CLOCK_FACTORY */', page)
        self.assertIn(encoded(decoded['timeline']), page)
        self.assertIn(self.plan['film']['bundle']['sha256'].encode(), page)
        self.assertNotRegex(page.lower(), rb'localhost|127\.0\.0\.1|\b[a-z]:[/\\]|file:///|password=|token=')
        self.assertLessEqual(len(page), bundle.MAX_INSPECTION)
        with self.assertRaises(ValueError):
            bundle.verify_player(self.plan, page)
        with self.assertRaises(ValueError):
            bundle.player_html(self.plan, preview=({}, self.data), inspection=decoded)
        data, catalog = bundle.package(self.binding, self.source, self.assets, False)
        _, other = bundle.reopen(data, catalog, digest(catalog), *KEY)
        self.assertNotEqual(bundle.player_html(other, inspection=decoded), page)
        self.assertNotIn('timeline', self.plan)

    def test_inspection_rejects_rehashed_clock_pixels_wrong_movie_and_unregistered_proofs(self):
        proof = self.inspection_proof()
        decoded = proof['decoded']
        table = decoded['timeline']
        for change in ['movie', 'time', 'duration', 'pixels', 'missing', 'extra', 'order', 'ready']:
            altered = deepcopy(table)
            rows = altered['frames']
            if change == 'movie':
                altered['video_sha256'] = '0'*64
            elif change == 'time':
                rows[7][0] += 1
            elif change == 'duration':
                rows[7][1] -= 1
            elif change == 'pixels':
                rows[7][2] = '1'*64
            elif change == 'missing':
                rows.pop()
            elif change == 'extra':
                rows.append(rows[-1])
            elif change == 'order':
                rows.reverse()
            else:
                altered['public_ready'] = True
            for pin in (decoded['sha256'], digest(encoded(altered))):
                with self.subTest(change=change, pin=pin), self.assertRaises(ValueError):
                    bundle.player_html(self.plan, inspection=dict(decoded, timeline=altered, sha256=pin))
        for flag in (False, 1, 'true', None):
            with self.assertRaises(ValueError):
                bundle.player_html(self.plan, inspection=dict(decoded, registered=flag))
        with patch.dict(decode.TIMELINES, {}, clear=True), self.assertRaises(ValueError):
            bundle.player_html(self.plan, inspection=decoded)

    def test_inspection_never_accepts_ordinary_or_resealed_edited_pages(self):
        folder = self.inspection_folder()
        page = folder / 'check.html'
        proof = self.inspection_proof()
        pin = bundle.inspect_player(self.plan, proof, page, write=True)
        self.assertEqual(pin, bundle.inspect_player(self.plan, proof, page))
        original = page.read_bytes()
        self.assertEqual(digest(original), pin)
        with self.assertRaises(FileExistsError):
            bundle.inspect_player(self.plan, proof, page, write=True)
        with self.assertRaises(ValueError):
            bundle.inspect_player(self.plan, proof, folder / 'check.zip', write=True)
        read = Path.read_text

        def changed_reader(path, *args, **kwargs):
            text = read(path, *args, **kwargs)
            if path.name == 'consumer_inspection.mjs':
                return text.replace("return 'Decoded pixels differ'", 'return null')
            return text

        with patch.object(Path, 'read_text', changed_reader):
            resealed = bundle.player_html(self.plan, inspection=proof['decoded'])
        self.assertNotEqual(resealed.split(b'<title>')[0], original.split(b'<title>')[0])
        for wrong in (bundle.player_html(self.plan), original + b' ', resealed,
                      original.replace(b'public_ready":false', b'public_ready":true'),
                      b'x' * (bundle.MAX_INSPECTION + 1)):
            page.write_bytes(wrong)
            with self.assertRaises(ValueError):
                bundle.inspect_player(self.plan, proof, page)
        page.write_bytes(bundle.player_html(self.plan))
        for missing in (None, {}, {'decoded': None}, {'decoded': False}):
            with self.assertRaises(ValueError):
                bundle.inspect_player(self.plan, missing, page)

    def test_inspection_command_only_decodes_the_reopened_registered_slices(self):
        folder = self.inspection_folder()
        archive, catalog, page = folder/'film.zip', folder/'catalog.json', folder/'check.html'
        archive.write_bytes(self.data)
        catalog.write_bytes(self.catalog)
        args = ['consumer_bundle.py', 'verify', str(archive), '--catalog', str(catalog),
                '--catalog-sha256', digest(self.catalog), '--movement-id', KEY[0], '--equipment', KEY[1]]
        proof = self.inspection_proof()
        for option in ('--write-inspection', '--inspection'):
            output = StringIO()
            with patch.object(sys, 'argv', [*args, option, str(page)]), redirect_stdout(output), \
                    patch.object(bundle, 'measure_film', return_value=proof) as probe:
                bundle.main()
            probe.assert_called_once_with(self.plan['film']['presentation'], self.assets['preview.mp4'],
                                          self.assets['poster.png'])
            receipt = json_record(output.getvalue().encode())
            self.assertEqual(receipt['inspection_sha256'], digest(page.read_bytes()))
            self.assertIsNone(receipt['player_sha256'])
            self.assertFalse(receipt['public_ready'])
        target = folder/'rejected.html'
        for fault in ('probe', 'source', 'zip', 'equipment', 'duplicate'):
            cmd = [*args, '--write-inspection', str(target)]
            if fault == 'equipment':
                cmd[cmd.index(KEY[1])] = FULL
            if fault == 'duplicate':
                cmd.extend(['--write-inspection', str(page)])
            archive.write_bytes(self.data + b' ' if fault == 'zip' else self.data)
            reject = ValueError('failed probe') if fault == 'probe' else AssertionError
            with self.subTest(fault=fault), patch.object(sys, 'argv', cmd), redirect_stdout(StringIO()), \
                    patch.dict(source.STUDIES, {}, clear=fault == 'source'), \
                    patch.object(bundle, 'measure_film', side_effect=reject), self.assertRaises(SystemExit) as exit:
                bundle.main()
            self.assertEqual(exit.exception.code, 1)
            self.assertFalse(target.exists())

    def test_current_studio_veto_supersedes_an_old_preview(self):
        for update in [dict(status='Engineering BLOCKED'), dict(action='planned'), dict(rig='other'),
                       dict(blocker='New blocker'), dict(source_revision_sha256='0' * 64)]:
            with self.subTest(update=update), patch.dict(VARIATIONS[SQUAT], update), self.assertRaises(ValueError):
                bundle.reopen(self.data, self.catalog, digest(self.catalog), *KEY)

    def test_withdrawn_or_invalid_timeline_blocks_even_an_offline_reopen(self):
        video = digest(self.assets['preview.mp4'])
        for pins in [{}, {video: 1}, {video: 'A'*64}, {video: '0'*63}]:
            with self.subTest(pins=pins), patch.dict(decode.TIMELINES, pins, clear=True), \
                    self.assertRaisesRegex(ValueError, 'timeline'):
                bundle.reopen(self.data, self.catalog, digest(self.catalog), *KEY)

    def test_rebuilt_page_must_match_the_trusted_player_and_film(self):
        html = bundle.player_html(self.plan)
        self.assertEqual(bundle.verify_player(self.plan, html), digest(html))
        for bad in [html.replace(b'Private technical preview', b'Approved'),
                    html.replace(b'candidate', b'confirmed'), html + b'<script></script>']:
            with self.assertRaisesRegex(ValueError, 'Player differs'):
                bundle.verify_player(self.plan, bad)

    def test_oversize_stops_before_opening_a_zip(self):
        with patch.object(bundle, 'ZipFile', side_effect=AssertionError('Unexpected ZIP read')):
            with self.assertRaisesRegex(ValueError, 'oversized'):
                bundle.reopen(bytes(bundle.MAX_BYTES + 1), self.catalog, digest(self.catalog), *KEY)
            with self.assertRaisesRegex(ValueError, 'catalog fingerprint'):
                bundle.reopen(self.data, bytes(bundle.MAX_JSON + 1), '0' * 64, *KEY)
            altered = bytearray(self.data)
            struct.pack_into('<I', altered, len(altered) - 12, 5000)
            self.reject(bytes(altered))

    def test_directory_overrides_are_refused_before_constructing_zip_entries(self):
        for offset, value in [(-42, b'PK\x06\x07'), (-14, b'\xff\xff'), (-12, b'\xff' * 4),
                              (-8, b'\x00' * 4), (-2, b'\x01\x00'), (-18, b'\x01\x00')]:
            altered = bytearray(self.data)
            altered[offset:len(altered) + offset + len(value)] = value
            with self.subTest(offset=offset), patch.object(bundle, 'ZipFile', side_effect=AssertionError):
                self.reject(bytes(altered))

    def test_local_and_central_metadata_cannot_disagree_even_with_reissued_catalog(self):
        # Offsets are relative to the first local and central headers.
        central = struct.unpack_from('<I', self.data, len(self.data) - 6)[0]
        for offset, value in [(6, b'\x08'), (8, b'\x08'), (14, b'\x00' * 4), (18, b'\xff' * 4),
                              (28, b'\x01'), (30, b'\x00'), (central+8, b'\x01'), (central+10, b'\x08'),
                              (central+16, b'\x00' * 4), (central+24, b'\xff' * 4),
                              (central+38, struct.pack('<I', 0o120777 << 16)),
                              (central+42, b'\x01'), (central+46, b'\x00')]:
            modified = self.data[:offset] + value + self.data[offset+len(value):]
            with self.subTest(offset=offset):
                self.assertNotEqual(self.data, modified)
                self.reject(modified)

    def test_probes_consume_verified_browser_ranges(self):
        with patch.object(bundle, 'measure_film') as measured:
            bundle.probe_members(self.data, self.plan)
            measured.assert_called_once_with(self.source['presentation'], self.assets['preview.mp4'],
                                             self.assets['poster.png'])

    def test_conflicting_headers_never_reach_any_payload_read(self):
        # Include the last member. An earlier valid GLB must never be read
        # while the rest of the file's layout is still unchecked.
        for member in self.plan['members']:
            header = member['start'] - 30 - len(member['path'])
            for field in (0, 4, 6, 8, 10, 12, 14, 18, 22, 26, 28, 30):
                altered = bytearray(self.data)
                altered[header + field] ^= 1
                with self.subTest(path=member['path'], field=field), \
                        patch.object(ZipFile, 'read', side_effect=AssertionError('Read before preflight')):
                    self.reject(bytes(altered))

    def test_inconsistent_central_offsets_and_special_files_never_read_payloads(self):
        directory = struct.unpack_from('<I', self.data, len(self.data)-6)[0]
        for name in sorted(self.files):
            for field, value in [(38, 0o120777 << 16), (42, 1), (42, directory-1)]:
                altered = bytearray(self.data)
                struct.pack_into('<I', altered, directory + field, value)
                with self.subTest(path=name, field=field), \
                        patch.object(ZipFile, 'read', side_effect=AssertionError('Read before preflight')):
                    self.reject(bytes(altered))
            directory += 46 + len(name)


class SourceCheckTests(unittest.TestCase):
    def test_fabricated_source_record_cannot_be_exported(self):
        with self.assertRaisesRegex(ValueError, 'Unregistered source'):
            bundle.package(select_preview(*KEY), *fixture(), True)
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            source.verified_inputs(SQUAT, b'data', '0' * 64, b'png')
        with self.assertRaisesRegex(ValueError, 'No verified'):
            source.verified_inputs('push-up', b'data', digest(b'data'), b'png')

    def test_reissued_studio_review_never_reaches_a_parser_or_decoder(self):
        with patch.object(source, 'verify_archive', side_effect=AssertionError), \
                patch.object(source.subprocess, 'run', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'Unregistered Studio review'):
                source.verified_inputs(SQUAT, b'reissued', digest(b'reissued'), b'poster')

    def test_midpoint_is_the_numbered_capture_and_the_whole_sequence_is_bound(self):
        view = dict(frames=4, poster_frame=2)
        # Chunk boundaries only. These test bytes never reach a decoder.
        def png(data):
            return (b'\x89PNG\r\n\x1a\n' + struct.pack('>I4sII', 13, b'IHDR', 512, 512) + bytes(9)
                    + struct.pack('>I4s', len(data), b'IDAT') + data + bytes(4)
                    + b'\0\0\0\0IEND\xaeB\x60\x82')
        frames = [png(data) for data in (b'first', b'down', b'bottom', b'up')]
        expected = digest(b''.join(frames))
        shifted = [frames[0] + frames[1][:1], frames[1][1:], *frames[2:]]
        self.assertEqual(digest(b''.join(shifted)), expected)
        for sequence, poster, valid in [(frames, frames[2], True), (frames, frames[1], False),
                                         (frames[:3]+[png(b'wrong')], frames[2], False),
                                         (shifted, frames[2], False),
                                         ([frames[1], frames[0], *frames[2:]], frames[2], False)]:
            with self.subTest(sequence=sequence, poster=poster), patch.object(
                    source, 'read_limited', side_effect=sequence) as read:
                if valid:
                    self.assertEqual(source.capture_sequence(Path('frames'), view, poster, expected), expected)
                    self.assertEqual([c.args[0].name for c in read.call_args_list],
                                     ['0000.png', '0001.png', '0002.png', '0003.png'])
                else:
                    with self.assertRaises(ValueError):
                        source.capture_sequence(Path('frames'), view, poster, expected)

    def test_audit_requires_a_valid_studio_run_and_matching_request(self):
        for run, arm, seconds in [('../run', 'low-arm', 4), ('0'*32, 'unknown', 4), ('0'*32, 'low-arm', 5)]:
            with self.subTest(run=run, arm=arm, seconds=seconds), self.assertRaises(ValueError):
                source.audit_run(run, '0'*64, arm, seconds)

    def test_reread_receipt_must_still_match_the_completed_job(self):
        with patch.object(source, 'delivery', return_value={}), \
                patch.object(source, 'read_limited', return_value=b'changed'), \
                patch.object(source, 'replay_motion', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'receipt changed'):
                source.audit_run('0'*32, digest(b'original'), 'low-arm', 4)

    def test_local_motion_proof_must_reproduce_even_after_reissuing_the_receipt(self):
        measured = dict(glb_sha256='a'*64, samples=121, status='PASS', checks=[dict(value=.001, limit=.02)])
        verdict = dict(technical_pass=True, errors=[], movement_approved=False,
                       appearance_approved=False, public_ready=False)
        pipeline = SimpleNamespace(aggregate=lambda folder: verdict, strict_motion=lambda model: measured)
        with patch.dict(sys.modules, validate_squat=pipeline):
            def replay(record):
                raw = encoded(record)
                hashes = {'strict-motion.json': digest(raw), source.MODEL: measured['glb_sha256']}
                with patch.object(source, 'read_limited', return_value=raw):
                    return source.replay_motion(Path('build'), hashes)

            self.assertEqual(replay(measured), 121)
            for change in (dict(samples=120), dict(checks=[]), dict(checks=[dict(value=.001, limit=1)])):
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Strict motion'):
                    replay({**measured, **change})
            verdict['technical_pass'] = False
            with self.assertRaisesRegex(ValueError, 'technical_pass'):
                replay(measured)

    def test_measurement_needs_the_selected_decoded_frame_and_actual_poster(self):
        view = dict(frames=120, fps=30, width=1, height=1, poster_frame=60, duration_s=4)
        with patch.object(source, 'check_video', return_value=dict(ticks_per_frame=512)), \
                patch.object(source, 'decoded_timeline', return_value={'registered': True}):
            for still in [b'abc', b'abd', b'zzZ', b'ab', b'']:
                with self.subTest(still=still), patch.object(source, 'decode_rgb', side_effect=[b'abc', still]) as rgb:
                    if still in (b'abc', b'abd'):
                        result = source.measure_film(view, b'movie', b'png')
                        self.assertTrue(result['decoded']['registered'])
                        self.assertEqual(result['poster_pts'], 30720)
                        self.assertEqual(result['poster_identical'], still == b'abc')
                    else:
                        with self.assertRaises(ValueError):
                            source.measure_film(view, b'movie', b'png')
                    self.assertEqual([c.args for c in rgb.call_args_list],
                                     [(b'movie', 'mov', 60), (b'png', 'png_pipe', 0)])

    def test_presentation_time_is_measured_on_every_decoded_frame(self):
        for fps in (25, 30):
            stream = dict(codec_name='h264', codec_type='video', pix_fmt='yuv420p', width=512, height=512,
                          r_frame_rate=f'{fps}/1', avg_frame_rate=f'{fps}/1', nb_frames=str(fps),
                          time_base=f'1/{fps*2}', duration_ts=fps*2)
            probe = dict(streams=[stream], frames=[dict(pts=i*2, duration=2) for i in range(fps)])
            with patch.object(source.subprocess, 'run', return_value=SimpleNamespace(stdout=encoded(probe), stderr=b'')):
                source.check_video(b'movie', fps, fps, 512, 512)
            for item, key, value in [(stream, 'codec_name', 'vp9'), (stream, 'duration_ts', 1),
                                     (stream, 'width', 480), (stream, 'time_base', '1/0'),
                                     (probe['frames'][0], 'pts', False), (probe['frames'][1], 'pts', 2.0),
                                     (probe['frames'][7], 'pts', 15), (probe['frames'][12], 'duration', 2.0),
                                     (probe['frames'][-1], 'duration', 1)]:
                original = item[key]
                item[key] = value
                with patch.object(source.subprocess, 'run', return_value=SimpleNamespace(stdout=encoded(probe), stderr=b'')):
                    with self.assertRaises(ValueError):
                        source.check_video(b'movie', fps, fps, 512, 512)
                item[key] = original


if __name__ == '__main__':
    if sys.argv[1:2] == ['--real']:
        REAL = (Path(sys.argv[2]), sys.argv[3])
        del sys.argv[1:4]
    unittest.main()
