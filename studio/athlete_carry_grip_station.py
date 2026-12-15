"""Read back two registered neutral dumbbell grips on held MPFB carry poses."""

import argparse
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_curl_ring import static_control
from athlete_grip_reference import (CARRY, CONTACT_FIT, POSITION_TOLERANCE, decode_static, fixture,
                                    read, skin_primitive, solve_hold, verify as verify_hold_source)
from carry_geometry import clearance_lower_bound, expected_pose
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, preservation, sha
from hand_cross_weight import corrected_weights
from hand_equipment_grip import RegisteredSurface, arm_frames, proper
from hand_grip_rig import HandRig
from hand_grip_study import ATHLETE, REVIEW_PROFILE, SkinRegions, camera_case, write_json
from hand_lab_export import add
from hand_mounted_grip import fixed_shape, with_weights
from hand_palm_seat import combine_shape, seat_palm
from hand_reusable_export import sparse
from heatsy_gltf import load, save


PROFILE = 'fms-neutral-carry-stations/1'
RIGHT = output_path('registered-grip-palm-evening-002')
STATIONS = (0., .4)
SIDES = ('L', 'R')
TOOL = {side: 'Dumbbell.' + side for side in SIDES}
# Same four fingerprinted rows as the palm-closure repair, in this export's layout.
WEIGHT_ROWS = np.array([3204, 26598, 26619, 58765])
PINS = {
    CARRY / 'carry.glb': '477b8ad45b1563b1ea0cb88f480c2dc4313fa769a0a8747cfe06be40a93982a2',
    CARRY / 'geometry.json': 'df32fb359a6e0029f88f8889fb3509ac26b53ea598dc234c898d06a8bb2244b2',
    RIGHT / 'neutral.glb': '76d6963fa59c07eaeb5af5ac7bd06f7ec8c702e92a3473cddf7593db5800fbe7',
    RIGHT / CONTACT_FIT: '68a3560662f7d696138b2ed9bd6c6c968763c8f9fd6dbdd491e421637529e74f',
    RIGHT / 'manifest.json': '6371540d9a36008dc5df991119251fb999353845666958afbb8436e28f678ca2',
    RIGHT / 'validation.json': '2f660f73de09a18b59586cb80dc55a4af08c1807dae30fac98d029615f2d2ec0',
}


@dataclass
class HeldGrip:
    rig: HandRig
    fit: dict
    transform: dict
    shape: dict


def pinned_inputs():
    records = {path.relative_to(ROOT).as_posix(): dict(path=path.relative_to(ROOT).as_posix(), sha256=digest)
               for path, digest in PINS.items()}
    for record in records.values():
        verify_file(record, ROOT)
    if verify_hold_source(RIGHT) != 0:
        raise ValueError('The exact seated right grip must pass its source seal')
    return records


def repair_skin(document, binary, skin):
    """Return the matched skin with only the known cross-hand weights reassigned."""
    result, blob = deepcopy(document), bytearray(binary)
    weights = skin['attributes']['WEIGHTS_0'].copy()
    weights[WEIGHT_ROWS] = corrected_weights(skin, vertices=WEIGHT_ROWS)
    skin_primitive(result)[2]['attributes']['WEIGHTS_0'] = add(result, blob, weights, 'VEC4')
    result['buffers'][0]['byteLength'] = len(blob)
    return result, blob, with_weights(skin, weights)


def capture_grip(clip, rig, fit, tool):
    """Keep one calibrated local transform and its fixed position/normal field."""
    node = clip.by_name[tool]
    permitted = {*rig.metacarpals, *(name for chain in rig.chains.values() for name in chain)}
    if (set(fit['rotations_xyzw']) != permitted or clip.parent[node] != clip.by_name[rig.wrist] or
            any(list(clip.local(clip.by_name[name], 0.)[1]) != q for name, q in fit['rotations_xyzw'].items())):
        raise ValueError('Held grip changes the calibrated digit or wrist hierarchy')
    return HeldGrip(rig, fit, {key: clip.nodes[node][key] for key in ('translation', 'rotation')}, fixed_shape(clip))


def grips_for(fx):
    right = Clip(*load(RIGHT / 'neutral.glb'))
    preservation(body(right.gltf, right.blob), fx.carry.data)
    fit = read(RIGHT / CONTACT_FIT)['holds']['neutral']['fit']
    frozen_right = capture_grip(right, fx.rig, fit, 'Dumbbell')

    neutral = Clip(*load(ATHLETE / 'open-neutral.glb'))
    rig = HandRig.from_skin(neutral, fx.skin, 'L')
    regions = SkinRegions(fx.skin, rig)
    original = fx.donor
    rest_map = original.rest_map.copy()
    rest_map[0, 0] = 1.
    donor = RegisteredSurface.bind(original.asset, original.data, original.points, 'L', fx.skin, 'L', rest_map)
    station = replace(fx, rig=rig, donor=donor, regions=regions)

    document = static_control(fx.carry.clip, STATIONS[0])
    document, binary, skin = repair_skin(document, fx.carry.b, fx.carry.data)
    if 'Dumbbell' in fx.carry.clip.by_name:
        raise ValueError('The paired carry must have two distinct implement nodes')
    document['nodes'][fx.carry.clip.by_name[TOOL['L']]]['name'] = 'Dumbbell'
    control, world, points = decode_static(document, binary)
    document, binary, _, _, fit = solve_hold(station, control, world, points)
    left, world, points = decode_static(document, binary)
    if fit['preflight']['contact_pass']:
        seated, _, seating = seat_palm(points, proper(world[left.by_name['Dumbbell']]),
                                       fx.support, regions, fx.shaft, fit['preflight'])
        document, binary, bake = combine_shape(left, skin, world, points, seated, fx.support)
        fit['palm_seating'] = dict(**seating, bake=bake)
    frozen_left = capture_grip(Clip(document, binary), rig, fit, 'Dumbbell')
    return {'L': frozen_left, 'R': frozen_right}, donor.correspondence


def apply_grips(document, binary, skin, grips, support):
    """Append two disjoint sparse corrections, preserving the held body and wrist pose."""
    held, blob, expected = repair_skin(document, binary, skin)
    clip = Clip(held, blob)
    _, mesh, primitive = skin_primitive(held)
    if clip.tracks or primitive.get('targets'):
        raise ValueError('Expected a static carry pose without an earlier corrective')
    primitive['targets'] = []
    mesh['weights'] = []
    names = mesh.setdefault('extras', {})['targetNames'] = []
    attributes = expected['attributes']
    occupied = {key: np.zeros(len(attributes[key]), dtype=bool) for key in ('POSITION', 'NORMAL')}
    for side, grip in grips.items():
        tool, wrist = clip.by_name[TOOL[side]], clip.by_name[grip.rig.wrist]
        if clip.parent.get(tool) != wrist:
            raise ValueError('Dumbbell is attached to a different wrist')
        scope = support.sides[side].surface
        rotation_slots = [expected['names'].index(name) for name in grip.fit['rotations_xyzw']]
        driven = np.any((attributes['WEIGHTS_0'] > 0.) & np.isin(attributes['JOINTS_0'], rotation_slots), axis=1)
        if np.any(driven & ~scope):
            raise ValueError('Digit weights move vertices outside the calibrated hand')
        for name, q in grip.fit['rotations_xyzw'].items():
            held['nodes'][clip.by_name[name]]['rotation'] = q
        held['nodes'][tool].update(grip.transform)
        target = {}
        for key, values in grip.shape.items():
            changed = np.any(values != 0., axis=1)
            if (not np.isfinite(values).all() or np.any(changed & occupied[key]) or
                    (key == 'POSITION' and np.any(changed & ~scope))):
                raise ValueError('Held corrective overlaps or exceeds its calibrated hand')
            occupied[key] |= changed
            target[key] = sparse(held, blob, values)
        primitive['targets'].append(target)
        mesh['weights'].append(1.)
        names.append('RegisteredNeutral.' + side)
    held['buffers'][0]['byteLength'] = len(blob)
    return held, blob, expected


def readback(path, control, fx, grips, expected, held):
    """Check both embedded implements, the complete body and each scoped hand."""
    clip, world, points = decode_static(*load(path))
    old_world = control.world(0.)
    _, _, before = decode_static(control.gltf, control.blob)
    skin = body(clip.gltf, clip.blob)
    custody = preservation(skin, expected)
    if not clip.blob.startswith(control.blob):
        raise ValueError('The diagnostic changed the original binary payload')
    scope = np.logical_or.reduce([fx.support.sides[side].surface for side in SIDES])
    permitted = set() if not held else set(TOOL.values()).union(*(g.fit['rotations_xyzw'] for g in grips.values()))
    if (clip.tracks or clip.parent != control.parent or clip.by_name != control.by_name or
            any(world[node] != old_world[node] for name, node in clip.by_name.items() if name not in permitted) or
            not np.array_equal(points[~scope], before[~scope])):
        raise ValueError('The decoded station changed a held body transform or unrelated skin')
    for name in ('materials', 'textures', 'images'):
        if clip.gltf.get(name) != control.gltf.get(name):
            raise ValueError('The diagnostic changed the original material assets')
    delta = points - before
    seam = float(np.linalg.norm(delta - delta[fx.support.first][fx.support.weld], axis=1).max())
    if seam >= POSITION_TOLERANCE:
        raise ValueError('The diagnostic introduced a welded skin discontinuity')

    legs = np.asarray([name.startswith(('upperleg', 'lowerleg', 'foot.', 'toe')) for name in skin['names']])
    attributes = skin['attributes']
    leg_mass = (legs[attributes['JOINTS_0']] * attributes['WEIGHTS_0']).sum(axis=1)
    leg_faces = skin['tri'][(leg_mass[skin['tri']] > .5).any(axis=1)]
    measures, transforms = {}, {}
    for side, grip in grips.items():
        rig = grip.rig
        shaft = fx.shaft
        tool, wrist = clip.by_name[TOOL[side]], clip.by_name[rig.wrist]
        if clip.parent[tool] != wrist:
            raise ValueError('Decoded implement left the named wrist')
        shaft.check_mesh(clip, TOOL[side])
        equip, wrist_world = proper(world[tool]), proper(world[wrist])
        transforms[side] = equip
        actual_mount = np.linalg.solve(wrist_world, equip)
        expected_mount = grip.fit['wrist_from_equipment'] if held else np.linalg.solve(old_world[wrist], old_world[tool])
        mount_error = float(np.max(abs(actual_mount - expected_mount)))
        local = (points - equip[:3, 3]) @ equip[:3, :3]
        scope = fx.support.sides[side].surface
        required = grip.fit['expected_patch_faces'] if held else {}
        active = scope & np.any(delta != 0., axis=1) if held else scope
        # The saved carry already has a bent ring surface baked into POSITION.
        # The registered grip's strain limits are defined on the original bind.
        result = shaft.inspect(points, SkinRegions(fx.skin, rig), equip, required, active)
        carry_basis_strain = SkinRegions(skin, rig).shape(points)
        clearance = clearance_lower_bound(local[leg_faces], shaft.parts)
        wrist_error = float(np.rad2deg((rig.wrist_rest.inv() * Rotation.from_quat(clip.local(wrist, 0.)[1])).magnitude()))
        inward = float((wrist_world[:3, :3] @ rig.frame['normal'])[0] * (-1 if side == 'L' else 1))
        measures[side] = dict(wrist=rig.wrist, equipment=TOOL[side], wrist_from_equipment=actual_mount.tolist(),
                              mount_error=mount_error, neutral_wrist_error_deg=wrist_error, inward_palm=inward,
                              leg_clearance_lower_bound_m=clearance, geometry=result,
                              posed_carry_basis_comparison=carry_basis_strain,
                              passed=result['contact_pass'] and clearance > 0. and wrist_error < .001 and
                              inward > .8 and mount_error < POSITION_TOLERANCE)
    local_pair = np.linalg.solve(transforms['L'], transforms['R'])
    right_in_left = fx.shaft.faces @ local_pair[:3, :3].T + local_pair[:3, 3]
    separation = clearance_lower_bound(right_in_left, fx.shaft.parts)
    result = dict(glb_sha256=sha(path), custody=custody, maximum_added_seam_m=seam,
                  unrelated_surface_identical=True, unchanged_wrist_and_body_transforms=True, sides=measures,
                  dumbbell_pair_clearance_lower_bound_m=separation,
                  passed=bool(separation > 0. and all(row['passed'] for row in measures.values())))
    return clip, world, points, result


def viewer_case(path, side, clip, world, points, rig, name, held, context):
    item = dict(rig=rig, wrist=SimpleNamespace(wrist_world=proper(world[clip.by_name[rig.wrist]])),
                preset='NEUTRAL_DUMBBELL')
    case = camera_case(path, clip.gltf, clip.blob, item, points)
    case.update(id=f'{name}-{side.lower()}', name=f'{name.replace("-", " ")} · {"Left" if side == "L" else "Right"}',
                contextFocus=context, contextDistance=3.3,
                notes=('Two frozen neutral hand tests. Loaded gait remains blocked on lower-body deformation.' if held else
                       'Matched held control from the saved loaded stride. Both wrist poses are reproduced.'))
    return case


def build(folder):
    inputs = pinned_inputs()
    fx = fixture()
    historical = read(CARRY / 'geometry.json')['cases']['carry']
    if historical['lower_shape_pass'] is not False:
        raise ValueError('Expected the archived loaded-carry deformation veto')
    inputs.update(fx.inputs)
    for path in (Path(__file__), ROOT / 'studio/hand_cross_weight.py', ROOT / 'studio/hand_palm_seat.py'):
        record = fingerprint(path)
        inputs[record['path']] = record
    grips, correspondence = grips_for(fx)
    folder.mkdir()
    shutil.copytree(RIGHT / 'licenses', folder / 'licenses')
    for name in ('solver-input.json', 'solver-output.json'):
        shutil.copyfile(RIGHT / name, folder / name)
    with (folder / 'ATTRIBUTION.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write((RIGHT / 'ATTRIBUTION.md').read_text(encoding='utf-8'))
        stream.write('\nThe bilateral diagnostic holds two source carry frames with two catalog dumbbells. '
                     'Both neutral hands use the registered MPFB surface. The four isolated right-index '
                     'weight rows use the earlier cross-hand repair. Human and public review remain pending.\n')
    rights = {path.relative_to(folder).as_posix(): sha(path) for path in sorted((folder / 'licenses').iterdir())}
    rights['ATTRIBUTION.md'] = sha(folder / 'ATTRIBUTION.md')
    sources = list(inputs.values())
    write_json(folder / 'motion.json', dict(stations_s=STATIONS, gait='BLOCKED', movement='NOT VERIFIED',
                                           carry=fingerprint(CARRY / 'carry.glb')))
    write_json(folder / 'poses.json', {side: {key: data.fit[key] for key in
               ('rotations_xyzw', 'wrist_from_equipment', 'wrist_from_palm', 'palm_from_equipment')}
               for side, data in grips.items()})

    cases, stations, parity, frames = [], [], [], []
    equipment = np.unique(fx.shaft.faces.reshape(-1, 3), axis=0)
    mounts = [SimpleNamespace(name=TOOL[side], rig=grips[side].rig) for side in SIDES]
    for time in STATIONS:
        stamp = f'{round(time * 1000):04d}ms'
        base = static_control(fx.carry.clip, time)
        control, _, control_points = decode_static(base, fx.carry.b)
        context = ((control_points.max(axis=0) + control_points.min(axis=0)) / 2.).tolist()
        edited, blob, expected = apply_grips(base, fx.carry.b, fx.carry.data, grips, fx.support)
        edited['asset'].setdefault('extras', {})['neutral_carry_station'] = dict(profile=PROFILE, source_time_s=time,
                                                                                gait='BLOCKED')
        results, calibration = {}, {}
        for name, doc, binary, skin, transferred in (
            ('control', base, fx.carry.b, fx.carry.data, False), ('paired', edited, blob, expected, True),
        ):
            identifier = name + '-' + stamp
            path = folder / (identifier + '.glb')
            save(path, doc, binary)
            clip, world, points, result = readback(path, control, fx, grips, skin, transferred)
            results[name] = {'glb': path.name, **result}
            calibration[name] = {side: arm_frames(clip, world, grip.rig) for side, grip in grips.items()}
            parity.append(dict(id=identifier, glb=path.name, sha256=result['glb_sha256'],
                               samples=[expected_pose(folder, identifier, 0, 0., points, clip, world, mounts, equipment)]))
            for side in SIDES:
                cases.append(viewer_case(path, side, clip, world, points, grips[side].rig, identifier, transferred, context))
        stations.append(dict(source_time_s=time, **results))
        frames.append(dict(source_time_s=time, **calibration))
        print(stamp, {side: {pad: len(row['patch_faces']) for pad, row in entry['geometry']['pads'].items()}
                      for side, entry in results['paired']['sides'].items()}, results['paired']['passed'], flush=True)

    write_json(folder / 'rig-calibration.json', dict(schema=PROFILE, frames=frames, left_registration=correspondence))
    old = fx.carry.data['attributes']['WEIGHTS_0'][WEIGHT_ROWS]
    new = corrected_weights(fx.carry.data, vertices=WEIGHT_ROWS)
    report = dict(schema=PROFILE, sources=sources, rights=rights, stations=stations,
                  strain_reference=fingerprint(ATHLETE / 'open-neutral.glb'),
                  cross_hand_weights=dict(vertices=WEIGHT_ROWS.tolist(), before=old.tolist(), after=new.tolist()),
                  contact_pass=all(station['paired']['passed'] for station in stations), gait='BLOCKED',
                  movement='NOT VERIFIED', human_approval='PENDING', public_ready=False)
    write_json(folder / 'geometry.json', report)
    plan_cases = [{key: item[key] for key in ('id', 'glb', 'sha256')} for item in parity]
    write_json(folder / 'capture-plan.json', dict(schema=PROFILE, cases=plan_cases,
                                                 equipment={TOOL[side]: grips[side].rig.wrist for side in SIDES}))
    write_json(folder / 'parity-samples.json', dict(plan_sha256=sha(folder / 'capture-plan.json'), cases=parity))
    evidence = {**rights, **{name: sha(folder / name) for name in
                ('rig-calibration.json', 'poses.json', 'solver-input.json', 'solver-output.json', 'motion.json')}}
    manifest = dict(schema='hand-capabilities/1', station_profile=PROFILE, review_profile=REVIEW_PROFILE,
                    cases=cases, cameraDistance=.36, inputs=sources, rights_files=rights, grip_evidence=evidence,
                    measure_sha256=sha(folder / 'geometry.json'), scope='Static paired grip checks. Loaded gait blocked.')
    write_json(folder / 'manifest.json', manifest)
    stamp = sha(folder / 'manifest.json')
    validation = measured_validation(report, manifest, stamp)
    write_json(folder / 'validation.json', validation)
    write_json(folder / 'grip-review-receipt.json', dict(schema=REVIEW_PROFILE, manifest_sha256=stamp,
                                                        validation_sha256=sha(folder / 'validation.json')))
    print(f'{folder.name}: {validation["status"]} for static contacts; manifest SHA-256 {stamp}', flush=True)
    return 0 if report['contact_pass'] else 2


def measured_validation(report, manifest, digest):
    records = {station[name]['glb']: station[name] for station in report['stations'] for name in ('control', 'paired')}
    cases = []
    for item in manifest['cases']:
        readback = records[item['glb']]
        if readback['glb_sha256'] != item['sha256']:
            raise ValueError('The reviewed GLB differs from its measured bytes')
        passed = readback['passed']
        cases.append(dict(id=item['id'], glb_sha256=item['sha256'], technical_pass=passed,
                          status='PASS' if passed else 'BLOCKED'))
    return dict(schema='hand-capabilities-validation/1', manifest_sha256=digest, public_ready=False,
                status='PASS' if report['contact_pass'] else 'BLOCKED', cases=cases,
                evidence={'geometry.json': manifest['measure_sha256'], 'motion.json': manifest['grip_evidence']['motion.json']})


def verify(folder, digest):
    inputs = pinned_inputs()
    verify_file(dict(path='manifest.json', sha256=digest), folder)
    manifest = read(folder / 'manifest.json')
    verify_file(dict(path='geometry.json', sha256=manifest['measure_sha256']), folder)
    report = read(folder / 'geometry.json')
    if (manifest['station_profile'] != PROFILE or report['schema'] != PROFILE or
            report['public_ready'] is not False or report['movement'] != 'NOT VERIFIED' or
            report['gait'] != 'BLOCKED' or report['human_approval'] != 'PENDING' or
            report['rights'] != manifest['rights_files'] or report['sources'] != manifest['inputs'] or
            tuple(row['source_time_s'] for row in report['stations']) != STATIONS or
            not all(record in report['sources'] for record in inputs.values())):
        raise ValueError('Station evidence differs from its pinned scope or sources')
    for record in manifest['inputs']:
        verify_file(record, ROOT)
    for name, digest_expected in manifest['grip_evidence'].items():
        verify_file(dict(path=name, sha256=digest_expected), folder)
    for case in manifest['cases']:
        verify_file(dict(path=case['glb'], sha256=case['sha256']), folder)
    receipt = dict(schema=REVIEW_PROFILE, manifest_sha256=digest,
                   validation_sha256=sha(folder / 'validation.json'))
    if (read(folder / 'validation.json') != measured_validation(report, manifest, digest) or
            read(folder / 'grip-review-receipt.json') != receipt):
        raise ValueError('The measured result differs from the review receipt')
    print(f'{folder.name}: verified static contact={report["contact_pass"]}; loaded gait BLOCKED', flush=True)
    return 0 if report['contact_pass'] else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify-sha256', help='Verify an existing run against its manifest digest')
    args = parser.parse_args()
    if not re.fullmatch(r'carry-neutral-[a-z0-9]+(?:-[a-z0-9]+)*', args.run):
        parser.error('Expected a carry-neutral-* run name')
    folder = output_path(args.run)
    return verify(folder, args.verify_sha256) if args.verify_sha256 else build(folder)


if __name__ == '__main__':
    raise SystemExit(main())
