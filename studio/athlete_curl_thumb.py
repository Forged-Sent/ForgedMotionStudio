"""Transport a verified static MPFB thumb refinement through the pinned curl diagnostic."""

import argparse
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_curl_diagnostic import read, run_folder, sample_motion, seal, setup
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_grip_motion import parity_samples
from hand_grip_study import PARTS, run_path, verify as verify_grip, write_json
from hand_lab_export import add
from hand_thumb_contact import retained_faces, solid_entry_faces
from hand_thumb_contact_study import SCHEMA, with_weights
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import load, save


PARENT = run_folder('curl-cycle004')
PINS = {
    'wrist-mounted.glb': 'd21989c54b5e4d355c7b393c49592e605c0f0d0f5d8761ac385739bc7acafb7d',
    'control.glb': 'c8e9842ec92742f33aa981b2a591014d29ff60ed4f52c8c8818f396aea8f0a67',
    'manifest.json': '903274a16236050ac4634e1627075e8ba2e3023604266f27e26695afca54007c',
    'motion.json': '2c69369949fcb77635485766530ed113c7ef162bf5f5a0efefdb9335a092137c',
    'geometry.json': '9831734d9e56e642a91789bb6f8107476ebc1b79068965d3e03882a6d8c5a1c1',
    'validation.json': 'ccb82b00f8c3d7cb46f482064e68dec8178abdc5856571f2a70cb378ef9854e0',
}
TARGET = 'r-supinated-candidate'
CONTACTS = ('palm', 'thumb', 'little')


def refinement(run):
    folder = run_path(run)
    if verify_grip(run)['status'] != 'PARTIAL':
        raise ValueError('The fixed-shaft grip input does not verify')
    fits = read(folder/'poses.json')
    if fits['schema'] != SCHEMA:
        raise ValueError('Expected the MPFB fixed-shaft thumb pose schema')
    pose = fits['cases']['r-supinated']['selected']
    validation = read(folder/'validation.json')
    (row,) = [item for item in validation['cases'] if item['id'] == TARGET]
    if pose is None or row['thumb_refinement_pass'] is not True or row['technical_pass'] is not False:
        raise ValueError('Only the partial grip with qualified palm, thumb and little finger can be transported')
    path = folder/(TARGET+'.glb')
    return folder, Clip(*load(path)), pose, {key: row['pads'][key]['patch_faces'] for key in CONTACTS}


def transplant(document, binary, original, rig, fitted, pose):
    """Append the fixed thumb weights without touching the existing elbow track."""
    original_skin = body(original.gltf, original.blob)
    fitted_skin = body(fitted.gltf, fitted.blob)
    weights = original_skin['attributes']['WEIGHTS_0']
    values = fitted_skin['attributes']['WEIGHTS_0']
    preservation(original_skin, with_weights(fitted_skin, weights))
    thumb = rig.chains['thumb']
    # Only the thumb-support rows from the static export are eligible. Keep the
    # independent elbow weight adjustment and every other original skin row.
    active = np.sum([rig.joint_mass[name] for name in thumb], axis=0) > 0.
    if set(pose['rotations_xyzw']) != set(thumb):
        raise ValueError('Wrong fixed thumb joint set')
    candidate_weights = weights.copy()
    candidate_weights[active] = values[active]
    if np.array_equal(weights, candidate_weights) or not np.array_equal(weights > 0., candidate_weights > 0.):
        raise ValueError('Missing thumb support or changed joint influences')
    for name in thumb:
        node = original.by_name[name]
        if node in original.tracks or fitted.local(fitted.by_name[name], 0.)[1] != tuple(pose['rotations_xyzw'][name]):
            raise ValueError('Expected the exact static thumb rotation and no thumb animation')
        document['nodes'][node]['rotation'] = pose['rotations_xyzw'][name]
    (body_node,) = [node for node in document['nodes'] if 'skin' in node]
    (primitive,) = document['meshes'][body_node['mesh']]['primitives']
    primitive['attributes']['WEIGHTS_0'] = add(document, binary, candidate_weights, 'VEC4')
    return candidate_weights, active


def audit_samples(rows, clip, skin, original, setup_data, active, required):
    parts = sorted(convex_components(setup_data.geometry), key=lambda item: item['center'][0])
    tool = clip.by_name['Dumbbell']
    elbow = clip.by_name[setup_data.rig.arm[1]]
    thumb = {clip.by_name[name] for name in setup_data.rig.chains['thumb']}
    old_skin = body(original.gltf, original.blob)
    exact = {}
    for row in rows:
        time = row['time_s']
        world = clip.world(time)
        old = original.world(time)
        if any(world[node] != old[node] for node in world if node not in thumb):
            raise ValueError('Non-thumb skeleton or dumbbell path changed')
        key = tuple(clip.local(elbow, time)[1])
        if key not in exact:
            points = posed_vertices(skin, world)
            before = posed_vertices(old_skin, old)
            if not np.array_equal(points[~active], before[~active]):
                raise ValueError('Thumb refinement moved other skin during the arc')
            equipment = np.asarray(world[tool])
            local = (points - equipment[:3, 3]) @ equipment[:3, :3]
            entries = {name: solid_entry_faces(local, skin['tri'], part)
                       for name, part in zip(PARTS, parts, strict=True)}
            patches = {name: dict(patch_faces=row['contact']['patches'][name]['ids']) for name in CONTACTS}
            losses = retained_faces(required, patches)
            passed = not any(entries.values()) and not any(losses.values()) and row['contact']['checks']['equipment_clear']
            exact[key] = dict(solid_entries=entries, lost_static_faces=losses, passed=passed)
        row['transported_contacts'] = exact[key]
    return all(row['transported_contacts']['passed'] for row in rows)


def build(run, grip_run):
    folder = run_folder(run)
    grip, fitted, pose, required = refinement(grip_run)
    inputs = [fingerprint(PARENT/name) for name in PINS]
    if any(PINS[Path(row['path']).name] != row['sha256'] for row in inputs):
        raise ValueError('The archived two-second motion changed')
    inputs.extend(fingerprint(path) for path in (Path(__file__), grip/'manifest.json', grip/'validation.json',
                                                 grip/'grip-review-receipt.json', grip/'poses.json', grip/(TARGET+'.glb')))
    setup_data = setup()
    original = Clip(*load(PARENT/'wrist-mounted.glb'))
    document, blob = load(PARENT/'wrist-mounted.glb')
    binary = bytearray(blob)
    weights, active = transplant(document, binary, original, setup_data.rig, fitted, pose)
    folder.mkdir()
    motion = read(PARENT/'motion.json')
    motion['inputs'] += inputs
    motion['setup_rotations_xyzw'].update(pose['rotations_xyzw'])
    motion['thumb_refinement'] = dict(side='R', source=fingerprint(grip/'poses.json'), patch_faces=required)
    write_json(folder/'motion.json', motion)
    document['asset']['extras']['diagnostic']['motion_sha256'] = sha(folder/'motion.json')
    path = folder/'wrist-mounted.glb'
    save(path, document, binary)
    clip = Clip(*load(path))
    skin = body(clip.gltf, clip.blob)
    if not clip.blob.startswith(original.blob) or clip.gltf['animations'] != original.gltf['animations']:
        raise ValueError('The original baked motion payload changed')
    custody = preservation(skin, with_weights(body(original.gltf, original.blob), weights))
    np.testing.assert_array_equal(equipment_triangles(clip.gltf, clip.blob), setup_data.geometry)
    (times, _, _) = clip.tracks[clip.by_name[setup_data.rig.arm[1]]]['rotation']
    rows, parity = sample_motion(clip, skin, setup_data, np.asarray(times, dtype='<f4'))
    thumb_pass = audit_samples(rows, clip, skin, original, setup_data, active, required)
    shape_pass = all(row['elbow_transition']['passed'] and row['contact']['checks']['deformation'] and
                     row['body_crossings'] == 0 for row in rows)
    full_grip = thumb_pass and all(row['contact']['checks']['all_required_patches'] for row in rows)
    baseline = read(PARENT/'geometry.json')
    if ([row['time_s'] for row in rows] != [row['time_s'] for row in baseline['measurements']] or
            any(row[key] != old[key] for row, old in zip(rows, baseline['measurements'], strict=True)
                for key in ('mount_translation_error_m', 'mount_rotation_error_deg', 'wrist_neutral_error_deg',
                            'elbow_m', 'wrist_m', 'dumbbell_m', 'non_gripping_skin'))):
        raise ValueError('The audited motion or non-gripping surfaces differ from the exact parent')
    write_json(folder/'geometry.json', dict(
        baseline, custody=custody, glb_sha256=sha(path), motion_sha256=sha(folder/'motion.json'),
        status='PARTIAL' if full_grip else 'BLOCKED', deformation_pass=shape_pass, contact_pass=full_grip,
        thumb_transport_pass=thumb_pass, preserved_contact_faces=required, measurements=rows,
        inherited_trajectory_identical=True, outside_thumb_skin_identical=True,
        changed_thumb_weight_rows=int(np.any(weights != body(original.gltf, original.blob)['attributes']['WEIGHTS_0'], axis=1).sum()),
    ))

    shutil.copyfile(PARENT/'control.glb', folder/'control.glb')
    shutil.copyfile(grip/'rig-calibration.json', folder/'rig-calibration.json')
    shutil.copytree(grip/'licenses', folder/'licenses')
    (folder/'ATTRIBUTION.md').write_bytes((grip/'ATTRIBUTION.md').read_bytes() + (
        '\nThe unchanged synthetic elbow motion from the pinned Cycle 004 diagnostic transports the new thumb pose. '
        'The activity has no performer capture and remains pending for appearance, movement and source-rights review.\n'
    ).encode('utf-8'))
    manifest = read(PARENT/'manifest.json')
    control, case = manifest['cases']
    case.update(sha256=sha(path), name='Bounded right-arm lift with fitted thumb',
                notes='The fitted thumb, palm and little finger are measured during the lift. The full grip remains blocked.')
    case['animation']['geometryPassed'] = shape_pass
    write_json(folder/'manifest.json', manifest)
    baseline_clip = Clip(*load(folder/'control.glb'))
    baseline_skin = body(baseline_clip.gltf, baseline_clip.blob)
    base_world = {i: np.asarray(w) for i, w in baseline_clip.world(0.).items()}
    samples = [(baseline_clip, baseline_skin, control, [(0., base_world, posed_vertices(baseline_skin, base_world))]),
               (clip, skin, case, parity)]
    write_json(folder/'parity-samples.json', dict(manifest_sha256=sha(folder/'manifest.json'), cases=[
        parity_samples(folder, case, expectations, SimpleNamespace(
            base={'data': data}, eq=asset.by_name['Dumbbell'], equipment_faces=setup_data.geometry))
        for asset, data, case, expectations in samples
    ]))
    for record in motion['inputs']:
        verify_file(record, ROOT)
    print(f'{run}: {len(rows)} samples, thumb transport={thumb_pass}, arm geometry={shape_pass}, full grip={full_grip}', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--grip-run')
    group.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    raise SystemExit(seal(args.run) if args.seal else build(args.run, args.grip_run))


if __name__ == '__main__':
    main()
