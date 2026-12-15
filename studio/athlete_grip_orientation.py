"""Build and verify one-handed neutral and palm-forward MPFB diagnostic holds."""

import argparse
from copy import deepcopy
import math
from pathlib import Path
import re

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_curl_diagnostic import consumer_evidence, read, write_receipt
from athlete_grip_adapter_study import (BIND, EQUIPMENT, GRIP, PINS, RIGHT, SCHEMA, Station, assets,
                                        measure_case, source_pins, write_attribution)
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, sha
from hand_deformation_lab import unit
from hand_equipment_grip import ShaftGrip
from hand_grip_orientation import PalmRoll
from hand_grip_rig import ANGLE_TOLERANCE_DEG, POSITION_TOLERANCE_M, axial_angle, perpendicular
from hand_grip_study import HANDHOLD, NOTICE, PARTS, REVIEW_PROFILE, write_json
from hand_transverse_grip import CONTACT_BANDS
from head_support_validate import equipment_triangles
from heatsy_gltf import load


PROFILE = 'fms-mpfb-grip-orientation/1'
TOOL = 'Dumbbell'
PRESETS = {'neutral': 'NEUTRAL_DUMBBELL', 'supinated': 'SUPINATED_DUMBBELL'}
HOLDS = tuple(f'{side}-{pose}' for side in ('right', 'left') for pose in PRESETS)
CONTROLS = ('control', *(name + '-control' for name in HOLDS[1:]))
CASE_IDS = tuple(case for pair in zip(CONTROLS, HOLDS, strict=True) for case in pair)
STUDY_FILES = ('poses.json', 'rig-calibration.json', 'motion.json', 'solver-input.json', 'solver-output.json')
QUALITY_SOURCE = {
    'src/core/grasp/quality.ts': '7a2fd7bc39e12a667a38d13fe49534710656db8690e3261dc439b92cc560e116',
    'src/core/grasp/lp.ts': '98cdcb09f2fe2d5ebbf40a55d40344f985bf994534014eb31dcaede18b7a5ce8',
    'package-lock.json': 'ce176e92c8ec4af904d59a192c7b42e432c31e741659bfc4f9904c2d4ef7ce5a',
}
QUALITY_PROBES = tuple((closure, friction) for closure in (0., .00025, .001, .005) for friction in (0., .3, .6))


def study_inputs():
    core = ('athlete_grip_adapter_study.py', 'hand_grip_adapter.py', 'hand_grip_orientation.py',
            'hand_shaft_contact.py', 'handhold_grip_quality.mjs', 'hand_grip_rig.py', 'hand_equipment_grip.py',
            'hand_skin_support.py', 'hand_contact_geometry.py', 'hand_grip_motion_native.py',
            'hand_grip_motion_capture.mjs')
    return [*source_pins(), fingerprint(Path(__file__)), *(fingerprint(ROOT / 'studio' / name) for name in core)]


def single_tool(seed, grip):
    """Drop the unused right tool from the held carry seed without renumbering the rig."""
    other = seed.by_name.get('Dumbbell.R')
    if other is None:
        return seed
    document = deepcopy(seed.gltf)
    node = document['nodes'][other]
    parent = seed.by_name['wrist.R']
    if (grip.rig.side != 'L' or other != len(document['nodes']) - 1 or seed.parent.get(other) != parent or
            set(node) - {'name', 'mesh', 'translation', 'rotation', 'scale'} or
            node['mesh'] != document['nodes'][seed.by_name[TOOL]]['mesh'] or
            any(other in scene['nodes'] for scene in document['scenes']) or
            any(other in skin['joints'] or skin.get('skeleton') == other for skin in document['skins'])):
        raise ValueError('The spare implement is not an isolated final leaf of the held carry seed')
    document['nodes'][parent]['children'].remove(other)
    document['nodes'].pop()
    result = Clip(document, seed.blob)
    grip.check_target(result, TOOL)
    return result


def directions(clip, side):
    world = clip.world(0.)
    right, left = (np.asarray(world[clip.by_name[f'upperarm02.{suffix}']])[:3, 3] for suffix in ('R', 'L'))
    up = np.array([0., 1., 0.])
    lateral = perpendicular(left - right, up)
    return {'neutral': lateral if side == 'R' else -lateral, 'supinated': unit(np.cross(lateral, up))}


def setup_hold(rest, shaft, identifier):
    side, posture = identifier.split('-')
    grip, seed, parents = assets(rest, shaft, Station(identifier, PRESETS[posture], side, 0., None))
    seed = single_tool(seed, grip)
    rail = PalmRoll.from_seed(seed, grip)
    direction = directions(seed, grip.rig.side)[posture]
    angle = rail.angle_for(direction)
    desired = rail.equipment_at(angle)
    reach = grip.place(seed, TOOL, desired)
    if reach.status != 'REACHABLE':
        raise ValueError(f'{identifier}: {reach.reason}; {reach.measurements}')
    return grip, seed, parents, rail, direction, angle, desired, reach


def measure_hold(folder, name, control_id, rest, shaft):
    grip, seed, parents, rail, direction, angle, desired, reach = setup_hold(rest, shaft, name)
    case_data = [measure_case(folder, case, grip, seed, desired, reach, seated)
                 for case, seated in ((control_id, False), (name, True))]
    control, held = case_data
    row = held[2]
    delta = held[3] - control[3]
    support = grip.support
    scope = support.sides[grip.rig.side].surface
    seam = float(np.linalg.norm(delta - delta[support.first][support.weld], axis=1).max())
    palm = np.asarray(row['frames']['palm_normal_world'])
    palm_error = float(abs(np.rad2deg(axial_angle(palm, direction, rail.forearm_axis_world))))
    if np.any(delta[~scope]) or seam >= POSITION_TOLERANCE_M or palm_error >= ANGLE_TOLERANCE_DEG:
        raise ValueError('Held grip altered pinned skin, opened a seam, or missed the requested palm direction')
    row.update(added_seam_m=seam, paired_control=control_id, projected_palm_error_deg=palm_error)
    poses = dict(preset=grip.preset, source=parents, tool_target=desired.tolist(),
                 forearm_axis_world=rail.forearm_axis_world.tolist(), target_palm_world=direction.tolist(),
                 requested_roll_deg=float(np.rad2deg(angle)), reach=reach.measurements,
                 wrist_from_equipment=grip.wrist_from_equipment.tolist(), frozen_digit_xyzw=grip.digit_rotations)
    calibration = dict(side=grip.rig.side, frames=row['frames'], lateral_equipment_faces=shaft.shaft_ids.tolist(),
                       head_planes_m=grip.wall.exposed_x_m,
                       pad_face_ids={key: ids.tolist() for key, ids in grip.regions.pads.items()})
    return case_data, poses, calibration


def build(folder):
    sources = study_inputs()
    rest = Clip(*load(BIND))
    shaft = ShaftGrip.from_triangles(equipment_triangles(*load(EQUIPMENT)))
    folder.mkdir()
    rights = write_attribution(folder)
    cases, samples, measured, poses, calibration = [], [], {}, {}, {}
    for name, control in zip(HOLDS, CONTROLS, strict=True):
        case_data, poses[name], calibration[name] = measure_hold(folder, name, control, rest, shaft)
        for case, sample, row, _ in case_data:
            cases.append(case)
            samples.append(sample)
            measured[case['id']] = row
        print(name, measured[name]['passed'],
              {pad: len(value['patch_faces']) for pad, value in measured[name]['pads'].items()}, flush=True)
    for side in ('right', 'left'):
        neutral, supinated = (poses[f'{side}-{pose}'] for pose in PRESETS)
        for key in ('source', 'forearm_axis_world', 'wrist_from_equipment', 'frozen_digit_xyzw'):
            if neutral[key] != supinated[key]:
                raise ValueError('A change of palm direction changed the source grip or forearm rail')

    for name in ('solver-input.json', 'solver-output.json'):
        (folder / name).write_bytes((GRIP / name).read_bytes())
    write_json(folder / 'poses.json', poses)
    write_json(folder / 'rig-calibration.json', calibration)
    write_json(folder / 'motion.json', dict(profile=PROFILE, scope='Four static holds on two fixed forearm rails',
                                           equipment='One original catalog dumbbell in each GLB',
                                           wrist='original neutral local rotation', inputs=sources))
    write_json(folder / 'geometry.json', dict(
        schema=SCHEMA, profile=PROFILE, cases=measured, rights=rights, handhold_revision=HANDHOLD,
        appearance='PENDING', movement='NOT VERIFIED', human_approval='PENDING', public_ready=False))
    evidence = rights | {name: sha(folder / name) for name in STUDY_FILES}
    write_json(folder / 'manifest.json', dict(
        schema='hand-capabilities/1', review_profile=REVIEW_PROFILE, adapter_profile=PROFILE,
        cases=cases, inputs=sources, rights_files=rights, grip_evidence=evidence, cameraDistance=.36,
        measure_sha256=sha(folder / 'geometry.json')))
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=samples))
    return 0 if all(measured[name]['passed'] for name in HOLDS) else 2


def verify_captures(folder):
    expected = set()
    for case in CASE_IDS:
        views = ('three', 'fingers', 'side')
        if case == 'control':
            views += ('palm', 'wrist', 'dorsal', 'context')
        expected.update((case, view, width) for view in views for width in (320, 960))
    shots = read(folder / 'capture/browser.json')['screenshots']
    observed = {(shot['id'], shot['view'], shot['pixels']) for shot in shots}
    if observed != expected or len(shots) != len(expected):
        raise ValueError('Browser capture must include every matched view at 320 and 960 pixels')
    for shot in shots:
        size = shot['pixels']
        name = f"{shot['id']}-0ms-{shot['view']}-{size}.png"
        geometry = shot['geometry']
        if (shot['file'] != name or shot['time'] != 0 or geometry['width'] != size or geometry['height'] != size
                or geometry['triangles'] <= 0 or not .005 <= geometry['foregroundFraction'] <= 1.):
            raise ValueError('Browser capture does not identify its rendered static frame')
        verify_file(dict(path=name, sha256=shot['sha256']), folder / 'capture')


def verify_quality(quality, geometry, geometry_digest):
    if (quality['schema'] != 'fms-handhold-shaft-wrench/1' or quality['revision'] != HANDHOLD or
            quality['license_sha256'] != PINS[NOTICE] or quality['geometry_sha256'] != geometry_digest or
            quality['real_contact_forces'] != 'NOT VERIFIED' or quality['upstream'] != QUALITY_SOURCE or
            set(quality['cases']) != set(HOLDS)):
        raise ValueError('Handhold wrench evidence does not match the pinned solver or geometry')
    for name in HOLDS:
        scores = quality['cases'][name]
        measured = geometry['cases'][name]
        gravity = -unit(np.asarray(measured['world_from_equipment'])[1, :3])
        probes = tuple((row['closure_assumption_m'], row['friction']) for row in scores['scores'])
        if (scores['glb_sha256'] != measured['glb_sha256'] or probes != QUALITY_PROBES or
                not np.allclose(scores['gravity_in_equipment'], gravity, atol=1e-10, rtol=0.)):
            raise ValueError('Handhold wrench inputs or sensitivity probes differ from the decoded hold')
        for row, (closure, _) in zip(scores['scores'], probes, strict=True):
            pads = [label for label in CONTACT_BANDS if measured['pads'][label]['passed'] and
                    measured['pads'][label]['nearest_sample']['gap_m'] <= closure]
            stable, force, margin = (row[key] for key in ('supports_unit_gravity', 'grip_force_in_weights',
                                                         'directional_robustness'))
            if (row['pads'] != pads or type(stable) is not bool or (stable and not pads) or
                    (force is not None and not (math.isfinite(force) and force > 0.)) or
                    not (math.isfinite(margin) and margin >= 0.)):
                raise ValueError('Handhold score disagrees with its scoped contact witnesses')


def validation(folder):
    manifest = read(folder / 'manifest.json')
    geometry = read(folder / 'geometry.json')
    if (manifest['schema'] != 'hand-capabilities/1' or manifest['review_profile'] != REVIEW_PROFILE or
            manifest['adapter_profile'] != PROFILE or geometry['schema'] != SCHEMA or geometry['profile'] != PROFILE or
            geometry['appearance'] != 'PENDING' or geometry['movement'] != 'NOT VERIFIED' or
            geometry['human_approval'] != 'PENDING' or geometry['public_ready'] is not False or
            geometry['handhold_revision'] != HANDHOLD or manifest['measure_sha256'] != sha(folder / 'geometry.json') or
            manifest['inputs'] != study_inputs()):
        raise ValueError('Orientation study scope, inputs or exact geometry differ')
    notices = {name: digest for name, digest in read(RIGHT / 'manifest.json')['rights_files'].items()
               if name.startswith('licenses/')}
    rights = manifest['rights_files']
    if (notices != {name: digest for name, digest in rights.items() if name.startswith('licenses/')} or
            set(rights) != set(notices) | {'ATTRIBUTION.md'} or rights != geometry['rights'] or
            manifest['grip_evidence'] != rights | {name: sha(folder / name) for name in STUDY_FILES}):
        raise ValueError('Orientation study rights or required members differ')
    for name, digest in rights.items():
        verify_file(dict(path=name, sha256=digest), folder)
    for name in ('solver-input.json', 'solver-output.json'):
        verify_file(dict(path=name, sha256=PINS[GRIP / name]), folder)

    cases = manifest['cases']
    if tuple(case['id'] for case in cases) != CASE_IDS or set(geometry['cases']) != set(CASE_IDS):
        raise ValueError('Orientation study must contain both postures and matched controls for each side')
    result = []
    for case in cases:
        name = case['id']
        measured = geometry['cases'][name]
        held = name in HOLDS
        passed = (all(pad['passed'] for pad in measured['pads'].values()) and
                  all(value for key, value in measured['checks'].items() if key != 'all_required_patches') and
                  min(measured['equipment'][part]['shaft_or_head_surface_gap_m'] for part in (PARTS[0], PARTS[-1])) > 0.)
        if (case['glb'] != name + '.glb' or measured['glb_sha256'] != case['sha256'] or
                measured['seated'] is not held or set(measured['pads']) != set(CONTACT_BANDS) or
                measured['other_equipment_entries'] or measured['passed'] is not passed):
            raise ValueError('Orientation measurement and exact GLB differ')
        result.append(dict(id=name, glb_sha256=case['sha256'], technical_pass=passed,
                           status='PASS' if passed else 'BLOCKED'))
    quality_file = 'handhold-quality.json'
    verify_quality(read(folder / quality_file), geometry, manifest['measure_sha256'])
    reports = consumer_evidence(folder, cases)
    verify_captures(folder)
    passed = all(row['technical_pass'] for row in result if row['id'] in HOLDS)
    return dict(schema='hand-capabilities-validation/1', status='PASS' if passed else 'BLOCKED', public_ready=False,
                cases=result, manifest_sha256=sha(folder / 'manifest.json'),
                evidence={name: sha(folder / name) for name in (*reports, 'poses.json', quality_file)})


def seal(folder, expected=None):
    if expected is not None:
        verify_file(dict(path='manifest.json', sha256=expected), folder)
    result = validation(folder)
    validation_path = folder / 'validation.json'
    receipt_path = folder / 'grip-review-receipt.json'
    if expected is None:
        write_receipt(validation_path, result)
    receipt = dict(schema=REVIEW_PROFILE, manifest_sha256=result['manifest_sha256'],
                   validation_sha256=sha(validation_path))
    if expected is not None:
        if read(validation_path) != result or read(receipt_path) != receipt:
            raise ValueError('Sealed orientation review does not match the checked evidence')
    else:
        write_receipt(receipt_path, receipt)
    print(folder.name, result['status'], result['manifest_sha256'], flush=True)
    return 0 if result['status'] == 'PASS' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--seal', action='store_true')
    mode.add_argument('--verify-sha256')
    args = parser.parse_args()
    if not re.fullmatch(r'grip-adapter-orientation-[a-z0-9]+(?:-[a-z0-9]+)*', args.run):
        parser.error('Use a fresh grip-adapter-orientation-* run name')
    folder = output_path(args.run)
    return seal(folder, args.verify_sha256) if args.seal or args.verify_sha256 else build(folder)


if __name__ == '__main__':
    raise SystemExit(main())
