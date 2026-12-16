"""Offline two-bone elbow calibration on two frozen MPFB contact solves.

One scalar per welded material point transfers weight from lowerarm01 to
upperarm02. Train on both actions together. Reference normals come from
the local constant-weight deformation, before the weight gradient is added.
Never use a holdout, a failure ID list or a source contact edit in this fit.
"""

import argparse
from hashlib import sha256

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix

from hand_capabilities_validate import Clip, body, masks, preservation
from motion_clip_shoulder import check_parent, replace_skin
from motion_clip_strain import failed, norm, surface_edges
from motion_clip_surface import SURFACE_SHA, tangent_map
from motion_clips import FPS, directory, encoded, pinned_glb, write
from squat_portable import json_record, require


CONTROLS = {
    'push-up': '0ba4ed19f44defcc9d68b593377ea332189481b6077542e1a5b80b502a943712',
    'jumping-jack': 'daec5a972f1c5b77071ea57ee9506d4c8f95a1e6d4f10e5129055bad8ebcc646',
}
INTERVALS = {'push-up': 24, 'jumping-jack': 16}
ELBOW_SHA = '9c39fd561bc6893478fece411173ddbfd9031ba164d55b8a5243af0d4bc26a06'
PATCH_SHA = '1f1d5e9899485f53a5e1b62b1e050705d7b7d8211ccf73bdc23e7e6a398e3a76'
CREASE_SHA = 'adbba2162ed9d44738854d8ac0896e6fa554176ad6aafd06a6ecf97bf99af51e'
CREASE_PATCH = '8e1d16fa2c9bde8e1088c6d8887c5122f725a3e6619d3bcb494bec7772b6a3bb'
CORRECTIVE_SHA = '77d8e5f6b0c6aa8e79a5c206ffae2aac20ac8027a63b1badda6e3e5e6e81393f'
REGISTERED = (ELBOW_SHA, CREASE_SHA, CORRECTIVE_SHA)


def patch(skin):
    """Return seam representatives and signed slots, zero outside exact two-bone rows."""
    attrs = skin['attributes']
    j, w = attrs['JOINTS_0'], attrs['WEIGHTS_0']
    _, first, inverse = np.unique(attrs['POSITION'], axis=0, return_index=True, return_inverse=True)
    weld = first[inverse]
    require(all(np.array_equal(a, a[weld]) for a in (j, w)), 'Split elbow skin')
    names = np.array(skin['names'])[j]
    slots = np.zeros_like(w, dtype=float)
    for side in 'LR':
        upper = (names == 'upperarm02.' + side) & (w > 0)
        lower = (names == 'lowerarm01.' + side) & (w > 0)
        active = upper.any(axis=1) & lower.any(axis=1) & ((w > 0).sum(axis=1) == 2)
        slots[active] = upper[active].astype(float) - lower[active]
    require(slots.any() and not slots.sum(axis=1).any(), 'No balanced elbow patch')
    return weld, slots


def neighborhood(skin):
    """Include every incident triangle and eligible edge, even at a fixed boundary."""
    weld, slots = patch(skin)
    active = slots.any(axis=1)
    edges, _ = surface_edges(skin['attributes']['POSITION'].astype(float), skin)
    tri = skin['tri']
    faces = weld[tri[active[tri].any(axis=1)]]
    pairs = np.unique(np.sort(weld[edges[active[edges].any(axis=1)]], axis=1), axis=0)
    rows = np.unique(np.r_[faces.ravel(), pairs.ravel()])
    return rows, np.searchsorted(rows, pairs), np.searchsorted(rows, faces), weld, slots


def material_field(skin, operators, rows, faces, basis, slots):
    """Affine point motion per unit weight transfer and a transported front direction."""
    attrs = skin['attributes']
    j = attrs['JOINTS_0'][rows]
    w = attrs['WEIGHTS_0'][rows].astype(float)
    pos = attrs['POSITION'][rows].astype(float)
    x = np.c_[pos, np.ones(len(pos))]
    field = np.stack([np.einsum('tnij,nj->tni', operators[:, idx, :3], x) for idx in j.T], axis=2)
    center = np.einsum('tnkj,nk->tnj', field, w)
    delta = np.einsum('tnkj,nk->tnj', field, slots[rows])
    # Apply the mean of the three local linear parts to both rest tangents.
    # Translations and cross-corner weight differences are intentionally absent.
    linear = sum(operators[:, idx, :3, :3] * y[None, :, None, None] for idx, y in zip(j.T, w.T))
    mean = sum(linear[:, corner] for corner in faces.T) / 3
    rotated = np.einsum('tfnk,fik->tfin', mean, basis @ pos[faces])
    normal = np.cross(rotated[:, :, 0], rotated[:, :, 1])
    length = norm(normal)
    require(np.all(length > 1e-10), 'Undefined local elbow orientation')
    return center, delta, normal / length[:, :, None]


def jacobian(times, ids, coefficients, delta):
    """Sparse map from scalar mass transfers to edge vectors or tangent pairs."""
    vectors = delta[times[:, None], ids].transpose(0, 2, 1)
    data = (coefficients[:, :, None, :] * vectors[:, None]).reshape(-1, ids.shape[1])
    shape = (len(times), coefficients.shape[1], 3, ids.shape[1])
    row, col = np.broadcast_arrays(np.arange(len(data))[:, None],
                                   np.broadcast_to(ids[:, None, None, :], shape).reshape(data.shape))
    return coo_matrix((data.ravel(), (row.ravel(), col.ravel())),
                      shape=(len(data), delta.shape[1])).tocsr()


def objective(edge, tangent, axis, regularizer, power, smooth, protect):
    """Prefer a front-facing patch, also penalizing area loss at grazing angles.

    The interior margins here are costs only. The receiver still evaluates
    every eligible edge and face with the unchanged independent thresholds.
    """
    base, edge_map, protected = edge
    rest, face_map = tangent
    cost = np.where(protected, protect, 1.)
    area_cost = max(10., protect * .15)

    def loss(z):
        edges = base + (edge_map @ z).reshape(-1, 3)
        length = norm(edges)
        err = length - np.clip(length, np.where(protected, .51, .54), 1.90)
        value = (cost * err) @ err
        g = edge_map.T @ (edges * (cost * err / np.maximum(length, 1e-12))[:, None]).ravel()
        tangents = rest + (face_map @ z).reshape(-1, 2, 3)
        a, b = tangents.transpose(1, 0, 2)
        normal = np.cross(a, b)
        area = norm(normal)
        signed = (normal * axis).sum(axis=1)
        shortfall = np.minimum(signed - .18, 0.)
        value += power * (shortfall @ shortfall)
        partial = np.stack((np.cross(b, axis), np.cross(axis, a)), axis=1)
        g += face_map.T @ (partial * (power * shortfall)[:, None, None]).ravel()
        deficit = np.minimum(area - .145, 0.)
        unit = normal / np.maximum(area, 1e-12)[:, None]
        value += area_cost * (deficit @ deficit)
        partial = np.stack((np.cross(b, unit), np.cross(unit, a)), axis=1)
        g += face_map.T @ (partial * (area_cost * deficit)[:, None, None]).ravel()
        grad = smooth * (regularizer @ z + 250 * z)
        return value + grad @ z, 2 * (g + grad)

    return loss


def fit(skin, operators):
    rows, pairs, faces, weld, slots = neighborhood(skin)
    pos = skin['attributes']['POSITION'][rows].astype(float)
    u, v = pairs.T
    length = norm(pos[v] - pos[u])
    basis = tangent_map(pos, faces)
    center, delta, reference = material_field(skin, operators, rows, faces, basis, slots)
    weights = skin['attributes']['WEIGHTS_0'].copy()
    upper = np.where(slots[rows] > 0, weights[rows], 0.).astype(float).sum(axis=1)
    lower = np.where(slots[rows] < 0, weights[rows], 0.).astype(float).sum(axis=1)
    bounds = list(zip(-upper * .999, lower * .999))

    def edge_map(t, i):
        return jacobian(t, pairs[i], (np.array([-1., 1.]) / length[i, None])[:, None], delta)

    prior = norm(center[:, v] - center[:, u]) / length
    protected = ~failed(prior).any(axis=0)
    gradient = edge_map(*np.indices(prior.shape).reshape(2, -1))
    regularizer = gradient.T @ gradient
    active_edges = np.zeros_like(prior, dtype=bool)
    active_faces = np.zeros(reference.shape[:2], dtype=bool)
    z = np.zeros(len(rows))
    # Increase the preservation cost as the working set grows. Always
    # rescan neighboring triangles, including previously healthy ones.
    for power, smooth, protect in ((.4, .04, 20), (1, .01, 32), (2, .003, 60),
                                   (3, .002, 100), (4, .002, 300), (4, .002, 800)):
        xyz = center + delta * z[None, :, None]
        ratio = norm(xyz[:, v] - xyz[:, u]) / length
        tangents = basis @ xyz[:, faces]
        area = np.cross(tangents[:, :, 0], tangents[:, :, 1])
        active_edges |= (ratio < .71) | (ratio > 1.77)
        active_faces |= np.einsum('tij,tij->ti', area, reference) < .4
        t, i = np.where(active_edges)
        f, k = np.where(active_faces)
        edge = ((center[t, v[i]] - center[t, u[i]]) / length[i, None], edge_map(t, i), protected[i])
        face = (basis[k] @ center[f[:, None], faces[k]], jacobian(f, faces[k], basis[k], delta))
        loss = objective(edge, face, reference[f, k], regularizer, power, smooth, protect)
        result = minimize(loss, z, jac=True, method='L-BFGS-B', bounds=bounds,
                          options=dict(maxiter=340, ftol=1e-12))
        require(np.isfinite(result.fun) and result.fun <= loss(z)[0] and
                (result.success or result.nit == 340), 'Unusable elbow correction')
        z = result.x
        print(protect, result.nit, result.fun, flush=True)
    weights[rows] = weights[rows] + slots[rows] * z[:, None]
    return weights[weld]


def digest(values):
    return sha256(values.tobytes()).hexdigest()


def calibrate(run, parent):
    folder = directory(run)
    folder.mkdir(parents=True)
    blocks = []
    baseline = None
    for key, pin in CONTROLS.items():
        g, b, _ = pinned_glb(directory(parent) / key / 'diagnostic.glb', pin)
        clip, skin = Clip(g, b), body(g, b)
        if baseline is not None:
            preservation(skin, baseline)
        baseline = skin
        times = np.linspace(0, round(clip.duration * FPS) / FPS, INTERVALS[key] + 1)
        for t in times:
            world = clip.world(t)
            blocks.append(np.stack([world[j] for j in skin['joints']]) @ skin['ibm'])
    weights = fit(skin, np.stack(blocks))
    before = skin['attributes']['WEIGHTS_0']
    ids = np.flatnonzero((weights != before).any(axis=1))
    record = dict(schema='fms-elbow-fit/1', surface_sha256=SURFACE_SHA, controls=CONTROLS,
                  intervals=INTERVALS, public_ready=False, movement_approved=False,
                  vertices=ids.tolist(), weights=weights[ids].tolist(),
                  parent_weights_sha256=digest(before), weights_sha256=digest(weights))
    path = folder / 'elbow-fit.json'
    write(path, record)
    print(len(ids), sha256(path.read_bytes()).hexdigest(), flush=True)
    elbow_skin(skin, checked_elbow(path))


def checked_elbow(path, *, corrective=False):
    with path.open('rb') as stream:
        raw = stream.read(2**19)
    pin = sha256(raw).hexdigest()
    require(len(raw) < 2**19 and pin in REGISTERED, 'Unregistered elbow fit')
    require(not corrective or pin == CORRECTIVE_SHA, 'Expected frozen elbow shapes')
    return json_record(raw)


def elbow_digest(record):
    pin = sha256(encoded(record) + b'\n').hexdigest()
    require(pin in REGISTERED, 'Unregistered elbow fit')
    return pin


def elbow_patch(skin, record):
    if elbow_digest(record) in (CREASE_SHA, CORRECTIVE_SHA):
        from motion_clip_crease import expanded
        return expanded(skin)
    return skin, *patch(skin)


def elbow_skin(skin, record, *, transfer=False):
    """Replay exact rows only. A stress control may have a different wrist field."""
    prepared, weld, slots = elbow_patch(skin, record)
    extended = record['schema'] in ('fms-elbow-fit/2', 'fms-elbow-fit/3')
    attrs = skin['attributes']
    before = attrs['WEIGHTS_0']
    ids = np.asarray(record['vertices'])
    require(slots[ids].any(axis=1).all(), 'Weight outside elbow patch')
    local = b''.join(attrs[k][ids].tobytes() for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'))
    require(sha256(local).hexdigest() == (CREASE_PATCH if extended else PATCH_SHA), 'Wrong elbow patch')
    if not transfer:
        require(digest(before) == record['parent_weights_sha256'], 'Wrong elbow parent')
    after = before.copy()
    after[ids] = record['weights']
    joints = attrs['JOINTS_0']
    if extended:
        expected = np.where(after > 0, prepared['attributes']['JOINTS_0'], joints)
        require(np.array_equal(expected[ids], record['joints']) and
                (transfer or (digest(joints) == record['parent_joints_sha256'] and
                              digest(expected) == record['joints_sha256'])), 'Wrong crease joints')
        joints = expected
    else:
        require(np.array_equal(after > 0, before > 0), 'Changed elbow membership')
    require(np.array_equal(after, after[weld]) and np.array_equal(joints, joints[weld]) and
            np.array_equal(before[slots == 0], after[slots == 0]) and
            (after >= 0).all() and (after[before > 0] > 0).all() and
            np.allclose(after[ids].sum(axis=1), 1., rtol=0., atol=2e-7) and
            (transfer or digest(after) == record['weights_sha256']), 'Invalid elbow weights or seam')
    result = dict(skin, attributes=dict(attrs, JOINTS_0=joints, WEIGHTS_0=after))
    for side in 'LR':
        old, new = masks(skin, side), masks(result, side)
        # The majority forearm label can move within this two-bone patch.
        # All distal masks are invariant, including the forearm/wrist boundary.
        for key in old:
            changed = np.flatnonzero(old[key] != new[key])
            require(not len(changed) or (key == 'forearm' and np.isin(changed, ids).all()),
                    'Changed distal membership')
    return result


def apply_elbow(document, binary, record, folder):
    check_parent(document, binary, folder, CONTROLS)
    skin = body(document, binary)
    result = elbow_skin(skin, record)
    replace_skin(document, binary, skin, result)
    receipt = dict(sha256=elbow_digest(record), control_sha256=CONTROLS[folder.name],
                   vertices=len(record['vertices']), weights_sha256=record['weights_sha256'], public_ready=False)
    if 'joints' in record:
        receipt.update(joints_sha256=record['joints_sha256'])
    if receipt['sha256'] == CORRECTIVE_SHA:
        from motion_clip_shapes import append_shapes
        receipt.update(corrective=append_shapes(document, binary, result, record, align=True))
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('parent', help='Frozen contact batch')
    args = parser.parse_args()
    calibrate(args.run, args.parent)
    raise SystemExit(2)
