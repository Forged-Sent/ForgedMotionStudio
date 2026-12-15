"""Fit and attach two named neutral wrist mounts on the existing MPFB skin."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, masks, posed_vertices
from hand_contact_fit import minimum_clearance_lift
from hand_deformation_lab import unit
from hand_grip_rig import HandRig, solve_wrist
from hand_grip_study import CONTACT_BANDS, SkinRegions, append_dumbbell, local_axes, snapshot
from hand_grip_transport import PalmAttachment, rigid_frame
from hand_rigid_placement import extrusion, feasible_shifts, shaft_polygon
from hand_transverse_grip import connected_patch
from head_support_validate import convex_components, equipment_triangles
from locomotion import point


@dataclass
class CarryMount:
    name: str
    rig: HandRig
    regions: SkinRegions
    attachment: PalmAttachment
    setup: dict


def attach_dumbbells(doc, blob, implement, implement_blob, mounts, nodes):
    """Share one catalog mesh and instance it under the two anatomical wrists."""
    first, second = mounts
    local = first.attachment.wrist_from_palm @ first.attachment.palm_from_equipment
    binary = append_dumbbell(doc, blob, implement, implement_blob, local)
    scene = doc['scenes'][doc.get('scene', 0)]
    index = scene['nodes'].pop()
    original = doc['nodes'][index]
    original['name'] = first.name
    doc['nodes'][nodes[first.rig.wrist]].setdefault('children', []).append(index)
    local = second.attachment.wrist_from_palm @ second.attachment.palm_from_equipment
    doc['nodes'][nodes[second.rig.wrist]].setdefault('children', []).append(len(doc['nodes']))
    doc['nodes'].append(dict(name=second.name, mesh=original['mesh'], translation=local[:3, 3].tolist(),
                            rotation=Rotation.from_matrix(local[:3, :3]).as_quat().tolist()))
    return binary


def solve_mounts(source, skin, grip_poses, implement):
    """Reuse the bounded digit pose and fit level shafts to the exported palms."""
    geometry = equipment_triangles(*implement)
    parts = sorted(convex_components(geometry), key=lambda part: part['center'][0])
    rotations, arms = {}, {}
    standing = source.world(0.)
    for side, outward in (('L', 1), ('R', -1)):
        rig = HandRig.from_skin(source, skin, side)
        seed = grip_poses[side.lower() + '-neutral']
        if seed['preset'] != 'NEUTRAL_CARRY' or seed['wrist'] != rig.wrist or tuple(seed['arm']) != rig.arm:
            raise ValueError('Unexpected source joint identities for the neutral carry pose')
        origin = point(standing, source.by_name[rig.wrist])
        elbow = point(standing, source.by_name[rig.arm[1]])
        target = solve_wrist(source, standing, rig, origin + [.050*outward, .018, .008],
                             [-outward, 0., 0.], elbow)
        if target.status != 'REACHABLE':
            raise ValueError(f'{side} carry wrist unreachable: {target.reason}')
        fingers = {name for chain in rig.chains.values() for name in chain}
        rotations.update(target.rotations)
        rotations.update({name: seed['rotations_xyzw'][name] for name in sorted(fingers)})
        arms[side] = (rig, target.measurements)
    base = snapshot(source, rotations)
    pose = Clip(base, source.blob).world(0.)
    points = posed_vertices(skin, pose)
    mounts = []
    for side, (rig, wrist_metrics) in arms.items():
        wrist = rigid_frame(pose[source.by_name[rig.wrist]])
        regions = SkinRegions(skin, rig)
        hand = masks(skin, side)['hand']
        matrix, fit = fit_mount(wrist, rig, points, hand, regions, parts)
        palm = np.eye(4)
        palm[:3, :3] = wrist[:3, :3] @ local_axes(rig)
        palm[:3, 3] = points[np.unique(regions.tri[regions.pads['palm']])].mean(axis=0)
        mount = PalmAttachment.bind(wrist, palm, matrix)
        mounts.append(CarryMount(f'Dumbbell.{side}', rig, regions, mount,
                                 dict(wrist_solution=wrist_metrics, fit=fit)))
    return base, mounts, parts


def fit_mount(wrist, rig, points, hand, regions, parts):
    """Bounded rigid seating. Qualify candidate patches and clear actual convex parts."""
    sign = 1 if rig.side == 'L' else -1
    palm_normal = wrist[:3, :3] @ rig.frame['normal']
    palm_faces = regions.tri[regions.pads['palm']]
    center = points[np.unique(palm_faces)].mean(axis=0)
    # Both catalog heads have the same dimensions, so a common anterior
    # positive shaft axis is valid on both sides.
    forward = wrist[:3, :3] @ rig.frame['across']
    forward[1] = 0.
    forward = unit(forward if forward[2] > 0 else -forward)
    polygon = shaft_polygon(parts[1]['triangles'])
    extrusions = list(map(extrusion, parts))
    half = min(-extrusions[0]['right'], extrusions[2]['left'])
    close = points[hand | (np.linalg.norm(points - center, axis=1) < .26)]
    result = None
    for yaw in (0., -8., 8.):
        axis = Rotation.from_rotvec(np.deg2rad(yaw) * np.array([0., sign, 0.])).apply(forward)
        normal = unit(palm_normal - (palm_normal @ axis) * axis)
        up = np.cross(axis, normal)
        axes = np.column_stack((axis, normal, up))
        for radial in (0., -.008, .008, -.016, .016):
            origin = center + radial*up
            local = (close - origin) @ axes
            for axial in (0., -.012, .012, -.024, .024):
                seat = local - [axial, 0., 0.]
                lift = minimum_clearance_lift(seat, parts, [0., 1., 0.], clearance=.0010, maximum=.085)
                if lift is None:
                    continue
                allowed = feasible_shifts(seat - [0., lift, 0.], extrusions, (-.003, .003), clearance=.0006)
                if not any(low < 0 < high for low, high in allowed):
                    continue
                station = origin + axes @ [axial, lift, 0.]
                projected = (points - station) @ axes
                patches = {
                    name: connected_patch(regions.tri, faces, regions.weld, points, projected,
                                          polygon, half, CONTACT_BANDS[name])
                    for name, faces in regions.pads.items()
                }
                counts = {name: len(row['patch_faces']) for name, row in patches.items()}
                score = (sum(row['passed'] for row in patches.values()), counts['palm'],
                         -lift, -abs(axial), -abs(radial), -abs(yaw))
                if result is None or score > result[0]:
                    fitted = np.eye(4)
                    fitted[:3, :3], fitted[:3, 3] = axes, station
                    result = score, fitted, dict(yaw_deg=yaw, pitch_deg=0., lift_m=lift, axial_m=axial,
                                                  radial_m=radial, posed_patch_counts=counts, exposed_half_m=half)
    if result is None:
        raise ValueError('The bounded level dumbbell fit found no nonpenetrating seat')
    return result[1], result[2]
