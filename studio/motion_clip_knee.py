"""Private MPFB knee study. Calibrate on rotations of the original bind only.

The stress grid is a deformation experiment, not an anatomical motion range.
Never change joint transforms, retime a take or redistribute skin weights.
"""

from itertools import product

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import body
from motion_clip_ankle import mirror
from motion_clip_flank import ramp, solve_patch, surface_domain, transport
from motion_clip_flank_review import UNAPPROVED, posed_normals
from motion_clip_leg import patch, rotations
from motion_clip_rig import ATHLETE_SHA, bind_body
from motion_clip_strain import norm
from squat_portable import fields, require


# Relative skin rotation vectors in the common bind frame, in degrees.
# Include the near-hinge line as well as oblique flexion. The latter
# shears the two banks of the fold in different directions.
GRID = tuple(product((10., 40., 60., 80., 100., 115., 130.), (12., 30., 44.), (-2., -22., -45.)))
TURNS = GRID + tuple((x, .105 * x, -1.44) for x in (25, 40, 55, 65))
MODES = ('Mid', 'Deep', 'Twist', 'Lateral', 'BentTwist', 'BentLateral')
NAMES = ['Knee' + mode + side for side in 'LR' for mode in MODES]
FIT_SHA = '68fcd09918cc0f93474c05b1691ab0d04f9cb6374e679fc79177a896c6a63f16'


def angles(skin, operators, side):
    relative, = rotations(skin, operators, 'knee', side)
    return Rotation.from_matrix(relative).as_rotvec(degrees=True) * mirror(side)


def drive(skin, operators, side):
    """Separate mid/deep flexion and the off-axis components above the hinge line."""
    x, y, z = angles(skin, operators, side).T
    f = ramp((x - 9.) / 126.)
    twist = ramp((y - .105 * x) / 43.)
    lateral = ramp((-z - 1.44) / 44.)
    return np.column_stack((4 * f * (1 - f), f**2, twist, lateral, f * twist, f * lateral))


def envelope(skin, operators):
    """Record excursions independently of clamped driver values and the old coverage veto."""
    low, high = np.min(TURNS, axis=0), np.max(TURNS, axis=0)
    result = {}
    for side in 'LR':
        turns = angles(skin, operators, side)
        require(np.isfinite(turns).all(), 'Nonfinite knee rotation')
        outside = ((turns < low) | (turns > high)).any(axis=1)
        result[side] = dict(min_deg=turns.min(0).tolist(), max_deg=turns.max(0).tolist(),
                            samples=len(turns), outside=int(outside.sum()))
    return result


def stress(skin, turns):
    """Rigidly transport each shin and its descendants about its inverse-bind knee."""
    turns = np.asarray(turns, float)
    require(turns.ndim == 2 and turns.shape[1] == 3 and len(turns) and
            np.all(norm(turns) < 180.), 'Invalid knee stress sweep')
    names = skin['names']
    operators = np.tile(np.eye(4), (len(turns), len(names), 1, 1))
    for side in 'LR':
        joint = names.index('lowerleg01.' + side)
        pivot = np.linalg.inv(skin['ibm'][joint])[:3, 3]
        rotation = Rotation.from_rotvec(turns * mirror(side), degrees=True).as_matrix()
        for i, name in enumerate(names):
            if name.startswith(('lowerleg', 'foot.', 'toe')) and name.endswith('.' + side):
                operators[:, i, :3, :3] = rotation
                operators[:, i, :3, 3] = pivot - rotation @ pivot
    return operators


def fit():
    skin = body(*bind_body())
    operators = stress(skin, TURNS)
    blocks = []
    for side in 'LR':
        domain = surface_domain(skin, *patch(skin, 'knee', side))
        rows, free = domain[:2]
        weights = drive(skin, operators, side)
        center, linear = transport(skin, rows, operators)
        z = solve_patch('knee' + side, domain, center, linear, weights, bind_linear=linear)
        offsets = (z[free] * .001).astype('<f4')
        normals = posed_normals(skin, domain, operators, weights, offsets.astype(float))
        blocks.append(dict(side=side, rows=rows[free].tolist(), offsets_m=offsets.tolist(),
                           normals=normals.tolist()))
    return dict(schema='fms-knee-fit/1', athlete_sha256=ATHLETE_SHA, turns_deg=TURNS,
                poses=len(operators), fields=blocks, **UNAPPROVED)


def targets(skin, record):
    """Authenticate the incident faces and all their influences before expanding UV copies."""
    fields(record, schema='fms-knee-fit/1', athlete_sha256=ATHLETE_SHA, poses=len(TURNS), **UNAPPROVED)
    require(np.array_equal(record['turns_deg'], TURNS), 'Different knee grid')
    bind = body(*bind_body())
    require(skin['names'] == bind['names'] and np.array_equal(skin['ibm'], bind['ibm'])
            and np.array_equal(skin['tri'], bind['tri']), 'Different knee rig')
    for side, data in zip('LR', record['fields'], strict=True):
        weld, active = patch(bind, 'knee', side)
        rows, free = surface_domain(bind, weld, active)[:2]
        require(data['side'] == side and np.array_equal(rows[free], data['rows']), 'Different knee domain')
        incident = np.isin(weld, rows)
        for name in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'):
            require(np.array_equal(skin['attributes'][name][incident], bind['attributes'][name][incident]),
                    'Different knee bind')
        arrays = {}
        for role, name in [('POSITION', 'offsets_m'), ('NORMAL', 'normals')]:
            v = np.array(data[name], dtype='<f4')
            require(v.shape == (free.sum(), len(MODES), 3) and np.isfinite(v).all(), 'Invalid knee vectors')
            expanded = np.zeros((len(weld), len(MODES), 3), dtype='<f4')
            expanded[rows[free]] = v
            arrays[role] = expanded[weld]
            require(not arrays[role][~active].any(), 'Outside knee field')
        for i in range(len(MODES)):
            yield {role: a[:, i] for role, a in arrays.items()}
