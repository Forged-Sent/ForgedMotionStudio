"""Private rolling-sole study on the pinned, shaped MPFB athlete.

Transfer which part of each sole arrives first. A signed minimum alone
can match the flight clock while landing on the opposite end of the foot.
No cutting, stitching, leg length changes or exercise dispatch.
"""

import argparse
from copy import deepcopy
from hashlib import sha256

import numpy as np
from scipy.spatial.transform import Rotation

import motion_clip_ankle as ankle
from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_lab_export import add
from heatsy_gltf import save
from locomotion import SIDES, basis, point
from motion_clip_corrective import operators_at
from motion_clip_distal import LATERAL, foot_regions
from motion_clip_flank_review import UNAPPROVED
from motion_clip_build import SUBDIVISIONS
from motion_clip_contacts import phase_audit, runs
from motion_clip_events import crossings, probe_intervals
from motion_clip_geometry import ContactTrace, SLIP_SUBSTEPS, patch_slip, patches
from motion_clip_review import LIMIT, check_source, read
from motion_clip_rig import bind_body
from motion_clip_sampled import check_study, surface_reader
from motion_clip_sampler import morph_track
from motion_clip_support import MARGIN
from motion_clip_wrist import EXPORTS, source_receipt
from motion_clips import FPS, PROFILES, candidate, directory, encoded, open_pack, pinned_glb, selected, write
from squat_portable import fields, require


KEY = 'jumping-jack'
EXPORT_SHA = 'f8f5030c536e83e97dc3a86d9ce60291fc7c4fdfa5c9dbca89941665a7d82d38'
STUDY_SHA = '6303091eee1c7a66b08751a98d01a76c976b2f39cb2df718e47ae47a06315166'
REGIONS = ('heel', 'forefoot', 'toe')
MAX_TURN = np.radians(2.)  # Reject extrapolation beyond a small pitch correction.


class Soles:
    """Use the full majority-weight masks, including the shaped instep."""

    def __init__(self, clip, original):
        self.clip = clip
        skin = body(clip.gltf, clip.blob)
        self.rest = Clip(dict(clip.gltf, animations=[]), clip.blob).world(0.)
        areas = patches(skin, 'stance-flight', original)
        parts = foot_regions(clip, posed_vertices(skin, self.rest), self.rest, areas, original)
        self.ids = np.unique(np.concatenate(list(areas.values())))
        self.rows = {s: np.searchsorted(self.ids, areas['sole.' + s]) for s in SIDES}
        self.parts = {s: [np.searchsorted(self.ids, parts[k + '.' + s]) for k in REGIONS] for s in SIDES}
        tri = skin['tri']
        self.faces = {s: np.searchsorted(self.ids, tri[np.isin(tri, areas['sole.' + s]).all(1)])
                      for s in SIDES}
        self.read = surface_reader(clip, None if original else morph_track(clip), self.ids)

    def heights(self, points, side):
        return np.array([points[ids, 1].min() for ids in self.parts[side]])

    def gaps(self, time):
        xyz = self.read(time)
        return {'sole.' + s: float(xyz[ids, 1].min()) for s, ids in self.rows.items()}


def events(clock, source):
    """Resolve each side separately, including the extra key inside a landing."""
    require(len(clock) >= 10 and np.isfinite(clock).all() and (np.diff(clock) > 0).all(),
            'Incomplete or unordered support clock')
    gaps = np.array([[xyz[ids, 1].min() for ids in source.rows.values()]
                     for xyz in map(source.read, clock)])
    clear = gaps > FLOOR_BAND_M
    require(np.isfinite(gaps).all() and np.all(clear[:, 0] == clear[:, 1])
            and not clear[[0, -1]].any(), 'Unresolved or open support sequence')
    pairs = np.flatnonzero(np.diff(clear[:, 0]))
    require(len(pairs) == 4 and pairs[0] > 0 and pairs[-1] < len(clock)-2
            and (np.diff(pairs) >= 2).all(), 'Expected two distinct interior flights')
    result = {}
    for i in pairs:
        group = result[int(i)] = {}
        for s in SIDES:
            lo, hi = clock[i:i+2]
            for _ in range(30):
                t = (lo + hi) / 2
                if (source.read(t)[source.rows[s], 1].min() > FLOOR_BAND_M) == clear[i, 0]:
                    lo = t
                else:
                    hi = t
            t = float((lo + hi) / 2)
            heights = source.heights(source.read(t), s)
            group[s] = dict(time_s=t, region=REGIONS[heights.argmin()], entering_flight=bool(clear[i+1, 0]))
    return result


def pitch(heel, forefoot, axis, target):
    """Solve heel minus forefoot height. The lowest vertex can change during the turn."""
    def residual(angle):
        up = Rotation.from_rotvec(axis * angle).as_matrix()[1]
        return (heel @ up).min() - (forefoot @ up).min() - target

    lo, hi = -MAX_TURN, MAX_TURN
    require(residual(lo) <= 0 <= residual(hi), 'Unreachable heel to forefoot offset')
    for _ in range(28):
        mid = (lo + hi) / 2
        if residual(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def face_height(points, faces):
    """Height of the lowest complete projected triangle, excluding zero-area seams."""
    a, b, c = points[faces].transpose(1, 0, 2)
    valid = np.cross(b-a, c-a)[:, 1] != 0
    require(valid.any(), 'No supporting sole face')
    return points[faces[valid], 1].max(axis=1).min()


def seat(clock, times, grounded, depth):
    """Lower the loaded key and counterbalance at the airborne key.

    Interpolation leaves the mean crossing time unchanged. The two actual
    per-side crossings are solved separately after packing to float32.
    """
    center = np.mean(times)
    require(clock[0] < min(times) <= max(times) < clock[1] and grounded in (0, 1)
            and 0 <= depth <= FLOOR_BAND_M, 'Unbounded landing support')
    offset = -depth * (clock - center) / (clock[grounded] - center)
    require(np.max(abs(offset)) <= FLOOR_BAND_M, 'Unbounded landing compensation')
    return offset


def balance(parent, source, clock, pairs, scale):
    """Fit pitch at the two landings and intervening release. Keep toe takeoff intact."""
    clip = parent.clip
    changed = Clip(clip.gltf, clip.blob)
    root = clip.by_name['root']
    feet = {s: clip.by_name['foot.' + s] for s in SIDES}
    rotations = {s: changed.tracks[n]['rotation'][1] for s, n in feet.items()}
    translation = changed.tracks[root]['translation'][1]
    up = np.linalg.inv(basis(parent.rest, clip.parent[root]))
    first, landing, release, final = pairs
    require(release == landing + 2, 'Unmeasured intermediate stance keys')
    # Fade only in the adjacent source interval and stop at the authored endpoint.
    windows = ((clock[landing], clock[release+1]), (clock[final], clock[final+1]))
    crossing_keys = {j: group for i, group in pairs.items() if i != first for j in (i, i+1)}
    for j, t in enumerate(clock):
        distance = min(max(a-t, t-b, 0.) for a, b in windows)
        span = min(1/FPS, clock[-1]-windows[-1][1]) if t > windows[-1][1] else 1/FPS
        if distance >= span:
            continue
        u = 1 - distance/span
        fade = u*u*(3-2*u)
        world = clip.world(t)
        before, raw = parent.read(t, world), source.read(t)
        offsets = []
        for s, n in feet.items():
            center = point(world, n)
            axis = np.linalg.solve(basis(parent.rest, n), LATERAL)
            lateral = basis(world, n) @ axis
            lateral /= np.linalg.norm(lateral)
            heights = source.heights(raw, s)
            heel, ball, _ = parent.parts[s]
            angle = fade * pitch(before[heel]-center, before[ball]-center, lateral,
                                 scale * (heights[0]-heights[1]))
            turn = Rotation.from_rotvec(angle * lateral).as_matrix()
            after = (before - center) @ turn.T + center
            floor = parent.heights(before, s).min()
            dy = floor - parent.heights(after, s).min()
            if j in crossing_keys:
                # Follow the crossing region's slope even if the two minima
                # swap within this interval. Never transfer penetration.
                k = REGIONS.index(crossing_keys[j][s]['region'])
                dy = max(MARGIN, heights[k]) - parent.heights(after, s)[k]
            offsets.append([0., dy, (center[1] - floor) * angle * lateral[0]])
            old = Rotation.from_quat(rotations[s][j])
            rotations[s][j] = (old * Rotation.from_rotvec(axis * angle)).as_quat().astype('<f4').tolist()
        translation[j] = (translation[j] + up @ np.mean(offsets, axis=0)).astype('<f4').tolist()

    for i, group in pairs.items():
        if i == first:
            continue
        grounded = 0 if group['L']['entering_flight'] else 1
        t = clock[i+grounded]
        old, new = parent.read(t), parent.read(t, changed.world(t))
        depth = 0.
        for faces in parent.faces.values():
            previous = face_height(old, faces)
            if previous <= FLOOR_BAND_M:
                depth = max(depth, face_height(new, faces) - previous)
        if depth > 0:
            dy = seat(clock[i:i+2], [e['time_s'] for e in group.values()], grounded,
                      min(depth, new[:, 1].min()-MARGIN))
            for j, step in enumerate(dy, i):
                translation[j] = (translation[j] + up[:, 1]*step).astype('<f4').tolist()
    return changed


def align_crossing(parent, changed, side, i, event):
    """Refine the packed ankle pitch on this pair, without inserting a new key."""
    node = changed.by_name['foot.' + side]
    axis = np.linalg.solve(basis(parent.rest, node), LATERAL)
    values = changed.tracks[node]['rotation'][1]
    prior = Rotation.from_quat(values[i:i+2])
    t = event['time_s']
    region = REGIONS.index(event['region'])

    def error(turns):
        rotation = prior * Rotation.from_rotvec(turns[:, None] * axis)
        values[i:i+2] = rotation.as_quat().astype('<f4').tolist()
        xyz = parent.read(t, changed.world(t))
        return parent.heights(xyz, side)[region] - FLOOR_BAND_M

    best = np.zeros(2)
    clock = changed.tracks[node]['rotation'][0]
    u = (t-clock[i]) / (clock[i+1]-clock[i])
    # First preserve the pitch slope. The more distant key has finer
    # resolution at the crossing if the common offset rounds away.
    for direction in (np.ones(2), np.eye(2)[int(u < .5)]):
        delta = 1e-5 * direction
        for _ in range(5):
            residual = error(best)
            slope = (error(best+delta) - error(best-delta)) / 2e-5
            require(abs(slope) > 1e-6, 'Unresolved contact lever')
            trial = best - direction * residual / slope
            require(np.max(abs(trial)) < MAX_TURN, 'Excessive ankle adjustment')
            if abs(error(trial)) >= abs(residual):
                break
            best = trial
    error(best)
    actual = parent.heights(parent.read(t, changed.world(t)), side)
    require(actual.argmin() == region and abs(actual.min() - FLOOR_BAND_M) < 1e-7,
            'Missed source contact region or height')
    event['residual_m'] = float(actual.min() - FLOOR_BAND_M)


def pack(parent, changed):
    """Replace only the two ankle tracks, root translation and driven ankle weights."""
    clip = parent.clip
    doc, blob = deepcopy(clip.gltf), bytearray(clip.blob)
    clock, weights, names = morph_track(clip)
    skin = body(clip.gltf, clip.blob)
    nodes = {clip.by_name['foot.' + s] for s in SIDES}
    root = clip.by_name['root']
    ops = operators_at(changed, skin, clock)
    columns = [names.index(k) for k in ankle.NAMES]
    weights[:, columns] = np.column_stack([ankle.drive(skin, ops, s) for s in SIDES])
    animation, = doc['animations']
    for ch in animation['channels']:
        n, path = ch['target']['node'], ch['target']['path']
        if path == 'weights':
            data, kind = weights.ravel(), 'SCALAR'
        elif (n in nodes and path == 'rotation') or (n == root and path == 'translation'):
            old = np.asarray(clip.tracks[n][path][1])
            data = np.asarray(changed.tracks[n][path][1])
            require(np.array_equal(old[[0, -1]], data[[0, -1]]), 'Moved an endpoint')
            kind = 'VEC3' if path == 'translation' else 'VEC4'
            if kind == 'VEC4':
                delta = Rotation.from_quat(old).inv() * Rotation.from_quat(data)
                require(np.max(np.linalg.norm(delta.as_rotvec(), axis=1)) < MAX_TURN, 'Unbounded pitch')
        else:
            continue
        animation['samplers'][ch['sampler']]['output'] = add(doc, blob, data, kind)
    doc['buffers'][0]['byteLength'] = len(blob)
    meta = doc['asset']['extras']['diagnostic']
    meta['wrist_parent_sha256'] = meta['parent_sha256']
    meta.update(parent_sha256=EXPORTS[KEY], touchdown=True, playback='single-play', **UNAPPROVED)
    return doc, blob


def take(reference, meta):
    profile = PROFILES[KEY]
    proof = directory(reference) / KEY / 'source.json'
    data = read(proof)
    check_source(data, profile)
    require(sha256(encoded(data) + b'\n').hexdigest() == sha(proof) == meta['source_receipt_sha256'],
            'Changed source receipt')
    raw, buf, _ = open_pack(profile.pack)
    source = Soles(Clip(raw, buf, profile.clip), True)
    rig = Clip(*bind_body())
    scale = point(rig.world(0.), rig.by_name['root'])[1] / data['bind_pelvis_m']
    return data, source, scale


def build(parent_run, reference):
    folder = directory(parent_run) / KEY
    g, b, _ = pinned_glb(folder / 'diagnostic.glb', EXPORTS[KEY])
    record = read(folder / 'study.json')
    meta = g['asset']['extras']['diagnostic']
    check_study(record, meta, KEY, EXPORTS[KEY])
    _, receipt = source_receipt(KEY)
    fields(record, source=receipt)
    data, source, scale = take(reference, meta)
    parent = Soles(Clip(g, b), False)
    clip = parent.clip
    clock = np.asarray(clip.tracks[clip.by_name['root']]['translation'][0])
    require(clock[0] == 0 and clock[-1] == source.clip.duration and np.all(np.diff(clock) > 0)
            and all(np.array_equal(clock, track[0]) and track[2] == 'LINEAR'
                    for channels in clip.tracks.values() for track in channels.values()),
            'Unexpected rolling clock')
    pairs = events(clock, source)
    changed = balance(parent, source, clock, pairs, scale)
    for i, group in pairs.items():
        for side, event in group.items():
            align_crossing(parent, changed, side, i, event)
    model = pack(parent, changed)
    return model, data, dict(schema='fms-touchdown-study/1', parent_sha256=EXPORTS[KEY],
                             variation=KEY, source=receipt, rig_joints=163, contacts='unqualified',
                             events=[dict(left_key=i, feet=group) for i, group in pairs.items()],
                             playback='single-play', **UNAPPROVED)


def export(run, parent, reference):
    folder = directory(run) / KEY
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh touchdown directory')
    model, data, record = build(parent, reference)
    folder.mkdir(parents=True)
    path = folder / 'diagnostic.glb'
    save(path, *model)
    digest = sha(path)
    reopened = pinned_glb(path, digest)[:2]
    require(digest == EXPORT_SHA and reopened == model, 'Changed touchdown export')
    original = pinned_glb(directory(parent) / KEY / 'diagnostic.glb', EXPORTS[KEY])[:2]
    preservation(body(*reopened), body(*original))
    record['glb_sha256'] = digest
    check_study(record, reopened[0]['asset']['extras']['diagnostic'], KEY, digest)
    motion, _ = selected(candidate(KEY))
    write(folder / 'motion.json', motion)
    require(sha(folder / 'motion.json') == data['normalized']['sha256'], 'Changed normalized motion')
    write(folder / 'source.json', data)
    write(folder / 'study.json', record)
    print(path, digest, record['events'], flush=True)


def compare_crossings(expected, observed, source, target):
    """Pair only clearance brackets. Source penetration remains a separate failure."""
    reference = [e for e in expected if e['boundary'] == 'clear']
    require(len(reference) == len(observed) == 8, 'Incomplete crossings or target penetration')
    results = []
    for a, b in zip(reference, observed, strict=True):
        fields(b, **{k: a[k] for k in ('patch', 'boundary', 'entering', 'tick', 'before_s', 'after_s')})
        t = (a['before_s'] + a['after_s']) / 2
        side = a['patch'][-1]
        left, right = [s.heights(s.read(t), side) for s in (source, target)]
        require(left.argmin() == right.argmin(), 'Different sole region at crossing')
        results.append(dict(**b, region=REGIONS[left.argmin()], source_m=left.tolist(), mpfb_m=right.tolist()))
    return results


def audit(run, study):
    """Measure the saved, fully shaped skin. Keep stance slip separate from rolling contact."""
    folder, dest = directory(study) / KEY, directory(run) / KEY
    require(dest.resolve() == dest and not dest.exists(), 'Expected fresh touchdown audit directory')
    g, b, _ = pinned_glb(folder / 'diagnostic.glb', EXPORT_SHA)
    meta = g['asset']['extras']['diagnostic']
    check_study(read(folder / 'study.json'), meta, KEY, EXPORT_SHA)
    fields(read(folder / 'diagnostic.glb.gltf.json'), status='PASS', glb_sha256=EXPORT_SHA)
    data, source, scale = take(study, meta)
    require(sha(folder / 'motion.json') == data['normalized']['sha256'], 'Changed normalized motion')
    target = Soles(Clip(g, b), False)
    reference = data['evidence']['patch_slip']
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    stride = SLIP_SUBSTEPS // 2
    fields(reference, rate_hz=rate, samples=(len(data['samples']) - 1) * stride + 1)
    areas = {'sole.' + s: rows for s, rows in target.rows.items()}
    gaps, fixed = {k: [] for k in areas}, {k: [] for k in areas}
    stance = ContactTrace(areas)
    both = []

    def samples():
        for i in range(reference['samples']):
            xyz = target.read(i / rate)
            for name, ids in areas.items():
                gaps[name].append(float(xyz[ids, 1].min()))
            both.append(all(values[-1] >= -FLOOR_BAND_M for values in gaps.values()) and
                        all(face_height(xyz, faces) <= FLOOR_BAND_M for faces in target.faces.values()))
            if i % stride == 0:
                row = data['samples'][i // stride]
                fields(row, time_s=i / rate)
                measured = stance.measure(xyz, row['flight'], row['clearance_m'] * scale)
                for name, item in measured.items():
                    fixed[name].append(item)
            yield np.concatenate([xyz[ids] for ids in areas.values()])

    trace = patch_slip({k: target.ids[v] for k, v in areas.items()}, samples(), rate)
    phases = phase_audit('stance-flight', gaps, trace['samples'], reference['gaps_m'], scale)
    original = crossings(reference, source.gaps)
    replay = crossings(dict(trace, gaps_m=gaps), target.gaps)
    matched = compare_crossings(original, replay, source, target)
    probes = probe_intervals(original + replay, dict(source=source.gaps, mpfb=target.gaps))
    whole = {k: dict(failed_at=[i for i, v in enumerate(rows) if not v['passed']],
                     max_drift_m=max(v['drift_m'] or 0. for v in rows)) for k, rows in fixed.items()}
    surface = surface_reader(target.clip, morph_track(target.clip))
    seam = float(np.linalg.norm(surface(0.) - surface(target.clip.duration), axis=1).max())
    report = dict(schema='fms-touchdown-audit/1', variation=KEY, glb_sha256=EXPORT_SHA,
                  source_receipt_sha256=meta['source_receipt_sha256'], source_events=original,
                  source_phases=reference['phases'], matched=matched, probes=probes, phases=phases,
                  both_faces=runs(both), whole_stance=whole, whole_rate_hz=rate // stride,
                  loop_surface_m=seam, loop_pass=seam < LIMIT, contacts='unqualified', **trace, **UNAPPROVED)
    dest.mkdir(parents=True)
    write(dest / 'contacts.json', report)
    print('Matched crossings', len(matched), 'whole stance', whole, 'loop gap m', seam, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--parent')
    mode.add_argument('--audit', metavar='STUDY')
    parser.add_argument('--reference')
    args = parser.parse_args()
    if bool(args.parent) != bool(args.reference):
        parser.error('--parent and --reference must be paired')
    if args.audit:
        audit(args.run, args.audit)
    else:
        export(args.run, args.parent, args.reference)
    raise SystemExit(2)
