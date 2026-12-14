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
                               wrist_above_head_m=float(wrist[1] - joint('head')[1]),
                               elbow_flexion_deg=float(np.degrees(np.arccos(np.clip(cosine, -1., 1.)))))
    return dict(sides=positions, ankle_span_m=positions['L']['ankle'][0] - positions['R']['ankle'][0],
                pelvis=joint('pelvis' if source else 'root').tolist(), head=joint('head').tolist())


def source_samples(g, b, profile, times):
    clip = Clip(g, b, profile.clip)
    skin = body(g, b)
    areas = patches(skin, profile.contact, True)
    bind = Clip(dict(g, animations=[]), b).world(0.)
    height = point(bind, clip.by_name['pelvis'])[1]
    rows = []
    for time in times:
        world = clip.world(time)
        surface = posed_vertices(skin, world)
        gaps = {k: float(surface[ids, 1].min()) for k, ids in areas.items()}
        # A flight sample requires clearance of BOTH soles. Do not floor-lock
        # a jump or derive hand and toe support from the body's lowest point.
        flight = profile.contact == 'stance-flight' and min(gaps.values()) > FLOOR_BAND_M
        rows.append(dict(time_s=float(time), gaps_m=gaps, body_min_m=float(surface[:, 1].min()),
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


def parity_indices(last, fps):
    return {0, fps // FPS // 2, last, *(round(last * k / 8) for k in range(1, 8))}


def support_passes(gap, expected, contact, drift, slip):
    return bool(abs(gap - expected) <= FLOOR_BAND_M and (contact or gap > FLOOR_BAND_M)
                and (drift is None or drift <= SLIP_LIMIT_M) and (slip is None or slip <= SLIP_LIMIT_M))


def support_summary(rows, areas):
    return {key: dict(max_gap_m=max(abs(row['supports'][key]['lowest_m']) for row in rows
                                   if row['supports'][key]['expected_floor']),
                      max_step_m=max(row['supports'][key]['contact_step_m'] or 0. for row in rows),
                      max_drift_m=max(row['supports'][key]['drift_m'] or 0. for row in rows),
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
    rows, samples, prior, anchors = [], [], {}, {}
    root_errors, direction_errors = [], {}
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
            for bone in SEGMENTS:
                error = np.linalg.norm(rig.direction(world, bone) - unit(yup(sample['dirs'][bone])))
                direction_errors[bone] = max(direction_errors.get(bone, 0.), float(error))
            root = solve['root_origin_m'] + solve['scale'] * yup(sample['root'])
            root[1] += solve['vertical_corrections_m'][key]
            root_errors.append(float(np.linalg.norm(point(world, rig.bind.root) - root)))
        measured = {}
        for key, ids in areas.items():
            contact = not src['flight']
            check = floor_measurement(xyz, ids, None, 0, prior.get(key), contact and key in prior)
            gap, slip = check['lowest_m'], check['contact_step_m']
            # Track cumulative drift too. More samples must not turn a
            # sliding foot into an apparent pass by reducing each step.
            drift = None
            if contact:
                prior[key] = xyz[ids]
                anchor = anchors.setdefault(key, prior[key])
                witnesses_xz = [anchor[:, 1].argmin(), prior[key][:, 1].argmin()]
                delta = (prior[key][witnesses_xz] - anchor[witnesses_xz])[:, [0, 2]]
                drift = float(np.linalg.norm(delta, axis=1).max())
            else:
                prior.pop(key, None)
                anchors.pop(key, None)
            expected = src['clearance_m'] * solve['scale']
            measured[key] = dict(lowest_m=gap, contact_step_m=slip, witness=check['witness'],
                                 expected_floor=contact, expected_height_m=expected, drift_m=drift,
                                 passed=support_passes(gap, expected, contact, drift, slip))
        rows.append(dict(time_s=float(time), body_min_m=float(xyz[:, 1].min()), supports=measured,
                         wrists={s: dict(strain=measure_deformation(xyz, wrists[s]),
                                         thumb_min_m=float(xyz[hands[s]['thumb'], 1].min()),
                                         index_min_m=float(xyz[hands[s]['index'], 1].min())) for s in SIDES},
                         strain=measure_deformation(xyz, prepared), **anatomy(world, clip, False)))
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
        raise ValueError('Export changed a canonical direction or the solved root')
    seam = float(np.linalg.norm(xyz - first, axis=1).max())
    low = min(row['body_min_m'] for row in rows)
    supports = support_summary(rows, areas)
    support_pass = low >= -FLOOR_BAND_M and all(s['failed_samples'] == 0 for s in supports.values())
    report = dict(schema='fms-clip-geometry/1', variation=folder.name, glb_sha256=sha(glb),
                  motion_sha256=sha(folder / 'motion.json'), source_sha256=sha(folder / 'source.json'),
                  preservation=preserved, direction_error=direction_errors, root_error_m=max(root_errors),
                  source_phases=phases(source), source_range=motion_range(source), target_range=motion_range(rows),
                  floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
                  supports=supports, contact_pass=support_pass, minimum_body_y_m=low,
                  strain_pass=all(row['strain']['passed'] for row in rows),
                  loop_surface_m=seam, loop_pass=seam < 1e-5, samples=rows, public_ready=False)
    write(folder / 'geometry.json', report)
    write(folder / 'parity-samples.json', dict(glb=glb.name, sha256=sha(glb), variation=folder.name,
                                               duration_s=clip.duration, fps=FPS, samples=samples))
    return report
