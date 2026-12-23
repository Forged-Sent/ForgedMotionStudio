"""Directional ankle morphs on the original MPFB foot and shin weights.

Fit against rotations about the bind pivot, without loading an action.
The synthetic box is a stress domain, not an anatomical range or evidence
of support. Reopen actual exports to assess boundary faces and contacts.
"""

from itertools import product

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import body
from motion_clip_corrective import region
from motion_clip_flank import ramp, solve_patch, surface_domain, transport
from motion_clip_flank_review import UNAPPROVED, posed_normals
from motion_clip_leg import rotations
from motion_clip_rig import ATHLETE_SHA, bind_body
from motion_clip_strain import norm
from squat_portable import fields, require


GRID = ((-60, -40, -20, 0, 20, 40, 55, 75), (-40, -15, 0, 10), (-20, 0, 23))
FIT_SHA = '4437e3059708d8201860c68162edd3bd8610a68a970fe64cfa95069baddff719'
MODES = ('AnklePosX', 'AnkleNegX', 'AnkleNegY', 'AnklePosZ', 'AnkleNegZ')
NAMES = [mode + side for side in 'LR' for mode in MODES]


def mirror(side):
    # Rotation vectors are axial. Reflection across X reverses Y and Z.
    sign = {'L': 1., 'R': -1.}[side]
    return np.array([1., sign, sign])


def angles(skin, operators, side):
    relative, = rotations(skin, operators, 'ankle', side)
    return Rotation.from_matrix(relative).as_rotvec(degrees=True) * mirror(side)


def drive(skin, operators, side):
    """Eased, one-sided components. Never share a sign change across the two feet."""
    x, y, z = angles(skin, operators, side).T
    return ramp(np.column_stack((x / 85., -x / 75., -y / 50., z / 35., -z / 35.)))


def envelope(skin, operators):
    """Keep both the older action-distance test and this independent box test visible."""
    low, high = np.array([(axis[0], axis[-1]) for axis in GRID]).T
    result = {}
    for side in 'LR':
        turns = angles(skin, operators, side)
        require(np.isfinite(turns).all(), 'Nonfinite ankle rotation')
        outside = ((turns < low) | (turns > high)).any(axis=1)
        result[side] = dict(min_deg=turns.min(0).tolist(), max_deg=turns.max(0).tolist(),
                            samples=len(turns), outside=int(outside.sum()))
    return result


def stress(skin, turns):
    """Rotate each foot and its toes together about its own joint in the bind basis."""
    turns = np.asarray(turns, float)
    require(turns.ndim == 2 and turns.shape[1] == 3 and len(turns) and
            np.all(norm(turns) < 180.), 'Invalid ankle stress sweep')
    names = skin['names']
    operators = np.tile(np.eye(4), (len(turns), len(names), 1, 1))
    for side in 'LR':
        foot = names.index('foot.' + side)
        pivot = np.linalg.inv(skin['ibm'][foot])[:3, 3]
        rotation = Rotation.from_rotvec(turns * mirror(side), degrees=True).as_matrix()
        operators[:, foot, :3, :3] = rotation
        operators[:, foot, :3, 3] = pivot - rotation @ pivot
        for i, name in enumerate(names):
            if name.startswith('toe') and name.endswith('.' + side):
                operators[:, i] = operators[:, foot]
    return operators


def patch(skin, side):
    """Include both banks of the fold. Freeze the plantar surface and all toe weights."""
    attrs = skin['attributes']
    weld, _ = region(skin)
    y = attrs['POSITION'][:, 1].astype(float)
    allowed = np.array([n.startswith(('foot.', 'lowerleg')) and n.endswith('.' + side)
                        for n in skin['names']])
    local = (allowed[attrs['JOINTS_0']] | (attrs['WEIGHTS_0'] == 0)).all(1)
    active = (y > .055) & (y < .2) & local
    require(active.any() and np.array_equal(active, active[weld]), 'Split ankle domain')
    return weld, active


def fit():
    skin = body(*bind_body())
    operators = stress(skin, list(product(*GRID)))
    blocks = []
    for side in 'LR':
        domain = surface_domain(skin, *patch(skin, side))
        rows, free = domain[:2]
        weights = drive(skin, operators, side)
        center, linear = transport(skin, rows, operators)
        # The original crease can already be inverted. Reference each face
        # to its transported bind tangents, never to that collapsed pose.
        z = solve_patch('ankle' + side, domain, center, linear, weights, bind_linear=linear)
        offsets = (z[free] * .001).astype('<f4')
        normals = posed_normals(skin, domain, operators, weights, offsets.astype(float))
        blocks.append(dict(side=side, rows=rows[free].tolist(), offsets_m=offsets.tolist(),
                           normals=normals.tolist()))
    return dict(schema='fms-ankle-fit/1', athlete_sha256=ATHLETE_SHA, turns_deg=GRID,
                poses=len(operators), fields=blocks, **UNAPPROVED)


def targets(skin, record):
    """Authenticate the basis, including stationary corners, before expanding UV copies."""
    fields(record, schema='fms-ankle-fit/1', athlete_sha256=ATHLETE_SHA, **UNAPPROVED)
    bind = body(*bind_body())
    for side, data in zip('LR', record['fields'], strict=True):
        weld, active = patch(skin, side)
        rows, free = surface_domain(skin, weld, active)[:2]
        require(data['side'] == side and np.array_equal(rows[free], data['rows']),
                'Different ankle field domain')
        incident = np.isin(weld, rows)
        for name in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'):
            require(np.array_equal(skin['attributes'][name][incident], bind['attributes'][name][incident]),
                    'Different ankle bind')
        arrays = {}
        for role, name in [('POSITION', 'offsets_m'), ('NORMAL', 'normals')]:
            v = np.array(data[name], dtype='<f4')
            require(v.shape == (free.sum(), len(MODES), 3) and np.isfinite(v).all(),
                    'Invalid ankle vectors')
            expanded = np.zeros((len(weld), len(MODES), 3), dtype='<f4')
            expanded[rows[free]] = v
            arrays[role] = expanded[weld]
            require(not arrays[role][~active].any(), 'Outside ankle field')
        for i in range(len(MODES)):
            yield {role: a[:, i] for role, a in arrays.items()}
