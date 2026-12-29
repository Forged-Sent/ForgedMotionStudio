"""Measure an unloaded, airborne-to-airborne stride on two decoded skins.

The registered CC0 Jog is a held-out skin control. There is no exercise
packet or prescribed belt speed. Keep its authored world frame and reject
slip against the same stationary floor used for the other diagnostics.
"""

import argparse
from hashlib import sha256

import numpy as np

from animation_recipe import fingerprint, verify_file
from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from heatsy_gltf import save
from locomotion import SIDES
from motion_clip_build import SUBDIVISIONS
from motion_clip_contacts import FloorAudit, floor_summary, runs
from motion_clip_events import crossings, patch_reader, probe_intervals
from motion_clip_geometry import (SLIP_SUBSTEPS, ContactTrace, anatomy, motion_range,
                                  patch_slip, patches, support_summary)
from motion_clip_holdout import direct_control, source
from motion_clip_review import TOOLS
from motion_clip_rig import ATHLETE_SHA, BODY_NOTICE, SEGMENTS, yup
from motion_clip_screen import endpoint_screen
from motion_clips import (BASIC, CONTACTS, FPS, NOTICE, NOTICE_SHA, ROOT, directory, encoded,
                          pinned_glb, write)
from squat_portable import fields, require


# Same sole membership, different timing. Never dispatch the bilateral jump
# solver or assume the first non-clear patch is a valid landing.
SOLES = CONTACTS['stance-flight']
RATE = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
CONTROL = 'jog-control'
ACTION_SHA = '2d712bef7608b2d104072ea28b6cad02880af1b0b27111b139170f341f98df9c'
MOTION_SHA = '7ff591c4bfdcb5ce1f4e99a9297400830c14f837ea080692dd1289ff41e209b0'
BAKE_SHA = '3ae21aaceb5234f0664c21771455181a9b517f8e7d152bf50f1237da2782e3ca'
# c2-transfer/jog-control/control.glb, before fitting any skin weights.
CONTROL_SHA = '5fd77b81037c6cff42fe6cc893063269250023bf7ebd03a8708d5e5889f4bb10'


def stride_phases(gaps):
    """Exactly one encounter per side with an intervening flight.

    Preserve even a single extra tick. A penetration interrupts valid
    support but must not reset the whole-stance drift anchor.
    """
    require(set(gaps) == set(SOLES), 'Missing or unexpected sole')
    raw = np.asarray([gaps[k] for k in SOLES])
    require(raw.ndim == 2 and raw.shape[1] >= 2 and raw.dtype.kind in 'fi'
            and np.isfinite(raw).all(), 'Invalid stride samples')
    clear = raw > FLOOR_BAND_M
    below = raw < -FLOOR_BAND_M
    flight = clear.all(axis=0)
    encounters = sorted((a, b, name) for name, mask in zip(SOLES, clear, strict=True)
                        for a, b in runs(~mask))
    alternating = (len(encounters) == 2 and encounters[0][2] != encounters[1][2]
                   and encounters[0][1] + 1 < encounters[1][0] and flight[0] and flight[-1])
    details = {}
    for i, name in enumerate(SOLES):
        details[name] = dict(non_clear_ticks=runs(~clear[i]), penetration_ticks=runs(below[i]),
                             supported_ticks=runs(~clear[i] & ~below[i] & clear[1-i]),
                             lowest_m=float(raw[i].min()), minimum_tick=int(raw[i].argmin()))
    return dict(patches=details, encounter_order=[name for _, _, name in encounters],
                airborne_ticks=runs(flight), bilateral_ticks=runs(~clear.any(axis=0)),
                alternating=bool(alternating), passed=bool(alternating and not below.any()))


def translation_bound(anchor, local, ids, start, tick):
    """Necessary residual for the two witnesses of the whole-stance gate.

    A common horizontal shift cancels in the difference of the two
    displacements. At least one residual is at least half its norm.
    This says nothing about changing articulation or floor membership.
    """
    a, b = anchor[:, 1].argmin(), local[:, 1].argmin()
    change = (local[a] - anchor[a]) - (local[b] - anchor[b])
    return dict(lower_bound_m=float(np.linalg.norm(change[[0, 2]]) / 2),
                vertices=[int(ids[a]), int(ids[b])], start=start, end=tick)


def constant_velocity_bound(path, vertex, start):
    """Can adding constant root velocity lock the entry witness in stance?

    At elapsed ticks i and n, residuals are d[i]+i*v and d[n]+n*v.
    Taking n times the first minus i times the second cancels v. Divide
    by n+i for a lower bound on the worse residual. Compare each interior
    tick with the last. A small bound cannot certify feasibility.
    """
    if len(path) < 3:
        return None
    xz = np.asarray(path)
    require(xz.shape == (len(path), 2) and np.isfinite(xz).all(), 'Invalid horizontal path')
    n = len(xz) - 1
    ticks = np.arange(1, n)
    delta = xz - xz[0]
    residual = n * delta[1:-1] - ticks[:, None] * delta[n]
    lower = np.linalg.norm(residual, axis=1) / (n + ticks)
    index = int(lower.argmax())
    return dict(lower_bound_m=float(lower[index]), vertex=int(vertex), start=start,
                interior=start + index + 1, end=start + n)


def sole_trace(areas, samples, rate):
    """Consume concatenated patches once, retaining only measurements."""
    require(tuple(areas) == SOLES and all(len(ids) for ids in areas.values()), 'Invalid sole order')
    size = sum(map(len, areas.values()))
    traces = {k: ContactTrace({k: np.arange(len(areas[k]))}) for k in SOLES}
    gaps, anchors, bounds, rows = {k: [] for k in SOLES}, {}, dict.fromkeys(SOLES), []
    velocity = {k: [] for k in SOLES}

    def close(name):
        if name in anchors:
            start, _, witness, path = anchors.pop(name)
            velocity[name].append(constant_velocity_bound(path, areas[name][witness], start))

    def observe():
        for tick, xyz in enumerate(samples):
            require(xyz.shape == (size, 3) and np.isfinite(xyz).all(), 'Incomplete sole samples')
            offset, supports = 0, {}
            for name, ids in areas.items():
                local = xyz[offset:offset+len(ids)]
                offset += len(ids)
                gap = float(local[:, 1].min())
                gaps[name].append(gap)
                clear = gap > FLOOR_BAND_M
                # A swinging foot may rise independently of the other.
                # Cross-rig phase agreement is measured separately.
                supports.update(traces[name].measure(local, clear, gap if clear else 0.))
                if clear:
                    close(name)
                    continue
                if name not in anchors:
                    anchors[name] = tick, local.copy(), local[:, 1].argmin(), []
                start, anchor, witness, path = anchors[name]
                path.append(local[witness, [0, 2]])
                bound = translation_bound(anchor, local, ids, start, tick)
                if bounds[name] is None or bound['lower_bound_m'] > bounds[name]['lower_bound_m']:
                    bounds[name] = bound
            rows.append(dict(supports=supports))
            yield xyz
        for name in SOLES:
            close(name)

    slip = patch_slip(areas, observe(), rate)
    phases = stride_phases(gaps)
    whole = support_summary(rows, areas)
    passed = (phases['passed'] and all(not row['failed_samples'] for row in whole.values())
              and all(row['passed'] for row in slip['patches'].values()))
    return dict(**slip, gaps_m=gaps, phases=phases, whole_stance=whole, constant_velocity_bounds=velocity,
                horizontal_translation_bound=bounds, passed=passed)


def contacts(clip, skin, original):
    areas = patches(skin, 'stance-flight', original)
    ids = np.concatenate(list(areas.values()))
    subset = dict(skin, attributes={k: values[ids] for k, values in skin['attributes'].items()})
    count = round(clip.duration * RATE) + 1
    samples = (posed_vertices(subset, clip.world(i / RATE)) for i in range(count))
    trace = sole_trace(areas, samples, RATE)
    trace['crossings'] = crossings(trace, patch_reader(clip, skin, areas))
    trace['surfaces'] = {k: dict(count=len(v), sha256=sha256(encoded(v.tolist())).hexdigest())
                         for k, v in areas.items()}
    return trace


def compare_contacts(original, target, readers):
    """Check both clearance and penetration on the same clock, including side."""
    fields(original, rate_hz=RATE)
    fields(target, rate_hz=RATE, samples=original['samples'])
    changed = {}
    for name in SOLES:
        a, b = (np.array(trace['gaps_m'][name]) for trace in (original, target))
        require(a.shape == b.shape == (original['samples'],) and np.isfinite([a, b]).all(),
                'Different or invalid contact clocks')
        changed[name] = dict(clear=runs((a > FLOOR_BAND_M) != (b > FLOOR_BAND_M)),
                             below=runs((a < -FLOOR_BAND_M) != (b < -FLOOR_BAND_M)))
    probes = probe_intervals(original['crossings'] + target['crossings'], readers)
    mismatch = sum(row['states']['source'] != row['states']['mpfb'] for row in probes)
    return dict(different_ticks=changed, fractional_probes=probes, fractional_mismatches=mismatch,
                phases_match=not mismatch and not any(v for row in changed.values() for v in row.values()))


def swing(rows):
    """Check the fore-aft order of ankles and unloaded wrists at both extremes."""
    result = {}
    for side, other in (SIDES, SIDES[::-1]):
        def lead(row, landmark):
            return row['sides'][side][landmark][2] - row['sides'][other][landmark][2]
        row = max(rows, key=lambda r: lead(r, 'ankle'))
        bend = [r['sides'][side]['knee_flexion_deg'] for r in rows]
        result[side] = dict(time_s=row['time_s'], knee_flexion_deg=[min(bend), max(bend)],
                            ankle_lead_m=lead(row, 'ankle'), wrist_lead_m=lead(row, 'wrist'),
                            opposite_arm_forward=lead(row, 'ankle') > 0 > lead(row, 'wrist'))
    return result


def inspect(clip, skin, original, times):
    areas = patches(skin, 'stance-flight', original)
    floor = FloorAudit(skin, areas, 'stance-flight', original)
    rest = posed_vertices(skin, Clip(dict(clip.gltf, animations=[]), clip.blob).world(0.))
    prepared = prepare_deformation(rest, skin['tri'], np.ones(len(rest), bool))
    rows, strain = [], []
    for t in times:
        world = clip.world(t)
        xyz = posed_vertices(skin, world)
        if not rows:
            first = xyz
        rows.append(dict(time_s=t, body_min_m=float(xyz[:, 1].min()), floor=floor.measure(xyz),
                         **anatomy(world, clip, original)))
        strain.append(dict(time_s=t, **measure_deformation(xyz, prepared)))
    return dict(samples=len(rows), joints=len(skin['joints']), vertices=len(rest),
                motion_range=motion_range(rows), swing=swing(rows), floor=floor_summary(rows, 'stance-flight'),
                endpoints=endpoint_screen(first, xyz),
                strain=dict(failures=sum(not r['passed'] for r in strain),
                            worst_compression=min(strain, key=lambda r: r['minimum']),
                            worst_stretch=max(strain, key=lambda r: r['maximum']),
                            most_collapses=max(strain, key=lambda r: r['triangles_below_tenth_area'])))


def check_receipt(receipt):
    fields(receipt, asset='motion/cc0/jog', index=30, clip='Jog', license='CC0-1.0',
           animation_sha256=ACTION_SHA, generation_state='research-only',
           movement_approved=False, public_ready=False)
    fields(receipt['source'], sha256=BASIC.sha256)
    fields(receipt['notice'], sha256=NOTICE_SHA)


def check_take(data, receipt):
    check_receipt(receipt)
    require(sha256(encoded(data) + b'\n').hexdigest() == MOTION_SHA, 'Different normalized take')


def check_control(record, meta, digest):
    """Only the exact direct control may enter the native gait comparison."""
    require(digest == CONTROL_SHA, 'Expected the unfitted gait control')
    common = dict(variation=CONTROL, athlete_sha256=ATHLETE_SHA, motion_sha256=MOTION_SHA,
                  contacts='unqualified', public_ready=False, movement_approved=False)
    fields(meta, generation_state='research-only', source_sha256=BASIC.sha256, source_clip='Jog', **common)
    fields(record, schema='fms-gait-study/1', glb_sha256=CONTROL_SHA, bake_sha256=BAKE_SHA, engineering='BLOCKED',
           appearance_approved=False, safety_approved=False, eligible_for_assessment=False,
           playback='single-play', contact_pass=False, **common)
    check_receipt(record['source'])
    fields(meta, source_receipt_sha256=sha256(encoded(record['source']) + b'\n').hexdigest())


def build(run):
    folder = directory(run) / CONTROL
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh gait directory')
    tools = [fingerprint(ROOT / path) for path in (*TOOLS, 'studio/motion_clip_holdout.py',
             'studio/motion_clip_screen.py', 'studio/motion_clip_events.py', 'studio/motion_clip_gait.py',
             'studio/motion_clip_sampled.py', 'studio/motion_clip_sampler.py', 'studio/motion_clip_dense.py')]
    data, dense, receipt, original, src_skin = source('jog')
    check_take(data, receipt)
    require(sha256(encoded(dense) + b'\n').hexdigest() == BAKE_SHA, 'Changed dense take')
    doc, blob, rig, tracks = direct_control(folder, data, dense, receipt, original, src_skin)
    path = folder / 'diagnostic.glb'
    save(path, doc, blob)
    model = pinned_glb(path, CONTROL_SHA)[:2]
    clip, skin = Clip(*model), body(*model)
    custody = preservation(skin, rig.skin)
    require(clip.duration == original.duration and skin['joints'] == rig.skin['joints'], 'Different rig or clock')
    peak = 0.
    for frame in dense['frames']:
        world = clip.world(frame['time_s'])
        for segment in SEGMENTS:
            axis = yup(frame['dirs'][segment])
            peak = max(peak, float(np.linalg.norm(rig.direction(world, segment) - axis / np.linalg.norm(axis))))
    require(peak < 1e-5, 'Direct retarget changed a canonical direction')
    print(path, CONTROL_SHA, 'direction error', peak, flush=True)

    lanes = {'source': (original, src_skin, True), 'mpfb': (clip, skin, False)}
    traces = {k: contacts(*lane) for k, lane in lanes.items()}
    readers = {k: patch_reader(c, s, patches(s, 'stance-flight', src)) for k, (c, s, src) in lanes.items()}
    comparison = compare_contacts(traces['source'], traces['mpfb'], readers)
    # All 192 Hz keys and midpoints, quarter-key holdouts, both ticks around
    # every signed crossing, and the independent sub-tick comparisons.
    last = round(clip.duration * RATE)
    views = {round(i * last / 8) for i in range(9)}
    views.update(t + SLIP_SUBSTEPS // 4 for t in sorted(views)[:-1])
    for trace in traces.values():
        for event in trace['crossings']:
            views.update((event['tick'], event['tick'] + 1))
    times = sorted({i / RATE for i in views.union(range(0, last+1, SLIP_SUBSTEPS // 2))}
                   | {r['time_s'] for r in comparison['fractional_probes']})
    results = {}
    for name, lane in lanes.items():
        audit = inspect(*lane, times)
        trace = traces[name]
        results[name] = dict(**audit, contact=trace, contact_pass=trace['passed'] and audit['floor']['passed'])
        print(name, audit['strain']['failures'], '/', len(times), 'seam m', audit['endpoints']['seam_m'],
              'encounters', trace['phases']['encounter_order'], flush=True)
    for tool in tools:
        verify_file(tool, ROOT)
    require(sha(path) == CONTROL_SHA and sha(folder / 'motion.json') == MOTION_SHA
            and sha(folder / 'source.json') == doc['asset']['extras']['diagnostic']['source_receipt_sha256']
            and sha(folder / 'bake.json') == BAKE_SHA, 'Changed gait inputs')
    report = dict(schema='fms-gait-study/1', variation=folder.name, source=receipt, tools=tools,
                  motion_sha256=MOTION_SHA, bake_sha256=sha(folder / 'bake.json'), athlete_sha256=ATHLETE_SHA,
                  glb_sha256=CONTROL_SHA, direction_error=peak, preservation=custody, channels=len(tracks),
                  notices=[fingerprint(p) for p in (BODY_NOTICE, NOTICE, ROOT / 'LICENSE')],
                  floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M, world_frame='stationary floor',
                  times_s=times, review_times_s=[i / RATE for i in sorted(views)],
                  contact_pass=comparison['phases_match'] and all(r['contact_pass'] for r in results.values()),
                  comparison=comparison, measurements=results, engineering='BLOCKED', contacts='unqualified',
                  eligible_for_assessment=False, movement_approved=False, appearance_approved=False,
                  safety_approved=False, public_ready=False, playback='single-play')
    check_control(report, model[0]['asset']['extras']['diagnostic'], CONTROL_SHA)
    write(folder / 'study.json', report)
    print('study', sha(folder / 'study.json'), 'BLOCKED')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    build(parser.parse_args().run)
    raise SystemExit(2)
