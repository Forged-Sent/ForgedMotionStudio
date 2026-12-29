"""Measured extremities outside the canonical sixteen segment directions."""

import numpy as np
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M
from hand_deformation_lab import unit
from locomotion import SIDES, basis, point


FINGERS = ('index', 'middle', 'ring', 'pinky')
LATERAL = np.array([1., 0., 0.])


def foot_regions(clip, skin, rest, soles, source):
    """Partition the unchanged sole by its position along the rest foot.

    The two rigs have different shoes, toes and segment lengths. Use a
    dimensionless station in the horizontal bind plane. These are geometric
    witnesses, not a pressure map or equivalent anatomical landmarks.
    """
    result = {}
    for side in SIDES:
        suffix = '_' + side.lower() if source else '.' + side
        ankle, ball = [point(rest, clip.by_name[name + suffix])
                       for name in ('foot', 'ball' if source else 'toe3-1')]
        axis = (ball - ankle)[[0, 2]]
        ids = soles['sole.' + side]
        station = (skin[ids] - ankle)[:, [0, 2]] @ axis / (axis @ axis)
        for name, mask in [('heel', station < .2), ('forefoot', (.2 <= station) & (station < 1.)),
                           ('toe', station >= 1.)]:
            if not mask.any():
                raise ValueError('Missing ' + name + ' witnesses on ' + side)
            result[name + '.' + side] = ids[mask]
    return result


def foot_heights(xyz, regions):
    return {k: dict(lowest_m=float(xyz[ids, 1].min()),
                    in_band_vertices=int((abs(xyz[ids, 1]) <= FLOOR_BAND_M).sum()))
            for k, ids in regions.items()}


def ray(world, clip, start, end):
    return unit(point(world, clip.by_name[end]) - point(world, clip.by_name[start]))


def source_extremities(clip, world, rest):
    """Store raw Y-up witnesses alongside the independently normalized motion."""
    result = {}
    for side in SIDES:
        suffix = '_' + side.lower()
        foot, ball, tip = [name + suffix for name in ('foot', 'ball', 'ball_leaf')]
        ankle = clip.by_name[foot]
        turn = basis(world, ankle) @ np.linalg.inv(basis(rest, ankle))
        if not np.allclose(turn.T @ turn, np.eye(3), atol=1e-5) or np.linalg.det(turn) < .99999:
            raise ValueError('Non-rigid source foot')
        def angle(pose, lateral):
            a, b = ray(pose, clip, foot, ball), ray(pose, clip, ball, tip)
            return np.arctan2(np.cross(a, b) @ -lateral, a @ b)
        change = angle(world, turn[:, 0]) - angle(rest, LATERAL)
        fingers = [ray(world, clip, name + '_01' + suffix, name + '_03' + suffix).tolist()
                   for name in FINGERS]
        result[side] = dict(foot_from_bind=turn.tolist(), toe_change_deg=float(np.degrees(change)),
                            finger_rays=fingers)
    return result


def canonical_yaw(data):
    # Conjugate the canonical Z-up yaw into the consumer's Y-up frame.
    to_z = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    return to_z.T @ data['source_to_canonical_yaw'] @ to_z


def extension(cues, limit):
    """Only transfer extension. Negative turns and the uncapped values stay in the source."""
    return {s: float(np.clip(cues[s]['toe_change_deg'], 0., limit)) for s in SIDES}


def bend_toes(rig, pose, angles):
    """Spread each requested turn over the two or three MPFB links.

    All links turn about the same foot-local lateral direction. Setting
    cumulative world rotations preserves local translations and works for
    both moving and fixed ankle targets.
    """
    for side, angle in angles.items():
        ankle = rig.nodes['foot.' + side]
        foot = pose.world(ankle)[:3, :3] @ np.linalg.inv(basis(rig.bind.world, ankle))
        for digit in range(1, 6):
            count = 2 if digit == 1 else 3
            for link in range(1, count + 1):
                node = rig.nodes[f'toe{digit}-{link}.{side}']
                rotation = Rotation.from_rotvec(-LATERAL * np.radians(angle * link / count))
                pose.orient(node, foot @ rotation.as_matrix() @ basis(rig.bind.world, node))


def digit_errors(clip, world, cues, yaw):
    """Check the exported proximal-to-distal rays independently of hand aim."""
    errors = {}
    for side in SIDES:
        for digit, target in enumerate(cues[side]['finger_rays'], 2):
            prefix = f'finger{digit}-'
            actual = ray(world, clip, prefix + '1.' + side, prefix + '3.' + side)
            errors[prefix[:-1] + '.' + side] = float(np.linalg.norm(actual - yaw @ target))
    return errors
