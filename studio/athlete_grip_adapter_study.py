"""Build new held MPFB dumbbell targets and seal their decoded contact evidence."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import re
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry_grip_station import repair_skin, verify as verify_pair
from athlete_curl_diagnostic import GRIP, consumer_evidence, read, subtree, write_receipt
from athlete_grip_reference import (PINS as STATION_PINS, clear_targets, decode_static,
                                    verify as verify_station)
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, preservation, sha
from hand_deformation_lab import unit
from hand_equipment_grip import ShaftGrip, arm_frames, proper
from hand_grip_adapter import HeldGrip, frame_errors
from hand_grip_motion import parity_samples
from hand_grip_rig import ANGLE_TOLERANCE_DEG, POSITION_TOLERANCE_M, axial_angle
from hand_grip_study import (ATHLETE, EQUIPMENT, HANDHOLD, NOTICE, PARTS, PINS as MODEL_PINS,
                             REVIEW_PROFILE, camera_case, write_json)
from hand_thumb_contact import solid_entry_faces
from head_support_validate import equipment_triangles
from heatsy_gltf import load, save


SCHEMA = 'fms-mpfb-grip-adapter/1'
RIGHT = output_path('registered-grip-palm-evening-002')
PAIR = output_path('carry-neutral-bilateral-evening-005-final')
BIND = ATHLETE / 'open-neutral.glb'
PINS = {
    **{p: MODEL_PINS[p] for p in (BIND, EQUIPMENT, NOTICE)},
    **{p: digest for p, digest in STATION_PINS.items() if p.parent in (GRIP, ROOT / 'reference-library/packets')},
    RIGHT / 'manifest.json': '6371540d9a36008dc5df991119251fb999353845666958afbb8436e28f678ca2',
    RIGHT / 'supinated.glb': '6218f7ff3e3c652e90dfb3f0c80f5380ea6dee74923f8d084ed2187e0b75ec52',
    RIGHT / 'control.glb': 'f9e5e8c948e22b444ff5b06c329be2aaf39c7df318f02c583626d77e61b611df',
    PAIR / 'manifest.json': 'cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585',
    PAIR / 'control-0400ms.glb': 'e1efa51bc7391d1c734cb01668e3fd92d1538e0114510d9212eaa884ca3cce1f',
    PAIR / 'paired-0400ms.glb': '7ea88bbb24d3fe2b3d727833b0b89230585b4e3a352f1b9f47951bb7d28e4ba4',
}


@dataclass(frozen=True)
class Station:
    name: str
    preset: str
    source: str
    orbit_deg: float
    roll_deg: float | None


STATIONS = (
    Station('right-neutral', 'NEUTRAL_DUMBBELL', 'right', -4., None),
    Station('right-supinated', 'SUPINATED_DUMBBELL', 'right', -4., 8.),
    Station('left-carry-neutral', 'NEUTRAL_DUMBBELL', 'left', 4., -5.),
)


def source_pins():
    records = [dict(path=path.relative_to(ROOT).as_posix(), sha256=digest) for path, digest in PINS.items()]
    for record in records:
        verify_file(record, ROOT)
    if verify_station(RIGHT) != 0 or verify_pair(PAIR, PINS[PAIR / 'manifest.json']) != 0:
        raise ValueError('The registered grip source failed review verification')
    return records


def assets(rest, shaft, station):
    is_left = station.source == 'left'
    side, tool = ('L', 'Dumbbell.L') if is_left else ('R', 'Dumbbell')
    held_path = PAIR / 'paired-0400ms.glb' if is_left else RIGHT / 'supinated.glb'
    seed_path = PAIR / 'control-0400ms.glb' if is_left else RIGHT / 'control.glb'
    field = 'RegisteredNeutral.L' if is_left else 'RegisteredHeldGrip'
    donor = Clip(*load(held_path))
    grip = HeldGrip.from_asset(rest, donor, tool, side, station.preset, field, shaft)
    document, binary = load(seed_path)
    # Both matched diagnostic exports start with the same uncorrected held seed.
    clear_targets(document)
    if is_left:
        document, binary, _ = repair_skin(document, binary, body(document, binary))
        next(node for node in document['nodes'] if node.get('name') == tool)['name'] = 'Dumbbell'
    return grip, Clip(document, binary), dict(seed=fingerprint(seed_path), reference=fingerprint(held_path), field=field)


def target(seed, grip, station):
    frames = seed.world(0.)
    shoulder, elbow, _, wrist = (proper(frames[seed.by_name[name]]) for name in grip.rig.arm)
    rotation = Rotation.from_rotvec(np.deg2rad(station.orbit_deg) * np.array([0., 0., 1.]))
    desired = np.eye(4)
    desired[:3, 3] = shoulder[:3, 3] + rotation.apply(wrist[:3, 3] - shoulder[:3, 3])
    desired[:3, :3] = rotation.as_matrix() @ wrist[:3, :3]
    axis = rotation.apply(unit(wrist[:3, 3] - elbow[:3, 3]))
    roll = station.roll_deg
    if roll is None:
        normal = desired[:3, :3] @ grip.rig.frame['normal']
        roll = float(np.rad2deg(axial_angle(normal, [1., 0., 0.], axis)))
    desired[:3, :3] = Rotation.from_rotvec(np.deg2rad(roll) * axis).as_matrix() @ desired[:3, :3]
    return proper(desired @ grip.wrist_from_equipment), dict(orbit_deg=station.orbit_deg, roll_deg=roll)


def measure_case(folder, name, grip, seed, desired, solution, seated):
    path = folder / (name + '.glb')
    save(path, *grip.export(seed, 'Dumbbell', solution, seated=seated))
    clip, world, points = decode_static(*load(path))
    grip.check_target(clip, 'Dumbbell')
    rig, shaft = grip.rig, grip.shaft
    tool, wrist = (clip.by_name[key] for key in ('Dumbbell', rig.wrist))
    tool_pose = proper(world[tool])
    error, orientation = frame_errors(tool_pose, desired)
    before = seed.world(0.)
    moved = subtree(seed, seed.by_name[rig.arm[0]])
    skin = body(clip.gltf, clip.blob)
    preserved = preservation(skin, grip.skin)
    if (clip.parent != seed.parent or clip.by_name != seed.by_name or clip.tracks or
            clip.local(wrist, 0.) != seed.local(wrist, 0.) or
            any(world[i] != before[i] for i in set(world) - moved) or not clip.blob.startswith(seed.blob) or
            any(clip.gltf.get(key) != seed.gltf.get(key) for key in ('materials', 'textures', 'images', 'samplers')) or
            error >= POSITION_TOLERANCE_M or orientation >= ANGLE_TOLERANCE_DEG):
        raise ValueError('Decoded export changed the source or missed the exact tool target')
    attrs = skin['attributes']
    influence = np.isin(np.asarray(skin['joints'])[attrs['JOINTS_0']], list(moved)) & (attrs['WEIGHTS_0'] > 0.)
    scope = grip.support.sides[rig.side].surface
    _, _, seed_points = decode_static(seed.gltf, seed.blob)
    unaffected = ~(scope | influence.any(axis=1))
    if not np.array_equal(points[unaffected], seed_points[unaffected]):
        raise ValueError('Grip moved skin outside the selected arm and hand')

    pads = grip.wall.pads(points, grip.regions, tool_pose)
    guard = shaft.inspect(points, grip.regions, tool_pose, {}, scope)
    other_clear = {}
    for key in ('Dumbbell.L', 'Dumbbell.R'):
        if key in clip.by_name:
            shaft.check_mesh(clip, key)
            pose = proper(world[clip.by_name[key]])
            local = (points - pose[:3, 3]) @ pose[:3, :3]
            other_clear[key] = {part: solid_entry_faces(local, skin['tri'], piece)
                                for part, piece in zip(PARTS, shaft.parts, strict=True)}
    passed = (all(row['passed'] for row in pads.values()) and guard['thumb_refinement_pass'] and
              min(guard['equipment'][key]['shaft_or_head_surface_gap_m'] for key in (PARTS[0], PARTS[-1])) > 0. and
              not any(entries for record in other_clear.values() for entries in record.values()))
    item = dict(rig=rig, wrist=SimpleNamespace(wrist_world=proper(world[wrist])), preset=grip.preset)
    entry = camera_case(path, clip.gltf, clip.blob, item, points)
    entry['notes'] = 'Held tool target. Measured scope covers the hand, wrist, and equipment clearance.'
    parity = SimpleNamespace(base={'data': skin}, eq=tool, equipment_faces=shaft.faces)
    sample = parity_samples(folder, entry, [(0., {i: np.asarray(m) for i, m in world.items()}, points)], parity)
    result = dict(glb_sha256=entry['sha256'], seated=seated, passed=passed, pads=pads,
                  equipment=guard['equipment'], checks=guard['checks'], strain=guard['deformation'],
                  incident_body_crossings=guard['incident_body_crossings'], other_equipment_entries=other_clear,
                  frames=arm_frames(clip, world, rig), world_from_equipment=tool_pose.tolist(),
                  tool_position_error_m=error, tool_orientation_error_deg=orientation,
                  unrelated_vertices_preserved=int(unaffected.sum()), custody=preserved)
    return entry, sample, result, points


def write_attribution(folder):
    rights = {}
    (folder / 'licenses').mkdir()
    archived = read(RIGHT / 'manifest.json')['rights_files']
    for name, digest in archived.items():
        if name.startswith('licenses/'):
            verify_file(dict(path=name, sha256=digest), RIGHT)
            (folder / name).write_bytes((RIGHT / name).read_bytes())
            rights[name] = digest
    if rights['licenses/HANDHOLD-MIT.txt'] != PINS[NOTICE]:
        raise ValueError('Copied Handhold MIT notice is not the pinned notice')
    path = folder / 'ATTRIBUTION.md'
    path.write_text(
        '# MPFB held dumbbell targets\n\n'
        'The athlete uses MakeHuman/MPFB CC0 assets. The catalog dumbbell is MIT. '
        'The left arm seed is a held frame of the project retarget of the CC0 Mesh2Motion Walk.\n\n'
        f'The registered station evidence records Handhold revision `{HANDHOLD}` under the MIT license. '
        'The current offline Handhold wrench check uses the decoded shaft points and their face normals. '
        'The original Handhold pose inputs and outputs accompany this study as source evidence. '
        'See licenses/HANDHOLD-MIT.txt.\n\n'
        'Human movement, appearance and redistribution review are pending.\n', encoding='utf-8', newline='\n')
    rights[path.name] = sha(path)
    return rights


def build(folder):
    inputs = source_pins()
    local_sources = ('athlete_grip_adapter_study.py', 'hand_grip_adapter.py', 'hand_shaft_contact.py',
                     'handhold_grip_quality.mjs', 'hand_grip_rig.py', 'hand_equipment_grip.py', 'hand_skin_support.py',
                     'hand_contact_geometry.py', 'hand_grip_motion_native.py', 'hand_grip_motion_capture.mjs')
    inputs += [fingerprint(ROOT / 'studio' / name) for name in local_sources]
    rest = Clip(*load(BIND))
    shaft = ShaftGrip.from_triangles(equipment_triangles(*load(EQUIPMENT)))
    folder.mkdir()
    rights = write_attribution(folder)
    cases, samples, measurements, poses, calibration = [], [], {}, {}, {}
    for spec in STATIONS:
        grip, seed, parents = assets(rest, shaft, spec)
        desired, adjustment = target(seed, grip, spec)
        solution = grip.place(seed, 'Dumbbell', desired)
        if solution.status != 'REACHABLE':
            raise ValueError(f'{spec.name}: {solution.reason}; {solution.measurements}')
        far = desired.copy()
        far[:3, 3] += [0., -.3, 0.]
        refused = grip.place(seed, 'Dumbbell', far)
        if refused.status != 'UNREACHABLE' or refused.rotations:
            raise ValueError('Out-of-reach station returned a pose')
        control_id = 'control' if not cases else spec.name + '-control'
        for name, seated in ((control_id, False), (spec.name, True)):
            case, sample, row, points = measure_case(folder, name, grip, seed, desired, solution, seated)
            cases.append(case)
            samples.append(sample)
            measurements[name] = row
            if not seated:
                before = points
                continue
            change = points - before
            surface = grip.support.sides[grip.rig.side].surface
            seam = float(np.linalg.norm(change - change[grip.support.first][grip.support.weld], axis=1).max())
            if np.any(change[~surface]) or seam >= POSITION_TOLERANCE_M:
                raise ValueError('Frozen grip changed unrelated skin or separated a welded seam')
            row['added_seam_m'] = seam
            row['paired_control'] = control_id
            print(name, row['passed'], [len(pad['patch_faces']) for pad in row['pads'].values()], flush=True)
        poses[spec.name] = dict(preset=spec.preset, source=parents, target=desired.tolist(), adjustment=adjustment,
                                reach=solution.measurements, rejected_target=refused.measurements,
                                wrist_from_equipment=grip.wrist_from_equipment.tolist(),
                                arm_xyzw={key: value.tolist() for key, value in solution.rotations.items()},
                                frozen_digit_xyzw=grip.digit_rotations)
        calibration[spec.name] = dict(side=grip.rig.side, frames=row['frames'],
                                      pad_face_ids={key: ids.tolist() for key, ids in grip.regions.pads.items()},
                                      lateral_equipment_faces=shaft.shaft_ids.tolist(), head_planes_m=grip.wall.exposed_x_m)

    geometry = dict(schema=SCHEMA, frame='Equipment-local metres and outward triangle normals',
                    cases=measurements, rights=rights, handhold_revision=HANDHOLD, movement='NOT VERIFIED',
                    human_approval='PENDING', public_ready=False)
    write_json(folder / 'geometry.json', geometry)
    write_json(folder / 'poses.json', poses)
    write_json(folder / 'motion.json', dict(scope='Three single-frame targets. Static contacts only.', inputs=inputs,
                                           presets=dict(RELAXED_OPEN='Separate unloaded wrist evidence',
                                                        HIGH_BAR_SUPPORT='NOT VERIFIED')))
    write_json(folder / 'rig-calibration.json', calibration)
    for name in ('solver-input.json', 'solver-output.json'):
        (folder / name).write_bytes((GRIP / name).read_bytes())
    evidence = {**rights, **{name: sha(folder / name) for name in ('solver-input.json', 'solver-output.json',
                                                                 'motion.json', 'rig-calibration.json', 'poses.json')}}
    write_json(folder / 'manifest.json', dict(schema='hand-capabilities/1', review_profile=REVIEW_PROFILE,
                                              adapter_profile=SCHEMA, cases=cases, cameraDistance=.36,
                                              inputs=inputs, rights_files=rights, grip_evidence=evidence,
                                              measure_sha256=sha(folder / 'geometry.json')))
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=samples))
    return 0 if all(row['passed'] for row in measurements.values() if row['seated']) else 2


def validation(folder):
    pins = source_pins()
    manifest = read(folder / 'manifest.json')
    geometry = read(folder / 'geometry.json')
    if (manifest['adapter_profile'] != SCHEMA or manifest['review_profile'] != REVIEW_PROFILE or
            geometry['schema'] != SCHEMA or geometry['public_ready'] is not False or geometry['movement'] != 'NOT VERIFIED' or
            geometry['human_approval'] != 'PENDING' or geometry['handhold_revision'] != HANDHOLD or
            geometry['rights'] != manifest['rights_files'] or manifest['measure_sha256'] != sha(folder / 'geometry.json') or
            any(row not in manifest['inputs'] for row in pins)):
        raise ValueError('Grip study scope, source pins or exact measures differ')
    for row in manifest['inputs']:
        verify_file(row, ROOT)
    for name, digest in manifest['grip_evidence'].items():
        verify_file(dict(path=name, sha256=digest), folder)
    for name in ('solver-input.json', 'solver-output.json'):
        verify_file(dict(path=name, sha256=PINS[GRIP / name]), folder)
    for name, digest in manifest['rights_files'].items():
        if manifest['grip_evidence'].get(name) != digest:
            raise ValueError('The viewer evidence does not retain the required rights notices')
    verify_file(dict(path='licenses/HANDHOLD-MIT.txt', sha256=PINS[NOTICE]), folder)
    cases = manifest['cases']
    expected_cases = tuple(case for i, spec in enumerate(STATIONS)
                           for case in ('control' if i == 0 else spec.name + '-control', spec.name))
    if tuple(case['id'] for case in cases) != expected_cases or set(geometry['cases']) != set(expected_cases):
        raise ValueError('The expected control and reached grip cases differ')
    consumer_files = consumer_evidence(folder, cases)
    quality_file = 'handhold-quality.json'
    quality = read(folder / quality_file)
    held_assets = {spec.name: geometry['cases'][spec.name]['glb_sha256'] for spec in STATIONS}
    if (quality['schema'] != 'fms-handhold-shaft-wrench/1' or quality['revision'] != HANDHOLD or
            quality['license_sha256'] != PINS[NOTICE] or quality['geometry_sha256'] != manifest['measure_sha256'] or
            quality['real_contact_forces'] != 'NOT VERIFIED' or
            {name: row['glb_sha256'] for name, row in quality['cases'].items()} != held_assets):
        raise ValueError('The pinned Handhold check does not match the decoded shaft contacts')
    result = []
    for case in cases:
        measured = geometry['cases'][case['id']]
        if measured['glb_sha256'] != case['sha256']:
            raise ValueError('Measured case and reviewed GLB differ')
        passed = measured['passed']
        result.append(dict(id=case['id'], glb_sha256=case['sha256'], technical_pass=passed,
                           status='PASS' if passed else 'BLOCKED'))
    held_pass = all(entry['technical_pass'] for entry in result if entry['id'] in held_assets)
    return dict(schema='hand-capabilities-validation/1', status='PASS' if held_pass else 'BLOCKED', public_ready=False,
                manifest_sha256=sha(folder / 'manifest.json'), cases=result,
                evidence={name: sha(folder / name) for name in (*consumer_files, 'poses.json', quality_file)})


def seal(folder, expected):
    if expected:
        verify_file(dict(path='manifest.json', sha256=expected), folder)
    result = validation(folder)
    path = folder / 'validation.json'
    if not expected:
        write_receipt(path, result)
    receipt = dict(schema=REVIEW_PROFILE, manifest_sha256=result['manifest_sha256'], validation_sha256=sha(path))
    review = folder / 'grip-review-receipt.json'
    if expected and (read(path) != result or read(review) != receipt):
        raise ValueError('Held grip receipt differs from its verified measurements')
    if not expected:
        write_receipt(review, receipt)
    print(folder.name, result['status'], result['manifest_sha256'], flush=True)
    return 0 if result['status'] == 'PASS' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--seal', action='store_true')
    mode.add_argument('--verify-sha256')
    args = parser.parse_args()
    if not re.fullmatch(r'grip-adapter-[a-z0-9]+(?:-[a-z0-9]+)*', args.run):
        parser.error('Expected a grip-adapter-* run name')
    folder = output_path(args.run)
    return seal(folder, args.verify_sha256) if args.seal or args.verify_sha256 else build(folder)


if __name__ == '__main__':
    raise SystemExit(main())
