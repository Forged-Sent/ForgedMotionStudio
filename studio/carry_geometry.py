"""Read back the carry GLBs at every key and adjacent midpoint."""

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_grip_study import PARTS, bounded_surface_gap, measure
from hand_grip_transport import rigid_frame
from head_support_validate import crossings, penetration_depth
from heatsy_gltf import load
from locomotion import FLAT_END, FLAT_START, INTERVALS, STANCE_END, matrix, point


TOLERANCE_M = 1e-5
FLOOR_BAND_M = .001
SLIP_LIMIT_M = .001


def equipment_check(points, faces, transform, parts):
    """Exact convex depth and triangle crossings after an AABB broad phase."""
    position = (points - transform[:3, 3]) @ transform[:3, :3]
    triangles = position[faces]
    low, high = triangles.min(axis=1), triangles.max(axis=1)
    result = {}
    for label, part in zip(PARTS, parts, strict=True):
        geometry = part['triangles']
        lo, hi = geometry.min(axis=(0, 1)), geometry.max(axis=(0, 1))
        inside_box = (position >= lo).all(axis=1) & (position <= hi).all(axis=1)
        overlap = (high >= lo).all(axis=1) & (low <= hi).all(axis=1)
        depth = penetration_depth(position[inside_box], [part]).max(initial=0.)
        proper = crossings(triangles[overlap], geometry)['proper_triangle_crossing_pairs'] if overlap.any() else 0
        result[label] = dict(depth_m=float(depth), proper_crossings=proper)
    return position, result


def clearance_lower_bound(triangles, parts):
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    distances = []
    for part in parts:
        geometry = part['triangles']
        lower, upper = geometry.min(axis=(0, 1)), geometry.max(axis=(0, 1))
        offsets = np.maximum(0., np.maximum(lower-hi, lo-upper))
        bound = float(np.linalg.norm(offsets, axis=1).min())
        distances.append(bound if bound > 0 else bounded_surface_gap(triangles, geometry))
    return min(distances)


def floor_measurement(points, vertices, first_flat, step, previous, pair_phase):
    local = points[vertices]
    lowest = local[:, 1].argmin()
    drift = None
    if pair_phase:
        # Independently use the lowest actual vertices at both ends of the
        # interval. Both witnesses must stay near the same floor station.
        old_lowest = previous[:, 1].argmin()
        drift = float(np.linalg.norm(local[[lowest, old_lowest]][:, [0, 2]] -
                         previous[[lowest, old_lowest]][:, [0, 2]], axis=1).max())
    flat = float(np.linalg.norm(local[:, [0, 2]] - first_flat[:, [0, 2]], axis=1).max()) if first_flat is not None else None
    return dict(support=step <= STANCE_END or step == INTERVALS,
                phase=float(step)/INTERVALS, lowest_m=float(local[lowest, 1]), witness=int(vertices[lowest]),
                flat_displacement_m=flat, contact_step_m=drift)


def expected_pose(folder, label, sample_idx, time, positions, clip, world, mounts, implement_points):
    path = folder/f'{label}-{sample_idx}-surface.f32'
    np.asarray(positions, dtype='<f4').tofile(path)
    row = dict(time=time, surface=path.name, sha256=sha(path), vertices=len(positions),
               joints={name: point(world, idx).tolist() for name, idx in clip.by_name.items()
                       if idx in clip.gltf['skins'][0]['joints']}, equipment_instances={})
    for mount in mounts:
        transform = matrix(world, clip.by_name[mount.name])
        equipment = folder/f'{label}-{sample_idx}-{mount.rig.side.lower()}-equipment.f32'
        xyz = implement_points @ transform[:3, :3].T + transform[:3, 3]
        np.asarray(xyz, dtype='<f4').tofile(equipment)
        row['equipment_instances'][mount.name] = dict(surface=equipment.name, sha256=sha(equipment),
                                                       transform=transform.tolist())
    return row


def inspect(folder, file, standing, mounts, parts, stride_m, locked, parity_indices):
    clip = Clip(*load(file))
    data = body(clip.gltf, clip.blob)
    custody = preservation(data, body(standing.clip.gltf, standing.clip.blob))
    root = clip.by_name['root']
    times = np.asarray(clip.tracks[root]['translation'][0], float)
    if len(times) != INTERVALS + 1 or times[0] != 0 or times[-1] != clip.duration:
        raise ValueError('Changed the exported stride timeline')
    poses = np.sort(np.r_[times, (times[:-1]+times[1:])/2])
    attrs, faces = data['attributes'], data['tri']
    names = data['names']
    deform = {}
    for region, prefixes in {
        'hip': ('pelvis.', 'upperleg01'), 'knee': ('upperleg02', 'lowerleg01'),
        'ankle': ('lowerleg02', 'foot.', 'toe'),
    }.items():
        slots = [i for i, name in enumerate(names) if name.startswith(prefixes)]
        mask = (attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], slots)).sum(axis=1) > .10
        deform[region] = prepare_deformation(attrs['POSITION'], faces, mask)
    calf_slots = [i for i, name in enumerate(names) if name.startswith(('upperleg', 'lowerleg', 'foot.', 'toe'))]
    legs = ((attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], calf_slots)).sum(axis=1) > .5)
    leg_faces = faces[legs[faces].any(axis=1)]
    sides = list(standing.legs)
    both_hands = {side: np.flatnonzero(masks(data, side)['hand']) for side in sides}
    first_world = clip.world(0.)
    first_skin = posed_vertices(data, first_world)
    references = {}
    for mount in mounts:
        name, side = mount.name, mount.rig.side
        equip = rigid_frame(first_world[clip.by_name[name]])
        wrist = clip.by_name[mount.rig.wrist]
        if clip.parent[clip.by_name[name]] != wrist:
            raise ValueError('The equipment instance left its named wrist')
        full = measure(first_skin, mount.regions, equip, parts, mount.setup['fit']['exposed_half_m'])
        references[side] = dict(exact_patches=full['pads'], exact_equipment=full['equipment'],
                                checks=full['checks'], deformation=full['deformation'])
        references[side]['hand_local'] = (first_skin[both_hands[side]] - equip[:3, 3]) @ equip[:3, :3]
    implement_points = np.unique(np.concatenate([part['triangles'] for part in parts]).reshape(-1, 3), axis=0)
    previous, flat, phases, output, samples = {}, {}, {}, [], []
    for i, time in enumerate(poses):
        world = clip.world(time)
        points = posed_vertices(data, world)
        row = dict(time_s=float(time), root_m=point(world, root).tolist(),
                   minimum_body_y_m=float(points[:, 1].min()), feet={}, mounts={},
                   lower_shape={region: measure_deformation(points, prep) for region, prep in deform.items()})
        for side, leg in standing.legs.items():
            step = (i/2 - (0 if side == 'L' else INTERVALS//2)) % INTERVALS
            if step == FLAT_START:
                flat[side] = points[leg.vertices].copy()
            normal_interval = side in phases and phases[side] < step <= STANCE_END
            row['feet'][side] = floor_measurement(points, leg.vertices, flat.get(side) if FLAT_START <= step <= FLAT_END else None,
                                                step, previous.get(side), normal_interval)
            previous[side] = points[leg.vertices]
            phases[side] = step
        for mount in mounts:
            name, side = mount.name, mount.rig.side
            wrist_index = clip.by_name[mount.rig.wrist]
            wrist = matrix(world, wrist_index)
            implement = matrix(world, clip.by_name[name])
            expected = mount.attachment.world_equipment(wrist)
            drift = float(np.max(abs(implement - expected)))
            palm = wrist[:3, :3] @ mount.rig.frame['normal']
            wrist_local = Rotation.from_quat(clip.local(wrist_index, time)[1])
            neutral = float(np.rad2deg((mount.rig.wrist_rest.inv() * wrist_local).magnitude()))
            local, violations = equipment_check(points, faces, implement, parts)
            leg_gap = clearance_lower_bound(local[leg_faces], parts)
            row['mounts'][side] = dict(name=name, center_m=implement[:3, 3].tolist(),
                matrix_error=drift, neutral_wrist_error_deg=neutral, inward_palm=float(palm[0] * (-1 if side == 'L' else 1)),
                leg_gap_lower_bound_m=leg_gap, equipment=violations,
                hand_surface_drift_m=float(np.linalg.norm(local[both_hands[side]] -
                                                           references[side]['hand_local'], axis=1).max()))
        output.append(row)
        if i in parity_indices:
            samples.append(expected_pose(folder, file.stem, len(samples), float(time), points, clip, world, mounts, implement_points))
    end = point(clip.world(clip.duration), root) - point(first_world, root)
    seam = float(np.linalg.norm(points - end - first_skin, axis=1).max())
    sequences = {}
    for side in sides:
        rows = [row['feet'][side] for row in output]
        supporting = [r['lowest_m'] for r in rows if r['support']]
        first_support = min(supporting)
        sequences[side] = dict(min_support_m=first_support, max_support_m=max(supporting),
                              max_flat_drift_m=max(r['flat_displacement_m'] for r in rows if r['flat_displacement_m'] is not None),
                              max_contact_step_m=max(r['contact_step_m'] for r in rows if r['contact_step_m'] is not None),
                              max_swing_clearance_m=max(r['lowest_m'] for r in rows if not r['support']),
                              onset_phase=0. if side == 'L' else .5)
    min_ground = min(r['minimum_body_y_m'] for r in output)
    gap = max(min(p['lowest_m'] for p in r['feet'].values() if p['support']) for r in output)
    gait_pass = bool(
        -FLOOR_BAND_M <= min_ground and gap < FLOOR_BAND_M and seam < TOLERANCE_M and
        np.allclose(end, [0., 0., stride_m], atol=TOLERANCE_M, rtol=0) and
        all(-FLOOR_BAND_M <= r['min_support_m'] <= r['max_support_m'] < FLOOR_BAND_M and
            max(r['max_flat_drift_m'], r['max_contact_step_m']) < SLIP_LIMIT_M and
            r['max_swing_clearance_m'] > .025 for r in sequences.values()))
    for ref in references.values():
        del ref['hand_local']
    observations = [mount for r in output for mount in r['mounts'].values()]
    no_penetration = all(part['depth_m'] <= 1e-6 and part['proper_crossings'] == 0
                         for row in observations for part in row['equipment'].values())
    contact_pass = bool(observations and no_penetration and
                        all(ref['checks']['all_required_patches'] for ref in references.values()) and
                        all(row['hand_surface_drift_m'] < TOLERANCE_M for row in observations))
    arm_pass = all(all(ref['checks'][key] for key in ('deformation', 'hand_crossings', 'arm_crossings'))
                   for ref in references.values())
    lower_pass = all(all(value['passed'] for value in row['lower_shape'].values()) for row in output)
    mount_pass = all(row['matrix_error'] < TOLERANCE_M and row['neutral_wrist_error_deg'] < .001
                     and row['inward_palm'] > .80 and row['leg_gap_lower_bound_m'] > 0. for row in observations)
    return dict(glb_sha256=sha(file), samples=len(output), gait_pass=gait_pass, stance_locked=locked,
                lower_shape_pass=lower_pass, upper_shape_pass=arm_pass, contact_pass=contact_pass,
                mount_pass=mount_pass, no_equipment_penetration=no_penetration,
                root_translation_m=end.tolist(), periodic_skin_error_m=seam, floor_minimum_m=min_ground,
                max_ground_gap_m=gap, support=sequences, contact_at_start=references,
                custody=custody, rows=output), samples
