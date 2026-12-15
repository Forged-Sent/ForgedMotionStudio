"""Author a bounded corrective for one held pad on an exact MPFB wrist mount."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import MATRIX_TOLERANCE, posed_vertices
from hand_coupled_grip_ik import connected_triplets, subset_body
from hand_deformation_lab import dqs
from hand_fold_basis import MAX_PROJECTION_M
from hand_grip_transport import rigid_frame
from hand_index_pad_corrective import local_shape
from hand_index_pad_diagnostics import face_margins
from hand_oriented_skin import OrientedPatch
from hand_reusable import skin_linear
from hand_rigid_placement import extrusion, shaft_polygon
from hand_skin_support import posed_world, rotation_axes
from hand_thumb_contact import check_contacts
from hand_transverse_grip import CONTACT_BANDS, FINGERS


PALM_BLEND_M = .018
PAD_BLEND_M = .007
PAD_TRAVEL_LIMIT_M = .003
TARGET_GAP_M = .00165


def full_welds(support, mask):
    return mask & support.whole_welds(mask)[support.weld]


def distance_from(support, origin, limit, scope=None):
    """Welded rest-surface distance with an optional local edge domain."""
    if not len(origin):
        return np.full(len(support.rest), np.inf)
    edges = support.edges
    if scope is not None:
        edges = edges[scope[support.first][edges].any(axis=1)]
    a, b = edges.T
    length = np.linalg.norm(support.rest[support.first[a]] - support.rest[support.first[b]], axis=1)
    graph = coo_matrix((length, (a, b)), shape=(len(support.first),) * 2).tocsr()
    distance = dijkstra(graph, directed=False, indices=np.unique(support.weld[origin]), min_only=True, limit=limit)
    return distance[support.weld]


def smooth01(value):
    u = np.clip(value, 0., 1.)
    return u*u*(3. - 2.*u)


def seat_distal(points, support, regions, digit, selected, shaft, exposed_half):
    """Seat a welded, distal-facing patch against the actual polygonal sides."""
    face_ids = regions.pads[digit]
    faces = support.tri[face_ids]
    polygon = shaft_polygon(shaft['triangles'])
    _, _, gap, dot, exposed = face_margins(points[faces], polygon, exposed_half, CONTACT_BANDS[digit])
    triplets = connected_triplets(faces, support.weld)
    eligible = ((dot <= -.5) & exposed).all(axis=1)
    triplets = triplets[eligible[triplets].all(axis=1)]
    if not len(triplets):
        raise ValueError(f'The held {digit} has no opposed three-face pad target')
    worst_gap = gap.max(axis=1)[triplets].max(axis=1)
    best = triplets[worst_gap.argmin()]
    distance = distance_from(support, faces[best].ravel(), PAD_BLEND_M)
    mass = regions.rig.joint_mass[regions.rig.chains[digit][-1]]
    strength = smooth01(1. - distance / PAD_BLEND_M) * np.clip((mass - .76) / .20, 0., 1.)
    allowed = full_welds(support, selected & (abs(points[:, 0]) < exposed_half) & (strength > 0.))
    rows = np.flatnonzero(allowed)
    radial = np.linalg.norm(points[rows, 1:], axis=1)
    if not len(rows) or np.any(radial <= 0.):
        raise ValueError(f'The held {digit} has no distal pad seating support')
    directions = points[rows, 1:] / radial[:, None]
    profile = extrusion(shaft)
    slopes = directions @ (profile['radial_normals'] / profile['radial_offsets'][:, None]).T
    target = 1. / slopes.max(axis=1) + TARGET_GAP_M
    travel = np.clip(radial - target, 0., PAD_TRAVEL_LIMIT_M) * strength[rows]
    delta = np.zeros_like(points)
    delta[rows, 1:] = -directions * travel[:, None]
    delta = delta[support.first][support.weld]
    active = np.any(delta != 0., axis=1)
    if not active.any():
        raise ValueError(f'The held {digit} has no nonzero pad seating field')
    after = points + delta
    geometry = local_shape(support.rest, points, after, support.tri, active)
    if (geometry['faces_reversed'] or geometry['min_edge_ratio'] < .5 or
            geometry['max_edge_ratio'] > 2. or geometry['min_triangle_area_ratio'] < .1):
        raise ValueError(f'The held {digit} pad field exceeds local deformation limits')
    return after, dict(target_faces=face_ids[best].tolist(), target_worst_gap_m=float(worst_gap.min()),
                       maximum_delta_m=float(travel.max()), local_geometry=geometry)


def held_pad(clip, skin, regions, support, equipment_node, parts, half, required, digit, degrees):
    """Evaluate a prescribed held flexion pose before baking its support."""
    rig = regions.rig
    degrees = np.asarray(degrees, dtype=float)
    if (clip.tracks or digit not in FINGERS or digit in required or 'palm' not in required or
            not required['palm'] or degrees.shape != (3,) or not np.isfinite(degrees).all() or
            np.any(degrees < 0.) or np.any(degrees > [55., 105., 83.])):
        raise ValueError('Expected a held MPFB digit and a fixed set of retained patch faces')
    chain = rig.chains[digit]
    axes = dict(rotation_axes(rig))
    rotations = {clip.by_name[name]: (rig.joints[name]['neutral'] *
                 Rotation.from_rotvec(axes[name] * np.deg2rad(angle))).as_quat()
                 for name, angle in zip(chain, degrees, strict=True)}

    original_world = clip.world(0.)
    equipment = np.asarray(original_world[clip.by_name[equipment_node]])
    if (clip.parent.get(clip.by_name[equipment_node]) != clip.by_name[rig.wrist] or
            not np.allclose(equipment, rigid_frame(equipment), atol=MATRIX_TOLERANCE, rtol=0.)):
        raise ValueError('The implement must be a child of the calibrated wrist')
    world = posed_world(clip, rotations, 0.)
    original = posed_vertices(skin, original_world)
    before = posed_vertices(skin, world)
    affected = np.any(np.column_stack([rig.joint_mass[name] > 0. for name in chain]), axis=1)
    protected = np.unique(support.tri[np.concatenate(list(required.values()))])
    protected = protected[affected[protected]]
    selected = affected.copy()
    selected[protected] = False
    selected = full_welds(support, selected)
    if not selected.any() or np.any(affected & ~support.sides[rig.side].surface):
        raise ValueError('Held digit influence reaches outside its calibrated hand')
    revised, _ = support.smoothed_weights()
    reference = subset_body(skin, selected)
    reference['attributes']['WEIGHTS_0'] = revised[selected]
    surface = before.copy()
    surface[selected] = dqs(reference, world)
    taper = smooth01(distance_from(support, protected, PALM_BLEND_M, scope=affected) / PALM_BLEND_M)
    surface[affected] = original[affected] + (surface[affected] - original[affected]) * taper[affected, None]

    movable = full_welds(support, selected & support.sides[rig.side].projection)
    projector = OrientedPatch(support, movable, edge_floor=.515, area_floor=.115)
    projected, projection = projector.project(surface, skin_linear(skin, world), iterations=320)
    if (projection['maximum_displacement_m'] > MAX_PROJECTION_M or
            projection['remaining_projection_error_m'] > 1e-5):
        raise ValueError(f'Held {digit} signed projection exceeded its bound: {projection}')

    basis = equipment[:3, :3]
    centered = (projected - equipment[:3, 3]) @ basis
    seated, seating = seat_distal(centered, support, regions, digit, selected, parts[1], half)
    result = before.copy()
    result[affected] = (seated[affected] @ basis.T) + equipment[:3, 3]
    if np.linalg.norm(result[protected] - original[protected], axis=1).max(initial=0.) >= 1e-6:
        raise ValueError('Held pad changed a protected contact vertex')
    checked = check_contacts(result, regions, equipment, parts, half, required, affected)
    if not checked['pads'][digit]['passed'] or not checked['thumb_refinement_pass']:
        raise ValueError(f'Held {digit} failed preflight: {checked["checks"]}')
    return rotations, world, before, result, dict(projection=projection, seating=seating,
                                                  retained_faces=required, pad=checked['pads'][digit])
