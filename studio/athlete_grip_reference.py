"""Build and verify two held MPFB dumbbell stations from the reviewed transverse grip."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import re
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (GRIP, VARIATION, consumer_evidence, read, setup)
from athlete_curl_ring import static_control
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_equipment_grip import (RegisteredSurface, ShaftGrip, arm_frames, fit_reference,
                                 mount_for, proper)
from hand_grip_motion import parity_samples
from hand_grip_study import (ATHLETE, EQUIPMENT, HANDHOLD, NOTICE, PINS as GRIP_PINS, PRIOR, REFERENCE,
                             REVIEW_PROFILE, SkinRegions, camera_case, write_json)
from hand_hinge_skin import bake_hinge_surface
from hand_lab_validate import LabClip
from hand_skin_support import HandSkinSupport, posed_world
from hand_thumb_contact import solid_entry_faces
from heatsy_gltf import load, save


PROFILE = 'fms-registered-grip-study/1'
CARRY_VARIATION = 'farmers-carry-two-dumbbells'
CURL = output_path('curl-pad-evening-001-final')
CARRY = ROOT / 'outputs/animation-recipes/carry-morning-verify'

PINS = {
    CURL / 'recipe.json': 'b37a7fbf9ad307d4d449df7b00312510085b0f8608daea9788b449fecb044722',
    CARRY / 'recipe.json': '2d511d70dc2e448a4446f23dee1707395135ce1fda9cb471cdbfa28d625f4dce',
    PRIOR / 'index-candidate.glb': GRIP_PINS[PRIOR / 'index-candidate.glb'],
    PRIOR / 'validation.json': GRIP_PINS[PRIOR / 'validation.json'],
    ATHLETE / 'open-neutral.glb': GRIP_PINS[ATHLETE / 'open-neutral.glb'],
    GRIP / 'solver-input.json': '876a253fd7ca503435c77a1fa8eaf622991558468fcf57a2b7bfdb5baa28a85d',
    GRIP / 'solver-output.json': '88f6f96203afafb509be463931d4e83902c8df0d8c45259f3b9a8e8d13de763e',
    NOTICE: GRIP_PINS[NOTICE],
    REFERENCE / (VARIATION + '.md'): '970a2f80729db97697f0094fec8e9000d46b161a18e3324c6cbda2c4765e9fd0',
    REFERENCE / (CARRY_VARIATION + '.md'): '0a8f668c081095e45255399eae1cdc6f5ac856fd3e00aca909f6c71046e45c8d',
}
CONTACT_FIT = 'geometry.json'
POSITION_TOLERANCE = 1e-5
BLEND_METRES = (-.012, .035)
CASE_IDS = ('control', 'supinated', 'neutral-control', 'neutral')


@dataclass
class Fixture:
    inputs: dict
    donor: RegisteredSurface
    rig: object
    skin: dict
    shaft: ShaftGrip
    support: HandSkinSupport
    regions: SkinRegions
    curl: LabClip
    carry: LabClip


def fixture():
    records = {path.relative_to(ROOT).as_posix(): {'path': path.relative_to(ROOT).as_posix(), 'sha256': digest}
               for path, digest in PINS.items()}
    for item in records.values():
        verify_file(item, ROOT)
    solver = read(GRIP / 'solver-output.json')
    if (solver['revision'] != HANDHOLD or solver['input_sha256'] != PINS[GRIP / 'solver-input.json'] or
            solver['license_sha256'] != PINS[NOTICE]):
        raise ValueError('Handhold source, input or MIT notice attribution disagrees')
    curl_recipe, carry_recipe = (read(folder / 'recipe.json') for folder in (CURL, CARRY))
    verify_recipe(curl_recipe, VARIATION)
    verify_recipe(carry_recipe, CARRY_VARIATION)
    for recipe in (curl_recipe, carry_recipe):
        for item in (recipe['rig']['source'], recipe['motion']['source'], recipe['outputs']['glb']):
            records[item['path']] = item
    for key in ('walk_clip_pack', 'walk_cc0'):
        item = carry_recipe['source_rights']['evidence'][key]
        records[item['path']] = item
    guide = setup()
    asset = Clip(*load(PRIOR / 'index-candidate.glb'))
    historical, = [row for row in read(PRIOR / 'validation.json')['cases'] if row['id'] == 'index-candidate']
    if historical['glb_sha256'] != PINS[PRIOR / 'index-candidate.glb'] or historical['technical_pass'] is not True:
        raise ValueError('The archived six-patch donor is outside the reviewed result')
    data = body(asset.gltf, asset.blob)
    posed = posed_vertices(static_morphed_body(asset.gltf, asset.blob, data), asset.world(0.))
    rest = np.diag([-1., 1., 1., 1.])
    rest[1, 3] = guide.skin['attributes']['POSITION'][:, 1].min() - data['attributes']['POSITION'][:, 1].min()
    donor = RegisteredSurface.bind(asset, data, posed, 'L', guide.skin, 'R', rest)
    shaft = ShaftGrip.from_triangles(guide.geometry)
    shaft.check_mesh(asset, 'Dumbbell')
    equipment = fingerprint(EQUIPMENT)
    records[equipment['path']] = equipment
    for name in ('athlete_grip_reference.py', 'hand_equipment_grip.py', 'hand_grip_rig.py',
                 'hand_skin_support.py', 'hand_transverse_grip.py', 'hand_thumb_contact.py', 'hand_hinge_skin.py',
                 'hand_grip_motion_native.py', 'hand_grip_motion_capture.mjs', 'hand_review_evidence.mjs'):
        item = fingerprint(ROOT / 'studio' / name)
        records[item['path']] = item
    curl = LabClip(ROOT / curl_recipe['outputs']['glb']['path'])
    carry = LabClip(ROOT / carry_recipe['outputs']['glb']['path'])
    for clip in (curl, carry):
        for name in ('tri', 'ibm', 'names', 'joints'):
            np.testing.assert_array_equal(clip.data[name], guide.skin[name], err_msg=f'Different MPFB {name}')
    return Fixture(records, donor, guide.rig, guide.skin, shaft, HandSkinSupport(guide.source, guide.skin),
                   SkinRegions(guide.skin, guide.rig), curl, carry)


def skin_primitive(document):
    index, = [i for i, node in enumerate(document['nodes']) if 'skin' in node]
    mesh = document['meshes'][document['nodes'][index]['mesh']]
    primitive, = mesh['primitives']
    return index, mesh, primitive


def clear_targets(document):
    i, mesh, primitive = skin_primitive(document)
    document['nodes'][i].pop('weights', None)
    mesh.pop('weights', None)
    mesh.setdefault('extras', {}).pop('targetNames', None)
    primitive.pop('targets', None)


def held_document(source, time, equipment):
    doc = static_control(source.clip, time)
    if source.targets:
        _, mesh, _ = skin_primitive(doc)
        mesh['weights'] = [float(np.interp(time, source.times, column)) for column in source.values.T]
    doc['nodes'][source.clip.by_name[equipment]]['name'] = 'Dumbbell'
    return doc


def check_parent(clip, rig, node):
    if clip.parent.get(clip.by_name[node]) != clip.by_name[rig.wrist]:
        raise ValueError('Expected a dumbbell owned by the named anatomical wrist')


def decode_static(document, binary):
    clip = Clip(document, binary)
    skin = body(document, binary)
    static = static_morphed_body(document, binary, skin)
    return clip, clip.world(0.), posed_vertices(static, clip.world(0.))


def capture_case(folder, name, label, preset, document, binary, fx, points):
    path = folder / (name + '.glb')
    save(path, document, binary)
    clip, world, actual = decode_static(*load(path))
    if np.linalg.norm(actual - points, axis=1).max() >= POSITION_TOLERANCE:
        raise ValueError('Held palm or skin differs after decoding')
    item = dict(rig=fx.rig, wrist=SimpleNamespace(wrist_world=proper(world[clip.by_name[fx.rig.wrist]])),
                preset=preset)
    row = camera_case(path, clip.gltf, clip.blob, item, actual)
    row['name'] = label
    row['notes'] = 'Held right hand at the archived wrist station. Technical measurements cover the grip and clearance.'
    parity = SimpleNamespace(base={'data': fx.skin}, eq=clip.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    return row, parity_samples(folder, row, [(0., {i: np.asarray(m) for i, m in world.items()}, actual)], parity)


def solve_hold(fx, control, baseline_world, baseline_points):
    """Keep every wrist and arm transform. Fit the attached tool and held fingers."""
    rig, shaft = fx.rig, fx.shaft
    check_parent(control, rig, 'Dumbbell')
    shaft.check_mesh(control, 'Dumbbell')
    neutral_doc = deepcopy(control.gltf)
    clear_targets(neutral_doc)
    neutral = Clip(neutral_doc, control.blob)
    raw = body(neutral_doc, control.blob)
    if not np.array_equal(raw['ibm'], fx.skin['ibm']):
        raise ValueError('Target station changes grip inverse binds')
    equipment, target, movable, seed, axis_errors = fx.donor.reference_at(
        neutral, baseline_world, rig, raw, baseline_points, shaft, 'Dumbbell', *BLEND_METRES)
    rotated, fit = fit_reference(neutral, raw, rig, target, seed, movable)
    fitted_world = posed_world(neutral, rotated, 0.)
    fitted = posed_vertices(raw, fitted_world)
    original = np.asarray(baseline_world[neutral.by_name['Dumbbell']])
    wrist = np.asarray(baseline_world[neutral.by_name[rig.wrist]])
    fit_scope = fx.support.sides[rig.side].surface
    # Removing the earlier frozen targets is valid only inside this hand.
    difference = np.linalg.norm(target - fitted, axis=1)
    if difference[~fit_scope].max() > 1e-9:
        raise ValueError('Grip transfer extends beyond the calibrated hand and wrist boundary')
    target[~fit_scope | (difference <= 1e-9)] = fitted[~fit_scope | (difference <= 1e-9)]
    active = fit_scope & (np.linalg.norm(target - baseline_points, axis=1) > 1e-9)
    result = shaft.inspect(target, fx.regions, equipment, {}, active)
    patch = result['pads']['palm']['patch_faces']
    attachment = None if not patch else mount_for(rig, wrist, equipment, target, patch, fx.skin['tri'])
    if attachment is None:
        local = np.linalg.solve(wrist, equipment)
    else:
        local = attachment.wrist_from_palm @ attachment.palm_from_equipment
    for node, rotation in rotated.items():
        neutral_doc['nodes'][node]['rotation'] = rotation.tolist()
    tool = neutral_doc['nodes'][neutral.by_name['Dumbbell']]
    tool.update(translation=local[:3, 3].tolist(), rotation=Rotation.from_matrix(local[:3, :3]).as_quat().tolist())
    doc, binary, bake = bake_hinge_surface(neutral_doc, neutral.blob, raw, fitted_world, fitted, target, fx.support)
    skin_primitive(doc)[1]['extras']['targetNames'] = ['RegisteredHeldGrip']
    baseline = shaft.inspect(baseline_points, fx.regions, original, {}, fit_scope)
    return doc, binary, target, active, dict(
        rotations_xyzw={control.nodes[node]['name']: q.tolist() for node, q in rotated.items()},
        wrist_from_equipment=local.tolist(),
        wrist_from_palm=None if attachment is None else attachment.wrist_from_palm.tolist(),
        palm_from_equipment=None if attachment is None else attachment.palm_from_equipment.tolist(),
        shaft_rotation_from_control_deg=float(np.degrees(np.arccos(np.clip(abs(equipment[:3, 0] @ original[:3, 0]), 0., 1.)))),
        shaft_center_shift_from_control_m=float(np.linalg.norm(equipment[:3, 3] - original[:3, 3])),
        pivot_mismatch_before_pose_fit_m=axis_errors, chain_fit=fit, bake=bake,
        expected_patch_faces={name: row['patch_faces'] for name, row in result['pads'].items() if row['passed']},
        before=baseline, preflight=result)


def verify_hold(control, candidate, fx, points, active, fit):
    clip, world, actual = decode_static(*candidate)
    rig, shaft = fx.rig, fx.shaft
    check_parent(clip, rig, 'Dumbbell')
    shaft.check_mesh(clip, 'Dumbbell')
    custody = preservation(body(clip.gltf, clip.blob), body(control.gltf, control.blob))
    scope = fx.support.sides[rig.side].surface
    original = control.world(0.)
    fixed = set(clip.by_name) - fit['rotations_xyzw'].keys() - {'Dumbbell'}
    if any(world[clip.by_name[name]] != original[control.by_name[name]] for name in fixed):
        raise ValueError('A non-grip world transform changed')
    bind = np.linalg.solve(proper(world[clip.by_name[rig.wrist]]), proper(world[clip.by_name['Dumbbell']]))
    if not np.allclose(bind, fit['wrist_from_equipment'], rtol=0, atol=POSITION_TOLERANCE):
        raise ValueError('Rig-relative attachment changed on export')
    baseline = posed_vertices(static_morphed_body(control.gltf, control.blob, body(control.gltf, control.blob)), original)
    change = actual - baseline
    seam = float(np.linalg.norm(change - change[fx.support.first][fx.support.weld], axis=1).max())
    export = float(np.linalg.norm(actual - points, axis=1).max())
    if seam >= POSITION_TOLERANCE or export >= POSITION_TOLERANCE or not np.array_equal(change[~scope], np.zeros_like(change[~scope])):
        raise ValueError(f'Exported grip exceeds seam, surface or isolation limits ({seam}, {export})')
    station = shaft.inspect(actual, fx.regions, world[clip.by_name['Dumbbell']], fit['expected_patch_faces'], active)
    other = {}
    if 'Dumbbell.L' in clip.by_name:
        shaft.check_mesh(clip, 'Dumbbell.L')
        pose = proper(world[clip.by_name['Dumbbell.L']])
        other_local = (actual - pose[:3, 3]) @ pose[:3, :3]
        other = {name: solid_entry_faces(other_local, fx.skin['tri'], part)
                 for name, part in zip(('head-negative', 'shaft', 'head-positive'), shaft.parts, strict=True)}
    passed = station['contact_pass'] and not any(other.values())
    return dict(status='PASS' if passed else 'BLOCKED', contact_pass=passed, custody=custody,
                measure=station, unchanged_wrist=True, maximum_added_seam_m=seam, export_error_m=export,
                other_equipment_entries=other, frames=arm_frames(clip, world, rig))


def attribution(folder):
    rights = {}
    notices = sorted((GRIP / 'licenses').iterdir()) + [CARRY / 'licenses/walk_cc0.txt']
    for source in notices:
        destination = folder / 'licenses' / source.name
        destination.write_bytes(source.read_bytes())
        rights[destination.relative_to(folder).as_posix()] = sha(destination)
    if rights['licenses/HANDHOLD-MIT.txt'] != PINS[NOTICE]:
        raise ValueError('Archived Handhold notice differs from the source pin')
    license_text = (
        '# Registered MPFB dumbbell holds\n\n'
        'MakeHuman/MPFB body assets are CC0. The original asset and offline-tool notices are in licenses/.\n'
        'The Forged Motion Studio catalog dumbbell and project motion are MIT.\n'
        f'The input wrist stations derive from the offline Handhold workflow at {HANDHOLD}. '
        'The held surface comes from the separately reviewed MPFB transverse grip. '
        'This transfer fits the original MPFB bones to that surface. '
        'The complete Handhold MIT notice accompanies the export.\n'
        'The neutral station uses a held frame from the CC0 Mesh2Motion Walk and the project retarget.\n'
        'Movement, anatomy and public release review are pending.\n'
    )
    path = folder / 'ATTRIBUTION.md'
    path.write_text(license_text, encoding='utf8', newline='\n')
    rights[path.name] = sha(path)
    return rights


def build(folder):
    fx = fixture()
    folder.mkdir()
    (folder / 'licenses').mkdir()
    rights = attribution(folder)
    cases, samples, holds = [], [], {}
    for identifier, preset, source, implement in (
        ('supinated', 'SUPINATED_DUMBBELL', fx.curl, 'Dumbbell'),
        ('neutral', 'NEUTRAL_DUMBBELL', fx.carry, 'Dumbbell.R'),
    ):
        base = held_document(source, 0., implement)
        control, world, surface = decode_static(base, source.b)
        label = identifier.capitalize()
        control_id = 'control' if identifier == 'supinated' else 'neutral-control'
        case, parity = capture_case(folder, control_id, label + ' archived control', preset, base, source.b, fx, surface)
        cases.append(case)
        samples.append(parity)
        document, binary, points, active, fit = solve_hold(fx, control, world, surface)
        document['asset'].setdefault('extras', {})['registered_grip'] = dict(profile=PROFILE, station=identifier,
                                                                             source_side='L', target_side=fx.rig.side)
        case, parity = capture_case(folder, identifier, label + ' registered hold', preset, document, binary, fx, points)
        cases.append(case)
        samples.append(parity)
        exact = verify_hold(control, load(folder / case['glb']), fx, points, active, fit)
        holds[identifier] = dict(glb_sha256=case['sha256'], control_sha256=cases[-2]['sha256'], fit=fit, exact=exact)
        print(identifier, exact['status'],
              {key: len(row['patch_faces']) for key, row in exact['measure']['pads'].items()}, flush=True)
    receipt = dict(schema=PROFILE, sources=fx.inputs, rights=rights, handhold_revision=HANDHOLD,
                   source_weld_match=fx.donor.correspondence, rest_mapping=fx.donor.rest_map.tolist(),
                   holds=holds, movement='NOT VERIFIED', approval='PENDING', public_ready=False)
    write_json(folder / CONTACT_FIT, receipt)
    write_json(folder / 'motion.json', dict(scope='Two static poses at the source wrist stations',
                                           sources={name: record for name, record in fx.inputs.items()
                                                    if name.endswith('/motion.json')},
                                           clock='Held at 0.0 seconds', human_approval='PENDING'))
    write_json(folder / 'rig-calibration.json', dict(schema=PROFILE, reference=fx.donor.correspondence,
                                                    frames={key: hold['exact']['frames'] for key, hold in holds.items()}))
    write_json(folder / 'poses.json', {key: dict(wrist_from_equipment=hold['fit']['wrist_from_equipment'],
                                                rotations_xyzw=hold['fit']['rotations_xyzw'])
                                      for key, hold in holds.items()})
    for name in ('solver-input.json', 'solver-output.json'):
        (folder / name).write_bytes((GRIP / name).read_bytes())
    viewer_evidence = {**rights, **{name: sha(folder / name) for name in (
        'solver-input.json', 'solver-output.json', 'rig-calibration.json', 'poses.json', 'motion.json')}}
    write_json(folder / 'manifest.json', dict(schema='hand-capabilities/1', cases=cases, cameraDistance=.36,
                                              review_profile=REVIEW_PROFILE, transfer_profile=PROFILE,
                                              inputs=list(fx.inputs.values()), grip_evidence=viewer_evidence,
                                              rights_files=rights, scope='Two measured right static dumbbell holds',
                                              measure_sha256=sha(folder / CONTACT_FIT)))
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=samples))
    return 0 if all(hold['exact']['contact_pass'] for hold in holds.values()) else 2


def verified_holds(folder):
    path = folder / 'manifest.json'
    manifest, geometry = read(path), read(folder / CONTACT_FIT)
    if (manifest['review_profile'] != REVIEW_PROFILE or manifest['transfer_profile'] != PROFILE or
            geometry['schema'] != PROFILE or
            manifest['measure_sha256'] != sha(folder / CONTACT_FIT) or geometry['handhold_revision'] != HANDHOLD or
            list(geometry['sources'].values()) != manifest['inputs'] or geometry['rights'] != manifest['rights_files'] or
            geometry['public_ready'] is not False or geometry['movement'] != 'NOT VERIFIED'):
        raise ValueError('Registered grip manifest, rights or measured bytes differ')
    for source, digest in PINS.items():
        name = source.relative_to(ROOT).as_posix()
        if geometry['sources'].get(name) != dict(path=name, sha256=digest):
            raise ValueError('Missing registered grip source pin: ' + name)
    for record in manifest['inputs']:
        verify_file(record, ROOT)
    for relative, digest in manifest['grip_evidence'].items():
        verify_file(dict(path=relative, sha256=digest), folder)
    if any(manifest['grip_evidence'].get(name) != digest for name, digest in manifest['rights_files'].items()):
        raise ValueError('The viewer attribution does not match the recorded rights')
    cases = manifest['cases']
    if tuple(row['id'] for row in cases) != CASE_IDS:
        raise ValueError('Expected two paired static hold cases')
    evidence = consumer_evidence(folder, cases)
    decisions = []
    for left, right in zip(cases[::2], cases[1::2], strict=True):
        hold = geometry['holds'][right['id']]
        if hold['glb_sha256'] != right['sha256'] or hold['control_sha256'] != left['sha256']:
            raise ValueError('Geometry and consumer cases do not identify the same GLBs')
        scores = hold['fit']['before']['contact_pass'], hold['exact']['contact_pass']
        for case, passed in zip((left, right), scores, strict=True):
            decisions.append(dict(id=case['id'], glb_sha256=case['sha256'], technical_pass=passed,
                                  status='PASS' if passed else 'BLOCKED'))
    verdict = 'PASS' if all(row['technical_pass'] for row in decisions[1::2]) else 'BLOCKED'
    return dict(
        schema='hand-capabilities-validation/1', status=verdict, public_ready=False,
        manifest_sha256=sha(path), cases=decisions,
        evidence={name: sha(folder / name) for name in evidence})


def seal(folder):
    result = verified_holds(folder)
    path = folder / 'validation.json'
    write_json(path, result)
    write_json(folder / 'grip-review-receipt.json', dict(schema=REVIEW_PROFILE,
                                                        manifest_sha256=result['manifest_sha256'],
                                                        validation_sha256=sha(path)))
    return 0 if result['status'] == 'PASS' else 2


def verify(folder):
    result = verified_holds(folder)
    receipt = read(folder / 'grip-review-receipt.json')
    if (read(folder / 'validation.json') != result or receipt != dict(
            schema=REVIEW_PROFILE, manifest_sha256=result['manifest_sha256'],
            validation_sha256=sha(folder / 'validation.json'))):
        raise ValueError('The registered grip seal does not match the verified evidence')
    print(f'{folder.name}: {result["status"]} for the two static stations', flush=True)
    return 0 if result['status'] == 'PASS' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--seal', action='store_true')
    mode.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if not re.fullmatch(r'registered-grip-[a-z0-9]+(?:-[a-z0-9]+)*', args.run):
        parser.error('Expected a registered-grip-* run name')
    folder = output_path(args.run)
    if args.seal:
        return seal(folder)
    return verify(folder) if args.verify else build(folder)


if __name__ == '__main__':
    raise SystemExit(main())
