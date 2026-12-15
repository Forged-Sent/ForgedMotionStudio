"""Concurrent clicks join an active build and a later click can retry it."""
from pathlib import Path
import io
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from serve import Builds
from squat_portable import MEMBERS, digest, verify_archive
from squat_timing import ARM_PATHS, MODEL, build_id, recipe_for, write_timed


class BuildRequests(unittest.TestCase):
    def test_direct_builds_refuse_existing_evidence_before_invalidating_a_verdict(self):
        import build
        import squat_contact_build as contact
        for module, first_step in [(build,'run'), (contact,'export')]:
            for prior in ('validation.json','frames-side/0001.png'):
                with self.subTest(command=module.__name__, prior=prior), TemporaryDirectory() as directory:
                    root = Path(directory)
                    out = root/'outputs'/'study'
                    work = root/'work'
                    evidence = (out if prior == 'validation.json' else work)/prior
                    evidence.parent.mkdir(parents=True)
                    evidence.write_bytes(b'earlier passing evidence')
                    destinations = {'ROOT':root,'ORIGINAL':out} if module is build else {'OUT':out,'WORK':work}
                    with (patch.multiple(module, **destinations), patch.object(sys,'argv',[module.__name__]),
                          patch.object(module, first_step, side_effect=AssertionError('Build started')) as start):
                        with self.assertRaises(FileExistsError):
                            module.main()
                    start.assert_not_called()
                    self.assertEqual(evidence.read_bytes(), b'earlier passing evidence')
                    self.assertEqual([p for p in root.rglob('*') if p.is_file()], [evidence])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg camera verification required')
    def test_truncated_mp4_reuses_source_frames_and_preserves_other_cameras(self):
        from PIL import Image
        import squat_timed_build as builder
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder/MODEL).write_bytes(b'model identity')
            builder.dump(folder/'preview.json', dict(frame_count=3, fps=30, duration=.1))
            for view in builder.CAMERA_FILES:
                images = folder/('frames-' + view)
                images.mkdir()
                for i in range(3):
                    photo = Image.new('RGB', (512, 512), (17, 20, 27))
                    photo.paste((175, 160, 140), (150+i, 90, 320+i, 372))
                    photo.save(images/f'{i:04d}.png')
            shutil.copyfile(folder/'frames-three/0001.png', folder/'squat-technical.png')
            check = builder.verify_camera_videos
            attempts = []
            def truncate_first(*, out, frames_root):
                attempts.append({v:(builder.sha(out/n), (out/n).stat().st_mtime_ns)
                                 for v,n in builder.CAMERA_FILES.items()})
                if len(attempts) == 1:
                    (out/'front.mp4').write_bytes(b'incomplete')
                check(out=out, frames_root=frames_root)

            initial = folder/'initial-encode-failure'
            stages = []
            with patch.object(builder, 'verify_camera_videos', side_effect=truncate_first):
                replay = builder.checked_encodes(folder, tuple(builder.CAMERA_FILES),
                                                 lambda _, msg:stages.append(msg), initial)
            self.assertEqual(len(attempts), 2)
            self.assertEqual((initial/'front.mp4').read_bytes(), b'incomplete')
            self.assertEqual(builder.read(initial/'attempt-1.json')['damaged'], ['front'])
            self.assertIn('front.mp4', stages[0])
            self.assertEqual(replay['front']['mp4_sha256'], attempts[0]['front'][0])
            self.assertEqual(builder.sha(folder/'front.mp4'), attempts[0]['front'][0])
            for view in ('side', 'three'):
                self.assertEqual(attempts[0][view], attempts[1][view])

    def test_initial_capture_retries_only_failed_views_and_uses_their_bottom_frames(self):
        import squat_timed_build as builder

        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder/MODEL).write_bytes(b'timed model')
            model_sha = builder.sha(folder/MODEL)
            builder.dump(folder/'preview.json', dict(glb_sha256=model_sha, frame_count=90))
            filenames = dict(front='front.mp4', side='side.mp4', three='squat-technical.mp4')
            for view in filenames:
                (folder/('frames-' + view)).mkdir()
                (folder/(view + '-bottom.png')).write_bytes(b'old still')
            (folder/'squat-technical.png').write_bytes(b'old poster')
            encoded = []

            def encode(*, out, frames_root, views=tuple(filenames)):
                encoded.append(views)
                for view in views:
                    (out/filenames[view]).write_bytes(f'{view} pass {len(encoded)}'.encode())
                hashes = {v:builder.sha(out/name) for v, name in filenames.items()}
                builder.dump(out/'media.json', dict(frames=90, mp4_sha256=hashes['three'],
                             camera_previews={v:dict(sha256=hashes[v]) for v in ('front', 'side')}))

            def capture(args, log):
                view = args[-1]
                frames = folder/('frames-' + view)
                frames.mkdir()  # Each retry starts with a fresh frame directory.
                (frames/'0045.png').write_bytes(view.encode())

            def body(out, render_held, encode_replays):
                return dict(cameras={v:dict(video_sha256=builder.sha(out/name), frames=90, phase_alignment=dict(status='PASS'),
                    local_motion=dict(status='PASS'), capture_holds=dict(failed_frames=[]),
                    encode_replay=dict(mp4_sha256=builder.sha(out/name)),
                    failed_frames=[0] if len(encoded) == 1 and v != 'side' else [])
                    for v, name in filenames.items()})

            def replay(images, fps, count):
                view = images.name.removeprefix('frames-')
                number = 2 if encoded and view != 'side' else 1
                return dict(mp4_sha256=digest(f'{view} pass {number}'.encode()))

            with (patch.object(builder, 'run', side_effect=capture) as renders,
                  patch.object(builder, 'replay_encode', side_effect=replay),
                  patch.object(builder, 'finish_media', side_effect=encode),
                  patch.object(builder, 'verify_camera_videos') as parity,
                  patch.object(builder, 'recorded_body', side_effect=body)):
                builder.finish_timed_recordings(folder, model_sha, lambda *_: None)
            self.assertEqual(encoded, [('front', 'side', 'three'), ('front', 'three')])
            self.assertEqual([call.args[0][-1] for call in renders.call_args_list], ['front', 'three'])
            self.assertEqual(parity.call_count, 2)
            self.assertEqual((folder/'side.mp4').read_bytes(), b'side pass 1')
            self.assertEqual((folder/'side-bottom.png').read_bytes(), b'old still')
            self.assertEqual((folder/'front-bottom.png').read_bytes(), b'front')
            self.assertEqual((folder/'three-bottom.png').read_bytes(), b'three')
            self.assertEqual((folder/'squat-technical.png').read_bytes(), b'three')
            initial = folder/'initial-camera-failure'
            self.assertEqual((initial/'front.mp4').read_bytes(), b'front pass 1')
            self.assertEqual(builder.read(initial/'media.json')['status'], 'FAIL')
            self.assertFalse((initial/'side.mp4').exists())

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required to decode an actual recording')
    def test_visibility_checks_first_middle_and_last_decoded_frames(self):
        import numpy as np
        from squat_recorded_body import SEGMENTS, SIZE, check_camera
        with TemporaryDirectory() as directory:
            video = Path(directory)/'front.mp4'
            frames = np.zeros((5, SIZE, SIZE, 3), dtype=np.uint8)
            frames[1::2, 120:140, 120:140] = 140
            subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-s','512x512','-pix_fmt','rgb24',
                            '-r','30','-i','pipe:0','-c:v','libx264','-pix_fmt','yuv420p',str(video)],
                           input=frames.tobytes(), check=True)
            pixels = np.full((5, len(SEGMENTS), 2), 130)
            report = check_camera(video, pixels)
            self.assertEqual(report['frames'], 5)
            self.assertEqual(report['failed_frames'], [0, 2, 4])

    def test_portable_reports_identify_the_exact_staged_inputs(self):
        import squat_timed_build as builder
        with TemporaryDirectory() as directory:
            folder = Path(directory)/'build with spaces'
            candidate = folder/'delivery'
            candidate.mkdir(parents=True)
            for name in builder.payload_names(timed=True) + list(builder.MEDIA):
                path = folder/name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b'unchanged')
            gltf_name = MODEL + '.gltf.json'
            recording = 'squat-technical.mp4'
            gltf = {'uri':(folder/MODEL).as_posix().replace(' ', '%20'), 'issues':{'numErrors':0}}
            media = {'format':{'format':{'filename':str(folder/recording)}}, 'status':'PASS'}
            builder.dump(folder/gltf_name, gltf)
            builder.dump(folder/'media.json', media)
            builder.copy_delivery_evidence(folder, candidate, 'low-arm')
            self.assertEqual(builder.read(folder/gltf_name), gltf)
            self.assertEqual(builder.read(folder/'media.json'), media)
            self.assertEqual(builder.read(candidate/gltf_name), {**gltf, 'uri':MODEL})
            self.assertEqual(builder.read(candidate/'media.json'),
                             {'format':{'format':{'filename':recording}}, 'status':'PASS'})
            for name in builder.payload_names(timed=True) + list(builder.MEDIA):
                if name not in (gltf_name, 'media.json'):
                    self.assertEqual((candidate/name).read_bytes(), (folder/name).read_bytes())
            # A sibling build with the same leaf name cannot be relabelled as this input.
            builder.dump(folder/gltf_name, {**gltf, 'uri':str(folder.parent/MODEL)})
            with self.assertRaisesRegex(ValueError, 'staged model'):
                builder.copy_delivery_evidence(folder, candidate, 'low-arm')
            builder.dump(folder/gltf_name, gltf)
            media['format']['format']['filename'] = str(folder.parent/recording)
            builder.dump(folder/'media.json', media)
            with self.assertRaisesRegex(ValueError, 'staged recording'):
                builder.copy_delivery_evidence(folder, candidate, 'low-arm')

    def test_interrupted_model_recovery_reuses_the_verified_zip_on_retry(self):
        import squat_timed_build as builder
        recipe = recipe_for(4, 'counterbalance')
        source = builder.OUTPUT/build_id(recipe)
        if not (source/'receipt.json').is_file():
            self.skipTest('Prepared four-second Counterbalance delivery required')
        with TemporaryDirectory() as directory:
            scratch = Path(directory)
            out = scratch/'delivery'
            shutil.copytree(source, out)
            revision = builder.read(out/'receipt.json')['inputs_sha256']
            archive = builder.read(out/'review-archives.json')['archives']['front']['file']
            (out/archive).unlink()
            (out/MODEL).write_bytes(b'incomplete model')
            replace = Path.replace
            def interrupt(path, target):
                if target == out/MODEL:
                    raise PermissionError('file is open')
                return replace(path, target)
            with patch.object(builder, 'WORK', scratch), patch.object(builder, 'render_missing_camera') as render:
                with patch.object(Path, 'replace', interrupt), self.assertRaisesRegex(RuntimeError, MODEL):
                    builder.restore_cameras(out, recipe, revision)
                self.assertEqual(builder.sha(out/archive), builder.sha(source/archive))
                self.assertEqual((out/MODEL).read_bytes(), b'incomplete model')
                self.assertFalse(builder.current(out, recipe, revision))
                self.assertEqual(builder.restore_cameras(out, recipe, revision), [MODEL])
                render.assert_not_called()
            self.assertTrue(builder.current(out, recipe, revision))

    def test_single_camera_render_requires_the_original_proof_and_exact_bytes(self):
        import squat_timed_build as builder
        recipe = recipe_for(4, 'counterbalance')
        source = builder.OUTPUT/build_id(recipe)
        if not (source/'receipt.json').is_file():
            self.skipTest('Prepared four-second Counterbalance delivery required')
        with TemporaryDirectory() as directory:
            scratch = Path(directory)
            out = scratch/'delivery'
            shutil.copytree(source, out)
            revision = builder.read(out/'receipt.json')['inputs_sha256']
            camera = builder.read(out/'review-archives.json')['archives']['side']
            for name in ('side.mp4', camera['file']):
                (out/name).unlink()
            kept = {p:p.stat().st_mtime_ns for p in out.rglob('*') if p.is_file()}

            def render(staged, view, seconds, expected_hash, stage):
                self.assertEqual((view, seconds, expected_hash), ('side', 4, camera['preview_sha256']))
                self.assertEqual(builder.sha(staged/MODEL), ARM_PATHS['counterbalance']['timed'][4])
                shutil.copyfile(source/'side.mp4', staged/'side.mp4')

            with patch.object(builder, 'WORK', scratch), patch.object(builder, 'render_missing_camera', side_effect=render) as worker:
                (out/'validation.json').write_bytes(b'{}')
                self.assertEqual(builder.restore_cameras(out, recipe, revision), [])
                worker.assert_not_called()
                shutil.copy2(source/'validation.json', out/'validation.json')
                self.assertCountEqual(builder.restore_cameras(out, recipe, revision), ['side.mp4', camera['file']])
                worker.assert_called_once()
            self.assertTrue(builder.current(out, recipe, revision))
            self.assertEqual(builder.sha(out/camera['file']), camera['sha256'])
            self.assertTrue(all(p.stat().st_mtime_ns == stamp for p, stamp in kept.items()))

    def test_timed_camera_recovery_preserves_the_exact_delivery(self):
        import squat_timed_build as builder
        recipe = recipe_for(4, 'counterbalance')
        prepared = builder.OUTPUT/build_id(recipe)
        if not (prepared/'receipt.json').is_file():
            self.skipTest('Prepared four-second Counterbalance camera package required')
        with TemporaryDirectory() as directory:
            scratch = Path(directory)
            out = scratch/'delivery'
            shutil.copytree(prepared, out)
            receipt = builder.read(out/'receipt.json')
            revision = receipt['inputs_sha256']
            index = builder.read(out/'review-archives.json')['archives']
            front_zip = index['front']['file']
            side_zip = index['side']['file']
            with patch.object(builder, 'WORK', scratch):
                self.assertTrue(builder.current(out, recipe, revision))
                front_bytes = (out/front_zip).read_bytes()
                (out/front_zip).write_bytes(b'partial download')
                (out/'side.mp4').unlink()
                # A different camera cannot supply the missing recording.
                backup = (out/side_zip).read_bytes()
                (out/side_zip).write_bytes(front_bytes)
                self.assertEqual(builder.restore_cameras(out, recipe, revision), [])
                self.assertFalse((out/'side.mp4').exists())
                self.assertEqual((out/front_zip).read_bytes(), b'partial download')
                (out/side_zip).write_bytes(backup)
                self.assertEqual(set(builder.restore_cameras(out, recipe, revision)), {front_zip, 'side.mp4'})
                self.assertTrue(builder.current(out, recipe, revision))
                self.assertEqual(receipt, builder.read(out/'receipt.json'))
                # Updating a receipt alone cannot qualify a previous source revision.
                receipt['inputs_sha256'] = {**revision, 'studio/capture.mjs': '0' * 64}
                builder.dump(out/'receipt.json', receipt)
                self.assertFalse(builder.current(out, recipe, receipt['inputs_sha256']))
                (out/front_zip).unlink()
                self.assertEqual(builder.restore_cameras(out, recipe, receipt['inputs_sha256']), [])
                self.assertFalse((out/front_zip).exists())

    def test_contact_study_and_incomplete_timed_review_have_different_recovery(self):
        outputs = Path(__file__).resolve().parents[1]/'outputs'
        contact = outputs/'bodyweight-contact'
        timed = outputs/'squat-builds'/build_id(recipe_for(3))
        def front_zip(folder):
            index = folder/'review-archives.json'
            if not index.is_file():
                self.skipTest('Prepared contact and Low Arm timed ZIPs are required')
            return folder/json.loads(index.read_bytes())['archives']['front']['file']

        with self.assertRaisesRegex(ValueError, 'original Low Arm contact study'):
            verify_archive(front_zip(contact).read_bytes())
        # A damaged timed delivery can have the same member names as the parent.
        stream = io.BytesIO()
        with ZipFile(front_zip(timed)) as source, ZipFile(stream, 'w') as damaged:
            for name in source.namelist():
                if name not in ('build.json', 'timeline.json'):
                    damaged.writestr(name, source.read(name))
        with self.assertRaisesRegex(ValueError, 'Missing ZIP members: build.json, timeline.json'):
            verify_archive(stream.getvalue())

    def test_zip_fingerprint_accepts_powershell_case_before_diagnosing_missing_camera(self):
        # Member checks run after the externally supplied ZIP fingerprint.
        stream = io.BytesIO()
        with ZipFile(stream, 'w') as package:
            for name in sorted(MEMBERS | {ARM_PATHS['low-arm']['motion']}):
                package.writestr(name, b'fixture')
        data = stream.getvalue()
        with self.assertRaisesRegex(ValueError, 'Missing camera recording'):
            verify_archive(data, digest(data).upper())
        with self.assertRaisesRegex(ValueError, 'supplied SHA-256'):
            verify_archive(data, '0' * 64)

    def test_missing_parent_reports_recovery_and_never_creates_a_delivery(self):
        import squat_timed_build
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.multiple(squat_timed_build, PARENT=root/'missing', CONTROL=root/'missing-control.glb',
                                WORK=root/'scratch', OUTPUT=root/'out'):
                with self.assertRaisesRegex(ValueError, 'Restore the original proof'):
                    squat_timed_build.build(3, progress=lambda stage: None)
            self.assertFalse((root/'out').exists())

    def test_rejected_original_stays_private_and_can_be_rebuilt(self):
        import squat_timed_build as builder
        with TemporaryDirectory() as directory:
            root = Path(directory)
            control = root/'outputs/bodyweight'/builder.MODEL
            def export(stage, work, progress):
                stage.mkdir(parents=True)
                (stage/builder.MODEL).write_bytes(b'original')
            with (patch.multiple(builder, CONTROL=control, WORK=root/'scratch', BLENDER=Path(__file__)),
                  patch.object(builder, 'build_original', side_effect=export) as exporter,
                  patch.object(builder, 'verify_original', side_effect=[ValueError('side.mp4 mismatch'), None])):
                with self.assertRaisesRegex(ValueError, 'side.mp4 mismatch'):
                    builder.prepare_original(lambda stage: None)
                self.assertFalse(control.parent.exists())
                builder.prepare_original(lambda stage: None)
                self.assertEqual(control.read_bytes(), b'original')
                self.assertNotEqual(exporter.call_args_list[0].args[0], exporter.call_args_list[1].args[0])

    def test_parent_generation_can_retry_after_rejected_staged_evidence(self):
        import squat_timed_build as builder
        with TemporaryDirectory() as directory:
            root = Path(directory)
            parent = root/'parent'
            control = root/'control.glb'
            control.write_bytes(b'prepared control')
            def generate(stage, progress):
                stage.mkdir()
                (stage/builder.MODEL).write_bytes(b'staged export')
            with (patch.multiple(builder, PARENT=parent, CONTROL=control, CONTROL_SHA=builder.sha(control),
                                 WORK=root/'scratch'),
                  patch('squat_contact_build.build_staged', side_effect=generate) as exporter,
                  patch.object(builder, 'inputs', side_effect=[ValueError('rejected geometry'), ({}, {})])):
                with self.assertRaisesRegex(ValueError, 'rejected geometry'):
                    builder.prepare_contact(lambda stage: None)
                self.assertFalse(parent.exists())
                builder.prepare_contact(lambda stage: None)
                self.assertEqual((parent/builder.MODEL).read_bytes(), b'staged export')
                builder.prepare_contact(lambda stage: None)
                self.assertEqual(exporter.call_count, 2)
                self.assertNotEqual(exporter.call_args_list[0].args[0], exporter.call_args_list[1].args[0])

    def test_only_supported_integer_durations_identify_a_recipe(self):
        for invalid in (True, False, 3.0, '3', 0, 2, 5, None):
            with self.subTest(duration=invalid), self.assertRaises(ValueError):
                recipe_for(invalid)
        self.assertNotEqual(build_id(recipe_for(3)), build_id(recipe_for(4)))
        self.assertNotEqual(recipe_for(3)['source_glb_sha256'], recipe_for(3, 'counterbalance')['source_glb_sha256'])
        self.assertEqual(len({build_id(recipe_for(s, a)) for s in (3, 4) for a in ('low-arm','counterbalance')}), 4)
        for invalid in (None, '', 'high-arm', {}, False):
            with self.subTest(arm_path=invalid), self.assertRaises(ValueError):
                recipe_for(3, invalid)

    def test_double_submit_joins_and_a_failed_job_can_retry(self):
        jobs = Builds()
        self.addCleanup(jobs.worker.shutdown)
        started, finish = Event(), Event()
        calls = []

        def worker(key, seconds, arm_path):
            calls.append(seconds)
            started.set()
            finish.wait(5)
            with jobs.lock:
                jobs.jobs[key].update(state='failed', stage='Unavailable source')

        with patch.object(jobs, 'execute', worker):
            first = jobs.start(3)
            self.assertTrue(started.wait(5))
            self.assertEqual(jobs.start(3), first)
            finish.set()
            jobs.worker.submit(lambda: None).result(timeout=5)
            self.assertEqual(jobs.status(first['id'])['state'], 'failed')
            self.assertEqual(jobs.start(3)['id'], first['id'])
            jobs.worker.submit(lambda: None).result(timeout=5)
        self.assertEqual(calls, [3, 3])

    def test_each_prepared_parent_writes_its_own_timed_glb(self):
        outputs = Path(__file__).resolve().parents[1]/'outputs'
        parents = {'low-arm': outputs/'bodyweight-contact'/MODEL,
                   'counterbalance': outputs/'bodyweight-counterbalance'/MODEL}
        if not all(path.is_file() for path in parents.values()):
            self.skipTest('Both qualified Blender arm paths are required')
        with TemporaryDirectory() as tmp:
            for arm_path, parent in parents.items():
                with self.subTest(arm_path=arm_path):
                    report = write_timed(parent, recipe_for(3, arm_path), Path(tmp)/MODEL)
                    self.assertEqual(report['glb_sha256'], ARM_PATHS[arm_path]['timed'][3])
                    self.assertEqual(report['parent_glb_sha256'], ARM_PATHS[arm_path]['parent'])
                    poses = report['review_poses']
                    self.assertEqual(poses['fps'], 30)
                    self.assertEqual([(p['phase'], p['frame_index']) for p in poses['samples']],
                                     [('stand', 0), ('descent', 30), ('bottom', 45), ('ascent', 60)])
                    # Measured on the pinned Blender parents. A timeline from
                    # the other arm path has the same depth but a different reach.
                    descent, bottom = poses['samples'][1:3]
                    self.assertAlmostEqual(bottom['hip_above_knee_mm'], 88.99, delta=.01)
                    self.assertAlmostEqual(bottom['trunk_forward_deg'], 20.21, delta=.01)
                    reach_mm = {'low-arm': 204.44, 'counterbalance': 296.32}
                    self.assertAlmostEqual(descent['wrist_ahead_of_shoulder_mm'], reach_mm[arm_path], delta=.01)
