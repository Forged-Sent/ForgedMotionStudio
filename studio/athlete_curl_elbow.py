"""Extend the four-contact MPFB diagnostic with an angle-driven elbow skin field."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (
    DURATION_S, PARITY_TIMES, POSE_TOLERANCE, VARIATION, arc_weights, contact_summary,
    hinge_clip, point, read, run_folder, seal, setup, subtree,
)
from athlete_curl_ring import LOW, static_control
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_grip_motion import parity_samples
from hand_grip_rig import angle_between
from hand_grip_study import PARTS, SkinRegions, bounded_surface_gap, write_json
from hand_grip_transport import skin_groups
from hand_hinge_skin import bake_hinge_surface, hinge_surface
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_skin_support import HandSkinSupport
from hand_thumb_contact import check_contacts, retained_faces
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import load, save


PARENT = run_folder('curl-ring-cycle009-final')
WIDTH, FADE = .058, .010
ANGLE_GRID = np.array([12., 17., 22., 27., 32., 37., 42., 47., 52., 56.])


def field(document, binary, held, skin, rig, support, axis, required):
    """Build shapes at fixed elbow angles before sampling any motion timing."""
    node, = [index for index, row in enumerate(document['nodes']) if 'skin' in row]
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive, = mesh['primitives']
    if mesh['weights'] != [1.] or len(primitive['targets']) != 1:
        raise ValueError('Expected the exact held ring shape')
    targets = primitive['targets'].copy()
    labels = mesh['extras']['targetNames'].copy()
    joint = held.by_name[rig.arm[1]]
    neutral = Rotation.from_quat(held.nodes[joint]['rotation'])
    hand = support.sides['R']
    pinned = np.union1d(np.flatnonzero(hand.surface | hand.regions['wrist_boundary']),
                        support.tri[np.concatenate(list(required.values()))].ravel())
    with_ring = static_morphed_body(held.gltf, held.blob, skin)
    records = []
    for angle in ANGLE_GRID[1:]:
        stand = deepcopy(held.gltf)
        stand.pop('animations')
        stand['nodes'][joint]['rotation'] = (Rotation.from_rotvec(axis*np.deg2rad(angle))*neutral).as_quat().tolist()
        world = Clip(stand, held.blob).world(0.)
        base = posed_vertices(with_ring, world)
        shape, _ = hinge_surface(skin, world, base, support, rig.arm[:3], pinned, WIDTH, FADE)
        blend = min(1., (angle - ANGLE_GRID[0]) / 10.)
        if blend < 1.:
            shape = base + (shape - base) * (blend*blend*(3. - 2.*blend))
        # Reuse the same inverse skinning and normal update. Only the new
        # elbow deltas are added to the separately retained ring target.
        del primitive['targets'], mesh['weights']
        document, binary, stats = bake_hinge_surface(document, binary, skin, world, base, shape, support)
        mesh = document['meshes'][document['nodes'][node]['mesh']]
        primitive, = mesh['primitives']
        targets.extend(primitive['targets'])
        labels.append(f'ElbowAngle{angle:g}')
        records.append(dict(offset_deg=float(angle), **stats))
    mesh['weights'] = [1.] + [0.] * len(records)
    mesh['extras']['targetNames'] = labels
    primitive['targets'] = targets
    return document, binary, node, records


def add_angle_driver(document, binary, node, times, offsets):
    """Use nonnegative interpolation of the frozen elbow angles and a fixed ring."""
    count = len(ANGLE_GRID)
    basis = np.eye(count)
    weights = np.column_stack((np.ones(len(offsets)), *(
        np.interp(offsets, ANGLE_GRID, basis[column]) for column in range(1, count))))
    animation, = document['animations']
    sampler = len(animation['samplers'])
    animation['samplers'].append(dict(input=add(document, binary, times, 'SCALAR'),
                                      output=add(document, binary, weights.ravel(), 'SCALAR'), interpolation='LINEAR'))
    animation['channels'].append(dict(sampler=sampler, target=dict(node=node, path='weights')))
    document['buffers'][0]['byteLength'] = len(binary)


def verify_motion(candidate, underlying, skin, setup_data, support, parts, required, times):
    """Read the animated GLB skin against the original bind and exact equipment."""
    clip, rig, tri, attrs = candidate.clip, setup_data.rig, skin['tri'], skin['attributes']
    a, b, _, wrist = (clip.by_name[name] for name in rig.arm)
    tool = clip.by_name['Dumbbell']
    moves = subtree(clip, b)
    if clip.duration != DURATION_S or set(clip.tracks) != {b} or clip.parent[tool] != wrist:
        raise ValueError('Expected only one moving elbow and a fixed wrist attachment')
    joints, weights = np.asarray(skin['joints'])[attrs['JOINTS_0']], attrs['WEIGHTS_0']
    leaves = (np.isin(joints, list(moves)) & (weights > 0.)).any(axis=1)
    corrections = np.any(np.asarray(candidate.targets[1:]) != 0., axis=(0, 2))
    changed = leaves | corrections
    hand = (np.isin(joints, list(subtree(clip, wrist))) & (weights > 0.)).any(axis=1)
    if np.any(corrections & hand):
        raise ValueError('Elbow field reaches the mounted hand')
    _, _, mixed = skin_groups(tri, joints, weights, moves)
    shape = prepare_deformation(attrs['POSITION'], tri[mixed], np.ones(len(weights), dtype=bool))
    regions = SkinRegions(skin, rig)
    half = setup_data.grip_pose['placement']['exposed_half_m']
    other = tri[~hand[tri].any(axis=1)]
    ring_only = static_morphed_body(underlying.gltf, underlying.blob, skin)
    first_pose, first_points = clip.world(0.), candidate.posed(0.)
    probes = sorted(set(times.tolist()) | set(((times[:-1] + times[1:]) / 2).tolist()) | set(PARITY_TIMES))
    rows, parity, cache = [], [], {}
    for time in probes:
        world = clip.world(time)
        p = candidate.posed(time)
        control = posed_vertices(ring_only, world)
        if world != underlying.world(time) or not np.array_equal(p[~corrections], control[~corrections]):
            raise ValueError('Elbow morph changed a skeletal track or an unrelated surface')
        mount = np.asarray(world[tool])
        mount_error = float(abs(mount - setup_data.attachment.world_equipment(world[wrist])).max())
        if not np.array_equal(p[~changed], first_points[~changed]) or mount_error >= POSE_TOLERANCE:
            raise ValueError('An unchanged surface or wrist attachment drifted')
        key = tuple(clip.local(b, time)[1])
        if key not in cache:
            result = check_contacts(p, regions, mount, parts, half, required, changed)
            local = (p - mount[:3, 3]) @ mount[:3, :3]
            control_delta = p-control
            seam = float(np.linalg.norm(control_delta-control_delta[support.first][support.weld],axis=1).max())
            cache[key] = dict(
                contact=contact_summary(result), lost_faces=retained_faces(required, result['pads']),
                solid_entries={name: data['entering_face_ids'] for name, data in result['equipment'].items()},
                transition=measure_deformation(p, shape), baseline_transition=measure_deformation(control, shape),
                arm_crossings=result['incident_body_crossings']['proper'], maximum_added_seam_m=seam,
                non_gripping_skin_gap_m={name: bounded_surface_gap(local[other], part['triangles'])
                                         for name, part in zip(PARTS, parts, strict=True)})
        start, pivot, finish = (point(world, node) for node in (a, b, wrist))
        rows.append(dict(time_s=time, bend_deg=float(np.degrees(angle_between(pivot-start, finish-pivot))),
                         elbow_m=pivot.tolist(), wrist_m=finish.tolist(),
                         dumbbell_m=mount[:3, 3].tolist(), mount_matrix_max_error=mount_error, **cache[key]))
        if time in PARITY_TIMES:
            parity.append((time, {idx: np.asarray(matrix) for idx, matrix in world.items()}, p))
    if clip.world(DURATION_S) != first_pose or not np.array_equal(candidate.posed(DURATION_S), first_points):
        raise ValueError('The angle-driven surface did not close its loop')
    return rows, parity


def build(run):
    folder = run_folder(run)
    recipe = read(PARENT/'recipe.json')
    verify_recipe(recipe, VARIATION)
    motion = read(PARENT/'motion.json')
    for item in motion['inputs']:
        verify_file(item, ROOT)
    prior = read(PARENT/'geometry.json')
    if prior['four_contacts_pass'] is not True or prior['deformation_pass'] is not True:
        raise ValueError('The ring transport must qualify before applying the elbow field')
    guide = setup()
    loaded = Clip(*load(PARENT/'wrist-mounted.glb'))
    skin = body(loaded.gltf, loaded.blob)
    support = HandSkinSupport(guide.source, skin)
    parts = sorted(convex_components(guide.geometry), key=lambda part: part['center'][0])
    axis = np.asarray(motion['axis_parent'])
    required = motion['ring_contact']['patch_faces']
    elbow = loaded.by_name[guide.rig.arm[1]]
    times = np.linspace(0., DURATION_S, 65, dtype='<f4')
    offsets = LOW + (ANGLE_GRID[-1] - LOW) * arc_weights(times)
    document, binary, node, training = field(deepcopy(loaded.gltf), bytearray(loaded.blob), loaded, skin,
                                             guide.rig, support, axis, required)
    raw, raw_payload = deepcopy(loaded.gltf), bytearray(loaded.blob)
    rotations = hinge_clip(document, binary, elbow, axis, times, offsets)
    hinge_clip(raw, raw_payload, elbow, axis, times, offsets)
    add_angle_driver(document, binary, node, times, offsets)
    reference = Clip(raw, raw_payload)
    folder.mkdir(exist_ok=False)
    shutil.copytree(PARENT/'licenses', folder/'licenses')
    for file in ('rig-calibration.json','ATTRIBUTION.md'):
        shutil.copyfile(PARENT/file, folder/file)
    motion.update(scope='Expanded synthetic right elbow arc with four measured shaft patches',
                  implementation='Frozen angle grid of rounded cross-sections, retained ring target and wrist mount',
                  elbow_field=dict(half_width_m=WIDTH, fade_m=FADE, training=training),
                  times_s=times.tolist(), offsets_deg=offsets.tolist(), elbow_quaternions_xyzw=rotations.tolist())
    motion['inputs'] += [fingerprint(path) for path in (
        Path(__file__), PARENT/'wrist-mounted.glb', PARENT/'motion.json', PARENT/'geometry.json', PARENT/'recipe.json',
        ROOT/'studio/hand_lab_validate.py')]
    motion_file = folder/'motion.json'
    write_json(motion_file, motion)
    document['asset']['extras']['diagnostic']['motion_sha256'] = sha(motion_file)
    path = folder/'wrist-mounted.glb'
    save(path, document, binary)
    candidate = LabClip(path)
    custody = preservation(candidate.data, skin)
    np.testing.assert_array_equal(equipment_triangles(candidate.g, candidate.b), guide.geometry)
    rows, samples = verify_motion(candidate, reference, skin, guide, support, parts, required, times)
    patch_pass = all(not any(row['lost_faces'].values()) and not any(row['solid_entries'].values()) and
                     row['contact']['checks']['equipment_clear'] and
                     min(row['non_gripping_skin_gap_m'].values()) > 0. for row in rows)
    shape = all(row['transition']['passed'] and not row['arm_crossings'] and
                row['maximum_added_seam_m'] < POSE_TOLERANCE and row['contact']['checks']['deformation'] and
                row['contact']['checks']['hand_crossings'] for row in rows)
    start, peak = rows[0], next(row for row in rows if row['time_s'] == 1.)
    excursion = float(np.linalg.norm(np.asarray(peak['dumbbell_m']) - start['dumbbell_m']))
    write_json(folder/'geometry.json', dict(
        schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION, glb_sha256=sha(path),
        motion_sha256=sha(motion_file), custody=custody, samples=len(rows), status='BLOCKED',
        deformation_pass=shape, contact_pass=False, four_contacts_pass=patch_pass, wrist_mount_pass=True,
        start_flexion_deg=start['bend_deg'], peak_flexion_deg=peak['bend_deg'], peak_excursion_m=excursion,
        fixed_body=True, loop_equal=True, measurements=rows, scope=motion['scope'],
        movement='pending', appearance='pending', public_ready=False))
    if not shape or not patch_pass:
        raise ValueError('Expanded elbow diagnostic failed the sampled skin or contact gate')
    control_path = folder/'control.glb'
    save(control_path, static_control(reference, 1.), raw_payload)
    held = Clip(*load(control_path))
    held_world = {idx: np.asarray(mat) for idx, mat in held.world(0.).items()}
    before = posed_vertices(static_morphed_body(held.gltf, held.blob, skin), held_world)
    manifest = read(PARENT/'manifest.json')
    control, review = manifest['cases']
    control.update(sha256=sha(control_path), name='Peak pose with original elbow skin',
                   notes='Matched peak and fixed ring contact. The elbow shape is the uncorrected comparison.')
    review.update(sha256=sha(path), name='Right-arm lift with the rounded elbow field',
                  notes='Four shaft patches measured across the wider sampled arc. Full curl is blocked.')
    manifest['geometry_sha256'] = sha(folder/'geometry.json')
    del manifest['control_geometry_sha256']
    write_json(folder/'manifest.json', manifest)
    cases = [(held, control, [(0., held_world, before)]), (candidate.clip, review, samples)]
    write_json(folder/'parity-samples.json', dict(manifest_sha256=sha(folder/'manifest.json'), cases=[
        parity_samples(folder, item, frames, SimpleNamespace(base={'data':skin}, eq=asset.by_name['Dumbbell'],
                       equipment_faces=guide.geometry)) for asset, item, frames in cases]))
    print(f'{run}: {len(rows)} probes, {start["bend_deg"]:.3f}–{peak["bend_deg"]:.3f} degrees, '
          f'{excursion*1000:.3f} mm excursion, four retained patches, full curl BLOCKED', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    if args.seal:
        folder = run_folder(args.run)
        geometry, manifest = read(folder/'geometry.json'), read(folder/'manifest.json')
        if (geometry['four_contacts_pass'] is not True or geometry['deformation_pass'] is not True or
                manifest['geometry_sha256'] != sha(folder/'geometry.json')):
            raise ValueError('The expanded elbow evidence did not verify')
    raise SystemExit(seal(args.run) if args.seal else build(args.run))


if __name__ == '__main__':
    main()
