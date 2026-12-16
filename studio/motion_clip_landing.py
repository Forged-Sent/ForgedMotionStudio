"""Opt-in rolling-foot refinement on a checked, fully fitted MPFB control.

Keep the ankle rotation, toe animation, clock and endpoints. Follow material
points through the sole roll and transfer the *two* signed clearance crossings
at each support change. The independent export gates still own all verdicts.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M
from hand_capabilities_validate import Clip, body, posed_vertices
from hand_deformation_lab import unit
from locomotion import SIDES, basis, point, write_tracks
from motion_clip_flight import transitions
from motion_clip_geometry import patches
from motion_clip_rig import bind_body
from motion_clip_shoulder import check_parent, replace_skin
from motion_clip_support import align, root_shift
from motion_clips import open_pack
from squat_portable import require


CONTROLS = {'jumping-jack': '54c2f5f6d4d4239e54cbfb15f1a7eb25c777de48b92f98f623aca749ba973781'}
XZ = [0, 2]


def patch_offsets(points):
    """Fit horizontal ankle offsets at keys using key and midpoint contacts.

    B maps key offsets to changes in displacement since each vertex entered
    the band. Damped reweighting toward the eighth power penalizes sustained
    outliers. A ridge and second differences discourage unnecessary motion
    and sudden velocity changes. The dense 16-way gate is not the fit grid.
    """
    count = len(points)
    require(count % 2 == 1 and points.ndim == 3 and points.shape[2] == 3 and
            np.isfinite(points).all(), 'Invalid rolling support samples')
    active = abs(points[:, :, 1]) <= FLOOR_BAND_M
    require(active.any(axis=1).all(), 'Missing rolling support')
    clock = np.arange(count)
    entered = np.maximum.accumulate(np.where(active, 0, clock[:, None] + 1), axis=0)
    t, vertex = np.nonzero(active)
    start = entered[t, vertex]
    n = (count + 1) // 2
    interp = np.maximum(0., 1. - abs(clock[:, None] / 2 - np.arange(n)))
    design = interp[t] - interp[start]
    drift = (points[t, vertex] - points[start, vertex])[:, XZ] / SLIP_LIMIT_M
    curvature = np.diff(np.eye(n), n=2, axis=0)
    penalty = np.eye(n) + curvature.T @ curvature
    weights = np.ones(len(t))
    for _ in range(18):
        left = design.T * weights
        shift = np.linalg.solve(left @ design + penalty, -(left @ drift))
        residual = np.linalg.norm(drift + design @ shift, axis=1)
        if residual.max() < 1e-8:
            break
        power = residual ** 6
        weights = weights ** (6/7) * (1e-8 + power / power.mean()) ** (1/7)
    return (shift - shift[0]) * SLIP_LIMIT_M


def patch_positions(clip, skin, ids):
    subset = dict(skin, attributes={k: a[ids] for k, a in skin['attributes'].items()})
    return lambda t: posed_vertices(subset, clip.world(t))


def phase_offsets(rows, times, original, target):
    """Match heights at source crossings, without pinning either foot in air.

    Translate both bracketing goals equally. This preserves their vertical
    finite difference and avoids generating sub-millisecond animation keys.
    The final crossing is remeasured on the exported articulated skin.
    """
    offsets = {s: np.zeros((len(times), 3)) for s in SIDES}
    used, events = set(), []
    for a, b in zip(rows, rows[1:]):
        if a['flight'] == b['flight']:
            continue
        for side in SIDES:
            key = 'sole.' + side
            require(all((r['gaps_m'][key] > FLOOR_BAND_M) == r['flight'] for r in (a, b)),
                    'Expected bracketed bilateral keys')
            lo, hi = a['time_s'], b['time_s']
            for _ in range(18):
                t = (lo + hi) / 2
                if (original[side](t)[:, 1].min() > FLOOR_BAND_M) == a['flight']:
                    lo = t
                else:
                    hi = t
            t = (lo + hi) / 2
            right = int(np.searchsorted(times, t))
            require(1 < right < len(times) - 1 and not {(side, right-1), (side, right)} & used,
                    'Overlapping or endpoint landing adjustments')
            used.update(((side, right-1), (side, right)))
            change = float(FLOOR_BAND_M - target[side](t)[:, 1].min())
            offsets[side][right-1:right+1, 1] = change
            events.append(dict(patch=key, entering_flight=b['flight'], source_bracket_s=[lo, hi],
                               key_pair=[right-1, right], height_delta_m=change))
    require(len(events) == 8, 'Expected two takeoffs and landings per foot')
    return offsets, events


def leg_turns(hip, knee, ankle, goal):
    """Preserve the knee plane when an unequal height needs a small bend."""
    reach = goal - hip
    length = np.linalg.norm(reach)
    upper, lower = knee - hip, ankle - knee
    a, b = np.linalg.norm(upper), np.linalg.norm(lower)
    require(abs(a-b) < length < a+b, 'Unreachable rolling ankle')
    aim = unit(reach)
    pole = unit(upper - aim * (upper @ aim))
    along = (a*a - b*b + length*length) / (2 * length)
    bent = along * aim + np.sqrt(max(0., a*a - along*along)) * pole
    return align(upper, bent), align(lower, reach - bent)


def adjust_key(rig, tracks, index, world, delta):
    """Prefer the original common root solve, retaining both knee angles.

    Near parallel legs a tiny left/right height difference can require a
    large sideways pelvis jump. In that case retain pelvis X and solve the
    two knee triangles instead. Ankle orientation stays fixed in world space.
    """
    pose = rig.bind.pose()
    for (node, path), values in tracks.items():
        local = pose.changes.setdefault(node, rig.bind.locals[node].copy())
        if path == 'rotation':
            local[:3, :3] = Rotation.from_quat(values[index]).as_matrix()
        else:
            local[:3, 3] = values[index]
    centers, radii, goals = [], [], {}
    for s, leg in rig.bind.legs.items():
        ankle, hip = point(world, leg.ankle), point(world, leg.hip)
        goals[s] = ankle + delta[s]
        reach = ankle - hip
        centers.append((goals[s] - hip)[:2])
        radii.append(np.sqrt(reach @ reach - (goals[s][2] - hip[2])**2))
    shift = np.array([*root_shift(centers, radii), 0.])
    flex = np.linalg.norm(shift) > SLIP_LIMIT_M
    if flex:
        shift = np.array([0., np.mean([v[1] for v in delta.values()]), 0.])
    root = rig.bind.root
    root_goal = point(world, root) + shift
    pose.move(root, root_goal)
    tracks[root, 'translation'][index] = pose.changes[root][:3, 3]
    directions = {}
    for s, leg in rig.bind.legs.items():
        hip, knee, ankle = [point(world, n) for n in (leg.hip, leg.knee, leg.ankle)]
        goal = goals[s] - shift
        if flex:
            upper, lower = leg_turns(hip, knee, ankle, goal)
        else:
            upper = lower = align(ankle - hip, goal - hip)
        for node, turn in ((leg.hip, upper), (leg.knee, lower), (leg.ankle, np.eye(3))):
            pose.orient(node, turn @ basis(world, node))
            q = Rotation.from_matrix(pose.changes[node][:3, :3]).as_quat()
            keys = tracks[node, 'rotation']
            keys[index] = -q if keys[index] @ q < 0 else q
        require(np.linalg.norm(pose.world(leg.ankle)[:3, 3] - goals[s]) < 1e-5, 'Missed rolling goal')
        directions['thigh.' + s] = (upper @ unit(knee - hip)).tolist()
        directions['shin.' + s] = (lower @ unit(ankle - knee)).tolist()
    return shift, goals, directions, root_goal, flex


def refine(folder, document, binary, rig, profile, rows, solve, *, crossings_only=False):
    """Rebuild only the rolling motion after verifying the entire fitted parent."""
    check_parent(document, binary, folder, CONTROLS)
    clip, skin = Clip(document, binary), body(document, binary)
    times = np.asarray(clip.tracks[rig.bind.root]['translation'][0])
    tracks = {(node, path): np.array(data[1]) for node, channels in clip.tracks.items()
              for path, data in channels.items()}
    constraint = solve['constraint']
    extra = {row['time_s']: row for row in constraint['contact_keys']}
    grid = {r['time_s']: i for i, r in enumerate(rows[::2])}
    clock = sorted([*grid, *extra])
    require(np.array_equal(times, np.asarray(clock, dtype='<f4')), 'Unexpected fitted clock')
    g, b, _ = open_pack(profile.pack)
    source, src_skin = Clip(g, b, profile.clip), body(g, b)

    def readers(action, mesh, original):
        areas = patches(mesh, profile.contact, original)
        return {s: patch_positions(action, mesh, areas['sole.' + s]) for s in SIDES}

    target = readers(clip, skin, False)
    offsets, events = phase_offsets(rows, times, readers(source, src_skin, True), target)
    spans = constraint['stance_key_ranges']
    indices = [clock.index(t) for t in grid]
    for s, values in offsets.items():
        if crossings_only:
            require(not values[:, XZ].any() and np.max(abs(values)) <= SLIP_LIMIT_M and
                    not values[[0, -1]].any(), 'Expected bounded vertical corrections')
            continue
        for first, last in spans:
            points = np.stack([target[s](row['time_s']) for row in rows[2*first:2*last+1]])
            shifts = patch_offsets(points)
            if last == len(grid)-1:
                shifts -= shifts[-1].copy()
            values[np.ix_(indices[first:last+1], XZ)] = shifts
        for i, boundary, peak in transitions(spans, constraint['flight_apex_keys']):
            u = (i - peak) / (boundary - peak)
            values[indices[i], XZ] = values[indices[boundary], XZ] * u*u*(3-2*u)
        for t in extra:
            k = clock.index(t)
            values[k, XZ] = (values[k-1, XZ] + values[k+1, XZ]) / 2
        require(np.max(np.linalg.norm(values, axis=1)) <= SLIP_LIMIT_M and
                not values[[0, -1]].any(), 'Unbounded rolling correction or moved endpoint')
    flex_keys = []
    for i, time in enumerate(clock):
        delta = {s: offsets[s][i] for s in SIDES}
        if not any(v.any() for v in delta.values()):
            continue
        world = clip.world(times[i])
        shift, goals, directions, root, flex = adjust_key(rig, tracks, i, world, delta)
        if flex:
            flex_keys.append(i)
        if time in extra:
            extra[time]['root_target_m'] = root.tolist()
        else:
            k = grid[time]
            row = constraint['targets'][k]
            row['root_shift_m'] = (shift + row['root_shift_m']).tolist()
            row['dirs_y_up'].update(directions)
            for s in SIDES:
                constraint['ankle_targets_m'][s][k] = goals[s].tolist()
    solve['rolling_fit'] = dict(schema='fms-rolling-fit/1', control_sha256=CONTROLS[folder.name],
                                events=events, flex_keys=flex_keys, public_ready=False,
                                ankle_offsets_m={s: v.tolist() for s, v in offsets.items()})
    if crossings_only:
        solve['rolling_fit']['crossings_only'] = True
    fresh, buffer = bind_body()
    fresh['asset'] = document['asset']
    replace_skin(fresh, buffer, rig.skin, skin)
    write_tracks(fresh, buffer, times, tracks, folder.name)
    return fresh, buffer
