"""Bound strict posterior knee piercings over both support fractions at squat depth."""
import argparse
import json
from pathlib import Path

import numpy as np

from hand_capabilities_validate import Clip, body, load, posed_vertices, sha
from hand_elbow_diagnostics import crossing_flags
from squat_contact_build import dump
from squat_knee_support import ABDOMEN, ABDOMEN_SHA, skin, source, support_fields
from squat_residual_audit import incident_pairs
from squat_residuals import CONTROL


def bottom_witnesses(run, data, points):
    """Use the seven target pairs and disjoint newcomers on the decoded trial."""
    audit = json.loads((run / 'crossings/audit.json').read_bytes())
    evidence = run / 'crossings/pairs.npz'
    if (sha(evidence) != audit['pairs_sha256'] or audit['parent_sha256'] != ABDOMEN_SHA
            or audit['candidate_sha256'] != sha(run / ABDOMEN.name)):
        raise ValueError('Crossing readback does not identify this trial and its control')
    history = CONTROL.parent / 'crossings/pairs.npz'
    if sha(history) != '44ca91694be51a5a524ab36b355b75b7dac362fac0d1cb6d4400ea8fd834dc46':
        raise ValueError('Unexpected frozen pelvis history')
    with np.load(history, allow_pickle=False) as archive:
        flags = archive['witnesses']
        targets = flags[(flags[:, 0] == 92) & (flags[:, 1] == 0) & (flags[:, 4] & 2 != 0), 2:4]
        seconds = archive['seconds'][92]
    with np.load(evidence, allow_pickle=False) as archive:
        flags = archive['witnesses']
        incoming = flags[(flags[:, 0] == 92) & (flags[:, 1] == 0) & (flags[:, 4] == 2), 2:4]
        if seconds != archive['seconds'][92]:
            raise ValueError('Candidate bottom time differs from the original audit')
    pairs = np.concatenate((targets, incoming))
    proper, _ = crossing_flags(points, data['tri'], pairs)
    if len(targets) != 7 or not proper[:7].all() or proper[7:].any():
        raise ValueError('Seven bottom targets and observed incoming pairs must reproduce')
    return pairs, len(targets), seconds


def material_displacements(data, world):
    """Affine directions in exact-weight LBS and a bound on packed float32 error."""
    joints, weights, weld, fields = support_fields(data)
    rest = np.unique(data['attributes']['POSITION'].astype(float), axis=0)
    rest4 = np.c_[rest, np.ones(len(rest))]
    matrices = np.asarray([world[node] for node in data['joints']]) @ data['ibm']
    direction = np.zeros((2, len(rest), 3))
    # Metres of Euclidean uncertainty. Double precision skin evaluation and
    # the subtraction of world points are padded separately from float32 weights.
    error = np.full(len(rest), 1e-12)
    for region, ids, slot, support, mass in fields:
        donor = joints[ids, slot]
        before = np.einsum('nij,nj->ni', matrices[donor, :3], rest4[ids])
        after = rest4[ids] @ matrices[support, :3].T
        if (np.any(mass < 0) or np.any(mass > weights[ids, slot])
                or np.max(np.abs(matrices)) > 10 or np.max(np.abs(rest4)) > 10):
            raise ValueError('Material or coordinate bounds exceed rounding assumptions')
        direction[0 if region == 'thigh' else 1, ids] = mass[:, None] * (after - before)
        # Transfer rounds once and its donor remainder rounds once. For every
        # fraction in [0,1], each absolute weight error is bounded by 2^-24.
        error[ids] += (np.linalg.norm(after - before, axis=1) +
                       np.linalg.norm(before, axis=1)) * 2**-24
    return direction[:, weld], error[weld]


def corner_witnesses(data, points, direction, measured):
    """Find other absent-at-control pairs for the far ends of the same rectangle."""
    tri = data['tri']
    _, weld = np.unique(data['attributes']['POSITION'], axis=0, return_inverse=True)
    moved = np.any(direction != 0, axis=(0, 2))
    outside = ~moved[tri].any(1)
    faces = np.flatnonzero(~outside)
    def proper(p):
        return incident_pairs(p, tri, weld[tri], faces, outside)[0]
    baseline = proper(points)
    observed = set()
    for a, b in [(1, 0), (0, 1), (1, 1)]:
        observed.update(proper(points + a*direction[0] + b*direction[1]))
    extra = sorted(observed - baseline - set(map(tuple, measured.tolist())))
    return np.concatenate((measured, np.asarray(extra, dtype=int).reshape(-1, 2)))


def determinants(points):
    """Möller–Trumbore numerators for a segment (s,e) and a triangle (a,b,c)."""
    start, end, a, b, c = points.transpose(1, 0, 2)
    ray, left, right, offset = end - start, b - a, c - a, start - a
    h, q = np.cross(ray, right), np.cross(offset, left)
    dot = lambda x, y: np.einsum('ij,ij->i', x, y)
    return np.stack((dot(left, h), dot(offset, h), dot(ray, q), dot(right, q)), axis=1)


def margins(values):
    det, u, v, t = values.T
    eps = 1e-6  # Same open barycentric and segment limits as segment_triangle_hits.
    return np.stack((det, u - eps*det, v - eps*det, (1-eps)*det - u - v,
                     t - eps*det, (1-eps)*det - t), axis=1)


def error_bounds(corners, position_error):
    # For a triple product of affine vectors, each norm attains its maximum
    # bound at a corner of the strength rectangle (convexity of the norm).
    # Expand det(a+da,b+db,c+dc) and bound its seven error terms.
    vectors = [(1, 0), (3, 2), (4, 2), (0, 2)]  # ray, left, right, offset
    length = np.array([np.linalg.norm(corners[:, :, j] - corners[:, :, i], axis=-1).max(0)
                       for j, i in vectors])
    error = np.array([position_error[:, j] + position_error[:, i] for j, i in vectors])
    def bound(i, j, k):
        a, b, c = length[[i, j, k]]
        da, db, dc = error[[i, j, k]]
        return (da*(b+db)*(c+dc) + a*db*(c+dc) + a*b*dc
                + 1e-11*(a*b*c + 1e-12))
    d, u, v, t = [bound(*indices) for indices in ((1, 0, 2), (3, 0, 2), (0, 3, 1), (2, 3, 1))]
    return np.stack((d + 1e-14, u + 1e-6*d, v + 1e-6*d, d+u+v, t + 1e-6*d, d+t), axis=1)


def bernstein_bounds(points, direction, error, tri, pairs):
    """Each strict-hit margin is a tensor polynomial of degree at most (3,3)."""
    ids = []
    for edge_face, other in [(0, 1), (1, 0)]:
        for edge in range(3):
            ids.append(np.column_stack((tri[pairs[:, edge_face]][:, [edge, (edge+1) % 3]],
                                        tri[pairs[:, other]])))
    ids = np.stack(ids, axis=1).reshape(-1, 5)
    base = points[ids]
    thigh, calf = direction[:, ids]
    corners = np.stack([base, base+thigh, base+calf, base+thigh+calf])
    tolerances = error_bounds(corners, error[ids])
    knots = np.linspace(0., 1., 4)
    basis = np.stack(((1-knots)**3, 3*knots*(1-knots)**2,
                      3*(1-knots)*knots**2, knots**3), axis=1)
    inverse = np.linalg.inv(basis)
    samples = np.array([[margins(determinants(base+a*thigh+b*calf)) for b in knots] for a in knots])
    coefficients = np.einsum('ip,pqek,jq->ijek', inverse, samples, inverse)
    return coefficients, tolerances


def halves(values, axis):
    a, b, c, d = np.moveaxis(values, axis, 0)
    ab, bc, cd = (a+b)/2, (b+c)/2, (c+d)/2
    lo, hi = (ab+bc)/2, (bc+cd)/2
    middle = (lo+hi)/2
    return np.stack([a, ab, lo, middle], axis=axis), np.stack([middle, hi, cd, d], axis=axis)


def cover(coefficients, error, pairs, target_count, max_depth=7):
    """Signed Bernstein coefficients bound each margin throughout its closed cell."""
    leaves, unresolved = [], []
    def visit(values, depth, a, b):
        lower = values.min(axis=(0, 1))
        upper = values.max(axis=(0, 1))
        clearance = np.maximum((lower-error).min(1), (-upper-error).min(1))
        edge = int(clearance.argmax())
        if clearance[edge] > 0:
            pair, ray = divmod(edge, 6)
            leaves.append(dict(depth=depth, thigh_cell=a, calf_cell=b, faces=pairs[pair].tolist(),
                               edge_face=ray//3, edge_index=ray%3, margin_m3=float(clearance[edge]),
                               kind='retained_target' if pair < target_count else 'incoming'))
        elif depth >= max_depth:
            unresolved.append([depth, a, b])
        else:
            for i, left in enumerate(halves(values, 0)):
                for j, child in enumerate(halves(left, 1)):
                    visit(child, depth+1, 2*a+i, 2*b+j)
    visit(coefficients, 0, 0, 0)
    return leaves, unresolved


def certify(run, destination):
    if destination.exists():
        raise ValueError('Expected a fresh certificate destination')
    source()
    doc, blob = load(ABDOMEN)
    data, clip = body(doc, blob), Clip(doc, blob)
    with np.load(CONTROL.parent / 'crossings/pairs.npz', allow_pickle=False) as history:
        seconds = float(history['seconds'][92])
    world = clip.world(seconds)
    points = posed_vertices(data, world)
    pairs, targets, measured_time = bottom_witnesses(run, data, points)
    direction, error = material_displacements(data, world)
    receipt = json.loads((run / 'provenance.json').read_bytes())
    strength = (receipt['thigh_fraction'], receipt['calf_fraction'])
    model = run / ABDOMEN.name
    trial_doc, trial_blob = load(model)
    if trial_doc != doc or receipt['glb_sha256'] != sha(model) or receipt['parent_sha256'] != ABDOMEN_SHA:
        raise ValueError('Expected the same rig and clip and the recorded export identity')
    trial = body(trial_doc, trial_blob)
    for name, values in zip(('JOINTS_0', 'WEIGHTS_0'), skin(data, *strength)):
        np.testing.assert_array_equal(values, trial['attributes'][name])
    measured = posed_vertices(trial, Clip(trial_doc, trial_blob).world(seconds))
    residual = np.linalg.norm(measured - (points + strength[0]*direction[0] + strength[1]*direction[1]), axis=1)
    if not np.all(residual <= error):
        raise ValueError('Packed GLB readback exceeds the affine family rounding bound')
    pairs = corner_witnesses(data, points, direction, pairs)
    _, weld = np.unique(data['attributes']['POSITION'], axis=0, return_inverse=True)
    vertices = weld[data['tri'][pairs]]
    if np.any(vertices[:, 0, :, None] == vertices[:, 1, None, :]):
        raise ValueError('A proper-pair certificate requires disjoint welded triangles')
    coeff, tolerance = bernstein_bounds(points, direction, error, data['tri'], pairs)
    leaves, unresolved = cover(coeff, tolerance, pairs, targets)
    covered = sum(4.**-row['depth'] for row in leaves)
    if covered + sum(4.**-cell[0] for cell in unresolved) != 1:
        raise ValueError('Subdivision did not conserve the full parameter square')
    status = 'BOUNDED_FAMILY_REJECTED' if not unresolved else 'INCOMPLETE_BOUND'
    dump(destination, dict(status=status, seconds=measured_time, parent_sha256=ABDOMEN_SHA,
         builder_sha256=sha(Path(__file__).with_name('squat_knee_support.py')), tool_sha256=sha(__file__),
         trial_sha256=sha(run / ABDOMEN.name), trial_pairs_sha256=sha(run / 'crossings/pairs.npz'),
         strength_domain=[[0, 1], [0, 1]], target_pairs=pairs[:targets].tolist(),
         covered_fraction=covered, max_vertex_rounding_bound_m=float(error.max()),
         measured_affine_residual_m=float(residual.max()),
         scope='Both fixed bilateral material fields, with independent uniform strengths. '
               'Each cell certifies a named retained proper crossing or a proper crossing absent '
               'at this pose in the abdominal control. Float32 weight rounding is included. '
               'Cell intervals in each dimension are [index, index+1] / 2**depth.',
         leaves=leaves, unresolved=unresolved))
    print(status, len(leaves), 'certified cells;', len(unresolved), 'unresolved;', covered, 'covered')
    return 2 if not unresolved else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial_folder', type=Path)
    parser.add_argument('fresh_report', type=Path)
    args = parser.parse_args()
    raise SystemExit(certify(args.trial_folder, args.fresh_report))
