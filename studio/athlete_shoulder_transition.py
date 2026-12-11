"""Build a welded, bind-space shoulder transition for offline pose correctives."""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import spsolve

from hand_deformation_lab import dqs
from hand_grip_transport import skin_groups
from hand_influences import subtree


def rest_graph(points, triangles):
    """Lumped area and a nonnegative cotangent Laplacian on distinct welds."""
    a, b, c = points[triangles].transpose(1, 0, 2)
    double_area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    valid = double_area > 1e-12
    a, b, c = a[valid], b[valid], c[valid]
    triangles, double_area = triangles[valid], double_area[valid]
    cotangents = np.column_stack((np.sum((b - a) * (c - a), axis=1),
                                 np.sum((a - b) * (c - b), axis=1),
                                 np.sum((a - c) * (b - c), axis=1))) / double_area[:, None]
    left = np.roll(triangles, -1, axis=1).ravel()
    right = np.roll(triangles, -2, axis=1).ravel()
    rows, columns = np.r_[left, right], np.r_[right, left]
    size = (len(points), len(points))
    adjacency = coo_matrix((np.tile(.5 * cotangents.ravel(), 2), (rows, columns)), shape=size).tocsr()
    adjacency.data = np.maximum(adjacency.data, 0.)
    adjacency.eliminate_zeros()
    # Geodesic support follows every mesh edge, including edges with zero cotangent conductance.
    pairs = np.unique(np.column_stack((rows, columns)), axis=0)
    left, right = pairs.T
    length = np.linalg.norm(points[left] - points[right], axis=1)
    distance = coo_matrix((length, (left, right)), shape=size).tocsr()
    area = np.bincount(triangles.ravel(), np.repeat(double_area / 6., 3), minlength=len(points))
    laplacian = diags(np.asarray(adjacency.sum(axis=1)).ravel()) - adjacency
    return laplacian, distance, area


def diffuse(laplacian, area, initial, selected, length):
    """Solve screened diffusion with the unselected influence rows pinned."""
    boundary = np.unique(laplacian[selected].nonzero()[1])
    boundary = np.setdiff1d(boundary, selected)
    scale = length**2
    system = diags(area[selected]) + scale * laplacian[selected][:, selected]
    rhs = area[selected, None] * initial[selected] - scale * (laplacian[selected][:, boundary] @ initial[boundary])
    result = np.asarray(spsolve(system, rhs)).reshape(len(selected), initial.shape[1])
    if not np.isfinite(result).all() or np.any(result < -1e-10):
        raise ValueError('Invalid shoulder influence field')
    return np.maximum(result, 0.)


class ShoulderTransition:
    """Rebuild the influence gradient on the shoulder, using the original joint operators."""

    def __init__(self, clip, skin, side):
        if side not in ('L', 'R'):
            raise ValueError('Expected a named shoulder side')
        self.triangles = skin['tri']
        attributes = skin['attributes']
        rest, slots, mass = (attributes[key] for key in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'))
        self.rest = rest.astype(float)
        _, first, self.weld = np.unique(np.round(self.rest, 7), axis=0, return_index=True, return_inverse=True)
        points = self.rest[first]
        shoulder, elbow = f'upperarm01.{side}', f'lowerarm01.{side}'
        bind = np.linalg.inv(skin['ibm'].astype(float))
        origin, tip = (bind[skin['names'].index(name), :3, 3] for name in (shoulder, elbow))
        upper_length = np.linalg.norm(tip - origin)
        if not np.isfinite(upper_length) or upper_length <= 1e-6:
            raise ValueError('Degenerate shoulder-to-elbow bind segment')
        arm = subtree(clip.by_name[shoulder], clip.parent)
        distal = subtree(clip.by_name[elbow], clip.parent)
        joint_ids = np.asarray(skin['joints'])
        _, _, self.mixed_faces = skin_groups(self.triangles, joint_ids[slots], mass, arm)
        distal_rows = np.any(np.isin(joint_ids[slots], list(distal)) & (mass > 0.), axis=1)

        # Scale the two-sided rest collar and diffusion length from this bind segment.
        # The call site qualifies the coefficients for the pinned right MPFB fixture.
        relative = points - origin
        axial = relative @ (tip - origin) / upper_length**2
        collar = (axial > -.55) & (axial < .64) & (np.linalg.norm(relative, axis=1) < .79 * upper_length)
        collar[self.weld[distal_rows]] = False
        laplacian, graph, area = rest_graph(points, self.weld[self.triangles])
        seeds = np.unique(self.weld[self.triangles[self.mixed_faces]])
        seeds = seeds[collar[seeds] & (area[seeds] > 0.)]
        if not len(seeds):
            raise ValueError('No mixed shoulder faces inside the bind collar')
        radius, length = .24 * upper_length, .14 * upper_length
        distance = dijkstra(graph, directed=False, indices=seeds, limit=radius, min_only=True)
        selected = np.flatnonzero(collar & (area > 0.) & (distance < radius))
        neighbors = np.unique(np.r_[selected, laplacian[selected].nonzero()[1]])
        sources = np.unique(slots[first[neighbors]][mass[first[neighbors]] > 0.])
        initial = np.zeros((len(points), len(sources)))
        initial[neighbors] = np.stack([np.sum(mass[first[neighbors]] * (slots[first[neighbors]] == slot), axis=1)
                                       for slot in sources], axis=1)
        fitted = diffuse(laplacian, area, initial, selected, length)

        # Keep any original contralateral weights at the same weld and exclude distal drivers.
        # The diffusion may redistribute only the remaining ipsilateral/girdle mass.
        opposite = '.L' if side == 'R' else '.R'
        movable_sources = np.array([joint_ids[slot] not in distal and not skin['names'][slot].endswith(opposite)
                                    for slot in sources])
        original = initial[selected]
        allowed_mass = original[:, movable_sources].sum(axis=1)
        reconstructed = fitted[:, movable_sources]
        divisor = reconstructed.sum(axis=1)
        if np.any((allowed_mass > 0.) & (divisor <= 0.)):
            raise ValueError('Missing proximal drivers in the shoulder collar')
        reconstructed *= np.divide(allowed_mass, divisor, out=np.zeros_like(divisor), where=divisor > 0.)[:, None]
        taper = 1. - distance[selected] / radius
        blend = original.copy()
        blend[:, movable_sources] += (reconstructed - original[:, movable_sources]) * (taper**2 * (3. - 2. * taper))[:, None]
        if not np.allclose(blend.sum(axis=1), 1., atol=2e-7, rtol=0.) or np.any(blend < 0.):
            raise ValueError('Shoulder influence mass changed')

        lookup = np.full(len(first), -1, dtype=int)
        lookup[selected] = np.arange(len(selected))
        self.mobile = lookup[self.weld] >= 0
        self.surface_rows = lookup[self.weld[self.mobile]]
        self.incident_faces = np.flatnonzero(self.mobile[self.triangles].any(axis=1))
        self.normal_rows = np.isin(self.weld, self.weld[self.triangles[self.incident_faces]])
        self.original = dict(skin, attributes=dict(POSITION=points[selected], JOINTS_0=slots[first[selected]],
                                                   WEIGHTS_0=mass[first[selected]]))
        self.diffused = dict(skin, attributes=dict(POSITION=points[selected],
                                                   JOINTS_0=np.broadcast_to(sources, blend.shape), WEIGHTS_0=blend))
        self.details = dict(side=side, bind_segment_m=float(upper_length), geodesic_radius_m=float(radius),
                            diffusion_length_m=float(length), welds=len(selected), position_rows=int(self.mobile.sum()),
                            normal_rows=int(self.normal_rows.sum()), mobile_influence_names=[skin['names'][slot]
                                for slot in sources[movable_sources]], pinned_influence_names=[skin['names'][slot]
                                for slot in sources[~movable_sources]])

    def displacement(self, world):
        """Apply only the difference of the two skin fields, shared by each weld."""
        offset = dqs(self.diffused, world) - dqs(self.original, world)
        delta = np.zeros_like(self.rest)
        delta[self.mobile] = offset[self.surface_rows]
        return delta
