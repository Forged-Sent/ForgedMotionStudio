"""Decode each MPFB export and compare it with its measured source supports."""

import numpy as np

from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M, expected_pose, floor_measurement
from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_deformation_lab import unit
from heatsy_gltf import load
from locomotion import SIDES, point
from motion_clips import CONTACTS, FPS, encoded, open_pack, write
from motion_clip_contacts import FloorAudit, floor_summary, phase_audit
from motion_clip_distal import canonical_yaw, digit_errors, foot_heights, foot_regions, source_extremities
from motion_clip_rig import SEGMENTS, yup
from motion_clip_shoulder import checked_shoulder, shoulder_skin
from motion_clip_surface import checked_surface, surface_skin
from motion_clip_support import region
from motion_clip_wrist_fit import checked_fit, fitted_skin


SLIP_SUBSTEPS = 16  # per baked interval, including the regular full-skin probes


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
        hip, knee = [joint(n + suffix) for n in (('thigh', 'calf') if source else ('upperleg01', 'lowerleg01'))]
        knee_cosine = unit(knee - hip) @ unit(ankle - knee)
        cosine = unit(elbow - shoulder) @ unit(wrist - elbow)
        positions[side] = dict(wrist=wrist.tolist(), ankle=ankle.tolist(),
                               shoulder=shoulder.tolist(), elbow=elbow.tolist(),
                               knee_flexion_deg=float(np.degrees(np.arccos(np.clip(knee_cosine, -1., 1.)))),
                               wrist_above_head_m=float(wrist[1] - joint('head')[1]),
                               elbow_flexion_deg=float(np.degrees(np.arccos(np.clip(cosine, -1., 1.)))))
    return dict(sides=positions, ankle_span_m=positions['L']['ankle'][0] - positions['R']['ankle'][0],
                pelvis=joint('pelvis' if source else 'root').tolist(), head=joint('head').tolist())


class PatchTrace:
    """Track each material point from its own entry until it leaves the band."""
    def __init__(self, ids):
        self.ids = ids
        self.entered = np.full(len(ids), -1, dtype=int)
        self.origins = np.empty((len(ids), 3))

    def measure(self, local, tick):
        active = abs(local[:, 1]) <= FLOOR_BAND_M
        entering = active & (self.entered < 0)
        self.entered[~active] = -1
        self.entered[entering] = tick
        self.origins[entering] = local[entering]
        indices = np.flatnonzero(active)
        if not len(indices):
            return 0, None, None, None
        offsets = (local[indices] - self.origins[indices])[:, [0, 2]]
        distances = np.linalg.norm(offsets, axis=1)
        peak = distances.argmax()
        i = indices[peak]
        return len(indices), float(distances[peak]), int(self.ids[i]), int(self.entered[i])


def patch_slip(areas, samples, rate):
    """Follow the measured contact, independent of scheduled stance changes.

    A vertex can enter between two full-body samples and slip much later.
    Feed every subsequent pose to the same trace, including ordinary keys.
    """
    traces = {key: PatchTrace(ids) for key, ids in areas.items()}
    results = {key: dict(in_band_samples=0, failed_samples=0, peak_m=None, vertex=None,
                         entered_at=None, peaked_at=None) for key in areas}
    count = 0
    for tick, xyz in enumerate(samples):
        count += 1
        offset = 0
        for key, trace in traces.items():
            end = offset + len(trace.ids)
            active, distance, vertex, entry = trace.measure(xyz[offset:end], tick)
            offset = end
            if active:
                current = results[key]
                current['in_band_samples'] += 1
                current['failed_samples'] += int(distance > SLIP_LIMIT_M)
                if current['peak_m'] is None or distance > current['peak_m']:
                    current.update(peak_m=distance, vertex=vertex, entered_at=entry, peaked_at=tick)
    for current in results.values():
        current['passed'] = current['in_band_samples'] > 0 and current['failed_samples'] == 0
    return dict(rate_hz=rate, samples=count, patches=results)


def sampled_support(clip, skin, areas, rate, policy, source=None, scale=1., *, fixed=None):
    """Audit signed patch minima on exactly the same poses as material slip."""
    if fixed is not None and (policy != 'palm-toe-support' or set(fixed) != set(CONTACTS[policy])
                              or set(areas) != set(fixed)):
        raise ValueError('Expected four stationary material patches')
    ids = np.concatenate(list(areas.values()))
    if any(p.get('targets') for mesh in clip.gltf['meshes'] for p in mesh['primitives']):
        from motion_clip_shapes import Playback
        Playback(clip, skin).require_fixed(ids)
    subset = dict(skin, attributes={k: a[ids] for k, a in skin['attributes'].items()})
    count = round(clip.duration * rate) + 1
    gaps = {name: [] for name in areas}

    def samples():
        for i in range(count):
            xyz = posed_vertices(subset, clip.world(i / rate))
            offset = 0
            for name, indices in areas.items():
                end = offset + len(indices)
                heights = xyz[offset:end, 1]
                gaps[name].append(float(heights.min()))
                if fixed is not None and not np.array_equal(
                        indices[abs(heights) <= FLOOR_BAND_M], fixed[name]):
                    raise ValueError(f'Changed original support vertices on {name} at tick {i}')
                offset = end
            yield xyz

    trace = patch_slip(areas, samples(), rate)
    audit = phase_audit(policy, gaps, count, source, scale)
    return dict(**trace, gaps_m=gaps, phases=audit,
                passed=audit['passed'] and all(p['passed'] for p in trace['patches'].values()))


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
                    if key not in self.in_band:
                        self.in_band[key] = PatchTrace(ids)
                    count, patch_drift, patch_witness, _ = self.in_band[key].measure(local, 0)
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
    floor = FloorAudit(skin, areas, profile.contact, True)
    bind = Clip(dict(g, animations=[]), b).world(0.)
    feet = foot_regions(clip, posed_vertices(skin, bind), bind, patches(skin, 'stance-flight', True), True)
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
                         extremities=source_extremities(clip, world, bind), feet=foot_heights(surface, feet),
                         floor=floor.measure(surface),
                         supports=trace.measure(surface, flight, min(gaps.values()) if flight else 0.),
                         displacement_from_start_m=float(np.linalg.norm(surface - first, axis=1).max()),
                         flight=flight, clearance_m=min(gaps.values()) if flight else 0.,
                         **anatomy(world, clip, True)))
    return float(height), rows


def check_source_samples(profile, height, rows, rate):
    """Reconstruct each named patch, its actual witness, pose and slip from the original skin."""
    g, b, _ = open_pack(profile.pack)
    bind, observed = source_samples(g, b, profile, np.arange(len(rows)) / rate)
    if bind != height or encoded(observed) != encoded(rows):
        raise ValueError('Source bind, contact or pose differs from the selected clip')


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


def pattern_evidence(rows, policy):
    """Use each rig's own observed phases. A cyclic pattern can start mid-action."""
    first, last = rows[0], rows[-1]
    events = phases(rows)
    if policy == 'stance-flight':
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
    elif policy == 'palm-toe-support':
        bottom = min(rows, key=lambda r: r['head'][1])
        checks = dict(head_descends_and_returns=bottom['head'][1] < min(first['head'][1], last['head'][1]),
                      pelvis_descends_and_returns=bottom['pelvis'][1] < min(first['pelvis'][1], last['pelvis'][1]),
                      prone=all(r['head'][2] > r['pelvis'][2] > s['ankle'][2]
                                for r in rows for s in r['sides'].values()))
        for side in SIDES:
            checks['flex_and_extend_' + side] = bottom['sides'][side]['elbow_flexion_deg'] > max(
                r['sides'][side]['elbow_flexion_deg'] for r in (first, last))
        # Signed vertical residual to the shoulder/ankle line in side view.
        # Root and pelvis have different landmarks. No clinical threshold.
        def residual(row):
            shoulder, ankle = [np.mean([row['sides'][s][k] for s in SIDES], axis=0)
                               for k in ('shoulder', 'ankle')]
            pelvis = row['pelvis']
            if shoulder[2] <= ankle[2]:
                raise ValueError('Cannot measure prone shoulder/ankle line')
            along = (pelvis[2] - ankle[2]) / (shoulder[2] - ankle[2])
            return float(pelvis[1] - (ankle[1] + along * (shoulder[1] - ankle[1])))
        detail = dict(lowest_head_s=bottom['time_s'],
                      pelvis_line_offset_m=[residual(row) for row in (first, bottom, last)])
    else:
        raise ValueError('Unknown support policy')
    ordered = all(checks.values()) and detail.get('narrow_between_flights', True)
    return dict(checks=checks, pattern_observed=ordered, **detail, phases=events)


def source_evidence(rows, profile):
    """Qualitative ordering and mechanical checks have independent verdicts."""
    first, last = rows[0], rows[-1]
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
    summary = support_summary(rows, CONTACTS[profile.contact])
    low = min(r['body_min_m'] for r in rows)
    return dict(**pattern_evidence(rows, profile.contact),
                contact_windows=windows, supports=summary, motion_range=motion_range(rows),
                penetration_samples=sum(r['body_min_m'] < -FLOOR_BAND_M for r in rows),
                floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
                contact_pass=low >= -FLOOR_BAND_M and all(s['failed_samples'] == 0 for s in summary.values()),
                root_delta_m=(np.asarray(last['pelvis']) - first['pelvis']).tolist(),
                loop_surface_m=last['displacement_from_start_m'], loop_pass=last['displacement_from_start_m'] < 1e-5,
                technique_match='unverified', movement_approved=False, public_ready=False)


def parity_indices(last, fps, rows=()):
    """Keep the original schedule and bracket each measured support change."""
    indices = {0, min(last, fps // FPS // 2), last, *(round(last * k / 8) for k in range(1, 8))}
    for i in range(1, len(rows)):
        if rows[i]['flight'] != rows[i-1]['flight']:
            indices.update((i-1, i))
    return indices


def contact_views(rows):
    """Last grounded sample before takeoff and first on return, even between source keys."""
    views = {}
    for i in range(1, len(rows)):
        if rows[i]['flight'] != rows[i-1]['flight']:
            event = 'takeoff' if rows[i]['flight'] else 'landing'
            views[event + str(len(views) // 2 + 1)] = rows[i-1 if rows[i]['flight'] else i]['time_s']
    return views


def source_plan(folder, g, b, profile, times, fps, rows):
    """Independently compare the original selected action in Three.js."""
    clip = Clip(g, b, profile.clip)
    skin = body(g, b)
    samples, holdouts = [], {}
    areas = patches(skin, profile.contact, True)
    floor = FloorAudit(skin, areas, profile.contact, True)
    last = len(times) - 1
    for i in sorted(parity_indices(last, fps, rows)):
        for phase, offset in [('sample', 0.), ('quarter', .25 / fps)]:
            if i == last and offset:
                continue
            t = float(times[i] + offset)
            world = clip.world(t)
            xyz = posed_vertices(skin, world)
            samples.append(expected_pose(folder, 'source-' + phase, i, t, xyz, clip, world, [], None))
            if offset:
                gaps = {k: float(xyz[ids, 1].min()) for k, ids in areas.items()}
                flight = profile.contact == 'stance-flight' and min(gaps.values()) > FLOOR_BAND_M
                holdouts[i] = dict(time_s=t, gaps_m=gaps, body_min_m=float(xyz[:, 1].min()), floor=floor.measure(xyz),
                                   flight=flight, clearance_m=min(gaps.values()) if flight else 0.)
    write(folder / 'source-plan.json', dict(variation=folder.name, sha256=profile.pack.sha256, clip=profile.clip,
                                            duration_s=clip.duration, fps=FPS, samples=samples))
    return holdouts, sampled_support(clip, skin, areas, fps * SLIP_SUBSTEPS, profile.contact)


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


def inspect(folder, profile, rig, data, solve, source, times, holdouts, source_gaps):
    glb = folder / 'diagnostic.glb'
    g, b = load(glb)
    clip = Clip(g, b)
    skin = body(g, b)
    expected = rig.skin
    if 'wrist_fit' in solve:
        expected = fitted_skin(rig.skin, checked_fit(folder / 'wrist-fit.json', folder.name))
    if 'shoulder_fit' in solve:
        expected = shoulder_skin(expected, checked_shoulder(folder / 'shoulder-fit.json'))
    if 'surface_fit' in solve:
        expected = surface_skin(expected, checked_surface(folder / 'surface-fit.json'))
    elbow = None
    if 'elbow_fit' in solve:
        from motion_clip_elbow import checked_elbow, elbow_skin
        elbow = checked_elbow(folder / 'elbow-fit.json')
        expected = elbow_skin(expected, elbow)
    before_distal = expected
    if 'distal_fit' in solve:
        from motion_clip_distal_fit import CONTROLS, distal_skin
        expected, info = distal_skin(before_distal)
        receipt = solve['distal_fit']
        if (receipt['control_sha256'] != CONTROLS[folder.name] or
                any(receipt[k] != v for k, v in info.items())):
            raise ValueError('Changed distal control or projection')
    preserved = preservation(skin, expected)
    from motion_clip_shapes import Playback
    playback = Playback(clip, skin, elbow)
    if (playback.values is not None) != ('corrective' in solve.get('elbow_fit', {})):
        raise ValueError('Missing or unexpected elbow corrective')
    if 'wrist_fit' in solve:
        preserved['compared_with_wrist_fit'] = solve['wrist_fit']
    if 'shoulder_fit' in solve:
        preserved['compared_with_shoulder_fit'] = solve['shoulder_fit']
    if 'surface_fit' in solve:
        preserved['compared_with_surface_fit'] = solve['surface_fit']
    if 'elbow_fit' in solve:
        preserved['compared_with_elbow_fit'] = solve['elbow_fit']
    if 'distal_fit' in solve:
        preserved['compared_with_distal_fit'] = solve['distal_fit']
    areas = patches(skin, profile.contact, False)
    floor = FloorAudit(skin, areas, profile.contact, False)
    prepared = prepare_deformation(rig.bind.points, skin['tri'], np.ones(len(rig.bind.points), bool))
    hands = {s: masks(skin, s) for s in SIDES}
    if 'distal_fit' in solve:
        # Removing the remote forearm weights changes the derived wrist
        # mask. Keep every old boundary witness in the deformation audit.
        for s in SIDES:
            hands[s]['wrist_boundary'] |= masks(before_distal, s)['wrist_boundary']
    wrists = {s: prepare_deformation(rig.bind.points, skin['tri'], h['wrist_boundary'])
              for s, h in hands.items()}
    # The audit grid contains every baked key and midpoint. Preserve the
    # original 24 Hz pilot witnesses and probe between the denser keys too.
    last = len(times) - 1
    witnesses = parity_indices(last, data['fps'], source)
    if set(holdouts) != witnesses - {last}:
        raise ValueError('Missing independent quarter samples')
    rows, samples, trace = [], [], ContactTrace(areas)
    extra_trace, extra = ContactTrace(areas), []
    root_errors, direction_errors, source_errors = [], {}, {}
    constraint = solve['constraint']
    anchors = constraint['joint_anchors_m'] if constraint else {}
    anchor_errors = dict.fromkeys(anchors, 0.)
    elbow_errors = dict.fromkeys(SIDES, 0.)
    knee_errors = dict.fromkeys(SIDES, 0.)
    ankle_errors = dict.fromkeys(constraint.get('ankle_targets_m', {}), 0.)
    keyed = {v['time_s']: v['root_target_m'] for v in constraint['contact_keys']}
    expected_times = sorted([fr['time_s'] for fr in data['frames']] + list(keyed))
    if any(not np.array_equal(track[0], np.array(expected_times, dtype='<f4'))
           for channels in clip.tracks.values() for track in channels.values()):
        raise ValueError('Unexpected retarget clock')
    digits = distal_regions(skin)
    foot_parts = foot_regions(clip, rig.bind.points, rig.bind.world, patches(skin, 'stance-flight', False), False)
    yaw = canonical_yaw(data)
    finger_errors, midpoint_errors = {}, {}
    feet = {s: prepare_deformation(rig.bind.points, skin['tri'], region(skin, s, ('foot.', 'toe'))) for s in SIDES}
    palms = {s: prepare_deformation(rig.bind.points, skin['tri'], hands[s]['hand']) for s in SIDES}

    def surface(xyz, row, history):
        measured = history.measure(xyz, row['flight'], row['clearance_m'] * solve['scale'])
        return dict(time_s=row['time_s'], body_min_m=float(xyz[:, 1].min()), supports=measured,
                    flight=profile.contact == 'stance-flight' and
                    all(p['lowest_m'] > FLOOR_BAND_M for p in measured.values()), floor=floor.measure(xyz),
                    feet=foot_heights(xyz, foot_parts),
                    distal_min_m={name: float(xyz[ids, 1].min()) for name, ids in digits.items()},
                    foot_strain={s: measure_deformation(xyz, feet[s]) for s in SIDES},
                    wrists={s: dict(strain=measure_deformation(xyz, wrists[s]),
                                    hand_strain=measure_deformation(xyz, palms[s]),
                                    thumb_min_m=float(xyz[hands[s]['thumb'], 1].min()),
                                    index_min_m=float(xyz[hands[s]['index'], 1].min())) for s in SIDES},
                    strain=measure_deformation(xyz, prepared))

    for i, (time, src) in enumerate(zip(times, source, strict=True)):
        world = clip.world(time)
        xyz = playback.posed(world, time)
        if not i:
            first = xyz
        if i in witnesses:
            samples.append(expected_pose(folder, 'sample', i, float(time), xyz, clip, world, [], None))
        if time in keyed:
            root_errors.append(float(np.linalg.norm(point(world, rig.bind.root) - keyed[time])))
        residuals = midpoint_errors if i % 2 else finger_errors
        for finger, error in digit_errors(clip, world, src['extremities'], yaw).items():
            residuals[finger] = max(residuals.get(finger, 0.), error)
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
            for side in ankle_errors:
                actual = point(world, rig.nodes['foot.' + side])
                goal = constraint['ankle_targets_m'][side][key]
                ankle_errors[side] = max(ankle_errors[side], float(np.linalg.norm(actual - goal)))
        positions = anatomy(world, clip, False)
        for side in SIDES:
            delta = positions['sides'][side]['elbow_flexion_deg'] - src['sides'][side]['elbow_flexion_deg']
            elbow_errors[side] = max(elbow_errors[side], abs(delta))
            knee = positions['sides'][side]['knee_flexion_deg'] - src['sides'][side]['knee_flexion_deg']
            knee_errors[side] = max(knee_errors[side], abs(knee))
        for key, goal in anchors.items():
            kind, side = key.split('.')
            joint = positions['sides'][side]['ankle' if kind == 'toe' else 'wrist']
            anchor_errors[key] = max(anchor_errors[key], float(np.linalg.norm(np.subtract(joint, goal))))
        rows.append(dict(**surface(xyz, src, trace), **positions))
        # A separate trace preserves the original adjacent-sample step
        # test while testing both halves of each additional interval.
        adjacent = extra_trace.measure(xyz, src['flight'], src['clearance_m'] * solve['scale'])
        if i-1 in holdouts:
            extra[-1]['next_supports'] = adjacent
        if i in holdouts:
            observation = holdouts[i]
            t = observation['time_s']
            pose = clip.world(t)
            points = playback.posed(pose, t)
            samples.append(expected_pose(folder, 'quarter', i, t, points, clip, pose, [], None))
            extra.append(dict(after_index=i, **surface(points, observation, extra_trace)))
    peak_direction = max(direction_errors.values())
    if max(peak_direction, *root_errors, *ankle_errors.values(), *anchor_errors.values()) >= 1e-5:
        raise ValueError('Export changed a target direction or the solved root')
    if profile.free_finger_rays and (len(finger_errors) != 8 or max(finger_errors.values()) >= 1e-5):
        raise ValueError('Export changed a free finger direction')
    seam = float(np.linalg.norm(xyz - first, axis=1).max())
    low = min(row['body_min_m'] for row in rows + extra)
    supports = support_summary(rows, areas)
    planted = solve.get('planted_fit', {})
    fixed = planted['support_vertices'] if planted.get('source_path') else None
    slip = sampled_support(clip, skin, areas, data['fps'] * SLIP_SUBSTEPS, profile.contact,
                           source_gaps, solve['scale'], fixed=fixed)
    footprint = floor_summary(rows + extra, profile.contact)
    support_pass = (low >= -FLOOR_BAND_M and all(s['failed_samples'] == 0 for s in supports.values())
                    and slip['passed'] and footprint['passed']
                    and all(s['passed'] for row in extra for k in ('supports', 'next_supports')
                            for s in row[k].values()))
    report = dict(schema='fms-clip-geometry/4', variation=folder.name, glb_sha256=sha(glb),
                  floor=footprint, target_pattern=pattern_evidence(rows, profile.contact),
                  motion_sha256=sha(folder / 'motion.json'), source_sha256=sha(folder / 'source.json'),
                  preservation=preserved, direction_error=source_errors, root_error_m=max(root_errors),
                  finger_ray_error=finger_errors, midpoint_finger_ray_error=midpoint_errors,
                  free_finger_rays=profile.free_finger_rays, patch_slip=slip,
                  source_direction_pass=max(source_errors.values()) < 1e-5,
                  distal_in_band={name: sum(abs(r['distal_min_m'][name]) <= FLOOR_BAND_M for r in rows)
                                  for name in digits},
                  solved_direction_error=direction_errors, anchor_error_m=anchor_errors,
                  elbow_difference_deg=elbow_errors, knee_difference_deg=knee_errors,
                  ankle_target_error_m=ankle_errors, constraint=profile.constraint,
                  source_phases=phases(source), source_range=motion_range(source), target_range=motion_range(rows),
                  floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
                  supports=supports, contact_pass=support_pass, minimum_body_y_m=low,
                  strain_pass=all(row['strain']['passed'] for row in rows + extra), holdouts=extra,
                  loop_surface_m=seam, loop_pass=seam < 1e-5, samples=rows, public_ready=False)
    if 'planted_fit' in solve:
        # The regular grid no longer covers every added boundary key. Decode
        # the keys and intervening skin at the slip rate across the wrap.
        rate = data['fps'] * SLIP_SUBSTEPS
        last_tick = round(times[-1] * rate)
        span = rate // FPS
        clock = [*range(last_tick-span, last_tick+1), *range(span+1)]
        if not set(keyed) <= {i / rate for i in clock}:
            raise ValueError('Unobserved boundary key')
        boundary, history, endpoints = [], ContactTrace(areas), {}
        for tick in clock:
            t = tick / rate
            world = clip.world(t)
            points = playback.posed(world, t)
            if tick in (0, 1, last_tick-1, last_tick):
                endpoints[tick] = points
            if t in keyed and np.linalg.norm(point(world, rig.bind.root) - keyed[t]) >= 1e-5:
                raise ValueError('Missed stationary transition root')
            row = surface(points, dict(time_s=t, flight=False, clearance_m=0.), history)
            if (row['body_min_m'] < -FLOOR_BAND_M or not row['strain']['passed'] or
                    not all(p['passed'] for p in row['supports'].values())):
                raise ValueError('Invalid exported stationary transition')
            boundary.append(row)
        if not floor_summary(boundary, profile.contact)['passed']:
            raise ValueError('Missing stationary transition footprint')
        incoming = rate * (endpoints[last_tick] - endpoints[last_tick-1])
        outgoing = rate * (endpoints[1] - endpoints[0])
        report['boundary'] = dict(rate_hz=rate, samples=boundary,
            velocity_jump_m_s=float(np.linalg.norm(outgoing - incoming, axis=1).max()))
    write(folder / 'geometry.json', report)
    write(folder / 'parity-samples.json', dict(glb=glb.name, sha256=sha(glb), variation=folder.name,
                                               duration_s=clip.duration, fps=FPS, samples=samples,
                                               contact_views=contact_views(source)))
    return report
