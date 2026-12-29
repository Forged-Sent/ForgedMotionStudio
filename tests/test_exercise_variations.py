from copy import deepcopy
from contextlib import contextmanager
from http.client import HTTPMessage
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from animation_recipe_archive import manifest
from carry_review import browser_review as carry_receiver
from exercise_variations import (CARRY, CARRY_INPUTS_SHA256, CURL, HIGH_BAR, REQUEST, REVIEW, ROOT, SQUAT, VARIATIONS,
                                 capability, catalog, check_local_sources, delivery, digest, legacy_request,
                                 local_sources, missing_tools, open_package, request_for, request_record, validate_request)
from serve import Builds, Studio
from squat_portable import REVIEW_POSES, browser_review as timed_review, encoded, load_review as load_timed_review
from squat_review_archive import archive_bytes
from squat_timing import ARM_PATHS, DURATIONS, MODEL, build_id, recipe_for, review_poses


def selection(key, **parameters):
    item, = [row for row in catalog()['variations'] if row['variation_id'] == key]
    return dict(schema=REQUEST, variation_id=key, equipment=deepcopy(item['equipment']),
                capability_sha256=item['capability_sha256'], parameters=parameters)


# The v4 private carry archives bind the verifier before the Dec 23 diagnostic
# improvement (1f15457). Test both the historical input bytes and real checkout
# behavior without modifying the checked-out verifier or any sealed archive.
CARRY_VERIFIER = ROOT/'studio/animation_recipe.py'
CARRY_VERIFIER_SHA256 = 'ec5b6ada01f9d1664e6a18dc65620e97ba99b31e3703c7ff97ea0d0877feece3'
CARRY_VERIFIER_BLOB = '9f3fbb19c6a9b0b23ea147a7f2739b66b84a81ad'


@contextmanager
def historical_carry_verifier():
    original = Path.read_bytes
    expected = subprocess.check_output(['git', 'cat-file', 'blob', CARRY_VERIFIER_BLOB], cwd=ROOT)
    if digest(expected) != CARRY_VERIFIER_SHA256:
        raise AssertionError('Historical carry verifier bytes do not match the sealed evidence')

    def read(path):
        return expected if path == CARRY_VERIFIER else original(path)

    with patch.object(Path, 'read_bytes', read):
        yield


class VariationContractTests(unittest.TestCase):
    def test_library_navigation_only_handles_a_disconnected_file_recipient(self):
        studio = Studio.__new__(Studio)
        data = bytes(range(256)) * 1025
        output = BytesIO()
        studio.copyfile(BytesIO(data), output)
        self.assertEqual(output.getvalue(), data)
        for error in (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            source = BytesIO(data)
            studio.close_connection = False
            with patch.object(studio, 'log_message') as log, patch.object(output, 'write', side_effect=error):
                studio.copyfile(source, output)
                self.assertTrue(studio.close_connection)
                self.assertLess(source.tell(), len(data))
                log.assert_called_once()
        with patch.object(output, 'write', side_effect=OSError), self.assertRaises(OSError):
            studio.copyfile(BytesIO(data), output)
        with patch.object(source, 'read', side_effect=ConnectionResetError), self.assertRaises(ConnectionResetError):
            studio.copyfile(source, output)

    def test_json_clock_cannot_round_an_unsupported_stride_into_a_valid_request(self):
        for request in [selection(CARRY, duration_s=1.6), dict(variation=CARRY, duration_s=1.6)]:
            def parse(token):
                data = request_record(encoded(request).replace(b'1.6',token))
                return validate_request(data) if 'schema' in data else legacy_request(CARRY,data)

            for token in [b'1.6000000000000001', b'1.59999999999999999', b'2.00000000000000001',
                          b'1.9999999999999999', b'2e999999999999999999999999', b'NaN', b'1.6,"duration_s":2']:
                with self.subTest(token=token), self.assertRaises(ValueError):
                    parse(token)
            for token, expected in [(b'1.60000',1.6), (b'16e-1',1.6), (b'2.0',2), (b'2e0',2)]:
                self.assertEqual(parse(token), selection(CARRY, duration_s=expected))

    def test_legacy_and_versioned_requests_share_settings_and_keep_old_storage_ids(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            for arm in ARM_PATHS:
                for seconds in DURATIONS:
                    params = dict(duration_s=seconds, arm_path=arm)
                    body = dict(variation=SQUAT, **params)
                    if arm == 'low-arm':
                        del body['arm_path']
                    self.assertEqual(legacy_request(SQUAT, body), selection(SQUAT, **params))
                    old = builds.start_legacy(SQUAT, body)
                    self.assertEqual(old['id'], build_id(recipe_for(seconds, arm)))
                    self.assertEqual(builds.start(seconds, arm), old)
                    self.assertNotIn('request', old)
                    queue.assert_called_with(builds.execute, old['id'], seconds, arm)
                    new = builds.start_exercise(request_for(SQUAT, params))
                    self.assertRegex(new['run'], '^[0-9a-f]{32}$')
                    self.assertNotEqual(new['run'], old['id'])
            for seconds in (1.6, 2, 2.0):
                body = dict(variation=CARRY, duration_s=seconds)
                expected = selection(CARRY, duration_s=2 if seconds == 2 else 1.6)
                self.assertEqual(encoded(legacy_request(CARRY, body)), encoded(expected))
                self.assertEqual(encoded(validate_request(selection(CARRY, duration_s=seconds))), encoded(expected))
                old = builds.start_legacy(CARRY, body)
                self.assertRegex(old['run'], '^carry-[0-9a-f]{16}$')
                self.assertNotIn('request', old)
                queue.assert_called_with(builds.execute_animation, old['run'], seconds)
                self.assertNotEqual(old['run'], builds.start_animation(seconds)['run'])

    def test_legacy_urls_cannot_change_the_adapter_or_supply_new_fields(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            for key, seconds in ((SQUAT, 3), (CARRY, 2)):
                old = dict(variation=key, duration_s=seconds)
                for bad in ([], None, {}, dict(old, variation=CURL), dict(old, variation=HIGH_BAR),
                            dict(old, variation=CARRY if key == SQUAT else SQUAT), dict(old, path='../saved'),
                            dict(old, equipment={}), dict(old, duration_s=True), dict(old, duration_s='2'),
                            dict(old, arm_path='unapproved'), dict(old, public_ready=True), dict(old, run='0'*32),
                            dict(old, engineering='PASS'), selection(key, duration_s=seconds)):
                    with self.subTest(key=key, body=bad), self.assertRaises(ValueError):
                        builds.start_legacy(key, bad)
            queue.assert_not_called()
            self.assertFalse(builds.jobs)

    def test_finished_run_requires_current_sources_and_the_same_delivery_on_each_poll(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        request = selection(SQUAT, duration_s=4, arm_path='low-arm')
        with patch.object(builds.worker, 'submit'):
            run = builds.start_exercise(request)['run']
        review = dict(run=run, archive_sha256='a'*64)
        receipt = dict(id=build_id(recipe_for(4)), run=run)
        builds.jobs[run].update(state='ready', review=review, _receipt=receipt)
        with patch('exercise_variations.delivery', return_value=review) as read, \
                patch('exercise_variations.check_local_sources') as verify:
            self.assertEqual(builds.status(run)['review'], review)
            self.assertNotIn('_receipt', builds.status(run))
            read.assert_called_with(run, request, receipt)
            verify.side_effect = ValueError('Changed attribution')
            self.assertNotIn('review', builds.status(run))
            verify.side_effect = None
            read.return_value = dict(review, archive_sha256='b'*64)
            self.assertEqual(builds.status(run)['state'], 'failed')
            read.side_effect = FileNotFoundError('Missing package')
            self.assertNotIn('review', builds.status(run))
            read.side_effect = None
            read.return_value = review
            self.assertEqual(builds.status(run)['review'], review)

    def test_duplicate_input_headers_do_not_select_either_snapshot(self):
        studio = Studio.__new__(Studio)
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        studio.server = SimpleNamespace(review=None, server_port=8765, builds=builds)
        studio.path = '/api/exercise-runs'
        data = encoded(selection(CARRY, duration_s=2))
        studio.headers = HTTPMessage()
        studio.headers['Host'] = '127.0.0.1:8765'
        studio.headers['Origin'] = 'http://' + studio.headers['Host']
        studio.headers['Content-Type'] = 'application/json'
        studio.headers['Content-Length'] = str(len(data))
        studio.headers['X-Exercise-Inputs-SHA256'] = CARRY_INPUTS_SHA256
        studio.headers['x-exercise-inputs-sha256'] = '0'*64
        studio.rfile = BytesIO(data)
        with patch.object(builds, 'start_exercise') as start, patch.object(studio, 'json_response') as reply:
            studio.do_POST()
            reply.assert_called_once()
            self.assertEqual(reply.call_args.args[0], 400)
            start.assert_not_called()

    def test_rebuild_pins_cannot_prepare_a_parent_or_cross_arm_paths(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        request = request_for(SQUAT, dict(duration_s=4, arm_path='counterbalance'))
        checks = [dict(arm_path='low-arm', state='checked', inputs_sha256='a'*64),
                  dict(arm_path='counterbalance', state='prepare', inputs_sha256=None)]
        sources = dict(checks=checks, missing_tools=[])
        with patch.object(builds.worker, 'submit') as submit, \
                patch('exercise_variations.local_sources', return_value=sources):
            for bad in ['', 'a'*64, 'b'*64, 'b'*65, 'B'*64, True, ['b'*64], '../local', 'PASS']:
                with self.subTest(pin=bad), self.assertRaises(ValueError):
                    builds.start_exercise(request, inputs_sha256=bad)
            checks[1].update(state='checked', inputs_sha256='b'*64)
            sources['missing_tools'] = ['blender']
            with self.assertRaises(ValueError):
                builds.start_exercise(request, inputs_sha256='b'*64)
            submit.assert_not_called()
            self.assertFalse(builds.jobs)
            sources['missing_tools'] = []
            job = builds.start_exercise(request, inputs_sha256='b'*64)
            self.assertEqual(job['inputs_sha256'], 'b'*64)
            self.assertEqual(job['request'], request)
            self.assertNotIn('inputs_sha256', request)
            job['inputs_sha256'] = 'c'*64
            checks[1]['inputs_sha256'] = 'c'*64
            with patch('serve.subprocess.Popen') as child:
                builds.execute(job['run'], 4, 'counterbalance', request)
                child.assert_not_called()
            self.assertEqual(builds.status(job['run'])['state'], 'failed')

    def test_queued_carry_rebuild_checks_sources_again_before_launch_and_on_poll(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        request = request_for(CARRY, dict(duration_s=1.6))
        entry = dict(arm_path=None, state='checked', inputs_sha256='a'*64)
        with patch.object(builds.worker, 'submit'), patch('serve.subprocess.Popen') as child, \
                patch('exercise_variations.local_sources', return_value=dict(checks=[entry], missing_tools=[])):
            job = builds.start_exercise(request, inputs_sha256='a'*64)
            run = job['run']
            entry.update(state='unavailable', inputs_sha256=None)
            builds.execute_animation(run, 1.6, request)
            child.assert_not_called()
            self.assertEqual(builds.status(run)['state'], 'failed')
            builds.jobs[run].update(state='ready', review={}, _receipt={})
            with patch('exercise_variations.check_local_sources'), \
                    patch('exercise_variations.delivery', side_effect=ValueError('stale')) as check:
                failed = builds.status(run)
                check.assert_called_once_with(run, request, {}, inputs_sha256='a'*64)
                self.assertEqual(failed['state'], 'failed')
                self.assertNotIn('review', failed)

    def test_installed_source_bytes_and_notices_are_required_for_generation(self):
        from athlete_carry import SOURCE, SOURCE_NOTICE
        for key, path in ((SQUAT, ROOT/'motions/synthetic/squat.json'), (SQUAT, ROOT/'LICENSE'),
                          (CARRY, SOURCE), (CARRY, SOURCE_NOTICE)):
            if key == CARRY and not (ROOT/'outputs/equipment-library/dumbbell.glb').is_file():
                continue
            original = Path.read_bytes
            def changed(candidate):
                return b'changed' if candidate == path else original(candidate)
            with self.subTest(path=path), patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
                check_local_sources(key)

    def test_current_catalog_matches_exact_action_boundaries(self):
        self.assertEqual(catalog()['schema'], 'fms-exercise-catalog/1')
        self.assertEqual({r['variation_id']: r['action'] for r in catalog()['variations']},
                         {SQUAT:'generate', CARRY:'generate', CURL:'review_only', HIGH_BAR:'planned'})
        self.assertEqual(VARIATIONS[HIGH_BAR]['formats'], [])
        self.assertEqual(VARIATIONS[CURL]['parameters'], {})
        self.assertEqual(VARIATIONS[CARRY]['equipment'], {'dumbbell':2})
        self.assertEqual(capability(SQUAT)['camera_archives'], 'separate')
        self.assertEqual(capability(CARRY)['camera_archives'], 'shared')
        for key in (CARRY, SQUAT):
            self.assertEqual(capability(key)['cameras'], ['side', 'front'])
        self.assertTrue(all(not r['public_ready'] for r in catalog()['variations']))

    def test_read_only_checks_cannot_select_an_unsupported_adapter(self):
        with patch('exercise_variations.check_local_sources') as check:
            for key in (HIGH_BAR, CURL, 'air-squat/', 'unknown', '../air-squat', None):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    local_sources(key)
            for key in (HIGH_BAR, CURL):
                with patch.dict(VARIATIONS[key], action='generate'), self.assertRaises(ValueError):
                    local_sources(key)
            check.assert_not_called()

    def test_read_only_checks_isolate_arm_paths_and_never_prepare_a_parent(self):
        import squat_timed_build as timed
        with patch('squat_timed_build.prepare_variant') as build, \
                patch('squat_timed_build.recover_contact') as restore, \
                patch('squat_timed_build.sha', return_value=timed.CONTROL_SHA), \
                patch.object(Path, 'is_file', return_value=True), patch.object(Path, 'exists', return_value=True), \
                patch('squat_timed_build.inputs', return_value=({}, {'parent':'original'})) as read, \
                patch('squat_timed_build.counterbalance_inputs', side_effect=ValueError('damaged')):
            row = local_sources(SQUAT)
            self.assertEqual(row['schema'], 'fms-exercise-sources/1')
            self.assertEqual(row['capability_sha256'], capability(SQUAT)['capability_sha256'])
            low, counter = row['checks']
            self.assertEqual(low, dict(arm_path='low-arm', state='checked', input_count=1,
                                       inputs_sha256=digest(encoded({'parent':'original'}))))
            self.assertEqual(counter, dict(arm_path='counterbalance', state='unavailable',
                                           input_count=0, inputs_sha256=None, problem='counterbalance'))
            read.side_effect = FileNotFoundError('missing evidence')
            broken = local_sources(SQUAT)['checks']
            self.assertEqual([(c['state'], c['problem']) for c in broken], [('unavailable', 'contact')]*2)
            with patch.object(Path, 'exists', return_value=False):
                self.assertEqual([c['state'] for c in local_sources(SQUAT)['checks']], ['prepare']*2)
            build.assert_not_called()
            restore.assert_not_called()

    def test_read_only_check_distinguishes_missing_export_tools_from_a_cold_parent(self):
        import squat_timed_build as timed
        with patch.object(timed, 'CONTROL', ROOT/'missing-parent/control.glb'), \
                patch.object(Path, 'is_file', return_value=False):
            self.assertEqual([c['problem'] for c in local_sources(SQUAT)['checks']], ['setup']*2)

    def test_tool_lookup_respects_the_carry_ffmpeg_fallback_and_never_starts_a_process(self):
        with patch('exercise_variations.shutil.which', return_value=None), \
                patch.object(Path, 'is_file', return_value=False), patch('serve.subprocess.Popen') as launch:
            for key in (SQUAT, CARRY):
                self.assertEqual(missing_tools(key), ['blender','node','three','ffmpeg','ffprobe'])
            with patch.object(Path, 'is_file', return_value=True):
                self.assertEqual(missing_tools(CARRY), ['node'])
                self.assertEqual(missing_tools(SQUAT), ['node','ffmpeg','ffprobe'])
            for key in (HIGH_BAR, CURL):
                with self.assertRaises(ValueError):
                    missing_tools(key)
            launch.assert_not_called()

    def test_missing_tools_block_new_jobs_but_do_not_invalidate_existing_sources(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit'), patch('serve.subprocess.Popen') as launch, \
                patch('exercise_variations.missing_tools',return_value=['blender']), \
                patch('exercise_variations.check_local_sources'), patch('exercise_variations.carry_inputs',return_value=[1]):
            report = local_sources(CARRY)
            self.assertEqual(report['missing_tools'], ['blender'])
            self.assertEqual(report['checks'][0]['state'],'checked')
            for key, params in ((CARRY,dict(duration_s=2)),(SQUAT,dict(duration_s=3,arm_path='low-arm'))):
                request = selection(key, **params)
                run = builds.start_exercise(request)['run']
                if key == SQUAT:
                    builds.execute(run, 3, 'low-arm', request)
                else:
                    builds.execute_animation(run, 2, request)
                self.assertEqual(builds.status(run)['state'],'failed')
            launch.assert_not_called()

    def test_unavailable_source_group_identifies_the_gate_without_returning_the_exception(self):
        from athlete_carry import ATHLETE, EQUIPMENT, SOURCE, SOURCE_NOTICE
        from athlete_carry_loaded import PARENT, GRIP
        import squat_timed_build as timed
        cases = [(SQUAT, ROOT/'motions/synthetic/squat.json', 'squat-motion'),
                 (SQUAT, ROOT/'LICENSE', 'notices'), (CARRY, SOURCE, 'walk'),
                 (CARRY, SOURCE_NOTICE, 'notices'), (CARRY, ATHLETE, 'athlete')]
        if timed.CONTROL.is_file():
            cases.append((SQUAT, timed.CONTROL, 'original'))
        if (PARENT/'recipe.json').is_file() and (GRIP/'manifest.json').is_file():
            cases.extend([(CARRY, EQUIPMENT, 'dumbbell'), (CARRY, PARENT/'recipe.json', 'stride'),
                          (CARRY, PARENT/'motion.json', 'stride'), (CARRY, GRIP/'r-neutral-candidate.glb', 'grip'),
                          (CARRY, GRIP/'grip-review-receipt.json', 'grip'),
                          (CARRY, ROOT/'studio/carry_loaded_geometry.py', 'builder')])
        read = Path.read_bytes
        for key, path, group in cases:
            def missing(candidate):
                if candidate == path:
                    raise FileNotFoundError('private path ' + str(candidate))
                return read(candidate)
            with self.subTest(group=group, path=path), patch.object(Path, 'read_bytes', missing):
                result = local_sources(key)
                self.assertNotIn('private', str(result))
                for check in result['checks']:
                    self.assertEqual(check, dict(arm_path=check['arm_path'], state='unavailable',
                                                problem=group, input_count=0, inputs_sha256=None))

    def test_failed_worker_withholds_paths_and_review_even_if_logging_fails(self):
        for code in ('parent', 'native', 'render', 'package', 'ready'):
            job = dict(run='c'*32, request=selection(SQUAT, duration_s=3, arm_path='low-arm'),
                       state='building', stage_code=code, review={'stale':True})
            with self.subTest(code=code), patch('serve.sys.stderr.write', side_effect=OSError('closed')):
                Builds.fail(job, FileNotFoundError('private details'))
                self.assertEqual(job['state'], 'failed')
                self.assertNotIn('review', job)
                self.assertIn('cccccccc', job['stage'])
                self.assertNotIn('private', job['stage'])

    def test_unavailable_inputs_do_not_change_the_catalog_or_expose_local_paths(self):
        before = catalog()
        for key in (CARRY, SQUAT):
            for error in [ImportError('private'), FileNotFoundError('private'), ValueError('private')]:
                with patch('exercise_variations.check_local_sources', side_effect=error):
                    row = local_sources(key)
                    self.assertNotIn('private', str(row))
                    self.assertTrue(all(check['state'] == 'unavailable' and check['inputs_sha256'] is None
                                        for check in row['checks']))
        self.assertEqual(catalog(), before)

    def test_changed_carry_tool_cannot_reissue_its_own_input_hash(self):
        from athlete_carry_loaded import PARENT, GRIP
        if not (PARENT/'recipe.json').is_file() or not (GRIP/'manifest.json').is_file():
            self.skipTest('Prepared carry parents unavailable')
        if digest(CARRY_VERIFIER.read_bytes()) != CARRY_VERIFIER_SHA256:
            # The current installation must not qualify a historical digest.
            self.assertEqual(local_sources(CARRY)['checks'], [dict(
                arm_path=None, state='unavailable', input_count=0,
                inputs_sha256=None, problem='builder')])
            with patch('serve.subprocess.Popen') as launch:
                builds = Builds()
                self.addCleanup(builds.worker.shutdown)
                with patch.object(builds.worker, 'submit'):
                    job = builds.start_exercise(selection(CARRY, duration_s=2))
                builds.execute_animation(job['run'], 2, job['request'])
                self.assertEqual(builds.status(job['run'])['state'], 'failed')
                launch.assert_not_called()
        # Independently prove the original 102-input positive and the changed
        # geometry-tool negative; only the known historical verifier is substituted
        # in this test. All other source and artifact byte checks remain real.
        with historical_carry_verifier():
            row = local_sources(CARRY)
            self.assertEqual(row['checks'], [dict(arm_path=None, state='checked', input_count=102,
                                                  inputs_sha256=CARRY_INPUTS_SHA256)])
            original = Path.read_bytes
            def changed(path):
                return original(path) + (b' ' if path == ROOT/'studio/carry_loaded_geometry.py' else b'')
            with patch.object(Path, 'read_bytes', changed), patch('serve.subprocess.Popen') as launch:
                self.assertEqual(local_sources(CARRY)['checks'][0]['state'], 'unavailable')
                builds = Builds()
                self.addCleanup(builds.worker.shutdown)
                with patch.object(builds.worker, 'submit'):
                    job = builds.start_exercise(selection(CARRY, duration_s=2))
                builds.execute_animation(job['run'], 2, job['request'])
                self.assertEqual(builds.status(job['run'])['state'], 'failed')
                launch.assert_not_called()

    def test_capabilities_are_independent_and_bind_exact_source_revision_and_gates(self):
        first = catalog()
        second = catalog()
        self.assertEqual(first, second)
        for row in first['variations']:
            self.assertEqual(row, capability(row['variation_id']))
            self.assertFalse(row['appearance_approved'] or row['movement_approved'] or row['public_ready'])
            if row['action'] != 'planned':
                self.assertRegex(row['source_revision_sha256'], r'^[a-f0-9]{64}$')
                self.assertIn('blender-parity.json', row['receipts'])
            if row['action'] == 'generate':
                spec = row['parameters']['duration_s']
                self.assertEqual(spec['minimum'], min(spec['choices']))
                self.assertEqual(spec['maximum'], max(spec['choices']))
                spec['choices'].append(15)
            row['formats'].append('pdf')
            row['equipment']['barbell'] = 3
        self.assertEqual(catalog(), second)
        for invalid in ('', '../air-squat', 'carry', 'air-squat ', 'AIR-SQUAT', None, []):
            with self.assertRaises(ValueError):
                capability(invalid)
        original = selection(CARRY, duration_s=2)
        with patch.dict(VARIATIONS[CARRY], source_revision_sha256='a' * 64):
            with self.assertRaisesRegex(ValueError, 'capability_sha256'):
                validate_request(original)

    def test_review_refusal_identifies_the_selected_variation(self):
        for key, reason in ((HIGH_BAR, 'High-bar.*no review ZIP reader'), (CURL, 'sealed curl'),
                            ('unknown', 'Unknown exercise variation')):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                open_package(b'', '0' * 64, key)

    def test_accidental_catalog_promotion_never_selects_an_adapter(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            for key in (CURL, HIGH_BAR):
                with patch.dict(VARIATIONS[key], action='generate'):
                    with self.assertRaises(ValueError):
                        builds.start_exercise(selection(key))
            queue.assert_not_called()
        self.assertFalse(builds.jobs)

    def test_poll_and_request_snapshots_cannot_change_a_running_job(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        request = selection(CARRY, duration_s=1.6)
        with patch.object(builds.worker, 'submit') as queue:
            queued = builds.start_exercise(request)
            request['parameters']['duration_s'] = 2
            queued['request']['equipment']['dumbbell'] = 4
            polled = builds.status(queued['run'])
            polled['request']['variation_id'] = CURL
            expected = selection(CARRY, duration_s=1.6)
            self.assertEqual(builds.status(queued['run'])['request'], expected)
            queue.assert_called_once_with(builds.execute_animation, queued['run'], 1.6, expected)

    def test_only_supported_inputs_dispatch_to_real_adapters(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            for path in ('low-arm', 'counterbalance'):
                for seconds in (3, 4):
                    request = selection(SQUAT, duration_s=seconds, arm_path=path)
                    job = builds.start_exercise(request)
                    queue.assert_called_with(builds.execute, job['run'], seconds, path, request)
                    self.assertEqual(job['state'], 'queued')
                    self.assertEqual(recipe_for(seconds, path)['variation'], SQUAT)
            for seconds in (1.6, 2):
                request = selection(CARRY, duration_s=seconds)
                job = builds.start_exercise(request)
                queue.assert_called_with(builds.execute_animation, job['run'], seconds, request)
                self.assertNotEqual(builds.start_exercise(request)['run'], job['run'])
        self.assertEqual(builds.status('0'*32), {})

    def test_cold_progress_counts_only_the_pinned_installed_models_for_the_selected_path(self):
        import squat_timed_build as timed
        from exercise_variations import stage_progress
        job = dict(run='1'*32, state='building', stage_code='parent')
        installed = {timed.CONTROL:timed.CONTROL_SHA, timed.PARENT/MODEL:'changed'}
        with patch.object(Path, 'is_file', lambda p:p in installed), \
                patch.object(timed, 'sha', side_effect=installed.__getitem__):
            for arm, total in [('low-arm',2),('counterbalance',3)]:
                job['request'] = selection(SQUAT, arm_path=arm, duration_s=4)
                self.assertEqual(stage_progress(job), dict(label='Base models on file', count=1, total=total))
            installed[timed.PARENT/MODEL] = ARM_PATHS['low-arm']['parent']
            self.assertEqual(stage_progress(job)['count'], 2)
            installed[timed.COUNTER_PARENT/MODEL] = ARM_PATHS['counterbalance']['parent']
            self.assertEqual(stage_progress(job)['count'], 3)
            job['state'] = 'failed'
            self.assertIsNone(stage_progress(job))

    def test_stage_counts_exclude_partial_probes_unrelated_files_and_finished_jobs(self):
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        scratch = Path(os.environ.get('FMS_EVIDENCE_ROOT', ROOT/'outputs'))
        scratch.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=scratch) as temp, \
                patch('exercise_variations.ROOT', Path(temp)), patch.object(builds.worker, 'submit'):
            run = builds.start_exercise(selection(CARRY, duration_s=2))['run']
            job = builds.jobs[run]
            folder = Path(temp)/'outputs/animation-recipes'/('carry-' + run)
            folder.mkdir(parents=True)
            job.update(state='building', stage_code='geometry')
            for suffix in ('surface', 'l-equipment', 'r-equipment'):
                (folder/f'carry-0-{suffix}.f32').write_bytes(b'probe')
                (folder/f'control-6-{suffix}.f32').write_bytes(b'out of range')
            (folder/'carry-1-surface.f32').write_bytes(b'partial')
            self.assertEqual(builds.status(run)['progress'], dict(label='Comparison poses', count=1, total=14))
            job.update(stage_code='render')
            camera = folder/'capture/frames-side'
            camera.mkdir(parents=True)
            for frame in ('0000','0049','0050','poster'):
                (camera/(frame+'.png')).write_bytes(b'frame')
            (camera/'0002.png').touch()
            self.assertEqual(builds.status(run)['progress'], dict(label='Camera frames', count=2, total=100))
            self.assertNotIn('progress', job)
            with patch.object(Path, 'glob', side_effect=OSError('unavailable')):
                self.assertEqual(builds.status(run), job)
            job.update(state='failed')
            self.assertNotIn('progress', builds.status(run))
            squat = builds.start_exercise(selection(SQUAT, duration_s=3, arm_path='low-arm'))['run']
            builds.jobs[squat].update(state='building', stage_code='render')
            self.assertEqual(builds.status(squat)['progress'], dict(label='Camera frames', count=0, total=270))

    def test_invalid_and_overclaimed_requests_never_enqueue(self):
        squat = selection(SQUAT, duration_s=3, arm_path='low-arm')
        carry = selection(CARRY, duration_s=2)
        builds = Builds()
        self.addCleanup(builds.worker.shutdown)
        with patch.object(builds.worker, 'submit') as queue:
            bad = [selection(HIGH_BAR), selection(CURL), dict(squat, variation_id='../air-squat'),
                   dict(carry, variation_id='unknown'), dict(carry, variation_id=SQUAT),
                   dict(carry, capability_sha256='a'*64), dict(carry, equipment={'dumbbell':1}),
                   dict(carry, equipment={'dumbbell':True}), dict(squat, equipment={'barbell':1}),
                   dict(squat, schema='fms-exercise-request/0'), dict(squat, engineering='PASS'),
                   dict(carry, parameters={'duration_s':3}), dict(carry, parameters={'duration_s':False}),
                   dict(carry, parameters={'duration_s':2,'arm_path':'low-arm'}),
                   dict(carry, path='../work'), dict(squat, parameters={'duration_s':3}),
                   selection(SQUAT, duration_s=3, arm_path='../counterbalance'),
                   selection(SQUAT, duration_s=3.0, arm_path='low-arm'),
                   selection(SQUAT, duration_s=2, arm_path='low-arm')]
            for item in bad:
                with self.subTest(request=item), self.assertRaises(ValueError):
                    builds.start_exercise(item)
            queue.assert_not_called()
            self.assertFalse(builds.jobs)

    def test_no_untrusted_name_or_foreign_run_can_supply_a_delivery(self):
        request = selection(CARRY, duration_s=1.6)
        for run in ('../output', 'c:/review', '0'*33, '0'*32):
            with self.subTest(run=run), self.assertRaises(ValueError):
                delivery(run, request, dict(run='carry-'+'1'*32, variation=CARRY, engineering='BLOCKED', public_ready=False))
        for key in (CURL, HIGH_BAR, 'unknown'):
            with self.assertRaises(ValueError):
                open_package(b'data', digest(b'data'), key)
        with self.assertRaisesRegex(ValueError, 'run'):
            delivery('1' * 32, selection(SQUAT, duration_s=3, arm_path='low-arm'),
                     dict(run='2' * 32, duration_s=3, arm_path='low-arm', cached=False,
                          id=build_id(recipe_for(3))))

    def test_both_squat_cameras_must_match_the_same_sealed_run(self):
        key = build_id(recipe_for(4))
        source = ROOT/'outputs/squat-builds'/key
        if not (source/'receipt.json').is_file():
            self.skipTest('Prepared timed squat unavailable')
        run = '1' * 32
        request = selection(SQUAT, arm_path='low-arm', duration_s=4)
        folder = ROOT/'outputs/squat-builds/runs'/run/key
        index = json.loads((source/'review-archives.json').read_bytes())
        entries = index['archives']
        side, front = (entries[view]['file'] for view in ('side','front'))
        receipt = json.loads((source/'receipt.json').read_bytes())
        files = {name:(source/name).read_bytes() for name in (*receipt['files_sha256'], 'receipt.json')}
        result = dict(id=key, run=run, cached=False, glb_sha256=index['glb_sha256'],
                      receipt_sha256=digest(files['receipt.json']), **request['parameters'])

        # Portable pairing is based on the complete common file table, even
        # for members not exposed as downloads by the browser.
        with ZipFile(BytesIO(files[side])) as archive:
            common = {name:dict(sha256=digest(archive.read(name)), bytes=archive.getinfo(name).file_size)
                      for name in archive.namelist() if name not in {'manifest.json', 'side.mp4'}}
        for name in (side, front):
            data = files[name]
            checked = open_package(data, digest(data), SQUAT)
            self.assertEqual(checked['shared_files_sha256'], digest(encoded(common)))
            self.assertNotIn('alternate', checked)
        self.assertIn('media.json', common)
        self.assertIn('ATTRIBUTION.md', common)

        def read(path, mode):
            self.assertEqual(mode, 'rb')
            return BytesIO(files[path.relative_to(folder).as_posix()])

        # Alter only in-memory copies, including a valid archive from the wrong camera.
        with patch('squat_timed_build.confirm_inputs') as confirm, patch.object(Path, 'open', read):
            review = delivery(run, request, result)
            confirm.assert_called_once_with('low-arm', json.loads(files['receipt.json'])['inputs_sha256'])
            pin = digest(encoded(receipt['inputs_sha256']))
            self.assertEqual(delivery(run, request, result, inputs_sha256=pin), review)
            with self.assertRaisesRegex(ValueError, 'changed during'):
                delivery(run, request, result, inputs_sha256='0'*64)
            for name in (MODEL, 'side.mp4', 'recipe.json', 'arm-clearance.json', 'licenses/MPFB-ASSETS-CC0.md'):
                with self.subTest(name=name), patch.dict(files, {name:files[name]+b'x'}), self.assertRaises(ValueError):
                    delivery(run, request, result)
            for name in ('squat-technical.png', 'squat-technical.mp4'):
                altered = files[name] + b'x'
                changed = deepcopy(receipt)
                changed['files_sha256'][name] = digest(altered)
                raw = encoded(changed)
                with self.subTest(name=name), patch.dict(files, {name:altered, 'receipt.json':raw}), \
                        self.assertRaisesRegex(ValueError, 'poster_sha256|mp4_sha256'):
                    delivery(run, request, dict(result, receipt_sha256=digest(raw)))
            confirm.side_effect = RuntimeError('Changed parent')
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                delivery(run, request, result)
            confirm.side_effect = None
            other = review['alternate']
            self.assertEqual(review['download'], '/' + (folder/side).relative_to(ROOT).as_posix())
            self.assertEqual(other['download'], '/' + (folder/front).relative_to(ROOT).as_posix())
            self.assertEqual(other['camera'], 'front')
            self.assertEqual(other['archive_sha256'], digest(files[front]))
            self.assertEqual(other['video']['sha256'], entries['front']['preview_sha256'])
            self.assertNotEqual(other['video']['sha256'], review['members']['video']['sha256'])
            for bad in (files[side], files[front][:-1]):
                with patch.dict(files, {front:bad}), self.assertRaises(ValueError):
                    delivery(run, request, result)
            for field in ('front.mp4', 'recipe.json', 'media.json'):
                receipt = json.loads(files['receipt.json'])
                receipt['files_sha256'][field] = 'f'*64
                data = json.dumps(receipt).encode()
                with self.subTest(field=field), patch.dict(files, {'receipt.json':data}), self.assertRaises(ValueError):
                    delivery(run, request, dict(result, receipt_sha256=digest(data)))

    def test_current_carry_needs_the_loose_exports_but_portable_review_does_not(self):
        # A sealed loaded v4 fixture. Never change the run or any of its referenced inputs.
        run = 'a4f9b11b743542aba542618bf01f39d7'
        folder = ROOT/'outputs/animation-recipes'/('carry-' + run)
        if not (folder/'review.zip').is_file():
            self.skipTest('Prepared v4 exercise carry unavailable')
        data = (folder/'review.zip').read_bytes()
        receipt = json.loads((folder/'review-receipt.json').read_bytes())
        request = request_for(CARRY, dict(duration_s=1.6))
        expected = receipt['archive_sha256']
        if digest(CARRY_VERIFIER.read_bytes()) != CARRY_VERIFIER_SHA256:
            with self.assertRaisesRegex(ValueError, 'File fingerprint mismatch: studio/animation_recipe.py'):
                delivery(run, request, receipt, inputs_sha256=CARRY_INPUTS_SHA256)
        with historical_carry_verifier():
            self.assertEqual(delivery(run, request, receipt, inputs_sha256=CARRY_INPUTS_SHA256)['archive_sha256'], expected)
            with self.assertRaisesRegex(ValueError, 'changed during'):
                delivery(run, request, receipt, inputs_sha256='0'*64)
            original = Path.read_bytes
            for name in ('carry.glb', 'side.mp4', 'motion.json', 'recipe.json', 'geometry.json', 'licenses/handhold.txt'):
                def changed(path):
                    return original(path) + (b'x' if path == folder/name else b'')
                with self.subTest(name=name), patch.object(Path, 'read_bytes', changed), \
                        self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                    delivery(run, request, receipt)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('Portable ZIP used a local file')):
            self.assertEqual(open_package(data, expected, CARRY)['archive_sha256'], expected)

    def test_early_carry_studies_bind_the_walk_and_measured_stride(self):
        # Reissue consistent manifests and ZIP fingerprints in memory. The original
        # four-probe v1 control and five-probe v2 control must both remain readable.
        root = ROOT/'outputs/animation-recipes'
        for run in ('carry-cycle005-review', 'carry-b54d8776cd97462a', 'carry-cycle010-mounted'):
            path = root/run/'review.zip'
            if not path.exists():
                self.skipTest('Prepared early carry studies unavailable')
            with ZipFile(path) as bundle:
                original = {k: bundle.read(k) for k in bundle.namelist() if k != 'manifest.json'}
            for fault in ('genuine', 'clip', 'license', 'approval', 'walk', 'control', 'poster', 'pose', 'gate'):
                with self.subTest(run=run, fault=fault):
                    files = original.copy()
                    recipe = json.loads(files['recipe.json'])
                    evidence = recipe['review']['evidence']
                    source = recipe['motion']['source']
                    report = recipe['equipment_contact']['evidence']['geometry']

                    def replace(ref, value):
                        files[ref['path']] = encoded(value)
                        ref['sha256'] = digest(files[ref['path']])

                    if fault in ('clip', 'license', 'approval', 'pose'):
                        motion = json.loads(files[source['path']])
                        if fault == 'pose':
                            motion['tracks'][0]['values'][0][0] += .01
                        else:
                            motion.update({'clip': dict(source_clip='Jog'), 'license': dict(source_license='private'),
                                           'approval': dict(public_ready=True)}[fault])
                        replace(source, motion)
                        geometry = json.loads(files[report['path']])
                        replace(report, dict(geometry, motion_sha256=source['sha256']))
                    elif fault == 'walk':
                        ref = evidence['normalized_walk']
                        replace(ref, dict(json.loads(files[ref['path']]), license='private'))
                    elif fault == 'control':
                        ref = evidence['blender-parity.json']
                        native = json.loads(files[ref['path']])
                        native['cases'][1]['samples'].pop()
                        replace(ref, native)
                    elif fault == 'poster':
                        replace(recipe['outputs']['poster'], {'unrelated': True})
                    elif fault == 'gate':
                        geometry = json.loads(files[report['path']])
                        geometry['cases']['carry']['lower_shape_pass'] = True
                        replace(report, geometry)
                    files['recipe.json'] = encoded(recipe)
                    files['manifest.json'] = encoded(manifest(files, recipe))
                    data = archive_bytes(files)
                    if fault == 'genuine':
                        self.assertEqual(carry_receiver(data, digest(data), include_assets=False)['engineering'],
                                         'BLOCKED')
                        with self.assertRaisesRegex(ValueError, 'loaded carry'):
                            open_package(data, digest(data), CARRY)
                    else:
                        with self.assertRaises(ValueError):
                            carry_receiver(data, digest(data), include_assets=False)

    def test_carry_front_must_be_the_original_recording_at_its_declared_path(self):
        path = ROOT/'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip'
        if not path.is_file():
            self.skipTest('Prepared loaded carry unavailable')
        with ZipFile(path) as bundle:
            original = {name:bundle.read(name) for name in bundle.namelist() if name != 'manifest.json'}
        for fault in ('wrong name', 'side as front'):
            files = original.copy()
            recipe = json.loads(files['recipe.json'])
            front = recipe['outputs']['front_loop']
            if fault == 'wrong name':
                files['wrong.mp4'] = files.pop(front['path'])
                front['path'] = 'wrong.mp4'
            else:
                files[front['path']] = files[recipe['outputs']['loop']['path']]
                front['sha256'] = digest(files[front['path']])
                ref = recipe['review']['evidence']['browser.json']
                browser = json.loads(files[ref['path']])
                browser['videos']['front']['sha256'] = front['sha256']
                files[ref['path']] = json.dumps(browser).encode()
                ref['sha256'] = digest(files[ref['path']])
            files['recipe.json'] = json.dumps(recipe).encode()
            files['manifest.json'] = json.dumps(manifest(files, recipe)).encode()
            data = archive_bytes(files)
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, 'path|reviewed stride'):
                open_package(data, digest(data), CARRY)

    def test_refingerprinted_carry_needs_unmodified_scope_and_consumer_samples(self):
        path = ROOT/'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip'
        if not path.is_file():
            self.skipTest('Prepared loaded carry unavailable')
        with ZipFile(path) as bundle:
            original = {name: bundle.read(name) for name in bundle.namelist() if name != 'manifest.json'}
        for label, report, change in [
            ('approval claim', None, lambda r: r['review'].update(scope='Exercise approved')),
            ('derivation', None, lambda r: r['motion'].update(derivation='High bar')),
            ('coverage', None, lambda r: r['equipment_contact'].update(coverage='full-cycle')),
            ('missing probe', 'browser.json', lambda r: r['cases'][0]['samples'].pop()),
            ('wrong time', 'blender-parity.json', lambda r: r['cases'][1]['samples'][2].update(time=.1)),
            ('bad equipment', 'browser.json', lambda r: r['cases'][0]['samples'][1]['equipment'].update(
                {'Dumbbell.R':1e-5})),
            ('invalid validator', 'carry.glb.gltf.json', lambda r: r.update(status='FAIL')),
        ]:
            with self.subTest(label=label):
                files = original.copy()
                recipe = json.loads(files['recipe.json'])
                if report:
                    ref = recipe['review']['evidence'][report]
                    edited = json.loads(files[ref['path']])
                    change(edited)
                    files[ref['path']] = json.dumps(edited).encode()
                    ref['sha256'] = digest(files[ref['path']])
                else:
                    change(recipe)
                files['recipe.json'] = json.dumps(recipe).encode()
                files['manifest.json'] = json.dumps(manifest(files, recipe)).encode()
                data = archive_bytes(files)
                with self.assertRaises(ValueError):
                    open_package(data, digest(data), CARRY)

    def test_both_carry_receivers_bind_all_sources_rights_and_evidence_roles(self):
        path = ROOT/'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip'
        if not path.is_file():
            self.skipTest('Prepared loaded carry unavailable')
        with ZipFile(path) as bundle:
            original = {name: bundle.read(name) for name in bundle.namelist() if name != 'manifest.json'}
        for fault in ('genuine', 'rights', 'role swap', 'notice', 'source', 'walk', 'rig', 'extra', 'path'):
            files = original.copy()
            recipe = json.loads(files['recipe.json'])
            rights = recipe['source_rights']
            evidence = rights['evidence']
            if fault == 'rights':
                rights['redistribution'] = 'approved'
            elif fault == 'role swap':
                # Same MIT bytes, but a different license role and path.
                evidence['project'], evidence['equipment'] = evidence['equipment'], evidence['project']
            elif fault == 'extra':
                recipe['review']['evidence']['extra'] = dict(path='unrelated.txt', sha256=digest(b'other'))
                files['unrelated.txt'] = b'other'
            elif fault == 'path':
                ref = recipe['equipment_contact']['evidence']['attachments']
                files['other/grip-transport.json'] = files.pop(ref['path'])
                ref['path'] = 'other/grip-transport.json'
            elif fault != 'genuine':
                ref = {'notice': evidence['mpfb'], 'source': evidence['walk_clip_pack'],
                       'walk': recipe['review']['evidence']['normalized_walk'], 'rig': recipe['rig']['source']}[fault]
                files[ref['path']] = b'{}'
                ref['sha256'] = digest(b'{}')
            files['recipe.json'] = json.dumps(recipe).encode()
            files['manifest.json'] = json.dumps(manifest(files, recipe)).encode()
            data = archive_bytes(files)
            if fault == 'genuine':
                self.assertEqual(carry_receiver(data, digest(data), include_assets=False)['engineering'], 'BLOCKED')
                self.assertEqual(open_package(data, digest(data), CARRY)['status'], 'Engineering BLOCKED')
                continue
            with self.subTest(fault=fault, reader='dedicated'), self.assertRaises(ValueError):
                carry_receiver(data, digest(data), include_assets=False)
            with self.subTest(fault=fault, reader='studio'), self.assertRaises(ValueError):
                open_package(data, digest(data), CARRY)

    def test_marked_poses_are_bound_to_all_four_exported_clips(self):
        from squat_contact import Clip, load
        self.assertEqual(set(REVIEW_POSES), {(arm, seconds) for arm in ARM_PATHS for seconds in DURATIONS})
        for (arm, seconds), sha in REVIEW_POSES.items():
            with self.subTest(arm=arm, seconds=seconds):
                model = ROOT/'outputs/squat-builds'/build_id(recipe_for(seconds, arm))/MODEL
                if not model.is_file():
                    self.skipTest('Prepared timed squat unavailable')
                self.assertEqual(digest(model.read_bytes()), ARM_PATHS[arm]['timed'][seconds])
                observed = review_poses(Clip(*load(model)), seconds)
                self.assertEqual(digest(encoded(observed)), sha)

    def test_reissued_squat_cannot_claim_equipment_or_relicense_the_skin(self):
        path = next((ROOT/'outputs/squat-builds').glob('*/air-squat-side-*.zip'), None)
        if path is None:
            self.skipTest('Prepared timed squat unavailable')
        with ZipFile(path) as bundle:
            original = {name: bundle.read(name) for name in bundle.namelist()}
        for field in ('equipment', 'asset_license', 'notice', 'upstream', 'license_files', 'reference',
                      'motion', 'parent_pose', 'release', 'manifest'):
            with self.subTest(field=field):
                files = original.copy()
                provenance = json.loads(files['provenance.json'])
                if field == 'equipment':
                    provenance['equipment'] = {'dumbbell': 2}
                elif field == 'asset_license':
                    provenance['character'][field] = 'unreviewed'
                elif field == 'notice':
                    name = 'licenses/MPFB-ASSETS-CC0.md'
                    files[name] = b'Other notice'
                    provenance['input_sha256']['parent/' + name] = digest(files[name])
                elif field == 'upstream':
                    provenance['upstream']['commit'] = '0' * 40
                elif field == 'license_files':
                    provenance['character']['license_files'] = ['licenses/OPENGYM-MIT.txt']
                elif field == 'reference':
                    provenance['reference']['limits'] = 'Approved for public use'
                elif field == 'motion':
                    provenance['motion']['redistribution'] = 'approved'
                elif field == 'parent_pose':
                    provenance['input_sha256']['parent/' + json.loads(files['manifest.json'])['motion']] = '0' * 64
                elif field == 'release':
                    provenance['redistribution'] = 'approved'
                files['provenance.json'] = json.dumps(provenance).encode()
                record = json.loads(files['manifest.json'])
                if field == 'manifest':
                    record['public_ready'] = True
                for name in record['files']:
                    record['files'][name] = dict(sha256=digest(files[name]), bytes=len(files[name]))
                files['manifest.json'] = json.dumps(record).encode()
                data = archive_bytes(files)
                reason = 'equipment|asset_license|component notice|provenance|parent pose|manifest'
                with self.assertRaisesRegex(ValueError, reason):
                    open_package(data, digest(data), SQUAT)
                with self.assertRaisesRegex(ValueError, reason):
                    timed_review(data, digest(data))

    def test_reissued_squat_cannot_substitute_a_same_duration_arm_path_or_rewrite_readback(self):
        root = ROOT/'outputs/squat-builds'
        parent = root/build_id(recipe_for(3, 'counterbalance'))
        other = root/build_id(recipe_for(3, 'low-arm'))/'side.mp4'
        path = next(parent.glob('air-squat-side-*.zip'), None)
        if not path or not other.is_file():
            self.skipTest('Both three-second squat fixtures are required')
        data = path.read_bytes()
        self.assertEqual(open_package(data, digest(data), SQUAT)['parameters']['arm_path'], 'counterbalance')
        self.assertEqual(load_timed_review(path, digest(data))[2], digest(data))
        with ZipFile(BytesIO(data)) as bundle:
            original = {name: bundle.read(name) for name in bundle.namelist()}
        self.assertNotEqual(original['side.mp4'], other.read_bytes())
        for case, reason in [('missing sample', 'sample time'), ('underreported maximum', 'Native squat parity'),
                             ('empty browser', 'comparisons'), ('pixel gate', 'pixel comparison'),
                             ('changed measurement', 'reviewed study'), ('wrong arm path', 'reviewed study'),
                             ('replaced capture', 'frame measurements'), ('false wrist reach', 'Marked poses'),
                             ('missing poses', 'Marked poses'), ('omitted proof', 'Missing recording evidence'),
                             ('stripped attribution', 'Changed squat attribution')]:
            with self.subTest(case=case):
                files = original.copy()
                native, browser, media = (json.loads(files[name]) for name in
                                          ('blender-parity.json', 'viewer-parity.json', 'media.json'))
                if case == 'missing sample':
                    native['samples'].pop(1)
                elif case == 'underreported maximum':
                    native['samples'][2]['symmetric_vertex_set_m'] = .001
                elif case == 'empty browser':
                    browser.update(comparisons=0, max_joint_error_m=.001)
                elif case == 'changed measurement':
                    browser['max_joint_error_m'] /= 2
                elif case == 'pixel gate':
                    media['camera_previews']['side']['psnr_db'] = 35
                elif case == 'wrong arm path':
                    files['side.mp4'] = other.read_bytes()
                    sha = digest(files['side.mp4'])
                    media['camera_previews']['side']['sha256'] = sha
                    proof = media['recorded_body']['cameras']['side']
                    proof['video_sha256'] = proof['encode_replay']['mp4_sha256'] = sha
                elif case == 'replaced capture':
                    proof = media['recorded_body']['cameras']['side']
                    for key in ('capture_holds', 'encode_replay'):
                        proof[key]['png_sequence_sha256'] = 'd'*64
                elif case == 'omitted proof':
                    build = json.loads(files['build.json'])
                    provenance = json.loads(files['provenance.json'])
                    del media['recorded_body'], build['recording_evidence']
                    for name in ('recorded_body', 'recorded_shape', 'recorded_motion', 'capture_holds', 'encoded_captures'):
                        del provenance['input_sha256']['studio/squat_' + name + '.py']
                    files['build.json'] = json.dumps(build).encode()
                    files['provenance.json'] = json.dumps(provenance).encode()
                elif case == 'stripped attribution':
                    files['ATTRIBUTION.md'] = b'Public use approved'
                else:
                    timeline = json.loads(files['timeline.json'])
                    if case == 'false wrist reach':
                        timeline['review_poses']['samples'][2]['wrist_ahead_of_shoulder_mm'] = 9999
                    else:
                        del timeline['review_poses']
                    files['timeline.json'] = json.dumps(timeline).encode()
                    validation = json.loads(files['validation.json'])
                    validation['timeline_sha256'] = digest(files['timeline.json'])
                    files['validation.json'] = json.dumps(validation).encode()
                if case in ('missing sample', 'underreported maximum'):
                    files['blender-parity.json'] = json.dumps(native).encode()
                    validation = json.loads(files['validation.json'])
                    validation['geometry_sha256']['blender-parity.json'] = digest(files['blender-parity.json'])
                    files['validation.json'] = json.dumps(validation).encode()
                files['viewer-parity.json'] = json.dumps(browser).encode()
                files['media.json'] = json.dumps(media).encode()
                record = json.loads(files['manifest.json'])
                for name in record['files']:
                    record['files'][name] = dict(sha256=digest(files[name]), bytes=len(files[name]))
                files['manifest.json'] = json.dumps(record).encode()
                changed = archive_bytes(files)
                with self.assertRaisesRegex(ValueError, reason):
                    open_package(changed, digest(changed), SQUAT)
                with self.assertRaisesRegex(ValueError, reason):
                    timed_review(changed, digest(changed))
                with self.assertRaisesRegex(ValueError, reason):
                    timed_review(changed)

    def test_prepared_carry_and_squat_archives_match_browser_byte_spans(self):
        fixtures = [(CARRY, ROOT/'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip'),
                    (CARRY, ROOT/'outputs/animation-recipes/carry-394e8aba833e4ac0/review.zip')]
        fixtures.extend((SQUAT, path) for path in (ROOT/'outputs/squat-builds').glob('*/air-squat-*.zip'))
        if not all(path.is_file() for _, path in fixtures) or len(fixtures) <= 2:
            self.skipTest('Prepared carry and squat packages unavailable')
        for key, path in fixtures:
            with self.subTest(file=path):
                data = path.read_bytes()
                known = digest(data)
                opened = open_package(data, known, key)
                self.assertEqual(opened['schema'], REVIEW)
                self.assertEqual(opened['capability_sha256'], capability(key)['capability_sha256'])
                self.assertNotIn('run', opened)
                self.assertNotIn('download', opened)
                self.assertEqual(opened['variation_id'], key)
                self.assertFalse(opened['public_ready'])
                validate_request(selection(key, **opened['parameters']))
                if key == SQUAT:
                    self.assertNotIn('alternate', opened)
                    self.assertTrue(path.name.startswith('air-squat-' + opened['camera'] + '-'))
                else:
                    other = opened['alternate']
                    self.assertEqual(other['archive_sha256'], known)
                    self.assertNotIn('download', other)
                    self.assertEqual(other['camera'], 'front')
                    span = other['video']
                    with ZipFile(BytesIO(data)) as archive:
                        video = archive.read(json.loads(archive.read('recipe.json'))['outputs']['front_loop']['path'])
                    self.assertEqual(digest(video), span['sha256'])
                    self.assertEqual(video, data[span['start']:span['start']+span['bytes']])
                for member in opened['members'].values():
                    start = member['start']
                    self.assertEqual(digest(data[start:start+member['bytes']]), member['sha256'])
                with self.assertRaises(ValueError):
                    open_package(data, '0'*64, key)
                with self.assertRaises(ValueError):
                    open_package(data, known, CARRY if key == SQUAT else SQUAT)
