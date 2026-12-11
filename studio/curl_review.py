"""Open a sealed full-range MPFB curl for internal Studio playback."""

from io import BytesIO
import math
from pathlib import PurePosixPath
import re
from struct import error as StructError, unpack_from
from zipfile import BadZipFile, ZipFile

from animation_recipe_archive import MAX_BYTES, digest, reopen
from squat_portable import fields, json_record, require


VARIATION = 'standing-single-arm-dumbbell-supinated-biceps-curl'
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
    'MPFB-ASSETS-CC0.md': 'f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c',
    'MPFB-CODE-GPL3.md': '26c03bc049c15fc5b9e52d791a06f1a6bc32f89edc8f8c701ab0aadf66e85b82',
    'MPFB-LICENSE.md': '5cefb60680cb9efd4550a2e65d719021cfbec9dad3658481d11d48ae863ce04d',
    'OPENGYM-MIT.txt': '651f49afe5c568bd25d04cd15e2dc28d4a7b70a59deb527cca5918d6e8c7fb19',
    'PROJECT-MIT.txt': '651f49afe5c568bd25d04cd15e2dc28d4a7b70a59deb527cca5918d6e8c7fb19',
    'THREE-LICENSE.txt': '4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454',
    'walk_cc0.txt': '52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f',
}
PARITY = {'blender-parity.json': 'equipment_center_m', 'capture/browser.json': 'equipment_matrix_error'}
REPORTS = {'geometry.json', 'motion.json', 'rig-calibration.json', *PARITY,
           *(case + '.glb.gltf.json' for case in CASES)}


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


def verify_curl(recipe, files):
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
    fields(report('viewer_receipt'), schema='hand-capabilities-validation/1', status='BLOCKED', public_ready=False,
           manifest_sha256=manifest_hash, evidence={name: evidence[name]['sha256'] for name in REPORTS},
           cases=[dict(id=case, glb_sha256=models[case], technical_pass=deformation and case == 'wrist-mounted',
                       status='PASS' if deformation and case == 'wrist-mounted' else 'BLOCKED') for case in CASES])
    check_consumers(report, models, manifest_hash)
    check_model(files[outputs['glb']['path']], motion_ref['sha256'],
                motion.get('shoulder_transport', {}).get('degrees'))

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
    rows = geometry['measurements']
    sampled = [row['time_s'] for row in rows]
    require(geometry['samples'] == len(rows) and sampled and sorted(set(sampled)) == sampled and
            sampled[0] == 0 and sampled[-1] == motion['duration_s'], 'Missing curl lift and return samples')
    shared = geometry['shared_patch_faces']
    require(shared.keys() == PADS, 'The curl report is missing a named contact region')
    patches = geometry['all_six_patches_pass']
    clearance = geometry['equipment_clearance_pass']
    require(type(patches) is bool and type(clearance) is bool and (not patches or all(
            len(set(faces)) >= 3 for faces in shared.values())) and
            (not patches or all(row['patch_pass'] is True for row in rows)) and
            clearance == all(row['equipment_pass'] is True for row in rows),
            'The curl contact summary differs from the measured patches or clearance')
    fields(contact, status='PASS' if patches and clearance else 'BLOCKED')

    recording = report('capture/browser.json')['video']
    fields(recording, file=PurePosixPath(outputs['loop']['path']).name, sha256=outputs['loop']['sha256'],
           frames=48, fps=24, pixels=320, endpoint_images_equal=True, decoded_endpoints_equal=True,
           bytes=len(files[outputs['loop']['path']]))
    if deformation:
        check_fold_recording(recording, motion['duration_s'])
        require(FOLD_RECORDING in evidence, 'Missing curl fold recording provenance')
        fields(report(FOLD_RECORDING), **fold_recording_binding(
            recording, motion, evidence['geometry.json']['sha256'], manifest_hash,
            models['wrist-mounted'], evidence['capture/browser.json']['sha256']))
    else:
        fields(recording, geometry_sha256=evidence['geometry.json']['sha256'], diagnostic_only=True, watermark=WATERMARK)
    require(recording['duration'] == motion['duration_s'], 'The curl recording clock differs')
    poster = outputs['poster']
    require(any(row['id'] == candidate['id'] and row['file'] == PurePosixPath(poster['path']).name and
                row['sha256'] == poster['sha256'] for row in report('capture/browser.json')['screenshots']),
            'The curl poster differs from the archived capture')
    return geometry, palm, recording


def browser_review(data, expected=None):
    """Return verified member spans in the reviewer's selected ZIP."""
    require(expected and re.fullmatch(r'[a-f0-9]{64}', expected), 'Enter the SHA-256 supplied with the curl review ZIP')
    require(0 < len(data) <= MAX_BYTES, 'Choose a nonempty review ZIP up to 32 MiB.')
    try:
        recipe = reopen(data, VARIATION, expected)
        with ZipFile(BytesIO(data)) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        geometry, palm, recording = verify_curl(recipe, files)
        witness = displayed_fold_witness(geometry)
        outputs = recipe['outputs']
        paths = dict(glb=outputs['glb']['path'], context=outputs['loop']['path'], poster=outputs['poster']['path'],
                     geometry=recipe['equipment_contact']['evidence']['geometry']['path'], recipe='recipe.json',
                     manifest='manifest.json')
        members = {}
        for key, path in paths.items():
            asset = files[path]
            start = data.find(asset)
            require(asset and start >= 0, 'Cannot locate a verified curl review member')
            members[key] = dict(start=start, bytes=len(asset), sha256=digest(asset))
    except (BadZipFile, StructError, KeyError, TypeError, AttributeError, IndexError,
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
                wrist_from_palm=palm, watermark=STUDY_WATERMARK if geometry['deformation_pass'] else WATERMARK,
                elbow_fold=witness,
                checks=[
                    f'Six right-hand shaft patches · {"PASS" if geometry["all_six_patches_pass"] else "BLOCKED"}',
                    f'Equipment clearance · {"PASS" if geometry["equipment_clearance_pass"] else "BLOCKED"}',
                    f'Sampled lift and return · {geometry["samples"]} poses',
                    *additional,
                    'Arm skin deformation · ' + ('PASS at sampled poses' if geometry['deformation_pass'] else 'BLOCKED'),
                    'Movement and anatomy · NOT VERIFIED',
                    'Source rights · Pending review',
                ])


def load_review(path, expected):
    """Take one verified snapshot of the selected ZIP for a read-only session."""
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    return browser_review(data, expected), data
