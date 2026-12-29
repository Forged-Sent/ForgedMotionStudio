"""Shared lower-body calibration for private MPFB skin studies.

Fit one bounded, time-independent ankle weight exchange and three sparse
displacement fields per side. Input poses are the frozen contact solves.
No support trajectories, failure lists or stress controls drive the fit.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from motion_clip_corrective import region
from motion_clip_flank import drive as flank_drive, ramp, solve_patch, surface_domain, transport
from motion_clip_flank_review import posed_normals
from motion_clip_strain import norm
from squat_portable import require


MODES = {'knee': ('KneeBend',), 'hip': ('HipBend', 'HipSpreadBend')}
NAMES = [mode + side for part in MODES for side in 'LR' for mode in MODES[part]]
PAIRS = {'flank': (('spine01', 'shoulder01.'), ('spine01', 'upperarm01.')),
         'knee': (('upperleg02.', 'lowerleg01.'),),
         'hip': (('pelvis.', 'upperleg01.'),),
         'ankle': (('lowerleg02.', 'foot.'),)}
# Round the worst nearest-pose distance on the two 192 Hz calibration
# replays up to a whole degree. This is an extrapolation veto, never a
# deformation test, support test or biomechanical range of motion.
LIMIT_DEG = {'flank': 10, 'knee': 4, 'hip': 3, 'ankle': 5}


def rotations(skin, operators, part, side):
    """Relative rotations in the rest basis. Translation and whole-body turns cancel."""
    def matrix(name):
        node = name + side if name.endswith('.') else name
        return operators[:, skin['names'].index(node), :3, :3]

    return [np.linalg.inv(matrix(a)) @ matrix(b) for a, b in PAIRS[part]]


def coverage(skin, calibration, observed):
    """Measure each disjoint side against its own calibration poses.

    The closest shoulder cannot be combined with the arm from another
    pose. Opposite limbs need not move in phase. Both must be covered.
    """
    result = {}
    for part, limit in LIMIT_DEG.items():
        peaks = []
        for side in 'LR':
            distances = []
            for a, b in zip(rotations(skin, calibration, part, side),
                            rotations(skin, observed, part, side), strict=True):
                # trace(B A^T) = 1 + 2 cos(angle). Project the float32
                # skin matrices back to rotations before measuring.
                a, b = (Rotation.from_matrix(x).as_matrix() for x in (a, b))
                cosine = (np.einsum('nij,mij->nm', b, a) - 1.) * .5
                distances.append(np.degrees(np.arccos(np.clip(cosine, -1., 1.))))
            peaks.append(float(np.max(np.min(np.maximum.reduce(distances), axis=1))))
        peak = max(peaks)
        require(np.isfinite(peak), 'Nonfinite relative rotation')
        result[part] = dict(maximum_deg=peak, limit_deg=limit, covered=peak <= limit)
    return result


def bend(skin, operators, part, side):
    relative, = rotations(skin, operators, part, side)
    angle = Rotation.from_matrix(relative).as_rotvec(degrees=True)
    if part == 'knee':
        return ramp((angle[:, :1] - 9.) / 51.)
    require(part == 'hip', 'Unknown leg driver')
    flex = ramp((-angle[:, 0] - 8.) / 24.)
    spread = ramp((angle[:, 2] * {'L': 1., 'R': -1.}[side] - 1.) / 20.)
    return np.column_stack((flex * (1. - spread), flex * spread))


def drive(skin, operators, enabled):
    """One decision per region for the entire take. No switching at individual poses."""
    blocks = []
    for part in ('flank', *MODES):
        for side in 'LR':
            v = (flank_drive(skin, operators, side) if part == 'flank'
                 else bend(skin, operators, part, side))
            blocks.append(v if enabled[part] else np.zeros_like(v))
    return np.column_stack(blocks)


def patch(skin, part, side):
    """Free the inside of the fold. Exclude mixed-side rows and the torso field."""
    weld, _ = region(skin)
    attrs = skin['attributes']
    x, y, _ = attrs['POSITION'].astype(float).T
    low, high = {'knee': (.41, .65), 'hip': (.76, 1.003)}[part]
    allowed = np.array([n.startswith(('spine', 'pelvis', 'upperleg', 'lowerleg')) and
                        ('.' not in n or n.endswith('.' + side)) for n in skin['names']])
    active = (y > low) & (y < high) & (x * {'L': 1., 'R': -1.}[side] > .007)
    active &= (allowed[attrs['JOINTS_0']] | (attrs['WEIGHTS_0'] == 0)).all(axis=1)
    return weld, active


def ankle_domain(skin):
    """Trade foot mass with both shin bones in their original proportions.

    A majority change would silently redefine the independent sole patch.
    Keep all toe influences, low skin, bones, slots and UV copies fixed.
    """
    weld, _ = region(skin)
    a = skin['attributes']
    y = a['POSITION'][:, 1].astype(float)
    j, w = a['JOINTS_0'], a['WEIGHTS_0']
    require(np.array_equal(j, j[weld]) and np.array_equal(w, w[weld]), 'Split ankle skin')
    foot = np.array([n.startswith('foot.') for n in skin['names']])[j]
    shin = np.array([n.startswith('lowerleg') for n in skin['names']])[j]
    f, s = [(mask * w).sum(1, dtype=float) for mask in (foot, shin)]
    free = (y > .055) & (y < .18) & (f > 1e-5) & (s > 1e-5) & (foot | shin | (w == 0)).all(1)
    for side in 'LR':
        same = np.array([n.endswith('.' + side) for n in skin['names']])[j]
        require(not (free & (same & (w > 0)).any(1) & (~same & (w > 0)).any(1)).any(),
                'Cross-side ankle')
    prepared = surface_domain(skin, weld, free)
    rows, active = prepared[:2]
    ids = rows[active]
    shift = np.zeros(w.shape)
    shift[ids] = (foot[ids] * w[ids]) / f[ids, None] - (shin[ids] * w[ids]) / s[ids, None]
    low, high = np.maximum(-f[ids] * .999, -.25), np.minimum(s[ids] * .999, .25)
    low = np.where(f[ids] > .5, np.maximum(low, .500001 - f[ids]), low)
    high = np.where(f[ids] <= .5, np.minimum(high, .499999 - f[ids]), high)
    require((low <= 0).all() and (high >= 0).all(), 'Ambiguous sole weight')
    return prepared, shift, np.column_stack((low, high))


def ankle_fit(skin, operators):
    prepared, shift, bounds = ankle_domain(skin)
    rows, free = prepared[:2]
    center, _ = transport(skin, rows, operators)
    # The derivative is the difference of the foot and shin transports.
    # Condition each unknown by its largest excursion in millimetres.
    tangent = dict(skin, attributes=dict(skin['attributes'], WEIGHTS_0=shift))
    delta, _ = transport(tangent, rows, operators)
    scale = np.maximum(norm(delta).max(axis=0), 1.)
    linear = (delta / scale[None, :, None])[..., None]
    z = solve_patch('ankle', prepared, center, linear, np.ones((len(operators), 1)),
                    bounds=bounds * scale[free, None])
    ids = rows[free]
    exchange = z[free, 0, 0] / scale[free]
    prior = skin['attributes']['WEIGHTS_0'][ids]
    values = (prior + exchange[:, None] * shift[ids]).astype('<f4')
    return dict(rows=ids.tolist(), original=prior.tolist(), weights=values.tolist())


def fit(skin, operators):
    ankle = ankle_fit(skin, operators)
    fields = []
    for part in MODES:
        for side in 'LR':
            prepared = surface_domain(skin, *patch(skin, part, side))
            rows, free = prepared[:2]
            weights = bend(skin, operators, part, side)
            take = weights.max(axis=1) > 0
            require(take.any(), 'Missing calibration bend')
            z = solve_patch(part + side, prepared, *transport(skin, rows, operators[take]), weights[take])
            offsets = (z[free] * .001).astype('<f4')
            normals = posed_normals(skin, prepared, operators, weights, offsets.astype(float))
            fields.append(dict(part=part, side=side, rows=rows[free].tolist(),
                               offsets_m=offsets.tolist(), normals=normals.tolist()))
    return dict(ankle=ankle, fields=fields)
