"""Read a local timed air-squat review ZIP without a checkout or build tools.

The member hashes establish content consistency. A trusted, independently
supplied ZIP fingerprint identifies an exact review revision. The caller owns
the decision to open the model and the provenance of any trusted fingerprint.
"""
import hashlib
import io
import json
from pathlib import Path
import struct
from zipfile import BadZipFile, ZIP_STORED, ZipFile
from squat_timing import ARM_PATHS, COUNTERBALANCE, LOW_ARM, MODEL, build_id, recipe_arm_path, source_digest


MAX_BYTES = 32 * 1024 * 1024
# Portable receivers check the settings recorded by the image measurement
# without needing the generator's scientific Python or rendering dependencies.
SHAPE_SCREEN = dict(image_size=512, edge_band_px=2, patch_width_px=3, caption_rows=32,
                    interior_red_below=36, exterior_red_above=60)
PHASE_FOREGROUND_RED = 48
# Small projected areas near standing can be indistinguishable after H.264
# quantization. Compare sign and amplitude only with 64 or more edge samples.
MOTION_SCREEN = dict(lookback_frames=4, minimum_changed_pixels=64, minimum_mean_red_change=1)
LOCAL_MOTION_SCHEMA = 'fms-recorded-body/4'
CAPTURE_HOLDS_SCHEMA = 'fms-recorded-body/5'
RECORDING_SCHEMA = 'fms-recorded-body/6'
CONTROL_SHA = 'd5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7'
GEOMETRY = ('sole-motion.json', 'arm-clearance.json', 'blender-parity.json')
COMPONENT_NOTICES = {
    'MPFB-ASSETS-CC0.md': 'f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c',
    'MPFB-CODE-GPL3.md': '26c03bc049c15fc5b9e52d791a06f1a6bc32f89edc8f8c701ab0aadf66e85b82',
    'MPFB-LICENSE.md': '5cefb60680cb9efd4550a2e65d719021cfbec9dad3658481d11d48ae863ce04d',
    'OPENGYM-MIT.txt': '651f49afe5c568bd25d04cd15e2dc28d4a7b70a59deb527cca5918d6e8c7fb19',
    'THREE-LICENSE.txt': '4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454',
}
NOTICES = {'ATTRIBUTION.md', *('licenses/' + name for name in COMPONENT_NOTICES)}
# The inherited record is independent of delivery tools, rep duration and camera.
# Include the actual upstream revision, license roles, reference limits and conflicts.
INHERITED = {'upstream', 'character', 'motion', 'equipment', 'reference', 'public_ready'}
PARENT_PROVENANCE = {
    LOW_ARM: '510bcdab5205569ac36fcb10e50730008e1ac27433ebeb5e31ff3d2a5d8db571',
    COUNTERBALANCE: '9d13696016092127829524e033e477dc7c92fdb21b7d6261953cbbacb7164b8a',
}
# Both receivers accept the four measured timed exports. The first
# fingerprint covers evidence shared by both cameras and the earlier ZIPs.
# The second also checks the per-frame recording report when present.
# See ASTRA63-EXERCISE-CAMERAS.md for the independent export comparisons.
SQUAT_STUDIES = {
    ('low-arm', 3): ('6be2551be7dc3f9b30a0641949a0397ba92241dafe3a6717fff84cf51c2b187f',
                     '639a770dabe4eb07fc8a7db8055a2f1690a0d5127dfcde4248fe6f1f7e1a0ae4'),
    ('low-arm', 4): ('e340dd266878eaa9a1eb9e88ceeea2ff9d2207450cc4aac859fbe26a08373936',
                     'ade7de6bbb9b09857278151627c4c929ae317e8241ee5501a319b466573b0644'),
    ('counterbalance', 3): ('f248eeacf3769e5fc3513111507d4a734baed0ca9fc049537526e288f226de2a',
                            '424aae84d7179862a942ed13b59ff367f529ff9fb5b78c23fb972c4135f889d1'),
    ('counterbalance', 4): ('b6c17e5f2d36f684aa766e6ce1d5c09c980ec36cc126a8542405426fc6ebba77',
                            'c2a718be94744290f53d4d3bba9ccc1ef213b93af2ac17717e82615aa5fecfbe'),
}
# These digests cover the four marked joint measurements in the GLB
# timeline. Version 1 Low Arm packages predate the measured pose table.
REVIEW_POSES = {
    ('low-arm', 3): '556fa66f27f58cddd7afa9a156d92c9b645b99ef6065e80035a1d53d5866dedc',
    ('low-arm', 4): 'bf7e2e325fce80d69a22ff5a1a68703ae342d276ec423b7d2dba27dc9f0efd25',
    ('counterbalance', 3): '91524c0feba419e20aac789a8071d0742a7e635cee8cc105929f428f35069184',
    ('counterbalance', 4): '0a25467ebd89567497681c8619dcab9a43960e0fe198270921c61aa10a7e1c69',
}
ATTRIBUTION = {
    'low-arm': 'a5e3a751ba681c43e3709d726bbbb7a6c1588ca51d2ea0132a9659d4ef27321c',
    'counterbalance': 'bff0f244bd6aa9037ca79bfec3a32bce202da39553a7e284db418600d7e1bf65',
}
# Preserve the known early camera ZIPs without granting newer builds a
# path to omit their frame evidence. The MP4 pins apply to both generations.
EARLY_BUILDERS = {
    '79adc37443577ebcadbe5907e28484e956dd3117d7c95589a028fa834f8e02b1',
    '2053ac648b3b8f012e4a7db6bedf26a4d3c7241d1ce94bb2e715ad51b61ec3d8',
    '2a2c4976cff6a4d4dd4f541080d515494105a96086f759fba0b8a3dff3c477f6',
    'e5f43f67cd9c9877b60725b06b542d8e25642e6277b283226f11dd228bda09cd',
}
REPORTS = {'validation.json', 'provenance.json', 'build.json', 'timeline.json',
           'strict-motion.json', 'viewer-parity.json', MODEL + '.gltf.json',
           MODEL + '.qa.json', 'media.json', *GEOMETRY}
MEMBERS = {MODEL, 'recipe.json', 'manifest.json', *REPORTS, *NOTICES}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_record(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), 'Duplicate JSON field')
        return result

    def invalid(token):
        raise ValueError('Invalid JSON number: ' + token)

    value = json.loads(data, object_pairs_hook=unique, parse_constant=invalid)
    require(isinstance(value, dict), 'Expected a JSON record')
    return value


def fields(record, **expected):
    """Match required fields, including the JSON types of approval flags."""
    for name, value in expected.items():
        require(name in record and encoded(record[name]) == encoded(value),
                'Missing or inconsistent field: ' + name)


def check_local_motion(report, count):
    fields(report, status='PASS', failed_pairs=0, first_failure=None)
    compared, below = report['compared_pairs'], report['below_resolution_pairs']
    span = MOTION_SCREEN['lookback_frames']
    require(type(compared) is int and type(below) is int and compared > 0 and below >= 0
            and compared + below == count * span, 'Incomplete local camera motion coverage.')
    row = report['weakest']
    start, stop = row['from_frame'], row['to_frame']
    require(type(start) is int and type(stop) is int and 0 <= start < count and 0 <= stop < count
            and 1 <= (stop - start) % count <= span, 'Invalid local motion frame pair.')
    pixels, change = row['changed_pixels'], row['signed_red_change']
    max_pixels = SHAPE_SCREEN['image_size'] * (SHAPE_SCREEN['image_size'] - SHAPE_SCREEN['caption_rows'])
    require(type(pixels) is int and MOTION_SCREEN['minimum_changed_pixels'] <= pixels <= max_pixels
            and type(change) is int and pixels * MOTION_SCREEN['minimum_mean_red_change'] < change <= 255 * pixels,
            'Local recording motion lacks the projected skin change.')


def check_capture_holds(report, count):
    fields(report, status='PASS', frames=count, failed_frames=[])
    repeats = report['repeated_at']
    require(isinstance(repeats, list) and all(type(i) is int and 0 <= i < count for i in repeats)
            and repeats == sorted(set(repeats)), 'Invalid repeated capture frame list.')
    frames = sorted(set(repeats) | {(i - 1) % count for i in repeats})
    rows = report['replayed']
    require(isinstance(rows, list) and len(rows) == len(frames), 'Incomplete exact-time camera replay.')
    captures = {}
    for i, row in zip(frames, rows):
        checksum = row['capture_rgb_sha256']
        require(isinstance(checksum, str) and len(checksum) == 64 and all(c in '0123456789abcdef' for c in checksum),
                'Invalid capture RGB fingerprint.')
        fields(row, frame=i, canvas_rgb_sha256=checksum)
        captures[i] = checksum
    require(all(captures[i] == captures[(i - 1) % count] for i in repeats),
            'The reported repeated camera captures differ.')


def index(sequence, key):
    require(type(key) is int and 0 <= key < len(sequence), 'Invalid GLB array index')
    return sequence[key]


def check_clock(model, seconds, timeline):
    magic, version, size, json_size, kind = struct.unpack_from('<4sIII4s', model)
    require((magic, version, size, kind) == (b'glTF', 2, len(model), b'JSON'), 'Invalid GLB header')
    meta_end = 20 + json_size
    binary_size, binary_type = struct.unpack_from('<I4s', model, meta_end)
    require(binary_type == b'BIN\0' and meta_end + 8 + binary_size == size, 'Invalid GLB binary chunk')
    doc = json_record(model[20:meta_end])
    fields(doc['asset'], version='2.0')
    buffer, = doc['buffers']
    length = buffer['byteLength']
    require(type(length) is int and 0 < length <= binary_size <= length + 3, 'Invalid embedded buffer')
    # Reject URI resources, including URI references inside extension payloads.
    queue = [doc]
    while queue:
        item = queue.pop()
        if isinstance(item, dict):
            require('uri' not in item, 'Expected a self-contained GLB')
            queue.extend(item.values())
        elif isinstance(item, list):
            queue.extend(item)
    animation, = doc['animations']
    sample_ids = sorted({sampler['input'] for sampler in animation['samplers']})
    require(bool(sample_ids), 'No animation time inputs')
    fields(timeline, channels=len(animation['channels']), time_accessors=sample_ids,
           unchanged_accessors=len(doc['accessors']) - len(sample_ids))
    binary = memoryview(model)[meta_end + 8:]
    for key in sample_ids:
        acc = index(doc['accessors'], key)
        view = index(doc['bufferViews'], acc['bufferView'])
        require(acc['type'] == 'SCALAR' and acc['componentType'] == 5126 and 'sparse' not in acc
                and view.get('byteStride', 4) == 4 and view['buffer'] == 0,
                'Expected packed scalar float animation times')
        count, view_start, relative, span = (acc['count'], view.get('byteOffset', 0),
                                             acc.get('byteOffset', 0), view['byteLength'])
        require(all(type(n) is int and n >= 0 for n in (count, view_start, relative, span))
                and count in (2, 91) and view_start + span <= length and relative + count * 4 <= span,
                'Invalid time accessor range')
        require(acc['min'] == [0] and acc['max'] == [seconds], 'GLB declared duration mismatch')
        # For this fixture each sampler stores either both endpoints or every
        # keyed phase. Check the stored float32 clock, independently of JSON.
        expected = struct.pack(f'<{count}f', *(i * seconds / (count - 1) for i in range(count)))
        start = view_start + relative
        require(binary[start:start + len(expected)] == expected, 'GLB stored animation times differ from recipe')


def check_squat_readback(reports, arm_path, seconds):
    """Match the packaged measurements to the four reviewed exports."""
    native = reports['blender-parity.json']
    viewer = reports['viewer-parity.json']
    media = reports['media.json']
    # squat_contact_native samples eight poses of the 91-key MPFB clip.
    # capture.mjs records the 17 watched joints every 15 frames at 30 fps.
    fields(native, tolerance_m=1e-5)
    errors = []
    for sample, key in zip(native['samples'], (0, .5, 10.5, 22, 45, 67.5, 89.5, 90), strict=True):
        fields(sample, vertices=70325, joints=17)
        require(type(sample['time_s']) in (int, float) and abs(sample['time_s'] - key * seconds / 90) < 1e-6,
                'Unexpected native squat sample time')
        errors.extend((sample['symmetric_vertex_set_m'], sample['max_joint_error_m']))
    require(all(type(e) in (int, float) and 0 <= e < 1e-5 for e in errors), 'Native squat parity exceeds tolerance')
    fields(native, maximum_m=max(errors))
    fields(viewer, comparisons=seconds * 2 * 17)
    require(type(viewer['max_joint_error_m']) in (int, float) and 0 <= viewer['max_joint_error_m'] < 1e-5,
            'Browser squat parity exceeds tolerance')
    fields(media, frames=seconds * 30, fps='30/1', duration=float(seconds))
    previews = media['camera_previews']
    for camera in ('side', 'front'):
        fields(previews[camera], status='PASS')
        psnr = previews[camera]['psnr_db']
        require(type(psnr) in (int, float) and psnr > 35, 'Failed squat camera pixel comparison')
    require(previews['front']['sha256'] != previews['side']['sha256'], 'Squat cameras repeat the same recording')

    # verify already binds each report to the pinned model, checks
    # the geometry hashes and hashes the selected MP4 itself. Bind those
    # witnesses to the measured study, independent of a reissued manifest.
    evidence, recording = SQUAT_STUDIES[arm_path, seconds]
    geometry = reports['validation.json']['geometry_sha256']
    measured = dict(blender=native, viewer=viewer, cameras=previews, geometry=geometry)
    require(digest(encoded(measured)) == evidence, 'Squat geometry, parity or recordings differ from the reviewed study')
    if 'recorded_body' in media:
        require(digest(encoded(media['recorded_body'])) == recording,
                'Squat frame measurements differ from the reviewed recording')


def check_parent_provenance(record, arm_path):
    inherited = {key: record[key] for key in INHERITED}
    require(source_digest(encoded(inherited)) == PARENT_PROVENANCE[arm_path],
            'Parent component, motion or reference provenance differs from the reviewed fixture.')


def verify(files):
    manifest = json_record(files['manifest.json'])
    require(manifest.keys() == {'schema', 'model', 'recipe', 'motion', 'presentation', 'approval',
                                'asset_id', 'identity', 'files'}, 'Unexpected squat manifest fields')
    recipe = json_record(files['recipe.json'])
    arm_path = recipe_arm_path(recipe)
    source = ARM_PATHS[arm_path]
    motion = source['motion']
    modern = manifest['schema'] == 'fms-squat-review/2'
    require(modern or arm_path == LOW_ARM, 'Version 1 packages support the low-arm fixture only')
    presentation = manifest['presentation']
    camera = presentation['camera']
    require(camera in ('front', 'side'), 'Unknown review camera')
    recording = camera + '.mp4'
    require(set(files) == MEMBERS | {recording, motion}, 'Archive member set differs from the timed review schema')
    hashes = {name:digest(data) for name, data in files.items() if name != 'manifest.json'}
    records = manifest.get('files')
    require(isinstance(records, dict) and records.keys() == hashes.keys(),
            'Review manifest file list differs from the package. Download the camera ZIP again.')
    for name, checksum in hashes.items():
        require(encoded(records[name]) == encoded(dict(sha256=checksum, bytes=len(files[name]))),
                f'Review member differs from its manifest: {name}. Download the camera ZIP again.')
    fields(manifest, schema=f'fms-squat-review/{2 if modern else 1}', model=MODEL, recipe='recipe.json', motion=motion,
           presentation=dict(camera=camera, preview=recording, playback_rate=1),
           approval=dict(technical='PASS', movement='unapproved', anatomy='unapproved',
                         redistribution='unreviewed', public_ready=False))

    seconds = recipe['duration_s']
    key = build_id(recipe)
    model_sha = hashes[MODEL]
    require(model_sha == source['timed'][seconds], 'Model differs from the recorded timed fixture')
    require(source_digest(files[motion]) == source['motion_digest'], 'Normalized arm motion differs from the selected fixture')
    identity = dict(variation='air-squat', fixture=f'mpfb-{arm_path}-timed', build_id=key, duration_s=seconds,
                    model_sha256=model_sha, motion_sha256=hashes[motion])
    variant_fields = dict(arm_path=arm_path, parent_glb_sha256=source['parent']) if modern else {}
    identity.update(variant_fields)
    fields(manifest, asset_id=digest(encoded(identity)), identity=identity)
    reports = {name:json_record(files[name]) for name in REPORTS}
    for report in reports.values():
        fields(report, glb_sha256=model_sha)
    fields(reports['build.json'], schema=f'fms-squat-build/{2 if modern else 1}', build_id=key, duration_s=seconds,
           variation='air-squat', public_ready=False, **variant_fields)
    fields(reports['validation.json'], build_id=key, duration_s=seconds, fixture=identity['fixture'],
           technical_pass=True, movement_approved=False, appearance_approved=False, public_ready=False,
           errors=[], geometry_sha256={name:hashes[name] for name in GEOMETRY}, timeline_sha256=hashes['timeline.json'])
    timeline = reports['timeline.json']
    fields(timeline, parent_glb_sha256=source['parent'], status='PASS', build_id=key, duration_s=seconds)
    check_clock(files[MODEL], seconds, timeline)
    phase_error = timeline['max_normalized_phase_error']
    require(type(phase_error) in (int, float) and 0 <= phase_error <= 1e-6, 'Invalid animation phase error')
    if modern or 'review_poses' in timeline:
        require(digest(encoded(timeline.get('review_poses'))) == REVIEW_POSES[arm_path, seconds],
                'Marked poses differ from the timed model')
    for name in ('strict-motion.json', 'viewer-parity.json', 'blender-parity.json', 'media.json'):
        fields(reports[name], status='PASS')
    fields(reports[MODEL + '.gltf.json'], status='PASS')
    fields(reports[MODEL + '.gltf.json']['issues'], numErrors=0)
    require(reports[MODEL + '.qa.json']['summary']['pass'] is True, 'Recorded OpenGym QA failed')
    fields(reports['sole-motion.json'], status='PASS', control_sha256=CONTROL_SHA)
    fields(reports['arm-clearance.json'], sampled_surfaces_separated=True)
    media = reports['media.json']
    fields(media['camera_previews'][camera], status='PASS', sha256=hashes[recording])
    check_squat_readback(reports, arm_path, seconds)
    provenance = reports['provenance.json']
    fields(provenance, equipment=None)
    fields(provenance['character'], name='MPFB 2.0.16 core MakeHuman mesh, targets, default rig and weights',
           asset_license='CC0-1.0', addon_license='GPL-3.0-or-later', third_party_assets=[])
    fields(provenance['upstream'], license='MIT')
    inputs = provenance['input_sha256']
    require(isinstance(inputs, dict), 'Expected a provenance input hash record')
    measured_shape = 'studio/squat_recorded_shape.py' in inputs
    measured_motion = 'studio/squat_recorded_motion.py' in inputs
    checked_holds = 'studio/squat_capture_holds.py' in inputs
    checked_encode = 'studio/squat_encoded_captures.py' in inputs
    if 'recording_evidence' in reports['build.json'] or 'studio/squat_recorded_body.py' in inputs or measured_shape or measured_motion or checked_holds or checked_encode:
        schema = reports['build.json'].get('recording_evidence')
        allowed = ('fms-recorded-body/2', 'fms-recorded-body/3') if measured_shape else ('fms-recorded-body/1',)
        if measured_motion:
            require(measured_shape, 'Local motion evidence requires the projected skin.')
            allowed = (LOCAL_MOTION_SCHEMA,)
        if checked_holds:
            require(measured_motion, 'Exact-time capture evidence requires the decoded motion check.')
            allowed = (CAPTURE_HOLDS_SCHEMA,)
        if checked_encode:
            require(checked_holds, 'Encoder replay requires the checked source captures.')
            allowed = (RECORDING_SCHEMA,)
        require(schema in allowed, 'Unknown recording evidence for this generator.')
        proof = media['recorded_body']
        fields(proof, schema=schema, fps=30, minimum_contrast=20,
               landmarks=['torso','upper_arm.L','thigh.L','shin.L','upper_arm.R','thigh.R','shin.R'])
        if measured_shape:
            fields(proof, glb_sha256=model_sha, silhouette_screen=SHAPE_SCREEN)
        if measured_motion:
            fields(proof, local_motion_screen=MOTION_SCREEN)
        for view in ('front','side','three'):
            expected = media['mp4_sha256'] if view == 'three' else media['camera_previews'][view]['sha256']
            screen = proof['cameras'][view]
            fields(screen, frames=seconds * 30, failed_frames=[], video_sha256=expected)
            require(screen['weakest']['contrast'] > proof['minimum_contrast'],
                    'Decoded recording lacks the projected body in the ' + view + ' view.')
            if measured_shape:
                fields(screen['silhouette'], frames=seconds * 30, maximum_missing_patches=0,
                       maximum_extra_patches=0, first_failure=None)
            if schema in ('fms-recorded-body/3', LOCAL_MOTION_SCHEMA, CAPTURE_HOLDS_SCHEMA, RECORDING_SCHEMA):
                phase = screen['phase_alignment']
                fields(phase, status='PASS', foreground_red_at_least=PHASE_FOREGROUND_RED)
                previous, authored, following = (phase['different_pixels'][offset]
                    for offset in ('previous', 'authored', 'following'))
                limit = seconds * 30 * SHAPE_SCREEN['image_size'] * (SHAPE_SCREEN['image_size'] - SHAPE_SCREEN['caption_rows'])
                require(all(type(n) is int and 0 <= n <= limit for n in (previous, authored, following))
                        and authored < min(previous, following),
                        'Recording sequence does not fit its authored camera timestamps.')
            elif 'phase_alignment' in screen:
                raise ValueError('Recording phase evidence differs from its declared version.')
            if measured_motion:
                check_local_motion(screen['local_motion'], seconds * 30)
            elif 'local_motion' in screen:
                raise ValueError('Local camera motion differs from its declared evidence version.')
            if checked_holds:
                check_capture_holds(screen['capture_holds'], seconds * 30)
            elif 'capture_holds' in screen:
                raise ValueError('Repeated camera evidence differs from its declared version.')
            if checked_encode:
                sequence = screen['capture_holds']['png_sequence_sha256']
                require(isinstance(sequence, str) and len(sequence) == 64 and all(c in '0123456789abcdef' for c in sequence),
                        f'Invalid {view} capture sequence SHA-256.')
                fields(screen['encode_replay'], frames=seconds * 30, png_sequence_sha256=sequence, mp4_sha256=expected)
            elif 'encode_replay' in screen:
                raise ValueError('Encoder replay differs from its declared evidence version.')
    else:
        require('recorded_body' not in media and inputs.get('studio/squat_timed_build.py') in EARLY_BUILDERS,
                'Missing recording evidence for this timed builder')

    fields(provenance, build_id=key, parent_glb_sha256=source['parent'], public_ready=False)
    if modern:
        fields(provenance, arm_path=arm_path)
    fields(provenance['reference'], id='air-squat', included_media=False, rights_review='unreviewed')
    fields(provenance['motion'], license='MIT', technical_preview=True)
    fields(provenance['motion']['source'], kind='synthetic', reference_variation='air-squat')
    poses = json_record(files[motion])
    fields(provenance['motion'], **{key:poses[key] for key in ('source','license','limitations','technical_preview')})
    check_parent_provenance(provenance, arm_path)
    delivery = {'glb_sha256', 'build_id', 'parent_glb_sha256', 'parent_tools', 'inputs_description',
                'input_sha256', 'tools'}
    require(provenance.keys() == INHERITED | delivery | variant_fields.keys(), 'Unexpected squat provenance fields')
    fields(provenance, inputs_description='Normalized parent poses plus a post-export timing recipe.')
    require(inputs.get('parent/' + MODEL) == source['parent'], 'Missing Blender parent input digest')
    require(inputs.get('parent/' + motion) == hashes[motion], 'Changed normalized parent pose input')
    for name in ('recipe.json', motion):
        require(inputs.get(name) == hashes[name], 'Changed input: ' + name)
    require(source_digest(files['ATTRIBUTION.md']) == ATTRIBUTION[arm_path], 'Changed squat attribution')
    for filename, expected in COMPONENT_NOTICES.items():
        name = 'licenses/' + filename
        require(inputs.get('parent/' + name) == hashes[name] == expected, 'Changed component notice: ' + name)
    return manifest


def load_review(path, expected_sha256=None):
    """Return (manifest, member bytes, exact ZIP SHA-256) after verifying a timed review.

    No entries are extracted. The embedded passing reports describe the original
    build. To establish authenticity, compare to an independently trusted digest.
    """
    with Path(path).open('rb') as stream:
        return verify_archive(stream.read(MAX_BYTES + 1), expected_sha256)


def verify_archive(data, expected_sha256=None):
    require(len(data) <= MAX_BYTES, 'Review archive exceeds 32 MiB')
    archive_sha = digest(data)
    if expected_sha256 is not None:
        require(isinstance(expected_sha256, str) and expected_sha256.lower() == archive_sha,
                'Review ZIP differs from the supplied SHA-256')
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            items = archive.infolist()
            names = {item.filename for item in items}
            expected = [MEMBERS | {s['motion'], camera + '.mp4'} for s in ARM_PATHS.values() for camera in ('front','side')]
            require(len(items) == len(names), 'Duplicate ZIP members. Download the camera ZIP again.')
            require(all(item.compress_type == ZIP_STORED and item.compress_size == item.file_size
                        and item.file_size > 0 and not item.flag_bits & 1 for item in items)
                    and sum(item.file_size for item in items) <= MAX_BYTES, 'Invalid stored ZIP payload')
            missing = sorted(MEMBERS - names)
            if missing == ['build.json', 'timeline.json'] and names | set(missing) in expected:
                if digest(archive.read(MODEL)) == ARM_PATHS[LOW_ARM]['parent']:
                    raise ValueError('This ZIP contains the original Low Arm contact study. '
                                     'Choose Build a timed air squat, build a 3- or 4-second rep, '
                                     'then download its review ZIP.')
            require(not missing, 'Missing ZIP members: ' + ', '.join(missing) + '. Download the camera ZIP again.')
            require(names.intersection({'front.mp4', 'side.mp4'}),
                    'Missing camera recording. Download the camera ZIP again.')
            require(names in expected, 'Unexpected ZIP member set. Download the camera ZIP again.')
            files = {item.filename:archive.read(item) for item in items}
        return verify(files), files, archive_sha
    except (BadZipFile, KeyError, TypeError, IndexError, AttributeError, OverflowError,
            struct.error, RecursionError, NotImplementedError) as error:
        raise ValueError(f'Invalid timed review archive: {error}') from error


def browser_review(data, expected_sha256=None):
    """Point the browser at verified stored bytes in its own selected File."""
    manifest, files, checksum = verify_archive(data, expected_sha256)
    names = (MODEL, manifest['presentation']['preview'], 'validation.json', 'provenance.json', 'timeline.json', 'media.json')
    members = {}
    for name in names:
        # Every accepted member is ZIP_STORED. Matching the complete payload
        # avoids a second ZIP parser and works with noncanonical entry order.
        content = files[name]
        start = data.find(content)
        require(start >= 0, 'Cannot locate verified stored member: ' + name)
        members[name] = dict(start=start, **manifest['files'][name])
    return dict(manifest=manifest, members=members, session=dict(
        archive_sha256=checksum, expected_hash_matched=expected_sha256 is not None,
        camera=manifest['presentation']['camera']))
