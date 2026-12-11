"""Construct a rigid equipment target from a palm direction on a held forearm rail."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from hand_deformation_lab import unit
from hand_equipment_grip import proper
from hand_grip_adapter import solve_equipment_target
from hand_grip_rig import ANGLE_TOLERANCE_DEG, axial_angle
from hand_lab_export import add


@dataclass(frozen=True)
class PalmRoll:
    """The calibrated wrist and equipment seat share an axial roll around the forearm."""

    wrist_world: np.ndarray
    forearm_axis_world: np.ndarray
    palmar_axis_in_wrist: np.ndarray
    wrist_from_equipment: np.ndarray

    @classmethod
    def from_seed(cls, clip, grip):
        if clip.tracks:
            raise ValueError('Palm roll requires an explicit held arm seed')
        world = clip.world(0.)
        rig = grip.rig
        elbow, wrist = (proper(world[clip.by_name[name]]) for name in (rig.arm[1], rig.wrist))
        rail = unit(wrist[:3, 3] - elbow[:3, 3])
        palm_axis = unit(rig.frame['normal'])
        return cls(wrist, rail, palm_axis, proper(grip.wrist_from_equipment))

    def angle_for(self, palm_direction_world):
        """Return the signed roll in radians toward the target projected onto the rail plane."""
        direction = np.asarray(palm_direction_world, dtype=float)
        if direction.shape != (3,) or not np.isfinite(direction).all():
            raise ValueError('Expected a finite world-space palm direction')
        direction = unit(direction)
        if np.linalg.norm(np.cross(direction, self.forearm_axis_world)) <= 1e-6:
            raise ValueError('Palm target is parallel to the forearm rail')
        current = self.wrist_world[:3, :3] @ self.palmar_axis_in_wrist
        return axial_angle(current, direction, self.forearm_axis_world)

    def equipment_at(self, angle):
        """Keep the wrist position and the calibrated wrist-to-tool attachment fixed."""
        angle = np.asarray(angle, dtype=float)
        if angle.ndim != 0 or not np.isfinite(angle):
            raise ValueError('Expected a finite axial roll angle')
        wrist = self.wrist_world.copy()
        turn = Rotation.from_rotvec(self.forearm_axis_world * angle).as_matrix()
        wrist[:3, :3] = turn @ wrist[:3, :3]
        return proper(wrist @ self.wrist_from_equipment)


def bake_held_roll(seed, grip, tool, times, angles):
    """Export caller-supplied forearm roll keys using one exact held digit and skin state."""
    times = np.asarray(times, dtype='<f4')
    angles = np.asarray(angles, dtype=float)
    if (times.ndim != 1 or times.shape != angles.shape or len(times) < 2 or times[0] != 0. or
            not np.isfinite(times).all() or not np.isfinite(angles).all() or np.any(np.diff(times) <= 0.)):
        raise ValueError('Expected finite paired roll keys and increasing times starting at zero')
    if np.any(np.abs(angles) >= np.pi) or np.any(np.abs(np.diff(angles)) >= np.pi):
        raise ValueError('Roll keys must stay on one signed branch without a half-turn jump')
    grip.check_target(seed, tool)
    rail = PalmRoll.from_seed(seed, grip)
    keys = []
    for time, angle in zip(times, angles, strict=True):
        target = rail.equipment_at(angle)
        station = solve_equipment_target(seed, grip.rig, target, rail.wrist_from_equipment)
        if station.status != 'REACHABLE':
            raise ValueError(f'Roll target at {time:g} s: {station.reason}')
        if abs(station.measurements['roll_deg'] - np.rad2deg(angle)) >= ANGLE_TOLERANCE_DEG:
            raise ValueError(f'Roll target at {time:g} s leaves the calibrated forearm rail')
        keys.append(station)

    document, binary = grip.export(seed, tool, keys[0], seated=True)
    clock = add(document, binary, times, 'SCALAR')
    samplers, channels = [], []
    for joint in grip.rig.arm[:-1]:
        values = np.array([key.rotations[joint] for key in keys])
        for i in range(1, len(values)):
            if values[i - 1] @ values[i] < 0.:
                values[i] *= -1.
        channel = dict(node=seed.by_name[joint], path='rotation')
        channels.append(dict(sampler=len(samplers), target=channel))
        samplers.append(dict(input=clock, output=add(document, binary, values, 'VEC4'), interpolation='LINEAR'))
    document['animations'] = [dict(name='Held dumbbell forearm roll', samplers=samplers, channels=channels)]
    document['buffers'][0]['byteLength'] = len(binary)
    return document, binary
