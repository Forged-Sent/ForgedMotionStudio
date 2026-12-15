"""Refine a fixed-shaft grip seed on the named MPFB thumb and its actual skin."""

from copy import deepcopy

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from athlete_hand_surface import crossings as incident_crossings
from hand_capabilities_validate import posed_vertices, trs
from hand_deformation_lab import unit
from hand_grip_study import PARTS, measure
from hand_index_pad_diagnostics import enters_solid
from hand_lab_export import add
from hand_rigid_placement import extrusion, patch_samples, shaft_polygon, triangle_normals
from hand_transverse_grip import CONTACT_BANDS, connected_patch


CONTROLS = ('cmc_adduction', 'cmc_palmar_opposition', 'cmc_twist', 'mcp_flexion', 'ip_flexion')
# Construction limits for refinement of an already bounded seed. They are not
# clinical ranges of motion. Test distinct starts on either side of the shaft.
BOUNDS_DEG = ((-20., -23., -32., -22., -18.), (38., 34., 32., 39., 36.))
STARTS_DEG = ((-19., 27., -20., -3., 22.), (8., 11., 13., 0., 5.))
CLEARANCE_M = .00030
RETAIN = ('palm', 'little')


def thumb_axes(rig):
    """Signed CMC palm-plane, opposition and longitudinal directions, followed by MCP/IP flexion."""
    cmc, mcp, ip = rig.chains['thumb']
    first_ray = unit(rig.pivot(mcp) - rig.pivot(cmc))
    palm = rig.frame['normal']
    sweep = float(np.cross(palm, first_ray) @ rig.frame['up'])
    if abs(sweep) < 1e-5:
        raise ValueError('Degenerate thumb adduction direction')
    adduction = np.sign(sweep) * palm
    opposition = unit(np.cross(first_ray, palm))
    longitudinal = unit(np.cross(adduction, opposition))
    to_cmc = rig.joints[cmc]['wrist_from_joint'][:3, :3].T
    cmc_axes = to_cmc @ np.column_stack((adduction, opposition, longitudinal))
    flexion = [rig.joints[joint]['wrist_from_joint'][:3, :3].T @ dofs[-1]['axis']
               for joint, dofs in zip((mcp, ip), rig.fingers['thumb']['dofs'][1:], strict=True)]
    return cmc_axes, flexion


def retained_faces(required, measured):
    return {name: sorted(set(ids) - set(measured[name]['patch_faces'])) for name, ids in required.items()}


def solid_entry_faces(points, triangles, part):
    """Find exact body triangle interiors entering a convex equipment component."""
    box_min, box_max = part['triangles'].min(axis=(0, 1)), part['triangles'].max(axis=(0, 1))
    faces = points[triangles]
    nearby = np.flatnonzero(((faces.max(axis=1) >= box_min) & (faces.min(axis=1) <= box_max)).all(axis=1))
    return [int(i) for i in nearby if enters_solid(faces[i], part['normals'], part['offsets'])]


class FixedShaftThumb:
    """Pose only the three thumb joints with the wrist, handle and other digits fixed."""

    def __init__(self, seed, supported_skin, regions, parts, equipment, exposed_half, required):
        self.seed = seed
        self.data = supported_skin
        self.regions = regions
        self.parts = parts
        self.equipment = equipment
        self.half = exposed_half
        self.required = required
        self.polygon = shaft_polygon(parts[1]['triangles'])
        self.solids = [extrusion(part) for part in parts]
        rig = regions.rig
        self.names = rig.chains['thumb']
        self.nodes = [seed.by_name[name] for name in self.names]
        if ([seed.parent[node] for node in self.nodes] != [seed.by_name[rig.wrist], *self.nodes[:-1]] or
                any(parent in self.nodes and child not in self.nodes for child, parent in seed.parent.items())):
            raise ValueError('Unexpected hierarchy below the named MPFB wrist')
        self.axes, self.flexion = thumb_axes(rig)
        self.local = [seed.local(i, 0.) for i in self.nodes]
        self.initial = [Rotation.from_quat(q) for _, q, _ in self.local]

        world = seed.world(0.)
        inverse = np.linalg.inv(equipment)
        self.parent = inverse @ np.asarray(world[seed.by_name[rig.wrist]])
        self.base = self.equipment_local(posed_vertices(supported_skin, world))
        attributes = supported_skin['attributes']
        slots = [supported_skin['names'].index(name) for name in self.names]
        weights = np.column_stack([(attributes['WEIGHTS_0'] * (attributes['JOINTS_0'] == slot)).sum(axis=1)
                                   for slot in slots])
        self.active = weights.any(axis=1)
        self.weights = weights[self.active].T[:, :, None]
        rest = np.c_[attributes['POSITION'][self.active], np.ones(self.active.sum())]
        self.joint_points = np.einsum('kij,nj->kni', supported_skin['ibm'][slots], rest)
        self.fixed = self.base[self.active] - self.skin_contribution([inverse @ np.asarray(world[i]) for i in self.nodes])
        self.pad = supported_skin['tri'][regions.pads['thumb']]
        edges, lengths, faces, areas = regions.deformation['hand']
        active_edges = self.active[edges].any(axis=1)
        active_faces = self.active[faces].any(axis=1) & (areas > 1e-12)
        self.edges, self.lengths = edges[active_edges], lengths[active_edges]
        self.faces, self.areas = faces[active_faces], areas[active_faces]

    def equipment_local(self, points):
        return (points - self.equipment[:3, 3]) @ self.equipment[:3, :3]

    def rotations(self, degrees):
        angles = np.deg2rad(degrees)
        offsets = [self.axes @ angles[:3], self.flexion[0] * angles[3], self.flexion[1] * angles[4]]
        return {name: (seed * Rotation.from_rotvec(offset)).as_quat()
                for name, seed, offset in zip(self.names, self.initial, offsets, strict=True)}

    def skin_contribution(self, transforms):
        posed = np.einsum('kij,knj->kni', np.asarray(transforms), self.joint_points)[:, :, :3]
        return (posed * self.weights).sum(axis=0)

    def posed(self, degrees):
        points = self.base.copy()
        transforms, parent = [], self.parent
        for q, (translation, _, scale) in zip(self.rotations(degrees).values(), self.local, strict=True):
            parent = parent @ np.asarray(trs(translation, q, scale))
            transforms.append(parent)
        points[self.active] = self.fixed + self.skin_contribution(transforms)
        return points

    def solid_margins(self, points):
        # Largest convex halfspace distance has the correct inside/outside
        # sign. Exact triangular clearance is measured after the search.
        x, yz = points[:, 0], points[:, 1:]
        return np.concatenate([np.maximum((yz @ part['radial_normals'].T - part['radial_offsets']).max(axis=1),
                                          np.maximum(part['left'] - x, x - part['right'])) for part in self.solids])

    def score(self, degrees):
        points = self.posed(degrees)
        signed = self.solid_margins(points[self.active])
        penetration = np.maximum(CLEARANCE_M - signed, 0.)
        ratios = np.linalg.norm(points[self.edges[:, 1]] - points[self.edges[:, 0]], axis=1) / self.lengths
        faces = points[self.faces]
        twice_area = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
        area = twice_area / (2 * self.areas)
        pad = points[self.pad]
        normals, _ = triangle_normals(pad)
        gap, opposition, _ = patch_samples(pad, normals, self.polygon, self.half)
        axial = np.maximum(np.abs(pad[:, :, 0]).max(axis=1) - self.half + .001, 0.)
        pad_error = (np.maximum(gap.max(axis=1) - .004, 0.) + 2 * axial) * 1000.
        pad_error += np.maximum(opposition.max(axis=1) + .57, 0.) * 8.
        return np.r_[np.sort(penetration)[-48:] * 4000., np.sort(pad_error)[:8] * 2.,
                     np.maximum(.53 - ratios, 0.) * 100., np.maximum(ratios - 1.95, 0.) * 100.,
                     np.maximum(.11 - area, 0.) * 100., degrees * .027]

    def predict(self, degrees):
        """Broad screen for an exact, exported candidate. Never issues a verdict."""
        points = self.posed(degrees)
        results = {name: connected_patch(self.data['tri'], self.regions.pads[name], self.regions.weld,
                                         points, points, self.polygon, self.half, CONTACT_BANDS[name])
                   for name in (*self.required, 'thumb')}
        world = points @ self.equipment[:3, :3].T + self.equipment[:3, 3]
        minimum = float(self.solid_margins(points[self.active]).min())
        shape = self.regions.shape(world)
        missing = retained_faces(self.required, results)
        promising = (minimum > 0. and all(row['passed'] for row in shape.values()) and
                     results['thumb']['passed'] and not any(missing.values()))
        return dict(promising=promising, closest_halfspace_m=minimum,
                    contact_faces={name: len(row['patch_faces']) for name, row in results.items()},
                    missing_faces=missing, deformation=shape)

    def trials(self):
        for start in STARTS_DEG:
            result = least_squares(self.score, start, bounds=BOUNDS_DEG, max_nfev=90, ftol=1e-4)
            yield result.x, dict(start_deg=list(start), degrees=result.x.tolist(), objective=float(result.cost),
                                 evaluations=result.nfev, termination=int(result.status), **self.predict(result.x))

    def export(self, degrees, weights):
        document, binary = deepcopy(self.seed.gltf), bytearray(self.seed.blob)
        for name, q in self.rotations(degrees).items():
            document['nodes'][self.seed.by_name[name]]['rotation'] = q.tolist()
        if weights is not None:
            (body_node,) = [node for node in document['nodes'] if 'skin' in node]
            primitive, = document['meshes'][body_node['mesh']]['primitives']
            primitive['attributes']['WEIGHTS_0'] = add(document, binary, weights, 'VEC4')
            document['buffers'][0]['byteLength'] = len(binary)
        return document, binary


def check_contacts(points, regions, equipment, parts, exposed_half, required, active):
    """Grade real triangles, anatomical pads, and exact retention of earlier contacts."""
    outcome = measure(points, regions, equipment, parts, exposed_half)
    local = (points - equipment[:3, 3]) @ equipment[:3, :3]
    loss = retained_faces(required, outcome['pads'])
    entries = {name: solid_entry_faces(local, regions.tri, part) for name, part in zip(PARTS, parts, strict=True)}
    for name, ids in entries.items():
        outcome['equipment'][name]['entering_face_count'] = len(ids)
        outcome['equipment'][name]['entering_face_ids'] = ids
    affected_faces = np.flatnonzero(active[regions.tri].any(axis=1))
    incident = incident_crossings(points, regions.tri, regions.weld, [affected_faces])
    outcomes = outcome['checks']
    outcomes.update(retained_seed_contacts=not any(loss.values()), thumb_patch=outcome['pads']['thumb']['passed'],
                    solid_clear=not any(entries.values()), incident_body_clear=not incident['proper'])
    outcome['incident_body_crossings'] = incident
    outcome['lost_seed_contact_faces'] = loss
    outcome['thumb_refinement_pass'] = all(outcomes[k] for k in outcomes if k != 'all_required_patches')
    return outcome
