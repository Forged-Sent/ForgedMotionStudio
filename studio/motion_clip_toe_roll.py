"""Experimental sole roll on the measured rising part of a loaded toe cue.

The source has one low ball hinge. Equal angular extension on the taller
MPFB toe chain moves the skin farther horizontally. Match the small-angle
lever at onset and return to the observed angle and slope at its peak.
The source phase, flight, released heel and repeat checks stay independent.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import Clip, body, posed_vertices
from locomotion import SIDES, basis, point, write_tracks
from motion_clip_distal import bend_toes
from motion_clip_landing import XZ, adjust_key
from motion_clip_rig import bind_body
from motion_clip_shapes import append_shapes
from motion_clip_shoulder import check_parent, replace_skin
from motion_clips import open_pack
from squat_portable import require


CONTROLS = {'jumping-jack': '58e5efdd739596a4da921b4ccc36263c7e24c490674146e269786678f99f0678'}


def lever(clip, skin, rest, vertex, side, source):
    """Magnitude of dZ/dθ at rest, for a radian about the foot-local X axis.

    Each local turn also moves all its descendants. A blended vertex sees
    each ancestor's contribution through the weight of that descendant.
    """
    attrs = skin['attributes']
    height = posed_vertices(skin, rest)[vertex, 1]
    ankle = clip.by_name['foot_' + side.lower() if source else 'foot.' + side]
    distance = 0.
    for slot, weight in zip(attrs['JOINTS_0'][vertex], attrs['WEIGHTS_0'][vertex], strict=True):
        if not weight:
            continue
        joint = skin['joints'][slot]
        while joint != ankle:
            name = clip.nodes[joint]['name']
            require(name == 'ball_' + side.lower() if source else
                    name.startswith('toe') and name.endswith('.' + side), 'Unexpected toe influence')
            links = 1 if source else 2 if name.startswith('toe1-') else 3
            distance += weight * (point(rest, joint)[1] - height) / links
            joint = clip.parent[joint]
    require(np.isfinite(distance) and distance > 0, 'Missing toe lever')
    return float(distance)


def rising_cue(values, ratio):
    """Only alter a supported rise from flat to an observed interior peak."""
    cue = np.asarray(values, dtype=float)
    require(cue.ndim == 1 and len(cue) >= 4 and np.isfinite(cue).all() and
            (cue >= 0).all() and cue[0] == 0 and 0 < ratio < 1, 'Invalid loaded toe cue')
    peak = int(cue.argmax())
    require(1 < peak < len(cue)-1 and np.all(np.diff(cue[:peak+1]) >= 0),
            'Expected monotone extension before release')
    start = int(np.flatnonzero(cue[:peak] == 0)[-1])
    require(start+1 < peak, 'No intervening toe samples')
    angles = cue.copy()
    u = cue[start+1:peak] / cue[peak]
    angles[start+1:peak] *= ratio + (1-ratio) * u*u*(3-2*u)
    return start, peak, angles


def rolling_offsets(before, after):
    """Preserve each key's height and balance motion of persistent points.

    Use the union of old and new in-band rows at each end. A row cannot
    escape the objective just by lifting. The midrange minimizes the
    largest absolute step on each horizontal axis separately. The check
    on export uses Euclidean distances over uninterrupted runs.
    """
    require(before.shape == after.shape and before.ndim == 3 and before.shape[2] == 3
            and len(before) > 1 and before.shape[1] > 0 and np.isfinite(before).all()
            and np.isfinite(after).all(), 'Invalid roll surfaces')
    delta = np.zeros((len(before), 3))
    goal = before[:, :, 1].min(axis=1)
    require((abs(goal) <= FLOOR_BAND_M).all(), 'Roll outside stance')
    delta[:, 1] = goal - after[:, :, 1].min(axis=1)
    active = ((abs(before[:, :, 1]) <= FLOOR_BAND_M) |
              (abs(after[:, :, 1] + delta[:, None, 1]) <= FLOOR_BAND_M))
    for i in range(1, len(before)):
        common = active[i-1] & active[i]
        require(common.any(), 'No persistent sole point')
        step = (after[i-1, common] - after[i, common])[:, XZ]
        delta[i, XZ] = delta[i-1, XZ] + (step.min(axis=0) + step.max(axis=0)) / 2
    return delta


def roll_side(rig, side, clip, worlds, tracks, rows, constraint, scale, original):
    leg = rig.bind.legs[side]
    ids = leg.vertices
    patch = dict(rig.skin, attributes={k: v[ids] for k, v in rig.skin['attributes'].items()})
    cues = [row[side] for row in constraint['toe_extensions_deg'][:len(worlds)]]
    key = int(np.argmax(cues))
    src = rows[key]['supports']['sole.' + side]['witness']
    goal = int(ids[posed_vertices(patch, worlds[key])[:, 1].argmin()])
    source_arm = lever(*original, src, side, True)
    target_arm = lever(clip, rig.skin, rig.bind.world, goal, side, False)
    ratio = scale * source_arm / target_arm
    start, peak, angles = rising_cue(cues, ratio)
    require(all(abs(rows[i]['extremities'][side]['toe_change_deg']-cues[i]) < 1e-5
                for i in range(start+1, peak+1)), 'Clamped or missing source toe cue')
    before, after = [], []
    for i in range(start, peak+1):
        world = worlds[i]
        before.append(posed_vertices(patch, world))
        if i in (start, peak):
            after.append(before[-1])
            continue
        pose = rig.bind.pose()
        pose.orient(leg.ankle, basis(world, leg.ankle))
        bend_toes(rig, pose, {side: angles[i]})
        revised = dict(world)
        for node, local in pose.changes.items():
            if node == leg.ankle:
                continue
            transform = pose.world(node)
            transform[:3, 3] += point(world, leg.ankle) - leg.origin
            revised[node] = transform
            values = tracks[node, 'rotation']
            q = Rotation.from_matrix(local[:3, :3]).as_quat()
            values[i] = -q if q @ values[i] < 0 else q
        after.append(posed_vertices(patch, revised))
        constraint['toe_extensions_deg'][i][side] = float(angles[i])
    offsets = rolling_offsets(np.stack(before), np.stack(after))
    info = dict(source_vertex=src, target_vertex=goal, source_lever_m=source_arm,
                target_lever_m=target_arm, ratio=ratio, start=start, peak=peak,
                max_change_deg=float(np.max(cues - angles)))
    return offsets, info


def refine(folder, document, binary, rig, profile, rows, solve, elbow):
    """Re-solve the advancing roll and fade its horizontal shift by the apex."""
    check_parent(document, binary, folder, CONTROLS)
    clip, skin = Clip(document, binary), body(document, binary)
    constraint = solve['constraint']
    first, last = constraint['stance_key_ranges'][0]
    apex = constraint['flight_apex_keys'][0]
    times = np.asarray(clip.tracks[rig.bind.root]['translation'][0])
    require(first == 0 and last < apex and solve['rolling_fit']['crossings_only']
            and np.array_equal(times[:apex+1], np.asarray([r['time_s'] for r in rows[::2][:apex+1]], '<f4')),
            'Unexpected first stance clock')
    tracks = {(node, path): np.array(data[1]) for node, channels in clip.tracks.items()
              for path, data in channels.items()}
    g, b, _ = open_pack(profile.pack)
    original = Clip(g, b, profile.clip), body(g, b), Clip(dict(g, animations=[]), b).world(0.)
    worlds = [clip.world(t) for t in times[:apex]]
    offsets, details = {}, {}
    for side in SIDES:
        shift, info = roll_side(rig, side, clip, worlds[:last+1], tracks, rows[::2], constraint,
                                solve['scale'], original)
        details[side] = info
        values = offsets[side] = np.zeros((apex+1, 3))
        values[info['start']:info['peak']+1] = shift
        values[info['peak']:last+1] = shift[-1]
        for i in range(last+1, apex):
            u = (apex-i) / (apex-last)
            values[i] = shift[-1] * u*u*(3-2*u)
        require(shift[-1, 1] == 0. and np.max(np.linalg.norm(values, axis=1)) < target_limit(info),
                'Excessive roll offset')
    flex_keys = []
    for i, world in enumerate(worlds):
        delta = {s: offsets[s][i] for s in SIDES}
        if not any(v.any() for v in delta.values()):
            continue
        shift, goals, directions, _, flex = adjust_key(rig, tracks, i, world, delta)
        if flex:
            flex_keys.append(i)
        row = constraint['targets'][i]
        row['root_shift_m'] = (shift + row['root_shift_m']).tolist()
        row['dirs_y_up'].update(directions)
        for side in SIDES:
            constraint['ankle_targets_m'][side][i] = goals[side].tolist()
    fresh, buffer = bind_body()
    fresh['asset'] = document['asset']
    replace_skin(fresh, buffer, rig.skin, skin)
    write_tracks(fresh, buffer, times, tracks, folder.name)
    corrective = append_shapes(fresh, buffer, skin, elbow, align=True)
    require(corrective == solve['elbow_fit']['corrective'], 'Changed elbow driver')
    solve['toe_roll'] = dict(schema='fms-toe-roll/1', control_sha256=CONTROLS[folder.name],
                             feet=details, release_apex=apex, flex_keys=flex_keys,
                             ankle_offsets_m={s: v.tolist() for s, v in offsets.items()},
                             public_ready=False, movement_approved=False)
    return fresh, buffer


def target_limit(info):
    # A larger displacement than the arc of the removed rotation at the
    # measured lever needs an independent explanation.
    return info['target_lever_m'] * np.radians(info['max_change_deg'])
