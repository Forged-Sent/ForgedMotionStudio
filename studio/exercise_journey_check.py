"""Recheck a complete exercise_studio_smoke journey or a separate first squat against local exports."""
import argparse
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from exercise_variations import (CARRY, ROOT, SQUAT, SYNTHETIC, capability, catalog, check_local_sources, delivery,
                                 digest, open_package, request_for, request_record, validate_request)
from squat_contact import Clip, load
from squat_portable import COMPONENT_NOTICES, encoded, fields, json_record, require
from squat_timing import MODEL, build_id, recipe_for

LIMIT_M = 1e-5


def browser_result(review):
    # The carry producer writes 2.0 seconds. JSON.stringify emits 2. Keep
    # the original numeric types for all Python-to-archive comparisons.
    if review['variation_id'] == CARRY and review['parameters'] == {'duration_s': 2.0}:
        return dict(review, parameters={'duration_s': 2})
    return review


def matrix(report):
    fields(report, status='PASS', errors=[], catalog=catalog())
    runs = report['runs']
    expected = {(variation, width) for variation in (CARRY, SQUAT) for width in (320, 960)}
    require(len(runs) == len(expected) and {(r['variation'], r['width']) for r in runs} == expected,
            'Expected one squat and one carry at each width')
    check_sessions(report)
    return runs


def check_sessions(report):
    runs = report['runs']
    require(all(re.fullmatch('[a-f0-9]{32}', r['id']) for r in runs)
            and len({r['id'] for r in runs}) == len(runs), 'Invalid or repeated build ID')
    # Historical journeys predate the tab list. A new journey must cover
    # every delivery if it claims any recent-build rechecks.
    recent = any('recent' in task for task in runs)
    if 'tabRechecks' in report:
        checks = report['tabRechecks']
        regular = {(task['id'], task['width']) for task in runs}
        narrowed = regular | {(task['id'], 320) for task in runs}
        require(recent and isinstance(checks, list) and all(isinstance(c,dict) for c in checks),
                'Missing recent build references')
        pairs = {(c.get('run'), c.get('width')) for c in checks}
        require(len(checks) == len(pairs) and pairs in (regular, narrowed),
                'Expected one live check for each visible build')
        for check in checks:
            original = next(task for task in runs if task['id'] == check['run'])
            fields(check, archive=original['reopened'], parameters=original['settings'], submissions=0)
    for run in runs:
        fields(run, submissions=1, playingSwitch=True, returned=run['reopened'])
        if recent:
            require(isinstance(run.get('recent'), dict), 'Missing recent build recheck')
            fields(run['recent'], run=run['id'], parameters=run['settings'], archive=run['reopened'], submissions=0)
        progress = run['progressShown']
        observed = {k: progress[k] for k in ('count', 'total', 'label')}
        require(0 < progress['count'] < progress['total'] and observed in run['progress']
                and run['denied'].startswith('NOT VERIFIED'),
                'Missing progress or checksum rejection')


def first_squat(report):
    """A single observed first build is never a substitute for the four-run matrix."""
    fields(report, status='PASS', errors=[], catalog=catalog())
    require(len(report['runs']) == 1 and 'tabRechecks' in report, 'Expected one first squat and its recheck')
    task = report['runs'][0]
    fields(task, variation=SQUAT)
    require(type(task['width']) is int and task['width'] in (320, 960), 'Missing first build viewport')
    check_sessions(report)
    settings = task['settings']
    request_for(SQUAT, settings)
    path = settings['arm_path']
    fields(task, inputs=dict(arm_path=path, state='prepare', input_count=0, inputs_sha256=None))
    # The parent progress bar counts only installed models with the expected
    # hashes. Require the transition to the separate timed camera counter.
    total = 3 if path == 'counterbalance' else 2
    observed = task['progress']
    parents = [p for p in observed if p['label'] == 'Base models on file']
    expected = [dict(label='Base models on file', count=i, total=total) for i in range(total+1)]
    require(encoded(parents) in (encoded(expected), encoded(expected[:-1])) and observed[:len(parents)] == parents,
            'Missing or out-of-order base models')
    fields(task['progressShown'], label='Base models on file', total=total)
    frames = task.get('cameraProgressShown')
    require(isinstance(frames,dict), 'Missing camera progress')
    fields(frames, label='Camera frames', total=3 * 30 * settings['duration_s'])
    require(type(frames['count']) is int and 0 < frames['count'] < frames['total']
            and any(encoded(p) == encoded(frames) for p in observed[len(parents):]), 'Missing camera progress')
    return task


def check_parents(run):
    """Revalidate the installed proof chain and match the timed build's input digest."""
    import squat_timed_build as timed
    timed.verify_original(timed.CONTROL.parent)
    contact, inputs = timed.inputs()
    models = [timed.CONTROL, timed.PARENT / MODEL]
    if run['request']['parameters']['arm_path'] == timed.COUNTERBALANCE:
        _, inputs = timed.counterbalance_inputs(timed.COUNTER_PARENT, contact)
        models.append(timed.COUNTER_PARENT / MODEL)
    fields(run['inputs']['built'], input_count=len(inputs), inputs_sha256=digest(encoded(inputs)))
    return {p.relative_to(ROOT).as_posix():timed.sha(p) for p in models}


def decode(video, fps, count):
    # Keep the real presentation times. Never resample to the expected rate.
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', str(video), '-map', '0:v:0',
                                   '-fps_mode', 'passthrough', '-f', 'framehash', '-hash', 'sha256', '-'])
    lines = raw.decode('ascii').splitlines()
    require(f'#tb 0: 1/{fps}' in lines, 'Unexpected decoded time base')
    frames = []
    for row in lines:
        if row.startswith('#'):
            continue
        stream, _, pts, duration, size, sha = map(str.strip, row.split(','))
        require(stream == '0' and int(pts) == len(frames) and duration == '1' and int(size) > 0
                and re.fullmatch('[0-9a-f]{64}', sha), 'Missing or invalid decoded frame')
        frames.append(sha)
    require(len(frames) == count and len(set(frames)) > 1, 'Missing motion or wrong recording length')
    return frames


def check_hands(clip, task, fps, count):
    """Read both camera anchors and wrists independently from the downloaded GLB."""
    indices = [0, count // 2, count - 1]
    require(len(task['hands']) == 2 * len(indices), 'Missing or excess hand observations')
    samples = []
    for index, poses, views in zip(indices, task['poses'], task['comparisons'], strict=True):
        time = index / fps
        fields(poses, frame=index, joints=163 if task['variation'] == SQUAT else 165)
        fields(views, index=index)
        require(0 <= poses['maximum_m'] < LIMIT_M and abs(poses['time'] - time) < 1e-5
                and abs(poses['media'] - time) < .001, 'Reopened pose or clock differs')
        world = clip.world(time)
        for side, focus in (('L', 'left'), ('R', 'right')):
            hand, = [h for h in task['hands'] if h['focus'] == focus and h['frame'] == index]
            require(abs(hand['time'] - time) < 1e-5, 'Hand on a different frame')
            wrist = [row[3] for row in world[clip.by_name['wrist.' + side]][:3]]
            knuckle = [row[3] for row in world[clip.by_name['finger3-1.' + side]][:3]]
            errors = [math.dist(wrist, hand['wrist']), math.dist(knuckle, hand['knuckle']),
                      math.dist(knuckle, hand['target'])]
            if side == 'R':
                errors += [math.dist(wrist, p['wrist']) for p in (poses, views['side'], views['front'])]
            require(all(e < LIMIT_M for e in errors), '3D hand or wrist differs from the exported pose')
            samples.append(dict(frame=index, focus=focus, wrist=wrist, knuckle=knuckle, maximum_m=max(errors)))
        require(views['side']['rgba'] != views['front']['rgba'], 'The camera images are identical')
        for camera in ('side', 'front'):
            view = views[camera]
            fields(view, camera=camera)
            require(abs(view['pose'] - time) < 1e-5 and abs(view['time'] - time) < 1e-5
                    and re.fullmatch('[a-f0-9]{64}', view['rgba']), 'Unmatched presented frame')
    bookmark = task['bookmark']
    fields(bookmark, frame=task['comparisons'][1]['front'])
    saved = bookmark['hand']
    fragment = '#{}/zip/{}/front/{}/{}'.format(task['variation'], bookmark['frame']['archive'],
                                                indices[1], saved['focus'])
    fields(bookmark, fragment=fragment)
    restored, = [s for s in samples if s['focus'] == saved['focus'] and s['frame'] == indices[1]]
    require(abs(saved['time'] - indices[1] / fps) < 1e-5 and
            math.dist(restored['knuckle'], saved['target']) < LIMIT_M and
            math.dist(restored['wrist'], saved['wrist']) < LIMIT_M, 'The saved hand view differs')
    return samples


def check_recordings(source, stem, task, review, count):
    recordings = {}
    variation = task['variation']
    for camera, suffix in (('side', ''), ('front', '-front')):
        base = stem + suffix
        data = (source/(base + '.zip')).read_bytes()
        checksum = digest(data)
        downloaded = task['front'] if suffix else task['downloads']
        fields(downloaded, **({'zip': checksum, 'reopened': checksum} if suffix else {'archive': checksum}))
        if not suffix:
            fields(task, reopened=checksum)
        # Use only the local delivery adapter's reconstructed path.
        entry = review['alternate'] if suffix and variation == SQUAT else review
        fields(entry, archive_sha256=checksum)
        require(data == (ROOT/entry['download'][1:]).read_bytes(), 'Downloaded ZIP differs from the isolated build')
        pin = (source/(base + '.zip.sha256')).read_bytes()
        label = camera if variation == SQUAT else 'both'
        expected = f'{checksum}  {variation}-{checksum[:12]}-{label}.zip\n'
        require(pin == expected.encode() and digest(pin) == downloaded['checksum'], 'Wrong saved checksum')
        opened = open_package(data, checksum, variation)
        fields(opened, status=review['status'], parameters=review['parameters'], checks=review['checks'], public_ready=False)
        span = opened['members']['video'] if camera == opened['camera'] else opened['alternate']['video']
        movie = source/(base + '.mp4')
        video = movie.read_bytes()
        sha = digest(video)
        require(data[span['start']:span['start'] + span['bytes']] == video and
                span['sha256'] == sha == downloaded['mp4' if suffix else 'video'], 'Changed MP4 bytes')
        for pair in task['comparisons']:
            fields(pair[camera], video=sha, archive=checksum)
        frames = decode(movie, review['fps'], count)
        recordings[camera] = dict(archive=checksum, video=sha, decoded=len(frames), distinct=len(set(frames)),
                                  decoded_sha256=frames)
    require(recordings['side']['decoded_sha256'] != recordings['front']['decoded_sha256'],
            'Expected different camera recordings')
    return recordings


def check_saved_request(raw, task):
    """Bind the actual downloaded file to the inputs used for this export."""
    require(0 < len(raw) <= 1024 and digest(raw) == task['requestSha256'], 'Wrong saved settings file')
    request = validate_request(request_record(raw))
    require(request == request_for(task['variation'], task['settings']), 'Different exercise settings')
    return request


def check_inputs(task, inputs):
    """Compare the selection-time snapshot with the independent builder record."""
    before = task['inputs']
    if 'inputPin' in task:
        fields(task, inputPin=before['inputs_sha256'])
    path = task['settings'].get('arm_path')
    require(bool(inputs), 'The builder did not identify its inputs')
    actual = dict(arm_path=path, state='checked', input_count=len(inputs), inputs_sha256=digest(encoded(inputs)))
    if before.get('state') == 'prepare':
        require(task['variation'] == SQUAT and before == dict(arm_path=path, state='prepare',
                input_count=0, inputs_sha256=None), 'Unexpected cold start')
    else:
        require(encoded(before) == encoded(actual), 'Build inputs differ from those shown before generation')
    return dict(before=before, built=actual)


def export_evidence(data, checksum, variation):
    """Record stable, verified motion, measurement and notice bytes across fresh run folders."""
    require(digest(data) == checksum, 'The checked camera archive changed')
    with ZipFile(BytesIO(data)) as archive:
        def read(name):
            return json_record(archive.read(name))

        def sha(name):
            return digest(archive.read(name))

        if variation == SQUAT:
            manifest = read('manifest.json')
            provenance = read('provenance.json')
            motion = provenance['motion']
            source = motion['source']
            source_sha = source.get('parent_motion', source)['original_motion_sha256']
            # The reviewed parent can have either qualified checkout line ending.
            require(source_sha in SYNTHETIC, 'Different original synthetic motion')
            notices = {name:sha('licenses/' + name) for name in COMPONENT_NOTICES}
            require(notices == COMPONENT_NOTICES, 'Changed squat notices')
            notices['attribution'] = sha('ATTRIBUTION.md')
            return dict(source_sha256=source_sha, local_source_sha256=digest((ROOT/'motions/synthetic/squat.json').read_bytes()),
                        motion_sha256=sha(manifest['motion']),
                        motion_license=motion['license'], notices=notices,
                        rig_sha256=provenance['parent_glb_sha256'], equipment={},
                        measurements=read('validation.json')['geometry_sha256'])
        require(variation == CARRY, 'Unknown build evidence')
        from athlete_carry import ATHLETE, EQUIPMENT, HANDHOLD, NOTICE, SOURCE, SOURCE_NOTICE
        recipe = read('recipe.json')
        rights = recipe['source_rights']
        refs = rights['evidence']
        files = dict(walk_clip_pack=SOURCE, walk_cc0=SOURCE_NOTICE, handhold=NOTICE,
                     mpfb=ROOT/'studio/licenses/MPFB-ASSETS-CC0.md', three=ROOT/'studio/licenses/THREE-LICENSE.txt',
                     project=ROOT/'LICENSE', equipment=EQUIPMENT.parent/'licenses/PROJECT-MIT.txt')
        require(set(refs) == files.keys() | {'attribution'}, 'Unexpected carry rights records')
        packaged = {role:sha(item['path']) for role,item in refs.items()}
        for role,path in files.items():
            require(packaged[role] == digest(path.read_bytes()), 'Changed carry source or notice: ' + role)
        motion = recipe['motion']['source']['path']
        fields(read(motion), source_clip='Walk', handhold_revision=HANDHOLD, source_license='CC0-1.0')
        evidence = recipe['equipment_contact']['evidence']
        require(sha(recipe['rig']['source']['path']) == digest(ATHLETE.read_bytes()) and
                sha(evidence['implement']['path']) == digest(EQUIPMENT.read_bytes()), 'Changed carry rig or implement')
        return dict(source_sha256=packaged.pop('walk_clip_pack'), motion_sha256=sha(motion),
                    motion_license=rights['motion_license'], notices=packaged, handhold_revision=HANDHOLD,
                    rig_sha256=recipe['rig']['source']['sha256'], equipment=dict(dumbbell=sha(evidence['implement']['path'])),
                    measurements={key:sha(evidence[key]['path']) for key in ('geometry','attachments')})


def check_run(source, out, task):
    variation, settings, run = task['variation'], task['settings'], task['id']
    row = capability(variation)
    squat = variation == SQUAT
    stem = ('squat-' if squat else 'carry-') + str(task['width'])
    request = check_saved_request((source/(stem + '-request.json')).read_bytes(), task)
    check_local_sources(variation)
    rights = ' · Motion ' + row['motion_license'] + ' · Athlete CC0-1.0 · Redistribution unreviewed'
    fields(task, sources='Local sources and packaged notices checked' + rights,
           portableSources='Packaged notices checked' + rights)
    model = (source/(stem + '.glb')).read_bytes()
    model_hash = digest(model)
    if squat:
        key = build_id(recipe_for(settings['duration_s'], settings['arm_path']))
        folder = ROOT/'outputs/squat-builds/runs'/run/key
        seal = dict(id=key, run=run, cached=False, glb_sha256=model_hash, **settings,
                    receipt_sha256=digest((folder/'receipt.json').read_bytes()))
        inputs = json_record((folder/'receipt.json').read_bytes())['inputs_sha256']
    else:
        folder = ROOT/'outputs/animation-recipes'/('carry-' + run)
        seal = json_record((folder/'review-receipt.json').read_bytes())
        inputs = json_record((folder/'motion.json').read_bytes())['inputs']
    verified_inputs = check_inputs(task, inputs)
    review = delivery(run, request, seal)
    fields(task, result=browser_result(review))
    poster = digest((source/(stem + '.png')).read_bytes())
    fields(task['downloads'], glb=model_hash, poster=poster)
    fields(review['members']['glb'], sha256=model_hash)
    fields(review['poster'] if squat else review['members']['poster'], sha256=poster)
    require(model == (folder/(MODEL if squat else 'carry.glb')).read_bytes(), 'Changed exported GLB')
    # The existing Khronos wrapper writes beside its input. Give it an
    # exclusive copy so reruns cannot replace original validation records.
    copy = out/(stem + '.glb')
    with copy.open('xb') as stream:
        stream.write(model)
    subprocess.run(['node', 'studio/validate_gltf.mjs', str(copy)], cwd=ROOT, check=True)
    gltf = json_record(Path(str(copy) + '.gltf.json').read_bytes())
    fields(gltf, glb_sha256=model_hash, status='PASS')
    fields(gltf['issues'], numErrors=0)
    clip = Clip(*load(copy))
    seconds, fps = settings['duration_s'], row['fps']
    require(len(clip.gltf['skins'][0]['joints']) == 163 and abs(clip.duration - seconds) < 1e-5,
            'Different rig or GLB duration')
    count = round(seconds * fps)
    hands = check_hands(clip, task, fps, count)
    videos = check_recordings(source, stem, task, review, count)
    evidence = export_evidence((source/(stem + '.zip')).read_bytes(), videos['side']['archive'], variation)
    native = json_record((folder/'blender-parity.json').read_bytes())
    browser = json_record((folder/('viewer-parity.json' if squat else 'browser.json')).read_bytes())
    fields(native, status='PASS')
    fields(browser, status='PASS')
    if squat:
        fields(native, glb_sha256=model_hash)
        fields(browser, glb_sha256=model_hash)
        errors = [native['maximum_m'], browser['max_joint_error_m']]
    else:
        errors = [max(max(p['joint_m'], p['skin_m'], *p['equipment'].values())
                      for case in report['cases'] for p in case['samples']) for report in (native, browser)]
    require(all(0 <= e < LIMIT_M for e in errors), 'Consumer parity exceeds the 10 µm limit')
    return dict(id=run, width=task['width'], request=request, request_sha256=task['requestSha256'],
                status=review['status'], public_ready=False, inputs=verified_inputs,
                model=model_hash, poster=poster, evidence=evidence, hands=hands, cameras=videos, blender=native['blender'],
                blender_m=errors[0], browser_m=errors[1], warnings=gltf['issues']['numWarnings'],
                reopen_m=max(p['maximum_m'] for p in task['poses']))


def check_replay(folder, original, journey_sha256):
    """Bind a fresh receiver to the original browser samples and re-downloaded bytes."""
    raw = (folder/'journey.json').read_bytes()
    replay = json_record(raw)
    fields(replay, status='PASS', errors=[], source=journey_sha256)
    require(type(replay.get('withoutInputs')) is bool, 'Missing installation state')
    views = replay['views']
    require(len(views) == 2 and {v['viewport']['width'] for v in views} == {320, 960},
            'Missing portable review width')
    samples, downloads = 0, []
    for view in views:
        width = view['viewport']['width']
        fields(view, touch=width == 320)
        require(set(view['frames']) == {SQUAT, CARRY}, 'Expected both recordings for both exercises')
        tasks = {r['variation']:r for r in original['runs'] if r['width'] == width}
        require(view['uploads'][:3] == [tasks[SQUAT]['front']['zip'], tasks[CARRY]['reopened'],
                                        tasks[SQUAT]['reopened']], 'Different portable archives')
        for variation in (SQUAT, CARRY):
            task = tasks[variation]
            fields(view['frames'], **{variation:task['comparisons']})
            samples += 2 * len(task['comparisons'])
            source = view['sources'][variation]
            if replay['withoutInputs']:
                require(source.startswith('Local match NOT VERIFIED.'), 'False local match with absent inputs')
            else:
                count = task['inputs']['input_count']
                require(source == f'All {count} input records in this ZIP match this computer.',
                        'Different portable input comparison')
            if width == 320:
                fit = view['fit'][variation]['after']
                require(fit['visible'] == view['viewport']['height'] == 568 and
                        0 <= fit['model']['top'] < fit['model']['bottom'] <= fit['controls']['top'] <
                        fit['controls']['bottom'] <= fit['movie']['top'] < fit['movie']['bottom'] <=
                        fit['cameras']['top'] < fit['cameras']['bottom'] <= fit['visible'],
                        'The paired views or camera controls do not fit')
            # Filenames are fixed by the browser harness, never read from a ZIP.
            stem = f'{variation}-{width}'
            front = task['front']
            hashes = {'zip':front['zip'], 'zip.sha256':front['checksum'], 'mp4':front['mp4'],
                      'glb':task['downloads']['glb']}
            for extension, expected in hashes.items():
                require(digest((folder/f'{stem}.{extension}').read_bytes()) == expected,
                        'Different portable download: ' + stem + '.' + extension)
            downloads.append(dict(variation=variation, width=width, hashes=hashes))
    return dict(journey_sha256=digest(raw), without_inputs=replay['withoutInputs'],
                presented_frames=samples, downloads=downloads)


def check_comparison(raw, task, run, prior_task, prior):
    """Reconstruct the browser's comparison from two separately checked deliveries."""
    fields(task, comparisonSha256=digest(raw), inputPin=run['inputs']['built']['inputs_sha256'])
    require(run['id'] != prior['id'], 'A rebuild needs a new run')
    for key in ('width', 'model', 'poster', 'request', 'status', 'evidence', 'public_ready'):
        require(run[key] == prior[key], 'Different rebuilt ' + key)
    require(run['inputs']['built'] == prior['inputs']['built'] == run['inputs']['before'],
            'Rebuilt from different source inputs')
    require(task['hands'] == prior_task['hands'], 'Different hand or wrist observations')
    frames = 0
    for camera in ('side','front'):
        new = run['cameras'][camera]
        old = prior['cameras'][camera]
        fields(new, video=old['video'], decoded_sha256=old['decoded_sha256'])
        frames += new['decoded']
        for a,b in zip(task['comparisons'], prior_task['comparisons'], strict=True):
            fields(a[camera], **{k:b[camera][k] for k in ('camera','time','pose','wrist','rgba')})

    def snapshot(record, portable):
        # The smoke opens a pair at 960 and just the front squat at 320.
        # The independent readback above always compares both complete builds.
        squat = record['request']['variation_id'] == SQUAT
        cameras = ['front'] if portable and squat and record['width'] == 320 else ['side','front']
        files = dict(glb=record['model'], **{c:record['cameras'][c]['video'] for c in cameras})
        if not (portable and squat):
            files['poster'] = record['poster']
        inputs = record['inputs']['built']
        return dict(request=record['request'], run=None if portable else record['id'], status=record['status'],
                    input_count=inputs['input_count'], inputs_sha256=inputs['inputs_sha256'],
                    archives={c:record['cameras'][c]['archive'] for c in cameras}, files=files)

    original = snapshot(prior, True)
    expected = dict(schema='fms-exercise-comparison/1', original=original, rebuilt=snapshot(run, False),
                    compared=list(original['files']), different=[], public_ready=False)
    require(encoded(json_record(raw)) == encoded(expected), 'Report differs from the actual rebuilt files')
    return dict(original=prior['id'], rebuilt=run['id'], comparison_sha256=digest(raw),
                compared=expected['compared'], decoded_frames=frames, presented_frames=2*len(task['comparisons']))


def verify(source, out, replay=None, *, first=False, rebuild_from=None):
    require(not (first and replay is not None), 'A paired replay requires the full generation journey')
    out.mkdir()
    raw = (source/'journey.json').read_bytes()
    report = json_record(raw)
    tasks = [first_squat(report)] if first else matrix(report)
    has_comparison = 'rebuildFrom' in report or any('comparisonSha256' in t for t in tasks)
    require(has_comparison == (rebuild_from is not None), 'Rebuild checks require the original --rebuild-from journey')
    runs = [check_run(source, out, task) for task in tasks]
    scope = 'First squat only' if first else 'Local exercise journey readback'
    result = dict(status='PASS', scope=scope, journey_sha256=digest(raw),
                  chromium=report['chromium'], runs=runs,
                  recent_rechecks=len(report.get('tabRechecks', [r for r in report['runs'] if 'recent' in r])),
                  frames=sum(c['decoded'] for r in runs for c in r['cameras'].values()),
                  hand_max_m=max(p['maximum_m'] for r in runs for p in r['hands']))
    if first:
        result['parents'] = check_parents(runs[0])
    if replay is not None:
        result['replay'] = check_replay(replay, report, result['journey_sha256'])
    if rebuild_from is not None:
        original = (rebuild_from/'journey.json').read_bytes()
        fields(report, rebuildFrom=digest(original))
        previous = matrix(json_record(original))
        require({t['id'] for t in previous}.isdisjoint(t['id'] for t in tasks), 'Reused an original run')
        folder = out/'original'
        folder.mkdir()
        result['rebuild_from'] = digest(original)
        result['comparisons'] = []
        for task,run in zip(tasks,runs,strict=True):
            key, width = task['variation'], task['width']
            prior_task, = (t for t in previous if t['variation'] == key and t['width'] == width)
            prior = check_run(rebuild_from, folder, prior_task)
            name = ('squat-' if key == SQUAT else 'carry-') + str(width) + '-comparison.json'
            result['comparisons'].append(check_comparison((source/name).read_bytes(), task, run, prior_task, prior))
    publish_readback(out, result)
    return result


def publish_readback(out, result):
    """Publish one complete receipt without replacing an earlier one."""
    temporary = out/'readback.tmp'
    with temporary.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(temporary, out/'readback.json')
    temporary.unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Full browser capture folder containing journey.json')
    parser.add_argument('out', type=Path, help='New folder for readback and Khronos reports')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--replay', type=Path, help='Fresh exercise_downloads_smoke capture of this journey')
    mode.add_argument('--first-squat', action='store_true', help='Check only a first squat with all parents built on demand')
    mode.add_argument('--rebuild-from', type=Path, help='Recheck the original journey and every downloaded comparison')
    args = parser.parse_args()
    result = verify(args.source.resolve(), args.out.resolve(), args.replay, first=args.first_squat,
                    rebuild_from=args.rebuild_from)
    print(json.dumps({k: v for k, v in result.items() if k != 'runs'}))
