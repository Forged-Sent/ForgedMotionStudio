"""Offline MPFB grip calibration and transfer from a reviewed held surface."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import MATRIX_TOLERANCE, masks, posed_vertices, trs
from hand_coupled_grip_ik import subset_body
from hand_deformation_lab import unit
from hand_grip_study import PARTS, local_axes
from hand_grip_transport import PalmAttachment, rigid_frame
from hand_index_feasibility import pad_witness
from hand_loaded_pad import smooth01
from hand_rigid_placement import extrusion, patch_samples, shaft_polygon, triangle_normals
from hand_skin_support import COORDINATES, posed_world, rotation_axes
from hand_thumb_contact import check_contacts
from head_support_validate import convex_components
from heatsy_gltf import accessor


def equipment_triangles_at(clip, name):
    """Read every indexed triangle from an explicitly named implement node."""
    node = clip.nodes[clip.by_name[name]]
    faces = []
    for primitive in clip.gltf['meshes'][node['mesh']]['primitives']:
        if primitive.get('mode', 4) != 4:
            raise ValueError('Grip equipment requires triangle primitives')
        positions = accessor(clip.gltf, clip.blob, primitive['attributes']['POSITION'])
        indices = accessor(clip.gltf, clip.blob, primitive['indices']).reshape(-1, 3)
        faces.append(positions[indices.astype(int)])
    return np.concatenate(faces).astype(float)


def proper(matrix):
    matrix = np.asarray(matrix, dtype=float)
    frame = rigid_frame(matrix)
    if not np.allclose(matrix, frame, atol=MATRIX_TOLERANCE, rtol=0):
        raise ValueError('Grip frames require proper rigid transforms')
    return frame


@dataclass
class ShaftGrip:
    """Three exact catalog surfaces, with the shaft along equipment-local X."""

    faces: np.ndarray
    parts: list
    exposed_half_m: float
    shaft_ids: np.ndarray
    polygon: np.ndarray

    @classmethod
    def from_triangles(cls, faces):
        parts = sorted(convex_components(faces), key=lambda part: part['center'][0])
        negative, shaft, positive = map(extrusion, parts)
        half = min(-negative['right'], positive['left'])
        if not (0. < half <= min(-shaft['left'], shaft['right']) and
                shaft['radius'] < min(negative['radius'], positive['radius'])):
            raise ValueError('Expected a transverse shaft exposed between two larger heads')
        # Facet IDs are in the embedded mesh's original triangle order.
        shaft_faces = {face.tobytes() for face in parts[1]['triangles']}
        shaft_ids = np.array([i for i, face in enumerate(faces)
                              if np.ptp(face[:, 0]) > 1e-8 and face.tobytes() in shaft_faces], dtype=int)
        if not len(shaft_ids):
            raise ValueError('No exposed shaft triangles')
        return cls(faces, parts, half, shaft_ids, shaft_polygon(parts[1]['triangles']))

    def check_mesh(self, clip, name):
        if not np.array_equal(equipment_triangles_at(clip, name), self.faces):
            raise ValueError('Embedded equipment differs from the calibrated shaft and heads')

    def mirror(self):
        """Use the actual axially symmetric tool under a reflected hand."""
        flip = np.diag([-1., 1., 1., 1.])
        # Cap triangulations need not reflect onto the same triangles. Require
        # matching support planes and vertices on each convex part separately.
        for original, mirrored in zip(self.parts, reversed(self.parts), strict=True):
            vertices = np.unique(original['triangles'].reshape(-1, 3), axis=0)
            reflected = np.unique(mirrored['triangles'].reshape(-1, 3), axis=0) @ flip[:3, :3]
            if (len(vertices) != len(reflected) or
                    cKDTree(vertices).query(reflected)[0].max() > 1e-7):
                raise ValueError('Equipment does not support the requested axial reflection')
        return flip

    def inspect(self, points, regions, pose, required, affected):
        """Measure six regions against the shaft and both actual head meshes."""
        pose = proper(pose)
        result = check_contacts(points, regions, pose, self.parts, self.exposed_half_m, required, affected)
        local = (points - pose[:3, 3]) @ pose[:3, :3]
        for name, ids in regions.pads.items():
            pad = result['pads'][name]
            patch = np.asarray(pad['patch_faces'], dtype=int)
            witness_ids = patch if len(patch) else ids
            witness = pad_witness(local, regions.tri, witness_ids, self.faces[self.shaft_ids], self.shaft_ids)
            if len(patch):
                triangles = local[regions.tri[patch]]
                normals, _ = triangle_normals(triangles)
                _, opposition, _ = patch_samples(triangles, normals, self.polygon, self.exposed_half_m)
                pad['least_opposed_normal_dot'] = float(opposition.max())
            pad['lateral_witness'] = witness
        result['contact_pass'] = (result['checks']['all_required_patches'] and result['thumb_refinement_pass']
                                  and all(result['equipment'][key]['shaft_or_head_surface_gap_m'] > 0.
                                          for key in (PARTS[0], PARTS[-1])))
        return result


def bind_by_name(data):
    return dict(zip(data['names'], np.linalg.inv(data['ibm'].astype(float)), strict=True))


def hand_welds(data, side):
    rest = data['attributes']['POSITION']
    _, first, inverse = np.unique(np.round(rest, 7), axis=0, return_index=True, return_inverse=True)
    regions = masks(data, side)
    selected = regions['hand'] | regions['wrist_boundary']
    full = np.bincount(inverse, weights=selected) == np.bincount(inverse)
    return inverse, first, np.flatnonzero(full)


def oriented_faces(tri, weld_ids, relabel, reverse=False):
    mapped = relabel[weld_ids[tri]]
    mapped = mapped[(mapped >= 0).all(axis=1)]
    if reverse:
        mapped = mapped[:, [0, 2, 1]]
    offsets = (mapped.argmin(axis=1)[:, None] + np.arange(3)) % 3
    return sorted(map(tuple, np.take_along_axis(mapped, offsets, axis=1)))


@dataclass
class RegisteredSurface:
    """One frozen reference at an exact topology, grip seat and finger pose."""

    source_side: str
    target_side: str
    asset: object
    data: dict
    points: np.ndarray
    rest_map: np.ndarray
    target_rows: np.ndarray
    source_rows: np.ndarray
    correspondence: dict

    @classmethod
    def bind(cls, donor, donor_data, donor_points, source_side, target_data, target_side,
             rest_map, tolerance_m=1e-5):
        if source_side not in ('R', 'L') or target_side not in ('R', 'L') or donor.tracks:
            raise ValueError('Source must be a held, explicitly named hand')
        mirrored = source_side != target_side
        rest_map = np.asarray(rest_map, dtype=float)
        handed = np.diag([-1. if mirrored else 1., 1., 1.])
        if (rest_map.shape != (4, 4) or not np.isfinite(rest_map).all() or
                not np.array_equal(rest_map[:3, :3], handed) or not np.array_equal(rest_map[3], [0., 0., 0., 1.]) or
                not 0. < tolerance_m <= 1e-5):
            raise ValueError('Expected the MPFB lateral axis and measured rest translation')
        da, df, dg = hand_welds(donor_data, source_side)
        ta, tf, tg = hand_welds(target_data, target_side)
        src = donor_data['attributes']['POSITION'][df[dg]] @ handed + rest_map[:3, 3]
        dst = target_data['attributes']['POSITION'][tf[tg]]
        distance, mapped = cKDTree(src).query(dst)
        _, back = cKDTree(dst).query(src)
        if (len(dg) != len(tg) or not len(tg) or distance.max() >= tolerance_m or
                not np.array_equal(back[mapped], np.arange(len(tg)))):
            raise ValueError('Held surface lacks a unique welded rest correspondence')
        source_labels = np.full(len(df), -1)
        target_labels = np.full(len(tf), -1)
        source_labels[dg] = np.arange(len(dg))
        target_labels[tg] = mapped
        source_faces = oriented_faces(donor_data['tri'], da, source_labels, reverse=mirrored)
        target_faces = oriented_faces(target_data['tri'], ta, target_labels)
        if not source_faces or source_faces != target_faces:
            raise ValueError('Held surface uses a different welded topology or winding')
        source_mask = source_labels[da] >= 0
        split_error = np.linalg.norm(donor_points[source_mask] - donor_points[df[da[source_mask]]], axis=1).max()
        if split_error >= tolerance_m:
            raise ValueError('Held surface contains separated seam duplicates')
        target_rows = np.flatnonzero(target_labels[ta] >= 0)
        source_rows = df[dg[target_labels[ta[target_rows]]]]
        return cls(source_side, target_side, donor, donor_data, donor_points, rest_map, target_rows, source_rows,
                   dict(welds=len(tg), faces=len(target_faces), maximum_rest_error_m=float(distance.max()),
                        maximum_source_seam_m=float(split_error)))

    def reference_at(self, clip, world, rig, data, shape, shaft, donor_node,
                     blend_from_m, blend_to_m):
        """Register the reference to a solved wrist and seed the original bones."""
        if self.target_side != rig.side or not blend_from_m < blend_to_m:
            raise ValueError('Invalid grip side or wrist blend support')
        source, target = bind_by_name(self.data), bind_by_name(data)
        source_world = self.asset.world(0.)
        source_wrist = 'wrist.' + self.source_side
        source_hand = proper(source_world[self.asset.by_name[source_wrist]])
        wrist = proper(world[clip.by_name[rig.wrist]])
        posed_map = wrist @ np.linalg.solve(target[rig.wrist], self.rest_map @ source[source_wrist]
                                             @ np.linalg.inv(source_hand))
        tool = posed_map @ proper(source_world[self.asset.by_name[donor_node]])
        if self.source_side != self.target_side:
            tool = tool @ shaft.mirror()
        tool = proper(tool)
        local_target = self.points[self.source_rows] @ posed_map[:3, :3].T + posed_map[:3, 3]
        along = rig.points[self.target_rows] @ rig.frame['up']
        blend = smooth01((along - blend_from_m) / (blend_to_m - blend_from_m))
        points = shape.copy()
        points[self.target_rows] += blend[:, None] * (local_target - points[self.target_rows])
        candidates = self.target_rows[blend > 0.]

        rotations, errors = {}, {}
        for name in (*rig.metacarpals, *(joint for chain in rig.chains.values() for joint in chain)):
            donor_name = name[:-1] + self.source_side
            node, old = clip.by_name[name], self.asset.by_name[donor_name]
            target_parent = clip.parent[node]
            donor_parent = self.asset.parent[old]
            if self.asset.nodes[donor_parent]['name'] != clip.nodes[target_parent]['name'][:-1] + self.source_side:
                raise ValueError('Held surface changes the anatomical hierarchy at ' + name)
            desired = posed_map @ np.asarray(source_world[old]) @ np.linalg.solve(
                source[donor_name], np.linalg.solve(self.rest_map, target[name]))
            parent = proper(world[target_parent])
            rotations[node] = Rotation.from_matrix(parent[:3, :3].T @ desired[:3, :3]).as_quat()
            world = posed_world(clip, rotations, 0.)
            errors[name] = float(np.linalg.norm(world[node][:3, 3] - desired[:3, 3]))
        return tool, points, candidates, rotations, errors


def fit_reference(clip, data, rig, points, rotations, movable):
    """Fit the original chain orientations before constructing skin residuals."""
    axes = dict(rotation_axes(rig))
    results = {}
    rotations = rotations.copy()
    for digit_index, (digit, phalanges) in enumerate(rig.chains.items()):
        ray = (rig.metacarpals[digit_index - 1],) if digit_index else ()
        names = (*ray, *phalanges)
        nodes = [clip.by_name[name] for name in names]
        world = posed_world(clip, rotations, 0.)
        total = sum(rig.joint_mass[name] for name in names)
        selected = movable[total[movable] > .15]
        if not len(selected):
            raise ValueError('No weighted skin to fit for ' + digit)
        index = selected[len(selected) // 240::max(1, len(selected) // 450)]
        relevant = subset_body(data, index)
        scale = (.25 + .75 * total[index])[:, None]
        previous = [Rotation.from_quat(rotations[node]) for node in nodes]
        transforms = [clip.local(node, 0.) for node in nodes]
        # These bound retargeting increments around the reviewed grasp seed.
        # They do not establish a physiological range for any joint.
        limits_deg = ([[18., 12., 12.]] if ray else []) + [[25., 15., 12.], [30., 10., 8.], [30., 10., 8.]]
        limits = np.deg2rad(limits_deg).ravel()
        bases = [np.eye(3)] if ray else []
        for name in phalanges:
            flex = axes[name]
            twist = unit(np.array([0., 1., 0.]) - flex * flex[1])
            bases.append(np.column_stack((flex, twist, np.cross(flex, twist))))

        def articulation(values):
            return [(base * Rotation.from_rotvec(basis @ turn)).as_quat()
                    for base, basis, turn in zip(previous, bases, values.reshape(-1, 3), strict=True)]

        def residual(values):
            parent = world[clip.parent[nodes[0]]]
            for joint, (t, _, s), q in zip(nodes, transforms, articulation(values), strict=True):
                parent = world[joint] = parent @ np.asarray(trs(t, q, s))
            delta = posed_vertices(relevant, world) - points[index]
            magnitude = np.linalg.norm(delta, axis=1)[:, None]
            # Penalize the worst surface mismatches more than the median.
            return np.r_[(scale * (1. + (magnitude / .006)**2) * delta * 1000.).ravel(), 4. * values / limits]

        initial = np.zeros(len(limits))
        error = float(np.linalg.norm(residual(initial)))
        fit = least_squares(residual, initial, bounds=(-limits, limits), ftol=5e-5, max_nfev=65, diff_step=2e-5)
        if not fit.success:
            raise ValueError('Chain fit did not converge for ' + digit)
        rotations.update(zip(nodes, articulation(fit.x), strict=True))
        results[digit] = dict(joints=names, coordinates_deg=np.rad2deg(fit.x).reshape(-1, 3).tolist(),
                              initial_residual=error, final_residual=float(np.linalg.norm(fit.fun)),
                              samples=len(index), evaluations=fit.nfev)
    return rotations, results


def mount_for(rig, wrist, implement, points, palm_faces, triangles):
    """Attach at the area-weighted measured palm, with the original wrist fixed."""
    palm = np.eye(4)
    palm[:3, :3] = proper(wrist)[:3, :3] @ local_axes(rig)
    faces = points[triangles[palm_faces]]
    _, areas = triangle_normals(faces)
    palm[:3, 3] = np.average(faces.mean(axis=1), axis=0, weights=areas)
    return PalmAttachment.bind(wrist, palm, implement)


def arm_frames(clip, world, rig):
    upper, elbow, forearm, wrist = (proper(world[clip.by_name[name]]) for name in rig.arm)
    hinge = unit(np.cross(elbow[:3, 3] - upper[:3, 3], wrist[:3, 3] - elbow[:3, 3]))
    axis = unit(wrist[:3, 3] - forearm[:3, 3])
    return dict(wrist=rig.wrist, elbow=rig.arm[1], forearm=rig.arm[2],
                elbow_axis_local=(elbow[:3, :3].T @ hinge).tolist(),
                forearm_axis_local=(forearm[:3, :3].T @ axis).tolist(),
                forearm_axis_in_wrist=(wrist[:3, :3].T @ axis).tolist(),
                palm_normal_world=(wrist[:3, :3] @ rig.frame['normal']).tolist(),
                wrist_world=wrist.tolist(), palm_axes_in_wrist=local_axes(rig).tolist(),
                axes={coordinate: dict(joint=name, local_unit=axis.tolist())
                      for coordinate, (name, axis) in zip(COORDINATES, rotation_axes(rig), strict=True)},
                phalanx_joints=rig.chains, metacarpals=rig.metacarpals)
