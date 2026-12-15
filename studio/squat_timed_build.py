"""Build, qualify and cache a duration-specific internal squat review asset."""
import argparse
from contextlib import contextmanager
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import unquote
from uuid import uuid4
from zipfile import BadZipFile, ZIP_STORED, ZipFile

from build import build_original, encode_recording
from squat_contact import CONTROL, CONTROL_SHA, OUT as PARENT, ROOT, sha
from squat_contact_build import BLENDER, dump, run, finish_media, verify_camera_videos
from squat_contact_measure import compare
from squat_encoded_captures import replay_encode
from squat_portable import RECORDING_SCHEMA, load_review
from squat_recorded_body import recorded_body
from squat_review_archive import digest, encoded, package, payload_names, review_payload
from squat_timing import (ARM_PATHS, COUNTERBALANCE, DURATIONS, LOW_ARM, MODEL, PARENT_SHA,
                          build_id, recipe_arm_path, recipe_for, source_digest, write_timed)
from validate_squat import aggregate

WORK = ROOT/'work/squat-builds'
OUTPUT = ROOT/'outputs/squat-builds'
COUNTER_PARENT = ROOT/'outputs/bodyweight-counterbalance'
# Fingerprint the actual generator, directly used gates, consumer and dependency lock.
SOURCES = (
    'studio/squat_timing.py', 'studio/squat_timed_build.py', 'studio/heatsy_gltf.py',
    'studio/squat_contact.py', 'studio/squat_contact_build.py', 'studio/build.py',
    'studio/squat_contact_measure.py', 'studio/squat_contact_native.py', 'studio/squat_arm_clearance.py',
    'studio/squat_recorded_body.py', 'studio/squat_recorded_shape.py', 'studio/squat_recorded_motion.py',
    'studio/squat_capture_holds.py', 'studio/squat_encoded_captures.py',
    'studio/hand_capabilities_validate.py', 'studio/hand_contact_geometry.py', 'studio/hand_grip_motion_native.py',
    'studio/validate_gltf.mjs', 'studio/squat_review_archive.py', 'studio/squat_portable.py',
    'studio/capture.mjs', 'studio/capture_evidence.mjs', 'studio/viewer.js',
    'pipeline/validate_squat.py', 'pipeline/qa_glb.py', 'pipeline/anatomy_qa.py', 'pipeline/sheet_glb.py',
    'studio/squat.json', 'studio/index.html', 'studio/squat_build_controls.js', 'studio/squat_archive.js',
    'studio/squat_pose_review.js', 'studio/open_review.js',
    'package-lock.json', 'reference-library/exercises/squat/air-squat.md',
)
MEDIA = ('squat-technical.mp4', 'squat-technical.png', 'squat-technical.sheet.png',
         'front.mp4', 'side.mp4', 'front-bottom.png', 'side-bottom.png', 'preview.json')


def read(path):
    return json.loads(path.read_bytes())


@contextmanager
def build_lock(key):
    """Release the per-recipe lock even if a build process is interrupted."""
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK/(key + '.lock')).open('a+b') as stream:
        if os.name == 'nt':
            import msvcrt
            stream.seek(0)
            while True:
                try:
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except PermissionError:
                    time.sleep(.5)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def inputs(parent_dir=None):
    try:
        files, identity = review_payload(PARENT if parent_dir is None else parent_dir)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        if parent_dir is not None:
            raise
        raise ValueError(f'Restore the verified contact export or prepare it in a fresh workspace. {error}') from error
    if identity['model_sha256'] != PARENT_SHA or sha(CONTROL) != CONTROL_SHA:
        raise ValueError('Restore the reviewed contact and original MPFB exports.')
    parent = json.loads(files['provenance.json'])
    inherited = {k:parent[k] for k in ('upstream','character','motion','equipment','reference','public_ready')}
    if source_digest(encoded(inherited)) != '510bcdab5205569ac36fcb10e50730008e1ac27433ebeb5e31ff3d2a5d8db571':
        raise ValueError('Parent component, motion or reference provenance differs from the reviewed fixture.')
    for name, expected in {
        'squat-contact.json':ARM_PATHS[LOW_ARM]['motion_digest'],
        'ATTRIBUTION.md':'4f02ed3b6139b91f9f2e93575081fdf68327c6db7cab84dde3ce2ca8d69fb909',
    }.items():
        if source_digest(files[name]) != expected:
            raise ValueError('Parent pose source or attribution changed: ' + name)
    if json.loads(files['squat-contact.json'])['source'] != parent['motion']['source']:
        raise ValueError('Parent normalized poses and provenance identify different sources.')
    for name in ('MPFB-ASSETS-CC0.md','MPFB-LICENSE.md','MPFB-CODE-GPL3.md','THREE-LICENSE.txt','OPENGYM-MIT.txt'):
        source = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        if (source.read_bytes().splitlines() != files['licenses/' + name].splitlines()):
            raise ValueError('Parent license notice differs from the component notice: ' + name)
    revision = {path:sha(ROOT/path) for path in SOURCES}
    revision.update({'parent/' + name:digest(files[name]) for name in files})
    return files, revision


def counterbalance_inputs(folder, contact_files):
    files, identity = review_payload(folder, arm_path=COUNTERBALANCE)
    source = ARM_PATHS[COUNTERBALANCE]
    parent = json.loads(files['provenance.json'])
    motion = json.loads(files[source['motion']])
    contact = json.loads(contact_files['provenance.json'])
    if (identity['model_sha256'] != source['parent'] or parent['parent_sha256'] != PARENT_SHA
            or source_digest(files[source['motion']]) != source['motion_digest']
            or any(parent[key] != contact[key] for key in ('character', 'upstream', 'equipment', 'reference', 'public_ready'))
            or any(parent['motion'][key] != motion[key] for key in ('source','license','technical_preview','limitations'))
            or motion['source']['parent_motion'] != contact['motion']['source']
            or parent['input_sha256']['outputs/bodyweight-contact/squat-contact.json'] != digest(contact_files['squat-contact.json'])
            or source_digest(files['ATTRIBUTION.md']) != '886685921e71f0306e0b6a2560b05d893037a291e742f614aa06e6c12ad099d4'
            or any(files[name] != data for name, data in contact_files.items() if name.startswith('licenses/'))):
        raise ValueError('Counterbalance parent, normalized arm poses or component provenance changed.')
    revision = {path:sha(ROOT/path) for path in (*SOURCES, 'studio/squat_counterbalance.py',
                'studio/squat_counterbalance_build.py', 'studio/squat_counterbalance_measure.py',
                'studio/squat_hinge_crossings.py')}
    revision.update({'parent/' + name:digest(data) for name,data in files.items()})
    return files, revision


def prepare_variant(arm_path, progress):
    prepare_contact(progress)
    if arm_path == LOW_ARM:
        return inputs()
    from squat_counterbalance_build import qualify as qualify_counterbalance

    contact_files, contact_revision = inputs()
    # Stage the complete counterbalance proof, including its crossing screen,
    # before installing it. Keep any existing damaged evidence for inspection.
    with build_lock('counterbalance-install'):
        if COUNTER_PARENT.exists():
            try:
                return counterbalance_inputs(COUNTER_PARENT, contact_files)
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise ValueError('Restore the qualified counterbalance study or run '
                                 f'python studio/squat_counterbalance_build.py. {error}') from error
        progress('Generating and qualifying the missing counterbalance study in Blender and Chromium')
        folder = WORK/uuid4().hex
        folder.mkdir()
        try:
            qualify_counterbalance(folder, folder.with_name(folder.name + '-counterbalance-work'), contact_files)
            verified = counterbalance_inputs(folder, contact_files)
            if inputs()[1] != contact_revision:
                raise ValueError('The low-arm parent changed during counterbalance generation.')
            folder.rename(COUNTER_PARENT)
        except Exception as error:
            raise ValueError(f'Counterbalance generation failed. {error} Build evidence: {folder}') from error
        return verified


def archived_contact(index, camera, progress):
    entry = index['archives'][camera]
    checksum = entry['sha256']
    if not isinstance(checksum, str) or not re.fullmatch('[a-f0-9]{64}', checksum):
        raise ValueError('Invalid archive digest.')
    filename = f'air-squat-{camera}-{checksum[:16]}.zip'
    if entry['file'] != filename:
        raise ValueError('Invalid archive filename.')
    progress(f'Checking the {camera} review ZIP for the missing contact GLB')
    with (PARENT/filename).open('rb') as stream:
        blob = stream.read(32 * 1024 * 1024 + 1)
    if len(blob) > 32 * 1024 * 1024 or digest(blob) != checksum:
        raise ValueError('Contact review ZIP failed its SHA-256 or size check.')
    with ZipFile(BytesIO(blob)) as archive:
        items = archive.infolist()
        names = set(payload_names()) | {camera + '.mp4', 'manifest.json'}
        if (len(items) != len(names) or {item.filename for item in items} != names or
                any(item.compress_type != ZIP_STORED or item.compress_size != item.file_size
                    or item.file_size <= 0 or item.flag_bits & 1 for item in items)):
            raise ValueError('Unexpected contact review ZIP contents.')
        model = archive.read(MODEL)
        manifest = json.loads(archive.read('manifest.json'))
        if (digest(model) != PARENT_SHA or manifest['model'] != MODEL or
                manifest['schema'] != 'fms-squat-review/1' or
                manifest['identity']['fixture'] != 'mpfb-low-arm-contact' or
                manifest['identity']['model_sha256'] != PARENT_SHA or
                manifest['files'][MODEL] != dict(bytes=len(model), sha256=PARENT_SHA) or
                manifest['files']['validation.json']['sha256'] != index['validation_sha256']):
            raise ValueError('The archived model or its validation differs from the pinned contact fixture.')
    return model, filename


def recover_contact(progress):
    """Restore only the pinned GLB after checking its archive and remaining local evidence."""
    target = PARENT/MODEL
    if os.path.lexists(target):
        return
    try:
        index = read(PARENT/'review-archives.json')
        if (index['schema'] != 'fms-squat-archives/1' or index['glb_sha256'] != PARENT_SHA or
                index['validation_sha256'] != sha(PARENT/'validation.json')):
            raise ValueError('Contact archive index disagrees with the parent or its validation.')
        errors = []
        for camera in ('front', 'side'):
            try:
                model, filename = archived_contact(index, camera, progress)
                break
            except (OSError, BadZipFile, ValueError, KeyError, TypeError, RuntimeError) as error:
                errors.append(f'{camera}: {error}')
        else:
            raise ValueError('No verified contact review ZIP (' + ' / '.join(errors) + ').')

        # Run the original parent gates against the surviving loose files before
        # making the recovered model visible. Only the GLB comes from the ZIP.
        with TemporaryDirectory(prefix='.contact-recovery-', dir=PARENT) as scratch:
            staged = Path(scratch)
            (staged/MODEL).write_bytes(model)
            checks = {'preview.json', 'squat-technical.mp4', 'squat-technical.png', 'squat-technical.sheet.png'}
            for name in (set(payload_names()) | checks) - {MODEL}:
                (staged/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(PARENT/name, staged/name)
            inputs(staged)
            try:
                # An atomic create prevents competing builds or a user restore
                # from having their file replaced. The staging link is removed on exit.
                os.link(staged/MODEL, target)
            except FileExistsError:
                if sha(target) != PARENT_SHA:
                    raise ValueError('A different contact GLB appeared during recovery.')
        progress('Recovered the verified contact GLB from ' + filename)
    except (OSError, BadZipFile, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ValueError(f'Restore the verified contact export or prepare it in a fresh workspace. {error}') from error


def verify_original(folder):
    """Admit only the recorded model and renders after independent technical checks."""
    verdict = aggregate(folder)
    if not verdict['technical_pass'] or read(folder/'validation.json') != verdict:
        raise ValueError(f'Original squat failed its technical evidence checks in {folder}.')
    if sha(folder/MODEL) != CONTROL_SHA:
        raise ValueError('Original bodyweight GLB differs from the pinned MPFB control.')
    model_pins = read(ROOT/'studio/review/reviewed-files.json')
    media_pins = read(ROOT/'studio/review/setup-files.json')
    for name in ('front-bottom.png', 'side-bottom.png', 'squat-technical.png', 'squat-technical.mp4',
                 'front.mp4', 'side.mp4'):
        pins = media_pins if name in ('front.mp4', 'side.mp4') else model_pins
        if sha(folder/name) != pins['outputs/bodyweight/' + name]:
            raise ValueError(f'Original recording or still differs from its reviewed bytes: {name}.')


def prepare_original(progress):
    """Called with the shared parent lock. Preserve incomplete existing evidence."""
    original = CONTROL.parent
    if os.path.lexists(original):
        if not CONTROL.is_file() or sha(CONTROL) != CONTROL_SHA:
            raise ValueError(f'Original bodyweight GLB is missing or changed. Restore the original proof in {original}.')
        return
    if not BLENDER.is_file():
        raise ValueError('The original proof needs the installed Blender and MPFB toolchain. Run python studio/setup.py.')
    stage = WORK/uuid4().hex
    progress('Building the original bodyweight proof from local source')
    try:
        build_original(stage, stage.with_name(stage.name + '-original-work'), progress)
        verify_original(stage)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise ValueError(f'Original squat build failed. {error} Build evidence: {stage}') from error
    original.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(original):
        verify_original(original)
    else:
        stage.rename(original)
    progress('Verified the original MPFB model, camera recordings and stills')


def prepare_contact(progress):
    """Materialize the pinned parent once, across independent duration builds."""
    if os.path.lexists(PARENT/MODEL) and CONTROL.is_file():
        return
    with build_lock('contact-parent'):
        prepare_original(progress)
        if os.path.lexists(PARENT):
            recover_contact(progress)
            return
        from squat_contact_build import build_staged

        progress('Generating the missing contact study from the original MPFB control')
        stage = WORK/uuid4().hex
        try:
            build_staged(stage, progress)
            # Qualify the same normalized poses, provenance and emitted bytes that
            # an existing parent must supply, before the bundle becomes visible.
            inputs(stage)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
            detail = f'Build evidence: {stage}' if stage.is_dir() else ''
            raise ValueError(f'Contact generation failed. {error} '
                             f'Check the prepared model and source evidence for python studio/squat_contact_build.py. '
                             f'{detail}'.rstrip()) from error
        if os.path.lexists(PARENT):
            # A separately restored directory takes precedence. The caller
            # checks its contents and will refuse partial or mismatched files.
            return
        stage.rename(PARENT)
        progress('Generated and verified the contact study')


def deliverables(out, files):
    index = read(out/'review-archives.json')
    if (index['glb_sha256'] != digest(files[MODEL]) or
            index['validation_sha256'] != digest(files['validation.json'])):
        raise ValueError('Review index refers to different build evidence.')
    hashes = {name:sha(out/name) for name in sorted(set(files) | set(MEDIA) | {'review-archives.json'})}
    key = build_id(json.loads(files['recipe.json']))
    for camera in ('front','side'):
        entry = index['archives'][camera]
        preview = camera + '.mp4'
        if entry['preview_sha256'] != hashes[preview]:
            raise ValueError('Recording differs from the review index: ' + camera)
        checksum = entry['sha256']
        if not isinstance(checksum, str) or len(checksum) != 64 or any(c not in '0123456789abcdef' for c in checksum):
            raise ValueError('Invalid review ZIP digest.')
        filename = f"air-squat-{camera}-{checksum[:16]}.zip"
        if entry['file'] != filename:
            raise ValueError('Camera archive filename differs: ' + camera)
        manifest, members, hashes[filename] = load_review(out/filename, checksum)
        if (manifest['identity']['build_id'] != key or manifest['presentation']['preview'] != preview
                or manifest['files'][preview]['sha256'] != hashes[preview]
                or any(members[name] != data for name, data in files.items())):
            raise ValueError('Camera ZIP differs from the selected build or its loose evidence: ' + camera)
    return hashes


def qualified_files(out, recipe, revision):
    files, identity = review_payload(out, timed=True)
    motion = ARM_PATHS[recipe_arm_path(recipe)]['motion']
    expected = {**revision, 'recipe.json': digest(files['recipe.json']), motion: digest(files[motion])}
    if (json.loads(files['recipe.json']) != recipe or identity['build_id'] != build_id(recipe)
            or json.loads(files['provenance.json'])['input_sha256'] != expected):
        raise ValueError('The timed delivery belongs to a different recipe or source revision.')
    return files


def current(out, recipe, revision):
    try:
        receipt = read(out/'receipt.json')
        if receipt['inputs_sha256'] != revision:
            return False
        return receipt['files_sha256'] == deliverables(out, qualified_files(out, recipe, revision))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return False


def confirm_inputs(arm_path, revision):
    files, live_revision = inputs()
    if arm_path == COUNTERBALANCE:
        _, live_revision = counterbalance_inputs(COUNTER_PARENT, files)
    if live_revision != revision:
        raise RuntimeError('Build inputs changed during validation. Request the build again.')


def render_missing_camera(staged, view, seconds, expected_hash, stage):
    # Use the same viewer, clock and encoder as the qualified build. Only a
    # byte-for-byte match can stand in for the original camera recording.
    capture = WORK/uuid4().hex
    capture.mkdir()
    try:
        shutil.copyfile(staged/MODEL, capture/MODEL)
        stage('render', f'Rendering the missing {view} camera from the verified {seconds}-second GLB')
        run(['node', 'studio/capture.mjs', '--timed', capture.name, view], capture/'capture.log')
        stage('encode', f'Checking the {view} recording against its original SHA-256')
        target = capture/(view + '.mp4')
        encode_recording(capture/('frames-' + view), target, 30, seconds * 30)
        actual = sha(target)
        if actual != expected_hash:
            raise ValueError(f'Expected SHA-256 {expected_hash}, rendered {actual}.')
        target.replace(staged/target.name)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise RuntimeError(f'Could not reproduce the original {view} camera. {error} '
                           f'Restore its indexed ZIP or recording, or use --rebuild for a new review revision. '
                           f'Capture evidence: {capture}') from error
    shutil.rmtree(capture)


def restore_cameras(out, recipe, revision, stage=lambda code, message: None, *, before_install=None):
    """Recover the timed model and indexed cameras at the exact existing revision."""
    try:
        receipt = read(out/'receipt.json')
        if receipt['inputs_sha256'] != revision or read(out/'recipe.json') != recipe:
            return []
        hashes = receipt['files_sha256']
        if sha(out/'review-archives.json') != hashes['review-archives.json']:
            return []
        entries = read(out/'review-archives.json')['archives']
        archives = {}
        damaged = []
        for view in ('front', 'side'):
            checksum = entries[view]['sha256']
            if not re.fullmatch('[0-9a-f]{64}', checksum):
                return []
            archive = f'air-squat-{view}-{checksum[:16]}.zip'
            if entries[view]['file'] != archive or hashes[archive] != checksum:
                return []
            archives[view] = archive
            for name in (view + '.mp4', archive):
                if not (out/name).is_file() or sha(out/name) != hashes[name]:
                    damaged.append(name)
        if not (out/MODEL).is_file() or sha(out/MODEL) != hashes[MODEL]:
            damaged.append(MODEL)
        if not damaged:
            return []

        rerender = [view for view, archive in archives.items() if view + '.mp4' in damaged and archive in damaged]
        witness = None
        if rerender or MODEL in damaged:
            # An intact indexed ZIP supplies a second copy of the model and
            # shared evidence. A camera missing both copies uses its sibling.
            camera = next((view for view, archive in archives.items() if archive not in damaged), None)
            if camera is None:
                return []
            source = archives[camera]
            _, witness, _ = load_review(out/source, hashes[source])
            if camera + '.mp4' not in witness:
                return []
        with TemporaryDirectory(prefix='camera-recovery-', dir=WORK) as scratch:
            staged = Path(scratch)
            shared = set(payload_names(timed=True, arm_path=recipe_arm_path(recipe))) | set(MEDIA)
            for name in sorted((shared - {'front.mp4', 'side.mp4'}) | {'receipt.json'}):
                (staged/name).parent.mkdir(exist_ok=True)
                if name == MODEL and MODEL in damaged:
                    (staged/name).write_bytes(witness[name])
                else:
                    shutil.copyfile(out/name, staged/name)
            if witness is not None:
                files = qualified_files(staged, recipe, revision)
                if (any(witness[name] != data for name, data in files.items())
                        or any(sha(staged/name) != hashes[name] for name in shared - {'front.mp4', 'side.mp4'})):
                    return []
            for view, archive in archives.items():
                preview = view + '.mp4'
                if view in rerender:
                    recorded = json.loads(files['media.json'])['camera_previews'][view]
                    if (recorded['status'] != 'PASS' or recorded['sha256'] != hashes[preview]
                            or entries[view]['preview_sha256'] != hashes[preview]):
                        return []
                    render_missing_camera(staged, view, recipe['duration_s'], hashes[preview], stage)
                elif preview in damaged:
                    _, members, _ = load_review(out/archive, hashes[archive])
                    (staged/preview).write_bytes(members[preview])
                else:
                    shutil.copyfile(out/preview, staged/preview)
            # Repackage from verified loose evidence. Both ZIPs, the index,
            # both recordings and every shared delivery file must match the receipt.
            package(staged, timed=True)
            if not current(staged, recipe, revision):
                return []
            if before_install:
                before_install()
            if (out/'receipt.json').read_bytes() != (staged/'receipt.json').read_bytes():
                raise RuntimeError('The delivery receipt changed during recovery. Request the build again.')
            for name in damaged:
                try:
                    (staged/name).replace(out/name)
                except OSError as error:
                    raise RuntimeError(f'Could not restore {name}. Close any application holding it open '
                                       'and request the build again.') from error
        return damaged
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return []


def build(seconds, progress=print, *, arm_path=LOW_ARM, force=False, on_stage=None, exercise_run=None):
    recipe = recipe_for(seconds, arm_path)
    key = build_id(recipe)
    def stage(code, message):
        progress(message)
        if on_stage:
            on_stage(code, message)
    if exercise_run is not None and not re.fullmatch('[a-f0-9]{32}', exercise_run):
        raise ValueError('Invalid exercise run')
    with build_lock(key):
        stage('parent', 'Checking the selected arm path and local cache')
        parent_files, revision = prepare_variant(arm_path, lambda msg: stage('parent', msg))
        if exercise_run is not None:
            # Keep the historical recipe delivery and its receipts immutable.
            folder = OUTPUT/'runs'/exercise_run
            folder.mkdir(parents=True)
            result = qualify(folder, folder/key, recipe, parent_files, revision, stage)
            return dict(result, run=exercise_run, receipt_sha256=sha(folder/key/'receipt.json'))
        out = OUTPUT/key
        cached = dict(id=key, arm_path=arm_path, duration_s=seconds, cached=True)
        if not force and current(out, recipe, revision):
            return {**cached, 'glb_sha256': sha(out/MODEL)}
        if not force:
            restored = restore_cameras(out, recipe, revision, stage,
                                       before_install=lambda: confirm_inputs(arm_path, revision))
            if restored and current(out, recipe, revision):
                stage('package', 'Restored verified files: ' + ', '.join(restored))
                return {**cached, 'glb_sha256': sha(out/MODEL), 'restored': restored}

        folder = WORK/uuid4().hex
        folder.mkdir()
        try:
            return qualify(folder, out, recipe, parent_files, revision, stage)
        except Exception as error:
            raise RuntimeError(f'{error} · Build evidence: {folder.relative_to(ROOT).as_posix()}') from error


def copy_delivery_evidence(folder, candidate, arm_path):
    """Retain the tool originals in work and identify their inputs by delivery name."""
    gltf_name = MODEL + '.gltf.json'
    gltf = read(folder/gltf_name)
    media = read(folder/'media.json')
    recording = 'squat-technical.mp4'
    if Path(gltf['uri']) != folder/MODEL and Path(unquote(gltf['uri'])) != folder/MODEL:
        raise ValueError('glTF validator URI differs from the staged model.')
    if Path(media['format']['format']['filename']) != folder/recording:
        raise ValueError('FFprobe filename differs from the staged recording.')
    gltf['uri'] = MODEL
    media['format']['format']['filename'] = recording
    dump(candidate/gltf_name, gltf)
    dump(candidate/'media.json', media)
    for name in payload_names(timed=True, arm_path=arm_path) + list(MEDIA):
        if name in (gltf_name, 'media.json'):
            continue
        (candidate/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(folder/name, candidate/name)


class RecordedPoseMismatch(ValueError):
    def __init__(self, failures):
        self.views = tuple(failures)
        details = ', '.join(f'{view} {reason}' for view, reason in failures.items())
        super().__init__('The camera recording differs from its timed model at ' + details + '.')


def capture_timed(folder, mode, log, *args):
    flags = ['--exercise-run'] if folder.parent == OUTPUT/'runs' else []
    run(['node', 'studio/capture.mjs', mode, folder.name, *args, *flags], folder/log)


def verify_visible_recordings(folder, encode_replays=None):
    path = folder/'media.json'
    media = read(path)
    def render_held(view, frames):
        capture_timed(folder, '--timed-hold-check', f'hold-check-{view}.log', view, ','.join(map(str, frames)))

    proof = recorded_body(folder, render_held, encode_replays)
    failures = {}
    for view, camera in proof['cameras'].items():
        expected = media['mp4_sha256'] if view == 'three' else media['camera_previews'][view]['sha256']
        if camera['video_sha256'] != expected or camera['frames'] != media['frames']:
            raise ValueError('Recorded-body check evaluated a different video: ' + view)
        if camera['encode_replay']['mp4_sha256'] != expected:
            failures[view] = 'encoded MP4 (bytes differ from a replay of the numbered source captures)'
        elif camera['failed_frames']:
            frames = camera['failed_frames']
            failures[view] = f'frame {frames[0]} ({len(frames)} affected)'
        elif camera['capture_holds']['failed_frames']:
            frames = camera['capture_holds']['failed_frames']
            failures[view] = f'frame {frames[0]} ({len(frames)} stale captures differ from an exact-time canvas replay)'
        elif camera['phase_alignment']['status'] != 'PASS':
            failures[view] = 'sequence (authored time did not fit better than a one-frame shift)'
        elif camera['local_motion']['status'] != 'PASS':
            row = camera['local_motion']['first_failure']
            failures[view] = (f"frames {row['from_frame']} to {row['to_frame']} (missing local motion)"
                              if row else 'sequence (no measurable local motion)')
    media['recorded_body'] = proof
    if failures:
        media['status'] = 'FAIL'
    dump(path, media)
    if failures:
        raise RecordedPoseMismatch(failures)


CAMERA_FILES = {'front':'front.mp4', 'side':'side.mp4', 'three':'squat-technical.mp4'}


def checked_encodes(folder, views, stage, failure_dir):
    """Repair a bad encode before comparing decoded frames with the posed model."""
    count = read(folder/'preview.json')['frame_count']
    replays = {view:replay_encode(folder/('frames-' + view), 30, count) for view in CAMERA_FILES}
    for attempt in (1, 2):
        media_error = None
        try:
            finish_media(out=folder, frames_root=folder, views=views)
            verify_camera_videos(out=folder, frames_root=folder)
        except (subprocess.CalledProcessError, OSError, ValueError, KeyError, IndexError) as error:
            # A partial MP4 can fail the thumbnail, probe or PSNR step before
            # media.json exists. Recover only a demonstrably different file.
            media_error = error
        actual = {v:sha(folder/name) if (folder/name).is_file() else None for v, name in CAMERA_FILES.items()}
        damaged = tuple(v for v in CAMERA_FILES if actual[v] != replays[v]['mp4_sha256'])
        if not damaged:
            if media_error is not None:
                raise media_error
            return replays

        failure_dir.mkdir(exist_ok=True)
        dump(failure_dir/f'attempt-{attempt}.json', dict(
            actual_sha256=actual, expected=replays, damaged=damaged, media_error=str(media_error) if media_error else None))
        names = ', '.join(CAMERA_FILES[v] for v in damaged)
        if attempt == 2:
            raise ValueError(f'The camera encode retry failed for {names}. Inspect the retained captures and recordings before rebuilding.') from media_error
        for view in damaged:
            video = folder/CAMERA_FILES[view]
            if video.is_file():
                video.rename(failure_dir/video.name)
        if (folder/'media.json').is_file():
            (folder/'media.json').rename(failure_dir/'media.json')
        views = damaged
        stage('encode', f'Rebuilding {names} from retained captures and verifying all camera frames')


def finish_timed_recordings(folder, model_sha, stage):
    """Check the encoded files, then recapture only cameras with a failed pose check."""
    stage('encode', 'Encoding recordings and comparing their decoded pixels')
    replays = checked_encodes(folder, tuple(CAMERA_FILES), stage, folder/'initial-encode-failure')
    try:
        verify_visible_recordings(folder, replays)
        return
    except RecordedPoseMismatch as error:
        retry_views = error.views

    preview = read(folder/'preview.json')
    if sha(folder/MODEL) != model_sha or preview['glb_sha256'] != model_sha:
        raise ValueError('The model changed after the initial capture.')
    initial = folder/'initial-camera-failure'
    initial.mkdir()
    (folder/'media.json').rename(initial/'media.json')
    cameras = read(initial/'media.json')['recorded_body']['cameras']
    for view in cameras:
        for name in (f'hold-check-{view}', f'hold-check-{view}.log'):
            if (folder/name).exists():
                (folder/name).rename(initial/name)
    for view in retry_views:
        names = [CAMERA_FILES[view], 'frames-' + view, view + '-bottom.png']
        if view == 'three':
            names.append('squat-technical.png')
        for name in names:
            (folder/name).rename(initial/name)
        stage('render', f'Retrying the {view} camera after its recording differed from the model')
        capture_timed(folder, '--timed', f'capture-retry-{view}.log', view)
        # The timed recipes place the bottom exactly halfway through the recording.
        bottom = folder/('frames-' + view)/f"{preview['frame_count'] // 2:04d}.png"
        shutil.copyfile(bottom, folder/(view + '-bottom.png'))
        if view == 'three':
            shutil.copyfile(bottom, folder/'squat-technical.png')

    stage('encode', 'Encoding recaptured views (' + ', '.join(retry_views) + ') and checking all camera frames')
    replays = checked_encodes(folder, retry_views, stage, folder/'recapture-encode-failure')
    try:
        verify_visible_recordings(folder, replays)
    except RecordedPoseMismatch as error:
        raise ValueError(f'{error} The camera retry failed. Inspect the retained recordings before rebuilding.') from error
    final = read(folder/'media.json')['recorded_body']['cameras']
    if sha(folder/MODEL) != model_sha or any(final[view]['video_sha256'] != camera['video_sha256']
                                             for view, camera in cameras.items() if view not in retry_views):
        raise ValueError('The timed model or a retained recording changed during camera recovery.')


def qualify(folder, out, recipe, parent_files, revision, stage):
    key, seconds = out.name, recipe['duration_s']
    arm_path = recipe_arm_path(recipe)
    source = ARM_PATHS[arm_path]
    motion = source['motion']
    model = folder/MODEL
    stage('timing', 'Writing and checking the GLB animation timestamps')
    dump(folder/'recipe.json', recipe)
    parent_dir = PARENT if arm_path == LOW_ARM else COUNTER_PARENT
    timeline = write_timed(parent_dir/MODEL, recipe, model)
    dump(folder/'timeline.json', timeline)
    model_sha = timeline['glb_sha256']
    dump(folder/'build.json', dict(schema='fms-squat-build/2', build_id=key, variation='air-squat',
                                   arm_path=arm_path, parent_glb_sha256=source['parent'],
                                   glb_sha256=model_sha, duration_s=seconds, public_ready=False,
                                   recording_evidence=RECORDING_SCHEMA))

    stage('geometry', 'Validating glTF, sole contact and distal-arm clearance')
    run(['node','studio/validate_gltf.mjs',str(model)], folder/'gltf.log')
    run([sys.executable,'pipeline/sheet_glb.py',str(model)], folder/'sheet.log')
    sole = compare(model)
    dump(folder/'sole-motion.json', sole)
    if sole['status'] != 'PASS':
        raise ValueError(f"Sole or knee checks failed: {sole['checks']}")
    run([sys.executable,'studio/squat_arm_clearance.py',str(model),str(folder/'arm-clearance.json')],
        folder/'clearance.log')

    stage('native', 'Comparing joint heads and the skinned surface in native Blender')
    run([str(BLENDER),'-b','--factory-startup','--python-exit-code','1','-P','studio/squat_contact_native.py',
         '--',str(model),str(folder/'blender-parity.json')], folder/'native.log',
        env=dict(os.environ, BLENDER_USER_RESOURCES=str(folder/'blender-user')))
    stage('render', 'Rendering front, side and three-quarter playback in Chromium')
    capture_timed(folder, '--timed', 'capture.log')
    finish_timed_recordings(folder, model_sha, stage)

    for name in parent_files:
        if name == motion or name == 'ATTRIBUTION.md' or name.startswith('licenses/'):
            path = folder/name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(parent_files[name])
    with (folder/'ATTRIBUTION.md').open('a', encoding='utf-8') as notice:
        notice.write(f'\nThis timed derivative reuses the {arm_path} Blender pose samples. '
                     'The versioned timing recipe sets the first and last standing keys. '
                     f'The packaged {motion} is the normalized parent pose source.\n')
    parent = json.loads(parent_files['provenance.json'])
    provenance = {k:parent[k] for k in ('upstream','character','equipment','motion','reference','public_ready')}
    provenance.update(glb_sha256=model_sha, build_id=key, arm_path=arm_path, parent_glb_sha256=source['parent'],
                      parent_tools=parent['tools'], inputs_description='Normalized parent poses plus a post-export timing recipe.',
                      input_sha256={**revision, 'recipe.json':sha(folder/'recipe.json'),
                                    motion:sha(folder/motion)},
                      tools=dict(python=sys.version, blender=read(folder/'blender-parity.json')['blender'],
                                 browser=read(folder/'preview.json')['browser'],
                                 three=read(ROOT/'node_modules/three/package.json')['version'],
                                 ffmpeg=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]))
    dump(folder/'provenance.json', provenance)
    stage('package', 'Checking motion, browser parity and packaging both camera views')
    run([sys.executable,'pipeline/validate_squat.py',str(folder)], folder/'qa.log')
    verdict = aggregate(folder)
    verdict.update(fixture=f'mpfb-{arm_path}-timed', build_id=key, duration_s=seconds,
                   timeline_sha256=sha(folder/'timeline.json'),
                   geometry_sha256={n:sha(folder/n) for n in ('sole-motion.json','arm-clearance.json','blender-parity.json')})
    dump(folder/'validation.json', verdict)
    # Keep the original tool reports, capture frames and command logs in work.
    # The receipt and both ZIPs bind the exact loose files delivered to the viewer.
    candidate = folder/'delivery'
    candidate.mkdir()
    copy_delivery_evidence(folder, candidate, arm_path)
    package(candidate, timed=True)
    files, _ = review_payload(candidate, timed=True)
    hashes = deliverables(candidate, files)
    dump(candidate/'receipt.json', dict(inputs_sha256=revision, files_sha256=hashes))
    if not current(candidate, recipe, revision):
        raise ValueError('Final on-disk receipt check failed.')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    isolated = folder.parent == OUTPUT/'runs' and re.fullmatch('[a-f0-9]{32}', folder.name)
    destination = folder if isolated else OUTPUT
    if (not destination.resolve().is_relative_to(OUTPUT.resolve()) or
            out.resolve().parent != destination.resolve() or out.name != build_id(recipe)):
        raise ValueError('Invalid output directory')
    confirm_inputs(arm_path, revision)
    if isolated or not out.exists():
        candidate.rename(out)
    else:
        # A reader can retain a previous ZIP URL. Keep revisioned ZIPs in
        # place, replace each complete file, then switch the index and receipt.
        # During replacement, readers reject mismatched evidence by hash.
        for name in [n for n in hashes if n != 'review-archives.json'] + ['review-archives.json','receipt.json']:
            (out/name).parent.mkdir(exist_ok=True)
            if not (out/name).is_file() or sha(out/name) != sha(candidate/name):
                (candidate/name).replace(out/name)
    return dict(id=key, arm_path=arm_path, duration_s=seconds, cached=False, glb_sha256=model_sha)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, required=True, choices=DURATIONS)
    parser.add_argument('--arm-path', choices=ARM_PATHS, default=LOW_ARM)
    parser.add_argument('--rebuild', action='store_true', help='Repeat the checks and retain earlier revisioned ZIPs.')
    parser.add_argument('--events', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--exercise-run', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.events:
        def emit(event):
            print('STUDIO ' + json.dumps(event), flush=True)
        try:
            result = build(args.seconds, arm_path=args.arm_path, progress=lambda msg: None, force=args.rebuild,
                           exercise_run=args.exercise_run,
                           on_stage=lambda code, msg: emit(dict(stage_code=code, stage=msg)))
            emit({'result':result})
        except Exception as error:
            emit({'error':str(error)})
            raise
    else:
        print(json.dumps(build(args.seconds, arm_path=args.arm_path, force=args.rebuild,
                               exercise_run=args.exercise_run), indent=2))
