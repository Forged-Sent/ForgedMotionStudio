"""Transport the qualified held MPFB grip through the existing right-arm arc."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_curl_diagnostic import PARITY_TIMES, VARIATION, contact_summary, read, run_folder, seal
from athlete_grip_reference import (CASE_IDS, CONTACT_FIT, CURL, POSITION_TOLERANCE, PROFILE, decode_static,
                                     fixture, held_document, skin_primitive, verify)
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, body, preservation, sha
from hand_equipment_grip import proper
from hand_grip_motion import parity_samples
from hand_grip_study import PARTS, write_json
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_mounted_grip import fixed_shape
from hand_reusable_export import sparse
from heatsy_gltf import load, save


SUPPORT_NAME = 'RegisteredHeldGrip'
SUPERSEDED_TARGETS = ('AnchoredHingeSkin', 'HeldIndexPadSupport')


def apply_held_reference(source, held, pose, rig):
    """Transfer a pose-locked skin target. Keep all sampled elbow coefficients."""
    document, binary = deepcopy(source.g), bytearray(source.b)
    preservation(body(held.gltf, held.blob), source.data)
    rotations = pose['rotations_xyzw']
    joints = (*rig.metacarpals, *(name for chain in rig.chains.values() for name in chain))
    if rotations.keys() != set(joints):
        raise ValueError('The frozen correction does not identify the exact held joints')
    for name, quaternion in rotations.items():
        node = source.clip.by_name[name]
        if node in source.clip.tracks or not np.array_equal(quaternion, held.nodes[held.by_name[name]]['rotation']):
            raise ValueError('A pose-locked skin correction cannot follow changing digit angles')
        document['nodes'][node]['rotation'] = quaternion
    wrist, equipment = (source.clip.by_name[name] for name in (rig.wrist, 'Dumbbell'))
    tool = proper(pose['wrist_from_equipment'])
    actual = np.linalg.solve(proper(held.world(0.)[held.by_name[rig.wrist]]),
                             proper(held.world(0.)[held.by_name['Dumbbell']]))
    if source.clip.parent.get(equipment) != wrist or not np.allclose(tool, actual, atol=1e-6, rtol=0.):
        raise ValueError('The frozen grip and elbow arc have different wrist ownership')
    document['nodes'][equipment].update(translation=tool[:3, 3].tolist(),
                                        rotation=Rotation.from_matrix(tool[:3, :3]).as_quat().tolist())
    node, mesh, primitive = skin_primitive(document)
    labels = mesh['extras']['targetNames']
    if any(labels.count(label) != 1 for label in SUPERSEDED_TARGETS):
        raise ValueError('Unexpected original elbow or held grip support')
    active = [i for i, label in enumerate(labels) if label not in SUPERSEDED_TARGETS]
    if not active or any(not labels[i].startswith('ElbowAngle') for i in active):
        raise ValueError('Unexpected elbow basis')
    primitive['targets'] = [primitive['targets'][i] for i in active]
    primitive['targets'].append({name: sparse(document, binary, array) for name, array in fixed_shape(held).items()})
    mesh['extras']['targetNames'] = [labels[i] for i in active] + [SUPPORT_NAME]
    mesh['weights'] = [mesh['weights'][i] for i in active] + [1.]
    animation, = document['animations']
    channel, = [row for row in animation['channels'] if row['target'] == {'node': node, 'path': 'weights'}]
    sampler = animation['samplers'][channel['sampler']]
    values = np.column_stack((source.values[:, active], np.ones(len(source.times))))
    sampler['output'] = add(document, binary, values.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    return document, binary, active


def readback(candidate, fx, source, pose, retained, times, basis):
    """Check exact triangle contact and control preservation at each sampled time."""
    source_clip, clip = source.clip, candidate.clip
    source_mesh, exact_mesh = (skin_primitive(doc)[1] for doc in (source.g, candidate.g))
    if (clip.tracks != source_clip.tracks or clip.duration != source_clip.duration or
            exact_mesh['extras']['targetNames'] != [source_mesh['extras']['targetNames'][i] for i in basis] + [SUPPORT_NAME] or
            not np.array_equal(candidate.targets[:-1], np.asarray(source.targets)[basis]) or
            not np.array_equal(candidate.values[:, :-1], source.values[:, basis]) or
            not np.array_equal(candidate.times, source.times) or np.any(candidate.values[:, -1] != 1.)):
        raise ValueError('The held grip changed the inherited elbow motion or corrective grid')
    tool, wrist, elbow = (clip.by_name[name] for name in ('Dumbbell', fx.rig.wrist, fx.rig.arm[1]))
    if clip.parent.get(tool) != wrist or set(clip.tracks) != {elbow}:
        raise ValueError('The held grip requires one moving elbow and a fixed wrist mount')
    fx.shaft.check_mesh(clip, 'Dumbbell')
    fixed = set(range(len(clip.nodes))) - {tool, *(clip.by_name[name] for name in pose['rotations_xyzw'])}
    affected = fx.support.sides[fx.rig.side].surface
    rows, parity, cache = [], [], {}
    for time in times:
        world, reference = clip.world(time), source_clip.world(time)
        points, before = candidate.posed(time), source.posed(time)
        if (any(world[node] != reference[node] for node in fixed) or
                not np.array_equal(points[~affected], before[~affected])):
            raise ValueError('The registered grip changed an unrelated surface or body transform')
        matrix = proper(world[tool])
        mount_error = float(abs(proper(world[wrist]) @ pose['wrist_from_equipment'] - matrix).max())
        change = points - before
        seam = float(np.linalg.norm(change - change[fx.support.first][fx.support.weld], axis=1).max())
        if mount_error >= POSITION_TOLERANCE or seam >= POSITION_TOLERANCE:
            raise ValueError('The wrist mount or corrected seam changed in motion')
        key = (tuple(clip.local(elbow, time)[1]), tuple(np.interp(time, candidate.times, column)
                                                     for column in candidate.values.T))
        if key not in cache:
            result = fx.shaft.inspect(points, fx.regions, matrix, retained, affected)
            patches = {name: dict(faces=row['patch_faces'], worst_gap_m=row['patch_maximum_m'],
                                  closest=row['lateral_witness'], normal_dot_max=row.get('least_opposed_normal_dot'))
                       for name, row in result['pads'].items()}
            shape_pass = all(row['passed'] for row in result['deformation'].values()) and result['checks']['hand_crossings']
            cache[key] = dict(shaft_contact_pass=result['checks']['all_required_patches'] and
                              result['checks']['retained_seed_contacts'], contact_pass=result['contact_pass'],
                              shape_pass=shape_pass, contact=contact_summary(result), patch_samples=patches,
                              head_clearances_m={name: result['equipment'][name]['shaft_or_head_surface_gap_m']
                                                 for name in (PARTS[0], PARTS[-1])},
                              solid_entries={name: result['equipment'][name]['entering_face_ids'] for name in PARTS},
                              crossing_witnesses=result['incident_body_crossings'])
        rows.append(dict(time_s=time, mount_matrix_max_error=mount_error, maximum_added_seam_m=seam,
                         dumbbell_m=matrix[:3, 3].tolist(), **cache[key]))
        if time in PARITY_TIMES:
            parity.append((time, {i: np.asarray(m) for i, m in world.items()}, points))
    if not np.array_equal(candidate.posed(0.), candidate.posed(clip.duration)):
        raise ValueError('Registered grip motion does not close at the loop endpoint')
    return rows, parity, len(cache)


def build(run, station):
    source_folder = output_path(station)
    if verify(source_folder) != 0:
        raise ValueError('The held reference did not pass its seal')
    manifest = read(source_folder / 'manifest.json')
    geometry = read(source_folder / CONTACT_FIT)
    validation = read(source_folder / 'validation.json')
    if (geometry['schema'] != PROFILE or validation['manifest_sha256'] != sha(source_folder / 'manifest.json') or
            manifest['measure_sha256'] != sha(source_folder / CONTACT_FIT) or
            tuple(case['id'] for case in manifest['cases']) != CASE_IDS or
            geometry['holds']['supinated']['exact']['contact_pass'] is not True):
        raise ValueError('Expected the sealed and measured right supinated hold')
    for name, digest in validation['evidence'].items():
        verify_file(dict(path=name, sha256=digest), source_folder)
    for record in geometry['sources'].values():
        verify_file(record, ROOT)
    status, = [case for case in validation['cases'] if case['id'] == 'supinated']
    hold = geometry['holds']['supinated']
    held_path = source_folder / 'supinated.glb'
    if (status['technical_pass'] is not True or status['glb_sha256'] != hold['glb_sha256'] or
            sha(held_path) != hold['glb_sha256']):
        raise ValueError('Supinated hold evidence does not match the source export')

    fx = fixture()
    source = fx.curl
    held, _, held_points = decode_static(*load(held_path))
    fit, retained = hold['fit'], hold['fit']['expected_patch_faces']
    document, binary, basis = apply_held_reference(source, held, fit, fx.rig)
    folder = run_folder(run)
    folder.mkdir()
    shutil.copytree(source_folder / 'licenses', folder / 'licenses')
    shutil.copyfile(source_folder / 'ATTRIBUTION.md', folder / 'ATTRIBUTION.md')
    shutil.copyfile(CURL / 'rig-calibration.json', folder / 'rig-calibration.json')
    parent_motion = read(CURL / 'motion.json')
    inputs = {record['path']: record for record in parent_motion['inputs']}
    inputs.update(geometry['sources'])
    for path in (Path(__file__), held_path, source_folder / CONTACT_FIT, source_folder / 'validation.json',
                 source_folder / 'manifest.json', CURL / 'geometry.json'):
        item = fingerprint(path)
        inputs[item['path']] = item
    motion = {**parent_motion, 'inputs': list(inputs.values()), 'scope': 'Registered grip on the bounded right-arm arc',
              'wrist_from_palm': fit['wrist_from_palm'], 'palm_from_equipment': fit['palm_from_equipment'],
              'registered_hold': dict(source=station, proof=fingerprint(source_folder / CONTACT_FIT),
                                      required_faces=retained, disabled_targets=SUPERSEDED_TARGETS)}
    for key in ('loaded_index', 'ring_contact'):
        motion.pop(key, None)
    write_json(folder / 'motion.json', motion)
    document['asset']['extras']['diagnostic']['motion_sha256'] = sha(folder / 'motion.json')
    document['asset']['extras']['diagnostic']['grip_profile'] = PROFILE
    path = folder / 'wrist-mounted.glb'
    save(path, document, binary)
    candidate = LabClip(path)
    custody = preservation(candidate.data, source.data)
    static_error = float(np.linalg.norm(candidate.posed(0.) - held_points, axis=1).max())
    if static_error >= POSITION_TOLERANCE:
        raise ValueError('Frozen held surface changed on the arc')
    earlier = read(CURL / 'geometry.json')
    times = sorted({row['time_s'] for row in earlier['measurements']} | set(PARITY_TIMES))
    rows, parity, distinct = readback(candidate, fx, source, fit, retained, times, basis)
    shape_pass = all(row['shape_pass'] for row in rows)
    contact_pass = all(row['contact_pass'] for row in rows)
    status = 'PARTIAL' if contact_pass and shape_pass else 'BLOCKED'
    report = dict(schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION,
                  glb_sha256=sha(path), motion_sha256=sha(folder / 'motion.json'), custody=custody,
                  inherited_arm_and_wrist_poses=True, wrist_mount_pass=True, deformation_pass=shape_pass,
                  contact_pass=contact_pass, all_six_patches_pass=all(row['shaft_contact_pass'] for row in rows),
                  preserved_faces=retained, held_export_error_m=static_error, samples=len(rows),
                  exact_geometry_evaluations=distinct, measurements=rows, status=status,
                  movement='pending', appearance='pending', public_ready=False)
    write_json(folder / 'geometry.json', report)
    label = 'Registered six-pad hold through the bounded lift' if contact_pass else 'Registered grip diagnostic'
    moving_manifest = read(CURL / 'manifest.json')
    control, moving = moving_manifest['cases']
    baseline = held_document(source, 1., 'Dumbbell')
    save(folder / 'control.glb', baseline, source.b)
    control.update(sha256=sha(folder / 'control.glb'), name='Earlier five-patch peak',
                   notes='Archived peak with the seated index and extended middle finger.')
    moving.update(sha256=sha(path), name=label,
                  notes='Original elbow and wrist motion. Human review of the arm path and wrist mechanics is pending.')
    moving['animation']['geometryPassed'] = shape_pass
    moving_manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', moving_manifest)
    frozen, worlds, points = decode_static(*load(folder / 'control.glb'))
    pinned = [(0., {i: np.asarray(m) for i, m in worlds.items()}, points)]
    study = SimpleNamespace(base={'data': source.data}, eq=frozen.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, case, frames, study) for case, frames in ((control, pinned), (moving, parity))]))
    print(f'{run}: {len(rows)} samples; all six patches={report["all_six_patches_pass"]}, '
          f'contact and clearance={contact_pass}, skin={shape_pass}; exercise {status}', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--station')
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    if args.seal:
        return seal(args.run)
    if not args.station or not args.station.startswith('registered-grip-'):
        parser.error('Use --station with a sealed registered-grip run')
    return build(args.run, args.station)


if __name__ == '__main__':
    raise SystemExit(main())
