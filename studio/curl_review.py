"""Open a sealed full-range MPFB curl for internal Studio playback."""

import math
from pathlib import PurePosixPath
import re
from struct import error as StructError, unpack_from
from zipfile import BadZipFile

from animation_recipe import verify_file
from animation_recipe_archive import CURL as VARIATION, MAX_BYTES, digest, read_members
from squat_portable import COMPONENT_NOTICES, encoded, fields, json_record, require


WATERMARK = 'wrist-mounted · REJECTED ARM GEOMETRY · DIAGNOSTIC'
STUDY_WATERMARK = 'wrist-mounted · HAND MOTION STUDY · NOT APPROVED EXERCISE'
FOLD_RECORDER = 'studio/hand_grip_motion_capture.mjs'
FOLD_RECORDING = 'capture/fold-recording.json'
CASES = ('control', 'wrist-mounted')
PADS = {'palm', 'thumb', 'index', 'middle', 'ring', 'little'}
# The exact MPFB/implement inputs of the full-range curl profile. The receiver
# stays independent of the offline builder and its numerical dependencies.
RIG_SHA256 = '3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da'
DUMBBELL_SHA256 = 'eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d'
NOTICES = {
    'HANDHOLD-MIT.txt': 'f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563',
    **COMPONENT_NOTICES,
    'PROJECT-MIT.txt': '651f49afe5c568bd25d04cd15e2dc28d4a7b70a59deb527cca5918d6e8c7fb19',
    'walk_cc0.txt': '52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f',
}
PARITY = {'blender-parity.json': 'equipment_center_m', 'capture/browser.json': 'equipment_matrix_error'}
REPORTS = {'geometry.json', 'motion.json', 'rig-calibration.json', *PARITY,
           *(case + '.glb.gltf.json' for case in CASES)}

# athlete_curl_rep.audit uses 65 authored keys, their midpoints and 30
# odd-thirtieth holdouts. Two of the holdouts already occur on the grid.
KEYS = [i / 32 for i in range(65)]
POSES = sorted({i / 64 for i in range(129)} | {i / 30 for i in range(1, 60, 2)})
HEADS = {'head-negative', 'head-positive'}


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def face_set(ids, name):
    require(isinstance(ids, list) and all(type(i) is int and i >= 0 for i in ids)
            and len(ids) == len(set(ids)) >= 3, f'Invalid curl {name} patch faces')
    return set(ids)


def check_witness(item, faces, band, sampled):
    hand, tool = item['hand_point'], item['equipment_point']
    a, b = item['hand_normal'], item['equipment_normal']
    dot, gap = item['normal_dot'], item['gap_m']
    require(all(isinstance(v, list) and len(v) == 3 and all(map(finite, v)) for v in (hand, tool, a, b))
            and type(item['hand_face_index']) is int and item['hand_face_index'] in faces
            and type(item['equipment_face_index']) is int and item['equipment_face_index'] >= 0
            and (not sampled or (type(item['face_sample_index']) is int and 0 <= item['face_sample_index'] < 4))
            and finite(gap) and 0 < gap <= band and abs(math.dist(hand, tool) - gap) <= 1e-10
            and finite(dot) and -1 <= dot <= -.5 and abs(sum(x*y for x, y in zip(a, b)) - dot) <= 1e-10
            and all(abs(math.hypot(*n) - 1.) <= 1e-8 for n in (a, b)), 'Invalid curl pad witness')
    return gap


def check_pad(name, pad, modern):
    # The original three rejected arm studies predate ShaftWall's four
    # per-face sample witnesses. Their model-specific seals still apply.
    band = .005 if name in ('palm', 'thumb') else .002
    faces = face_set(pad['patch_faces' if modern else 'faces'], name)
    require(pad['passed'] is True, f'Failed curl {name} patch')
    closest = check_witness(pad['closest'], faces, band, False)
    if modern:
        fields(pad, band_m=band)
        require(finite(pad['patch_area_m2']) and pad['patch_area_m2'] > 0, 'Invalid curl patch area')
        near, far, opposed = (pad[k] for k in ('nearest_sample', 'farthest_sample', 'least_opposed_sample'))
        low, high, gap = (check_witness(s, faces, band, True) for s in (near, far, opposed))
        require(closest <= low + 1e-10 and low <= gap <= high and
                max(near['normal_dot'], far['normal_dot']) <= opposed['normal_dot'],
                'Contradictory curl pad witness extrema')
    else:
        fields(pad, gap_m=closest)
        maximum, dot = pad['maximum_gap_m'], pad['least_opposed_normal_dot']
        require(finite(maximum) and closest <= maximum <= band and finite(dot) and -1 <= dot <= -.5,
                'Invalid legacy curl patch')
    return faces


def check_contacts(geometry, motion):
    rows = geometry['measurements']
    require(motion['times_s'] == KEYS and all(map(finite, motion['times_s'])) and
            geometry['samples'] == len(POSES) and [row['time_s'] for row in rows] == POSES and
            all(finite(row['time_s']) for row in rows), 'The authored curl poses or time grid differ')
    shared = geometry['shared_patch_faces']
    require(shared.keys() == PADS, 'Missing curl shared patch')
    common = {}
    modern = 'elbow_material' in motion
    for row in rows:
        require(row['pads'].keys() == PADS, 'Missing named curl pad')
        for name, pad in row['pads'].items():
            faces = check_pad(name, pad, modern)
            common[name] = common.get(name, faces) & faces
        heads, entries = row['head_clearance_m'], row['entering_faces']
        require(heads.keys() == HEADS and entries.keys() == HEADS | {'shaft'}, 'Missing curl solid')
        clear = (all(finite(gap) and gap > 0 for gap in (*heads.values(), row['shaft_exact_clearance_m']))
                 and all(ids == [] for ids in entries.values()))
        fields(row, patch_pass=True, equipment_pass=clear)
        require(finite(row['mount_error']) and 0 <= row['mount_error'] < 1e-5 and
                finite(row['wrist_angle_error_rad']) and 0 <= row['wrist_angle_error_rad'] < 1e-6,
                'The curl wrist or equipment seat moved')
    for name, ids in shared.items():
        faces = face_set(ids, name)
        # Legacy records additionally intersected with the original held pose.
        require(faces == common[name] if modern else faces <= common[name], 'Invalid shared curl patch')
    fields(geometry, all_six_patches_pass=True,
           equipment_clearance_pass=all(row['equipment_pass'] for row in rows))


# Model SHA-256 -> independently reviewed inputs, geometry, camera, consumers
# and rendered bytes. Never derive this table from the incoming ZIP. See
# studio/README.md for the replay required before adding another study.
TRUSTED_CURL_STUDIES = {
    # Full arc, shoulder, collar and material diagnostics (rejected arm).
    '247ee09efa703802525a29e0a8e60270fbac29982967523f78ec933282746819':
        'a50c0185ab7d31c78ead24f8b583e818eef0617ed41a02166789b779bd7b5ca2',
    '9bdb3b6defc925eeb85a1c88f61011d636b42f15c83dd5d6334e5ceed8052ef8':
        '1050468d987d1197677c11d97cd24eb1d6674c422f5465970407b33111be064e',
    'cf329af4e5f573f147c9daaf5b54fb3186bfc295708b977677a79dc30254094f':
        'af792bd6e20a6498c346d624938f9346b343208bbf4295cbc2ce92dff458e318',
    '62ff1590d8d98ab083afc1df11a4adc6f9188b98c36e50c7d5571e79c3ffd110':
        '75213bfff6c02c5d0269e538e371b31e1ac01636f0f967ab04b66467b73a5b09',
    # Fold, profile, and narrowed path (including its independent replay).
    '0957918b4fd85ba8f24e7d64619b195cdbfd5c2a7b108652c45e9d62f0ac8869':
        'a285f538f016a8637d0f6e46250d36705157556d882aa8cbe1b47e7edbbc8af2',
    '87fe5f6c1a6d6fe4d3ab4adc8b9473dd5dc756f7586e0c84ea32499f365f93dd':
        'c7230af37d635158ed78e6dcc047c7032278ec08466667d0a257084594d13c90',
    'b74993cdfb00195348b35122c0a225789e5f5ff3e74207adf8488d786e588dd7':
        '9bb7bef0652ad2f04986475aded9ec0823b6d76604955b0464922e3ce40f864f',
}


def study_bytes(recipe, report):
    """Canonical seal input, including the exact camera, frame sequence and output hashes."""
    evidence = recipe['review']['evidence']
    capture = report('capture/browser.json')
    elapsed = capture.pop('seconds')
    require(finite(elapsed) and elapsed > 0, 'Invalid curl capture time')
    schemas = {}
    folder = PurePosixPath(recipe['motion']['source']['path']).parent
    for case in CASES:
        schema = report(case + '.glb.gltf.json')
        # Earlier Khronos jobs recorded the absolute Windows path. It is
        # descriptive only. Never open a URI supplied by the archive.
        uri = schema.pop('uri')
        expected = (folder / (case + '.glb')).as_posix()
        require(uri == expected or (re.fullmatch(r'[a-zA-Z]:/[^:]+', uri) and uri.endswith('/' + expected)
                                   and '..' not in PurePosixPath(uri).parts),
                'The curl validator describes a different model path')
        require(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', schema.pop('validatedAt')),
                'Invalid curl validation timestamp')
        schemas[case] = schema
    return encoded(dict(
        outputs={k: v['sha256'] for k, v in recipe['outputs'].items()},
        rights={k: v['sha256'] for k, v in recipe['source_rights']['evidence'].items()},
        measurements={k: evidence[k]['sha256'] for k in (
            'geometry.json', 'motion.json', 'rig-calibration.json', 'viewer_manifest', 'blender-parity.json')},
        capture=capture, schemas=schemas, scope=recipe['review']['scope'],
        surfaces=recipe['equipment_contact']['surfaces']))


def check_model(data, motion_sha256, shoulder_degrees=None):
    require(len(data) >= 20 and unpack_from('<4sII', data) == (b'glTF', 2, len(data)),
            'The curl model is missing a valid GLB header')
    size, chunk = unpack_from('<I4s', data, 12)
    end = 20 + size
    require(chunk == b'JSON' and size % 4 == 0 and 20 < end <= len(data) - 8, 'The curl GLB has invalid metadata')
    model = json_record(data[20:end])
    diagnostic = model['asset']['extras']['diagnostic']
    fields(diagnostic, variation=VARIATION, motion_sha256=motion_sha256, public_ready=False)
    require(diagnostic.get('shoulder_transport_deg') == shoulder_degrees,
            'The curl GLB differs from the shoulder transport evidence')
    binary_size, binary_kind = unpack_from('<I4s', data, end)
    buffer, = model['buffers']
    require(binary_kind == b'BIN\0' and binary_size == len(data) - end - 8 and
            0 <= binary_size - buffer['byteLength'] <= 3, 'The curl GLB binary buffer differs')
    require(all('uri' not in item for item in [buffer, *model.get('images', [])]),
            'The curl GLB must carry its own buffers and images')
    wrist, = [node for node in model['nodes'] if node.get('name') == 'wrist.R']
    tool, = [index for index, node in enumerate(model['nodes']) if node.get('name') == 'Dumbbell']
    require(tool in wrist['children'], 'The curl GLB lost its right wrist attachment')
    return model, end + 8


def check_clip(data, model, binary):
    """Read the common float clock from this specific exported GLB profile."""
    clip, = model['animations']
    fields(clip, name='Right-arm curl range and seated grip study')
    samplers = clip['samplers']
    require(len(samplers) == len(clip['channels']) == 19 and
            all(s['interpolation'] == 'LINEAR' for s in samplers) and
            {c['sampler'] for c in clip['channels']} == set(range(19)), 'Invalid curl animation tracks')
    clock, = {s['input'] for s in samplers}
    accessor = model['accessors'][clock]
    fields(accessor, componentType=5126, count=len(KEYS), type='SCALAR', min=[0.], max=[2.])
    view = model['bufferViews'][accessor['bufferView']]
    fields(view, buffer=0, byteLength=4 * len(KEYS))
    offset = view.get('byteOffset', 0)
    require('sparse' not in accessor and accessor.get('byteOffset', 0) == 0 and
            view.get('byteStride', 4) == 4 and type(offset) is int and offset >= 0 and
            offset + view['byteLength'] <= model['buffers'][0]['byteLength'] and
            unpack_from(f'<{len(KEYS)}f', data, binary + offset) == tuple(KEYS),
            'The exported curl clip differs from the authored time grid')


def check_consumers(report, models, manifest_hash):
    for case, model in models.items():
        schema = report(case + '.glb.gltf.json')
        fields(schema, status='PASS', glb_sha256=model)
        fields(schema['issues'], numErrors=0)
    sample_hash = report('blender-parity.json')['samples_sha256']
    require(re.fullmatch(r'[a-f0-9]{64}', sample_hash), 'Missing curl parity sample fingerprint')
    for name, metric in PARITY.items():
        proof = report(name)
        fields(proof, status='PASS', manifest_sha256=manifest_hash, samples_sha256=sample_hash, tolerance_m=1e-5)
        require(len(proof['cases']) == len(models) and
                {row['id']: row['glb_sha256'] for row in proof['cases']} == models,
                'Curl consumer evidence identifies different models')
        sampled = {}
        for row in proof['cases']:
            fields(row, passed=True)
            sampled[row['id']] = tuple(sample['time'] for sample in row['samples'])
            require(all(sample['passed'] is True and all(0 <= sample[key] < 1e-5 for key in
                        ('surface_m', 'joint_m', 'equipment_m', metric)) for sample in row['samples']),
                    'Curl consumer samples exceeded the parity limit')
        require(sampled['control'] == (0.,) and sampled['wrist-mounted'] ==
                (0., .21875, .5, .78125, 1., 1.21875, 1.5, 1.78125, 2.),
                'Curl consumer samples differ from the measured review times')


def elbow_fold_witness(geometry):
    """Read the worst measured fold from archives with a material-elbow report."""
    if 'elbow_material' not in geometry:
        return None
    summary = geometry['elbow_material']
    limit = summary['added_fold_limit_deg']
    require(type(limit) in (int, float) and 0 < limit < 180, 'Invalid curl elbow fold limit')
    failures = []
    for row in geometry['measurements']:
        fold = row['elbow_material']
        added = fold['maximum_added_fold_deg']
        require(type(added) in (int, float) and -180 <= added <= 180, 'Invalid curl elbow fold angle')
        fields(fold, added_fold_pass=added <= limit)
        faces = fold['maximum_added_fold_faces']
        require(isinstance(faces, list) and len(faces) == 2 and
                all(type(index) is int and index >= 0 for index in faces) and faces[0] != faces[1],
                'Invalid curl elbow fold face pair')
        if added > limit:
            failures.append(dict(time_s=row['time_s'], added_deg=added, faces=faces))
    fields(summary, added_fold_pass=not failures)
    if not failures:
        return None
    return dict(max(failures, key=lambda row: row['added_deg']), limit_deg=limit,
                failed_samples=len(failures), samples=geometry['samples'])


def sampled_shoulder_transport(geometry, motion, dense_times):
    """Check the additional shoulder and tool path receipts on retargeted curls."""
    settings = motion.get('shoulder_transport')
    proof = geometry.get('shoulder_transport')
    if settings is None and proof is None:
        return True
    require(isinstance(settings, dict) and isinstance(proof, dict), 'Missing curl shoulder transport evidence')
    fields(proof, **settings)
    degrees, axis = settings['degrees'], settings['lateral_axis_world']
    require(type(degrees) in (int, float) and 0 < abs(degrees) < 180 and len(axis) == 3 and
            all(type(value) in (int, float) and math.isfinite(value) for value in axis) and
            abs(math.hypot(*axis) - 1.) < 1e-6, 'Invalid shoulder transport frame')
    readings, dense = proof['readings'], proof['between_keys']
    require([item['time_s'] for item in readings] == [row['time_s'] for row in geometry['measurements']] and
            [item['time_s'] for item in dense] == dense_times, 'Missing curl shoulder transport poses')
    require([item['time_s'] for item in proof['anchors']] == settings['anchors_s'],
            'The shoulder transport anchors differ from the motion')

    for row in (*readings, *dense):
        strain = row['strain']
        low, high, collapsed = strain['minimum'], strain['maximum'], strain['triangles_below_tenth_area']
        folds = (row['sealed_added_deg'], row['original_added_deg'])
        require(0 <= low <= high and math.isfinite(high) and type(collapsed) is int and collapsed >= 0 and
                all(-180 <= angle <= 180 for angle in folds), 'Invalid shoulder fold or strain evidence')
        fields(strain, passed=low >= .5 and high <= 2. and collapsed == 0)
        fields(row, passed=strain['passed'] and max(folds) <= 10.)
        require(all(0 <= row[key] < 1e-5 for key in
                    ('rigid_surface_error_m', 'joint_transport_error', 'fixed_body_error_m')),
                'The rigid arm or pinned skin differs from the shoulder transport')

    path = [sum(value * direction for value, direction in zip(row['dumbbell_m'], axis, strict=True))
            for row in geometry['measurements']]
    require(path and all(math.isclose(item['lateral_tool_m'], lateral, rel_tol=0., abs_tol=1e-9)
                         for item, lateral in zip(readings, path, strict=True)) and
            math.isclose(proof['lateral_span_m'], max(path) - min(path), rel_tol=0., abs_tol=1e-9) and
            math.isfinite(proof['source_lateral_span_m']) and proof['source_lateral_span_m'] > 0.,
            'The shoulder transport tool span differs from the measured path')
    passed = (all(row['passed'] and not row['newly_opposed_faces'] for row in readings)
              and all(row['passed'] for row in dense))
    fields(proof, passed=passed)
    return passed


def sampled_deformation(geometry, motion):
    """Validate the fold study's measured scope while retaining the exercise veto."""
    settings = motion.get('elbow_fold_relaxation')
    proof = geometry.get('elbow_fold_relaxation')
    if settings is None and proof is None:
        require('shoulder_transport' not in geometry and 'shoulder_transport' not in motion,
                'Shoulder transport requires the inherited curl deformation evidence')
        fields(geometry, deformation_pass=False, contact_pass=False)
        return False
    require(isinstance(settings, dict) and isinstance(proof, dict), 'Missing curl fold relaxation evidence')
    fields(settings, export_limit_deg=10.)
    fields(proof, **settings)
    rows = geometry['measurements']
    times = {row['time_s'] for row in rows}
    body = geometry['elbow_material']
    fields(body, added_fold_limit_deg=settings['export_limit_deg'],
           strain_pass=all(row['strain_pass'] is True for row in rows),
           crossings_pass=all(row['crossings_pass'] is True and not row['body_crossings']['proper'] for row in rows),
           no_new_opposed_corners=all(not row['elbow_material']['newly_opposed_faces'] for row in rows))
    folds_pass = elbow_fold_witness(geometry) is None
    seams = [row['added_seam_m'] for row in rows]
    require(seams and all(type(value) in (int, float) and 0 <= value < 1. for value in seams),
            'Invalid curl seam displacement')
    fields(proof, added_seam_m=max(seams), seam_pass=max(seams) < 1e-5)

    between = proof['between_keys']
    samples = between['readings']
    expected = [time / 256 for time in range(513) if time / 256 not in times]
    require(expected and [row['time_s'] for row in samples] == expected, 'Missing curl between-key poses')
    trained = set(settings['fit_subkeys_s'])
    trained |= {2. - time for time in trained}
    failed = 0
    for row in samples:
        fields(row, trained=row['time_s'] in trained)
        angle, edge, strain = row['added_deg'], row['minimum_edge_ratio'], row['strain_pass']
        require(type(angle) in (int, float) and -180 <= angle <= 180 and
                type(edge) in (int, float) and 0 <= edge and math.isfinite(edge) and
                type(strain) is bool and (not strain or edge >= .5),
                'Invalid curl between-key fold or strain')
        failed += angle > settings['export_limit_deg'] or not strain
    fields(between, samples=len(expected), held_out=sum(time not in trained for time in expected),
           failures=failed, passed=failed == 0, worst_fold=max(samples, key=lambda row: row['added_deg']))
    shoulder = sampled_shoulder_transport(geometry, motion, expected)
    passed = (folds_pass and body['strain_pass'] and body['crossings_pass'] and body['no_new_opposed_corners']
              and proof['seam_pass'] and between['passed'] and shoulder)
    fields(geometry, deformation_pass=passed,
           contact_pass=passed and geometry['all_six_patches_pass'] and geometry['equipment_clearance_pass'])
    return passed


def check_fold_recording(recording, duration):
    fields(recording, file='quick-peek.mp4', frames=48, fps=24, pixels=320,
           endpoint_images_equal=True, decoded_endpoints_equal=True)
    require(type(recording['duration']) in (int, float) and recording['duration'] == duration,
            'The curl fold recording clock differs')
    frames = recording['frames_sha256']
    require(len(frames) == recording['frames'] and frames[0] == frames[-1] and
            all(re.fullmatch(r'[0-9a-f]{64}', key) for key in frames) and len(set(frames)) >= 4 and
            type(recording['distinct_decoded_frames']) is int and 4 <= recording['distinct_decoded_frames'] <= len(frames),
            'Invalid curl fold recording frames')


def fold_recording_binding(recording, motion, geometry_sha, manifest_sha, model_sha, browser_sha):
    """Describe the fresh capture's exact model, evidence and encoder inputs."""
    recorders = {row['sha256'] for row in motion['inputs'] if row['path'] == FOLD_RECORDER}
    require(len(recorders) == 1, 'Missing pinned curl fold recorder')
    return dict(schema='fms-curl-fold-recording/1', geometry_sha256=geometry_sha, manifest_sha256=manifest_sha,
                glb_sha256=model_sha, browser_sha256=browser_sha, video_sha256=recording['sha256'],
                recorder_sha256=recorders.pop(), watermark=STUDY_WATERMARK)


def displayed_fold_witness(geometry):
    witness = elbow_fold_witness(geometry)
    proof = geometry.get('elbow_fold_relaxation')
    if proof is None:
        return witness
    limit = proof['export_limit_deg']
    extra = proof['between_keys']['readings']
    failures = [row for row in extra if row['added_deg'] > limit]
    if not failures:
        return witness
    worst = max(failures, key=lambda row: row['added_deg'])
    previous = 0 if witness is None else witness['failed_samples']
    if witness is None or worst['added_deg'] > witness['added_deg']:
        witness = {key: worst[key] for key in ('time_s', 'added_deg', 'faces')}
    return dict(witness, failed_samples=previous + len(failures),
                samples=geometry['samples'] + len(extra), limit_deg=limit)


def check_layout(recipe, deformation):
    """Constrain roles as well as bytes, including claims outside the study digest."""
    contact, review, rights = recipe['equipment_contact'], recipe['review'], recipe['source_rights']
    require(recipe.keys() == {'schema', 'variation_id', 'rig', 'motion', 'equipment_contact',
                              'source_rights', 'outputs', 'review'} and
            recipe['rig'].keys() == {'id', 'source'} and
            recipe['motion'].keys() == {'kind', 'source', 'duration_s'} and
            contact.keys() == {'implements', 'status', 'coverage', 'surfaces', 'evidence'} and
            contact['evidence'].keys() == {'geometry', 'implement'} and
            review.keys() == {'engineering', 'scope', 'appearance', 'movement', 'public_ready', 'evidence'} and
            rights.keys() == {'status', 'motion_license', 'evidence'}, 'Unexpected curl recipe fields')
    folder = recipe['motion']['source']['path'].removesuffix('motion.json')
    require(re.fullmatch(r'outputs/hand-capabilities/curl-[a-z0-9]+(?:-[a-z0-9]+)*/', folder),
            'Invalid curl study directory')
    reports = {name: name for name in REPORTS}
    reports.update(viewer_receipt='validation.json', viewer_manifest='manifest.json')
    if deformation:
        reports[FOLD_RECORDING] = FOLD_RECORDING
    notices = {PurePosixPath(name).stem: 'licenses/' + name for name in NOTICES}
    notices['ATTRIBUTION'] = 'ATTRIBUTION.md'
    outputs = dict(glb='wrist-mounted.glb', loop='quick-peek.mp4', poster='capture/wrist-mounted-1000ms-front-960.png')
    # The rig, implement and packet already have exact references in the
    # independently pinned motion. Everything else belongs to one study.
    for refs, expected in ((review['evidence'], reports), (recipe['outputs'], outputs),
                           ({k: v for k, v in rights['evidence'].items() if k != 'packet'}, notices)):
        require({k: v['path'] for k, v in refs.items()} == {k: folder + path for k, path in expected.items()},
                'The curl evidence roles or paths differ from the measured study')


def exact_receipt(record, **expected):
    fields(record, **expected)
    require(record.keys() == expected.keys(), 'Unexpected curl receipt fields')


def verified_study(recipe, files):
    """Check the archived measurement and diagnostic provenance before opening media."""
    review, rights = recipe['review'], recipe['source_rights']
    contact, outputs = recipe['equipment_contact'], recipe['outputs']
    motion_ref = recipe['motion']['source']
    evidence = review['evidence']
    fields(recipe, variation_id=VARIATION)
    fields(review, engineering='BLOCKED', movement='pending', appearance='pending', public_ready=False)
    fields(rights, status='pending', motion_license=None)
    fields(contact, implements={'dumbbell': 1}, coverage='full-cycle')
    for filename, checksum in NOTICES.items():
        notice = rights['evidence'][PurePosixPath(filename).stem]
        require(PurePosixPath(notice['path']).name == filename and notice['sha256'] == checksum,
                'The curl ZIP has a different component notice: ' + filename)
    for key, filename in (('ATTRIBUTION', 'ATTRIBUTION.md'), ('packet', VARIATION + '.md')):
        ref = rights['evidence'][key]
        require(PurePosixPath(ref['path']).name == filename and files[ref['path']].strip(),
                'The curl ZIP lacks source evidence: ' + filename)
    require(REPORTS <= evidence.keys() and motion_ref == evidence['motion.json'] and
            contact['evidence']['geometry'] == evidence['geometry.json'], 'Curl recipe evidence differs')
    fields(recipe['rig'], id='mpfb-default-163')
    fields(recipe['rig']['source'], sha256=RIG_SHA256)
    fields(contact['evidence']['implement'], sha256=DUMBBELL_SHA256)
    fields(recipe['motion'], kind='synthetic')

    def report(name):
        return json_record(files[evidence[name]['path']])

    motion = report('motion.json')
    fields(motion, schema='fms-curl-diagnostic-motion/1', variation=VARIATION,
           motion_kind='synthetic', hand='R', wrist='wrist.R')
    require(motion['duration_s'] == recipe['motion']['duration_s'] == 2.,
            'The curl motion and authored clock differ')
    require(all(ref in motion['inputs'] for ref in
                (recipe['rig']['source'], contact['evidence']['implement'], rights['evidence']['packet'])),
            'The curl source rig, implement or reference packet differs')
    calibration = report('rig-calibration.json')
    fields(calibration, schema='fms-mpfb-curl-rep-calibration/1', wrist='wrist.R')
    require(len(calibration['finger_coordinates']) == 15, 'Missing calibrated curl digit channels')
    palm = motion['wrist_from_palm']
    require(len(palm) == 4 and all(len(row) == 4 and all(math.isfinite(n) for n in row) for row in palm) and
            palm[3] == [0, 0, 0, 1], 'Invalid curl palm camera frame')
    geometry = report('geometry.json')
    check_contacts(geometry, motion)
    deformation = sampled_deformation(geometry, motion)

    manifest = report('viewer_manifest')
    control, candidate = manifest['cases']
    fields(manifest, schema='hand-capabilities/1', bilateral_allowed=False, human_approval='PENDING',
           geometry_sha256=evidence['geometry.json']['sha256'])
    fields(control, id='control', glb='control.glb')
    fields(candidate, id='wrist-mounted', glb='wrist-mounted.glb', sha256=outputs['glb']['sha256'])
    require(PurePosixPath(outputs['glb']['path']).name == candidate['glb'], 'The curl GLB differs from its viewer case')
    fields(candidate['animation'], fps=24, geometryPassed=deformation, reviewView='context')
    require(candidate['animation']['duration'] == motion['duration_s'], 'The curl viewer clock differs')
    models = {case['id']: case['sha256'] for case in manifest['cases']}
    manifest_hash = evidence['viewer_manifest']['sha256']
    exact_receipt(report('viewer_receipt'), schema='hand-capabilities-validation/1', status='BLOCKED',
                  public_ready=False, manifest_sha256=manifest_hash,
                  evidence={name: evidence[name]['sha256'] for name in REPORTS},
                  cases=[dict(id=case, glb_sha256=models[case], technical_pass=deformation and case == 'wrist-mounted',
                              status='PASS' if deformation and case == 'wrist-mounted' else 'BLOCKED') for case in CASES])
    check_consumers(report, models, manifest_hash)
    model_bytes = files[outputs['glb']['path']]
    model, binary = check_model(model_bytes, motion_ref['sha256'], motion.get('shoulder_transport', {}).get('degrees'))
    check_clip(model_bytes, model, binary)

    fields(geometry, schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION, status='BLOCKED',
           glb_sha256=outputs['glb']['sha256'], motion_sha256=motion_ref['sha256'],
           wrist_mount_pass=True, loop_equal=True, movement='pending',
           appearance='pending', public_ready=False)
    if 'elbow_material' in motion or 'elbow_material' in geometry:
        settings = motion.get('elbow_material')
        material = geometry.get('elbow_material')
        require(isinstance(settings, dict) and settings.keys() ==
                {'support_welds', 'bind_angle_deg', 'half_width_m', 'anchors_s'} and isinstance(material, dict),
                'Missing curl elbow material evidence')
        fields(material, **settings)
    patches = geometry['all_six_patches_pass']
    clearance = geometry['equipment_clearance_pass']
    fields(contact, status='PASS' if patches and clearance else 'BLOCKED')

    recording = report('capture/browser.json')['video']
    fields(recording, file=PurePosixPath(outputs['loop']['path']).name, sha256=outputs['loop']['sha256'],
           frames=48, fps=24, pixels=320, endpoint_images_equal=True, decoded_endpoints_equal=True,
           bytes=len(files[outputs['loop']['path']]))
    check_fold_recording(recording, motion['duration_s'])
    if deformation:
        require(FOLD_RECORDING in evidence, 'Missing curl fold recording provenance')
        exact_receipt(report(FOLD_RECORDING), **fold_recording_binding(
            recording, motion, evidence['geometry.json']['sha256'], manifest_hash,
            models['wrist-mounted'], evidence['capture/browser.json']['sha256']))
    else:
        fields(recording, geometry_sha256=evidence['geometry.json']['sha256'], diagnostic_only=True, watermark=WATERMARK)
    require(recording['duration'] == motion['duration_s'], 'The curl recording clock differs')
    poster = outputs['poster']
    require(any(row['id'] == candidate['id'] and row['file'] == PurePosixPath(poster['path']).name and
                row['view'] == 'front' and row['time'] == 1 and row['pixels'] == 960 and
                row['sha256'] == poster['sha256'] for row in report('capture/browser.json')['screenshots']),
            'The curl poster differs from the archived capture')
    check_layout(recipe, deformation)
    study = study_bytes(recipe, report)
    require(TRUSTED_CURL_STUDIES.get(models['wrist-mounted']) == digest(study),
            'The model, evidence or recording differs from the trusted curl study')
    return geometry, motion, recording, study


def verify_curl(recipe, files):
    geometry, motion, recording, _ = verified_study(recipe, files)
    return geometry, motion['wrist_from_palm'], recording


def compare_sources(motion, root):
    """Only called after the complete motion and study have matched their pins."""
    if root is None:
        return 'Local source match · NOT VERIFIED in portable review', None
    inputs = sorted({(item['path'], item['sha256']) for item in motion['inputs']})
    try:
        for path, sha in inputs:
            verify_file(dict(path=path, sha256=sha), root)
    except (ValueError, OSError):
        return 'Local source match · NOT VERIFIED. A recorded input is missing or changed.', None
    return f'Local source match · Verified {len(inputs)} of {len(inputs)}', digest(encoded(inputs))


def source_check(motion, root):
    return compare_sources(motion, root)[0]


def browser_review(data, expected=None, *, source_root=None):
    """Return verified member spans in the reviewer's selected ZIP."""
    require(expected and re.fullmatch(r'[a-f0-9]{64}', expected), 'Enter the SHA-256 supplied with the curl review ZIP')
    require(0 < len(data) <= MAX_BYTES, 'Choose a nonempty review ZIP up to 32 MiB.')
    try:
        recipe, files = read_members(data, VARIATION, expected)
        geometry, motion, recording, study = verified_study(recipe, files)
        sources, matched = compare_sources(motion, source_root)
        witness = displayed_fold_witness(geometry)
        outputs = recipe['outputs']
        paths = dict(glb=outputs['glb']['path'], context=outputs['loop']['path'], poster=outputs['poster']['path'],
                     geometry=recipe['equipment_contact']['evidence']['geometry']['path'], recipe='recipe.json',
                     manifest='manifest.json')
        def span(path):
            asset = files[path]
            start = data.find(asset)
            require(asset and start >= 0, 'Cannot locate a verified curl review member')
            return dict(start=start, bytes=len(asset), sha256=digest(asset))

        members = {key: span(path) for key, path in paths.items()}
        # Send the exact bytes that passed the seal. Re-serializing parsed floats
        # in JavaScript would change the evidence. The browser pins the catalog
        # revision independently and reads these three records from its own ZIP.
        evidence = recipe['review']['evidence']
        proof = dict(schema='fms-curl-playback/1', studies=encoded(TRUSTED_CURL_STUDIES).decode('ascii'),
                     study=study.decode('ascii'), matched_inputs_sha256=matched,
                     motion=span(evidence['motion.json']['path']), camera=span(evidence['viewer_manifest']['path']),
                     capture=span(evidence['capture/browser.json']['path']))
    except (BadZipFile, StructError, KeyError, TypeError, AttributeError, IndexError, OverflowError,
            RuntimeError, RecursionError) as error:
        raise ValueError('Could not verify the curl ZIP and its required evidence') from error
    fold_proof = geometry.get('elbow_fold_relaxation')
    additional = [f'Between-key fold and strain · {fold_proof["between_keys"]["samples"]} additional poses'] if fold_proof else []
    shoulder = geometry.get('shoulder_transport')
    if shoulder:
        additional.extend((
            f'Shoulder transition · {"PASS" if shoulder["passed"] else "BLOCKED"}',
            f'Lateral tool span · {shoulder["lateral_span_m"]*1e3:.1f} mm '
            f'({shoulder["source_lateral_span_m"]*1e3:.1f} mm in source curl)',
        ))
    return dict(variation=VARIATION, archive_sha256=expected, engineering='BLOCKED', public_ready=False,
                duration_s=recording['duration'], fps=recording['fps'], members=members,
                proof=proof, wrist_from_palm=motion['wrist_from_palm'],
                watermark=STUDY_WATERMARK if geometry['deformation_pass'] else WATERMARK,
                elbow_fold=witness,
                checks=[
                    f'Six right-hand shaft patches · {"PASS" if geometry["all_six_patches_pass"] else "BLOCKED"}',
                    f'Equipment clearance · {"PASS" if geometry["equipment_clearance_pass"] else "BLOCKED"}',
                    f'Sampled lift and return · {geometry["samples"]} poses',
                    *additional,
                    'Arm skin deformation · ' + ('PASS at sampled poses' if geometry['deformation_pass'] else 'BLOCKED'),
                    sources,
                    'Movement and anatomy · NOT VERIFIED',
                    'Source rights · Pending review',
                ])


def load_review(path, expected):
    """Take one verified snapshot of the selected ZIP for a read-only session."""
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    return browser_review(data, expected), data
