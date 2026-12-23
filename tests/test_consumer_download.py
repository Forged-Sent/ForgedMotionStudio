"""Offline Studio handoff. Use --real DOWNLOAD SHA256 for a private model download."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consumer_bundle import KEY, fixture, timeline_fixture
import consumer_bundle as bundle
import consumer_decode as decode
import consumer_source as source
from exercise_variations import SQUAT
from fns_crosswalk import select_preview
from squat_portable import digest, encoded, json_record


REAL = None


class DownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if REAL:
            path, cls.pin = REAL
            cls.data = bundle.read_limited(path, bundle.MAX_DOWNLOAD)
        else:
            record, assets = fixture()
            cls.enterClassContext(patch.dict(source.STUDIES, {SQUAT: {record['review_sha256']: digest(encoded(record))}}))
            cls.enterClassContext(timeline_fixture(assets))
            files, _ = bundle.delivery_files(select_preview(*KEY), record, assets, True, None)
            cls.data = bundle.stored_zip(files)
            cls.pin = digest(cls.data)
        cls.files, cls.receipt = bundle.receive_download(cls.data, cls.pin, *KEY)
        cls.name = cls.receipt['film']['bundle']['path']
        cls.inner = cls.files[cls.name]
        cls.members, _ = bundle.read_members(cls.inner)
        cls.manifest = json_record(cls.members['manifest.json'])
        cls.recipe = bundle.recipes.recipe_for(cls.manifest['binding'], cls.manifest['source'])
        if 'model.glb' not in cls.members:
            raise ValueError('Use a download with the model for full controls')

    def reject(self, data, *, key=KEY, selected=None, pin=None):
        # Reissue even the whole ZIP digest to exercise the inner gates.
        with patch.object(bundle, 'probe_members', side_effect=AssertionError('Decoded before verification')), \
                self.assertRaises(ValueError):
            bundle.receive_download(data, pin if pin is not None else digest(data), *key, selected=selected, probe=True)

    def test_studio_bytes_reopen_with_and_without_the_model(self):
        assets = {k: v for k, v in self.members.items() if k != 'manifest.json'}
        for model in (True, False):
            files, expected = bundle.delivery_files(self.manifest['binding'], self.manifest['source'],
                                                     assets, model, self.recipe)
            data = bundle.stored_zip(files)
            self.assertEqual(data == self.data, model)
            with patch.object(bundle, 'probe_members', side_effect=AssertionError):
                actual, receipt = bundle.receive_download(data, digest(data), *KEY, selected=self.recipe)
            self.assertEqual(files, actual)
            self.assertEqual(bundle.stored_zip(actual), data)
            self.assertEqual(expected, {k: receipt[k] for k in expected})
            self.assertEqual(receipt['schema'], 'fms-consumer-receipt/1')
            self.assertEqual(receipt['download_sha256'], digest(data))
            self.assertEqual(receipt['timeline_sha256'], decode.TIMELINES[digest(assets['preview.mp4'])])
            self.assertEqual(receipt['rights_sha256'], self.recipe['rights_sha256'])
            self.assertEqual(receipt['source_sha256'], self.recipe['source_sha256'])
            self.assertIsNone(receipt['probe'])
            self.assertIs(receipt['public_ready'], False)
            self.assertIs(receipt['development_only'], True)
            self.assertEqual(receipt['technique_review'], 'pending')
            self.assertEqual({f['path']: f['sha256'] for f in receipt['files']},
                             {k: digest(v) for k, v in assets.items() if model or k != 'model.glb'})
            if not model:
                self.reject(data, pin=self.pin)

    def test_size_pin_and_workout_checked_before_directory(self):
        with patch.object(bundle, 'ZipFile', side_effect=AssertionError('Opened ZIP')):
            self.reject(self.data, pin=self.receipt['catalog_sha256'])
            self.reject(self.data, pin=self.pin[:12])
            self.reject(self.data, key=(KEY[0], 'Full Gym'))
            self.reject(self.data, key=('Bodyweight Squat', KEY[1]))
            self.reject(self.data, key=('Unknown', KEY[1]))
            self.reject(bytes(bundle.MAX_DOWNLOAD + 1))
            self.reject(self.data + b'extra')
            self.reject(self.data[:-1])
            for field, value in [(-42, b'PK\x06\x07'), (-18, b'\1'), (-14, b'\4'), (-12, b'\xff'*4),
                                 (-8, b'\xff'*4), (-2, b'\1')]:
                with self.subTest(field=field):
                    self.reject(self.data[:field] + value + self.data[field+len(value):])

    def test_fixed_outer_paths_and_sizes_before_payloads(self):
        with patch.object(ZipFile, 'read', side_effect=AssertionError('Read payload')):
            for name in self.files:
                files = dict(self.files)
                content = files.pop(name)
                self.reject(bundle.stored_zip(files))
                self.reject(bundle.stored_zip(dict(self.files, extra=b'extra')))
                for replacement in ['../'+name, 'C:/'+name, '..\\'+name, '/'+name, 'file:///'+name,
                                    name.upper(), 'temp/../'+name, 'name:stream', 'untrusted.zip']:
                    with self.subTest(name=name, replacement=replacement):
                        self.reject(bundle.stored_zip({**files, replacement: content}))
                if name != self.name:
                    self.reject(bundle.stored_zip({**files, name: bytes(bundle.MAX_JSON+1)}))
            for compressed in (True, False):
                stream = BytesIO()
                with ZipFile(stream, 'w', compression=ZIP_DEFLATED if compressed else 0) as archive:
                    for name, content in self.files.items():
                        archive.writestr(name, content)
                    if not compressed:
                        with warnings.catch_warnings():
                            warnings.simplefilter('ignore', UserWarning)
                            archive.writestr('preview.html', b'duplicate')
                self.reject(stream.getvalue())

    def test_every_inner_and_outer_directory_field_precedes_first_read(self):
        with patch.object(ZipFile, 'read', side_effect=AssertionError('Read before preflight')):
            for data, files, outer in [(self.data, self.files, True), (self.inner, self.members, False)]:
                central, = struct.unpack_from('<I', data, len(data)-6)
                local = 0
                for name, content in sorted(files.items()):
                    for origin, fields in [(central, (0, 4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 28, 30, 32,
                                                     34, 36, 38, 42, 46)),
                                           (local, (0, 4, 6, 8, 10, 12, 14, 18, 22, 26, 28, 30))]:
                        for field in fields:
                            with self.subTest(path=name, location=origin, field=field):
                                altered = bytearray(data)
                                altered[origin+field] ^= 1
                                with self.assertRaises((ValueError, bundle.BadZipFile)):
                                    bundle.read_members(bytes(altered), download=outer)
                    central += 46 + len(name)
                    local += 30 + len(name) + len(content)

    def test_stale_player_catalog_or_media_cannot_reach_probe(self):
        for name in self.files:
            content = self.files[name]
            self.reject(bundle.stored_zip({**self.files, name: content+b' '}))
            at = self.data.index(content)
            self.reject(self.data[:at] + bytes([self.data[at] ^ 1]) + self.data[at+1:])
        self.reject(bundle.stored_zip({**self.files, 'preview.html': b'<script>throw 1</script>'}))
        other = dict(self.files)
        other['0'*64+'.zip'] = other.pop(self.name)
        self.reject(bundle.stored_zip(other))
        self.reject(self.data, selected=dict(self.recipe, film_id='0'*64))
        with patch.dict(decode.TIMELINES, {}, clear=True):
            self.reject(self.data)
        with patch.dict(source.STUDIES, {}, clear=True):
            self.reject(self.data)

    def test_reissued_catalog_and_download_do_not_authorize_a_changed_manifest(self):
        for path, value in [(('public_ready',), True), (('status',), 'APPROVED'), (('schema',), 'future'),
                            (('source', 'rights', 'notices_sha256', 'ATTRIBUTION.md'), 'f'*64),
                            (('source', 'motion', 'sha256'), 'f'*64), (('review', 'movement_approved'), True)]:
            manifest = deepcopy(self.manifest)
            row = manifest
            for part in path[:-1]:
                row = row[part]
            row[path[-1]] = value
            manifest['source_sha256'] = digest(encoded(manifest['source']))
            inner = bundle.stored_zip({**self.members, 'manifest.json': encoded(manifest)})
            changed = {'catalog.json': encoded(bundle.catalog_for(manifest, inner)),
                       'preview.html': self.files['preview.html'], digest(inner)+'.zip': inner}
            with self.subTest(path=path), patch.object(bundle, 'player_html', side_effect=AssertionError):
                self.reject(bundle.stored_zip(changed))

    def test_optional_probe_receives_only_verified_slices(self):
        with patch.object(bundle, 'measure_film', return_value={'test': True}) as probe:
            _, receipt = bundle.receive_download(self.data, self.pin, *KEY, probe=True)
        probe.assert_called_once_with(self.manifest['source']['presentation'], self.members['preview.mp4'],
                                      self.members['poster.png'])
        self.assertEqual(receipt['probe'], {'test': True})

    def workspace(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(bundle, 'ROOT', root))
        work = root / 'work'
        work.mkdir()
        return work

    def test_failed_last_write_allows_retry_and_never_overwrites_success(self):
        work = self.workspace()
        target = work / 'preview'
        original = Path.open

        def interrupt(path, *args, **kwargs):
            if path.name == 'preview.html' and 'xb' in args:
                raise OSError('interrupted')
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', interrupt), self.assertRaisesRegex(OSError, 'interrupted'):
            bundle.publish_delivery(target, self.files)
        self.assertEqual(list(work.iterdir()), [])
        bundle.publish_delivery(target, self.files)
        with self.assertRaises(ValueError):
            bundle.publish_delivery(target, self.files)
        self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()}, self.files)

    def test_unexpected_names_corrupt_readback_or_late_target_cannot_publish(self):
        work = self.workspace()
        target = work / 'preview'
        bad = dict(self.files)
        bad['../movie.zip'] = bad.pop(self.name)
        with self.assertRaises(ValueError):
            bundle.publish_delivery(target, bad)
        self.assertEqual(list(work.iterdir()), [])
        with patch.object(bundle, 'read_limited', return_value=b'changed'), self.assertRaises(ValueError):
            bundle.publish_delivery(target, self.files)
        self.assertEqual(list(work.iterdir()), [])
        original = bundle.read_limited

        def concurrent(path, limit):
            if path.name == 'preview.html':
                target.mkdir()
                (target/'sentinel').write_bytes(b'other delivery')
            return original(path, limit)

        with patch.object(bundle, 'read_limited', concurrent), self.assertRaises(ValueError):
            bundle.publish_delivery(target, self.files)
        self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()}, {'sentinel': b'other delivery'})

    def test_cli_duplicate_options_and_failing_probe_leave_no_output(self):
        work = self.workspace()
        path = work / 'incoming.zip'
        path.write_bytes(self.data)
        args = ['consumer_bundle.py', 'receive', str(path), '--download-sha256', self.pin,
                '--movement-id', KEY[0], '--equipment', KEY[1], '--out', str(work/'film'), '--probe']
        for extra in [[], ['--out', 'other'], ['--probe'], ['--download-sha256', '0'*64],
                      ['--movement-id', KEY[0]], ['--equipment', KEY[1]]]:
            stream = StringIO()
            with self.subTest(extra=extra), patch.object(sys, 'argv', args+extra), redirect_stdout(stream), \
                    patch.object(bundle, 'probe_members', side_effect=OSError('private path')) as probe, \
                    self.assertRaises(SystemExit) as exc:
                bundle.main()
            self.assertEqual(exc.exception.code, 1)
            self.assertEqual(probe.call_count, int(not extra))
            result = json_record(stream.getvalue())
            self.assertEqual(result['integrity'], 'NOT VERIFIED')
            self.assertIs(result['public_ready'], False)
            self.assertNotIn('private path', result['error'])
            self.assertEqual(list(work.iterdir()), [path])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--real']:
        REAL = (Path(sys.argv[2]), sys.argv[3])
        del sys.argv[1:4]
    unittest.main()
