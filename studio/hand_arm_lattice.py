"""Four-influence material lattice for the isolated static MPFB arm derivative."""

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix, eye, vstack
from scipy.sparse.linalg import lsqr

from hand_contact_alignment import static_morphed_body
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges


def proper_rotation(matrices):
    left, _, right = np.linalg.svd(matrices)
    left[..., :, -1] *= np.sign(np.linalg.det(left @ right))[..., None]
    return left @ right


def tetra_binding(points, spacing):
    """Consistent six-tetrahedron subdivision of each rest-space cube."""
    grid = points / spacing
    base = np.floor(grid).astype(int)
    fraction = grid - base
    order = np.argsort(-fraction, axis=1, kind='stable')
    descending = np.take_along_axis(fraction, order, axis=1)
    weights = -np.diff(descending, axis=1, prepend=1., append=0.)
    steps = np.eye(3, dtype=int)[order]
    corners = np.repeat(base[:, None], 4, axis=1)
    corners[:, 1:] += np.cumsum(steps, axis=1)
    coordinates, slots = np.unique(corners.reshape(-1, 3), axis=0, return_inverse=True)
    return spacing * coordinates, slots.reshape(-1, 4), weights


def fold_gradient(points, triangles, normals, lengths, pairs):
    """Derivative of the unsigned dihedral (radians) at nonparallel faces."""
    left, right = pairs.T
    a, b = normals[left], normals[right]
    cosine = np.sum(a*b, axis=1)[:, None]
    sine = np.maximum(np.linalg.norm(np.cross(a, b), axis=1)[:, None], 1e-12)
    values = []
    for faces, direction in ((left, cosine*a-b), (right, cosine*b-a)):
        t = points[triangles[faces]]
        v = direction / (sine * lengths[faces, None])
        g1, g2 = np.cross(t[:, 2]-t[:, 0], v), np.cross(v, t[:, 1]-t[:, 0])
        values.append(np.stack((-g1-g2, g1, g2), axis=1))
    return np.concatenate(values, axis=1)


def limit_bending(case, field, mobile, lattice):
    """Constrain added folding using shared joint translations only."""
    anchors, rotations, centers, slots, weights, pitch = lattice
    vertices = np.flatnonzero(mobile)
    coordinates = coo_matrix((weights.ravel(), (np.repeat(vertices, 4), slots.ravel())),
                             shape=(len(mobile), len(anchors))).tocsr()
    x = case['data']['attributes']['POSITION'].astype(float)
    morphed = static_morphed_body(case['g'], case['b'], case['data'])['attributes']['POSITION']
    start = case['posed'].copy()
    start[mobile] = np.einsum('ns,nsd->nd', weights, centers[slots] +
                              np.einsum('nsij,nsj->nsi', rotations[slots], morphed[mobile, None]-anchors[slots]))
    # The hinge test includes the fixed ring just beyond the movable region.
    all_hinges = fold_edges(field, mobile)
    indices, hinges = np.unique(all_hinges, return_inverse=True)
    hinges = hinges.reshape(-1, 2)
    tri = field.tri[indices]
    before = fold_angles(case['posed'], field.tri, all_hinges)
    # Leave a one-degree margin on the historical limit for finite optimization
    # and GLB quantization. Acceptance still uses the actual decoded 10° guard.
    cap = np.deg2rad(before + MAX_FOLD_INCREASE_DEG - 1.)
    edges = np.unique(np.sort(np.column_stack((tri.ravel(), np.roll(tri, -1, axis=1).ravel())),
                              axis=1), axis=0)
    i, j = edges.T
    length = np.linalg.norm(x[j]-x[i], axis=1)
    i, j, length = i[length>=.0005], j[length>=.0005], length[length>=.0005]
    difference = (coordinates[j]-coordinates[i]).multiply(1/length[:, None]).tocsr()
    base_edge = (start[j]-start[i])/length[:, None]

    def objective(flat):
        shift = flat.reshape(-1, 3) / 1000
        posed = start + coordinates @ shift
        t = posed[tri]
        normal = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
        lengths = np.maximum(np.linalg.norm(normal, axis=1), 1e-30)
        normal /= lengths[:, None]
        a, b = normal[hinges[:, 0]], normal[hinges[:, 1]]
        angle = np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), np.sum(a*b, axis=1))
        excess = angle - cap
        active = excess > 0
        pairs = hinges[active]
        derivative = fold_gradient(posed, tri, normal, lengths, pairs)
        force = np.zeros_like(posed)
        np.add.at(force, tri[pairs].reshape(-1), (excess[active, None, None]*derivative).reshape(-1, 3))
        change = difference @ shift
        now = base_edge+change
        ratio = np.maximum(np.linalg.norm(now, axis=1), 1e-15)
        strain = ratio - np.clip(ratio, .51, 1.98)
        # Preserve the strain-only endpoint where bending already fits. Limit
        # length violations explicitly so a fold cannot trade against stretch.
        energy = excess[active]@excess[active] + strain@strain + .0002*np.sum(change**2)
        grad = coordinates.T @ force + difference.T @ (strain[:, None]*now/ratio[:, None]+.0002*change)
        energy += .00002 * np.sum((shift/pitch)**2)
        grad += .00002 * shift/pitch**2
        return .5*energy, grad.ravel()/1000

    bounds = [(-250*pitch, 250*pitch)] * centers.size
    result = minimize(objective, np.zeros(centers.size), jac=True, method='L-BFGS-B', bounds=bounds,
                      options=dict(maxiter=450, ftol=1e-13, gtol=1e-8))
    if not np.isfinite(result.fun) or not np.isfinite(result.x).all():
        raise ValueError('Nonfinite lattice fit')
    shift = result.x.reshape(-1, 3)/1000
    details = dict(iterations=result.nit, optimizer_status=result.message, energy=float(result.fun),
                   max_support_shift_m=float(np.linalg.norm(shift, axis=1).max()))
    return (anchors, rotations, centers+shift, slots, weights, pitch), details


def pose_lattice(case, field, mobile):
    """Fit joint transforms from the skeleton and fixed border in material space.

    Each tetrahedron's corners are shared skin joints. Rotations follow nearby
    original skin operators. Translations integrate the rotation field along
    mesh edges, including edges leading into the unchanged shoulder and forearm.
    No per-vertex offset or collision target enters the fit.
    """
    data = case['data']
    attrs = data['attributes']
    rest = attrs['POSITION'].astype(float)
    skin = np.array([case['world'][node] for node in data['joints']]) @ data['ibm']
    operators = np.einsum('ns,nsij->nij', attrs['WEIGHTS_0'], skin[attrs['JOINTS_0'], :3, :3])
    original_rotation = proper_rotation(operators)
    _, representative = np.unique(field.weld, return_index=True)
    selected = representative[mobile[representative]]
    x = rest[selected]
    held = case['posed'][selected]
    # A third of the proximal forearm segment sets grid pitch in model units.
    bind = np.linalg.inv(data['ibm'].astype(float))
    forearm = [data['names'].index(n) for n in ('lowerarm01.L', 'lowerarm02.L')]
    spacing = np.linalg.norm(np.diff(bind[forearm, :3, 3], axis=0)) / 3
    anchors, slots, weights = tetra_binding(x, spacing)
    rotations, centers = [], []
    for anchor in anchors:
        # Local weighted rigid fit follows coarse position and skeletal
        # orientation independently of the severe posed edge gradients.
        d = x - anchor
        mass = np.exp(-.5 * np.sum(d*d, axis=1) / spacing**2)
        mass /= mass.sum()
        rotation = proper_rotation(np.einsum('n,nij->ij', mass, original_rotation[selected]))
        centers.append(mass @ (held - d @ rotation.T))
        rotations.append(rotation)
    rotations, centers = np.array(rotations), np.array(centers)
    initial = np.einsum('ns,nsd->nd', weights, centers[slots] +
                        np.einsum('nsij,nsj->nsi', rotations[slots], x[:, None]-anchors[slots]))
    mesh = field.weld[field.tri[mobile[field.tri].any(axis=1)]]
    edges = np.unique(np.sort(np.column_stack((mesh.ravel(), np.roll(mesh, -1, axis=1).ravel())),
                              axis=1), axis=0)
    i, j = representative[edges].T
    direction = rest[j]-rest[i]
    length = np.linalg.norm(direction, axis=1)
    # Minimize strain, giving short edges the same leverage as long edges.
    scale = 1 / np.maximum(.0005, length)
    goal = np.einsum('nij,nj->ni', proper_rotation(operators[i]+operators[j]), direction)
    start = case['posed'][representative].copy()
    start[field.weld[selected]] = initial
    residual = goal - (start[edges[:, 1]] - start[edges[:, 0]])
    coordinates = coo_matrix((weights.ravel(), (np.repeat(field.weld[selected], 4), slots.ravel())),
                             shape=(len(representative), len(anchors))).tocsr()
    gradient = (coordinates[edges[:, 1]] - coordinates[edges[:, 0]]).multiply(scale[:, None])
    # Weak centre tether fixes poorly sampled exterior handles in millimetres.
    system = vstack((gradient, eye(len(anchors)) / spacing), format='csr')
    rhs = np.vstack((scale[:, None] * residual, np.zeros_like(anchors)))
    centers += np.column_stack([lsqr(system, rhs[:, k], atol=1e-10, btol=1e-10,
                                     iter_lim=4*len(anchors))[0] for k in range(3)])
    selected_row = np.full(len(representative), -1, dtype=int)
    selected_row[field.weld[selected]] = np.arange(len(x))
    rows = selected_row[field.weld[mobile]]
    if np.any(rows < 0):
        raise ValueError('Split seam in support mask')
    return anchors, rotations, centers, slots[rows], weights[rows], float(spacing)
