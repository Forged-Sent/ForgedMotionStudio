from copy import deepcopy
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from exercise_journey_check import (CARRY, ROOT, SQUAT, browser_result, catalog, check_comparison, check_inputs, check_replay, check_saved_request,
                                    decode, digest, first_squat, matrix, request_for, verify)
from squat_portable import encoded


class JourneyReadbackTests(unittest.TestCase):
    def test_rebuild_report_cannot_count_a_missing_camera_or_omit_a_changed_file(self):
        request = request_for(SQUAT, dict(arm_path='low-arm',duration_s=4))
        inputs = dict(inputs_sha256='3'*64, input_count=54)
        outputs = dict(glb='4'*64,side='5'*64,front='6'*64,poster='7'*64)
        def snapshot(run, cameras, files):
            return dict(request=request,run=run,status='Technical preview',**inputs,archives=cameras,files=files)
        original = snapshot(None,dict(front='8'*64),dict(glb=outputs['glb'],front=outputs['front']))
        rebuilt = snapshot('a'*32,dict(side='b'*64,front='c'*64),outputs)
        report = dict(schema='fms-exercise-comparison/1', original=original, rebuilt=rebuilt,
                      compared=['glb','front'], different=[], public_ready=False)
        def run(id, archives):
            return dict(id=id, request=request, width=320, model=outputs['glb'], poster=outputs['poster'],
                        inputs=dict(before=inputs,built=inputs), status=original['status'], public_ready=False,
                        evidence={'motion_sha256':'9'*64}, cameras={camera:dict(archive=archive,
                        video=outputs[camera],decoded=120,decoded_sha256=['d'*64]*120)
                        for camera,archive in archives.items()})
        first = run('0'*32,dict(side='1'*64,front='8'*64))
        second = run(rebuilt['run'],rebuilt['archives'])
        def check(value, new):
            data = encoded(value)
            task = dict(comparisonSha256=digest(data),inputPin=inputs['inputs_sha256'],hands=[],comparisons=[])
            return check_comparison(data,task,new,task,first)
        self.assertEqual(check(report,second)['compared'],['glb','front'])
        for change in [dict(public_ready=True),dict(compared=['glb','front','side']),
                       dict(original=dict(original,files=outputs)),dict(rebuilt=dict(rebuilt,status='PASS')),
                       dict(original=dict(original,inputs_sha256='a'*64))]:
            with self.assertRaises(ValueError):
                check(dict(report,**change),second)
        for change in [dict(id=first['id']),dict(poster='1'*64),dict(evidence={})]:
            with self.assertRaises(ValueError):
                check(report,dict(second,**change))
        changed = deepcopy(second)
        changed['cameras']['side']['decoded_sha256'][66] = 'e'*64
        with self.assertRaises(ValueError):
            check(report,changed)

    def test_first_squat_needs_each_parent_then_camera_progress_and_is_not_a_full_journey(self):
        for arm,total in [('low-arm',2), ('counterbalance',3)]:
            settings = dict(arm_path=arm, duration_s=3)
            recent = dict(run='a'*32, parameters=settings, archive='b'*64, submissions=0)
            parents = [dict(label='Base models on file',count=i,total=total) for i in range(total)]
            camera = dict(label='Camera frames',count=6,total=270)
            task = dict(id=recent['run'], settings=settings, variation=SQUAT, width=960,
                        submissions=1, playingSwitch=True, recent=recent, returned='b'*64, reopened='b'*64,
                        inputs=dict(arm_path=arm,state='prepare',input_count=0,inputs_sha256=None),
                        denied='NOT VERIFIED. Wrong ZIP', progress=parents+[camera],
                        progressShown=parents[1].copy(), cameraProgressShown=camera.copy())
            report = dict(status='PASS', errors=[], catalog=catalog(), runs=[task],
                          tabRechecks=[dict(recent,width=960)])
            self.assertEqual(first_squat(report), task)
            with self.assertRaises(ValueError):
                matrix(report)
            for change in (lambda t: t['inputs'].update(state='checked'),
                           lambda t: t.update(variation=CARRY),
                           lambda t: t.update(width=321),
                           lambda t: t['progress'].pop(0),
                           lambda t: t['progress'][0].update(count=False),
                           lambda t: t['progress'][0].update(total=1),
                           lambda t: t['progress'].reverse(),
                           lambda t: t['progress'].pop(),
                           lambda t: t.pop('cameraProgressShown'),
                           lambda t: t['cameraProgressShown'].update(total=269),
                           lambda t: t['cameraProgressShown'].update(count=7)):
                edited = deepcopy(report)
                change(edited['runs'][0])
                with self.assertRaises(ValueError):
                    first_squat(edited)
            with self.assertRaises(ValueError):
                first_squat(dict(report,runs=[task,task]))

    def test_fresh_replay_binds_both_widths_frames_downloads_and_installation_state(self):
        # The build reader separately checks the underlying GLBs and recordings.
        # Here the second capture must reproduce that exact first observation.
        original = dict(runs=[])
        replay = dict(status='PASS', errors=[], source='a'*64, withoutInputs=True, views=[])
        files = {}
        for width in (320, 960):
            view = dict(viewport=dict(width=width, height=568 if width == 320 else 900),
                        touch=width == 320, frames={}, sources={}, fit={})
            replay['views'].append(view)
            for key in (SQUAT, CARRY):
                stem = f'{key}-{width}'
                expected = {}
                for ext in ('zip','zip.sha256','mp4','glb'):
                    name = stem + '.' + ext
                    files[name] = name.encode()
                    expected[ext] = digest(files[name])
                frames = [dict(index=i, front=dict(rgba=digest(f'{stem}-{i}'.encode()))) for i in range(3)]
                original['runs'].append(dict(variation=key, width=width, comparisons=frames,
                    reopened=expected['zip'] if key == CARRY else digest(stem.encode()),
                    downloads=dict(glb=expected['glb']), front=dict(zip=expected['zip'],mp4=expected['mp4'],
                                                                    checksum=expected['zip.sha256'])))
                view['frames'][key] = deepcopy(frames)
                view['sources'][key] = 'Local match NOT VERIFIED.'
                view['fit'][key] = dict(after=dict(visible=568,model=dict(top=6,bottom=200),
                    controls=dict(top=210,bottom=300),movie=dict(top=310,bottom=504),cameras=dict(top=510,bottom=552)))
            a, b = original['runs'][-2:]
            view['uploads'] = [a['front']['zip'],b['reopened'],a['reopened']]

        def check(record):
            files['journey.json'] = encoded(record)
            with patch.object(Path,'read_bytes',lambda p: files[p.name]):
                return check_replay(Path('portable'),original,'a'*64)

        self.assertEqual(check(replay)['presented_frames'],24)
        for change in (lambda r: r.update(source='b'*64), lambda r: r.update(status='NOT VERIFIED'),
                       lambda r: r['views'].pop(), lambda r: r['views'][0].update(touch=False),
                       lambda r: r['views'][0]['uploads'].reverse(),
                       lambda r: r['views'][1]['sources'].update({CARRY:'All inputs checked'}),
                       lambda r: r['views'][1]['frames'][SQUAT][1]['front'].update(rgba='0'*64),
                       lambda r: r['views'][0]['fit'][CARRY]['after']['cameras'].update(bottom=569)):
            edited = deepcopy(replay)
            change(edited)
            with self.assertRaises(ValueError):
                check(edited)
        for name in list(files):
            if name != 'journey.json':
                with patch.dict(files,{name:b'stale'}), self.assertRaises(ValueError):
                    check(replay)

    def test_source_counts_cannot_substitute_for_matching_build_inputs(self):
        records = {'parent/model':'a'*64}
        before = dict(arm_path='low-arm', state='checked', input_count=1, inputs_sha256=digest(encoded(records)))
        task = dict(variation=SQUAT, settings=dict(arm_path='low-arm', duration_s=3), inputs=before)
        self.assertEqual(check_inputs(task, records)['built'], before)
        self.assertEqual(check_inputs(dict(task, inputPin=before['inputs_sha256']), records)['built'], before)
        for bad in (None, '', '0'*64):
            with self.assertRaises(ValueError):
                check_inputs(dict(task, inputPin=bad), records)
        for edit in [dict(input_count=True), dict(state='prepare'), dict(arm_path='counterbalance'),
                     dict(inputs_sha256='0'*64), dict(approved=True)]:
            with self.assertRaises(ValueError):
                check_inputs(dict(task, inputs=dict(before, **edit)), records)
        with self.assertRaises(ValueError):
            check_inputs(task, {'parent/model':'b'*64})
        cold = dict(arm_path='low-arm', state='prepare', input_count=0, inputs_sha256=None)
        self.assertEqual(check_inputs(dict(task, inputs=cold), records)['built'], before)
        with self.assertRaises(ValueError):
            check_inputs(dict(task, inputs=cold, inputPin=before['inputs_sha256']), records)
        with self.assertRaises(ValueError):
            check_inputs(dict(variation=CARRY, settings=dict(duration_s=2), inputs=dict(cold, arm_path=None)), records)

    def test_saved_file_must_be_the_exact_supported_request_for_this_export(self):
        settings = dict(arm_path='low-arm', duration_s=3)
        request = request_for(SQUAT, settings)
        raw = encoded(request)
        task = dict(variation=SQUAT, settings=settings, requestSha256=digest(raw))
        self.assertEqual(check_saved_request(raw, task), request)
        with self.assertRaises(ValueError):
            check_saved_request(raw + b' ', task)
        for other in [encoded(request_for(CARRY, dict(duration_s=2))),
                      encoded(request_for(SQUAT, dict(settings, duration_s=4))),
                      encoded(dict(request, capability_sha256='1'*64)), encoded(dict(request, engineering='PASS')),
                      b'{"variation_id":"stale",' + raw[1:], raw + b' '*1024]:
            with self.assertRaises(ValueError):
                check_saved_request(other, dict(task, requestSha256=digest(other)))

    def test_whole_second_stride_round_trips_through_javascript_without_changing_the_receipt(self):
        review = dict(variation_id=CARRY, parameters=dict(duration_s=2.0), public_ready=False)
        browser = browser_result(review)
        self.assertIs(type(browser['parameters']['duration_s']), int)
        self.assertIs(type(review['parameters']['duration_s']), float)
        self.assertIs(browser['public_ready'], False)
        for other in (1.6, 2.000001, '2', True):
            original = dict(review, parameters=dict(duration_s=other))
            self.assertIs(browser_result(original), original)

    def test_partial_duplicate_and_stale_journeys_never_qualify_both_widths(self):
        progress = dict(count=4, total=10, label='Camera frames')
        runs = [dict(variation=variation, width=width, id=('%032x' % (width + i)),
                     submissions=1, playingSwitch=True, reopened='c'*64, returned='c'*64,
                     progressShown=progress, progress=[progress], denied='NOT VERIFIED. Wrong ZIP')
                for i, variation in enumerate((SQUAT, CARRY)) for width in (960, 320)]
        report = dict(status='PASS', errors=[], catalog=catalog(), runs=runs)
        self.assertEqual(matrix(report), runs)
        for task in runs:
            task['settings'] = dict(duration_s=2) if task['variation'] == CARRY else dict(duration_s=3, arm_path='low-arm')
            task['recent'] = dict(run=task['id'], parameters=task['settings'], archive=task['reopened'], submissions=0)
        self.assertEqual(matrix(report), runs)
        report['tabRechecks'] = [dict(task['recent'],width=task['width']) for task in runs]
        self.assertEqual(matrix(report), runs)
        report['tabRechecks'].extend(dict(task['recent'],width=320) for task in runs if task['width'] == 960)
        self.assertEqual(matrix(report), runs)
        for change in (lambda r: r['runs'].pop(),
                       lambda r: r.update(status='NOT VERIFIED'),
                       lambda r: r.update(errors=['bad preview']),
                       lambda r: r['runs'][3].update(variation=SQUAT),
                       lambda r: r['runs'][0].update(id=runs[1]['id']),
                       lambda r: r['runs'][0].update(id='../work'),
                       lambda r: r['runs'][0].update(progress=[]),
                       lambda r: r['runs'][0].update(submissions=2),
                       lambda r: r['runs'][0].pop('recent'),
                       lambda r: r['runs'][0]['recent'].update(run=runs[1]['id']),
                       lambda r: r['runs'][0]['recent'].update(submissions=1),
                       lambda r: r['runs'][0]['recent'].update(archive='b'*64),
                       lambda r: r['runs'][0]['recent'].update(parameters=dict(duration_s=4, arm_path='low-arm')),
                       lambda r: r['tabRechecks'].pop(),
                       lambda r: r['tabRechecks'][-1].update(archive='a'*64),
                       lambda r: r['tabRechecks'][-1].update(submissions=True),
                       lambda r: r['tabRechecks'][-1].update(width=960),
                       lambda r: r['runs'][0].update(returned='d'*64),
                       lambda r: r['catalog']['variations'][2].update(action='generate')):
            edited = deepcopy(report)
            change(edited)
            with self.assertRaises(ValueError):
                matrix(edited)

    def test_decode_requires_the_expected_clock_and_every_presentation_time(self):
        first = '0,0,0,1,24,' + 'a'*64
        second = '0,1,1,1,24,' + 'b'*64
        with patch('exercise_journey_check.subprocess.check_output') as ffmpeg:
            ffmpeg.return_value = f'#tb 0: 1/30\n{first}\n{second}\n'.encode()
            self.assertEqual(decode('movie', 30, 2), ['a'*64, 'b'*64])
            with self.assertRaises(ValueError):
                decode('movie', 25, 2)
            for bad in ['', first, second.replace('0,1,1', '0,1,2'), second.replace('b', 'a')]:
                ffmpeg.return_value = f'#tb 0: 1/30\n{first}\n{bad}'.encode()
                with self.assertRaises(ValueError):
                    decode('movie', 30, 2)

    def test_a_failed_readback_cannot_publish_or_replace_a_report(self):
        root = Path(os.environ.get('FMS_EVIDENCE_ROOT', ROOT/'outputs'))
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=root) as folder:
            source = Path(folder)
            out = source/'readback'
            (source/'journey.json').write_text('{"status":"NOT VERIFIED"}')
            with self.assertRaises(ValueError):
                verify(source, out)
            self.assertFalse((out/'readback.json').exists())
            (out/'readback.json').write_bytes(b'prior')
            with self.assertRaises(FileExistsError):
                verify(source, out)
            self.assertEqual((out/'readback.json').read_bytes(), b'prior')
