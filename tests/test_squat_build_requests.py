"""Concurrent clicks join an active build and a later click can retry it."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studio'))
from serve import Builds
from squat_timing import build_id, recipe_for


class BuildRequests(unittest.TestCase):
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

    def test_double_submit_joins_and_a_failed_job_can_retry(self):
        jobs = Builds()
        self.addCleanup(jobs.worker.shutdown)
        started, finish = Event(), Event()
        calls = []

        def worker(key, seconds):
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
