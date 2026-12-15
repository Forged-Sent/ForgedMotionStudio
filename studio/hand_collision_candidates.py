"""An optional conservative broad phase for dense hand collision sweeps."""
import numpy as np
from scipy.spatial import cKDTree


def grouped_pairs(triangles, centers, radii):
    """Group enclosing spheres by radius, then retain overlapping boxes.

    If two triangles intersect, their enclosing spheres intersect. Each pair
    of groups is queried at the sum of its two maximum radii. The subsequent
    box test uses the same slack as the original collision screen.
    """
    if not len(radii) or not np.isfinite(radii).all() or np.any(radii < 0):
        raise ValueError('Expected finite nonnegative triangle radii')
    largest = float(radii.max())
    if largest == 0.:
        return np.empty((0, 2), dtype=np.intp)
    scaled = np.maximum(radii / largest, 2.**-6)
    buckets = np.floor(np.log2(scaled)).astype(int)
    lo = triangles.min(axis=1)
    hi = triangles.max(axis=1)
    groups = []
    for bucket in np.unique(buckets):
        ids = np.flatnonzero(buckets == bucket)
        groups.append((ids, cKDTree(centers[ids]), float(radii[ids].max())))
    result = []
    slack = 1e-12
    for left, (a_ids, a_tree, a_max) in enumerate(groups):
        for right in range(left, len(groups)):
            b_ids, b_tree, b_max = groups[right]
            limit = a_max + b_max + slack
            if left == right:
                sample = a_tree.query_pairs(limit, output_type='ndarray')
                a, b = a_ids[sample[:, 0]], b_ids[sample[:, 1]]
            else:
                sample = a_tree.sparse_distance_matrix(b_tree, limit, output_type='ndarray')
                a, b = a_ids[sample['i']], b_ids[sample['j']]
            keep = np.ones(len(a), dtype=bool)
            for axis in range(3):
                keep &= (lo[a, axis] <= hi[b, axis] + slack) & (lo[b, axis] <= hi[a, axis] + slack)
            a, b = a[keep], b[keep]
            result.append(np.column_stack((np.minimum(a, b), np.maximum(a, b))))
    pairs = np.concatenate(result)
    return pairs[np.lexsort((pairs[:, 1], pairs[:, 0]))]


def incident_pairs(triangles, patches):
    """Find box-overlapping pairs with at least one face in a requested patch."""
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    centers = triangles.mean(axis=1)
    radii = np.linalg.norm(triangles-centers[:, None], axis=2).max(axis=1)
    slack = 1e-12
    buckets = np.floor(np.log2(np.maximum(radii, slack))).astype(int)

    def bins(indices):
        groups = []
        for bucket in np.unique(buckets[indices]):
            ids = indices[buckets[indices] == bucket]
            groups.append((ids, cKDTree(centers[ids]), float(radii[ids].max())))
        return groups

    result = []
    for faces in patches:
        lower, upper = lo[faces].min(axis=0), hi[faces].max(axis=0)
        nearby = np.flatnonzero(((lo <= upper+slack) & (hi >= lower-slack)).all(axis=1))
        other_groups = bins(nearby)
        for a, a_tree, a_radius in bins(faces):
            for b, b_tree, b_radius in other_groups:
                matches = a_tree.sparse_distance_matrix(b_tree, a_radius+b_radius+slack, output_type='ndarray')
                x, y = a[matches['i']], b[matches['j']]
                overlap = (x != y) & ((lo[x] <= hi[y]+slack) & (lo[y] <= hi[x]+slack)).all(axis=1)
                result.append(np.sort(np.column_stack((x[overlap], y[overlap])), axis=1))
    return np.unique(np.concatenate(result), axis=0) if result else np.empty((0, 2), dtype=int)
