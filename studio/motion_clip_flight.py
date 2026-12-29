"""Bilateral landing and takeoff on the measured source clock.

The direct transport remains the preferred path in flight. During ground
phases, integrate around the moving low point of each bent MPFB foot.
One lateral/vertical root correction retains both original knee bends.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import posed_vertices
from hand_deformation_lab import unit
from locomotion import SIDES, basis, hermite_offset, point
from motion_clip_distal import bend_toes, extension
from motion_clip_support import MARGIN, align, root_shift


def check_bilateral(row):
    gaps = row['gaps_m']
    if (set(gaps) != {'sole.' + s for s in SIDES} or not np.isfinite(list(gaps.values())).all()
            or type(row['flight']) is not bool or row['flight'] != (min(gaps.values()) > FLOOR_BAND_M)
            or (not row['flight'] and max(gaps.values()) > FLOOR_BAND_M)
            or row['clearance_m'] != (min(gaps.values()) if row['flight'] else 0.)):
        raise ValueError('Unilateral or inconsistent landing needs another support policy')


def intervals(rows):
    """Resolve supported runs and each intervening clearance maximum."""
    if not rows or rows[0]['flight'] or rows[-1]['flight']:
        raise ValueError('Expected anchored flight boundaries')
    spans, peaks = [], []
    start = 0
    for i, row in enumerate(rows):
        check_bilateral(row)
        if i and row['flight'] != rows[i-1]['flight']:
            if row['flight']:
                spans.append((start, i-1))
            else:
                peaks.append(max(range(start, i), key=lambda j: rows[j]['clearance_m']))
            start = i
    if not peaks:
        raise ValueError('No measured flight')
    spans.append((start, len(rows)-1))
    return spans, peaks


def transitions(spans, peaks):
    """Ease the contact corrections out by the apex and back at landing."""
    for (_, takeoff), peak, (landing, _) in zip(spans[:-1], peaks, spans[1:], strict=True):
        for boundary, step in ((takeoff, 1), (landing, -1)):
            for i in range(boundary + step, peak, step):
                yield i, boundary, peak


def contact_keys(rig, tracks, rows, midpoints, areas):
    """Key a floor event falling between regular poses without retiming the clip.

    The midpoint of two sign-continuous quaternions is their normalized
    sum. Keep that rotation, adjusting only root height at the measured
    event. Both neighboring quarter samples remain independent holdouts.
    """
    root = rig.bind.root
    corrections = []
    for index, (a, mid, b) in enumerate(zip(rows[:-1], midpoints, rows[1:], strict=True)):
        check_bilateral(mid)
        t = mid['time_s']
        if abs(2*t - a['time_s'] - b['time_s']) > 1e-10:
            raise ValueError('Expected a measured support midpoint')
        if a['flight'] == b['flight']:
            if a['flight'] != mid['flight']:
                raise ValueError('Unresolved sub-key phase requires a denser bake')
            continue
        if mid['flight']:
            continue
        pose = rig.bind.pose()
        j = index + len(corrections)
        for (node, path), values in tracks.items():
            blend = values[j] + values[j+1]
            local = pose.changes.setdefault(node, rig.bind.locals[node].copy())
            if path == 'rotation':
                values.insert(j+1, unit(blend))
                local[:3, :3] = Rotation.from_quat(values[j+1]).as_matrix()
            else:
                values.insert(j+1, blend * .5)
                local[:3, 3] = values[j+1]
        world = {n: pose.world(n) for n in rig.skin['joints']}
        xyz = posed_vertices(rig.skin, world)
        gap = min(xyz[ids, 1].min() for ids in areas.values())
        change = max(MARGIN, min(mid['gaps_m'].values())) - gap
        goal = point(world, root) + [0., change, 0.]
        pose.move(root, goal)
        tracks[root, 'translation'][j+1] = pose.changes[root][:3, 3].copy()
        corrections.append(dict(time_s=t, pre_solve_gap_m=float(gap), vertical_shift_m=float(change),
                                root_target_m=goal.tolist()))
    return corrections


def turns(raw, spans, blends):
    """Fix yaw while loaded, retain the source heel lift and airborne rotation."""
    rotations = raw.copy()
    for start, end in spans:
        forward = raw[start:end+1, :, 2]
        yaw = np.arctan2(forward[:, 0].sum(), forward[:, 2].sum())
        heading = Rotation.from_rotvec([0., yaw, 0.]).as_matrix()
        for i in range(start, end+1):
            rise = np.arctan2(-raw[i, 1, 2], np.linalg.norm(raw[i, [0, 2], 2]))
            rotations[i] = heading @ Rotation.from_rotvec([rise, 0., 0.]).as_matrix()
    for i, j, peak in blends:
        t = (i - peak) / (j - peak)
        delta = Rotation.from_matrix(rotations[j] @ raw[j].T).as_rotvec()
        rotations[i] = Rotation.from_rotvec(delta * t*t*(3. - 2.*t)).as_matrix() @ raw[i]
    return rotations


def sole_path(rig, side, raw, rotations, angles, heights, spans, blends):
    """Calibrate against rigid foot/toe vertices, then audit the entire skin on export."""
    leg = rig.bind.legs[side]
    skin = dict(rig.skin, attributes={k: a[leg.vertices] for k, a in rig.skin['attributes'].items()})
    bones = [n for n, name in zip(skin['joints'], skin['names'], strict=True)
             if name.endswith('.' + side) and name.startswith(('toe', 'foot.'))]
    centers = raw.copy()
    previous = None
    planted = {k for a, b in spans for k in range(a, b+1)}
    rolling = np.zeros_like(raw)
    for i, turn in enumerate(rotations):
        pose = rig.bind.pose()
        pose.orient(leg.ankle, turn @ leg.foot_basis)
        bend_toes(rig, pose, {side: angles[i][side]})
        world = dict(rig.bind.world)
        world.update({node: pose.world(node) for node in bones})
        surface = posed_vertices(skin, world) - leg.origin
        centers[i, 1] = heights[i] - surface[:, 1].min()
        if i and (i in planted or i - 1 in planted):
            # Follow the same material point through each interval. Taking
            # separate minima at each end would teleport between witnesses.
            witness = (surface[:, 1] + previous[:, 1]).argmin()
            rolling[i] = previous[witness] - surface[witness]
            if i in planted and i - 1 in planted:
                centers[i, [0, 2]] = centers[i-1, [0, 2]] + rolling[i, [0, 2]]
        previous = surface
    for i, j, peak in blends:
        # Match the outgoing or incoming *material point* velocity. Merely
        # easing the position leaves a horizontal step at sub-key landings.
        k = j + 1 if peak > j else j
        slope = rolling[k] - (raw[k] - raw[k-1])
        offset = hermite_offset((i-j)/(peak-j), centers[j] - raw[j], 0., (peak-j)*slope, 0.)
        centers[i, [0, 2]] += offset[[0, 2]]
    return centers


class RollingSupport:
    def __init__(self, rig, worlds, rows, yaw, scale, limit):
        self.rig = rig
        self.spans, self.peaks = intervals(rows)
        blends = list(transitions(self.spans, self.peaks))
        self.angles = [extension(row['extremities'], limit) for row in rows]
        self.goals, self.rotations = {}, {}
        # Preserve positive source gaps close to transition, including the
        # barely supported samples. Never copy a negative source height.
        heights = [row['clearance_m'] * scale if row['flight'] else
                   max(MARGIN, min(row['gaps_m'].values())) for row in rows]
        for side, leg in rig.bind.legs.items():
            raw = np.array([point(world, leg.ankle) for world in worlds])
            source = np.array([yaw @ row['extremities'][side]['foot_from_bind'] for row in rows])
            rotations = turns(source, self.spans, blends)
            self.rotations[side] = rotations
            self.goals[side] = sole_path(rig, side, raw, rotations, self.angles, heights, self.spans, blends)

    def apply(self, pose, world, directions, index):
        # Each hip-to-ankle reach defines a circle in the frontal plane.
        # The closer intersection keeps both hip offsets and knee angles.
        centers, radii = [], []
        legs = self.rig.bind.legs
        for side, leg in legs.items():
            hip = point(world, leg.hip)
            reach = point(world, leg.ankle) - hip
            delta = self.goals[side][index] - hip
            radius2 = reach @ reach - delta[2] ** 2
            if not radius2 > 0.:
                raise ValueError('Sole exceeds leg reach')
            centers.append(delta[:2])
            radii.append(np.sqrt(radius2))
        shift = np.array([*root_shift(centers, radii), 0.])
        root = self.rig.bind.root
        pose.move(root, point(world, root) + shift)
        for side, leg in legs.items():
            hip = point(world, leg.hip)
            goal = self.goals[side][index]
            turn = align(point(world, leg.ankle) - hip, goal - hip - shift)
            for node, bone in ((leg.hip, 'thigh.' + side), (leg.knee, 'shin.' + side)):
                pose.orient(node, turn @ basis(world, node))
                directions[bone] = turn @ directions[bone]
            foot = self.rotations[side][index]
            pose.orient(leg.ankle, foot @ leg.foot_basis)
            name = 'foot.' + side
            directions[name] = foot @ self.rig.axes[name][1][:, 0]
            if np.linalg.norm(pose.world(leg.ankle)[:3, 3] - goal) >= 1e-5:
                raise ValueError('Missed rolling ankle ' + side)
        bend_toes(self.rig, pose, self.angles[index])
        return shift

    def record(self):
        return dict(stance_key_ranges=self.spans, flight_apex_keys=self.peaks,
                    toe_extensions_deg=self.angles, joint_anchors_m={},
                    ankle_targets_m={s: goals.tolist() for s, goals in self.goals.items()})
