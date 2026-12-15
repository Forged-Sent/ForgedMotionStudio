"""Check retained grip patches on the decoded stride and its matched control."""

import numpy as np

from carry_geometry import TOLERANCE_M
from hand_capabilities_validate import body, posed_vertices
from hand_grip_study import PARTS
from hand_rigid_placement import patch_samples, shaft_polygon, triangle_normals
from hand_thumb_contact import solid_entry_faces
from hand_transverse_grip import CONTACT_BANDS
from locomotion import matrix


def retained_patch(local, faces, polygon, half, band):
    """Check each face of the same connected source patch at the moving shaft."""
    triangles = local[faces]
    normals, _ = triangle_normals(triangles)
    gaps, opposition, exposed = patch_samples(triangles, normals, polygon, half)
    kept = ((gaps <= band) & (opposition <= -.5) & exposed).all(axis=1)
    return kept, float(gaps.max())


def inspect_transport(candidate, control, mounts, grips, shapes, parts, geometry):
    data, baseline = (body(clip.gltf, clip.blob) for clip in (candidate, control))
    faces = data['tri']
    polygon = shaft_polygon(parts[1]['triangles'])
    changed = {candidate.by_name[mount.name] for mount in mounts}
    eligible = np.logical_or.reduce([grip.support for grip in grips] +
                                    [np.any(shape['POSITION'] != 0., axis=1) for shape in shapes])
    node_slots = np.asarray(data['joints'])[data['attributes']['JOINTS_0']]
    for grip in grips:
        allowed = set(grip.rig.chains['thumb']) | set(grip.rig.chains['ring'][1:])
        for name in grip.rotations:
            node = candidate.by_name[name]
            if candidate.local(node, 0.) == control.local(node, 0.):
                continue
            if name not in allowed:
                raise ValueError('The transfer unexpectedly changed a joint outside the thumb and ring fold')
            changed.add(node)
            eligible |= ((node_slots == node) & (data['attributes']['WEIGHTS_0'] > 0.)).any(axis=1)
    fixed = sorted(set(range(len(candidate.nodes))) - changed)
    summaries = {
        grip.rig.side: dict(faces=grip.patches, retained=True,
                           maximum_patch_gap_m=dict.fromkeys(grip.patches, 0.), maximum_shaft_pitch_deg=0.,
                           min_leg_clearance_m=None, maximum_solid_entries=0)
        for grip in grips
    }
    for row in geometry['rows']:
        time = row['time_s']
        world, old_world = candidate.world(time), control.world(time)
        if any(world[node] != old_world[node] for node in fixed):
            raise ValueError('The retained gait or an unchanged body transform moved')
        points = posed_vertices(data, world)
        if not np.array_equal(points[~eligible], posed_vertices(baseline, old_world)[~eligible]):
            raise ValueError('The transported grips moved skin outside the thumb and ring support')
        for mount, grip in zip(mounts, grips, strict=True):
            side = grip.rig.side
            target = matrix(world, candidate.by_name[mount.name])
            local = (points - target[:3, 3]) @ target[:3, :3]
            maximum, missing = {}, {}
            for name, ids in grip.patches.items():
                kept, maximum[name] = retained_patch(local, faces[ids], polygon, grip.exposed_half_m,
                                                      CONTACT_BANDS[name])
                missing[name] = np.asarray(ids)[~kept].tolist()
            entries = {name: solid_entry_faces(local, faces, part)
                       for name, part in zip(PARTS, parts, strict=True)}
            record = row['mounts'][side]
            pitch = float(np.rad2deg(np.arcsin(np.clip(abs(target[1, 0]), 0., 1.))))
            record.update(patch_maximum_m=maximum, lost_source_faces=missing,
                          solid_entry_faces=entries, shaft_pitch_deg=pitch)
            summary = summaries[side]
            summary['retained'] &= not any(missing.values())
            summary['maximum_solid_entries'] = max(summary['maximum_solid_entries'], sum(map(len, entries.values())))
            summary['maximum_shaft_pitch_deg'] = max(summary['maximum_shaft_pitch_deg'], pitch)
            clearance = record['leg_gap_lower_bound_m']
            before = summary['min_leg_clearance_m']
            summary['min_leg_clearance_m'] = clearance if before is None else min(before, clearance)
            for name, gap in maximum.items():
                summary['maximum_patch_gap_m'][name] = max(summary['maximum_patch_gap_m'][name], gap)
    for side, summary in summaries.items():
        static = geometry['contact_at_start'][side]
        summary['unreached'] = [name for name, pad in static['exact_patches'].items() if not pad['passed']]
        # This bound covers the closest triangle-to-shaft gap at any sample.
        # The maximum point drift also bounds the motion of each triangle interior.
        drift = max(row['mounts'][side]['hand_surface_drift_m'] for row in geometry['rows'])
        summary['max_hand_surface_drift_m'] = drift
        summary['unreached_gap_lower_bound_m'] = {
            name: max(0., static['exact_patches'][name]['closest_shaft']['gap_m'] - drift)
            for name in summary['unreached']
        }
        summary['passed'] = bool(summary['retained'] and not summary['maximum_solid_entries'] and
                                 geometry['no_equipment_penetration'] and drift < TOLERANCE_M and
                                 summary['min_leg_clearance_m'] > 0. and
                                 all(value['passed'] for value in static['deformation'].values()) and
                                 static['checks']['hand_crossings'] and static['checks']['arm_crossings'])
    return dict(samples=len(geometry['rows']), body_and_wrist_matrices_identical=True,
                skin_outside_grip_identical=True, sides=summaries)
