"""Calibrate the named MPFB skin and solve a rigid, neutral-wrist arm target.

The wrist aim and short digit limits are authoring constraints. Binding a joint
or reaching a target does not qualify skin deformation or an equipment grip.
"""
from dataclasses import dataclass, field

import numpy as np
from scipy.spatial.transform import Rotation

from hand_deformation_lab import unit
from hand_relaxed import FLEXION, OPEN_RELAXED, calibrate, local_rest


DIGITS = ('thumb', 'index', 'middle', 'ring', 'little')
# These are intentionally bounded trials on the original four-weight skin.
FINGER_LIMITS_DEG = (16., 24., 12.)
THUMB_LIMITS_DEG = (14., 14., 16.)
ANGLE_TOLERANCE_DEG = .001
POSITION_TOLERANCE_M = 1e-5


@dataclass(frozen=True)
class GripPreset:
    implement: str | None
    support: str
    palm_target: str
    shaft_regions: tuple = ()


GRIP_PRESETS = {
    'OPEN_RELAXED': GripPreset(None, 'unloaded', 'neutral wrist'),
    'NEUTRAL_CARRY': GripPreset('dumbbell', 'one hand', 'inward', ('palm', *DIGITS)),
    'SUPINATED_DUMBBELL_CURL': GripPreset('dumbbell', 'one hand', 'forward', ('palm', *DIGITS)),
    'HIGH_BAR_SUPPORT': GripPreset('barbell', 'upper trapezius and two hands', 'requires review'),
}


def direction_frame(direction, normal):
    return np.column_stack((direction, np.cross(normal, direction), normal))


def perpendicular(vector, axis):
    vector, axis = np.asarray(vector, float), np.asarray(axis, float)
    return unit(vector - (vector @ axis) * axis)


def axial_angle(source, target, axis):
    a, b = perpendicular(source, axis), perpendicular(target, axis)
    return float(np.arctan2(np.cross(a, b) @ axis, a @ b))


def angle_between(first, second):
    axis = np.cross(first, second)
    return float(np.arctan2(np.linalg.norm(axis), first @ second))


@dataclass
class HandRig:
    side: str
    arm: tuple
    chains: dict
    metacarpals: tuple
    joints: dict
    frame: dict
    wrist_rest: Rotation
    points: np.ndarray
    joint_mass: dict
    fingers: dict

    @property
    def wrist(self):
        return self.arm[-1]

    @classmethod
    def from_skin(cls, clip, data, side):
        if side not in ('L', 'R'):
            raise ValueError('Expected one explicit MPFB hand side')
        suffix = '.' + side
        bind = dict(zip(data['names'], np.linalg.inv(data['ibm'].astype(float)), strict=True))
        if len(bind) != len(data['names']) or not np.isfinite(list(bind.values())).all():
            raise ValueError('Invalid MPFB skin binds')
        q, frames = calibrate(clip, data, OPEN_RELAXED)
        arm = tuple(name + suffix for name in ('upperarm02', 'lowerarm01', 'lowerarm02', 'wrist'))
        rays = tuple(f'metacarpal{i}{suffix}' for i in range(1, 5))
        chains = {label: tuple(f'finger{digit}-{link}{suffix}' for link in range(1, 4))
                  for digit, label in enumerate(DIGITS, 1)}
        parents = dict(zip(arm, ('upperarm01' + suffix, *arm[:-1]), strict=True))
        parents.update(dict.fromkeys(rays, arm[-1]))
        for names, root in zip(chains.values(), (arm[-1], *rays), strict=True):
            parents.update(zip(names, (root, *names[:-1]), strict=True))
        wrist_bind = bind[arm[-1]]
        joints = {}
        for name, parent in parents.items():
            if sum(node.get('name') == name for node in clip.nodes) != 1:
                raise ValueError('Ambiguous MPFB joint ' + name)
            neutral = local_rest(clip, bind, name, parent)
            wrist_from_joint = np.linalg.solve(wrist_bind, bind[name])
            if not np.allclose(wrist_from_joint[:3, :3].T @ wrist_from_joint[:3, :3], np.eye(3), atol=1e-5, rtol=0):
                raise ValueError('Nonrigid bind for ' + name)
            joints[name] = dict(node=clip.by_name[name], parent=parent,
                                wrist_from_joint=wrist_from_joint, neutral=neutral)
        frame = frames[side]
        up = np.asarray(frame['palm_axis_in_wrist'])
        normal = np.asarray(frame['palmar_axis_in_wrist'])
        across = unit(np.cross(up, normal)) * (-1 if side == 'L' else 1)
        if across @ (joints[chains['index'][0]]['wrist_from_joint'][:3, 3] -
                     joints[chains['little'][0]]['wrist_from_joint'][:3, 3]) < 0:
            raise ValueError('Unexpected MPFB palm chirality')
        attrs = data['attributes']
        points = (attrs['POSITION'] - wrist_bind[:3, 3]) @ wrist_bind[:3, :3]
        joint_mass = {name: np.sum(attrs['WEIGHTS_0'] * (attrs['JOINTS_0'] == data['names'].index(name)), axis=1)
                      for name in parents}
        axes = dict(up=up, normal=normal, across=across)
        result = cls(side, arm, chains, rays, joints, axes, q[arm[-1]], points, joint_mass, {})
        for digit, (label, names) in enumerate(chains.items(), 1):
            limits = THUMB_LIMITS_DEG if label == 'thumb' else FINGER_LIMITS_DEG
            joints_xyz = np.array([result.pivot(name) for name in names])
            tip_points = points[joint_mass[names[-1]] > .9]
            if len(tip_points) < 12:
                raise ValueError('Missing weighted terminal skin for ' + label)
            terminal = unit(tip_points.mean(axis=0) - joints_xyz[-1])
            along = (tip_points - joints_xyz[-1]) @ terminal
            tip = tip_points[along >= np.quantile(along, .90)].mean(axis=0)
            segments = np.diff(np.vstack((joints_xyz, tip)), axis=0)
            radii, dofs = [], []
            for link, (name, segment, limit) in enumerate(zip(names, segments, limits, strict=True)):
                direction = unit(segment)
                local = points[joint_mass[name] > .55] - joints_xyz[link]
                along = local @ direction
                shaft = (along > .18 * np.linalg.norm(segment)) & (along < .85 * np.linalg.norm(segment))
                cross_section = np.linalg.norm(local[shaft] - along[shaft, None] * direction, axis=1)
                if len(cross_section) < 6:
                    raise ValueError('Missing skin cross section for ' + name)
                radius = float(np.quantile(cross_section, .25))
                if not .002 < radius < .020:
                    raise ValueError('Unsupported MPFB cross section for ' + name)
                radii.append(radius)
                if label == 'thumb':
                    # The thumb closes toward the finger row and the palmar side.
                    axes_local = [('flex', unit(np.cross(direction, normal - across)), 0., limit)]
                    if link == 0:
                        spread = normal * (-1 if np.cross(normal, direction) @ up > 0 else 1)
                        axes_local[:0] = [('abduct', unit(np.cross(direction, normal)), 0., 10.),
                                          ('spread', spread, 0., 8.)]
                else:
                    rotation = joints[name]['wrist_from_joint'][:3, :3]
                    flex = rotation @ frame['fingers'][name]['flexion_axis_local']
                    axes_local = [('flex', flex, FLEXION[digit][link], limit)]
                dofs.append([dict(kind=kind, axis=axis.tolist(), min=0., max=np.deg2rad(maximum),
                                  open=np.deg2rad(opened), closed=np.deg2rad(maximum))
                             for kind, axis, opened, maximum in axes_local])
            result.fingers[label] = dict(names=names, joints=joints_xyz.tolist(), tip=tip.tolist(),
                                         radii=radii, dofs=dofs)
        return result

    def pivot(self, name):
        return self.joints[name]['wrist_from_joint'][:3, 3]

    def model(self, palm_center, palm_spheres):
        return dict(wrist=self.wrist, side=self.side, frame={k: v.tolist() for k, v in self.frame.items()},
                    fingers=self.fingers, palm_center=palm_center.tolist(), palm_spheres=palm_spheres)

    def rotations(self, angles, fraction=1.):
        """Transfer wrist-space solver increments into each original glTF local basis."""
        dofs = {name: axes for f in self.fingers.values() for name, axes in zip(f['names'], f['dofs'], strict=True)}
        if set(angles) != set(dofs) or not 0 <= fraction <= 1:
            raise ValueError('Wrong Handhold joint names or closure amount')
        result = {}
        for name, axes in dofs.items():
            values = np.asarray(angles[name], float)
            if (values.shape != (len(axes),) or not np.isfinite(values).all() or
                    np.any(values < [a['min'] - 1e-7 for a in axes]) or
                    np.any(values > [a['max'] + 1e-7 for a in axes])):
                raise ValueError('Invalid bounded Handhold rotation for ' + name)
            item = self.joints[name]
            frame = item['wrist_from_joint'][:3, :3]
            rotation = item['neutral']
            for a, v in zip(axes, values, strict=True):
                rotation = rotation * Rotation.from_rotvec((frame.T @ a['axis']) * v * fraction)
            result[name] = rotation.as_quat()
        return result


@dataclass(frozen=True)
class WristTarget:
    status: str
    reason: str
    rotations: dict = field(default_factory=dict)
    wrist_world: np.ndarray | None = None
    measurements: dict = field(default_factory=dict)


def solve_wrist(clip, world, rig, position, palm_normal, pole):
    """Solve a two-link reach, then split axial roll over the two forearm bones."""
    position, palm_normal, pole = np.asarray((position, palm_normal, pole), float)
    if position.shape != (3,) or not np.isfinite([position, palm_normal, pole]).all():
        raise ValueError('Expected finite 3D wrist, palm and elbow-pole targets')
    matrices = {name: np.asarray(world[clip.by_name[name]], float) for name in rig.arm}
    shoulder, elbow, distal, wrist = (matrices[n][:3, 3] for n in rig.arm)
    upper, forearm = elbow - shoulder, wrist - elbow
    a, b = np.linalg.norm(upper), np.linalg.norm(forearm)
    distance = np.linalg.norm(position - shoulder)
    if not abs(a - b) + 1e-8 < distance < a + b - 1e-8:
        return WristTarget('UNREACHABLE', 'Wrist position outside the two-link reach')
    try:
        line = unit(position - shoulder)
        over = perpendicular(pole - shoulder, line)
        before_normal = unit(np.cross(upper, forearm))
    except ValueError:
        return WristTarget('UNREACHABLE', 'Singular source elbow or elbow pole')
    along = (a*a - b*b + distance*distance) / (2 * distance)
    elbow_goal = shoulder + along * line + np.sqrt(max(a*a - along*along, 0.)) * over
    upper_goal, forearm_goal = elbow_goal - shoulder, position - elbow_goal
    after_normal = unit(np.cross(upper_goal, forearm_goal))
    bend = np.rad2deg(angle_between(upper_goal, forearm_goal))
    if not 2. <= bend <= 145.:
        return WristTarget('UNREACHABLE', 'Elbow bend outside construction range', measurements={'elbow_bend_deg': bend})
    upper_name, elbow_name, twist_name, wrist_name = rig.arm
    neutral = rig.wrist_rest.as_matrix()
    target_basis = direction_frame(unit(forearm_goal), after_normal)
    aim = target_basis @ direction_frame(unit(forearm), before_normal).T
    terminal = aim @ unit(wrist - distal)
    distal_basis = matrices[twist_name][:3, :3]
    palm = rig.frame['normal']
    try:
        roll = axial_angle(aim @ distal_basis @ neutral @ palm, palm_normal, terminal)
    except ValueError:
        return WristTarget('UNREACHABLE', 'Palm target parallel to the forearm')
    proximal = .43 * roll
    proximal_turn = Rotation.from_rotvec(unit(distal - elbow) * proximal).as_matrix()
    # The prefix roll preserves length but can swing a non-collinear terminal
    # segment. Re-aim the complete forearm vector before applying distal roll.
    rolled_forearm = unit(proximal_turn @ forearm)
    align_axis = np.cross(rolled_forearm, unit(forearm))
    align_angle = angle_between(rolled_forearm, forearm)
    correction = Rotation.from_rotvec(align_axis * (align_angle / max(1e-14, np.linalg.norm(align_axis))))
    swing = aim @ correction.as_matrix() @ proximal_turn
    terminal = swing @ unit(wrist - distal)
    distal_unrolled = swing @ distal_basis
    try:
        distal_roll = axial_angle(distal_unrolled @ neutral @ palm, palm_normal, terminal)
    except ValueError:
        return WristTarget('UNREACHABLE', 'Palm target parallel to the posed forearm')
    turns = np.rad2deg([roll, proximal, distal_roll])
    info = dict(elbow_bend_deg=float(bend), requested_roll_deg=float(turns[0]),
                proximal_roll_deg=float(turns[1]), distal_roll_deg=float(turns[2]))
    if np.any(np.abs(turns) > [110., 48., 78.]):
        return WristTarget('UNREACHABLE', 'Axial roll outside construction range', measurements=info)
    upper_basis = (direction_frame(unit(upper_goal), after_normal)
                   @ direction_frame(unit(upper), before_normal).T @ matrices[upper_name][:3, :3])
    elbow_basis = swing @ matrices[elbow_name][:3, :3]
    forearm_basis = Rotation.from_rotvec(terminal * distal_roll).as_matrix() @ distal_unrolled
    upper_parent = clip.parent[clip.by_name[upper_name]]
    rotations = {name: Rotation.from_matrix(np.linalg.solve(parent, posed)).as_quat()
                 for name, parent, posed in ((upper_name, np.asarray(world[upper_parent])[:3, :3], upper_basis),
                                             (elbow_name, upper_basis, elbow_basis),
                                             (twist_name, elbow_basis, forearm_basis))}
    rotations[wrist_name] = rig.wrist_rest.as_quat()
    solved = np.eye(4)
    solved[:3, :3] = forearm_basis @ neutral
    solved[:3, 3] = elbow_goal + swing @ forearm
    info.update(position_error_m=float(np.linalg.norm(solved[:3, 3] - position)),
                projected_palm_error_deg=float(abs(np.rad2deg(axial_angle(solved[:3, :3] @ palm, palm_normal, terminal)))),
                palm_normal_world=(solved[:3, :3] @ palm).tolist(),
                terminal_axis_world=terminal.tolist())
    if info['position_error_m'] > POSITION_TOLERANCE_M or info['projected_palm_error_deg'] > ANGLE_TOLERANCE_DEG:
        return WristTarget('UNREACHABLE', 'Wrist target exceeds the construction tolerance', measurements=info)
    return WristTarget('REACHABLE', 'Wrist position and projected palm target solved', rotations, solved, info)
