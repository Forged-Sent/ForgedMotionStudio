"""Read-only diagnostics for a fixed MCP/palm-web neighborhood.

Orientation is measured against a declared transported frame, never against a
fixed camera/rest normal. A surface triangle in 3D has no absolute inversion
sign. These diagnostics do not confer anatomical or collision acceptance.
"""
import numpy as np
from scipy.spatial.transform import Rotation

WITNESS = (38395, 47559)


def _geometry(rest, triangles):
    rest = np.asarray(rest, dtype=float)
    triangles = np.asarray(triangles)
    if rest.ndim != 2 or rest.shape[1] != 3 or not np.isfinite(rest).all():
        raise ValueError('Expected finite rest positions')
    if (triangles.ndim != 2 or triangles.shape[1] != 3
            or not np.issubdtype(triangles.dtype, np.integer)
            or np.any(triangles < 0) or np.any(triangles >= len(rest))):
        raise ValueError('Invalid triangle indices')
    return rest, triangles.astype(np.int64, copy=False)


def _edges(faces):
    return np.unique(np.sort(np.concatenate(
        (faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]])), axis=1), axis=0)


def _normals(points, triangles):
    p = points[triangles]
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    length = np.linalg.norm(cross, axis=1)
    return cross / np.maximum(length[:, None], 1e-30), length / 2


def _root_samples(rest, data, half_span):
    """Fixed, disjoint majority-influence vertex samples near each MCP plane."""
    groups = {}
    names = data['names']
    indices = np.asarray(data['attributes']['JOINTS_0'], dtype=int)
    weights = np.asarray(data['attributes']['WEIGHTS_0'], dtype=float)
    bind = np.linalg.inv(data['ibm'])
    for digit, label in ((2, 'index'), (3, 'middle')):
        joint_name = f'finger{digit}-1.L'
        chain = (f'metacarpal{digit-1}.L', joint_name)
        if any(name not in names for name in chain):
            return {'available': False, 'reason': 'Required MCP names absent'}
        k = names.index(joint_name)
        mass = np.sum(weights * np.isin(indices, [names.index(n) for n in chain]), axis=1)
        longitudinal = (rest - bind[k, :3, 3]) @ bind[k, :3, 1]
        groups[label] = np.flatnonzero((mass >= .7) & (np.abs(longitudinal) <= half_span))
    groups.update(available=all(len(groups[n]) for n in ('index', 'middle')),
                  half_span_m=float(half_span), minimum_root_mass=.7)
    return groups


def prepare_web(rest, triangles, data, witness=WITNESS, rings=2,
                root_half_span_m=.012):
    """Freeze a one-ring and broader topological neighborhood in the rest mesh.

    The broader region is graph distance from the witness, not an anatomical
    segmentation. Root samples are a separate, fixed rest-space selection.
    Reuse this preparation across candidate poses and weights for matched views.
    """
    rest, triangles = _geometry(rest, triangles)
    witness = np.asarray(witness)
    if (witness.shape != (2,) or not np.issubdtype(witness.dtype, np.integer)
            or witness[0] == witness[1] or np.any(witness < 0)
            or np.any(witness >= len(rest))):
        raise ValueError('Invalid witness edge')
    if not isinstance(rings, int) or not 1 <= rings <= 4:
        raise ValueError('Expected one to four fixed topological rings')
    if not np.isfinite(root_half_span_m) or root_half_span_m <= 0:
        raise ValueError('Invalid root sample half-span')
    one_ring = np.flatnonzero(np.any(np.isin(triangles, witness), axis=1))
    incident = np.flatnonzero(np.sum(np.isin(triangles, witness), axis=1) == 2)
    if not len(incident):
        raise ValueError('Witness vertices are not joined by an edge')
    vertices = witness
    for _ in range(rings):
        broader = np.flatnonzero(np.any(np.isin(triangles, vertices), axis=1))
        vertices = np.unique(triangles[broader])
    all_edges = np.sort(np.concatenate((triangles[:, [0, 1]],
                    triangles[:, [1, 2]], triangles[:, [2, 0]])), axis=1)
    face_ids = np.tile(np.arange(len(triangles)), 3)
    wanted = {tuple(edge) for edge in _edges(triangles[broader])}
    adjacency = {edge: [] for edge in wanted}
    for edge, face in zip(all_edges, face_ids):
        key = tuple(edge)
        if key in adjacency:
            adjacency[key].append(int(face))
    _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)
    seam_groups = []
    for group in np.unique(weld[vertices]):
        ids = np.flatnonzero(weld == group)
        if len(ids) > 1:
            seam_groups.append(ids)
    return dict(rest=rest.copy(), triangles=triangles.copy(), witness=witness.copy(),
                incident_faces=incident, one_ring=one_ring, broader=broader,
                rings=rings, adjacency=adjacency, seam_groups=seam_groups,
                root_samples=_root_samples(rest, data, root_half_span_m))


def _transported_normals(rest_normals, faces, data, world):
    """Rotate each rest normal by mean-influence, hemisphere-aligned DQ rotation.

    This is an independent material-frame indicator, not the exact Jacobian of
    spatially varying DQS. Translation has no role in transporting a normal.
    """
    operators = np.asarray([world[j] for j in data['joints']]) @ data['ibm']
    rotations = operators[:, :3, :3]
    if (not np.isfinite(operators).all()
            or np.max(np.abs(rotations.transpose(0, 2, 1) @ rotations - np.eye(3))) > 1e-5
            or np.any(np.linalg.det(rotations) <= 0)):
        raise ValueError('Transport requires proper rigid skin operators')
    q = Rotation.from_matrix(rotations).as_quat()
    indices = np.asarray(data['attributes']['JOINTS_0'])
    weights = np.asarray(data['attributes']['WEIGHTS_0'], dtype=float)
    if (indices.shape != weights.shape or not np.issubdtype(indices.dtype, np.integer)
            or np.any(indices < 0) or np.any(indices >= len(q))
            or not np.isfinite(weights).all() or np.any(weights < 0)
            or np.max(np.abs(weights.sum(axis=1) - 1)) > 1e-6):
        raise ValueError('Invalid transport influence data')
    result = []
    for face, normal in zip(faces, rest_normals):
        mass = np.zeros(len(q))
        np.add.at(mass, indices[face].ravel(), weights[face].ravel() / 3)
        reference = q[mass.argmax()]
        blended = np.sum(q * (mass * np.where(q @ reference < 0, -1., 1.))[:, None], axis=0)
        length = np.linalg.norm(blended)
        if length < 1e-8:
            raise ValueError('Degenerate transported frame')
        blended /= length
        v = 2 * np.cross(blended[:3], normal)
        result.append(normal + blended[3] * v + np.cross(blended[:3], v))
    return np.asarray(result)


def _signed_dihedral(points, faces, edge):
    """Use the first face's directed shared edge; invariant to proper rotations."""
    normals, areas = _normals(points, faces)
    a, b = map(int, edge)
    directions = []
    for face in faces:
        directed = {(int(face[k]), int(face[(k + 1) % 3])) for k in range(3)}
        directions.append(1 if (a, b) in directed else -1)
    if directions[0] == directions[1]:
        return None, False
    vector = (points[b] - points[a]) * directions[0]
    length = np.linalg.norm(vector)
    if length < 1e-12 or np.any(areas < 1e-18):
        return None, True
    vector /= length
    angle = np.degrees(np.arctan2(np.dot(vector, np.cross(normals[0], normals[1])),
                                 np.dot(normals[0], normals[1])))
    return float(angle), True


def _nearest(points, first, second):
    best = np.inf
    pair = None
    for start in range(0, len(first), 128):
        ids = first[start:start + 128]
        squared = np.sum((points[ids, None] - points[second][None]) ** 2, axis=2)
        i, j = np.unravel_index(np.argmin(squared), squared.shape)
        if squared[i, j] < best:
            best, pair = squared[i, j], (int(ids[i]), int(second[j]))
    return float(np.sqrt(best)), list(pair)


def measure_web(rest, posed, triangles, data, world, prepared=None):
    """Return JSON-ready local measurements; intentionally no overall PASS flag."""
    rest, triangles = _geometry(rest, triangles)
    posed = np.asarray(posed, dtype=float)
    if posed.shape != rest.shape or not np.isfinite(posed).all():
        raise ValueError('Expected finite posed positions matching rest geometry')
    if prepared is None:
        prepared = prepare_web(rest, triangles, data)
    if (not np.array_equal(rest, prepared['rest'])
            or not np.array_equal(triangles, prepared['triangles'])):
        raise ValueError('Prepared diagnostic does not match the rest mesh')
    regions = {}
    for label, ids in (('one_ring', prepared['one_ring']), ('broader_region', prepared['broader'])):
        faces = triangles[ids]
        rn, ra = _normals(rest, faces)
        pn, pa = _normals(posed, faces)
        transported = _transported_normals(rn, faces, data, world)
        dots = np.clip(np.sum(transported * pn, axis=1), -1, 1)
        face_records = []
        for k, (face_id, vertices) in enumerate(zip(ids, faces)):
            valid = ra[k] > 1e-18 and pa[k] > 1e-18
            face_records.append(dict(face_id=int(face_id), vertices=vertices.tolist(),
                rest_area_m2=float(ra[k]), posed_area_m2=float(pa[k]),
                area_ratio=float(pa[k] / ra[k]) if ra[k] > 1e-18 else None,
                transported_frame_normal_dot=float(dots[k]) if valid else None,
                transported_frame_reversal=bool(dots[k] < 0) if valid else None,
                posed_normal=pn[k].tolist(), transported_rest_normal=transported[k].tolist()))
        edges = _edges(faces)
        rl = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
        pl = np.linalg.norm(posed[edges[:, 1]] - posed[edges[:, 0]], axis=1)
        edge_records = []
        dihedrals = []
        for k, edge in enumerate(edges):
            edge_records.append(dict(vertices=edge.tolist(), rest_length_m=float(rl[k]),
                posed_length_m=float(pl[k]), ratio=float(pl[k] / rl[k]) if rl[k] > 1e-12 else None,
                ordinary_edge=bool(rl[k] >= .0005)))
            adjacent = prepared['adjacency'][tuple(edge)]
            entry = dict(vertices=edge.tolist(), incident_faces=adjacent,
                         manifold_interior=len(adjacent) == 2)
            if len(adjacent) == 2:
                before, consistent = _signed_dihedral(rest, triangles[adjacent], edge)
                after, _ = _signed_dihedral(posed, triangles[adjacent], edge)
                delta = None
                if before is not None and after is not None:
                    delta = float((after - before + 180) % 360 - 180)
                entry.update(consistent_winding=consistent, rest_degrees=before,
                             posed_degrees=after, wrapped_change_degrees=delta)
            dihedrals.append(entry)
        valid_edges = rl >= .0005
        ratios = pl[valid_edges] / rl[valid_edges]
        regions[label] = dict(vertex_ids=np.unique(faces).tolist(), face_ids=ids.tolist(),
            edges=edge_records, faces=face_records, signed_dihedrals=dihedrals,
            minimum_ordinary_edge_ratio=float(ratios.min()) if len(ratios) else None,
            maximum_ordinary_edge_ratio=float(ratios.max()) if len(ratios) else None,
            ordinary_edges_below_half=int(np.sum(ratios < .5)),
            ordinary_edges_above_two=int(np.sum(ratios > 2)),
            nondegenerate_faces_below_tenth_area=int(np.sum((ra > 1e-12) & (pa < .1 * ra))))
    edge = prepared['witness']
    rest_length = np.linalg.norm(rest[edge[1]] - rest[edge[0]])
    posed_length = np.linalg.norm(posed[edge[1]] - posed[edge[0]])
    influences = {}
    for vertex in np.unique(triangles[prepared['one_ring']]):
        merged = {}
        for joint, weight in zip(data['attributes']['JOINTS_0'][vertex], data['attributes']['WEIGHTS_0'][vertex]):
            if weight > 0:
                name = data['names'][int(joint)]
                merged[name] = merged.get(name, 0.) + float(weight)
        influences[str(int(vertex))] = merged
    seams = []
    for group in prepared['seam_groups']:
        initial = np.linalg.norm(rest[group, None] - rest[group][None], axis=2).max()
        current = np.linalg.norm(posed[group, None] - posed[group][None], axis=2).max()
        seams.append(dict(vertices=group.tolist(), rest_max_gap_m=float(initial), posed_max_gap_m=float(current)))
    samples = prepared['root_samples']
    separation = dict(available=bool(samples['available']),
        scope='Nearest sampled vertices in fixed majority-influence MCP slabs; not triangle clearance, contact or penetration.')
    if samples['available']:
        a, b = samples['index'], samples['middle']
        initial, initial_pair = _nearest(rest, a, b)
        current, pair = _nearest(posed, a, b)
        separation.update(index_vertex_ids=a.tolist(), middle_vertex_ids=b.tolist(),
            half_span_m=samples['half_span_m'], minimum_root_mass=samples['minimum_root_mass'],
            rest_minimum_m=initial, rest_nearest_pair=initial_pair,
            posed_minimum_m=current, posed_nearest_pair=pair,
            posed_nearest_pair_rest_distance_m=float(np.linalg.norm(rest[pair[0]] - rest[pair[1]])))
    else:
        separation['reason'] = samples.get('reason', 'No samples in one or both MCP slabs')
    return dict(schema='hand-mcp-web-metrics/1',
        scope='Fixed rest neighborhoods; sampled geometry diagnostics, no anatomical or inversion approval.',
        orientation_scope='Normal dot against mean-influence DQ-transported rest frame; reversal is a frame-relative fold indicator, not proof of volumetric inversion.',
        witness=dict(vertices=edge.tolist(), incident_faces=prepared['incident_faces'].tolist(),
            rest_length_m=float(rest_length), posed_length_m=float(posed_length),
            ratio=float(posed_length / rest_length) if rest_length > 1e-12 else None),
        broader_topological_rings=prepared['rings'], **regions, influences=influences,
        coincident_rest_groups=dict(rounding_decimals=7, groups=seams,
            maximum_posed_gap_m=max((s['posed_max_gap_m'] for s in seams), default=0.),
            scope='Coincident rest-position groups touching the broader patch; no global continuity guarantee.'),
        sampled_root_separation=separation)


def bisect_onset(evaluate_ratio, lower, upper, threshold=.5, iterations=24):
    """Bracket one threshold crossing; does not prove global first visual onset."""
    if (not np.isfinite([lower, upper, threshold]).all() or lower >= upper
            or not isinstance(iterations, int) or not 1 <= iterations <= 60):
        raise ValueError('Invalid onset bracket')
    def evaluate(value):
        result = float(evaluate_ratio(value))
        if not np.isfinite(result):
            raise ValueError('Nonfinite onset measurement')
        return result
    low_value, high_value = evaluate(lower), evaluate(upper)
    if low_value < threshold or high_value >= threshold:
        raise ValueError('Expected passing lower and failing upper threshold endpoints')
    for _ in range(iterations):
        midpoint = (lower + upper) / 2
        value = evaluate(midpoint)
        if value >= threshold:
            lower, low_value = midpoint, value
        else:
            upper, high_value = midpoint, value
    return dict(passing_parameter=float(lower), failing_parameter=float(upper),
        passing_ratio=low_value, failing_ratio=high_value, threshold=float(threshold),
        iterations=iterations,
        scope='One numerical crossing bracket; caller must establish a preceding scan and a single crossing. Not visual onset.')
