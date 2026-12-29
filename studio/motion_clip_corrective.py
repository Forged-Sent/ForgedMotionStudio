"""Offline pose-space elbow correction on the fixed crease skin.

Fit two rest-space vector fields per arm, driven by the signed hinge turn.
One unknown per welded point, shared across poses and incident faces. No
per-action targets, contact edits, source retiming, or approval path.
"""

import argparse
from hashlib import sha256

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, preservation
from motion_clip_crease import RADIUS, SPRINT, adjacent, dot, unit
from motion_clip_elbow import CONTROLS, CREASE_SHA, checked_elbow, elbow_digest, elbow_skin
from motion_clip_strain import norm, surface_edges
from motion_clip_surface import least_stretch, tangent_map
from motion_clips import FPS, directory, pinned_glb, write
from squat_portable import require


SAMPLES = {'push-up': 32, 'jumping-jack': 60, 'sprint-control': 32}
NAMES = ['ElbowFlexL', 'ElbowOpenL', 'ElbowFlexR', 'ElbowOpenR']


def region(skin):
    """Include the crease and both adjacent banks, even on pure twist rows."""
    a = skin['attributes']
    pos = a['POSITION'].astype(float)
    _, first, inverse = np.unique(pos, axis=0, return_index=True, return_inverse=True)
    weld = first[inverse]
    active = np.zeros(len(pos), bool)
    for side, sign in (('L', 1), ('R', -1)):
        arm = [skin['names'].index(n + '.' + side) for n in
               ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02')]
        center = np.linalg.inv(skin['ibm'][arm[2]])[:3, 3]
        near = norm(pos - center) < RADIUS
        require(near.any() and (pos[near, 0] * sign > 0).all() and
                (np.isin(a['JOINTS_0'][near], arm) | (a['WEIGHTS_0'][near] == 0)).all(),
                'Unexpected influence in elbow region')
        active |= near
    return weld, active


def drive(skin, operators):
    """Project relative skin rotation on the bind plane's flexion axis."""
    bind = np.linalg.inv(skin['ibm'])
    coefficients = []
    for side in 'LR':
        shoulder, upper, lower, wrist = [skin['names'].index(n + '.' + side) for n in
                                         ('upperarm01', 'upperarm02', 'lowerarm01', 'wrist')]
        a, b, c = bind[[shoulder, lower, wrist], :3, 3]
        axis = unit(np.cross(b - a, c - b))
        op = np.linalg.inv(operators[:, upper, :3, :3]) @ operators[:, lower, :3, :3]
        angle = Rotation.from_matrix(op).as_rotvec() @ axis
        coefficients.extend([angle / 1.4, -angle / .82])
    return np.clip(np.column_stack(coefficients), 0., 1.)


def operators_at(clip, skin, times):
    lookup = skin['joints']
    frames = []
    for t in times:
        world = clip.world(t)
        frames.append([world[j] for j in lookup])
    return np.asarray(frames) @ skin['ibm']


def vector_map(t, ids, basis, linear, mode):
    """Derivative of edges or tangent pairs with respect to millimetre offsets."""
    # Each point has only one nonzero driver at a time. The two fields
    # occupy distinct blocks, and left and right have disjoint row sets.
    n = linear.shape[1]
    ids_t = t[:, None], ids
    jac = basis[:, :, None, :, None] * linear[ids_t].transpose(0, 2, 1, 3)[:, None]
    i = np.arange(len(t) * basis.shape[1] * 3).reshape(len(t), -1, 3, 1, 1)
    j = (ids + n * mode[ids_t])[:, None, None, :, None] * 3 + np.arange(3)
    rows, cols = np.broadcast_arrays(i, j)
    return coo_matrix((jac.ravel(), (rows.ravel(), cols.ravel())),
                      shape=(len(t) * basis.shape[1] * 3, 6 * n)).tocsr()


def stretch_cost(tangents, polish):
    """Penalize shear that the three edge directions alone would miss."""
    small, grad = least_stretch(tangents)
    large = np.sqrt(np.maximum(np.sum(tangents**2, axis=(1, 2)) - small**2, 1e-24))
    lo, hi = np.minimum(small - (.514 if polish else .53), 0.), np.maximum(large - (1.98 if polish else 1.82), 0.)
    partial = lo[:, None, None] * grad + (hi / large)[:, None, None] * (
        tangents - small[:, None, None] * grad)
    return lo @ lo + hi @ hi, partial


def energy(edge, face, regularizer, stiffness, anchor=None):
    base, edge_map = edge
    tangents, face_map, reference, (u, v), ceiling = face

    def loss(z):
        e = base + (edge_map @ z).reshape(-1, 3)
        length = np.maximum(norm(e), 1e-12)
        residual = length - np.clip(length, .55, 1.68) if anchor is not None else length - np.clip(length, .565, 1.58)
        grad = edge_map.T @ (e * (residual / length)[:, None]).ravel()
        planes = tangents + (face_map @ z).reshape(-1, 2, 3)
        shear, shear_grad = stretch_cost(planes, anchor is not None)
        a, b = planes.transpose(1, 0, 2)
        normal = np.cross(a, b)
        area = np.maximum(norm(normal), 1e-12)
        directions = normal / area[:, None]
        signed = np.minimum(dot(normal, reference) - .18, 0.)
        cos = dot(directions[u], directions[v])
        fold = np.minimum(cos - ceiling, 0.)
        partial = 3 * signed[:, None] * reference
        for i, j in ((u, v), (v, u)):
            np.add.at(partial, i, (.25 * fold / area[i])[:, None] *
                      (directions[j] - cos[:, None] * directions[i]))
        shape_grad = np.stack([np.cross(b, partial), np.cross(partial, a)], axis=1)
        grad += face_map.T @ (shape_grad + .3 * shear_grad).ravel()
        change = z if anchor is None else z - anchor
        smooth = stiffness * (regularizer @ change.reshape(-1, 3)).ravel()
        value = residual @ residual + 3 * (signed @ signed) + .25 * (fold @ fold)
        return value + .3 * shear + smooth @ change, 2 * (grad + smooth)

    return loss


def fit(skin, operators):
    """Minimize length and fold strain, screening all incident faces between solves."""
    weld, free = region(skin)
    attrs = skin['attributes']
    pos = attrs['POSITION'].astype(float)
    tri = skin['tri']
    edges, _ = surface_edges(pos, skin)
    pairs = np.unique(np.sort(weld[edges[free[edges].any(axis=1)]], axis=1), axis=0)
    triangles = weld[tri[free[tri].any(axis=1)]]
    rows = np.unique(triangles)
    pairs, triangles = np.searchsorted(rows, pairs), np.searchsorted(rows, triangles)
    p = pos[rows]
    n = len(p)
    x = np.c_[p, np.ones(n)]
    j = attrs['JOINTS_0'][rows]
    w = attrs['WEIGHTS_0'][rows].astype(float)
    field = sum(operators[:, i, :3] * k[None, :, None, None] for i, k in zip(j.T, w.T))
    center = np.einsum('tnij,nj->tni', field, x)
    coefficients = drive(skin, operators).reshape(len(operators), 2, 2)
    weights = coefficients[:, (p[:, 0] < 0).astype(int)]
    mode = weights.argmax(axis=2)
    linear = field[:, :, :, :3] * (.001 * weights.max(axis=2))[:, :, None, None]
    u, v = pairs.T
    length = norm(p[v] - p[u])
    basis = tangent_map(p, triangles)
    adj = adjacent(triangles)
    a, b = (basis @ center[:, triangles]).transpose(2, 0, 1, 3)
    ref = unit(np.cross(a, b))
    # Laplacian energy per field with a small absolute displacement penalty.
    i = np.concatenate([u, v, u, v, np.arange(n)])
    j = np.concatenate([u, v, v, u, np.arange(n)])
    ones = np.ones(len(u))
    data = np.concatenate([ones, ones, -ones, -ones, np.full(n, .12)])
    smooth = coo_matrix((np.tile(data, 2), (np.r_[i, i+n], np.r_[j, j+n])), shape=(2*n, 2*n)).tocsr()
    limit = np.tile(np.repeat(free[rows] * 4., 3), 2)
    z = np.zeros(6*n)
    edges = np.zeros((len(center), len(pairs)), bool)
    faces = np.zeros((len(center), len(triangles)), bool)
    folds = np.zeros((len(center), len(adj)), bool)
    # Quantize the fitted field once as it would be stored in a GLB.
    # Rescan from that float32 field for a final minimum-change solve.
    schedule = (.002, .0003, .00005, .00001)
    for stage, stiffness in enumerate((*schedule, .0001, None)):
        polish = stage == len(schedule)
        if polish:
            z = (z * .001).astype('<f4').astype(float) * 1000
            edges.fill(False)
            faces.fill(False)
            folds.fill(False)
        delta = z.reshape(2, n, 3)[mode, np.arange(n)]
        xyz = center + np.einsum('tnij,tnj->tni', linear, delta)
        ratio = norm(xyz[:, v] - xyz[:, u]) / length
        planes = basis @ xyz[:, triangles]
        small = least_stretch(planes.reshape(-1, 2, 3))[0].reshape(faces.shape)
        large = np.sqrt(np.sum(planes**2, axis=(2, 3)) - small**2)
        a, b = planes.transpose(2, 0, 1, 3)
        normal = np.cross(a, b)
        dirs = unit(normal)
        cos = dot(dirs[:, adj[:, 0]], dirs[:, adj[:, 1]])
        print('range', ratio.min(), ratio.max(), 'bad', (ratio < .5).sum(),
              'area', norm(normal).min(), 'stretch', small.min(), large.max(),
              'max turn', np.degrees(np.arccos(cos.min())),
              'offset mm', norm(xyz - center).max()*1000, flush=True)
        if stiffness is None:
            break
        edges |= (ratio < .69) | (ratio > 1.40)
        faces |= (dot(normal, ref) < .28) | (small < .60) | (large > 1.68)
        prior = dot(ref[:, adj[:, 0]], ref[:, adj[:, 1]])
        ceiling = np.maximum(.63, prior - .045)
        folds |= (cos < ceiling + .022)
        h, l = np.where(folds)
        faces[h[:, None], adj[l]] = True
        t, k = np.where(edges)
        f, r = np.where(faces)
        index = np.full(faces.shape, -1, int)
        index[f, r] = np.arange(len(f))
        edge = ((center[t, v[k]] - center[t, u[k]]) / length[k, None],
                vector_map(t, pairs[k], (np.array([-1., 1.]) / length[k, None])[:, None], linear, mode))
        face = (basis[r] @ center[f[:, None], triangles[r]],
                vector_map(f, triangles[r], basis[r], linear, mode), ref[f, r], index[h[:, None], adj[l]].T, ceiling[h, l])
        loss = energy(edge, face, smooth, stiffness, z if polish else None)
        budget = 400
        result = minimize(loss, z, jac=True, method='L-BFGS-B', bounds=list(zip(-limit, limit)),
                          options=dict(maxiter=budget, ftol=1e-12))
        require(np.isfinite(result.fun) and result.fun <= loss(z)[0] and
                (result.success or result.nit == budget), 'Unusable corrective solve')
        print('step', stiffness, result.nit, result.fun, flush=True)
        z = result.x
    offsets = np.zeros((len(pos), 2, 3), dtype='<f4')
    offsets[rows] = z.reshape(2, n, 3).transpose(1, 0, 2) * .001
    return offsets[weld]


def calibrate(run, parent, sprint, crease):
    record = checked_elbow(directory(crease) / 'elbow-fit.json')
    require(elbow_digest(record) == CREASE_SHA, 'Expected the frozen crease')
    blocks = []
    for key, intervals in SAMPLES.items():
        if key in CONTROLS:
            g, b, _ = pinned_glb(directory(parent) / key / 'diagnostic.glb', CONTROLS[key])
            if blocks:
                preservation(body(g, b), original)
            original = body(g, b)
            skin = elbow_skin(original, record)
        else:
            g, b, _ = pinned_glb(directory(sprint) / key / 'control.glb', SPRINT)
            other = elbow_skin(body(g, b), record, transfer=True)
            require(other['joints'] == skin['joints'] and other['names'] == skin['names'] and
                    np.array_equal(other['ibm'], skin['ibm']), 'Different Sprint skeleton')
        clip = Clip(g, b)
        times = np.linspace(0., round(clip.duration * FPS) / FPS, intervals+1)
        blocks.append(operators_at(clip, skin, times))
    delta = fit(skin, np.concatenate(blocks))
    folder = directory(run)
    folder.mkdir(parents=True)
    record = dict(record, schema='fms-elbow-fit/3', crease_sha256=CREASE_SHA,
                  corrective_intervals=SAMPLES, offsets_m=delta[region(skin)[1]].tolist())
    path = folder / 'elbow-fit.json'
    write(path, record)
    print(len(record['offsets_m']), sha256(path.read_bytes()).hexdigest(), flush=True)
    require(elbow_digest(checked_elbow(path)) == elbow_digest(record), 'Incorrect fitted bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('parent')
    parser.add_argument('sprint')
    parser.add_argument('crease')
    args = parser.parse_args()
    calibrate(args.run, args.parent, args.sprint, args.crease)
    raise SystemExit(2)
