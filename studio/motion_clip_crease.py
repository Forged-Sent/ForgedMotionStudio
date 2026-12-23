"""Experimental bilateral elbow skin with a moving separation plane.

Train on the two contact solves and the direct Sprint control. No action,
time or vertex lookup at playback. The plane is a fitting prior, never a
collision test. Always reopen and check intersections on the written skin.
"""

import argparse
from collections import defaultdict
from hashlib import sha256

import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, body, preservation
from motion_clip_elbow import CONTROLS, digest, jacobian, material_field, patch
from motion_clip_strain import failed, norm, surface_edges
from motion_clip_surface import SURFACE_SHA, tangent_map
from motion_clips import FPS, directory, pinned_glb, write
from squat_portable import require


SPRINT = 'ac6926410f8f192ad24a80548da8540ccd95692ced2d5d153ab613788ba54981'
INTERVALS = {'push-up': 16, 'jumping-jack': 8, 'sprint-control': 20}
RADIUS = .118


def expanded(skin):
    """Give the fixed banks of the crease access to the opposite bone.

    Preserve the original two-bone patch. Extend only on the same arm,
    using a zero slot, never evicting an influence or crossing the wrist.
    """
    attrs = skin['attributes']
    pos = attrs['POSITION'].astype(float)
    joints = attrs['JOINTS_0'].copy()
    weights = attrs['WEIGHTS_0']
    weld, old = patch(skin)
    slots = np.zeros_like(old)
    for side in 'LR':
        upper, lower, shoulder, distal = [skin['names'].index(n + '.' + side) for n in
                                        ('upperarm02', 'lowerarm01', 'upperarm01', 'lowerarm02')]
        origin = np.linalg.inv(skin['ibm'][lower])[:3, 3]
        arm = np.isin(joints, [upper, lower, shoulder, distal]) | (weights == 0)
        near = (np.isin(joints, [upper, lower]) & (weights > 0)).any(axis=1)
        active = arm.all(axis=1) & near & ((norm(pos - origin) < RADIUS) | old.any(axis=1))
        for bone, sign in ((upper, 1.), (lower, -1.)):
            used = (joints == bone) & (weights > 0)
            missing = np.flatnonzero(active & ~used.any(axis=1))
            index = (weights[missing] == 0).argmax(axis=1)
            require((weights[missing, index] == 0).all(), 'No empty arm slot')
            joints[missing, index] = bone
            slots[missing, index] = sign
            slots[active[:, None] & used] = sign
    require(np.array_equal(slots, slots[weld]) and np.array_equal(joints, joints[weld]) and
            np.array_equal(slots[old != 0], old[old != 0]) and not slots.sum(axis=1).any(),
            'Unbalanced or split crease')
    return dict(skin, attributes=dict(attrs, JOINTS_0=joints)), weld, slots


def unit(v):
    length = norm(v)
    require((length > 1e-12).all(), 'Undefined crease axis')
    return v / length[..., None]


def dot(a, b):
    return np.einsum('...j,...j->...', a, b)


def separation(skin, operators, pos, center, delta, free, *, initial):
    """Signed distance and derivative, in cm, to the bisecting plane.

    In initial material coordinates project the arm tangent perpendicular
    to the relative rotation axis. Rotate that tangent by half the bend.
    The two banks should stay on opposite sides even for distant triangles.
    Skip extension, twist-dominated poses and the outer arm.
    """
    bind = np.linalg.inv(skin['ibm'])
    indices, distances, rates = [], [], []
    for side in 'LR':
        upper, lower, shoulder, wrist = [skin['names'].index(n + '.' + side) for n in
                                        ('upperarm02', 'lowerarm01', 'upperarm01', 'wrist')]
        origin = bind[lower, :3, 3]
        arm = unit(origin - bind[shoulder, :3, 3])
        forearm = unit(bind[wrist, :3, 3] - origin)
        axis = unit(np.cross(arm, forearm))
        along = unit(arm + forearm)
        u, l = operators[:, upper], operators[:, lower]
        relative = np.linalg.inv(u[:, :3, :3]) @ l[:, :3, :3]
        turn = Rotation.from_matrix(relative).as_rotvec()
        # Filter small angles before normalizing. An identity pose is valid.
        t = np.flatnonzero(np.degrees(norm(turn)) > (58 if initial else 71))
        if not len(t):
            continue
        direction = unit(turn[t])
        valid = (direction @ axis > .65) & (abs(direction @ along) < .15)
        t, direction = t[valid], direction[valid]
        if not len(t):
            continue
        inward = unit(np.cross(direction, along))
        tangent = unit(np.cross(inward, direction))
        rest = pos - origin
        hit, i = np.where(((inward @ rest.T) > .008) & (norm(rest) < .115) & free)
        offset = dot(rest[i], tangent[hit])
        half = Rotation.from_matrix(u[t, :3, :3]) * Rotation.from_rotvec(.5 * turn[t])
        normal = half.apply(tangent)[hit] * np.sign(offset)[:, None]
        joint = u[:, :3, :3] @ origin + u[:, :3, 3]
        margin = np.minimum(abs(offset) * .21, .004) if initial else np.minimum(abs(offset) * .15, .002)
        times = t[hit]
        indices.append(i)
        distances.append((dot(normal, center[times, i] - joint[times]) - margin) / .01)
        rates.append(dot(normal, delta[times, i]) / .01)
    require(indices and sum(map(len, indices)), 'Missing flexed crease')
    return tuple(np.concatenate(parts) for parts in (indices, distances, rates))


def adjacent(faces):
    links = defaultdict(list)
    for i, (a, b, c) in enumerate(faces):
        for v, w in ((a, b), (b, c), (c, a)):
            links[tuple(sorted((v, w)))].append(i)
    return np.array([p for p in links.values() if len(p) == 2])


def crease_cost(tangents, reference, neighbors, initial):
    """Area, transported orientation and adjacent normal turn, with half-gradient."""
    a, b = tangents.transpose(1, 0, 2)
    normal = np.cross(a, b)
    area = np.maximum(norm(normal), 1e-12)
    directions = normal / area[:, None]
    q, r = neighbors
    cosine = dot(directions[q], directions[r])
    area_error = np.minimum(area - (.14 if initial else .12), 0.)
    signed_error = np.minimum(dot(normal, reference) - (.10 if initial else .02), 0.)
    fold_error = np.minimum(cosine - (.33 if initial else .28), 0.)
    weight = 2. if initial else .15
    value = 8 * (area_error @ area_error) + weight * (signed_error @ signed_error) + .4 * (fold_error @ fold_error)
    grad = directions * (8 * area_error[:, None]) + reference * (weight * signed_error[:, None])
    # Multiple folds can share one triangle. Accumulate every side.
    for m, n in ((q, r), (r, q)):
        partial = directions[n] - cosine[:, None] * directions[m]
        np.add.at(grad, m, (.4 * fold_error / area[m])[:, None] * partial)
    return value, np.stack((np.cross(b, grad), np.cross(grad, a)), axis=1)


def objective(edge, face, plane, regularizer, stage, scale, smooth):
    base, edge_map, protected, stress = edge
    rest, tangent_map_, ref, neighbors = face
    ids, intercept, slope = plane
    initial = stage == 0
    # Costs only. Independent deformation and piercing gates are unchanged.
    if initial:
        cost, floor, ceiling = np.where(protected, 4 * scale, 1.), .522, 1.88
    elif stage == 1:
        cost, floor, ceiling = np.where(protected, 2., 1.), .514, 1.92
    else:
        cost = np.where(protected | stress, scale * 3, 1.)
        floor, ceiling = np.where(stress, .535, np.where(protected, .504, .512)), 1.90
    plane_weight = 5 if initial else 1
    intercept = intercept + (0., .18, .12)[stage]

    def loss(z):
        vectors = base + (edge_map @ z).reshape(-1, 3)
        length = norm(vectors)
        error = length - np.clip(length, floor, ceiling)
        short = np.minimum(length - .33, 0.) if stage == 2 else 0.
        value = (cost * error) @ error + scale * np.sum(np.square(short))
        factor = (cost * error + scale * short) / np.maximum(length, 1e-12)
        g = edge_map.T @ (vectors * factor[:, None]).ravel()
        tangents = rest + (tangent_map_ @ z).reshape(-1, 2, 3)
        shape, partial = crease_cost(tangents, ref, neighbors, initial)
        gap = np.minimum(intercept + slope * z[ids], 0.)
        value += scale * (shape + plane_weight * (gap @ gap))
        g += scale * (tangent_map_.T @ partial.ravel() +
                      plane_weight * np.bincount(ids, weights=gap * slope, minlength=len(z)))
        grad = smooth * (regularizer @ z + 200 * z)
        return value + grad @ z, 2 * (g + grad)

    return loss


def solve(skin, blocks, rows, pairs, faces, slots, stage, z):
    """Open the crease, recover length, then guard sound edges with bounded steps."""
    initial = stage == 0
    operators = np.concatenate(blocks)
    pos = skin['attributes']['POSITION'][rows].astype(float)
    u, v = pairs.T
    length = norm(pos[v] - pos[u])
    basis = tangent_map(pos, faces)
    center, delta, axis = material_field(skin, operators, rows, faces, basis, slots)
    plane = separation(skin, operators, pos, center, delta, slots[rows].any(axis=1), initial=initial)
    w = skin['attributes']['WEIGHTS_0'][rows].astype(float)
    upper = (w * (slots[rows] > 0)).sum(axis=1)
    lower = (w * (slots[rows] < 0)).sum(axis=1)
    adj = adjacent(faces)

    def edge_map(t, i):
        coefficients = (np.array([-1., 1.]) / length[i, None])[:, None]
        return jacobian(t, pairs[i], coefficients, delta)

    prior = norm(center[:, v] - center[:, u]) / length
    gradient = edge_map(*np.indices(prior.shape).reshape(2, -1))
    regularizer = gradient.T @ gradient
    cuts = np.cumsum([len(block) for block in blocks[:-1]])
    groups = [prior] if initial else np.split(prior, cuts)
    safe = np.concatenate([np.broadcast_to(~failed(group).any(axis=0), group.shape) for group in groups])
    edges = np.zeros_like(prior, dtype=bool)
    areas = np.zeros(axis.shape[:2], dtype=bool)
    folds = np.zeros((len(center), len(adj)), dtype=bool)
    schedules = ([(1, .04), (2, .012), (5, .004)],
                 [(1, .001), (1, .00015), (1, .00003)],
                 [(weight, .0001) for weight in (1, 3, 10, 30, 100, 300, 1000)])
    budget = (310, 750, 450)[stage]
    for step, (scale, smooth) in enumerate(schedules[stage]):
        xyz = center + delta * z[None, :, None]
        ratio = norm(xyz[:, v] - xyz[:, u]) / length
        tangents = basis @ xyz[:, faces]
        normals = np.cross(tangents[:, :, 0], tangents[:, :, 1])
        dirs = unit(normals)
        edges |= (ratio < .68) | (ratio > 1.78)
        areas |= dot(normals, axis) < .28
        if step or not initial:
            folds |= dot(dirs[:, adj[:, 0]], dirs[:, adj[:, 1]]) < (.56 if initial else .7)
        h, l = np.where(folds)
        areas[h[:, None], adj[l]] = True
        t, i = np.where(edges)
        f, k = np.where(areas)
        index = np.full(areas.shape, -1, int)
        index[f, k] = np.arange(len(f))
        edge = ((center[t, v[i]] - center[t, u[i]]) / length[i, None], edge_map(t, i), safe[t, i], t >= cuts[-1])
        face = (basis[k] @ center[f[:, None], faces[k]], jacobian(f, faces[k], basis[k], delta),
                axis[f, k], index[h[:, None], adj[l]].T)
        loss = objective(edge, face, plane, regularizer, stage, scale, smooth)
        step_limit = .012 if stage == 2 else 1.
        bounds = list(zip(np.maximum(-upper * .999, z - step_limit), np.minimum(lower * .999, z + step_limit)))
        result = minimize(loss, z, jac=True, method='L-BFGS-B', bounds=bounds,
                          options=dict(maxiter=budget, ftol=1e-12))
        require(np.isfinite(result.fun) and result.fun <= loss(z)[0] and
                (result.success or result.nit == budget), 'Unusable crease solve')
        z = result.x
        print(stage, step, result.nit, result.fun, flush=True)
    return z


def fit(skin, blocks):
    prepared, weld, slots = expanded(skin)
    attrs = prepared['attributes']
    active = slots.any(axis=1)
    tri = skin['tri']
    edges, _ = surface_edges(attrs['POSITION'].astype(float), skin)
    faces = weld[tri[active[tri].any(axis=1)]]
    pairs = np.unique(np.sort(weld[edges[active[edges].any(axis=1)]], axis=1), axis=0)
    rows = np.unique(faces)
    z = np.zeros(len(rows))
    for stage in range(3):
        # Use the in-between stride samples only in the final protection pass.
        poses = blocks if stage == 2 else [*blocks[:-1], blocks[-1][::2]]
        z = solve(prepared, poses, rows, np.searchsorted(rows, pairs), np.searchsorted(rows, faces), slots, stage, z)
    weights = attrs['WEIGHTS_0'].copy()
    weights[rows] = weights[rows] + slots[rows] * z[:, None]
    weights = weights[weld]
    joints = np.where(weights > 0, attrs['JOINTS_0'], skin['attributes']['JOINTS_0'])
    return joints, weights


def calibrate(run, parent, sprint):
    folder = directory(run)
    blocks = []
    for key, intervals in INTERVALS.items():
        if key in CONTROLS:
            g, b, _ = pinned_glb(directory(parent) / key / 'diagnostic.glb', CONTROLS[key])
            if blocks:
                preservation(body(g, b), skin)
            skin = body(g, b)
        else:
            g, b, _ = pinned_glb(directory(sprint) / key / 'control.glb', SPRINT)
            other = body(g, b)
            require(other['joints'] == skin['joints'] and other['names'] == skin['names'] and
                    np.array_equal(other['ibm'], skin['ibm']), 'Different Sprint skeleton')
        clip = Clip(g, b)
        poses = []
        for t in np.linspace(0, round(clip.duration * FPS) / FPS, intervals + 1):
            world = clip.world(t)
            poses.append(np.stack([world[j] for j in skin['joints']]) @ skin['ibm'])
        blocks.append(np.stack(poses))
    joints, weights = fit(skin, blocks)
    attrs = skin['attributes']
    ids = np.flatnonzero((weights != attrs['WEIGHTS_0']).any(axis=1))
    record = dict(schema='fms-elbow-fit/2', surface_sha256=SURFACE_SHA, controls=CONTROLS,
                  sprint_sha256=SPRINT, intervals=INTERVALS, radius_m=RADIUS, public_ready=False,
                  movement_approved=False, vertices=ids.tolist(), weights=weights[ids].tolist(),
                  joints=joints[ids].tolist(), parent_weights_sha256=digest(attrs['WEIGHTS_0']),
                  parent_joints_sha256=digest(attrs['JOINTS_0']), weights_sha256=digest(weights),
                  joints_sha256=digest(joints))
    folder.mkdir(parents=True)
    path = folder / 'elbow-fit.json'
    write(path, record)
    print(len(ids), sha256(path.read_bytes()).hexdigest(), flush=True)
    from motion_clip_elbow import checked_elbow, elbow_skin
    elbow_skin(skin, checked_elbow(path))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('parent')
    parser.add_argument('sprint')
    args = parser.parse_args()
    calibrate(args.run, args.parent, args.sprint)
    raise SystemExit(2)
