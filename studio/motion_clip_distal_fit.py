"""Isolate digit skin from a remote shin or forearm on two frozen solves."""

import numpy as np

from hand_capabilities_validate import body, masks
from motion_clip_elbow import digest
from motion_clip_shoulder import check_parent, replace_skin
from motion_clip_support import region
from squat_portable import require


CONTROLS = {
    'push-up': '3aa4190971e9b81f19b0da312142267dbc0c596e5eb1467cdabafba54add56f6',
    'jumping-jack': 'c9bdb509fb42c7a0b3443b3a2e08472eec02a1f0193ad952b63919d96cb95c45',
}


def distal_skin(skin):
    """Keep ratios between existing local influences at digit-majority points.

    A shin turns relative to a planted foot and a forearm relative to a
    planted hand. Neither should pull on the distal digits across those
    joints. Never select rows by posed height, drift or measured strain.
    """
    attrs = skin['attributes']
    weights = attrs['WEIGHTS_0'].copy()
    joints = attrs['JOINTS_0'].copy()
    _, first, inverse = np.unique(attrs['POSITION'], axis=0, return_index=True, return_inverse=True)
    weld = first[inverse]
    require(all(np.array_equal(x, x[weld]) for x in (weights, joints)), 'Split distal skin')
    counts = {}
    for side in 'LR':
        for digit, remote, local in [('toe', 'lowerleg01', ('toe', 'foot.')),
                                     ('finger', 'lowerarm01', ('finger', 'metacarpal', 'wrist.'))]:
            eligible = region(skin, side, digit)
            distant = (joints == skin['names'].index(remote + '.' + side)) & (weights > 0)
            rows = eligible & distant.any(axis=1)
            allowed = np.array([n.startswith(local) and n.endswith('.' + side) for n in skin['names']])
            remove = rows[:, None] & distant
            require((weights[remove] <= .025).all() and
                    (allowed[joints[rows]] | distant[rows] | (weights[rows] == 0)).all(),
                    'Unexpected proximal weight or mixed digit chain')
            counts[digit + '.' + side] = int(rows.sum())
            weights[remove] = 0
            joints[remove] = 0
            weights[rows] /= weights[rows].sum(axis=1, keepdims=True)
    active = (weights != attrs['WEIGHTS_0']).any(axis=1)
    require(active.any() and int(active.sum()) == sum(counts.values()) and
            np.isfinite(weights).all() and (weights >= 0).all() and
            np.max(abs(weights.sum(axis=1)-1)) <= 2e-7 and np.array_equal(weights, weights[weld]),
            'Invalid distal projection')
    result = dict(skin, attributes=dict(attrs, JOINTS_0=joints, WEIGHTS_0=weights))
    boundary = {}
    for side in 'LR':
        old, new = masks(skin, side), masks(result, side)
        for key in ('hand', 'palm', 'thumb', 'index', 'thumb_web', 'forearm'):
            require(np.array_equal(old[key], new[key]), 'Changed hand region')
        boundary[side] = int((old['wrist_boundary'] & ~new['wrist_boundary']).sum())
        for family in ('toe', ('toe', 'foot.'), ('wrist.', 'metacarpal')):
            require(np.array_equal(region(skin, side, family), region(result, side, family)),
                    'Changed support region')
    return result, dict(rows=counts, welded_points=int(len(np.unique(weld[active]))),
                        retained_wrist_witnesses=boundary, joints_sha256=digest(joints),
                        weights_sha256=digest(weights))


def refine(folder, document, binary, solve, *, restart=None, source_path=False):
    """Authenticate the exact shaped parent before either optional change."""
    require(not source_path or restart is not None, 'Source path requires the stationary control')
    check_parent(document, binary, folder, CONTROLS)
    parent = body(document, binary)
    revised, info = distal_skin(parent)
    if restart is not None:
        # Re-solve from the original support control. Never time-warp an
        # already interpolated athlete, or reuse its old driver samples.
        from motion_clip_planted import refine as planted
        from motion_clip_shapes import append_shapes
        g, b, rig, profile, rows, original, elbow = restart
        require(profile.constraint == 'stationary-palm-toe', 'Expected stationary repeat')
        document, binary = planted(folder, g, b, rig, profile, rows, original,
                                   ease=not source_path, source_path=source_path)
        solve['constraint'] = original['constraint']
        solve['planted_fit'] = original['planted_fit']
        solve['channels'] = original['channels']
        replace_skin(document, binary, body(document, binary), revised)
        solve['elbow_fit']['corrective'] = append_shapes(document, binary, revised, elbow, align=True)
    else:
        replace_skin(document, binary, parent, revised)
    solve['distal_fit'] = dict(schema='fms-distal-fit/1', control_sha256=CONTROLS[folder.name],
                               eased_entry=restart is not None and not source_path, public_ready=False,
                               movement_approved=False, **info)
    return document, binary
