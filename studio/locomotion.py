"""Retarget a straight, periodic walking stride onto a rigid-segment MPFB leg chain."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import Clip, posed_vertices
from hand_deformation_lab import unit
from hand_grip_rig import direction_frame
from hand_lab_export import add
from motion import from_m2m


SIDES = ('L', 'R')
INTERVALS = 100
STANCE_END = 58
SOLE_OFFSET_M = .00015
FLAT_START, FLAT_END = 15, 24


def matrix(world, node):
    return np.asarray(world[node], dtype=float)


def point(world, node):
    return matrix(world, node)[:3, 3]


def basis(world, node):
    return matrix(world, node)[:3, :3]


def hermite_offset(t, first, last, first_slope, last_slope):
    """Endpoint correction that matches both position and velocity."""
    return ((1 - t)**2 * (1 + 2 * t) * first + t*t * (3 - 2*t) * last
            + t * (1 - t)**2 * first_slope + t*t * (t - 1) * last_slope)


@dataclass
class WalkSource:
    normalized: dict
    pelvis: np.ndarray
    pelvis_delta: Rotation
    chest_delta: Rotation
    ankle: dict
    ankle_bind: dict
    pitch: dict
    knee_pole: dict
    stride_m: float
    duration_s: float
    bind_hip_height_m: float

    @classmethod
    def from_clip(cls, path, clip_name, gltf, blob):
        clip = Clip(gltf, blob, animation=clip_name)
        bind = Clip(dict(gltf, animations=[]), blob).world(0.)
        # The vendored stride has 50 source intervals at 30 Hz. The additional
        # half frames give the support rocker a finer clock than the input keys.
        normalized = from_m2m(path, clip_name, fps=60)
        if len(normalized['frames']) != INTERVALS + 1:
            raise ValueError('Expected the pinned two-step Mesh2Motion stride')
        nodes = clip.by_name
        worlds = [clip.world(clip.duration * k / INTERVALS) for k in range(INTERVALS + 1)]
        def path_of(joint):
            return np.array([point(world, nodes[joint]) for world in worlds])
        def delta(joint):
            base = basis(bind, nodes[joint])
            return Rotation.from_matrix(np.array([basis(world, nodes[joint]) @ base.T for world in worlds]))
        bind_pelvis = point(bind, nodes['pelvis'])
        pelvis = path_of('pelvis') - bind_pelvis
        ankle, ankle_bind, pitch, pole = {}, {}, {}, {}
        for side in SIDES:
            label = side.lower()
            foot, ball = f'foot_{label}', f'ball_{label}'
            ankle[side] = path_of(foot)
            ankle_bind[side] = point(bind, nodes[foot])
            bone = path_of(ball) - ankle[side]
            rest = point(bind, nodes[ball]) - ankle_bind[side]
            pitch[side] = np.arctan2(-bone[:, 1], bone[:, 2]) - np.arctan2(-rest[1], rest[2])
            # The normalized segment directions give the preferred knee plane.
            native = ((1., 0., 0.), (0., 0., -1.), (0., 1., 0.))
            thigh = np.array([row['dirs'][f'thigh.{side}'] for row in normalized['frames']]) @ native
            shin = np.array([row['dirs'][f'shin.{side}'] for row in normalized['frames']]) @ native
            summed = thigh + shin
            bend = thigh - (thigh * summed).sum(axis=1)[:, None] * summed / (summed*summed).sum(axis=1)[:, None]
            # Keep the forward knee pole when a source key approaches extension.
            pole[side] = np.array([unit([.25 * v[0], 0., max(.02, v[2])]) for v in bend])
        flat = np.arange(FLAT_START, FLAT_END + 1)
        rates = [np.polyfit(flat, ankle[side][flat + shift, 2], 1)[0]
                 for side, shift in (('L', 0), ('R', INTERVALS // 2))]
        stride_m = -float(np.mean(rates)) * INTERVALS
        if not .9 < stride_m < 1.5 or np.ptp(pelvis[:, 2]) > .005:
            raise ValueError('Source changed its in-place travel or flat-stance rate')
        return cls(normalized, pelvis, delta('pelvis'), delta('spine_03'),
                   ankle, ankle_bind, pitch, pole, stride_m, clip.duration, float(bind_pelvis[1]))


class StandingRig:
    """A frozen MPFB pose with local TRS and a small world-space editing seam."""

    def __init__(self, clip, skin):
        self.clip = clip
        self.world = clip.world(0.)
        self.locals = [np.linalg.solve(matrix(self.world, clip.parent[i]), matrix(self.world, i))
                       if i in clip.parent else matrix(self.world, i) for i in range(len(clip.nodes))]
        self.points = posed_vertices(skin, self.world)
        self.root = clip.by_name['root']
        self.chest = clip.by_name['spine05']
        self.legs = {side: Leg(self, skin, side) for side in SIDES}

    def pose(self):
        return Pose(self)


class Pose:
    def __init__(self, rig):
        self.rig = rig
        self.changes = {}

    def world(self, node):
        locals_ = self.changes.get(node, self.rig.locals[node])
        parent = self.rig.clip.parent.get(node)
        return self.world(parent) @ locals_ if parent is not None else locals_

    def orient(self, node, rotation):
        parent = self.world(self.rig.clip.parent[node])
        local = self.changes.setdefault(node, self.rig.locals[node].copy())
        local[:3, :3] = np.linalg.solve(parent[:3, :3], rotation)

    def move(self, node, position):
        parent = self.world(self.rig.clip.parent[node])
        local = self.changes.setdefault(node, self.rig.locals[node].copy())
        local[:3, 3] = np.linalg.solve(parent[:3, :3], position - parent[:3, 3])


class Leg:
    def __init__(self, rig, skin, side):
        names = rig.clip.by_name
        self.hip, self.knee, self.ankle = (names[f'{n}.{side}'] for n in ('upperleg01', 'lowerleg01', 'foot'))
        hip, knee, foot = (point(rig.world, i) for i in (self.hip, self.knee, self.ankle))
        self.origin = foot
        upper, lower = knee - hip, foot - knee
        self.lengths = np.linalg.norm(upper), np.linalg.norm(lower)
        # The standing chain is collinear to micrometre precision. Its tiny
        # numerical cross product cannot establish the neutral twist axis.
        axis = unit(np.cross(upper, [0., 0., -1.]))
        self.compensation = [direction_frame(unit(segment), axis).T @ basis(rig.world, node)
                             for segment, node in ((upper, self.hip), (lower, self.knee))]
        self.foot_basis = basis(rig.world, self.ankle)
        foot_slots = [i for i, name in enumerate(skin['names'])
                      if name.endswith('.' + side) and name.startswith(('foot.', 'toe'))]
        attr = skin['attributes']
        mass = (attr['WEIGHTS_0'] * np.isin(attr['JOINTS_0'], foot_slots)).sum(axis=1)
        self.vertices = np.flatnonzero((mass > .9999) & (rig.points[:, 1] < foot[1] + .02))
        if len(self.vertices) < 100:
            raise ValueError('Cannot calibrate a support patch from the exported foot')
        self.surface = rig.points[self.vertices] - foot

    def bend(self, pose, goal, pole, foot_turn):
        a, b = self.lengths
        hip = pose.world(self.hip)[:3, 3]
        reach = np.linalg.norm(goal - hip)
        if not abs(a - b) + 1e-6 < reach < a + b - 1e-6:
            raise ValueError(f'Foot support is unreachable ({reach:.6f} m; {a+b:.6f} m total)')
        aim = (goal - hip) / reach
        over = unit(pole - pole @ aim * aim)
        along = (a*a - b*b + reach*reach) / (2 * reach)
        knee = hip + aim * along + over * np.sqrt(a*a - along*along)
        upper, lower = knee - hip, goal - knee
        axis = unit(np.cross(upper, lower))
        for i, segment, offset in zip((self.hip, self.knee), (upper, lower), self.compensation, strict=True):
            pose.orient(i, direction_frame(unit(segment), axis) @ offset)
        pose.orient(self.ankle, foot_turn @ self.foot_basis)
        if np.linalg.norm(pose.world(self.ankle)[:3, 3] - goal) > 1e-6:
            raise ValueError('Retargeted ankle differs from its support target')


@dataclass
class FootPath:
    centers: np.ndarray
    turns: np.ndarray
    local_pitch: np.ndarray
    anchor_ids: np.ndarray
    cycle_shift: int


def foot_path(leg, source, side, stride_m, scale, locked):
    shift = 0 if side == 'L' else INTERVALS // 2
    order = (np.arange(INTERVALS + 1) + shift) % INTERVALS
    raw = source.ankle[side][order].copy()
    phase = np.arange(INTERVALS + 1) / INTERVALS
    # Stride length scales the input's fore-aft excursion; cadence changes time.
    z_scale = stride_m / source.stride_m
    raw -= [raw[0, 0], *source.ankle_bind[side][1:]]
    raw *= [scale, scale, z_scale]
    raw += leg.origin + [0., 0., -shift / INTERVALS * stride_m]
    raw[:, 2] += phase * stride_m
    pitch = source.pitch[side][order].copy()
    # Borrow the source rollover, with a small level section where its foot is
    # already flat. Damp the roll of the barefoot model against the shoe rig.
    pitch = np.sign(pitch) * np.maximum(np.abs(pitch) - np.deg2rad(3), 0.) * .86
    transition = np.maximum(FLAT_START - INTERVALS*phase, INTERVALS*phase - FLAT_END)
    weight = np.clip(transition / 5., 0., 1.)
    pitch *= weight*weight*(3 - 2*weight)
    pitch = np.clip(pitch, np.deg2rad(-27), np.deg2rad(38))
    turns = Rotation.from_rotvec(np.column_stack((pitch, np.zeros((len(pitch), 2))))).as_matrix()
    surface = np.einsum('nc,kdc->knd', leg.surface, turns)
    bottom = surface[:, :, 1].argmin(axis=1)
    if not locked:
        return FootPath(raw, turns, pitch, leg.vertices[bottom], shift)

    centers = raw.copy()
    # Rolling a rigid sole on a plane: integrate motion about each interval's
    # lowest vertex. Across the flat section the change in angle is zero.
    centers[0, 0] = leg.origin[0]
    for k in range(1, STANCE_END + 1):
        mid = Rotation.from_rotvec([.5 * (pitch[k - 1] + pitch[k]), 0., 0.]).as_matrix()
        contact = (leg.surface @ mid[1]).argmin()
        delta = surface[k - 1, contact] - surface[k, contact]
        centers[k, [0, 2]] = centers[k - 1, [0, 2]] + delta[[0, 2]]
    ground = SOLE_OFFSET_M - surface[np.arange(len(bottom)), bottom, 1]
    centers[:STANCE_END + 1, 1] = ground[:STANCE_END + 1]
    end = centers[0] + [0., 0., stride_m]
    # Keep the measured swing trajectory, fitting only the endpoint difference
    # and linear velocities from the two neighboring support intervals.
    swing = INTERVALS - STANCE_END
    first_speed = centers[STANCE_END] - centers[STANCE_END - 1]
    last_speed = centers[1] - centers[0]
    for k in range(STANCE_END + 1, INTERVALS + 1):
        corrected = raw[k] + hermite_offset(
            (k - STANCE_END)/swing, centers[STANCE_END] - raw[STANCE_END], end - raw[-1],
            swing * (first_speed - (raw[STANCE_END + 1] - raw[STANCE_END])),
            swing * (last_speed - (raw[-1] - raw[-2])))
        centers[k] = corrected
    # The barefoot sole keeps the source's lift profile at a smaller height.
    # Keep an explicit floor rather than allowing a fitted swing to clip it.
    lift = centers[STANCE_END + 1:, 1] - ground[STANCE_END + 1:]
    centers[STANCE_END + 1:, 1] = ground[STANCE_END + 1:] + .76 * np.maximum(lift, 0.)
    return FootPath(centers, turns, pitch, leg.vertices[bottom], shift)


def cycle_tracks(rig, source, stride_m, hip_offset_m, locked=True):
    """Return named local rotations and translation on one relative-repeat stride."""
    origin = point(rig.world, rig.root)
    scale = origin[1] / source.bind_hip_height_m
    feet = {side: foot_path(leg, source, side, stride_m, scale, locked) for side, leg in rig.legs.items()}
    tracks = {}
    for k in range(INTERVALS + 1):
        u = k / INTERVALS
        key = k % INTERVALS
        pose = rig.pose()
        sway = source.pelvis[key] * [.75 * scale, .92 * scale, 0.]
        pose.move(rig.root, origin + sway + [0., hip_offset_m, stride_m * u])
        pose.orient(rig.root, Rotation.from_rotvec(.65*source.pelvis_delta[key].as_rotvec()).as_matrix()
                    @ basis(rig.world, rig.root))
        pose.orient(rig.chest, Rotation.from_rotvec(.31*source.chest_delta[key].as_rotvec()).as_matrix()
                    @ basis(rig.world, rig.chest))
        for side, foot in feet.items():
            shift = foot.cycle_shift
            phase = (k - shift) % INTERVALS
            cycles = (k - shift) // INTERVALS
            # Anchor each side at its own contact phase in a continuously
            # translated world. The right placement starts half a stride ahead.
            move = np.array([0., 0., (cycles + 2 * shift/INTERVALS) * stride_m])
            target = foot.centers[phase] + move
            try:
                rig.legs[side].bend(pose, target, source.knee_pole[side][key], foot.turns[phase])
            except ValueError as error:
                raise ValueError(f'{side} at gait key {k}: {error}') from error
        for node, transform in pose.changes.items():
            q = Rotation.from_matrix(transform[:3, :3]).as_quat()
            rotations = tracks.setdefault((node, 'rotation'), [])
            rotations.append(q if not rotations or np.dot(rotations[-1], q) >= 0 else -q)
        tracks.setdefault((rig.root, 'translation'), []).append(pose.changes[rig.root][:3, 3])
    return tracks, feet


def write_tracks(document, binary, times, tracks, name):
    """Bake a single sampled local-TRS clip in the normal GLB buffer."""
    if 'animations' in document:
        raise ValueError('Expected a frozen rig before animation export')
    input_id = add(document, binary, times, 'SCALAR')
    samplers, channels = [], []
    for (node, path), values in tracks.items():
        kind = 'VEC4' if path == 'rotation' else 'VEC3'
        if len(values) != len(times):
            raise ValueError('The track does not cover the authored clock')
        channels.append(dict(sampler=len(samplers), target=dict(node=node, path=path)))
        samplers.append(dict(input=input_id, output=add(document, binary, values, kind),
                             interpolation='LINEAR'))
    document['animations'] = [dict(name=name, samplers=samplers, channels=channels)]
    document['buffers'][0]['byteLength'] = len(binary)
