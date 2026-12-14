"""Fit the shorts inseam on the existing welded cut, in posed millimetres."""
import numpy as np
from scipy.sparse import coo_matrix, diags, eye, vstack
from scipy.sparse.linalg import factorized

from athlete_armhole import check_fan, dot, length, standing_basis
from athlete_fabric import unit
from athlete_garments import ramp


def gusset_patch(bind, faces, start):
    """Use both sides of the seam and all triangles touching the free interior."""
    x, y, z = bind.T
    gain = (ramp((.056-abs(x))/.029) * ramp((.066-abs(y-.843))/.036)
            * ramp((.087-abs(z-.025))/.038))
    gain[start:] = 0
    selected = np.flatnonzero((gain[faces] > 0).any(axis=1))
    if not len(selected):
        raise ValueError('Missing shorts inseam')
    ids, local = np.unique(faces[selected], return_inverse=True)
    return ids, local.reshape(-1, 3), gain[ids], selected


def material_axes(points, faces, basis):
    """Freeze the two principal material directions before moving any corner.

    Each pair of sparse rows maps the same world displacement field onto
    derivatives along the two *standing* directions. The unit vectors give
    their current directions in space. This also sees shear between edges.
    """
    sides = (points[faces[:, 1:]]-points[faces[:, :1]]).transpose(0, 2, 1)
    left, scales, right = np.linalg.svd(sides @ basis, full_matrices=False)
    if not np.all(np.isfinite(scales) & (scales > 0)):
        raise ValueError('Collapsed gusset triangle')
    weights = np.array([[-1., -1.], [1., 0.], [0., 1.]]) @ basis @ right.transpose(0, 2, 1)
    rows = np.arange(scales.size).repeat(3)
    cols = np.repeat(faces, 2, axis=0).ravel()
    gradient = coo_matrix((weights.transpose(0, 2, 1).ravel(), (rows, cols)),
                          shape=(scales.size, len(points))).tocsr()
    return gradient, left.transpose(0, 2, 1).reshape(-1, 3), scales.ravel()


def radial_limit(vectors, radius):
    return vectors*np.minimum(1., radius/np.maximum(length(vectors), 1e-12))[:, None]


def project_grain(change, axis, scale):
    """Share tension without giving a long direction its neighbour's slack."""
    along = dot(change, axis)
    across = change-along[:, None]*axis
    # Encourage recovery across the short direction. Limit rotation by the
    # incoming length so the very thin medial triangles cannot turn freely.
    target = along + .25*(np.clip(scale+along, .64, 1.60)-(scale+along))
    target += .75*(np.clip(scale+target, .54, 1.93)-(scale+target))
    target = np.maximum(target, -.11*scale)
    # SVD orders each pair long, short. Reserve at least 91% of the
    # projected rectangle when requesting a shorter long axis. The actual
    # incident triangles are checked separately after the shared solve.
    long, short = scale[::2], scale[1::2]
    reserve = np.maximum(.79, .91*short/(short+target[1::2]))
    pull = along[::2]-.63*np.maximum(long+along[::2]-1.66, 0.)
    target[::2] = np.maximum(pull, long*(reserve-1))
    return target[:, None]*axis + radial_limit(.83*across, .22*scale)


def fit_key(standing, points, faces, gain, gap):
    """Alternate local strain requests and a shared sparse displacement solve.

    The displacement budget uses the measured distance to nearby skin at
    this pose. It is a construction estimate, never a collision verdict.
    """
    if (not np.all(np.isfinite(gap) & (gap > 0)) or gap.shape != (len(points),)
            or gain.shape != gap.shape or not np.all((gain >= 0) & (gain <= 1))):
        raise ValueError('Invalid shorts support')
    check_fan(standing, standing, faces)
    check_fan(points, points, faces)
    gradient, axis, scale = material_axes(points, faces, standing_basis(standing, faces))
    edges = np.vstack([faces[:, [i, (i+1) % 3]] for i in range(3)])
    u, v = np.unique(np.sort(edges, axis=1), axis=0).T
    rest = length(standing[v]-standing[u])
    rows = np.tile(np.arange(len(u)), 2)
    links = coo_matrix((np.r_[-1/rest, 1/rest], (rows, np.r_[u, v])),
                       shape=(len(u), len(points))).tocsr()
    stitches = links @ points
    direction = unit(stitches)
    # Relative stiffnesses for material derivatives, stitches and drift.
    op = vstack([gradient, 3.*links, .38*eye(len(points))], format='csr') @ diags(gain)
    solve = factorized((op.T @ op + .006*eye(len(points))).tocsc())
    transpose = op.T.tocsr()
    dual = np.zeros((op.shape[0], 3))
    request = np.zeros_like(dual)
    a, b = len(scale), len(scale)+len(u)
    radius = np.minimum(.55*gap, 3.)
    # Fixed work per pose. Requests can conflict at a shared stitch, so
    # measure the resulting fabric instead of assuming exact projection.
    for _ in range(260):
        step = solve(transpose @ (request-dual))
        actual = op @ step
        proposed = actual+dual
        request[:a] = project_grain(proposed[:a], axis, scale)
        line = stitches + proposed[a:b]/3.
        line += (.82*np.maximum(.545-dot(line, direction), 0))[:, None]*direction
        request[a:b] = 3.*(.97*radial_limit(line, 1.738)+.03*line-stitches)
        request[b:] = radial_limit(proposed[b:], .38*radius)
        dual += actual-request
    # Keep some motion in reserve for pre-skin interpolation.
    shift = .92*step*gain[:, None]
    if not np.all(length(shift) <= radius) or np.any(shift[gain == 0]):
        raise ValueError('Excessive inseam displacement')
    check_fan(points, points+shift, faces)
    return shift
