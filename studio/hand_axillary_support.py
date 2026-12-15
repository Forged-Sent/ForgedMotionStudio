"""Refit the four existing lattice weights on the material surface around the axilla."""

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix, eye, hstack, kron, vstack

from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_held_diagnose import ring_distances
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges
from hand_elbow_surface import read
from squat_pelvis_shape import signed_angles, unit


PARENT = output_path('astra3-arm-proof')
PINS = {
    'held.glb': '60fa50f710fbd94c556bba26a400c6c84fa9bfec2de9d541dee3ccfe09decc3a',
    'support-map.npz': '628154f3db29cc591e81466da79a487a5f814455249ef92c6c48cddaf7cc459a',
    'geometry.json': 'e850485952f6382fd1f536f4a106fc3bd42b694ac2add76420c9dbcb8c3680bb',
}


def corner_derivative(ids, gradients, count):
    """One scalar measurement per row, differentiated by XYZ at each corner."""
    columns = ids[:, :, None]*3 + np.arange(3)
    rows = np.broadcast_to(np.arange(len(ids))[:, None, None], columns.shape)
    return coo_matrix((gradients.ravel(), (rows.ravel(), columns.ravel())),
                      shape=(len(ids), count*3)).tocsr()


def hinge_edges(tri, weld, hinges):
    left, right = weld[tri[hinges]].transpose(1, 0, 2)
    shared = (left[:, :, None] == right[:, None, :]).any(axis=2)
    if np.any(shared.sum(axis=1) != 2):
        raise ValueError('Expected two common welded corners at every hinge')
    return tri[hinges[:, 0]][shared].reshape(-1, 2)


def signed_gradient(points, tri, hinges, common):
    """Signed angle derivative from the two oriented normals, valid at a flat hinge."""
    corners = points[tri]
    cross = np.cross(corners[:, 1]-corners[:, 0], corners[:, 2]-corners[:, 0])
    normal = unit(cross)
    lengths = np.linalg.norm(cross, axis=1)
    edge = unit(points[common[:, 1]] - points[common[:, 0]])
    result = []
    for faces, sign in ((hinges[:, 0], -1.), (hinges[:, 1], 1.)):
        t = corners[faces]
        v = sign*np.cross(edge, normal[faces])/lengths[faces, None]
        g1 = np.cross(t[:, 2]-t[:, 0], v)
        g2 = np.cross(v, t[:, 1]-t[:, 0])
        result.append(np.stack((-g1-g2, g1, g2), axis=1))
    return np.rad2deg(np.concatenate(result, axis=1))


def fit_weights(start, checkpoint, rest, triangles, hinges, common, coordinate_map, weights, envelope):
    """Bound the worst hinge in degrees. Verify each tangent step on the nonlinear surface."""
    reference = fold_angles(checkpoint, triangles, hinges)
    parent_angle = signed_angles(start, triangles, hinges, common)
    margin = MAX_FOLD_INCREASE_DEG - .5
    cap = reference + margin
    angle_min = np.maximum(-cap, parent_angle-margin)
    angle_max = np.minimum(cap, parent_angle+margin)
    edges = np.unique(np.sort(np.column_stack((triangles.ravel(), np.roll(triangles, -1, axis=1).ravel())),
                              axis=1), axis=0)
    lengths = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
    keep = lengths >= .0005
    edges, lengths = edges[keep], lengths[keep]
    size = weights.size
    # Unit-sum deltas, the same four slots, at most 0.12 total mass transfer.
    budget = .06 * envelope[:, None]
    lower = -np.minimum(weights * .99, budget).ravel()
    upper = np.where(weights > 0, budget, 0.).ravel()
    identity = eye(size, format='csr')
    total = kron(eye(len(weights)), np.ones((1, 4)), format='csr')
    equality = hstack((total, csr_matrix((len(weights), size+1))), format='csr')
    absolute = vstack((hstack((identity, -identity)), hstack((-identity, -identity)))).tocsr()
    absolute = hstack((absolute, csr_matrix((2*size, 1)))).tocsr()
    cost = np.r_[np.zeros(size), np.full(size, .0001), 1.]

    def evaluate(delta):
        points = start + (coordinate_map @ delta).reshape(-1, 3)
        angle = signed_angles(points, triangles, hinges, common)
        vector = points[edges[:, 1]] - points[edges[:, 0]]
        ratio = np.linalg.norm(vector, axis=1) / lengths
        violation = max(0., float(np.max(angle-angle_max)), float(np.max(angle_min-angle)),
                        100*float(np.max(.505-ratio)),
                        100*float(np.max(ratio-1.99)))
        return points, angle, vector, ratio, violation

    delta = np.zeros(size)
    history = []
    for _ in range(20):
        points, angle, vector, ratio, violation = evaluate(delta)
        history.append(dict(max_added_fold_deg=float(np.max(abs(angle)-reference)),
                            max_parent_turn_deg=float(np.max(abs(angle-parent_angle))),
                            worst_constraint=violation, min_ratio=float(ratio.min()),
                            max_ratio=float(ratio.max())))
        if violation < .02:
            break
        derivative = signed_gradient(points, triangles, hinges, common)
        angular = corner_derivative(triangles[hinges].reshape(-1, 6), derivative,
                                    len(points)) @ coordinate_map
        edge_gradient = vector / (ratio*lengths**2)[:, None]
        stretch = corner_derivative(edges, np.stack((-edge_gradient, edge_gradient), axis=1),
                                    len(points)) @ coordinate_map
        constraints = vstack((angular, -angular, -100*stretch, 100*stretch)).tocsr()
        rhs = np.r_[angle_max-angle, angle-angle_min, 100*(ratio-.505), 100*(1.99-ratio)] + constraints @ delta
        limits = hstack((constraints, csr_matrix((len(rhs), size)), -np.ones((len(rhs), 1))))
        result = linprog(cost, A_ub=vstack((limits, absolute)), b_ub=np.r_[rhs, np.zeros(2*size)],
                         A_eq=equality, b_eq=np.zeros(len(weights)), method='highs',
                         bounds=list(zip(lower, upper)) + [(0., None)]*(size+1))
        if not result.success:
            raise ValueError(result.message)
        history[-1]['tangent_residual'] = float(result.x[-1])
        # Retain only a step that improves the exact nonlinear surface.
        steps = [delta + (result.x[:size]-delta)*s for s in (1., .5, .25, .125, .0625)]
        best = min(steps, key=lambda step: evaluate(step)[-1])
        if evaluate(best)[-1] >= violation - 1e-6:
            break
        delta = best
    return delta.reshape(weights.shape), history


def refit_axilla(source, field, mobile):
    for name, sha in PINS.items():
        if digest(PARENT/name) != sha:
            raise ValueError(f'Unexpected lattice control {name}')
    control = case_data(PARENT/'held.glb')
    report = read(PARENT/'geometry.json')
    with np.load(PARENT/'support-map.npz', allow_pickle=False) as mapping:
        vertices, anchors, centers, rotations, slots, weights = (
            mapping[k] for k in ('vertices', 'bind_m', 'held_m', 'held_rotations', 'support_slots', 'weights'))
    np.testing.assert_array_equal(vertices, np.flatnonzero(mobile))
    source_hinges = fold_edges(field, mobile)
    original = fold_angles(source['posed'], field.tri, source_hinges)
    baseline = fold_angles(control['posed'], field.tri, source_hinges)
    failed = source_hinges[baseline-original > MAX_FOLD_INCREASE_DEG]
    np.testing.assert_array_equal(failed, [r['faces'] for r in report['fold_failures']])

    # Grow on welded mesh edges. Two sheets close in XYZ do not share a correction
    # unless connected locally on the actual skin. The outer collar is pinned.
    rings = ring_distances(field.weld[field.tri], np.unique(field.weld[field.tri[failed]]))
    active = mobile & (rings[field.weld] < 4)
    welds, first = np.unique(field.weld[active], return_index=True)
    representatives = np.flatnonzero(active)[first]
    rows = np.searchsorted(vertices, representatives)
    local_hinges = fold_edges(field, active)
    face_ids, hinges = np.unique(local_hinges, return_inverse=True)
    ids, triangles = np.unique(field.tri[face_ids], return_inverse=True)
    moving = np.flatnonzero(active[ids])
    columns = np.searchsorted(welds, field.weld[ids[moving]])
    mapped = np.searchsorted(vertices, ids[moving])
    data = source['data']
    x = static_morphed_body(source['g'], source['b'], data)['attributes']['POSITION'][ids[moving]]
    index = slots[mapped]
    positions = centers[index] + np.einsum('nsij,nsj->nsi', rotations[index], x[:, None]-anchors[index])
    # Centering avoids cancellation of a large common world-space translation.
    offset = (positions - positions.mean(axis=1, keepdims=True)).transpose(0, 2, 1)
    row = np.broadcast_to((3*moving[:, None] + np.arange(3))[:, :, None], offset.shape)
    column = np.broadcast_to((4*columns[:, None] + np.arange(4))[:, None, :], offset.shape)
    coordinate_map = coo_matrix((offset.ravel(), (row.ravel(), column.ravel())),
                                shape=(3*len(ids), 4*len(rows))).tocsr()
    common = np.searchsorted(ids, hinge_edges(field.tri, field.weld, local_hinges))
    delta, history = fit_weights(control['posed'][ids], source['posed'][ids], data['attributes']['POSITION'][ids],
                                 triangles.reshape(-1, 3), hinges.reshape(-1, 2), common, coordinate_map,
                                 weights[rows], 1-rings[welds]/4)
    changed = weights.copy()
    local_rows = np.flatnonzero(active[vertices])
    changed[local_rows] += delta[np.searchsorted(welds, field.weld[vertices[local_rows]])]
    np.testing.assert_allclose(changed.sum(axis=1), 1., rtol=0, atol=1e-10)
    if (changed < 0).any() or np.abs(changed-weights).sum(axis=1).max() > .24000001:
        raise ValueError('Invalid axillary weight transfer')
    details = dict(inputs=PINS, original_failed_faces=failed.tolist(), local_hinges=len(local_hinges),
                   eligible_welds=len(welds), changed_welds=int((abs(delta).max(axis=1)>1e-10).sum()),
                   max_mass_transferred=float(abs(delta).sum(axis=1).max()/2),
                   fit=history, solver_sha256=digest(__file__))
    return (anchors, rotations, centers, slots, changed, report['spacing_m']), details


def decoded_parent_turn(field, mobile, held):
    hinges = fold_edges(field, mobile)
    common = hinge_edges(field.tri, field.weld, hinges)
    parent = case_data(PARENT/'held.glb')
    angles = [signed_angles(case['posed'], field.tri, hinges, common) for case in (parent, held)]
    turn = abs((angles[1] - angles[0] + 180) % 360 - 180)
    k = int(turn.argmax())
    return dict(hinges=len(hinges), max_signed_change_deg=float(turn[k]), faces=hinges[k].tolist(),
                failures=int((turn > MAX_FOLD_INCREASE_DEG).sum()))
