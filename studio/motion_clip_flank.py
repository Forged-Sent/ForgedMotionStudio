"""Offline shoulder and flank corrective on the frozen MPFB diagnostic rig.

Calibrate only on the two contact solves. Neither a frame number, a variation
nor a list of failed edges enters the driver. One shape per mode and side
is shared across actions. A new action is a stress test, never a new fit.
"""

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.spatial.transform import Rotation

from motion_clip_corrective import region as elbow_region
from motion_clip_crease import adjacent, dot, unit
from motion_clip_strain import norm
from motion_clip_surface import tangent_map
from squat_portable import require


MODES = ('Lift', 'Transition', 'Lower')
NAMES = ['Flank' + name + side for side in 'LR' for name in MODES]


def ramp(x):
    """Unit ramp with eased ends to avoid a velocity jump at activation."""
    t = np.clip(x, 0., 1.)
    d = np.minimum(t, 1. - t)
    edge = d * np.minimum(d / .08, 1.) * (2. - np.minimum(d / .08, 1.))
    return np.where(t > .5, 1. - edge, edge)


def drive(skin, operators, side):
    """Chest-relative rotation in the bind basis, mirrored around the sagittal plane."""
    def rotation(name):
        return operators[:, skin['names'].index(name), :3, :3]

    chest = np.linalg.inv(rotation('spine01'))
    sign = {'L': 1., 'R': -1.}[side]

    def turn(name):
        relative = chest @ rotation(name + '.' + side)
        return Rotation.from_matrix(relative).as_rotvec(degrees=True) * [1., sign, sign]

    shoulder, arm = turn('shoulder01'), turn('upperarm01')
    # The split shoulder follows a large lateral raise. In the lowered
    # pose it is nearly neutral, but upper-arm twist still closes the fold.
    lift = ramp((shoulder[:, 2] - 1.5) / 40.) * ramp((arm[:, 2] - 32.) / 14.)
    lower = ramp((arm[:, 0] - 20.) / 38.) * ramp((32. - arm[:, 2]) / 20.)
    # Do not extrapolate across a rotation-vector branch cut or into a
    # large forward/backward swing outside the calibrated raise plane.
    trust = ramp((175. - norm(arm)) / 25.) * ramp((85. - norm(shoulder)) / 25.)
    trust *= ramp((85. - abs(arm[:, 1])) / 25.)
    return trust[:, None] * np.column_stack((lift**2, 2 * lift * (1 - lift), lower))


def patch(skin, side):
    """Include the torso below the old fixed rib boundary. Keep the elbow and distal rigs fixed."""
    weld, elbows = elbow_region(skin)
    attrs = skin['attributes']
    for key in ('WEIGHTS_0', 'JOINTS_0'):
        require(np.array_equal(attrs[key], attrs[key][weld]), 'Split MPFB skin')
    x, y, _ = attrs['POSITION'].astype(float).T
    lateral = x * {'L': 1., 'R': -1.}[side]
    distal = np.array([n.startswith(('lowerarm', 'wrist', 'finger', 'metacarpal', 'foot', 'toe'))
                       for n in skin['names']])
    fixed = elbows | distal[attrs['JOINTS_0']].any(axis=1)
    active = (y > 1.005) & (y < 1.485) & (lateral > .042) & (lateral < .31) & ~fixed
    require(active.any() and np.array_equal(active[weld], active), 'Invalid flank patch')
    return weld, active


def domain(skin, side):
    weld, active = patch(skin, side)
    return surface_domain(skin, weld, active)


def surface_domain(skin, weld, active):
    """Keep the fixed corners of every face incident on a free vertex."""
    require(active.any() and np.array_equal(active[weld], active), 'Invalid welded patch')
    tri = skin['tri']
    faces = weld[tri[active[tri].any(axis=1)]]
    rows = np.unique(faces)
    faces = np.searchsorted(rows, faces)
    pairs = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
    edges = np.unique(np.sort(pairs, axis=1), axis=0)
    points = 1000. * skin['attributes']['POSITION'][rows].astype(float)
    lengths = norm(points[edges[:, 0]] - points[edges[:, 1]])
    keep = lengths >= .5
    return rows, active[rows], points, faces, edges[keep], lengths[keep]


def transport(skin, rows, operators):
    """Posed points in mm and the linear part mapping bind displacements to each pose."""
    attrs = skin['attributes']
    slots = zip(attrs['JOINTS_0'][rows].T, attrs['WEIGHTS_0'][rows].T)
    field = sum(operators[:, ids, :3] * weights[None, :, None, None] for ids, weights in slots)
    rest = np.c_[attrs['POSITION'][rows], np.ones(len(rows))]
    return 1000. * np.einsum('tnij,nj->tni', field, rest), field[:, :, :, :3]


def jacobian(ids, basis, linear, weights, free):
    """Sparse map from free welded offsets to vectors at selected edge/face observations."""
    count, axes, modes = len(ids), basis.shape[1], weights.shape[1]
    # The output is always xyz. The input can be a displacement vector
    # or one scalar controlling the weight exchange at this welded point.
    width = linear.shape[-1]
    row = np.arange(count * axes * 3).reshape(count, axes, 3, 1, 1, 1)
    slots = (np.cumsum(free)[ids] - 1) * modes * width
    col = slots[:, None, None, :, None, None] + np.arange(modes * width).reshape(modes, width)
    values = (basis[:, :, None, :, None, None] * linear.transpose(0, 2, 1, 3)[:, None, :, :, None, :]
              * weights[:, None, None, None, :, None])
    i, j, keep = np.broadcast_arrays(row, col, free[ids][:, None, None, :, None, None])
    matrix = coo_matrix((values[keep], (i[keep], j[keep])),
                        shape=(count * axes * 3, free.sum() * modes * width)).tocsr()
    matrix.eliminate_zeros()
    return matrix


def laplacian(size, edges, lengths):
    a, b = edges.T
    conductance = (10. / lengths)**2
    values = np.r_[conductance, -conductance, -conductance, conductance]
    return coo_matrix((values, (np.r_[a, a, b, b], np.r_[a, b, a, b])), shape=(size, size)).tocsr()


def energy(edge, face, regularizer, stiffness, anchor=None):
    """Differentiate the skinned length, signed area and adjacent normal constraints."""
    base, vectors = edge
    planes, derivatives, reference, (u, v), limit = face
    ceiling = 1.923 if anchor is None else 1.956
    bending = min(.16, stiffness * 5000.) if anchor is None else .0002

    def loss(x):
        change = x if anchor is None else x - anchor
        z = change.reshape(regularizer.shape[0], -1)
        grad = (stiffness * (regularizer @ z + .008 * z)).ravel()
        value = change @ grad
        e = base + (vectors @ x).reshape(-1, 3)
        length = np.maximum(norm(e), 1e-12)
        error = length - np.clip(length, .545, ceiling)
        value += error @ error
        grad += vectors.T @ (e * (error / length)[:, None]).ravel()
        a, b = (planes + (derivatives @ x).reshape(-1, 2, 3)).transpose(1, 0, 2)
        normal = np.cross(a, b)
        signed = np.minimum(dot(normal, reference) - .205, 0.)
        value += 2 * (signed @ signed)
        partial = reference * (2 * signed)[:, None]
        area = np.maximum(norm(normal), 1e-12)
        directions = normal / area[:, None]
        cosine = dot(directions[u], directions[v])
        fold = np.minimum(cosine - limit, 0.)
        value += bending * (fold @ fold)
        for i, j in ((u, v), (v, u)):
            np.add.at(partial, i, (bending * fold / area[i])[:, None] *
                      (directions[j] - cosine[:, None] * directions[i]))
        grad += derivatives.T @ np.stack((np.cross(b, partial), np.cross(partial, a)), axis=1).ravel()
        return value, 2 * grad

    return loss


def worst(values, threshold):
    """At most two new observations per element and pass. Always rescan the whole patch."""
    ranked = np.argsort(-values, axis=0)[:2]
    elements = np.broadcast_to(np.arange(values.shape[1]), ranked.shape)
    keep = values[ranked, elements] > threshold
    return ranked[keep], elements[keep]


def solve(skin, side, operators, weights):
    prepared = domain(skin, side)
    return solve_patch(side, prepared, *transport(skin, prepared[0], operators), weights)


def transported_normals(basis, points, faces, bind_linear):
    """Transport each bind tangent pair with one blend shared by its three corners.

    Varying skin weights can invert a triangle before optimization. Its posed
    normal would then reward keeping the inversion. Remove the spatial
    gradient only for this reference, never from the surface being graded.
    """
    require(bind_linear.shape[1:] == (len(points), 3, 3), 'Invalid bind transport')
    tangents = basis @ points[faces]
    moved = np.einsum('tfij,fkj->tfki', bind_linear[:, faces].mean(axis=2), tangents)
    return unit(np.cross(moved[:, :, 0], moved[:, :, 1]))


def solve_patch(label, prepared, center, linear, weights, *, bounds=None, bind_linear=None):
    """Fit a shared affine perturbation of posed points across the calibration poses."""
    rows, free, points, faces, edges, lengths = prepared
    width = linear.shape[-1]
    require(linear.shape == (*center.shape, width) and center.shape == (len(weights), len(rows), 3)
            and (width == 3 if bounds is None else width == weights.shape[1] == 1),
            'Unexpected patch operator')
    u, v = edges.T
    smooth = laplacian(len(rows), edges, lengths)[free][:, free]
    basis = tangent_map(points, faces)
    if bind_linear is None:
        reference = unit(np.cross(*(basis @ center[:, faces]).transpose(2, 0, 1, 3)))
    else:
        require(bounds is not None and len(bind_linear) == len(center), 'Missing weight transport')
        reference = transported_normals(basis, points, faces, bind_linear)
    links = adjacent(faces)
    first, second = links.T
    prior = dot(reference[:, first], reference[:, second])
    limit = np.minimum(.80, np.maximum(prior - .04, np.minimum(.60, prior + .06)))
    z = np.zeros((len(rows), weights.shape[1], width))
    active = np.zeros((len(weights), len(edges)), bool)
    planes = np.zeros((len(weights), len(faces)), bool)
    folds = np.zeros_like(prior, bool)
    raised = weights.shape[1] == 2
    schedule = (5e-5, 5e-6, 6e-7, 5e-8, 2e-5, 2e-5) if raised else (5e-5, 1e-6, 2e-7)
    if bounds is not None:
        schedule = (5e-5, 3e-6, 3e-7, 5e-8)
        if bind_linear is not None:
            # Refine against the recovered orientation, using the same
            # anchored final passes as the two-mode surface fit.
            schedule += (2e-5, 2e-5)
    for stage, stiffness in enumerate((*schedule, None)):
        offsets = (weights @ z).transpose(1, 0, 2)
        delta = np.einsum('tnij,tnj->tni', linear, offsets)
        xyz = center + delta
        ratio = norm(xyz[:, u] - xyz[:, v]) / lengths
        normals = np.cross(*(basis @ xyz[:, faces]).transpose(2, 0, 1, 3))
        signed = dot(normals, reference)
        directions = unit(normals)
        cosine = dot(directions[:, first], directions[:, second])
        print(label, weights.shape[1], stage, ratio.min(), ratio.max(), signed.min(),
              norm(delta).max(), int((cosine < .5).sum()), flush=True)
        if stiffness is None:
            break
        polish = stage >= 4
        active[worst(ratio, 1.90 if polish else 1.63)] = True
        active[worst(-ratio, -.56 if polish else -.67)] = True
        planes[worst(-signed, -.30 if polish else -.48)] = True
        folds[worst(limit - cosine, -.01)] = True
        h, l = np.where(folds)
        planes[h[:, None], links[l]] = True
        t, k = np.where(active)
        f, r = np.where(planes)
        index = np.full(planes.shape, -1, int)
        index[f, r] = np.arange(len(f))
        edge = ((center[t, v[k]] - center[t, u[k]]) / lengths[k, None],
                jacobian(edges[k], (np.array([-1., 1.]) / lengths[k, None])[:, None],
                         linear[t[:, None], edges[k]], weights[t], free))
        face = (basis[r] @ center[f[:, None], faces[r]],
                jacobian(faces[r], basis[r], linear[f[:, None], faces[r]], weights[f], free),
                reference[f, r], index[h[:, None], links[l]].T, limit[h, l])
        start = z[free].ravel()
        loss = energy(edge, face, smooth, stiffness, start if polish else None)
        result = minimize(loss, start, jac=True, method='L-BFGS-B', bounds=bounds,
                          options=dict(maxiter=470, ftol=1e-12, gtol=1e-7))
        require(np.isfinite(result.fun) and result.fun <= loss(start)[0] and
                (result.success or result.nit == 470), 'Unusable surface correction')
        z[free] = result.x.reshape(-1, weights.shape[1], width)
    return z


def fit(skin, operators):
    """The two overlapping lift modes share a solve. The lowered mode has disjoint support."""
    results = []
    for side in 'LR':
        weights = drive(skin, operators, side)
        require(not np.any(weights[:, 2] * weights[:, :2].sum(axis=1)), 'Overlapping calibration modes')
        rows, free, *_ = domain(skin, side)
        fields = []
        for block in (weights[:, :2], weights[:, 2:]):
            take = block.max(axis=1) > 0
            require(take.any(), 'Missing calibration poses')
            fields.append(solve(skin, side, operators[take], block[take]))
        offsets = np.concatenate(fields, axis=1)[free] * .001
        results.append(dict(side=side, rows=rows[free].tolist(), offsets_m=offsets.astype('<f4').tolist()))
    return results
