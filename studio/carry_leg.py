"""One bounded MPFB skin exchange across the planted Walk stride.

Only the longer stride supplies calibration poses. Each welded point trades
mass between existing bone groups in their original proportions. No new
influences, morphs, pose keys or contact targets enter the solve.
"""

import numpy as np

from hand_mounted_grip import with_weights
from motion_clip_corrective import region
from motion_clip_flank import solve_patch, surface_domain, transport
from motion_clip_strain import norm
from squat_portable import require


# Open height intervals in MPFB bind metres, then distal and proximal groups.
BANDS = {
    'hip': (.74, 1.055, ('upperleg',), ('spine', 'pelvis', 'root')),
    'knee': (.39, .67, ('lowerleg',), ('upperleg',)),
    'ankle': (.055, .18, ('foot.',), ('lowerleg',)),
}
MIDLINE_M = 1e-6


def exchange(skin, part):
    """Return one signed unit transfer per eligible vertex, including UV copies."""
    low, high, distal, proximal = BANDS[part]
    attr = skin['attributes']
    joints, weights = attr['JOINTS_0'], attr['WEIGHTS_0']
    y = attr['POSITION'][:, 1]

    def group(prefixes):
        return np.array([n.startswith(prefixes) for n in skin['names']])[joints]

    a, b = group(distal), group(proximal)
    compatible = (a | b | (weights == 0)).all(axis=1)
    # Some MPFB vertices also follow the opposite pelvis or shin. Keep
    # those slots byte-identical. The import's near-zero X coordinates
    # can change sign under a bind round trip. Pin that centre strip.
    x = attr['POSITION'][:, :1]
    left, right = [np.array([n.endswith(s) for n in skin['names']])[joints] for s in ('.L', '.R')]
    own = ((x > MIDLINE_M) & ~right) | ((x < -MIDLINE_M) & ~left)
    a, b = a & own, b & own
    m, q = [(mask * weights).sum(1, dtype=float) for mask in (a, b)]
    active = (m > 1e-5) & (q > 1e-5) & (y > low) & (y < high) & compatible
    if part == 'ankle':
        active &= ~(((left & (x < 0)) | (right & (x > 0))) & (weights > 0)).any(axis=1)
        # StandingRig selects foot/toe mass > .9999. Keep those rows
        # immobile and leave a margin below that cut on the other side.
        active &= m < .9998
    shift = np.zeros(weights.shape)
    shift[active] = (a[active] * weights[active] / m[active, None]
                     - b[active] * weights[active] / q[active, None])
    lower, upper = np.maximum(-.999 * m, -.25), np.minimum(.999 * q, .25)
    if part == 'ankle':
        lower = np.where(m > .5, np.maximum(lower, .500001 - m), lower)
        upper = np.minimum(upper, np.where(m > .5, .99985, .499999) - m)
    require((lower[active] <= 0).all() and (upper[active] >= 0).all(), 'Ambiguous foot mass')
    return active, shift, np.column_stack((lower, upper))


def welded_rows(skin):
    weld, _ = region(skin)
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        values = skin['attributes'][key]
        require(np.array_equal(values, values[weld]), 'Split carry skin')
    return weld


def fit(skin, operators):
    """Calibrate only scalar masses. Normalize by maximum posed travel in mm."""
    weld = welded_rows(skin)
    result = {}
    for part in BANDS:
        active, shift, bounds = exchange(skin, part)
        domain = surface_domain(skin, weld, active)
        rows, free = domain[:2]
        center, rotation = transport(skin, rows, operators)
        tangent, _ = transport(with_weights(skin, shift), rows, operators)
        scale = np.maximum(norm(tangent).max(axis=0), 1.)
        ids = rows[free]
        linear = (tangent / scale[None, :, None])[..., None]
        z = solve_patch(part, domain, center, linear, np.ones((len(operators), 1)),
                        bounds=bounds[ids] * scale[free, None], bind_linear=rotation)
        amount = np.clip(z[free, 0, 0] / scale[free], *bounds[ids].T)
        result[part] = dict(rows=ids.tolist(), mass=amount.tolist())
    return result


def apply(skin, fields):
    """Reconstruct from original slots and masses, never from a replacement skin."""
    weld = welded_rows(skin)
    prior = skin['attributes']['WEIGHTS_0']
    weights = prior.copy()
    occupied = np.zeros(len(prior), bool)
    require(fields.keys() == BANDS.keys(), 'Incomplete carry fields')
    for part in BANDS:
        active, shift, limits = exchange(skin, part)
        ids = np.unique(weld[active])
        field = fields[part]
        require(set(field) == {'rows', 'mass'} and np.array_equal(ids, field['rows'])
                and len(ids) and not occupied[active].any(), 'Unexpected welded rows')
        mass = np.asarray(field['mass'], float)
        lo, hi = limits[ids].T
        require(mass.shape == ids.shape and np.isfinite(mass).all()
                and (mass >= lo).all() and (mass <= hi).all(), 'Invalid mass exchange')
        weights[ids] += shift[ids] * mass[:, None]
        # Rounding four slots independently can put an already rounded
        # parent sum outside the decoder's 2e-7 limit. Absorb its residual
        # in the largest movable slot only, before expanding the weld.
        fix = ids[abs(weights[ids].sum(axis=1) - 1.) > 2e-7]
        if len(fix):
            slot = np.argmax(weights[fix] * (shift[fix] != 0), axis=1)
            weights[fix, slot] += 1. - weights[fix].sum(axis=1, dtype=float)
        occupied |= active
    weights = weights[weld]
    require(np.isfinite(weights).all() and (weights >= 0).all()
            and np.array_equal(weights > 0, prior > 0)
            and np.max(abs(weights.sum(axis=1) - 1.)) <= 2e-7
            and np.array_equal(weights[~occupied], prior[~occupied]), 'Invalid carry weights')
    return with_weights(skin, weights)
