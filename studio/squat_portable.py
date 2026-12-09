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
from squat_timing import ARM_PATHS, LOW_ARM, MODEL, build_id, recipe_arm_path, source_digest


MAX_BYTES = 32 * 1024 * 1024
# Portable receivers check the settings recorded by the image measurement
# without needing the generator's scientific Python or rendering dependencies.
SHAPE_SCREEN = dict(image_size=512, edge_band_px=2, patch_width_px=3, caption_rows=32,
                    interior_red_below=36, exterior_red_above=60)
PHASE_FOREGROUND_RED = 48
RECORDING_SCHEMA = 'fms-recorded-body/3'
CONTROL_SHA = 'd5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7'
GEOMETRY = ('sole-motion.json', 'arm-clearance.json', 'blender-parity.json')
NOTICES = {'ATTRIBUTION.md', 'licenses/MPFB-ASSETS-CC0.md', 'licenses/MPFB-LICENSE.md',
           'licenses/MPFB-CODE-GPL3.md', 'licenses/OPENGYM-MIT.txt', 'licenses/THREE-LICENSE.txt'}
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


def verify(files):
    manifest = json_record(files['manifest.json'])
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
    for name in ('strict-motion.json', 'viewer-parity.json', 'blender-parity.json', 'media.json'):
        fields(reports[name], status='PASS')
    fields(reports[MODEL + '.gltf.json'], status='PASS')
    fields(reports[MODEL + '.gltf.json']['issues'], numErrors=0)
    require(reports[MODEL + '.qa.json']['summary']['pass'] is True, 'Recorded OpenGym QA failed')
    fields(reports['sole-motion.json'], status='PASS', control_sha256=CONTROL_SHA)
    fields(reports['arm-clearance.json'], sampled_surfaces_separated=True)
    media = reports['media.json']
    fields(media['camera_previews'][camera], status='PASS', sha256=hashes[recording])
    provenance = reports['provenance.json']
    inputs = provenance['input_sha256']
    require(isinstance(inputs, dict), 'Expected a provenance input hash record')
    measured_shape = 'studio/squat_recorded_shape.py' in inputs
    if 'recording_evidence' in reports['build.json'] or 'studio/squat_recorded_body.py' in inputs or measured_shape:
        schema = reports['build.json'].get('recording_evidence')
        allowed = ('fms-recorded-body/2', RECORDING_SCHEMA) if measured_shape else ('fms-recorded-body/1',)
        require(schema in allowed, 'Unknown recording evidence for this generator.')
        proof = media['recorded_body']
        fields(proof, schema=schema, fps=30, minimum_contrast=20,
               landmarks=['torso','upper_arm.L','thigh.L','shin.L','upper_arm.R','thigh.R','shin.R'])
        if measured_shape:
            fields(proof, glb_sha256=model_sha, silhouette_screen=SHAPE_SCREEN)
        for view in ('front','side','three'):
            expected = media['mp4_sha256'] if view == 'three' else media['camera_previews'][view]['sha256']
            screen = proof['cameras'][view]
            fields(screen, frames=seconds * 30, failed_frames=[], video_sha256=expected)
            require(screen['weakest']['contrast'] > proof['minimum_contrast'],
                    'Decoded recording lacks the projected body in the ' + view + ' view.')
            if measured_shape:
                fields(screen['silhouette'], frames=seconds * 30, maximum_missing_patches=0,
                       maximum_extra_patches=0, first_failure=None)
            if schema == RECORDING_SCHEMA:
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

    fields(provenance, build_id=key, parent_glb_sha256=source['parent'], public_ready=False)
    if modern:
        fields(provenance, arm_path=arm_path)
    fields(provenance['reference'], id='air-squat', included_media=False, rights_review='unreviewed')
    fields(provenance['motion'], license='MIT', technical_preview=True)
    fields(provenance['motion']['source'], kind='synthetic', reference_variation='air-squat')
    poses = json_record(files[motion])
    fields(provenance['motion'], **{key:poses[key] for key in ('source','license','limitations','technical_preview')})
    require(inputs.get('parent/' + MODEL) == source['parent'], 'Missing Blender parent input digest')
    for name in ('recipe.json', motion):
        require(inputs.get(name) == hashes[name], 'Changed input: ' + name)
    for name in NOTICES:
        require(bool(files[name].strip()), 'Missing attribution or license text: ' + name)
        if name.startswith('licenses/'):
            require(inputs.get('parent/' + name) == hashes[name], 'Changed component notice: ' + name)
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
    except (BadZipFile, KeyError, TypeError, IndexError, struct.error, RecursionError, NotImplementedError) as error:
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
