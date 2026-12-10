"""Export and verify a four-contact right-arm lift on the staged MPFB athlete."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (
    DURATION_S, INTERVALS, PARITY_TIMES, POSE_TOLERANCE, VARIATION,
    arc_weights, contact_summary, hinge_clip, point, read, run_folder,
    seal as seal_curl, setup, subtree,
)
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_fold_basis import MAX_PROJECTION_M
from hand_grip_motion import parity_samples
from hand_grip_rig import angle_between
from hand_grip_study import PARTS, SkinRegions, bounded_surface_gap, write_json
from hand_grip_transport import skin_groups
from hand_hinge_skin import bake_hinge_surface, hinge_surface
from hand_oriented_skin import OrientedPatch
from hand_reusable import skin_linear
from hand_rigid_placement import shaft_polygon
from hand_skin_support import HandSkinSupport
from hand_thumb_contact import check_contacts, retained_faces
from hand_transverse_grip import connected_patch
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import load, save


PARENT = run_folder('curl-thumb-cycle007-review')
PARENT_GLTF_SHA = '07eeda0cd3ca0d9915d5cbeec59d02ce9c322338ffba2319797364ae431cb59d'
LOW, HIGH = -8., 16.
HALF_WIDTH_M, FADE_M = .020, .003
FLEXION_DEG = (66.33, 22.02)
RESIDUAL_EDGE_FLOOR, RESIDUAL_AREA_FLOOR = .515, .115


def parent_inputs():
    names = ('recipe.json', 'geometry.json', 'motion.json', 'manifest.json', 'wrist-mounted.glb',
             'rig-calibration.json', 'ATTRIBUTION.md')
    recipe = read(PARENT/'recipe.json')
    verify_recipe(recipe, VARIATION)
    old_motion = read(PARENT/'motion.json')
    files = [fingerprint(PARENT/name) for name in names]
    if (files[4]['sha256'] != PARENT_GLTF_SHA or recipe['outputs']['glb'] != files[4]
            or recipe['motion']['source'] != files[2] or recipe['equipment_contact']['evidence']['geometry'] != files[1]
            or recipe['review']['engineering'] != 'BLOCKED' or old_motion['hand'] != 'R'):
        raise ValueError('Changed right-arm input or unexpected source verdict')
    return old_motion, files + old_motion['inputs']


def orient_digit(seed, rig):
    result = deepcopy(seed.gltf)
    chain = rig.chains['ring']
    for name, angle, specs in zip(chain[1:], FLEXION_DEG, rig.fingers['ring']['dofs'][1:], strict=True):
        joint = rig.joints[name]
        axis = joint['wrist_from_joint'][:3, :3].T @ specs[0]['axis']
        rotation = joint['neutral'] * Rotation.from_rotvec(axis * np.deg2rad(angle))
        result['nodes'][seed.by_name[name]]['rotation'] = rotation.as_quat().tolist()
    return result


def lift_document(document, blob, seed, rig, axis):
    binary = bytearray(blob)
    times = np.linspace(0., DURATION_S, INTERVALS + 1, dtype='<f4')
    offsets = LOW + (HIGH - LOW) * arc_weights(times)
    rotations = hinge_clip(document, binary, seed.by_name[rig.arm[1]], axis, times, offsets)
    return binary, times, offsets, rotations


def fit_shape(seed, posed, skin, support, rig, parts, half, base_contacts):
    world = posed.world(0.)
    world_equipment = np.asarray(world[posed.by_name['Dumbbell']])
    points = posed_vertices(skin, world)
    local = (points - world_equipment[:3, 3]) @ world_equipment[:3, :3]
    regions = SkinRegions(skin, rig)
    ring = connected_patch(regions.tri, regions.pads['ring'], regions.weld, points, local,
                           shaft_polygon(parts[1]['triangles']), half, .002)
    if not ring['passed']:
        raise ValueError('The calibrated ring rotations did not reach the shaft')
    required = {**base_contacts, 'ring': ring['patch_faces']}
    pinned = np.unique(regions.tri[np.concatenate(list(required.values()))])
    ref, active = hinge_surface(skin, world, points, support, rig.chains['ring'], pinned, HALF_WIDTH_M, FADE_M)
    projector = OrientedPatch(support, active, edge_floor=RESIDUAL_EDGE_FLOOR, area_floor=RESIDUAL_AREA_FLOOR)
    corrected, projection = projector.project(ref, skin_linear(skin, world), iterations=320)
    if (projection['maximum_displacement_m'] > MAX_PROJECTION_M or
            projection['remaining_projection_error_m'] > 1e-5 or not np.array_equal(points[pinned], corrected[pinned])):
        raise ValueError('The signed ring correction exceeded its bound or changed a pinned pad')
    return bake_hinge_surface(posed.gltf, seed.blob, skin, world, points, corrected, support), required, projection


def static_control(clip, time):
    document = deepcopy(clip.gltf)
    document.pop('animations')
    for node in clip.tracks:
        t, q, s = clip.local(node, time)
        document['nodes'][node].update(translation=list(t), rotation=list(q), scale=list(s))
    return document


def audit(candidate, skin, control, guide, parts, required, times):
    """Read actual morph/skinning, contact and equipment coordinates after export."""
    rig, tri, attrs = guide.rig, skin['tri'], skin['attributes']
    arm, elbow, twist, wrist = (candidate.by_name[name] for name in rig.arm)
    tool = candidate.by_name['Dumbbell']
    ring = {candidate.by_name[name] for name in rig.chains['ring'][1:]}
    if (candidate.duration != DURATION_S or candidate.parent[tool] != wrist or
            set(candidate.tracks) != {elbow} or set(candidate.tracks[elbow]) != {'rotation'}):
        raise ValueError('The only moving driver must be the named elbow hinge')
    weights = attrs['WEIGHTS_0']
    joints = np.asarray(skin['joints'])[attrs['JOINTS_0']]
    moving = subtree(candidate, elbow)
    stationary = set(range(len(candidate.nodes))) - moving
    varies = (np.isin(joints, list(moving)) & (weights > 0.)).any(axis=1)
    hand = (np.isin(joints, list(subtree(candidate, wrist))) & (weights > 0.)).any(axis=1)
    morph_skin = static_morphed_body(candidate.gltf, candidate.blob, skin)
    corrected_rows = np.any(morph_skin['attributes']['POSITION'] != attrs['POSITION'], axis=1)
    if not corrected_rows.any() or np.any(corrected_rows & ~hand):
        raise ValueError('Hinge shape must be isolated to the mounted hand')
    isolated = corrected_rows | (np.isin(joints, list(ring)) & (weights > 0.)).any(axis=1)
    _, _, mixed = skin_groups(tri, joints, weights, moving)
    transition = prepare_deformation(attrs['POSITION'], tri[mixed], np.ones(len(varies), dtype=bool))
    regions = SkinRegions(skin, rig)
    _, first = np.unique(regions.weld, return_index=True)
    weld_peer = first[regions.weld]
    other_faces = tri[~hand[tri].any(axis=1)]
    half = guide.grip_pose['placement']['exposed_half_m']
    start = candidate.world(0.)
    start_skin = posed_vertices(morph_skin, start)
    rows, samples, cached = [], [], {}
    probes = sorted(set(times.tolist()) | set(((times[:-1] + times[1:]) / 2).tolist()) | set(PARITY_TIMES))
    for time in probes:
        world = candidate.world(time)
        baseline = control.world(time)
        if (any(world[i] != baseline[i] for i in world if i not in ring) or
                any(world[i] != start[i] for i in stationary) or
                any(candidate.local(i, time) != candidate.local(i, 0.) for i in (twist, wrist))):
            raise ValueError('A fixed chain, wrist or equipment transform changed')
        points = posed_vertices(morph_skin, world)
        base_points = posed_vertices(skin, baseline)
        if not np.array_equal(points[~isolated], base_points[~isolated]):
            raise ValueError('Ring correction moved another surface')
        equipment = np.asarray(world[tool])
        mounted = guide.attachment.world_equipment(world[wrist])
        mount_error = float(np.max(abs(equipment - mounted)))
        if mount_error >= POSE_TOLERANCE or not np.array_equal(points[~varies], start_skin[~varies]):
            raise ValueError('Wrist attachment or fixed skin drifted')
        key = tuple(candidate.local(elbow, time)[1])
        if key not in cached:
            delta = points - base_points
            seam_error = float(np.linalg.norm(delta - delta[weld_peer], axis=1).max())
            if seam_error >= POSE_TOLERANCE:
                raise ValueError('The ring correction added a split-vertex seam')
            result = check_contacts(points, regions, equipment, parts, half, required, varies)
            losses = retained_faces(required, result['pads'])
            contact = contact_summary(result)
            for name, entry in contact['equipment'].items():
                entry['solid_entering_faces'] = result['equipment'][name]['entering_face_ids']
            local = (points - equipment[:3, 3]) @ equipment[:3, :3]
            cached[key] = dict(contact=contact, lost_faces=losses,
                               transition=measure_deformation(points, transition),
                               maximum_added_seam_m=seam_error,
                               arm_crossings=result['incident_body_crossings']['proper'],
                               non_gripping_skin_gap_m={name: bounded_surface_gap(local[other_faces], part['triangles'])
                                                       for name, part in zip(PARTS, parts, strict=True)})
        a, b, c = (point(world, index) for index in (arm, elbow, wrist))
        wrist_error = (rig.wrist_rest.inv() * Rotation.from_quat(candidate.local(wrist, time)[1])).magnitude()
        rows.append(dict(time_s=time, bend_deg=float(np.degrees(angle_between(b-a, c-b))),
                         mount_matrix_max_error=mount_error, wrist_neutral_error_deg=float(np.degrees(wrist_error)),
                         elbow_m=b.tolist(), wrist_m=c.tolist(), dumbbell_m=equipment[:3, 3].tolist(), **cached[key]))
        if time in PARITY_TIMES:
            samples.append((time, {i: np.asarray(w) for i, w in world.items()}, points))
    if candidate.world(DURATION_S) != start or not np.array_equal(posed_vertices(morph_skin, candidate.world(DURATION_S)), start_skin):
        raise ValueError('The decoded skin or attachment differs across the loop seam')
    return rows, samples


def build(run):
    folder = run_folder(run)
    motion, inputs = parent_inputs()
    guide = setup()
    seed = Clip(*load(PARENT/'wrist-mounted.glb'))
    skin = body(seed.gltf, seed.blob)
    rig = guide.rig
    parts = sorted(convex_components(guide.geometry), key=lambda part: part['center'][0])
    required = read(PARENT/'geometry.json')['preserved_contact_faces']
    support = HandSkinSupport(guide.source, skin)
    posed = Clip(orient_digit(seed, rig), seed.blob)
    (document, blob, skin_metrics), patches, projection = fit_shape(
        seed, posed, skin, support, rig, parts, guide.grip_pose['placement']['exposed_half_m'], required)
    axis = np.asarray(motion['axis_parent'])
    binary, times, offsets, rotations = lift_document(document, blob, seed, rig, axis)
    before = deepcopy(seed.gltf)
    check_blob, *_ = lift_document(before, seed.blob, seed, rig, axis)
    check = Clip(before, check_blob)

    folder.mkdir(exist_ok=False)
    shutil.copyfile(PARENT/'rig-calibration.json', folder/'rig-calibration.json')
    shutil.copytree(PARENT/'licenses', folder/'licenses')
    (folder/'ATTRIBUTION.md').write_bytes((PARENT/'ATTRIBUTION.md').read_bytes() + (
        '\nThis independent synthetic derivative holds the right ring finger on the unchanged catalog dumbbell. '
        'Appearance, movement and source rights remain pending for human evaluation.\n').encode())
    source_paths = ('hand_hinge_skin.py', 'hand_fold_basis.py', 'hand_oriented_skin.py', 'hand_skin_support.py',
                    'hand_contact_alignment.py', 'hand_thumb_contact.py', 'hand_transverse_grip.py')
    refs = {row['path']: row for row in [*inputs, fingerprint(Path(__file__)),
            *(fingerprint(ROOT/'studio'/name) for name in source_paths)]}
    for record in refs.values():
        verify_file(record, ROOT)
    motion.update(scope='Sampled right-arm lift and return with four retained shaft patches',
                  implementation='Archived neutral wrist and mount, two calibrated ring rotations and an anchored hinge skin shape',
                  inputs=list(refs.values()), times_s=times.tolist(), offsets_deg=offsets.tolist(),
                  elbow_quaternions_xyzw=rotations.tolist(), ring_contact=dict(
                      side='R', chain=rig.chains['ring'], rotations_deg=FLEXION_DEG,
                      half_width_m=HALF_WIDTH_M, fade_m=FADE_M, patch_faces=patches,
                      projection=projection, skin=skin_metrics))
    motion['setup_rotations_xyzw'].update({n: document['nodes'][seed.by_name[n]]['rotation'] for n in rig.chains['ring']})
    motion_path = folder/'motion.json'
    write_json(motion_path, motion)
    document['asset']['extras']['diagnostic']['motion_sha256'] = sha(motion_path)
    path = folder/'wrist-mounted.glb'
    save(path, document, binary)
    candidate = Clip(*load(path))
    baked_skin = body(candidate.gltf, candidate.blob)
    custody = preservation(baked_skin, skin)
    np.testing.assert_array_equal(equipment_triangles(candidate.gltf, candidate.blob), guide.geometry)
    rows, probes = audit(candidate, baked_skin, check, guide, parts, patches, times)
    shape = all(row['transition']['passed'] and row['contact']['checks']['deformation'] and
                not row['arm_crossings'] and row['contact']['checks']['hand_crossings'] for row in rows)
    other_clear = all(min(row['non_gripping_skin_gap_m'].values()) > 0. for row in rows)
    patch_pass = all(not any(row['lost_faces'].values()) and row['contact']['checks']['solid_clear'] for row in rows)
    full = patch_pass and all(row['contact']['checks']['all_required_patches'] for row in rows)
    lo, hi = rows[0], next(row for row in rows if row['time_s'] == DURATION_S/2.)
    travel = float(np.linalg.norm(np.asarray(lo['dumbbell_m']) - hi['dumbbell_m']))
    status = 'PARTIAL' if full and shape else 'BLOCKED'
    geometry = dict(schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION, glb_sha256=sha(path),
                    motion_sha256=sha(motion_path), custody=custody, samples=len(rows), status=status,
                    deformation_pass=shape, contact_pass=full and shape, four_contacts_pass=patch_pass,
                    fixed_body=True, loop_equal=True, wrist_mount_pass=True, non_gripping_skin_clear=other_clear,
                    start_flexion_deg=lo['bend_deg'], peak_flexion_deg=hi['bend_deg'], peak_excursion_m=travel,
                    scope=motion['scope'], measurements=rows, appearance='pending', movement='pending', public_ready=False)
    write_json(folder/'geometry.json', geometry)
    if not shape or not patch_pass or not other_clear or travel < .12:
        raise ValueError('The exported lift failed geometry, retained contact or equipment travel')
    bare_doc = static_control(Clip(posed.gltf, seed.blob), 1.)
    control_glb = folder/'control.glb'
    save(control_glb, bare_doc, seed.blob)
    manifest = read(PARENT/'manifest.json')
    a, b = manifest['cases']
    a.update(sha256=sha(control_glb), name='Same ring angles with original skin',
             notes='Peak pose with the same skeleton and implement. Original skin exposes the PIP fold.')
    b.update(sha256=sha(path), name='Right-arm lift with four measured contacts',
             notes='The palm, thumb, ring and little finger retain shaft contacts. Full curl is blocked.')
    b['animation']['geometryPassed'] = shape
    held = Clip(*load(control_glb))
    if held.world(0.) != candidate.world(DURATION_S/2.):
        raise ValueError('The original-skin control changed the peak pose or implement')
    held_skin = body(held.gltf, held.blob)
    held_world = {i: np.asarray(mat) for i, mat in held.world(0.).items()}
    held_points = posed_vertices(held_skin, held_world)
    write_json(folder/'control-geometry.json', check_contacts(
        held_points, SkinRegions(held_skin, rig), held_world[held.by_name['Dumbbell']],
        parts, guide.grip_pose['placement']['exposed_half_m'], patches, support.sides['R'].surface))
    manifest['geometry_sha256'] = sha(folder/'geometry.json')
    manifest['control_geometry_sha256'] = sha(folder/'control-geometry.json')
    write_json(folder/'manifest.json', manifest)
    cases = [(held, a, [(0., held_world, held_points)]), (candidate, b, probes)]
    write_json(folder/'parity-samples.json', dict(manifest_sha256=sha(folder/'manifest.json'), cases=[
        parity_samples(folder, entry, samples, SimpleNamespace(base={'data': skin}, eq=asset.by_name['Dumbbell'],
                       equipment_faces=guide.geometry)) for asset, entry, samples in cases]))
    print(f'{run}: {len(rows)} poses, {lo["bend_deg"]:.3f}–{hi["bend_deg"]:.3f} degrees, '
          f'{1000*travel:.3f} mm tool travel, four contact patches PASS, full curl {status}', flush=True)
    return 2


def seal(run):
    folder = run_folder(run)
    geometry = read(folder/'geometry.json')
    manifest = read(folder/'manifest.json')
    if (geometry['deformation_pass'] is not True or geometry['four_contacts_pass'] is not True
            or manifest['geometry_sha256'] != sha(folder/'geometry.json')
            or manifest['control_geometry_sha256'] != sha(folder/'control-geometry.json')):
        raise ValueError('Cannot seal a failed four-contact export')
    parent_inputs()
    return seal_curl(run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    raise SystemExit(seal(args.run) if args.seal else build(args.run))


if __name__ == '__main__':
    main()
