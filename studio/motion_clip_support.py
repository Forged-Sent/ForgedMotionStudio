"""Stationary palm and toe targets on the plain MPFB skin.

This is a constrained derivative. The source samples and unmodified canonical
directions remain separate evidence. No extra local translations, scaled
limbs, changed weights or manual exercise keyframes are involved.
"""

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import posed_vertices
from hand_deformation_lab import unit
from locomotion import SIDES, basis, point
from motion_clip_distal import bend_toes, extension


UP = np.array([0., 1., 0.])
CHAINS = {'palm': ('upperarm01', 'lowerarm01', 'wrist'), 'toe': ('upperleg01', 'lowerleg01', 'foot')}
SEGMENTS = {'palm': ('upper_arm', 'forearm', 'hand'), 'toe': ('thigh', 'shin', 'foot')}
MARGIN = .0001  # Leave 0.1 mm for interpolation inside the 1 mm floor band.


def align(a, b):
    """Smallest turn between two directed rays, without an arbitrary flip."""
    a, b = unit(a), unit(b)
    if a @ b < -.999999:
        raise ValueError('Ambiguous reversal at a planted limb')
    return Rotation.from_quat([*np.cross(a, b), 1. + a @ b]).as_matrix()


def root_shift(centers, radii):
    """Nearest common planar translation preserving two chain lengths."""
    a, b = centers
    u, v = radii
    length = np.linalg.norm(b - a)
    if not abs(u - v) < length < u + v:
        raise ValueError('No common root for planted limbs')
    axis = (b - a) / length
    along = (u*u - v*v + length*length) / (2 * length)
    normal = np.array([-axis[1], axis[0]])
    offset = normal * np.sqrt(u*u - along*along)
    center = a + along * axis
    return min((center - offset, center + offset), key=np.linalg.norm)


def stationary_shift(world, chains, goals):
    # In the sagittal plane, preserving each reach is a circle constraint
    # on root displacement. Both sides must agree independently.
    shifts = []
    for side in SIDES:
        centers, radii = [], []
        for kind in CHAINS:
            key = kind + '.' + side
            start, _, end = chains[key]
            origin = point(world, start)
            reach = point(world, end) - origin
            center = goals[key] - origin
            radius2 = reach @ reach - center[0]**2
            if radius2 <= 0:
                raise ValueError('Lateral support exceeds limb reach')
            centers.append(center[1:])
            radii.append(np.sqrt(radius2))
        shifts.append(root_shift(centers, radii))
    shift = np.array([0., *np.mean(shifts, axis=0)])
    if np.linalg.norm(shifts[0] - shifts[1]) >= 1e-5:
        raise ValueError('Asymmetric support requires a different solve')
    return shift


def palm_plane(points):
    """Maximize the supporting triangle, independent of vertex density.

    A vertex count favors the tessellated little-finger edge even when
    there is room to seat both sides. Audit the blended palm separately.
    """
    hull = ConvexHull(points)
    options = []
    for ids, equation in zip(hull.simplices, hull.equations, strict=True):
        down, offset = equation[:3], equation[3]
        if down[1] < -.8:
            a, b, c = points[ids]
            area = np.linalg.norm(np.cross(b - a, c - a))
            options.append((area, down, -offset))
    if not options:
        raise ValueError('No downward palm support plane')
    _, down, height = max(options, key=lambda option: option[0])
    return align(down, -UP), height


def region(skin, side, prefix, threshold=.5):
    attr = skin['attributes']
    matches = np.array([n.endswith('.' + side) and n.startswith(prefix) for n in skin['names']])
    return (attr['WEIGHTS_0'] * matches[attr['JOINTS_0']]).sum(axis=1) > threshold


def toe_turn(skin, xyz, ankle, side):
    """Equalize two distinct distal patches without pitching the toes back."""
    big, second = [xyz[region(skin, side, name)] - ankle for name in ('toe1-2.', 'toe2-3.')]
    def turn(angle):
        return Rotation.from_rotvec([0., 0., angle]).as_matrix()
    def difference(angle):
        row = turn(angle)[1]
        return ((big @ row).min() - (second @ row).min()) * (1 if side == 'L' else -1)
    low, high = np.radians([-15., 15.])
    if difference(low) < 0 or difference(high) > 0:
        raise ValueError('Cannot seat the first two toes with bounded foot roll')
    for _ in range(20):
        middle = (low + high) * .5
        if difference(middle) > 0:
            low = middle
        else:
            high = middle
    return turn(middle), float(np.degrees(middle))


def finger_turn(points, pivot, distal, floor, lower_tip=False):
    """Find a bounded turn toward the plane about a digit's local hinge."""
    axis = unit(np.cross(distal - pivot, UP))
    def turn(angle):
        return Rotation.from_rotvec(axis * angle).as_matrix()
    def gap(angle):
        return ((points - pivot) @ turn(angle)[1]).min() + pivot[1] + floor
    low, high = (-np.pi / 4, 0.) if lower_tip else (0., np.pi / 4)
    if gap(high) < 0. or (lower_tip and gap(low) > 0.):
        raise ValueError('Finger cannot meet the palm plane within the diagnostic range')
    if gap(low) < 0.:
        for _ in range(16):
            middle = (low + high) * .5
            if gap(middle) < 0.:
                low = middle
            else:
                high = middle
        return turn(high), float(np.degrees(high))
    return np.eye(3), 0.


class PlantedSupport:
    """Calibrate once from the first transported pose, then solve both sides."""

    def __init__(self, rig, areas, pose, world, toe_angles=None):
        self.rig = rig
        self.goals, self.rotations, self.chains, self.fingers = {}, {}, {}, {}
        self.foot_roll = {}
        self.toe_angles = toe_angles or {}
        bend_toes(rig, pose, self.toe_angles)
        xyz = posed_vertices(rig.skin, {n: pose.world(n) for n in rig.skin['joints']})
        for key, ids in areas.items():
            patch, side = key.split('.')
            chain = tuple(rig.nodes[name + '.' + side] for name in CHAINS[patch])
            self.chains[key] = chain
            end = chain[-1]
            goal = point(world, end).copy()
            if patch == 'palm':
                turn = self.hand(world, xyz, ids, goal, side)
            else:
                turn, self.foot_roll[side] = toe_turn(rig.skin, xyz, goal, side)
            self.goals[key] = goal
            self.rotations[end] = turn @ basis(world, end)
        if set(areas) != {kind + '.' + s for kind in CHAINS for s in SIDES}:
            raise ValueError('Need both palms and both toes')
        # Mixed finger weights move a few palm vertices. Measure the actual
        # blended result once, before freezing the four support targets.
        trial = rig.bind.pose()
        trial.changes = {node: value.copy() for node, value in pose.changes.items()}
        for _, _, end in self.chains.values():
            trial.orient(end, self.rotations[end])
        self.orient_digits(trial)
        blended = posed_vertices(rig.skin, {n: trial.world(n) for n in rig.skin['joints']})
        for key, (_, _, end) in self.chains.items():
            self.goals[key][1] = trial.world(end)[1, 3] - blended[areas[key], 1].min() + MARGIN

    def orient_digits(self, pose):
        for finger in self.fingers:
            node = self.rig.nodes[finger]
            pose.orient(node, self.rotations[node])

    def hand(self, world, xyz, ids, wrist, side):
        skin = self.rig.skin
        # Exclude vertices blending into the forearm from the plane fit.
        rigid = region(skin, side, ('wrist.', 'metacarpal', 'finger'), .9999)
        turn, height = palm_plane(xyz[ids[rigid[ids]]] - wrist)
        for digit in range(1, 6):
            prefix = f'finger{digit}-'
            active = region(skin, side, prefix)
            start, end = [self.rig.nodes[prefix + k + '.' + side] for k in ('1', '3')]
            pivot, distal = [turn @ (point(world, n) - wrist) for n in (start, end)]
            bend, degrees = finger_turn((xyz[active] - wrist) @ turn.T, pivot, distal, height)
            self.rotations[start] = bend @ turn @ basis(world, start)
            self.fingers[prefix + '1.' + side] = degrees
            # A seated base can hide a hovering tip on any digit. Keep
            # the proximal solution and close only the remaining gap.
            middle = self.rig.nodes[prefix + '2.' + side]
            tips = xyz[region(skin, side, prefix + '3.')]
            def bent(points):
                return ((points - wrist) @ turn.T - pivot) @ bend.T + pivot
            distal_patch = bent(tips)
            if distal_patch[:, 1].min() + height + MARGIN > FLOOR_BAND_M:
                lower, degrees = finger_turn(distal_patch, bent(point(world, middle)),
                                             bent(point(world, end)), height, lower_tip=True)
                self.rotations[middle] = lower @ bend @ turn @ basis(world, middle)
                self.fingers[prefix + '2.' + side] = degrees
        return turn

    def apply(self, pose, world, directions, index=0):
        shift = stationary_shift(world, self.chains, self.goals)
        root = self.rig.bind.root
        pose.move(root, point(world, root) + shift)
        for key, (start, middle, end) in self.chains.items():
            origin = point(world, start)
            turn = align(point(world, end) - origin, self.goals[key] - origin - shift)
            # Bend and roll within the chain are preserved by one rigid turn.
            pose.orient(start, turn @ basis(world, start))
            pose.orient(middle, turn @ basis(world, middle))
            pose.orient(end, self.rotations[end])
            kind, side = key.split('.')
            first, second, last = [name + '.' + side for name in SEGMENTS[kind]]
            for bone in (first, second):
                directions[bone] = turn @ directions[bone]
            rest_axis = self.rig.axes[last][1][:, 0]
            directions[last] = self.rotations[end] @ np.linalg.solve(basis(self.rig.bind.world, end), rest_axis)
            if np.linalg.norm(pose.world(end)[:3, 3] - self.goals[key]) >= 1e-5:
                raise ValueError('Missed stationary endpoint ' + key)
        self.orient_digits(pose)
        bend_toes(self.rig, pose, self.toe_angles)
        return shift

    def record(self):
        return dict(digit_extensions_deg=self.fingers, foot_roll_deg=self.foot_roll,
                    toe_extensions_deg=self.toe_angles,
                    joint_anchors_m={k: v.tolist() for k, v in self.goals.items()})
