"""Offline rounded flexion of an anchored two-bone skin transition."""

from copy import deepcopy

import numpy as np
from scipy.spatial.transform import Rotation

from hand_deformation_lab import unit
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse


def rounded_hinge(offsets, axis, tangent, angle, half_width):
    """Carry rest cross-sections along a circular fillet between two rigid rays."""
    if not 0. < angle < np.pi or not np.isfinite(half_width) or not 0. < half_width:
        raise ValueError('Expected a nonzero hinge bend and transition width')
    distance = offsets @ tangent
    u = np.clip(.5 * (1. + distance / half_width), 0., 1.)
    radius = half_width / np.tan(.5 * angle)
    # Match the velocities at the two joins, as well as the positions and frames.
    speed = 2. * half_width / (radius * angle)
    angle_at_section = angle * (u + (speed - 1.) * u * (1. - u) * (1. - 2. * u))
    turn = Rotation.from_rotvec(angle_at_section[:, None] * axis)
    cross_section = offsets - distance[:, None] * tangent
    end_direction = Rotation.from_rotvec(angle * axis).apply(tangent)
    centre = ((radius * np.sin(angle_at_section) - half_width)[:, None] * tangent
              + (2. * radius * np.sin(.5 * angle_at_section)**2)[:, None] * np.cross(axis, tangent)
              + np.minimum(distance + half_width, 0.)[:, None] * tangent
              + np.maximum(distance - half_width, 0.)[:, None] * end_direction)
    return centre + turn.apply(cross_section)


def hinge_surface(skin, world, points, support, chain, pinned, half_width, fade):
    """Replace the pair's linear blend inside a welded, anchored support region."""
    if not 0. < fade <= half_width:
        raise ValueError('Expected a finite fade inside the hinge width')
    slots = [skin['names'].index(name) for name in chain]
    binds = skin['ibm'][slots].astype(float)
    operators = [world[skin['joints'][slot]] @ bind for slot, bind in zip(slots, binds, strict=True)]
    parent, hinge, _ = operators
    relative = np.linalg.solve(parent, hinge)
    rotation = relative[:3, :3]
    pivot, tip = np.linalg.inv(binds)[1:, :3, 3]
    if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-5, rtol=0)
            or abs(np.linalg.det(rotation) - 1.) > 1e-5
            or np.linalg.norm(rotation @ pivot + relative[:3, 3] - pivot) > 1e-6):
        raise ValueError('Hinge pose must be rigid and preserve the calibrated pivot')
    vector = Rotation.from_matrix(rotation).as_rotvec()
    angle = np.linalg.norm(vector)
    if angle < 1e-7:
        return points.copy(), np.zeros(len(points), dtype=bool)
    axis = vector / angle
    tangent = tip - pivot
    tangent = unit(tangent - (tangent @ axis) * axis)
    raw = support.rest.astype(float)
    proximal, flexed = [(support.weights * (support.joints == slot)).sum(axis=1) for slot in slots[:2]]
    total = proximal + flexed
    offsets = raw - pivot
    distances = offsets @ tangent
    distance = abs(distances)
    mixed = (proximal > 0.) & (flexed > 0.)
    selected = (total > .25) & ((distance < half_width + fade) | (mixed & (distance < 1.5 * half_width + fade)))
    selected[pinned] = False
    selected &= support.whole_welds(selected)[support.weld]
    if not selected.any():
        raise ValueError('The hinge has no movable welded skin')
    # Retain contributions from other influences, including the next joint.
    original_pair = (proximal[selected, None] * raw[selected]
                     + flexed[selected, None] * (raw[selected] @ rotation.T + relative[:3, 3]))
    arc = pivot + rounded_hinge(offsets[selected], axis, tangent, angle, half_width)
    delta = (total[selected, None] * arc - original_pair) @ parent[:3, :3].T
    t = np.clip((half_width + fade - abs(distances[selected])) / fade, 0., 1.)[:, None]
    result = points.copy()
    result[selected] += t*t*(3. - 2.*t) * delta
    return result, selected


def bake_hinge_surface(document, binary, skin, world, before, after, support):
    """Store one static pre-skin shape for a fixed local articulation."""
    result, blob = deepcopy(document), bytearray(binary)
    (node,) = [node for node in result['nodes'] if 'skin' in node]
    mesh = result['meshes'][node['mesh']]
    primitive, = mesh['primitives']
    if 'targets' in primitive or 'weights' in mesh or 'weights' in node:
        raise ValueError('Expected an uncorrected mesh for this fixed-pose bake')
    delta = after - before
    active = np.any(delta != 0., axis=1)
    if not active.any() or not np.isfinite(delta).all():
        raise ValueError('Expected a finite local skin correction')
    one_ring = support.tri[active[support.tri].any(axis=1)]
    normal_rows = np.isin(support.weld, support.weld[one_ring].ravel())
    linear = skin_linear(skin, world)
    singular = float(np.linalg.svd(linear[active | normal_rows], compute_uv=False).min())
    if singular < .05:
        raise ValueError('Ill-conditioned hinge skin operator')
    normal_delta = (smooth_normals(after, support.tri, support.weld) -
                    smooth_normals(before, support.tri, support.weld))
    position, normal = np.zeros_like(delta), np.zeros_like(delta)
    position[active] = np.linalg.solve(linear[active], delta[active, :, None])[..., 0]
    normal[normal_rows] = np.linalg.solve(linear[normal_rows], normal_delta[normal_rows, :, None])[..., 0]
    primitive['targets'] = [dict(POSITION=sparse(result, blob, position), NORMAL=sparse(result, blob, normal))]
    mesh['weights'] = [1.]
    mesh.setdefault('extras', {})['targetNames'] = ['AnchoredHingeSkin']
    result['buffers'][0]['byteLength'] = len(blob)
    return result, blob, dict(position_rows=int(active.sum()), normal_rows=int(normal_rows.sum()),
                              maximum_posed_delta_m=float(np.linalg.norm(delta, axis=1).max()),
                              minimum_operator_singular_value=singular)
