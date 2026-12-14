"""Decode each MPFB export and compare it with its measured source supports."""

import numpy as np

from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M, expected_pose, floor_measurement
from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import unit
from heatsy_gltf import load
from locomotion import SIDES, point
from motion_clips import CONTACTS, FPS, write
from motion_clip_rig import SEGMENTS, yup
from motion_clip_support import region


def patches(skin, policy, source):
    """Independent vertex sets, never one minimum shared by left and right."""
    attributes = skin['attributes']
    weights = attributes['WEIGHTS_0']
    joints = attributes['JOINTS_0'].astype(int)
    result = {}
    for key in CONTACTS[policy]:
        kind, side = key.split('.')
        if source:
            suffix = '_' + side.lower()
            prefix = {'sole': ('foot_', 'ball_'), 'palm': ('hand_',), 'toe': ('ball_',)}[kind]
        else:
            suffix = '.' + side
            prefix = {'sole': ('foot.', 'toe'), 'palm': ('wrist.', 'metacarpal'), 'toe': ('toe',)}[kind]
        members = np.array([n.startswith(prefix) and n.endswith(suffix) for n in skin['names']])
        ids = np.flatnonzero((weights * members[joints]).sum(axis=1) > .5)
        if not len(ids):
            raise ValueError('Missing skin patch ' + key)
        result[key] = ids
    return result


def anatomy(world, clip, source):
    def joint(name):
        return point(world, clip.by_name[name])
    positions = {}
    for side in SIDES:
        names = (('upperarm', 'lowerarm', 'hand', 'foot') if source else
                 ('upperarm01', 'lowerarm01', 'wrist', 'foot'))
        suffix = '_' + side.lower() if source else '.' + side
        shoulder, elbow, wrist, ankle = [joint(n + suffix) for n in names]
        cosine = unit(elbow - shoulder) @ unit(wrist - elbow)
        positions[side] = dict(wrist=wrist.tolist(), ankle=ankle.tolist(),
                               shoulder=shoulder.tolist(), elbow=elbow.tolist(),
                               wrist_above_head_m=float(wrist[1] - joint('head')[1]),
                               elbow_flexion_deg=float(np.degrees(np.arccos(np.clip(cosine, -1., 1.)))))
    return dict(sides=positions, ankle_span_m=positions['L']['ankle'][0] - positions['R']['ankle'][0],
                pelvis=joint('pelvis' if source else 'root').tolist(), head=joint('head').tolist())


class ContactTrace:
    """Keep the conservative stance gate and a separate rolling-patch witness.

    A sole may roll from heel to toe. Track each vertex from its own entry
    into the floor band until it leaves, without resetting other anchors.
    A penetrated surface cannot establish a valid support interval.
    """
    def __init__(self, areas):
        self.areas = areas
        self.prior, self.anchors, self.in_band = {}, {}, {}

    def measure(self, xyz, flight, height):
        measured = {}
        for key, ids in self.areas.items():
            check = floor_measurement(xyz, ids, None, 0, self.prior.get(key), not flight and key in self.prior)
            gap, step = check['lowest_m'], check['contact_step_m']
            drift = patch_drift = patch_witness = None
            count = 0
            if flight:
                self.prior.pop(key, None)
                self.anchors.pop(key, None)
            else:
                local = self.prior[key] = xyz[ids]
                anchor = self.anchors.setdefault(key, local)
                witnesses = [anchor[:, 1].argmin(), local[:, 1].argmin()]
                drift = float(np.linalg.norm((local[witnesses] - anchor[witnesses])[:, [0, 2]], axis=1).max())
                if abs(gap) <= FLOOR_BAND_M:
                    active = local[:, 1] <= FLOOR_BAND_M
                    count = int(active.sum())
                    starts = self.in_band.setdefault(key, local.copy())
                    entering = active & np.isnan(starts[:, 0])
                    starts[entering] = local[entering]
                    starts[~active] = np.nan
                    offsets = (local[active] - starts[active])[:, [0, 2]]
                    distances = np.linalg.norm(offsets, axis=1)
                    patch_drift = float(distances.max())
                    patch_witness = int(ids[active][distances.argmax()])
            if not count:
                self.in_band.pop(key, None)
            measured[key] = dict(lowest_m=gap, contact_step_m=step, witness=check['witness'],
                                 expected_floor=not flight, expected_height_m=height, drift_m=drift,
                                 in_band_vertices=count, continuous_drift_m=patch_drift,
                                 continuous_witness=patch_witness,
                                 passed=support_passes(gap, height, not flight, drift, step, patch_drift))
        return measured


def source_samples(g, b, profile, times):
    clip = Clip(g, b, profile.clip)
    skin = body(g, b)
    areas = patches(skin, profile.contact, True)
    trace = ContactTrace(areas)
    bind = Clip(dict(g, animations=[]), b).world(0.)
    height = point(bind, clip.by_name['pelvis'])[1]
    rows = []
    if (len(times) < 2 or times[0] != 0 or abs(times[-1] - clip.duration) >= 1e-6 or
            not np.isfinite(times).all() or np.any(np.diff(times) <= 0)):
        raise ValueError('Incomplete or unordered source samples')
    for time in times:
        world = clip.world(time)
        surface = posed_vertices(skin, world)
        gaps = {k: float(surface[ids, 1].min()) for k, ids in areas.items()}
        # A flight sample requires clearance of BOTH soles. Do not floor-lock
        # a jump or derive hand and toe support from the body's lowest point.
        flight = profile.contact == 'stance-flight' and min(gaps.values()) > FLOOR_BAND_M
        if not rows:
            first = surface
        rows.append(dict(time_s=float(time), gaps_m=gaps, body_min_m=float(surface[:, 1].min()),
                         supports=trace.measure(surface, flight, min(gaps.values()) if flight else 0.),
                         displacement_from_start_m=float(np.linalg.norm(surface - first, axis=1).max()),
                         flight=flight, clearance_m=min(gaps.values()) if flight else 0.,
                         **anatomy(world, clip, True)))
    return float(height), rows


def phases(rows):
    changes = []
    for row in rows:
        if not changes or changes[-1]['flight'] != row['flight']:
            changes.append(dict(start_s=row['time_s'], flight=row['flight']))
    return changes


def motion_range(rows):
    def limits(values):
        return [min(values), max(values)]
    return dict(ankle_span_m=limits([r['ankle_span_m'] for r in rows]),
                pelvis_height_m=limits([r['pelvis'][1] for r in rows]),
                head_height_m=limits([r['head'][1] for r in rows]),
                lowest_body_m=min(r['body_min_m'] for r in rows),
                arms={s: {field: limits([row['sides'][s][field] for row in rows])
                          for field in ('elbow_flexion_deg', 'wrist_above_head_m')} for s in SIDES})


def source_evidence(rows, profile):
    """Qualitative ordering and mechanical checks have independent verdicts."""
    first, last = rows[0], rows[-1]
    events = phases(rows)
    windows = []
    for row in rows:
        gaps = row['gaps_m']
        if set(gaps) != set(CONTACTS[profile.contact]) or not np.isfinite(list(gaps.values())).all():
            raise ValueError('Missing or invalid source contact')
        state = ('penetration' if row['body_min_m'] < -FLOOR_BAND_M else
                 'flight' if row['flight'] else
                 'supported' if max(gaps.values()) <= FLOOR_BAND_M else 'missing-support')
        if not windows or state != windows[-1]['state']:
            windows.append(dict(state=state, start_s=row['time_s'], samples=0))
        windows[-1].update(last_sample_s=row['time_s'], samples=windows[-1]['samples'] + 1)

    if profile.contact == 'stance-flight':
        narrow = min(rows, key=lambda r: r['ankle_span_m'])
        wide = max(rows, key=lambda r: r['ankle_span_m'])
        def lowered(r):
            return all(s['wrist'][1] < s['shoulder'][1] for s in r['sides'].values())
        checks = dict(both_wide_overhead=all(s['wrist_above_head_m'] > 0 for s in wide['sides'].values()),
                      both_narrow_lowered=lowered(narrow),
                      spread_increases=wide['ankle_span_m'] > narrow['ankle_span_m'] > 0,
                      two_flights=[e['flight'] for e in events] == [False, True, False, True, False])
        detail = dict(widest_s=wide['time_s'], narrowest_s=narrow['time_s'],
                      arms_down_at_start=lowered(first), arms_down_at_end=lowered(last),
                      narrow_between_flights=bool(checks['two_flights'] and
                                                  events[2]['start_s'] <= narrow['time_s'] < events[3]['start_s']))
    elif profile.contact == 'palm-toe-support':
        bottom = min(rows, key=lambda r: r['head'][1])
        checks = dict(head_descends_and_returns=bottom['head'][1] < min(first['head'][1], last['head'][1]),
                      pelvis_descends_and_returns=bottom['pelvis'][1] < min(first['pelvis'][1], last['pelvis'][1]),
                      prone=all(r['head'][2] > r['pelvis'][2] > s['ankle'][2]
                                for r in rows for s in r['sides'].values()))
        for side in SIDES:
            checks['flex_and_extend_' + side] = bottom['sides'][side]['elbow_flexion_deg'] > max(
                r['sides'][side]['elbow_flexion_deg'] for r in (first, last))
        detail = dict(lowest_head_s=bottom['time_s'])
    else:
        raise ValueError('Unknown support policy')
    summary = support_summary(rows, CONTACTS[profile.contact])
    low = min(r['body_min_m'] for r in rows)
    ordered = all(checks.values()) and detail.get('narrow_between_flights', True)
    return dict(checks=checks, pattern_observed=ordered, **detail,
                phases=events, contact_windows=windows, supports=summary, motion_range=motion_range(rows),
                penetration_samples=sum(r['body_min_m'] < -FLOOR_BAND_M for r in rows),
                floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
                contact_pass=low >= -FLOOR_BAND_M and all(s['failed_samples'] == 0 for s in summary.values()),
                root_delta_m=(np.asarray(last['pelvis']) - first['pelvis']).tolist(),
                loop_surface_m=last['displacement_from_start_m'], loop_pass=last['displacement_from_start_m'] < 1e-5,
                technique_match='unverified', movement_approved=False, public_ready=False)


def parity_indices(last, fps):
    return {0, fps // FPS // 2, last, *(round(last * k / 8) for k in range(1, 8))}


def source_plan(folder, g, b, profile, times, fps):
    """Independently compare the original selected action in Three.js."""
    clip = Clip(g, b, profile.clip)
    skin = body(g, b)
    samples = []
    last = len(times) - 1
    for i in sorted(parity_indices(last, fps)):
        for phase, offset in [('sample', 0.), ('quarter', .25 / fps)]:
            if i == last and offset:
                continue
            t = float(times[i] + offset)
            world = clip.world(t)
            samples.append(expected_pose(folder, 'source-' + phase, i, t, posed_vertices(skin, world),
                                         clip, world, [], None))
    write(folder / 'source-plan.json', dict(variation=folder.name, sha256=profile.pack.sha256, clip=profile.clip,
                                            duration_s=clip.duration, fps=FPS, samples=samples))


def distal_regions(skin):
    """Keep aggregate contact independent from the individual distal witnesses."""
    return {kind + str(digit) + '.' + side: np.flatnonzero(region(
                skin, side, f'{kind}{digit}-{2 if kind == "toe" and digit == 1 else 3}.'))
            for side in SIDES for kind in ('finger', 'toe') for digit in range(1, 6)}


def support_passes(gap, expected, contact, drift, slip, continuous=None):
    return bool(abs(gap - expected) <= FLOOR_BAND_M and (contact or gap > FLOOR_BAND_M)
                and all(v is None or v <= SLIP_LIMIT_M for v in (drift, slip, continuous)))


def support_summary(rows, areas):
    return {key: dict(max_gap_m=max((abs(row['supports'][key]['lowest_m']) for row in rows
                                    if row['supports'][key]['expected_floor']), default=None),
                      max_step_m=max(row['supports'][key]['contact_step_m'] or 0. for row in rows),
                      max_drift_m=max(row['supports'][key]['drift_m'] or 0. for row in rows),
                      in_band_samples=sum(bool(row['supports'][key].get('in_band_vertices')) for row in rows),
                      max_continuous_drift_m=max((row['supports'][key]['continuous_drift_m'] for row in rows
                                                  if row['supports'][key].get('in_band_vertices')), default=None),
                      failed_samples=sum(not row['supports'][key]['passed'] for row in rows)) for key in areas}


def inspect(folder, profile, rig, data, solve, source, times):
    glb = folder / 'diagnostic.glb'
    g, b = load(glb)
    clip = Clip(g, b)
    skin = body(g, b)
    preserved = preservation(skin, rig.skin)
    areas = patches(skin, profile.contact, False)
    prepared = prepare_deformation(rig.bind.points, skin['tri'], np.ones(len(rig.bind.points), bool))
    hands = {s: masks(skin, s) for s in SIDES}
    wrists = {s: prepare_deformation(rig.bind.points, skin['tri'], h['wrist_boundary'])
              for s, h in hands.items()}
    # The audit grid contains every baked key and midpoint. Preserve the
    # original 24 Hz pilot witnesses and probe between the denser keys too.
    last = len(times) - 1
    witnesses = parity_indices(last, data['fps'])
    rows, samples, trace = [], [], ContactTrace(areas)
    root_errors, direction_errors, source_errors = [], {}, {}
    constraint = solve['constraint']
    anchors = constraint['joint_anchors_m'] if constraint else {}
    anchor_errors = dict.fromkeys(anchors, 0.)
    elbow_errors = dict.fromkeys(SIDES, 0.)
    digits = distal_regions(skin)
    feet = {s: prepare_deformation(rig.bind.points, skin['tri'], region(skin, s, ('foot.', 'toe'))) for s in SIDES}
    palms = {s: prepare_deformation(rig.bind.points, skin['tri'], hands[s]['hand']) for s in SIDES}
    for i, (time, src) in enumerate(zip(times, source, strict=True)):
        world = clip.world(time)
        xyz = posed_vertices(skin, world)
        if not i:
            first = xyz
        if i in witnesses:
            samples.append(expected_pose(folder, 'sample', i, float(time), xyz, clip, world, [], None))
        if i % 2 == 0:
            key = i // 2
            sample = data['frames'][key]
            target = constraint['targets'][key] if constraint else None
            for bone in SEGMENTS:
                axis = rig.direction(world, bone)
                original = unit(yup(sample['dirs'][bone]))
                source_errors[bone] = max(source_errors.get(bone, 0.), float(np.linalg.norm(axis - original)))
                error = np.linalg.norm(axis - (target['dirs_y_up'][bone] if target else original))
                direction_errors[bone] = max(direction_errors.get(bone, 0.), float(error))
            root = solve['root_origin_m'] + solve['scale'] * yup(sample['root'])
            root[1] += solve['vertical_corrections_m'][key]
            if target:
                root += target['root_shift_m']
            root_errors.append(float(np.linalg.norm(point(world, rig.bind.root) - root)))
        measured = trace.measure(xyz, src['flight'], src['clearance_m'] * solve['scale'])
        positions = anatomy(world, clip, False)
        for side in SIDES:
            delta = positions['sides'][side]['elbow_flexion_deg'] - src['sides'][side]['elbow_flexion_deg']
            elbow_errors[side] = max(elbow_errors[side], abs(delta))
        for key, goal in anchors.items():
            kind, side = key.split('.')
            joint = positions['sides'][side]['ankle' if kind == 'toe' else 'wrist']
            anchor_errors[key] = max(anchor_errors[key], float(np.linalg.norm(np.subtract(joint, goal))))
        rows.append(dict(time_s=float(time), body_min_m=float(xyz[:, 1].min()), supports=measured,
                         distal_min_m={name: float(xyz[ids, 1].min()) for name, ids in digits.items()},
                         foot_strain={s: measure_deformation(xyz, feet[s]) for s in SIDES},
                         wrists={s: dict(strain=measure_deformation(xyz, wrists[s]),
                                         hand_strain=measure_deformation(xyz, palms[s]),
                                         thumb_min_m=float(xyz[hands[s]['thumb'], 1].min()),
                                         index_min_m=float(xyz[hands[s]['index'], 1].min())) for s in SIDES},
                         strain=measure_deformation(xyz, prepared), **positions))
    peak_direction = max(direction_errors.values())
    for index in sorted(witnesses - {last}):
        # A non-midpoint catches differences between slerp and normalized
        # linear interpolation that a midpoint cannot expose.
        time = float(times[index] + .25 / data['fps'])
        world = clip.world(time)
        xyz_extra = posed_vertices(skin, world)
        samples.append(expected_pose(folder, 'quarter', index, time, xyz_extra, clip, world, [], None))
    samples.sort(key=lambda row: row['time'])
    if peak_direction >= 1e-5 or max(root_errors) >= 1e-5:
        raise ValueError('Export changed a target direction or the solved root')
    seam = float(np.linalg.norm(xyz - first, axis=1).max())
    low = min(row['body_min_m'] for row in rows)
    supports = support_summary(rows, areas)
    support_pass = low >= -FLOOR_BAND_M and all(s['failed_samples'] == 0 for s in supports.values())
    report = dict(schema='fms-clip-geometry/2', variation=folder.name, glb_sha256=sha(glb),
                  motion_sha256=sha(folder / 'motion.json'), source_sha256=sha(folder / 'source.json'),
                  preservation=preserved, direction_error=source_errors, root_error_m=max(root_errors),
                  source_direction_pass=max(source_errors.values()) < 1e-5,
                  distal_in_band={name: sum(abs(r['distal_min_m'][name]) <= FLOOR_BAND_M for r in rows)
                                  for name in digits},
                  solved_direction_error=direction_errors, anchor_error_m=anchor_errors,
                  elbow_difference_deg=elbow_errors, constraint=profile.constraint,
                  source_phases=phases(source), source_range=motion_range(source), target_range=motion_range(rows),
                  floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
                  supports=supports, contact_pass=support_pass, minimum_body_y_m=low,
                  strain_pass=all(row['strain']['passed'] for row in rows),
                  loop_surface_m=seam, loop_pass=seam < 1e-5, samples=rows, public_ready=False)
    write(folder / 'geometry.json', report)
    write(folder / 'parity-samples.json', dict(glb=glb.name, sha256=sha(glb), variation=folder.name,
                                               duration_s=clip.duration, fps=FPS, samples=samples))
    return report
