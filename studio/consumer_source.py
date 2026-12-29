"""Project a verified Studio review into a small, portable film source record."""

from fractions import Fraction
import hashlib
import math
import re
import struct
import subprocess

from animation_recipe import ROOT
from consumer_decode import decoded_timeline
from exercise_variations import SQUAT, capability, check_local_sources, delivery, request_for, validate_request
from squat_portable import (CONTROL_SHA, MAX_BYTES, MODEL, NOTICES, RECORDING_SCHEMA, REPORTS, digest, encoded, fields,
                            json_record, require, verify_archive)
from squat_timing import ARM_PATHS, build_id, recipe_for


MAX_POSTER = 2 * 1024 * 1024
PLANTED = 'planted-heels-and-forefeet'
PATCHES = ('L_heel', 'L_forefoot', 'R_heel', 'R_forefoot')


def read_limited(path, maximum):
    with path.open('rb') as stream:
        data = stream.read(maximum + 1)
    require(0 < len(data) <= maximum, 'Empty or oversized input')
    return data


def check_capture_png(image):
    """Check frame boundaries separately from the hash of the concatenated PNG stream."""
    require(image.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 512, 512)),
            'Expected a 512 px square PNG capture')
    # The Studio screenshot encoder writes one IHDR, IDAT chunks, then IEND.
    # Reject concatenation and trailing data even if the stream hash matches.
    offset = 33
    while image[offset + 4:offset + 8] == b'IDAT':
        length, = struct.unpack_from('>I', image, offset)
        offset += length + 12
    require(offset > 33 and image[offset:] == b'\0\0\0\0IEND\xaeB\x60\x82',
            'Expected exactly one complete Studio capture')


def check_video(video, fps, frames, width, height, *, recipe_fps=None):
    """Probe the selected camera bytes. The main build's stream report is for a different MP4."""
    require(type(fps) is int and (fps in (25, 30) if recipe_fps is None else 1 <= fps == recipe_fps <= 240),
            'Unsupported film clock')
    probe = subprocess.run([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_name,codec_type,pix_fmt,width,height,r_frame_rate,avg_frame_rate,time_base,'
        'duration_ts,nb_frames:frame=pts,duration', '-of', 'json', '-i', 'pipe:0',
    ], input=video, capture_output=True, timeout=30, check=True)
    require(not probe.stderr, 'Error decoding the camera recording')
    report = json_record(probe.stdout)
    stream, = report['streams']
    fields(stream, codec_name='h264', codec_type='video', pix_fmt='yuv420p', width=width, height=height,
           r_frame_rate=f'{fps}/1', avg_frame_rate=f'{fps}/1', nb_frames=str(frames))
    require(re.fullmatch(r'[1-9][0-9]*/[1-9][0-9]*', stream['time_base']), 'Invalid video time base')
    unit = Fraction(stream['time_base'])
    require(type(stream['duration_ts']) is int and stream['duration_ts'] * unit == Fraction(frames, fps)
            and len(report['frames']) == frames, 'Video duration or frame count differs')
    for index, frame in enumerate(report['frames']):
        require(type(frame['pts']) is type(frame['duration']) is int
                and frame['pts'] * unit == Fraction(index, fps) and frame['duration'] * unit == Fraction(1, fps),
                f'Incorrect video presentation time at frame {index}')
    return dict(frames=frames, fps=fps, time_base=stream['time_base'], duration_ts=stream['duration_ts'],
                first_pts=report['frames'][0]['pts'], final_pts=report['frames'][-1]['pts'],
                ticks_per_frame=report['frames'][0]['duration'], frame_table_sha256=digest(encoded(report['frames'])))


def decode_rgb(data, container, index):
    """Only decode bytes already bound to a registered film or verified local build."""
    result = subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-f', container, '-i', 'pipe:0',
        '-map', '0:v:0', '-vf', f'select=eq(n\\,{index})', '-frames:v', '1',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1',
    ], input=data, capture_output=True, timeout=30, check=True)
    require(not result.stderr, 'Could not decode the selected film frame')
    return result.stdout


def measure_film(view, video, poster, *, audit=False, recipe_fps=None):
    """Check the entire decoded clock, then compare the actual poster frame in RGB."""
    frames, fps, width, height = (view[k] for k in ('frames', 'fps', 'width', 'height'))
    index = view['poster_frame']
    require(type(index) is int and 0 <= index < frames and frames == fps * view['duration_s'],
            'Invalid film length or poster frame')
    report = check_video(video, fps, frames, width, height, recipe_fps=recipe_fps)
    actual = decode_rgb(video, 'mov', index)
    still = decode_rgb(poster, 'png_pipe', 0)
    require(len(actual) == len(still) == width * height * 3, 'Incomplete decoded frame or poster')
    error = sum((a - b) ** 2 for a, b in zip(actual, still))
    psnr = 10 * math.log10(255 ** 2 * len(actual) / error) if error else None
    require(psnr is None or psnr > 35, 'Poster differs from the selected camera frame')
    return dict(**report, decoded=decoded_timeline(video, view, report, audit=audit),
                poster_frame=index, poster_pts=index * report['ticks_per_frame'],
                poster_identical=error == 0, poster_rgb_psnr_db=psnr,
                decoded_frame_rgb_sha256=digest(actual), poster_rgb_sha256=digest(still))


def check_planted(sole, seconds, model_sha256):
    """Recheck the measurements from squat_contact_measure.compare, including the half-frames."""
    fields(sole, status='PASS', identical_topology=True, control_sha256=CONTROL_SHA, glb_sha256=model_sha256)
    after = sole['after']
    fields(after, samples=seconds * 60 + 1, vertices=70325, duration_s=float(seconds))
    checks = set(PATCHES) | {'floor', 'mesh_closure', 'eased_knee_L', 'eased_knee_R'}
    require(sole['checks'].keys() == checks and all(v is True for v in sole['checks'].values())
            and after['patches'].keys() == set(PATCHES), 'Missing planted-foot contact or topology proof')

    def number(row, key):
        value = row[key]
        require(type(value) in (int, float) and math.isfinite(value), 'Invalid measurement for ' + key)
        return value

    require(number(after, 'min_skin_height_mm') >= -1 and 0 <= number(after, 'max_skin_loop_error_mm') <= .1,
            'Floor or loop measurement failed')
    for name, patch in after['patches'].items():
        require(type(patch['witnesses']) is int and type(patch['vertices']) is int
                and 0 < patch['witnesses'] <= patch['vertices']
                and -1 <= number(patch, 'min_gap_mm') <= number(patch, 'max_gap_mm') <= 1
                and 0 <= number(patch, 'max_travel_mm') <= 1, 'Failed planted-foot patch ' + name)
    for side in ('L', 'R'):
        knee = after['knee_speeds'][side]
        baseline = sole['before']['knee_speeds'][side]
        require(0 <= number(knee, 'standing_reversal_m_s') < .05
                and 0 <= number(knee, 'peak_m_s') <= 1.3 * number(baseline, 'peak_m_s'),
                'Failed standing knee measurement ' + side)


def check_strict_motion(report, frames, model_sha256):
    """Recheck the 30 Hz joint limits from pipeline.validate_squat.strict_motion before registration."""
    fields(report, status='PASS', glb_sha256=model_sha256, samples=frames + 1)
    limits = {'planted_drift_foot.L': .020, 'planted_drift_foot.R': .020,
              'root_closure_m': .005, 'max_joint_loop_degrees': 2}
    checks = report.get('checks')
    require(isinstance(checks, list) and len(checks) == len(limits)
            and all(isinstance(row, dict) and isinstance(row.get('check'), str) for row in checks)
            and {row['check'] for row in checks} == limits.keys(), 'Incomplete strict motion checks')
    for row in checks:
        name = row['check']
        limit, value = limits[name], row.get('value')
        fields(row, status='PASS', limit=limit)
        require(type(value) in (int, float) and 0 <= value <= limit,
                'Failed strict motion measurement ' + name)


def squat_source(archive, archive_sha256, poster):
    """Consume the original camera ZIP without extraction or a new render."""
    check_local_sources(SQUAT)
    manifest, files, checksum = verify_archive(archive, archive_sha256)
    fields(manifest, schema='fms-squat-review/2')
    reports = {name: json_record(files[name]) for name in REPORTS}
    fields(reports['build.json'], recording_evidence=RECORDING_SCHEMA)
    identity = manifest['identity']
    request = request_for(SQUAT, dict(arm_path=identity['arm_path'], duration_s=identity['duration_s']))
    row = capability(SQUAT)
    fields(row, action='generate', status='Technical preview', equipment={}, movement_approved=False,
           appearance_approved=False, public_ready=False)
    camera = manifest['presentation']['camera']
    media = reports['media.json']
    movie = files[manifest['presentation']['preview']]
    frames, fps = media['frames'], row['fps']
    fields(media['recorded_body']['cameras'][camera]['encode_replay'], frames=frames, mp4_sha256=digest(movie))
    sole = reports['sole-motion.json']
    model_sha256 = digest(files[MODEL])
    check_planted(sole, identity['duration_s'], model_sha256)
    check_strict_motion(reports['strict-motion.json'], frames, model_sha256)
    check_capture_png(poster)
    assets = {'preview.mp4': movie, 'poster.png': poster, 'model.glb': files[MODEL],
              **{name: files[name] for name in NOTICES}}
    provenance = reports['provenance.json']
    inputs = provenance['input_sha256']
    motion = json_record(files[manifest['motion']])
    gltf = reports[MODEL + '.gltf.json']
    source = dict(
        schema='fms-consumer-source/1', request=request, rig=row['rig'],
        source_revision_sha256=row['source_revision_sha256'], asset_id=manifest['asset_id'],
        review_schema=manifest['schema'], review_sha256=checksum, build_id=identity['build_id'],
        recipe_sha256=digest(files['recipe.json']), parent_glb_sha256=identity['parent_glb_sha256'],
        motion=dict(format=motion['format'], skeleton=motion['skeleton'], fps=motion['fps'],
                    sha256=identity['motion_sha256'], **provenance['motion']),
        renderer=dict(viewer_sha256=inputs['studio/viewer.js'], capture_sha256=inputs['studio/capture.mjs'],
                      builder_sha256=inputs['studio/squat_timed_build.py']),
        tools=dict(parent=provenance['parent_tools'], recording=provenance['tools'],
                   gltf_validator=gltf['validatorVersion']),
        rights=dict(upstream=provenance['upstream'], character=provenance['character'],
                    reference=provenance['reference'], motion_license=motion['license'],
                    notices_sha256={name: digest(files[name]) for name in NOTICES}),
        approval=manifest['approval'], blocker=row['blocker'],
        evidence=dict(sha256={name: digest(files[name]) for name in REPORTS},
                      contact='PASS', contact_profile=PLANTED,
                      samples=sole['after']['samples'], recording=media['recorded_body']['schema'],
                      gltf_errors=gltf['issues']['numErrors'], gltf_warnings=gltf['issues']['numWarnings']),
        presentation=dict(camera=camera, width=512, height=512, codec='h264', fps=fps, frames=frames,
                          duration_s=identity['duration_s'], loop_policy='play_once', poster_frame=frames // 2),
        files_sha256={name: digest(data) for name, data in assets.items()})
    return source, assets


# Check the registered review digest before opening an input ZIP. Its value
# pins the full projection, including the external still, gates and rights.
STUDIES = {
    SQUAT: {
        # Counterbalance, front and side respectively for 4 s and 3 s.
        'e034f8692817dac1744bce99db120f47a94844180491118d39e2690098cd731f':
            'bd978224557898c0da54d956bbc0a4f02d791fe4087ae64182ee86ebf8fa012d',
        '7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1':
            '3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb',
        '8f978305359421145367d3e74ad278c16c4ac053159ca32badf2885dfb926a6d':
            '6368de79b5a359ef8f9acdeca598184df9246d4cbdc9a05bda45ac9e8e5032ff',
        '8a2b60b29a9169d9ddb111df2b63d0eb7d16b51d67e2a13834fa5de4a6b9451c':
            'f59e5148fca4a5e4151df15fad9e3131c75979b85f1f557a02aced07b4a9a726',
        # Low Arm, side 4 s only. See ASTRA63-FNS-CONSUMER-READY.md.
        'a441966fa0758fbd960196c1b000ece1d64585bfc1f195f99f2f0abf7cab2346':
            '60bb233ab13d86f2a7e0f0ec23215db9fd6f375f2ef839fce3cab6a5cc4d890d',
    },
}


ADAPTERS = {SQUAT: squat_source}


def validate_source(source, variation):
    require(callable(ADAPTERS.get(variation)), 'No verified consumer source for this variation')
    expected = STUDIES.get(variation, {}).get(source['review_sha256'])
    require(digest(encoded(source)) == expected, 'Unregistered source, poster or evidence')
    return check_source_fields(source, variation)


def check_source_fields(source, variation):
    """Check the current capability and veto flags even when auditing an unregistered run."""
    current = capability(variation)
    fields(source, request=validate_request(source['request']), blocker=current['blocker'],
           source_revision_sha256=current['source_revision_sha256'], rig=current['rig'])
    fields(source['request'], variation_id=variation)
    # The projection is also the input to the portable review record. A new
    # adapter must not add its own decisions alongside the human vetoes.
    fields(source, approval=dict(technical='PASS', movement='unapproved', anatomy='unapproved',
                                 redistribution='unreviewed', public_ready=False))
    fields(source['evidence'], contact='PASS', gltf_errors=0)
    fields(source['rights']['reference'], rights_review='unreviewed', included_media=False)
    return source


def verified_inputs(variation, archive, expected, poster):
    require(callable(ADAPTERS.get(variation)), 'No verified consumer source for this variation')
    require(isinstance(expected, str) and digest(archive) == expected, 'Studio review SHA-256 differs')
    require(expected in STUDIES.get(variation, {}), 'Unregistered Studio review. Audit its original run first.')
    source, assets = ADAPTERS[variation](archive, expected, poster)
    validate_source(source, variation)
    proof = measure_film(source['presentation'], assets['preview.mp4'], assets['poster.png'])
    return source, assets, proof


def capture_sequence(folder, view, poster, expected):
    """Bind the external camera still to the numbered PNGs used by both encoders."""
    sequence = hashlib.sha256()
    frame = view['poster_frame']
    require(0 <= frame < view['frames'], 'Invalid camera capture index')
    for i in range(view['frames']):
        image = read_limited(folder / f'{i:04d}.png', MAX_POSTER)
        check_capture_png(image)
        if i == frame:
            require(image == poster, 'Poster differs from the exact numbered camera capture')
        sequence.update(image)
    require(sequence.hexdigest() == expected, 'Numbered captures differ from the verified encoder input')
    return sequence.hexdigest()


def replay_motion(folder, hashes):
    # Only the local audit needs the scientific builder dependencies. The
    # portable receiver uses a pinned, already measured source projection.
    from validate_squat import aggregate, strict_motion
    fields(aggregate(folder), technical_pass=True, errors=[], movement_approved=False,
           appearance_approved=False, public_ready=False)
    raw = read_limited(folder / 'strict-motion.json', 64 * 1024)
    measured = strict_motion(folder / MODEL)
    require(digest(raw) == hashes['strict-motion.json'] and encoded(measured) == encoded(json_record(raw)),
            'Strict motion measurements differ from the Studio receipt')
    fields(measured, status='PASS', glb_sha256=hashes[MODEL])
    return measured['samples']


def audit_run(run, receipt_sha256, arm_path, seconds):
    """Measure a local Studio run without registering a source or writing any media."""
    request = request_for(SQUAT, dict(arm_path=arm_path, duration_s=seconds))
    key = build_id(recipe_for(seconds, arm_path))
    result = dict(id=key, run=run, arm_path=arm_path, duration_s=seconds, cached=False,
                  glb_sha256=ARM_PATHS[arm_path]['timed'][seconds], receipt_sha256=receipt_sha256)
    # Reuse the Generate receiver. It checks the run ID before using it as a
    # path, live generator inputs, loose evidence and *both* camera ZIPs.
    review = delivery(run, request, result)
    root = ROOT / 'outputs/squat-builds/runs' / run
    folder = root / key
    raw = read_limited(folder / 'receipt.json', 64 * 1024)
    require(digest(raw) == receipt_sha256, 'Studio receipt changed during audit')
    receipt = json_record(raw)
    samples = replay_motion(folder, receipt['files_sha256'])
    media = read_limited(folder / 'media.json', 1024 * 1024)
    cameras = {}
    for item in (review, review['alternate']):
        camera, checksum = item['camera'], item['archive_sha256']
        name = f'air-squat-{camera}-{checksum[:16]}.zip'
        poster_name = camera + '-bottom.png'
        archive = read_limited(folder / name, MAX_BYTES)
        poster = read_limited(folder / poster_name, MAX_POSTER)
        fields(receipt['files_sha256'], **{name: checksum, poster_name: digest(poster), 'media.json': digest(media)})
        source, assets = squat_source(archive, checksum, poster)
        check_source_fields(source, SQUAT)
        fields(source, request=request, build_id=key)
        fields(source['evidence']['sha256'], **{'media.json': digest(media)})
        view = source['presentation']
        fields(view, camera=camera)
        replay = json_record(media)['recorded_body']['cameras'][camera]['encode_replay']
        sequence = capture_sequence(root / ('frames-' + camera), view, poster, replay['png_sequence_sha256'])
        proof = measure_film(view, assets['preview.mp4'], poster, audit=True)
        fingerprint = digest(encoded(source))
        cameras[camera] = dict(review_sha256=checksum, source_sha256=fingerprint,
                               registered=STUDIES[SQUAT].get(checksum) == fingerprint,
                               files_sha256=source['files_sha256'], png_sequence_sha256=sequence, probe=proof)
    return dict(schema='fms-consumer-run-audit/1', run=run, receipt_sha256=receipt_sha256,
                request=request, inputs_sha256=digest(encoded(receipt['inputs_sha256'])),
                build_id=key, strict_motion_samples=samples, cameras=cameras, integrity='PASS', public_ready=False)
