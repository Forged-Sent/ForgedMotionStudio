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
            with patch.multiple(squat_timed_build, PARENT=root/'missing', WORK=root/'scratch', OUTPUT=root/'out'):
                with self.assertRaisesRegex(ValueError, 'python studio/squat_contact_build.py'):
                    squat_timed_build.build(3, progress=lambda stage: None)
            self.assertFalse((root/'out').exists())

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
