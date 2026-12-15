"""Export and measure a bounded, wrist-mounted right-arm dumbbell diagnostic."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, SCHEMA, fingerprint, verify_file, verify_recipe
from athlete_hand_surface import crossings as skin_crossings
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import unit
from hand_grip_motion import parity_samples
from hand_grip_rig import HandRig, angle_between, solve_wrist
from hand_grip_study import (
    EQUIPMENT, HANDHOLD, PARTS, SkinRegions, append_dumbbell, bounded_surface_gap,
    local_axes, measure, snapshot, verify as verify_grip, write_json,
)
from hand_grip_transport import PalmAttachment, rigid_frame, skin_groups
from hand_lab_export import add
from head_support_validate import convex_components, crossings, equipment_triangles, penetration_depth
from heatsy_gltf import load, save


VARIATION = 'standing-single-arm-dumbbell-supinated-biceps-curl'
PACKET = ROOT / 'reference-library' / 'packets' / (VARIATION + '.md')
GRIP = output_path('named-grip-cycle002-final')
ATHLETE = ROOT / 'outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb'
PINS = {
    ATHLETE: '3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da',
    EQUIPMENT: 'eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d',
    GRIP / 'grip-review-receipt.json': '2dcfa360d3b67cf650ca129f13c118e7aa0dcfd09e02e3202e1dcf6bf59ad714',
    GRIP / 'r-supinated-open.glb': 'c8e9842ec92742f33aa981b2a591014d29ff60ed4f52c8c8818f396aea8f0a67',
    GRIP / 'r-supinated-candidate.glb': 'b230f3611a4d085d249de9a198e2fe4ac15eefb7c05ff37902fd5547016a8346',
}
DURATION_S = 2.
HOLD_S = .125
INTERVALS = 32
FPS = 24
PARITY_TIMES = (0., .21875, .5, .78125, 1., 1.21875, 1.5, 1.78125, 2.)
POSE_TOLERANCE = 1e-5


def run_folder(run):
    if not re.fullmatch(r'curl-[a-z0-9]+(?:-[a-z0-9]+)*', run):
        raise ValueError('Expected a fresh curl-* run name')
    return output_path(run)


def read(path):
    return json.loads(path.read_bytes())


def wrist_mounted_dumbbell(document, binary, implement, implement_binary, wrist_node, wrist_from_equipment):
    """Store one rigid implement under the named skin joint, in joint-local space."""
    if len(document['skins']) != 1 or wrist_node not in document['skins'][0]['joints']:
        raise ValueError('Equipment parent must be a joint of this skin')
    local = np.asarray(wrist_from_equipment, dtype=float)
    if not np.allclose(local, rigid_frame(local), atol=1e-7, rtol=0):
        raise ValueError('Expected a rigid attachment with unit scale')
    binary = append_dumbbell(document, binary, implement, implement_binary, local)
    scene = document['scenes'][document.get('scene', 0)]
    equipment = scene['nodes'].pop()
    document['nodes'][wrist_node].setdefault('children', []).append(equipment)
    return binary


def arc_weights(times):
    ascent = np.minimum(times, DURATION_S - times)
    progress = np.clip((ascent - HOLD_S) / (DURATION_S / 2 - HOLD_S), 0., 1.)
    return progress**3 * (10. + progress * (-15. + 6. * progress))


def hinge_clip(base, binary, node, axis_parent, times, angles):
    seed = Rotation.from_quat(base['nodes'][node]['rotation'])
    track = (Rotation.from_rotvec(np.deg2rad(angles)[:, None] * axis_parent) * seed).as_quat()
    # Match quaternion hemispheres to the standing transform.
    track[track @ seed.as_quat() < 0] *= -1
    base['animations'] = [dict(
        name='Experimental right-arm flexion and return',
        samplers=[dict(input=add(base, binary, times, 'SCALAR'),
                       output=add(base, binary, track, 'VEC4'), interpolation='LINEAR')],
        channels=[dict(sampler=0, target=dict(node=node, path='rotation'))],
    )]
    base['buffers'][0]['byteLength'] = len(binary)
    return track.astype('<f4')


def point(world, node):
    return np.asarray(world[node])[:3, 3]


def subtree(clip, node):
    result, remaining = set(), [node]
    while remaining:
        child = remaining.pop()
        result.add(child)
        remaining.extend(clip.nodes[child].get('children', ()))
    return result


@dataclass
class Setup:
    source: Clip
    skin: dict
    rig: HandRig
    rotations: dict
    setup_metrics: dict
    grip_pose: dict
    attachment: PalmAttachment
    implement: tuple
    geometry: np.ndarray
    inputs: list


def setup():
    inputs = [fingerprint(path) for path in PINS]
    for item in inputs:
        if item['sha256'] != PINS[ROOT / item['path']]:
            raise ValueError('Changed curl diagnostic input ' + item['path'])
    if verify_grip(GRIP.name)['status'] != 'PARTIAL':
        raise ValueError('The archived named grip evidence must verify as PARTIAL')
    source = Clip(*load(ATHLETE))
    data = body(source.gltf, source.blob)
    rig = HandRig.from_skin(source, data, 'R')
    grip_pose = read(GRIP / 'poses.json')['r-supinated']
    if grip_pose['wrist'] != rig.wrist or tuple(grip_pose['arm']) != rig.arm or grip_pose['side'] != 'R':
        raise ValueError('Archived grip targets a different MPFB chain')
    wrist, elbow = (source.by_name[name] for name in (rig.wrist, rig.arm[1]))
    standing = source.world(0.)
    target = solve_wrist(source, standing, rig, grip_pose['wrist_position_target_m'],
                         grip_pose['palm_target_world'], point(standing, elbow))
    if target.status != 'REACHABLE':
        raise ValueError('Archived wrist target became unreachable: ' + target.reason)
    seed = Clip(*load(GRIP / 'r-supinated-candidate.glb'))
    seed_world = seed.world(0.)
    world_wrist = rigid_frame(seed_world[seed.by_name[rig.wrist]])
    if not np.allclose(target.wrist_world, world_wrist, atol=2e-6, rtol=0):
        raise ValueError('Solved wrist differs from the archived attachment')

    # Preserve the observed Handhold pose and its palm-preservation locks.
    # The unloaded corrective basis has no qualified grasp mapping.
    joints = {joint for chain in rig.chains.values() for joint in chain}
    rotations = {**target.rotations, **{name: grip_pose['rotations_xyzw'][name] for name in sorted(joints)}}
    validation = read(GRIP / 'validation.json')
    row = next(item for item in validation['cases'] if item['id'] == 'r-supinated-candidate')
    if row['status'] != 'BLOCKED' or row['technical_pass'] is not False or row['checks']['all_required_patches']:
        raise ValueError('Unexpected archived grip verdict')
    face_ids = row['pads']['palm']['patch_faces']
    skin = body(seed.gltf, seed.blob)
    faces = posed_vertices(skin, seed_world)[skin['tri'][face_ids]]
    areas = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    palm = np.eye(4)
    palm[:3, :3] = world_wrist[:3, :3] @ local_axes(rig)
    palm[:3, 3] = np.average(faces.mean(axis=1), axis=0, weights=areas)
    eq = seed_world[seed.by_name['Dumbbell']]
    attachment = PalmAttachment.bind(world_wrist, palm, eq)
    implement = load(EQUIPMENT)
    geometry = equipment_triangles(*implement)
    np.testing.assert_array_equal(equipment_triangles(seed.gltf, seed.blob), geometry)
    sources = (PACKET, GRIP/'manifest.json', GRIP/'validation.json', GRIP/'poses.json',
               GRIP/'rig-calibration.json', GRIP/'solver-output.json', ATHLETE.parent/'geometry-review.json',
               Path(__file__), *(ROOT/'studio'/name for name in (
                   'hand_grip_rig.py', 'hand_grip_study.py', 'hand_grip_transport.py',
                   'hand_grip_motion_native.py', 'hand_grip_motion_capture.mjs',
                   'hand_capabilities_validate.py', 'head_support_validate.py', 'hand_cycle_validate.py',
                   'athlete_elbow_blend.py', 'athlete_hand_surface.py', 'hand_collision_candidates.py',
                   'hand_elbow_diagnostics.py', 'validate_gltf.mjs', 'hand-capabilities.html',
                   'hand_review_evidence.mjs', 'animation_recipe.py',
               )))
    return Setup(source, data, rig, rotations, target.measurements, grip_pose, attachment, implement,
                 geometry, inputs + [fingerprint(path) for path in sources])


def contact_summary(report):
    return dict(checks=report['checks'], deformation=report['deformation'],
                patches={name: dict(faces=len(row['patch_faces']), ids=row['patch_faces'],
                                    shaft_gap_m=row['closest_shaft']['gap_m'], passed=row['passed'])
                         for name, row in report['pads'].items()},
                equipment={name: dict(depth_m=row['vertex_penetration_m'], vertex=row['deepest_vertex'],
                                      crossings=row['crossings']['proper_triangle_crossing_pairs'])
                           for name, row in report['equipment'].items()})


def sample_motion(clip, skin, setup, times):
    rig = setup.rig
    arm, elbow, twist, wrist = (clip.by_name[name] for name in rig.arm)
    tool = clip.by_name['Dumbbell']
    if (clip.parent.get(tool) != wrist or set(clip.tracks) != {elbow} or
            set(clip.tracks[elbow]) != {'rotation'} or clip.duration != DURATION_S):
        raise ValueError('Decoded clip changed its wrist mount, moving channel or duration')
    moving = subtree(clip, elbow)
    fixed = set(range(len(clip.nodes))) - moving
    regions = SkinRegions(skin, rig)
    rest, tri = skin['attributes']['POSITION'], skin['tri']
    joints = np.asarray(skin['joints'])[skin['attributes']['JOINTS_0']]
    weights = skin['attributes']['WEIGHTS_0']
    _, _, mixed = skin_groups(tri, joints, weights, moving)
    transition = prepare_deformation(rest, tri[mixed], np.ones(len(rest), dtype=bool))
    moves = (np.isin(joints, list(moving)) & (weights > 0)).any(axis=1)
    changed_faces = np.flatnonzero(moves[tri].any(axis=1))
    hand = (np.isin(joints, list(subtree(clip, wrist))) & (weights > 0.)).any(axis=1)
    other_faces = tri[~hand[tri].any(axis=1)]
    parts = sorted(convex_components(setup.geometry), key=lambda part: part['center'][0])
    half = setup.grip_pose['placement']['exposed_half_m']
    sampled_times = sorted(set(times.tolist()) | set(((times[:-1] + times[1:]) / 2).tolist()) | set(PARITY_TIMES))
    start = clip.world(0.)
    start_points = posed_vertices(skin, start)
    measurements, parity, reused = [], [], {}
    for time in sampled_times:
        world = clip.world(time)
        points = posed_vertices(skin, world)
        if (any(world[i] != start[i] for i in fixed) or not np.array_equal(points[~moves], start_points[~moves]) or
                any(clip.local(i, time) != clip.local(i, 0.) for i in (twist, wrist))):
            raise ValueError('A fixed node, non-arm skin vertex or wrist/forearm local rotation moved')
        equipment = np.asarray(world[tool])
        reference = setup.attachment.world_equipment(world[wrist])
        translation_error = float(np.linalg.norm(equipment[:3, 3] - reference[:3, 3]))
        rotation_error = Rotation.from_matrix(reference[:3, :3].T @ equipment[:3, :3]).magnitude()
        wrist_offset = rig.wrist_rest.inv() * Rotation.from_quat(clip.local(wrist, time)[1])
        angles = [point(world, k) for k in (arm, elbow, wrist)]
        bend = np.rad2deg(angle_between(angles[1] - angles[0], angles[2] - angles[1]))
        key = tuple(clip.local(elbow, time)[1])
        if key not in reused:
            hits = skin_crossings(points, tri, regions.weld, [changed_faces])
            contact = contact_summary(measure(points, regions, equipment, parts, half))
            arm_shape = measure_deformation(points, transition)
            local = (points - equipment[:3, 3]) @ equipment[:3, :3]
            other = local[other_faces]
            remote = {name: dict(gap_m=bounded_surface_gap(other, part['triangles']),
                                 depth_m=float(penetration_depth(local[~hand], [part]).max()),
                                 crossings=crossings(other, part['triangles'])['proper_triangle_crossing_pairs'])
                      for name, part in zip(PARTS, parts, strict=True)}
            reused[key] = dict(contact=contact, elbow_transition=arm_shape,
                               body_crossings=len(hits['proper']), margin_crossings=len(hits['margin']),
                               example_crossings=sorted(hits['proper'])[:5], non_gripping_skin=remote)
        row = dict(time_s=time, bend_deg=float(bend), mount_translation_error_m=translation_error,
                   mount_rotation_error_deg=float(np.degrees(rotation_error)),
                   wrist_neutral_error_deg=float(np.degrees(wrist_offset.magnitude())),
                   elbow_m=angles[1].tolist(), wrist_m=angles[2].tolist(),
                   dumbbell_m=equipment[:3, 3].tolist(), **reused[key])
        measurements.append(row)
        if time in PARITY_TIMES:
            parity.append((time, {i:np.asarray(w) for i, w in world.items()}, points))
    end = clip.world(DURATION_S)
    if end != start or not np.array_equal(posed_vertices(skin, end), start_points):
        raise ValueError('The standing pose differs across the loop seam')
    return measurements, parity


def build(run, degrees):
    if not np.isfinite(degrees) or not 0. < degrees <= 30.:
        raise ValueError('Diagnostic elbow offset must be within (0, 30] degrees')
    setup_data = setup()
    source, rig = setup_data.source, setup_data.rig
    folder = run_folder(run)
    folder.mkdir()
    doc = snapshot(source, setup_data.rotations)
    seed = Clip(doc, source.blob)
    arm, elbow, _, wrist = (seed.by_name[name] for name in rig.arm)
    world = seed.world(0.)
    a, b, c = (point(world, i) for i in (arm, elbow, wrist))
    axis = unit(np.cross(b - a, c - b))
    parent = np.asarray(world[seed.parent[elbow]])[:3, :3]
    axis_parent = unit(np.linalg.solve(parent, axis))
    binary = wrist_mounted_dumbbell(doc, source.blob, *setup_data.implement, wrist,
                                    setup_data.attachment.wrist_from_palm @ setup_data.attachment.palm_from_equipment)
    times = np.linspace(0., DURATION_S, INTERVALS + 1, dtype='<f4')
    angles = degrees * arc_weights(times)
    rotations = hinge_clip(doc, binary, elbow, axis_parent, times, angles)
    motion_path = folder/'motion.json'
    write_json(motion_path, dict(
        schema='fms-curl-diagnostic-motion/1', variation=VARIATION, duration_s=DURATION_S,
        motion_kind='synthetic', implementation='MPFB standing pose and named wrist IK; one parent-local elbow hinge',
        scope='bounded lift and return for equipment transport and clearance',
        training_or_performer_input=False, source_rights='pending', technique='pending',
        hand='R', preset=setup_data.grip_pose['preset'], wrist=rig.wrist, joint=rig.arm[1],
        wrist_from_palm=setup_data.attachment.wrist_from_palm.tolist(),
        palm_from_equipment=setup_data.attachment.palm_from_equipment.tolist(),
        wrist_solution=setup_data.setup_metrics, setup_rotations_xyzw={n: list(q) for n, q in setup_data.rotations.items()},
        axis_parent=axis_parent.tolist(), times_s=times.tolist(), offsets_deg=angles.tolist(),
        elbow_quaternions_xyzw=rotations.tolist(), handhold_revision=HANDHOLD, inputs=setup_data.inputs,
    ))
    doc['asset'].setdefault('extras', {})['diagnostic'] = dict(
        variation=VARIATION, motion_sha256=sha(motion_path), public_ready=False)
    path = folder/'wrist-mounted.glb'
    save(path, doc, binary)
    clip = Clip(*load(path))
    skin = body(clip.gltf, clip.blob)
    stored_times, stored_rotations, interpolation = clip.tracks[elbow]['rotation']
    np.testing.assert_array_equal(stored_times, times)
    np.testing.assert_array_equal(stored_rotations, rotations)
    if interpolation != 'LINEAR' or not clip.blob.startswith(source.blob):
        raise ValueError('Unexpected animation interpolation or changed body payload')
    custody = preservation(skin, setup_data.skin)
    np.testing.assert_array_equal(equipment_triangles(clip.gltf, clip.blob), setup_data.geometry)
    rows, parity = sample_motion(clip, skin, setup_data, times)
    start, peak = rows[0], max(rows, key=lambda row: row['bend_deg'])
    shape_pass = all(row['elbow_transition']['passed'] and row['contact']['checks']['deformation'] and
                     row['body_crossings'] == 0 for row in rows)
    grip_pass = all(row['contact']['checks']['equipment_clear'] and row['contact']['checks']['all_required_patches']
                    for row in rows)
    mount_pass = all(row['mount_translation_error_m'] < POSE_TOLERANCE and
                     max(row['mount_rotation_error_deg'], row['wrist_neutral_error_deg']) < .001 for row in rows)
    other_pass = all(part['gap_m'] > 0 and part['depth_m'] <= 1e-6 and part['crossings'] == 0
                     for row in rows for part in row['non_gripping_skin'].values())
    lift = float(np.linalg.norm(np.asarray(peak['dumbbell_m']) - start['dumbbell_m']))
    if not mount_pass or lift < .020 or peak['bend_deg'] <= start['bend_deg'] + 1.:
        raise ValueError('Export did not actually transport the dumbbell on a flexing arm')
    write_json(folder/'geometry.json', dict(
        schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION, glb_sha256=sha(path),
        motion_sha256=sha(motion_path), status='PARTIAL' if grip_pass else 'BLOCKED', custody=custody,
        samples=len(rows), keys=len(times), deformation_pass=shape_pass, contact_pass=grip_pass,
        fixed_body=True, loop_equal=True, wrist_mount_pass=mount_pass, non_gripping_skin_clear=other_pass,
        start_flexion_deg=start['bend_deg'], peak_flexion_deg=peak['bend_deg'], peak_excursion_m=lift,
        scope='Decoded keys, adjacent midpoints and consumer probes of the bounded arc',
        movement='pending', appearance='pending', public_ready=False, measurements=rows,
    ))
    shutil.copyfile(GRIP/'r-supinated-open.glb', folder/'control.glb')
    shutil.copyfile(GRIP/'rig-calibration.json', folder/'rig-calibration.json')
    (folder/'ATTRIBUTION.md').write_bytes((GRIP/'ATTRIBUTION.md').read_bytes() + (
        '\nThe right-arm lift and return uses an independently authored MPFB elbow track and the archived '
        'supinated static candidate. The right wrist transports the catalog dumbbell. The input includes '
        'no captured performer motion or reference imagery. Review of appearance, movement and source rights is pending.\n'
    ).encode())
    shutil.copytree(GRIP/'licenses', folder/'licenses')
    template = next(row for row in read(GRIP/'manifest.json')['cases'] if row['id'] == 'r-supinated-candidate')
    view = {key: template[key] for key in ('focus', 'contextFocus', 'handFrame', 'fingerFocus', 'wristFocus')}
    view.update(contextFocus=(np.asarray(view['contextFocus']) + [0., .13, .04]).tolist(), contextDistance=1.25)
    control = dict(view, id='control', glb='control.glb', sha256=sha(folder/'control.glb'),
                   name='Open hand at the archived shaft placement', notes='Reference pose with measured contact failures.')
    candidate = dict(view, id=path.stem, glb=path.name, sha256=sha(path),
                     name='Bounded right-arm lift and return',
                     animation=dict(duration=DURATION_S, fps=FPS, geometryPassed=shape_pass, reviewView='context'),
                     notes='One wrist-mounted dumbbell. Grip status uses the actual MPFB and implement surfaces. '
                           'Motion and appearance await human review.')
    manifest = folder/'manifest.json'
    write_json(manifest, dict(schema='hand-capabilities/1', cases=[control, candidate], bilateral_allowed=False,
                              cameraDistance=.60, contactDistance=.40, human_approval='PENDING'))
    baseline = Clip(*load(folder/'control.glb'))
    original = body(baseline.gltf, baseline.blob)
    base_world = {i: np.asarray(w) for i, w in baseline.world(0.).items()}
    sample_sets = [(baseline, original, control, [(0., base_world, posed_vertices(original, base_world))]),
                   (clip, skin, candidate, parity)]
    write_json(folder/'parity-samples.json', dict(manifest_sha256=sha(manifest), cases=[
        parity_samples(folder, entry, samples, SimpleNamespace(
            base={'data': data}, eq=asset.by_name['Dumbbell'], equipment_faces=setup_data.geometry))
        for asset, data, entry, samples in sample_sets
    ]))
    for record in setup_data.inputs:
        verify_file(record, ROOT)
    print(f'{run}: {start["bend_deg"]:.3f}–{peak["bend_deg"]:.3f} degrees, '
          f'{lift * 1000:.3f} mm excursion, geometry={shape_pass}, grip={grip_pass}, '
          f'non-gripping clearance={other_pass}', flush=True)
    return 2


def consumer_evidence(folder, cases):
    manifest_hash = sha(folder/'manifest.json')
    expectations = folder/'parity-samples.json'
    samples = read(expectations)
    if (samples['manifest_sha256'] != manifest_hash or
            {case['id']: case['glb_sha256'] for case in samples['cases']} !=
            {case['id']: case['sha256'] for case in cases}):
        raise ValueError('Stale consumer expectations')
    expected = {case['id']: case for case in samples['cases']}
    for case in samples['cases']:
        for sample in case['samples']:
            for file, digest in ((sample['surface'], sample['sha256']),
                                 (sample['equipment_surface'], sample['equipment_sha256'])):
                verify_file(dict(path=file, sha256=digest), folder)
    reports = ['geometry.json', 'motion.json', 'rig-calibration.json']
    for kind, field in (('blender-parity.json', 'equipment_center_m'),
                        ('capture/browser.json', 'equipment_matrix_error')):
        report = read(folder/kind)
        if (report['status'] != 'PASS' or report['manifest_sha256'] != manifest_hash or
                report['samples_sha256'] != sha(expectations) or report['tolerance_m'] != POSE_TOLERANCE or
                sorted(case['id'] for case in report['cases']) != sorted(expected)):
            raise ValueError('Missing or stale consumer report: ' + kind)
        for row in report['cases']:
            target = expected[row['id']]
            times = [item['time'] for item in target['samples']]
            if (row['passed'] is not True or row['glb_sha256'] != target['glb_sha256'] or not times or
                    [item['time'] for item in row['samples']] != times or
                    not all(item['passed'] is True and all(0 <= item[k] < POSE_TOLERANCE
                                for k in ('surface_m', 'equipment_m', 'joint_m', field))
                            for item in row['samples'])):
                raise ValueError('Failed consumer samples: ' + kind)
        reports.append(kind)
    for case in cases:
        verify_file(dict(path=case['glb'], sha256=case['sha256']), folder)
        report = case['glb'] + '.gltf.json'
        record = read(folder/report)
        if record['glb_sha256'] != case['sha256'] or record['status'] != 'PASS' or record['issues']['numErrors'] != 0:
            raise ValueError('Failed or mismatched glTF schema report: ' + report)
        reports.append(report)
    return reports


def write_receipt(path, value):
    try:
        write_json(path, value)
    except FileExistsError:
        if read(path) != value:
            raise ValueError('A different receipt already exists: ' + path.name) from None


def seal(run):
    folder = run_folder(run)
    motion = read(folder/'motion.json')
    for record in motion['inputs']:
        verify_file(record, ROOT)
    if verify_grip(GRIP.name)['status'] != 'PARTIAL':
        raise ValueError('The source grip evidence no longer verifies')
    manifest_path = folder/'manifest.json'
    cases = read(manifest_path)['cases']
    control, candidate = cases
    if (control['id'], candidate['id']) != ('control', 'wrist-mounted'):
        raise ValueError('Expected the fixed control and wrist-mounted clip')
    evidence = consumer_evidence(folder, cases)
    geometry_path = folder/'geometry.json'
    geometry = read(geometry_path)
    baked = read(folder/'capture/browser.json')
    asset, _ = load(folder/candidate['glb'])
    if (geometry['glb_sha256'] != candidate['sha256'] or geometry['motion_sha256'] != sha(folder/'motion.json') or
            asset['asset']['extras']['diagnostic']['motion_sha256'] != geometry['motion_sha256'] or
            geometry['variation'] != VARIATION or geometry['wrist_mount_pass'] is not True or
            candidate['animation']['geometryPassed'] is not geometry['deformation_pass']):
        raise ValueError('Motion, geometry and model evidence disagree')
    video = baked['video']
    if (video['duration'] != DURATION_S or video['fps'] != FPS or video['frames'] != DURATION_S * FPS or
            video['endpoint_images_equal'] is not True or video['decoded_endpoints_equal'] is not True):
        raise ValueError('The recorded loop does not match the diagnostic clock')
    verify_file(dict(path=video['file'], sha256=video['sha256']), folder)
    poster, = [item for item in baked['screenshots'] if item['id'] == candidate['id'] and
               item['time'] == 1. and item['view'] == 'front' and item['pixels'] == 960]
    poster_path = folder/'capture'/poster['file']
    verify_file(dict(path=poster['file'], sha256=poster['sha256']), poster_path.parent)
    receipt_path = folder/'validation.json'
    verdict = 'PARTIAL' if geometry['contact_pass'] else 'BLOCKED'
    if verdict != geometry['status']:
        raise ValueError('Conflicting contact verdict')
    record = dict(schema='hand-capabilities-validation/1', status=verdict, public_ready=False,
                  manifest_sha256=sha(manifest_path), evidence={file: sha(folder/file) for file in evidence},
                  cases=[dict(id=case['id'], glb_sha256=case['sha256'], technical_pass=False,
                              status='BLOCKED') for case in cases])
    rights = {}
    for source in sorted((GRIP/'licenses').iterdir()):
        path = folder/'licenses'/source.name
        if path.read_bytes() != source.read_bytes():
            raise ValueError('Changed archived license: ' + source.name)
        rights[source.stem] = fingerprint(path)
    rights['attribution'] = fingerprint(folder/'ATTRIBUTION.md')
    rights['packet'] = fingerprint(PACKET)
    write_receipt(receipt_path, record)
    recipe = dict(
        schema=SCHEMA, variation_id=VARIATION, rig=dict(id='mpfb-default-163', source=fingerprint(ATHLETE)),
        motion=dict(kind='synthetic', source=fingerprint(folder/'motion.json'), duration_s=DURATION_S),
        equipment_contact=dict(implements={'dumbbell': 1},
                               surfaces=['right palm, thumb and four finger pads to shaft',
                                         'dumbbell heads and shaft to all remaining skin'],
                               coverage='bounded sampled lift and return',
                               status='BLOCKED' if not geometry['contact_pass'] else 'PARTIAL',
                               evidence={'geometry': fingerprint(geometry_path), 'implement': fingerprint(EQUIPMENT)}),
        source_rights=dict(status='pending', motion_license=None, evidence=rights),
        outputs=dict(glb=fingerprint(folder/candidate['glb']), loop=fingerprint(folder/video['file']),
                     poster=fingerprint(poster_path)),
        review=dict(engineering=verdict,
                    scope='Internal right-arm lift and return. Equipment attachment and contact measured.',
                    movement='pending', appearance='pending', public_ready=False,
                    evidence={**{file: fingerprint(folder/file) for file in evidence},
                              'viewer_receipt': fingerprint(receipt_path), 'viewer_manifest': fingerprint(manifest_path)}),
    )
    verify_recipe(recipe, VARIATION)
    write_receipt(folder/'recipe.json', recipe)
    print(json.dumps(dict(status=verdict, recipe=str(folder/'recipe.json'), public_ready=False)))
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seal', action='store_true')
    parser.add_argument('--degrees', type=float, default=16.)
    args = parser.parse_args()
    raise SystemExit(seal(args.run) if args.seal else build(args.run, args.degrees))


if __name__ == '__main__':
    main()
