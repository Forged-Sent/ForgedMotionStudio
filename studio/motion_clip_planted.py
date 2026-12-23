"""Diagnostic repeat and trunk alignment on a verified four-contact solve."""

import numpy as np
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import Clip, body, posed_vertices
from hand_deformation_lab import unit
from locomotion import SIDES, basis, hermite_offset, point, write_tracks
from motion_clip_rig import SEGMENTS, bind_body
from motion_clip_shoulder import check_parent, replace_skin
from motion_clip_support import CHAINS, align, stationary_shift
from motion_clips import FPS, open_pack
from qa_glb import q_slerp
from squat_portable import require


CONTROLS = {'push-up': '9ce039999752796f7287b374ba59a725db63058bbb5940dad37ffe68bfeca32d'}
BOUNDARY_STEPS = 8  # per bake key, inside the two transition intervals only
# Calibrated on both wrists of the pinned four-contact control, at source
# keys only. This is a fraction of measured axial roll, not a wrist angle.
EXTENSION_SHARE = .07


def hip_residual(shoulder, hip, ankle):
    """Signed vertical distance of the actual hip midpoint from the side-view line."""
    span = shoulder[2] - ankle[2]
    require(0 < hip[2] - ankle[2] < span, 'Expected prone support')
    return float(hip[1] - ankle[1] - (hip[2] - ankle[2]) * (shoulder[1] - ankle[1]) / span)


def landmarks(world, chains):
    def midpoint(kind, index):
        return np.mean([point(world, chains[kind + '.' + s][index]) for s in SIDES], axis=0)
    return midpoint('palm', 0), midpoint('toe', 0), midpoint('toe', 2)


def trunk_turn(world, chains, goals, target):
    """Rotate one rigid torso. Re-solve reach after each pitch, without stretching limbs."""
    shoulder, hip, _ = landmarks(world, chains)
    ankle = (goals['toe.L'] + goals['toe.R']) / 2
    nodes = {n for chain in chains.values() for n in chain}
    def trial(angle):
        turn = Rotation.from_rotvec([-angle, 0., 0.]).as_matrix()
        moved = {n: turn @ np.asarray(world[n])[:3] for n in nodes}
        shift = stationary_shift(moved, chains, goals)
        error = hip_residual(turn @ shoulder + shift, turn @ hip + shift, ankle) - target
        return error, turn, shift

    angle = 0.
    for _ in range(6):
        error, turn, shift = trial(angle)
        if abs(error) < 1e-8:
            return angle, turn, shift
        slope = (trial(angle + .0001)[0] - error) / .0001
        require(slope < 0, 'Indeterminate planted pitch')
        angle -= error / slope
        require(abs(angle) < np.radians(12.), 'Unbounded planted pitch')
    raise ValueError('Planted pitch failed to converge')


def extension_weight(reach, forearm):
    """Fade the near-extension correction to zero, with zero slope at a right angle."""
    cosine = unit(reach - forearm) @ unit(forearm)
    return float(np.clip(cosine, 0., 1.) ** 2)


def arm_turns(reach, goal, forearm, *, stabilize=False):
    """Choose the nearest elbow on the fixed-reach circle to the old forearm.

    Split the remaining axial roll equally between the elbow and wrist.
    Both candidate rotations map the same lower-arm ray to its new aim.
    """
    turn = align(reach, goal)
    axis = goal / np.linalg.norm(goal)
    guide = forearm
    if stabilize:
        # Near extension, projecting the old forearm onto a slightly
        # different reach can rotate the pole much more than the limb.
        # Minimize the sum of squared changes to both unit directions.
        # With u' + f' = goal and lengths fixed, the variable part of
        # the objective maximizes f' dot (f/|f|² - u/|u|²). Fade out the
        # upper-arm term in flexion. Straight arms still have no pole.
        weight = extension_weight(reach, forearm)
        upper_ray = reach - forearm
        guide = forearm - weight * (forearm @ forearm) / (upper_ray @ upper_ray) * upper_ray
    rotated = turn @ guide
    old = guide - axis * (guide @ axis)
    new = rotated - axis * (rotated @ axis)
    require(min(np.linalg.norm(old), np.linalg.norm(new)) > 1e-5, 'Indeterminate elbow plane')
    angle = np.arctan2(axis @ np.cross(new, old), new @ old)
    require(abs(angle) < np.radians(5.), 'Unbounded elbow rotation')
    upper = Rotation.from_rotvec(axis * angle).as_matrix() @ turn
    lower = align(forearm, upper @ forearm)
    a, b = (Rotation.from_matrix(m).as_quat() for m in (upper, lower))
    return upper, Rotation.from_quat(q_slerp(a, b, .5)).as_matrix()


def planted_pose(rig, pose, chains, goals, rotations, target, *, source_path=False):
    nodes = {n for chain in chains.values() for n in chain}
    world = {n: pose.world(n) for n in nodes}
    angle, turn, shift = trunk_turn(world, chains, goals, target)
    root = rig.bind.root
    before = pose.world(root)
    pose.orient(root, turn @ before[:3, :3])
    pose.move(root, turn @ before[:3, 3] + shift)
    for key, (start, middle, end) in chains.items():
        origin = point(world, start)
        reach, goal = point(world, end) - origin, goals[key] - turn @ origin - shift
        if key.startswith('palm.'):
            forearm = point(world, end) - point(world, middle)
            upper, lower = arm_turns(reach, goal, forearm, stabilize=source_path)
        else:
            upper = lower = align(reach, goal)
        pose.orient(start, upper @ basis(world, start))
        pose.orient(middle, lower @ basis(world, middle))
        pose.orient(end, rotations[end])
        if source_path and key.startswith('palm.'):
            rig.share_twist(pose, key[-1], EXTENSION_SHARE * extension_weight(reach, forearm))
        require(np.linalg.norm(pose.world(end)[:3, 3] - goals[key]) < 1e-5, 'Missed planted goal')
    return angle


def transition(flexion, subdivisions, *, ease=False):
    """Return (left key, right key, blend) on the unmodified bake clock.

    There is no authored pose at zero. Accelerate from the terminal pose
    to the observed first descending speed, then continue at that speed.
    Ease the last, already decelerating interval to rest. The underlying
    phase curve has zero speed on both sides of the repetition boundary.
    """
    values = np.asarray(flexion)
    require(values.ndim == 1 and len(values) >= 6 and np.isfinite(values).all() and
            type(subdivisions) is int and subdivisions > 1 and values[0] == values[1] and
            values[-1] == values.min() < values[-2] < values[1] < values[2] < values.max() and
            values[-3] > values[-2], 'Missing held entry or terminal extension')
    speed = (values[2] - values[1]) / (values[1] - values[-1])
    braking = (values[-3] - values[-2]) / (values[-2] - values[-1])
    require(1 < speed <= 2 and braking >= 1, 'Incompatible planted boundary speeds')
    ramp = 2 * (1 - 1 / speed)
    if ease:
        # With the capped incoming slope of three the final cubic is
        # 1-(1-u)^3. Its acceleration, as well as speed, vanishes at rest.
        require(braking >= 3 and ramp * subdivisions > 2, 'Unresolved planted acceleration')
    last = (len(values)-1) * subdivisions
    plan = [(i, i, 0.) for i in range(last+1)]
    plan[0] = plan[last]
    for i in range(1, subdivisions):
        u = i / subdivisions
        fraction = speed * (u*u / (2*ramp) if u < ramp else u - ramp/2)
        if ease and u < ramp:
            # Integrate smoothstep velocity. Both ramps cover half the
            # rectangle, so every pose beyond the ramp remains unchanged.
            x = u / ramp
            fraction = speed * ramp * x**3 * (1 - x / 2)
        plan[i] = (last, subdivisions, float(fraction))
        # The monotone cubic with a flat terminal tangent allows at most
        # three times the secant slope at the other end.
        fraction = hermite_offset(u, 0., 1., min(braking, 3.), 0.)
        plan[last-subdivisions+i] = (last-subdivisions, last, float(fraction))
    return plan


def clock(angles, step, *, ease=False):
    """Emit extra solved poses near the seam, retaining every old key index."""
    scale = BOUNDARY_STEPS
    for i, (left, right, t) in enumerate(transition(angles, step * scale, ease=ease)):
        if left != right or i % scale == 0:
            yield i / (FPS * step * scale), (None if i % scale else i // scale), (
                left // scale, right // scale, t)


def source_hip(clip, time):
    """Match upper-leg origins across rigs. Root and pelvis are different landmarks."""
    world = clip.world(time)
    def center(name):
        return np.mean([point(world, clip.by_name[name + '_' + s.lower()]) for s in SIDES], axis=0)
    return hip_residual(center('upperarm'), center('thigh'), center('foot'))


def fixed_witnesses(skin, start):
    """Freeze in-band material IDs from the authenticated pre-transition solve."""
    from motion_clip_geometry import patches
    xyz = posed_vertices(skin, start)
    result = {}
    for name, ids in patches(skin, 'palm-toe-support', False).items():
        active = ids[abs(xyz[ids, 1]) <= FLOOR_BAND_M]
        require(xyz[ids, 1].min() >= -FLOOR_BAND_M and
                np.isin(skin['tri'], active).all(axis=1).any(), 'Missing original support face')
        result[name] = active.tolist()
    return result


def sample_pose(rig, tracks, left, right, fraction):
    pose = rig.bind.pose()
    for (node, path), values in tracks.items():
        local = pose.changes.setdefault(node, rig.bind.locals[node].copy())
        if path == 'rotation':
            q = q_slerp(values[left], values[right], fraction) if left != right else values[left]
            local[:3, :3] = Rotation.from_quat(q).as_matrix()
        else:
            require(path == 'translation' and node == rig.bind.root, 'Unexpected planted channel')
            local[:3, 3] = (1 - fraction) * np.asarray(values[left]) + fraction * np.asarray(values[right])
    return pose


def refine(folder, document, binary, rig, profile, rows, solve, *, ease=False, source_path=False):
    """Keep all source key times, the athlete skin and the four calibrated anchors."""
    require(not (ease and source_path), 'Cannot ease an unmodified source clock')
    check_parent(document, binary, folder, CONTROLS)
    clip, skin = Clip(document, binary), body(document, binary)
    constraint = solve['constraint']
    goals = {k: np.asarray(v) for k, v in constraint['joint_anchors_m'].items()}
    chains = {kind + '.' + s: tuple(rig.nodes[n + '.' + s] for n in names)
              for kind, names in CHAINS.items() for s in SIDES}
    times = clip.tracks[rig.bind.root]['translation'][0]
    tracks = {(n, path): data[1] for n, channels in clip.tracks.items() for path, data in channels.items()}
    step = round(1 / (FPS * times[1]))
    require(set(chains) == set(goals) and not constraint['contact_keys'] and
            len(rows) == 2*len(times)-1 and np.array_equal(times, np.asarray(
                [r['time_s'] for r in rows[::2]], dtype='<f4')), 'Wrong planted clock or anchors')
    angles = [sum(row['sides'][s]['elbow_flexion_deg'] for s in SIDES) / 2 for row in rows[::2*step]]
    if source_path:
        # Preserve both the pre-key hold and the terminal extension. Their
        # poses differ, so this diagnostic must be played once.
        plan = [(r['time_s'], i, (i, i, 0.)) for i, r in enumerate(rows[::2])]
    else:
        plan = list(clock(angles, step, ease=ease))
    require([i for _, i, _ in plan if i is not None] == list(range(len(times))),
            'Incomplete source intervals')
    depth = int(np.argmax(angles)) * step
    start = clip.world(times[0])
    rotations = {end: basis(start, end) for _, _, end in chains.values()}
    top = hip_residual(*landmarks(clip.world(times[-1]), chains))
    bottom = hip_residual(*landmarks(clip.world(times[depth]), chains))
    g, b, _ = open_pack(profile.pack)
    source = Clip(g, b, profile.clip)
    desired = source_hip(source, times[depth])
    require(0 <= top < desired < bottom, 'No excess hip rise at depth')
    gain = (desired - top) / (bottom - top)
    new = {key: [] for key in tracks}
    if source_path:
        require(profile.constraint == 'stationary-palm-toe' and
                abs(source.duration - times[-1]) < 1e-6 and
                all(t == i / (FPS * step) for i, (t, _, _) in enumerate(plan)),
                'Unexpected planted source or clock')
        for side in SIDES:
            split = rig.nodes['lowerarm02.' + side]
            require((split, 'rotation') not in tracks, 'Expected an unanimated forearm split')
            new[split, 'rotation'] = []
    pitches = []
    for time, index, blend in plan:
        pose = sample_pose(rig, tracks, *blend)
        endpoints = {n: pose.world(n) for chain in chains.values() for n in chain}
        prior = hip_residual(*landmarks(endpoints, chains))
        target_hip = source_hip(source, time) if source_path else top + gain * (prior - top)
        angle = planted_pose(rig, pose, chains, goals, rotations, target_hip, source_path=source_path)
        pitches.append(float(np.degrees(angle)))
        world = {n: pose.world(n) for n in rig.skin['joints']}
        position = point(world, rig.bind.root)
        if index is None:
            constraint['contact_keys'].append(dict(time_s=time, root_target_m=position.tolist()))
        else:
            target = constraint['targets'][index]
            target['dirs_y_up'] = {k: rig.direction(world, k).tolist() for k in SEGMENTS}
            delta = position - point(clip.world(times[index]), rig.bind.root)
            target['root_shift_m'] = (delta + target['root_shift_m']).tolist()
        for (node, path), keys in new.items():
            transform = pose.changes[node]
            if path == 'rotation':
                q = Rotation.from_matrix(transform[:3, :3]).as_quat()
                keys.append(-q if keys and np.dot(q, keys[-1]) < 0 else q)
            else:
                keys.append(transform[:3, 3].copy())
    solve['planted_fit'] = dict(schema='fms-planted-fit/1', control_sha256=CONTROLS[folder.name],
        source_depth_s=rows[2*depth]['time_s'], source_hip_m=desired, control_top_m=top,
        control_depth_m=bottom, pitch_deg=pitches, public_ready=False,
        transitions=[dict(time_s=time, left=a, right=b, fraction=t)
                     for time, i, (a, b, t) in plan if i != a or i != b])
    if ease:
        solve['planted_fit']['entry_velocity'] = 'integrated-smoothstep'
    if source_path:
        solve['channels'] = len(new)
        solve['planted_fit'].update(source_path=True, playback='single-play',
                                    hip_target='source-hip-midpoint', extension_share=EXTENSION_SHARE,
                                    support_vertices=fixed_witnesses(skin, start),
                                    movement_approved=False)
    fresh, buffer = bind_body()
    fresh['asset'] = document['asset']
    replace_skin(fresh, buffer, rig.skin, skin)
    write_tracks(fresh, buffer, [t for t, _, _ in plan], new, folder.name)
    return fresh, buffer
