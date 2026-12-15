"""Replay the pinned Handhold seeds and export the matched MPFB thumb study."""

import argparse
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_grip_rig import HandRig
from hand_grip_study import (ATHLETE, EQUIPMENT, HANDHOLD, REVIEW_PROFILE, SkinRegions,
                             camera_case, run_path, verify as verify_grip, write_json)
from hand_thumb_contact import BOUNDS_DEG, CONTROLS, RETAIN, FixedShaftThumb, check_contacts
from hand_thumb_relaxation import thumb_web_weights
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import load, save


PARENT = run_path('named-grip-cycle002-final')
PARENT_RECEIPT = '2dcfa360d3b67cf650ca129f13c118e7aa0dcfd09e02e3202e1dcf6bf59ad714'
SCHEMA = 'fms-fixed-shaft-thumb/1'
CASES = ('r-neutral', 'r-supinated', 'l-neutral', 'l-supinated')
SOURCE_FILES = ('studio/hand_thumb_contact.py', 'studio/hand_thumb_contact_study.py',
                'studio/hand_thumb_relaxation.py', 'studio/hand_skin_support.py',
                'studio/hand_index_pad_diagnostics.py', 'studio/athlete_hand_surface.py',
                'studio/hand_collision_candidates.py', 'studio/hand_elbow_diagnostics.py',
                'studio/hand_contact_blender.py', 'studio/validate_gltf.mjs')


def read(path):
    return json.loads(path.read_bytes())


def prior_records():
    receipt = PARENT/'grip-review-receipt.json'
    if sha(receipt) != PARENT_RECEIPT or verify_grip(PARENT.name)['status'] != 'PARTIAL':
        raise ValueError('The exact archived Handhold seeds must verify as PARTIAL')
    manifest = read(PARENT/'manifest.json')
    validation = read(PARENT/'validation.json')
    normal = {row['id']: row for row in validation['cases']}
    inputs = {row['path']: row for row in manifest['inputs']}
    for path in (receipt, PARENT/'manifest.json', PARENT/'validation.json',
                 *(PARENT/name for name in manifest['grip_evidence']),
                 *(PARENT/(case+'-candidate.glb') for case in CASES),
                 *(ROOT/name for name in SOURCE_FILES)):
        row = fingerprint(path)
        inputs[row['path']] = row
    return manifest, normal, list(inputs.values())


def replay(folder, manifest):
    for name, digest in manifest['grip_evidence'].items():
        if not name.startswith('licenses/') and name not in ('solver-input.json', 'rig-calibration.json'):
            continue
        payload = PARENT/name
        if sha(payload) != digest:
            raise ValueError('Changed pinned solver request, calibration or notice: ' + name)
        target = folder/name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(payload.read_bytes())
    subprocess.run(['node', 'studio/handhold_grip.mjs', folder.name], cwd=ROOT, check=True)
    if sha(folder/'solver-output.json') != manifest['grip_evidence']['solver-output.json']:
        raise ValueError('The pinned Handhold solver did not reproduce the guarded seed input')
    note = ('\nThe fixed-shaft thumb study refines the guarded Handhold seeds on the same MPFB rig. '
            'The catalog mesh, shaft transform, wrist and forearm are fixed in every pair. '
            'Three-pad contact is a static engineering result. Appearance, movement and public-use approval remain pending.\n')
    (folder/'ATTRIBUTION.md').write_bytes((PARENT/'ATTRIBUTION.md').read_bytes() + note.encode('utf-8'))


def with_weights(skin, weights):
    return {**skin, 'attributes': {**skin['attributes'], 'WEIGHTS_0': weights}}


def one_side_weights(data, support, rig):
    original = data['attributes']['WEIGHTS_0']
    thumb = np.sum([rig.joint_mass[name] for name in rig.chains['thumb']], axis=0) > 0.
    weights = original.copy()
    weights[thumb] = support[thumb]
    if np.array_equal(weights, original) or not np.array_equal(weights > 0, original > 0):
        raise ValueError('Expected local thumb web support with the same skin influences')
    return weights


def evaluate(path, fit, seed_skin, seed_world, original_points, rotations, weights, triangles):
    document, binary = load(path)
    skin, clip = body(document, binary), Clip(document, binary)
    world = clip.world(0.)
    expected = seed_skin if weights is None else with_weights(seed_skin, weights)
    preservation(skin, expected)
    np.testing.assert_array_equal(equipment_triangles(document, binary), triangles)
    if not binary.startswith(fit.seed.blob):
        raise ValueError('The original binary payload changed')
    for node in world:
        if not rotations or node not in fit.nodes:
            np.testing.assert_array_equal(world[node], seed_world[node])
    points = posed_vertices(skin, world)
    displacement = np.linalg.norm(points - original_points, axis=1)
    if np.any(displacement[~fit.active] != 0.):
        raise ValueError('The fixed body outside the thumb changed')
    metric = check_contacts(points, fit.regions, fit.equipment, fit.parts, fit.half, fit.required, fit.active)
    seed_weights = seed_skin['attributes']['WEIGHTS_0']
    metric['preservation'] = dict(changed_weight_rows=int(np.any(skin['attributes']['WEIGHTS_0'] != seed_weights, axis=1).sum()),
                                  changed_node_rotations=list(rotations), maximum_skin_displacement_m=float(displacement.max()),
                                  outside_thumb_displacement_m=float(displacement[~fit.active].max()),
                                  implement_and_wrist_matrices_identical=True)
    return document, binary, points, metric


def inspect_case(folder, identifier, source_data, rig, weights, components, triangles, baseline, pose, previous):
    asset = PARENT/(identifier+'-candidate.glb')
    seed = Clip(*load(asset))
    seed_skin = body(seed.gltf, seed.blob)
    preservation(seed_skin, source_data)
    world = seed.world(0.)
    equipment = np.asarray(world[seed.by_name['Dumbbell']])
    wrist = np.asarray(world[seed.by_name[rig.wrist]])
    np.testing.assert_array_equal(equipment_triangles(seed.gltf, seed.blob), triangles)
    np.testing.assert_allclose(equipment, pose['world_from_equipment'], rtol=0, atol=1e-7)
    for joint, value in pose['rotations_xyzw'].items():
        np.testing.assert_array_equal(seed.local(seed.by_name[joint], 0.)[1], value)
    if pose['wrist'] != rig.wrist or tuple(pose['arm']) != rig.arm or not np.array_equal(
            seed.local(seed.by_name[rig.wrist], 0.)[1], rig.wrist_rest.as_quat()):
        raise ValueError('The named neutral wrist target does not match this skin')

    regions = SkinRegions(seed_skin, rig)
    required = {name: baseline['pads'][name]['patch_faces'] for name in RETAIN}
    if any(len(ids) < 3 for ids in required.values()):
        raise ValueError('Expected the documented palm and little-finger seed patches')
    fit = FixedShaftThumb(seed, with_weights(seed_skin, weights), regions, components, equipment,
                          pose['placement']['exposed_half_m'], required)
    original_points = posed_vertices(seed_skin, world)
    item = dict(rig=rig, wrist=SimpleNamespace(wrist_world=wrist), preset=pose['preset'])
    cases, measurements = [], []
    trials = []

    def record(path, rotations, weight_override, name, notes):
        gltf, binary, points, metric = evaluate(path, fit, seed_skin, world, original_points, rotations,
                                               weight_override, triangles)
        row = camera_case(path, gltf, binary, item, points)
        for key in ('focus', 'handFrame', 'fingerFocus', 'wristFocus', 'contextFocus', 'contextDistance'):
            np.testing.assert_allclose(row[key] if key != 'handFrame' else list(row[key].values()),
                                       previous[key] if key != 'handFrame' else list(previous[key].values()),
                                       rtol=0, atol=1e-6)
            row[key] = previous[key]
        cases.append({**row, 'name': name, 'notes': notes})
        passed = metric['thumb_refinement_pass'] and metric['checks']['all_required_patches']
        measurements.append(dict(id=path.stem, glb_sha256=row['sha256'], technical_pass=passed,
                                 status='PASS' if passed else 'BLOCKED', **metric))
        return points, metric

    side = 'Right' if rig.side == 'R' else 'Left'
    label = side + ' ' + identifier.split('-')[1]
    control = folder/(identifier+'-open.glb')
    control.write_bytes(asset.read_bytes())
    record(control, {}, None, label + ' guarded Handhold seed',
           'The existing palm and little-finger patches stay in the review. Inspect the thumb at the shaft and head.')

    selected = None
    for degrees, trial in fit.trials():
        trials.append(trial)
        if not trial['promising']:
            continue
        points = fit.posed(degrees) @ equipment[:3, :3].T + equipment[:3, 3]
        preflight = check_contacts(points, regions, equipment, components, fit.half, required, fit.active)
        trial['preflight_checks'] = preflight['checks']
        if preflight['thumb_refinement_pass']:
            selected = degrees
            break

    candidate = folder/(identifier+'-candidate.glb')
    if selected is None:
        candidate.write_bytes(asset.read_bytes())
        record(candidate, {}, None, label + ' blocked refinement', 'The bounded thumb trials failed the measured checks.')
    else:
        rotations = fit.rotations(selected)
        if identifier == 'r-supinated':
            same_pose = folder/(identifier+'-rotation-only.glb')
            save(same_pose, *fit.export(selected, None))
            record(same_pose, rotations, None, label + ' original skin at fitted angles',
                   'The fitted thumb angles are held on the original four-weight skin.')
        save(candidate, *fit.export(selected, weights))
        points, final = record(candidate, rotations, weights, label + ' fitted thumb',
                               'Inspect the palm, thumb pad and little finger. The index, middle and ring remain open.')
        predicted = fit.posed(selected) @ equipment[:3, :3].T + equipment[:3, 3]
        np.testing.assert_allclose(points, predicted, rtol=0, atol=1e-7)
        if not final['thumb_refinement_pass'] or final['checks'] != preflight['checks']:
            raise ValueError('The decoded GLB changed the thumb refinement verdict')
        manifest_pose = dict(degrees=selected.tolist(), axes_cmc_local=fit.axes.tolist(),
                             axes_mcp_ip_local=[axis.tolist() for axis in fit.flexion],
                             rotations_xyzw={name: q.tolist() for name, q in rotations.items()},
                             preserved_seed_face_ids=required)
    print(identifier, 'thumb patch', len(measurements[-1]['pads']['thumb']['patch_faces']),
          'full grip', measurements[-1]['status'], flush=True)
    return cases, measurements, dict(parent=pose, selected=None if selected is None else manifest_pose, trials=trials)


def produce(run):
    folder = run_path(run)
    previous, baseline, inputs = prior_records()
    reference = {row['id']: row for row in previous['cases']}
    poses = read(PARENT/'poses.json')
    source = Clip(*load(ATHLETE/'open-neutral.glb'))
    data = body(source.gltf, source.blob)
    rigs = {side: HandRig.from_skin(source, data, side) for side in ('R', 'L')}
    support = thumb_web_weights(source, data, rigs)
    weights = {side: one_side_weights(data, support, rig) for side, rig in rigs.items()}
    triangles = equipment_triangles(*load(EQUIPMENT))
    components = sorted(convex_components(triangles), key=lambda part: part['center'][0])
    folder.mkdir()
    replay(folder, previous)
    cases, measurements, fitted = [], [], {}
    for identifier in CASES:
        side = identifier[0].upper()
        original = identifier+'-candidate'
        rows, reviews, fitted[identifier] = inspect_case(folder, identifier, data, rigs[side], weights[side],
                                                         components, triangles, baseline[original], poses[identifier],
                                                         reference[original])
        cases.extend(rows)
        measurements.extend(reviews)
    for row in inputs:
        verify_file(row, ROOT)
    pose_file = folder/'poses.json'
    write_json(pose_file, dict(schema=SCHEMA, source=previous['handhold_revision'], source_receipt=PARENT_RECEIPT,
                               control_order=CONTROLS, limits_deg=BOUNDS_DEG, cases=fitted))
    evidence = {name: sha(folder/name) for name in previous['grip_evidence']}
    manifest = folder/'manifest.json'
    write_json(manifest, dict(schema='hand-capabilities/1', cases=cases, cameraDistance=previous['cameraDistance'],
                              contactDistance=previous['contactDistance'], bilateral_allowed=False,
                              source_sample_time_s=0., scope='Fixed-shaft static thumb refinement on four one-hand targets',
                              inputs=inputs, review_profile=REVIEW_PROFILE, grip_evidence=evidence,
                              handhold_revision=HANDHOLD, human_approval='PENDING'))
    validation = folder/'validation.json'
    write_json(validation, dict(schema='hand-capabilities-validation/1', status='PARTIAL', manifest_sha256=sha(manifest),
                                cases=measurements, motion='NOT VERIFIED', human_review='PENDING', public_ready=False))
    write_json(folder/'grip-review-receipt.json', dict(schema=REVIEW_PROFILE, manifest_sha256=sha(manifest),
                                                     validation_sha256=sha(validation)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if not args.verify:
        produce(args.run)
    result = verify_grip(args.run)
    print(json.dumps(result))
    raise SystemExit(2 if result['status'] == 'PARTIAL' else 1)


if __name__ == '__main__':
    main()
