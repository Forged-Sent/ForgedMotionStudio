"""Split sharp cloth folds consistently across the bind pose and all garment keys."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def unit(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.all(np.isfinite(lengths) & (lengths > 0)):
        raise ValueError('Invalid garment normal')
    return vectors / lengths


def angular_normals(points, faces):
    """Use corner angles so large triangles cannot dominate a thin folded return."""
    a, b, c = points[faces].transpose(1, 0, 2)
    normals = unit(np.cross(b-a, c-a))
    edges = unit(np.stack((b-a, c-b, a-c), axis=1))
    cosines = -np.sum(edges * np.roll(edges, 1, axis=1), axis=2)
    angles = np.arccos(np.clip(cosines, -1., 1.))
    vertices = np.zeros(points.shape, dtype=float)
    np.add.at(vertices, faces, angles[:, :, None] * normals[:, None])
    return unit(vertices), normals


def split_folds(faces, frames):
    """Join corners through smooth shared edges only, keeping UV islands distinct."""
    corners = np.arange(faces.size).reshape(-1, 3)
    pairs = np.stack((corners, np.roll(corners, -1, axis=1)), axis=-1).reshape(-1, 2)
    edges = faces.ravel()[pairs]
    _, ids, counts = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    order = ids.ravel().argsort()
    shared = np.flatnonzero(np.diff(ids.ravel()[order]) == 0)
    a, b = order[shared], order[shared+1]
    if counts.max() > 2 or not np.array_equal(edges[a], edges[b, ::-1]):
        raise ValueError('Nonmanifold or inconsistent fabric edge')

    # Limit sharp edges to folds where smoothing would put a corner more
    # than 68 degrees from its own face at some key. Include the bind mesh
    # because Blender encodes custom normals relative to its local fans.
    at_risk = np.zeros(len(frames[0]), dtype=bool)
    sharp = np.zeros(len(a), dtype=bool)
    for points in frames:
        normals, face = angular_normals(points, faces)
        at_risk[faces[np.einsum('ijk,ik->ij', normals[faces], face) < .37]] = True
        sharp |= (face[a//3] * face[b//3]).sum(1) < np.cos(np.deg2rad(45))
    crease = sharp & at_risk[edges[a]].any(axis=1)
    u, v = pairs[a[~crease]].ravel(), pairs[b[~crease], ::-1].ravel()
    graph = coo_matrix((np.ones(len(u)), (u, v)), shape=(faces.size, faces.size))
    count, labels = connected_components(graph, directed=False)
    if count >= 65536:
        raise ValueError('Too many garment rows for 16-bit indices')
    _, first = np.unique(labels, return_index=True)
    rows = faces.ravel()[first]
    order = np.argsort(rows, kind='stable')
    return rows[order], order.argsort()[labels].reshape(faces.shape), int(crease.sum())


def local_normals(posed, faces, linear):
    """Undo the blended skin transform for the normal on the actual posed cloth."""
    normals, face = angular_normals(posed, faces)
    if not np.all(np.einsum('ijk,ik->ij', normals[faces], face) > 0):
        raise ValueError('Inward garment shading at a fabric key')
    return unit(np.linalg.solve(linear, normals[:, :, None])[:, :, 0])
