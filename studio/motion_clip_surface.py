"""Calibrate a shared MPFB weight field with a lower bound on local stretch.

Offline study only. Use the wrist and shoulder controls on both registered
actions plus the now-known Crawl stress case. No held-out motion, vertex
witness list, geometry report or animation edits enter this optimization.
"""

import argparse
from hashlib import sha256

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix

from hand_capabilities_validate import Clip, body, masks, preservation
from motion_clip_shoulder import (FIT_SHA, check_parent, checked_shoulder, control, patch,
                                  replace_skin, shoulder_skin)
from motion_clip_strain import failed, norm, surface_edges
from motion_clips import directory, encoded, pinned_glb, write
from squat_portable import json_record, require


# Exact inputs to the second fit. Check these again on application, before
# the final retarget receipt changes the GLB header.
PARENTS = {
    'jumping-jack': 'ca388ba23d40a2cac9144cde8f1aca59544b60141f7fb553740043867d413ade',
    'push-up': 'f3abc8362297277ea7f295fba065449b9079a2aae2961d7245ebda313e0a7475',
}
CRAWL = '122f1f7577d8dacf468fdc9c12f1de18ec70f3ab257e65276b698cbc18c86103'
INTERVALS = {'jumping-jack': 16, 'push-up': 8, 'crawl-control': 12}
REFINEMENT = 3
SURFACE_SHA = '8d90557c94ac45e89d2c729989af71c5c323bb24ccfb54a2e11de8f3c694b956'


def regions(skin):
    """Separate welded patches. No rows shared with hands, elbows, knees or feet."""
    attrs = skin['attributes']
    pos = attrs['POSITION']
    proximal = np.array([n.startswith(('spine', 'upperleg', 'pelvis', 'root')) for n in skin['names']])
    hip = np.all(proximal[attrs['JOINTS_0']] | (attrs['WEIGHTS_0'] == 0), axis=1)
    hip &= (pos[:, 1] > .68) & (pos[:, 1] < 1.11)
    rows, weld, active, *_ = patch(skin)
    return weld, {'hip': hip, 'shoulder': np.isin(weld, rows[active])}


def tangent_map(points, faces):
    """Barycentric derivatives in an orthonormal basis of each bind triangle."""
    a, b, c = faces.T
    u, v = points[b] - points[a], points[c] - points[a]
    length = norm(u)
    area = norm(np.cross(u, v))
    require((length > 0).all() and (area > 2e-12).all(), 'Degenerate calibration face')
    along = (u * v).sum(axis=1) / length**2
    height = area / length
    return np.stack([-1 / length, 1 / length, np.zeros_like(length),
                     (along - 1) / height, -along / height, 1 / height], axis=1).reshape(-1, 2, 3)


def least_stretch(tangents):
    """Small singular value and a subgradient of the 2 by 3 surface Jacobian.

    Unlike an edge test this sees shear in any direction. Diagonalize its
    two by two Gram matrix, then differentiate along the minimizing axis.
    """
    x, y = tangents.transpose(1, 0, 2)
    xx, yy, xy = (np.einsum('ij,ij->i', a, b) for a, b in ((x, x), (y, y), (x, y)))
    angle = .5 * np.arctan2(-2 * xy, yy - xx)
    axis = np.stack((np.cos(angle), np.sin(angle)), axis=1)
    vec = np.einsum('ij,ijk->ik', axis, tangents)
    small = norm(vec)
    return small, axis[:, :, None] * vec[:, None, :] / np.maximum(small, 1e-12)[:, None, None]


def jacobian(times, rows, coefficients, field):
    """Map four weight deltas per vertex to the active edges or face tangents."""
    shape = (len(times), coefficients.shape[1], 3, 1, 1)
    i = np.arange(np.prod(shape)).reshape(shape)
    j = rows[:, None, None, :, None] * 4 + np.arange(4)
    vectors = field[times[:, None], rows].transpose(0, 3, 1, 2)
    values = vectors[:, None] * coefficients[:, :, None, :, None]
    rr, cc = np.broadcast_arrays(i, j)
    result = coo_matrix((values.ravel(), (rr.ravel(), cc.ravel())),
                        shape=(i.size, field.shape[1] * 4)).tocsr()
    result.eliminate_zeros()
    return result


def penalty(field, edges, lengths, stiffness):
    """Precompute the quadratic cost of changes in position and edge vector."""
    slots = np.arange(field.shape[1] * 4).reshape(-1, 4)

    def block(a, b, values):
        i, j = np.broadcast_arrays(slots[a, :, None], slots[b, None, :])
        return coo_matrix((values.ravel(), (i.ravel(), j.ravel())), shape=(slots.size,) * 2).tocsr()

    u, v = edges.T
    inv = 1 / lengths**2
    diagonal = np.bincount(np.r_[u, v], weights=np.tile(inv, 2), minlength=len(slots))
    local = np.einsum('tnij,tnkj->nik', field, field)
    cross = np.einsum('tnij,tnkj->nik', field[:, u], field[:, v])
    off = block(u, v, -inv[:, None, None] * cross)
    ids = np.arange(len(slots))
    return off + off.T + block(ids, ids, (diagonal + stiffness)[:, None, None] * local)


def priorities(original, hip, multiplier):
    """Keep previously sound edges and the cross-action persistent improvements.

    These masks only set calibration costs. The independent evaluator still
    checks *every* eligible edge and triangle of the exported mesh.
    """
    cost = np.empty_like(original)
    protect = np.zeros_like(original, dtype=bool)
    start = 0
    primary = sum(INTERVALS[key] * multiplier + 1 for key in PARENTS)
    for key, count in INTERVALS.items():
        window = slice(start, start + count * multiplier + 1)
        start = window.stop
        bad = failed(original[window])
        sound = ~bad.any(axis=0)
        factor = 2. if key in PARENTS else (.027 if hip else .4)
        cost[window] = np.where(sound, 30., 1.) * factor
        protect[window] = sound
        if hip:
            if key in PARENTS:
                protect[window] |= (original[window] > 2.).any(axis=0)
        else:
            cost[window] *= np.where(bad.all(axis=0), 20., 1.)
            protect[window] |= failed(original[:primary]).all(axis=0)
            if key == 'push-up':
                protect[window] = True
    require(start == len(original), 'Missing calibration poses')
    return cost, protect


def objective(initial, scale, regularizer, edge, tangent, cost, shear, cap=None, peak_cost=0.):
    """A smooth penalty outside interior training bands, with normalized weights."""
    edge_base, edge_map = edge
    face_base, face_map = tangent

    def decode(x):
        raw = x.reshape(initial.shape) / scale
        total = raw.sum(axis=1, keepdims=True)
        return raw / total, total

    def loss(x):
        weights, total = decode(x)
        step = (weights - initial).ravel()
        grad = regularizer @ step
        value = step @ grad
        vec = edge_base + (edge_map @ step).reshape(-1, 3)
        length = norm(vec)
        error = length - np.clip(length, .53, 1.95)
        value += np.dot(cost, error**2)
        slope = cost * error
        if cap is not None:
            excess = length - np.clip(length, .39, cap)
            value += peak_cost * (excess @ excess)
            slope += peak_cost * excess
        grad += edge_map.T @ (vec * (slope / np.maximum(length, 1e-12))[:, None]).ravel()
        jac = face_base + (face_map @ step).reshape(-1, 2, 3)
        stretch, partial = least_stretch(jac)
        shortfall = np.minimum(stretch - .2, 0.)
        value += shear * (shortfall @ shortfall)
        grad += face_map.T @ (partial * (shear * shortfall)[:, None, None]).ravel()
        grad = grad.reshape(initial.shape)
        grad -= (weights * grad).sum(axis=1, keepdims=True)
        return value, (2 * grad / total / scale).ravel()

    return loss, decode


def optimize(points, edges, faces, field, weights, free, original, hip, multiplier):
    """Repeatedly add strained samples to a sparse differentiable working set."""
    u, v = edges.T
    lengths = norm(points[v] - points[u])
    basis = tangent_map(points, faces)
    initial = weights / weights.sum(axis=1, keepdims=True)
    center = np.einsum('tnkj,nk->tnj', field, initial)
    diff = field - center[:, :, None]
    prior = norm(original[:, v] - original[:, u]) / lengths
    cost, protect = priorities(prior, hip, multiplier)
    polishing = multiplier > 1
    smooth = penalty(diff, edges, lengths, 6500. if hip else 1000.)
    scale = np.maximum(np.sqrt(smooth.diagonal().reshape(weights.shape) / len(field)), 1.)
    fixed = ~free[:, None] | (weights == 0.)
    lower = np.where(fixed, initial, .001 * initial) * scale
    upper = np.where(fixed, initial, 1.) * scale
    bounds = list(zip(lower.ravel(), upper.ravel()))
    regularizer = smooth * (.0001 if polishing else (.01 if hip else .001))
    active_edges = np.zeros_like(prior, dtype=bool)
    active_faces = np.zeros((len(field), len(faces)), dtype=bool)
    current = initial
    # Start with displacement and strain, then increase protection of
    # previously sound edges and compressed directions. No acceptance here.
    schedule = (1., 1., 1.) if polishing else (0., 0., 0., 0., 1., 4., 15., 60., 100., 100.)
    for strength in schedule:
        xyz = np.einsum('tnkj,nk->tnj', field, current)
        ratio = norm(xyz[:, v] - xyz[:, u]) / lengths
        tangents = np.einsum('fij,tfjk->tfik', basis, xyz[:, faces])
        small, _ = least_stretch(tangents.reshape(-1, 2, 3))
        if polishing:
            # Revisit newly exposed near-misses between the original probes.
            # Only constrain the protected set, anchored to the first fit.
            active_edges |= protect & ((ratio < .58) | (ratio > 1.88))
            active_faces |= small.reshape(active_faces.shape) < .24
        else:
            active_edges |= (ratio < .64) | (ratio > 1.78)
            active_faces |= small.reshape(active_faces.shape) < .34
        t, i = np.where(active_edges)
        h, j = np.where(active_faces)
        edge = ((center[t, v[i]] - center[t, u[i]]) / lengths[i, None],
                jacobian(t, edges[i], (np.array([-1., 1.]) / lengths[i, None])[:, None], diff))
        face = (np.einsum('nij,njk->nik', basis[j], center[h[:, None], faces[j]]),
                jacobian(h, faces[j], basis[j], diff))
        if polishing:
            loss, decode = objective(initial, scale, regularizer, edge, face, np.ones(len(i)), .4)
        else:
            loss, decode = objective(initial, scale, regularizer, edge, face,
                                     cost[t, i] + 450 * strength * protect[t, i],
                                     4 + 120 * strength, None if hip else 2.8, 6 + 1.5 * strength)
        start = (current * scale).ravel()
        result = minimize(loss, start, jac=True, method='L-BFGS-B', bounds=bounds,
                          options=dict(maxiter=165, maxcor=10, ftol=1e-11))
        require(np.isfinite(result.fun) and result.fun <= loss(start)[0] and
                (result.success or result.nit == 165), 'Unusable surface correction')
        current = decode(result.x)[0]
        print(strength, result.nit, result.fun, len(i), len(j), flush=True)
    return current


def fit(skin, original, operators):
    attrs = skin['attributes']
    pos = attrs['POSITION'].astype(float)
    weld, patches = regions(skin)
    edges, _ = surface_edges(pos, skin)
    result = attrs['WEIGHTS_0'].copy()
    for name, active in patches.items():
        print(name, int(active.sum()), flush=True)
        meet = edges[active[edges].any(axis=1)]
        pairs = np.unique(np.sort(weld[meet], axis=1), axis=0)
        tri = skin['tri']
        faces = weld[tri[active[tri].any(axis=1)]]
        rows = np.unique(np.r_[faces.ravel(), pairs.ravel()])
        x = np.c_[pos[rows], np.ones(len(rows))]

        def transformed(joints, sample):
            return np.stack([np.einsum('tnij,nj->tni', sample[:, indices, :3], x)
                             for indices in joints[rows].T], axis=2)

        baseline = original['attributes']
        weights = attrs['WEIGHTS_0'][rows].astype(float)
        for multiplier in (1, REFINEMENT):
            sample = np.concatenate([block[::REFINEMENT // multiplier] for block in operators])
            reference = np.einsum('tnkj,nk->tnj', transformed(baseline['JOINTS_0'], sample),
                                  baseline['WEIGHTS_0'][rows])
            weights = optimize(pos[rows], np.searchsorted(rows, pairs), np.searchsorted(rows, faces),
                               transformed(attrs['JOINTS_0'], sample), weights, active[rows], reference,
                               name == 'hip', multiplier)
        result[rows[active[rows]]] = weights[active[rows]]
    return result[weld]


def calibrate(run, parent, crawl):
    folder = directory(run)
    folder.mkdir(parents=True)
    operators = []
    for key, intervals in INTERVALS.items():
        if key in PARENTS:
            path = directory(parent) / key
            g, b, _ = pinned_glb(path / 'diagnostic.glb', PARENTS[key])
            _, original = control(directory('final-proof') / key)
            skin = body(g, b)
            preservation(skin, shoulder_skin(original, checked_shoulder(path / 'shoulder-fit.json')))
        else:
            g, b, _ = pinned_glb(directory(crawl) / key / 'control.glb', CRAWL)
            require(g['skins'][0]['joints'] == skin['joints'], 'Different calibration skeleton')
        clip = Clip(g, b)
        last = round(clip.duration * 384)
        intervals *= REFINEMENT
        block = []
        for i in range(intervals + 1):
            world = clip.world(round(last * i / intervals) / 384)
            block.append(np.stack([world[j] for j in skin['joints']]) @ skin['ibm'])
        operators.append(np.stack(block))
    weights = fit(skin, original, operators)
    ids = np.flatnonzero((weights != skin['attributes']['WEIGHTS_0']).any(axis=1))
    record = dict(schema='fms-surface-fit/1', shoulder_sha256=FIT_SHA, controls=PARENTS,
                  crawl_sha256=CRAWL, intervals=INTERVALS, public_ready=False, movement_approved=False,
                  refinement=REFINEMENT, vertices=ids.tolist(), weights=weights[ids].tolist(),
                  joints_sha256=sha256(skin['attributes']['JOINTS_0'].tobytes()).hexdigest(),
                  parent_weights_sha256=sha256(skin['attributes']['WEIGHTS_0'].tobytes()).hexdigest(),
                  weights_sha256=sha256(weights.tobytes()).hexdigest())
    write(folder / 'surface-fit.json', record)
    print(len(ids), sha256(encoded(record) + b'\n').hexdigest(), flush=True)
    surface_skin(skin, checked_surface(folder / 'surface-fit.json'))


def checked_surface(path):
    with path.open('rb') as stream:
        raw = stream.read(2**21)
    require(len(raw) < 2**21 and sha256(raw).hexdigest() == SURFACE_SHA, 'Unregistered surface fit')
    return json_record(raw)


def surface_skin(skin, record):
    """Replay only the pinned positive weights, preserving all original slots."""
    require(sha256(encoded(record) + b'\n').hexdigest() == SURFACE_SHA, 'Unregistered surface fit')
    attrs = dict(skin['attributes'])
    weld, patches = regions(skin)
    rows = np.asarray(record['vertices'])
    before = attrs['WEIGHTS_0']
    require(sha256(before.tobytes()).hexdigest() == record['parent_weights_sha256'] and
            sha256(attrs['JOINTS_0'].tobytes()).hexdigest() == record['joints_sha256'],
            'Different parent skin')
    after = before.copy()
    after[rows] = record['weights']
    require(np.logical_or.reduce(list(patches.values()))[rows].all() and
            np.array_equal(after > 0, before > 0) and np.array_equal(after[weld], after) and
            np.isfinite(after).all() and (after >= 0).all() and
            np.max(abs(after.sum(axis=1) - 1.)) <= 2e-7 and
            sha256(after.tobytes()).hexdigest() == record['weights_sha256'],
            'Unexpected surface weights, coverage or seam')
    result = dict(skin, attributes=dict(attrs, WEIGHTS_0=after))
    for side in 'LR':
        old, new = masks(skin, side), masks(result, side)
        require(all(np.array_equal(old[k], new[k]) for k in old), 'Changed hand region')
    return result


def apply_surface(document, binary, skin, record, folder):
    check_parent(document, binary, folder, PARENTS)
    result = surface_skin(skin, record)
    replace_skin(document, binary, skin, result)
    return dict(sha256=SURFACE_SHA, control_sha256=PARENTS[folder.name], vertices=len(record['vertices']),
                weights_sha256=record['weights_sha256'], public_ready=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('parent', help='Pinned shoulder batch')
    parser.add_argument('crawl', help='Crawl control run')
    args = parser.parse_args()
    calibrate(args.run, args.parent, args.crawl)
