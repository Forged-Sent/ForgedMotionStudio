"""Experimental tee panel with joint strain, bend and area constraints.

The cut and skin come from athlete_garments. Work on the welded shell before
UV and normal splits. All local optimization distances are in millimetres.
"""
import numpy as np
from scipy.optimize import minimize

from athlete_fabric import unit
from athlete_garments import ramp
from athlete_tee_check import hinges
from athlete_yoke import share_tension, transport


def length(x):
    return np.linalg.norm(x, axis=-1)


def dot(a, b):
    return np.sum(a*b, axis=-1)


def face_geometry(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    area = length(cross)
    if not np.all(np.isfinite(area) & (area > 0)):
        raise ValueError('Invalid sleeve triangle')
    longest = np.maximum.reduce([length(b-a), length(c-a), length(c-b)])
    return cross / area[:, None], area, area/longest


def check_fan(before, after, faces):
    """Reject loss of projected area, rotation past 60° or a thin sliver."""
    n0, area0, h0 = face_geometry(before, faces)
    n1, area1, h1 = face_geometry(after, faces)
    cosine = dot(n0, n1)
    projected = cosine*area1/area0
    ratio = h1/h0
    if not np.all((cosine >= .5) & (projected >= .75) & (ratio >= .75)):
        raise ValueError('Underarm fan lost orientation, projected area or altitude')
    return projected, ratio, cosine


def check_intervals(before, after, operators, times, skin_at, faces):
    """Reconstruct the linear pre-skin morph at the actual intervening poses.

    skin_at(t) returns the blended skin matrices in the same compact vertex
    order as before. An interpolant of world positions misses narrow folds.
    """
    clock = np.asarray(times, dtype=float)
    if (before.shape != after.shape or len(clock) != len(before) or len(clock) < 2
            or not np.all(np.isfinite(clock)) or not np.all(np.diff(clock) > 0)):
        raise ValueError('Invalid sleeve key sequence')
    linear = operators[:, :, :3, :3]
    # Solve both cuts with the same translation and linear part.
    world = np.stack((before, after), axis=-1)
    local = np.linalg.solve(linear, world-operators[:, :, :3, 3:4])
    for i, (lo, hi) in enumerate(zip(clock[:-1], clock[1:], strict=True)):
        count = int(np.ceil((hi-lo)*90))
        for t in np.linspace(lo, hi, count, endpoint=False):
            fraction = (t-lo)/(hi-lo)
            p = local[i] + fraction*(local[i+1]-local[i])
            op = skin_at(float(t))
            posed = op[:, :3, :3] @ p + op[:, :3, 3:4]
            check_fan(posed[..., 0], posed[..., 1], faces)
    check_fan(before[-1], after[-1], faces)


def standing_basis(points, faces):
    """Map the two edge vectors into orthogonal material coordinates."""
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.linalg.inv(np.linalg.qr(np.stack((b-a, c-a), axis=-1))[1])


def panel_energy(points, faces, edges, pairs, gain, bases, target):
    """Build a value/analytic-gradient function for one posed panel.

    Combine all forces on a vertex before moving it. A fold can straighten
    only at the cost of its neighbours' own distortion and area terms.
    """
    u, v = edges
    left, right = pairs
    normal, area, height = face_geometry(points, faces)
    # Request extra area on the narrowest faces to allow for interpolation.
    floor = (.90 + .36*ramp((.85-height)/.6))*area

    def evaluate(flat):
        delta = flat.reshape(-1, 3)*gain[:, None]
        current = points+delta
        a, b, c = current[faces].transpose(1, 0, 2)
        sides = np.stack((b-a, c-a), axis=-1)
        cross = np.cross(b-a, c-a)
        now = unit(cross)
        energy = 0.
        gradient = np.zeros_like(sides)
        # Squared distance to the allowed principal stretches. Both the
        # original and refitted standing shapes constrain the biased grain.
        for basis in bases:
            U, scales, Vt = np.linalg.svd(sides @ basis, full_matrices=False)
            error = scales-np.clip(scales, .55, 1.65)
            energy += .5*np.sum(error**2)
            gradient += .5*((U*error[:, None, :]) @ Vt) @ basis.transpose(0, 2, 1)

        # Penalize the dihedral in radians. A cosine-only energy loses
        # leverage as the two walls fold back against one another.
        cosine = np.clip(dot(now[left], now[right]), -1, 1)
        bend = np.maximum(np.arccos(cosine)-1.25, 0)
        kink = np.maximum(bend-.55, 0)
        energy += 6*(dot(bend, bend)+8*dot(kink, kink))
        slope = -(bend+8*kink)/np.sqrt(np.maximum(1-cosine**2, 1e-12))
        dn = np.zeros_like(now)
        np.add.at(dn, left, 6*slope[:, None]*now[right])
        np.add.at(dn, right, 6*slope[:, None]*now[left])
        dc = (dn-dot(dn, now)[:, None]*now)/length(cross)[:, None]

        # Project onto the incoming normal so reversing a triangle can
        # never restore its apparent area. Scatter to all three corners.
        deficit = np.minimum(dot(cross, normal)/floor-1, 0)
        energy += 120*dot(deficit, deficit)
        dc += (120*deficit/floor)[:, None]*normal
        db = gradient[:, :, 0]+np.cross(c-a, dc)
        dc_pos = gradient[:, :, 1]+np.cross(dc, b-a)
        grad = np.zeros_like(delta)
        np.add.at(grad, faces[:, 1], db)
        np.add.at(grad, faces[:, 2], dc_pos)
        np.add.at(grad, faces[:, 0], -db-dc_pos)

        # Bias sliding outward against each incident plane. This soft
        # term cannot certify clearance against the actual body.
        shift = delta[faces]
        travel = length(shift)
        inward = np.minimum(dot(shift, normal[:, None, :])-.10*travel, 0)
        energy += 75*np.sum(inward**2)
        direction = normal[:, None, :]-.10*shift/np.maximum(travel, 1e-8)[:, :, None]
        np.add.at(grad, faces, 75*inward[:, :, None]*direction)

        # Resist long stitches, sudden changes in slide and overall drift.
        line = current[v]-current[u]
        excess = np.maximum(length(line)-target, 0)
        slip = delta[v]-delta[u]
        energy += 4*dot(excess, excess)+.08*np.sum(slip**2)+.12*dot(flat, flat)
        pull = 4*excess[:, None]*unit(line)+.08*slip
        np.add.at(grad, v, pull)
        np.add.at(grad, u, -pull)
        return .5*energy, (grad*gain[:, None]).ravel()+.12*flat

    return evaluate


def fit_panel(reference, frames, faces, gain):
    """Use the same material patch for every key, including standing."""
    left, right, _ = hinges(faces)
    edges = np.vstack([faces[:, [i, (i+1)%3]] for i in range(3)])
    u, v = np.unique(np.sort(edges, axis=1), axis=0).T
    fixed = standing_basis(reference, faces)
    fitted = fixed
    target = 1.65*length(reference[v]-reference[u])
    result = frames.copy()
    for i, points in enumerate(result):
        objective = panel_energy(points, faces, (u, v), (left, right), gain,
                                 (fixed, fitted), target)
        solution = minimize(objective, np.zeros(points.size), jac=True, method='L-BFGS-B',
                            bounds=[(-1.35, 1.35)]*points.size,
                            options={'maxiter': 550, 'ftol': 5e-8})
        if not solution.success or not np.isfinite(solution.fun):
            raise ValueError('Underarm solve failed: '+str(solution.message))
        points += solution.x.reshape(-1, 3)*gain[:, None]
        check_fan(frames[i], points, faces)
        if i == 0:
            fitted = standing_basis(points, faces)
            target = np.minimum(target, 1.65*length(points[v]-points[u]))
    return result


def armhole_patch(bind, faces, start):
    """Keep the fixed corners of every incident face, including the perimeter."""
    x, y, z = bind.T
    pocket = (ramp((.052-abs(abs(x)-.198))/.022) * ramp((.054-abs(y-1.31))/.022)
              * ramp((.062-abs(z+.009))/.019))
    pocket[start:] = 0
    selected = (pocket[faces] > 0).any(axis=1)
    if not selected.any():
        raise ValueError('Missing underarm panel')
    ids, tri = np.unique(faces[selected], return_inverse=True)
    return ids, tri.reshape(-1, 3), pocket[ids]


def support_shirt(bind, faces, matrix, start, frames, neutral, operators, times, skin_at):
    """Pose the upper panel, share rear tension, then fit the underarm fans."""
    trial = frames+transport(bind, faces, matrix, start, frames, neutral, operators)
    share_tension(bind, faces, matrix, start, frames, trial)
    ids, tri, gain = armhole_patch(bind, faces, start)
    fitted = fit_panel(1000*frames[0, ids], 1000*trial[:, ids], tri, gain)
    moving = gain > 0
    trial[:, ids[moving]] = fitted[:, moving]*.001
    check_intervals(frames[:, ids], trial[:, ids], operators[:, ids], times,
                    lambda t: skin_at(t, ids), tri)
    delta = trial-frames
    if np.any(delta[:, start:]) or not np.all(length(delta) < .010):
        raise ValueError('Changed trim or excessive upper panel movement')
    return delta
