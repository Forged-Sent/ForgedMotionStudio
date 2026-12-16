"""Project a verified Studio review into a small, portable film source record."""

from fractions import Fraction
import struct
import subprocess

from exercise_variations import SQUAT, capability, check_local_sources, request_for, validate_request
from squat_portable import (MODEL, NOTICES, RECORDING_SCHEMA, REPORTS, digest, encoded, fields,
                            json_record, require, verify_archive)


def check_video(video, fps, frames, width, height):
    """Probe the selected camera bytes. The main build's stream report is for a different MP4."""
    require(fps in (25, 30) and type(fps) is int, 'Unsupported film clock')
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
    unit = Fraction(stream['time_base'])
    require(unit > 0 and stream['duration_ts'] * unit == Fraction(frames, fps)
            and len(report['frames']) == frames, 'Video duration or frame count differs')
    for index, frame in enumerate(report['frames']):
        require(frame['pts'] * unit == Fraction(index, fps) and frame['duration'] * unit == Fraction(1, fps),
                f'Incorrect video presentation time at frame {index}')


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
    require(sole['identical_topology'] is True and all(v is True for v in sole['checks'].values()),
            'Missing planted-foot contact or topology proof')
    require(all(c['status'] == 'PASS' for c in reports['strict-motion.json']['checks']),
            'Failed strict motion check')
    require(poster.startswith(b'\x89PNG\r\n\x1a\n') and poster[12:16] == b'IHDR'
            and struct.unpack('>II', poster[16:24]) == (512, 512), 'Expected a 512 px square PNG poster')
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
                      contact='PASS', contact_profile='planted-heels-and-forefeet',
                      samples=sole['after']['samples'], recording=media['recorded_body']['schema'],
                      gltf_errors=gltf['issues']['numErrors'], gltf_warnings=gltf['issues']['numWarnings']),
        presentation=dict(camera=camera, width=512, height=512, codec='h264', fps=fps, frames=frames,
                          duration_s=identity['duration_s'], loop_policy='play_once', poster_frame=frames // 2),
        files_sha256={name: digest(data) for name, data in assets.items()})
    return source, assets


# The receiver pins the verified source record, including the review fingerprint,
# external camera still, recordings, model, gates, tools and rights. Changing the
# packaging, including omitting the GLB, does not create a new source study.
STUDIES = {
    SQUAT: {
        # Counterbalance, front and side respectively for each duration.
        'bd978224557898c0da54d956bbc0a4f02d791fe4087ae64182ee86ebf8fa012d',  # 4 s
        '3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb',
        '6368de79b5a359ef8f9acdeca598184df9246d4cbdc9a05bda45ac9e8e5032ff',  # 3 s
        'f59e5148fca4a5e4151df15fad9e3131c75979b85f1f557a02aced07b4a9a726',
    },
}


def validate_source(source, variation):
    require(digest(encoded(source)) in STUDIES.get(variation, ()), 'Unregistered source, poster or evidence')
    current = capability(variation)
    fields(source, request=validate_request(source['request']), blocker=current['blocker'],
           source_revision_sha256=current['source_revision_sha256'], rig=current['rig'])
    fields(source['request'], variation_id=variation)
    fields(source['approval'], technical='PASS', movement='unapproved', anatomy='unapproved',
           redistribution='unreviewed', public_ready=False)
    fields(source['evidence'], contact='PASS', gltf_errors=0)
    fields(source['rights']['reference'], rights_review='unreviewed', included_media=False)
    return source


def verified_inputs(variation, archive, expected, poster):
    adapters = {SQUAT: squat_source}
    require(variation in adapters, 'No verified consumer source for this variation')
    require(isinstance(expected, str) and digest(archive) == expected, 'Studio review SHA-256 differs')
    source, assets = adapters[variation](archive, expected, poster)
    validate_source(source, variation)
    view = source['presentation']
    check_video(assets['preview.mp4'], view['fps'], view['frames'], view['width'], view['height'])
    return source, assets
