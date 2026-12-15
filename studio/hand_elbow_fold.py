"""Offline dihedral and strain relaxation on the welded MPFB elbow."""

import numpy as np
from scipy.optimize import minimize

from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges


# Aim below the export limit to leave room for interpolation between keys.
FOLD_RESERVE_DEG = 4.
MAX_ITERATIONS = 500
TRAJECTORY_ITERATIONS = 160


def add_vectors(target, indices, vectors):
    for axis in range(3):
        target[:, axis] += np.bincount(indices, vectors[:, axis], minlength=len(target))


def face_geometry(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    u, v = b - a, c - a
    normal = np.cross(u, v)
    double_area = np.linalg.norm(normal, axis=1).clip(1e-12)
    return u, v, normal / double_area[:, None], double_area


class ElbowFoldRelaxation:
    """Fit a separated seed over all affected edges with the outer welds pinned."""

    def __init__(self, field, bind):
        self.field = field
        self.fold_pairs = fold_edges(field, field.mobile)
        faces, pairs = np.unique(self.fold_pairs, return_inverse=True)
        self.pairs = pairs.reshape(self.fold_pairs.shape)
        welded = field.weld[field.tri[faces]]
        self.welds, triangles = np.unique(welded, return_inverse=True)
        self.triangles = triangles.reshape(welded.shape)
        self.mobile = field.mobile[field.first[self.welds]]
        self.moving_faces = self.mobile[self.triangles].any(axis=1)
        edges = np.vstack([self.triangles[:, [corner, (corner + 1) % 3]] for corner in range(3)])
        edges = np.unique(np.sort(edges, axis=1), axis=0)
        self.edges = edges[(edges[:, 0] != edges[:, 1]) & self.mobile[edges].any(axis=1)]
        self.first = field.first[self.welds]
        rest = bind[self.first].astype(float)
        a, b = self.edges.T
        lengths = np.linalg.norm(rest[b] - rest[a], axis=1)
        self.scale = float(np.median(lengths))
        self.lengths = lengths / self.scale
        self.areas = face_geometry(rest / self.scale, self.triangles)[3]

    def coordinates(self, before_material, seed):
        pairs = self.fold_pairs
        baseline = fold_angles(before_material, self.field.tri, pairs)
        limit = np.minimum(180., baseline + MAX_FOLD_INCREASE_DEG - FOLD_RESERVE_DEG)
        vertices = seed[self.first]
        initial = (vertices - vertices.mean(axis=0)) / self.scale
        return initial, np.deg2rad(limit)

    def fit(self, before_material, seed):
        initial, limit = self.coordinates(before_material, seed)
        zero = np.zeros(3 * self.mobile.sum())
        result = minimize(self.loss, zero, args=(initial, limit), jac=True,
                          method='L-BFGS-B', options=dict(maxiter=MAX_ITERATIONS, maxcor=12, ftol=1e-10, gtol=1e-7))
        self.check_result(result)
        delta = np.zeros((len(self.field.first), 3))
        delta[self.welds[self.mobile]] = result.x.reshape(-1, 3) * self.scale
        return seed + delta[self.field.weld], dict(iterations=int(result.nit), loss=float(result.fun),
                                                  converged=bool(result.success))

    def fit_trajectory(self, start, frames):
        """Refine anchor displacements using the exported interpolation at midpoints."""

        def objective(values):
            local = values.reshape(start.shape)
            gradient = np.zeros_like(local)
            total = 0.
            for initial, limit, keys, maps in frames:
                # Each map evaluates the anchor's posed displacement after
                # unskinning at that anchor and skinning at this sampled pose.
                change = np.einsum('kvij,kvj->vi', maps, local[keys])
                loss, slope = self.loss(change.ravel(), initial, limit)
                gradient[keys] += np.einsum('kvij,vi->kvj', maps, slope.reshape(-1, 3))
                total += loss
            return total, gradient.ravel()

        result = minimize(objective, start.ravel(), jac=True, method='L-BFGS-B',
                          options=dict(maxiter=TRAJECTORY_ITERATIONS, maxcor=8, ftol=1e-9, gtol=1e-6))
        self.check_result(result)
        return result.x.reshape(start.shape), dict(iterations=int(result.nit), loss=float(result.fun),
                                                   converged=bool(result.success))

    @staticmethod
    def check_result(result):
        if not np.isfinite(result.x).all() or not np.isfinite(result.fun):
            raise ValueError('Elbow fold relaxation produced a nonfinite surface')

    def loss(self, values, initial, limit):
        change = np.zeros_like(initial)
        change[self.mobile] = values.reshape(-1, 3)
        points = initial + change
        u, v, normals, areas = face_geometry(points, self.triangles)
        left, right = self.pairs.T
        dot = np.einsum('ij,ij->i', normals[left], normals[right]).clip(-1. + 1e-10, 1. - 1e-10)
        excess = np.maximum(np.arccos(dot) - limit, 0.)
        bend_gradient = -excess / np.sqrt(1. - dot**2)
        normal_gradient = np.zeros_like(normals)
        add_vectors(normal_gradient, left, bend_gradient[:, None] * normals[right])
        add_vectors(normal_gradient, right, bend_gradient[:, None] * normals[left])
        normal_gradient -= np.einsum('ij,ij->i', normal_gradient, normals)[:, None] * normals
        normal_gradient /= areas[:, None]

        # Check the complete neighborhood. Use tighter soft strain targets than
        # the decoded geometry gate and keep displacements small and distributed.
        area_shortfall = np.minimum(areas / self.areas - .18, 0.) * self.moving_faces
        normal_gradient += (area_shortfall / self.areas)[:, None] * normals
        d_u, d_v = np.cross(v, normal_gradient), np.cross(normal_gradient, u)
        a, b, c = self.triangles.T
        gradient = .0009 * change
        add_vectors(gradient, a, -d_u - d_v)
        add_vectors(gradient, b, d_u)
        add_vectors(gradient, c, d_v)

        a, b = self.edges.T
        edges = points[b] - points[a]
        length = np.linalg.norm(edges, axis=1).clip(1e-12)
        ratio = length / self.lengths
        strain = ratio - ratio.clip(.56, 1.88)
        difference = change[b] - change[a]
        edge_gradient = (1.8 * strain / (length * self.lengths))[:, None] * edges + .005 * difference
        add_vectors(gradient, a, -edge_gradient)
        add_vectors(gradient, b, edge_gradient)
        loss = (excess @ excess + area_shortfall @ area_shortfall + 1.8 * (strain @ strain)
                + .0009 * np.sum(change**2) + .005 * np.sum(difference**2)) / 2.
        return loss, gradient[self.mobile].ravel()
