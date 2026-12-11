"""Fit an inward elbow profile correction on a separated welded skin surface."""

import numpy as np
from scipy.optimize import minimize

from hand_deformation_lab import unit
from hand_elbow_fold import ElbowFoldRelaxation, MAX_ITERATIONS, TRAJECTORY_ITERATIONS
from hand_elbow_material import ramp


class ElbowProfile:
    """Recover part of the material section shift inside the original fold and strain limits."""

    def __init__(self, field, bind):
        self.field = field
        self.solver = ElbowFoldRelaxation(field, bind)
        if not np.array_equal(self.solver.welds[self.solver.mobile], field.selected):
            raise ValueError('Profile support differs from the separated material welds')
        self.coverage = np.sin(np.pi * field.fraction)**2 * field.blend[field.selected]
        # Outside this central patch, the welded fold and strain solver supplies the transition.
        self.central = self.coverage > .2
        if not self.central.any():
            raise ValueError('The elbow has no central profile support')

    def goal(self, world):
        field = self.field
        shoulder, elbow, forearm = (np.asarray(world[node])[:3, 3] for node in field.joint_nodes)
        upper, lower = unit(elbow - shoulder), unit(forearm - elbow)
        angle = float(np.arctan2(np.linalg.norm(np.cross(upper, lower)), upper @ lower))
        # The underlying material field already covers onset. Use this profile only at deep flexion.
        activation = float(ramp((np.rad2deg(angle) - 95.) / 25.))
        if activation == 0.:
            return np.zeros((len(field.selected), 3))
        radius = field.width / np.tan(angle / 2.)
        inside_limit = radius - .56 * (field.rest_radius - field.radial) * field.rest_angle / angle
        shift = np.clip(np.max(field.radial - inside_limit), 0., .052)
        inward = unit(lower - upper)
        return (.25 * shift * activation * self.coverage)[:, None] * inward

    def loss(self, values, initial, limit, goal):
        cost, gradient = self.solver.loss(values, initial, limit)
        residual = (values.reshape(-1, 3) - goal)[self.central]
        gradient.reshape(-1, 3)[self.central] += .20 * residual
        return cost + .10 * np.sum(residual**2), gradient

    def fit(self, before, seeded, goal):
        initial, limit = self.solver.coordinates(before, seeded)
        result = minimize(self.loss, np.zeros(goal.size), args=(initial, limit, goal / self.solver.scale),
                          jac=True, method='L-BFGS-B', options=dict(
                              maxiter=MAX_ITERATIONS, maxcor=12, ftol=1e-10, gtol=1e-7))
        self.solver.check_result(result)
        return result.x.reshape(goal.shape), dict(iterations=int(result.nit), converged=bool(result.success))

    def fit_trajectory(self, start, frames):
        """Grade quarter keys through the same pre-skin operators used by the morph tracks."""
        def objective(values):
            coefficients = values.reshape(start.shape)
            total, gradient = 0., np.zeros_like(start)
            for points, limits, target, keys, maps in frames:
                delta = np.einsum('kvij,kvj->vi', maps, coefficients[keys])
                cost, slope = self.loss(delta.ravel(), points, limits, target)
                gradient[keys] += np.einsum('kvij,vi->kvj', maps, slope.reshape(-1, 3))
                total += cost
            return total, gradient.ravel()

        result = minimize(objective, start.ravel(), jac=True, method='L-BFGS-B', options=dict(
            maxiter=TRAJECTORY_ITERATIONS, maxcor=8, ftol=1e-9, gtol=1e-6))
        self.solver.check_result(result)
        return result.x.reshape(start.shape) * self.solver.scale, dict(iterations=int(result.nit),
                                                                     converged=bool(result.success))
