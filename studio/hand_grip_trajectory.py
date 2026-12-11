"""A sampled articulation corridor around a sealed loaded grip pose."""

import numpy as np
from scipy.spatial.transform import Rotation

from hand_skin_support import COORDINATES, rotation_axes


# Right MPFB seated transverse-shaft trial. These are signed, joint-local
# offsets from that closed pose. Other seats and wider angles need their own fit.
SEATED_OFFSETS_DEG = (.22, .17, .10, -.15, -.22, -.18, .28, .34, .19,
                      -.24, .17, .12, .22, .24, .16)
SEATED_LIMIT = .35
ANGLE_TOLERANCE_RAD = 1e-6


class SeatedTrajectory:
    """Keep the frozen skin reference bound to a measured one-dimensional pose."""

    def __init__(self, clip, rig, fit):
        self.coordinates = {}
        for label, (name, axis) in zip(COORDINATES, rotation_axes(rig), strict=True):
            if name != rig.wrist:
                self.coordinates[label] = (name, np.asarray(axis, dtype=float))
        if rig.side != 'R' or len(self.coordinates) != len(SEATED_OFFSETS_DEG) or clip.tracks:
            raise ValueError('Expected the held right MPFB shaft seat')
        self.axes, self.reference = {}, {}
        for (name, axis), maximum in zip(self.coordinates.values(), SEATED_OFFSETS_DEG, strict=True):
            node = clip.by_name[name]
            quaternion = clip.local(node, 0.)[1]
            if not np.array_equal(quaternion, fit['rotations_xyzw'][name]):
                raise ValueError(f'{name} differs from the reference pose of the frozen skin')
            self.axes[node] = axis * np.deg2rad(maximum)
            self.reference[node] = Rotation.from_quat(quaternion)

    def rotations(self, signal):
        if not np.isfinite(signal) or not 0. <= signal <= SEATED_LIMIT:
            raise ValueError('Finger pose outside the seated articulation corridor')
        return {node: (self.reference[node] * Rotation.from_rotvec(vector * signal)).as_quat()
                for node, vector in self.axes.items()}

    def measure(self, clip, time):
        """Read the actual exported quaternion, including interpolated poses."""
        signals, offsets = [], {}
        for (label, (name, axis)), (node, vector) in zip(self.coordinates.items(), self.axes.items(), strict=True):
            if clip.by_name[name] != node:
                raise ValueError(f'Joint order differs from the closed grip reference at {name}')
            actual = Rotation.from_quat(clip.local(node, time)[1])
            offset = (self.reference[node].inv() * actual).as_rotvec()
            signal = float((offset @ vector) / (vector @ vector))
            if np.linalg.norm(offset - signal * vector) >= ANGLE_TOLERANCE_RAD:
                raise ValueError(f'{name} moved off its calibrated flexion axis')
            signals.append(signal)
            offsets[label] = float(np.rad2deg(offset @ axis))
        signal = float(np.mean(signals))
        if (not -.0001 <= signal <= SEATED_LIMIT + .0001 or
                np.max(np.abs(np.asarray(signals) - signal)) > .0001):
            raise ValueError('Exported digit rotations leave the qualified seated corridor')
        return signal, offsets
