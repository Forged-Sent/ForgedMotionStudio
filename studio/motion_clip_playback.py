"""Produce a separate, stock-Blender-compatible playback copy of a checked action.

Use a fresh run, a registered variation and the SHA-256 of a source-curve
report with --support-clock. Never use this derivative for source assessment.
The unchanged import, source CPU, derivative CPU, browser and factory import
are distinct measurements. Exit 2 is expected for a completed diagnostic.
"""

import argparse
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path
import subprocess

import numpy as np

from add_exercise import folder
from animation_recipe import ROOT, fingerprint, verify_file
from hand_capabilities_validate import Clip, body, posed_vertices
from hand_lab_export import add
from heatsy_gltf import accessor, load, save
from motion_clip_build import SUBDIVISIONS
from motion_clip_dense import check_browser, error, mapped, plan, summary
from motion_clip_geometry import FLOOR_BAND_M, SLIP_SUBSTEPS, patches
from motion_clip_review import BLENDER, LIMIT, TOOLS, check_source, read
from motion_clip_source_curve import sampler_times, support_times
from motion_clips import FPS, PROFILES, encoded, open_pack, structure, write
from squat_portable import fields, require


SCHEMA = 'fms-source-playback/1'
# Local design target only. A chain of rotations can amplify errors. Actual
# world-space skin and joint comparisons still use the unchanged LIMIT.
ANGLE_RAD = 1e-6


def chord_peak(theta):
    """First extremum and physical angle error between a normalized chord and arc.

    theta is the shorter quaternion arc (half the physical angle). The angular
    speed along the chord is sin(theta) / (1 - 2t(1-t)(1-cos(theta))).
    Equate that to theta. The second extremum is the reflection about 1/2.
    """
    require(0 <= theta <= math.pi / 2, 'Invalid shortest quaternion arc')
    if theta < 1e-3:
        return (1 - 1/math.sqrt(3))/2, theta**3 / (18*math.sqrt(3))
    u = (1 - math.sin(theta)/theta) / (1 - math.cos(theta))
    t = (1 - math.sqrt(1 - 2*u)) / 2
    actual = math.atan2(t * math.sin(theta), 1 - t + t * math.cos(theta))
    return t, 2 * (t * theta - actual)


def span(a, b):
    pair = np.asarray([a, b], dtype=float)
    lengths = np.linalg.norm(pair, axis=1)
    require(pair.shape == (2, 4) and np.all(abs(lengths - 1) <= 1e-5), 'Non-unit playback quaternion')
    x, y = pair / lengths[:, None]
    dot = float(x @ y)
    return math.acos(min(1., abs(dot))), x, -y if dot < 0 else y


def split(times, rotations):
    """Keep original seconds and components bit-for-bit, including original signs."""
    require(len(times) == len(rotations) > 0 and np.isfinite(times).all() and
            (np.diff(times) > 0).all(), 'Invalid playback clock')
    clock, samples, divisions = [], [], []
    for i, (first, last) in enumerate(zip(times, times[1:])):
        a, b = float(first), float(last)
        theta, x, y = span(rotations[i], rotations[i+1])
        n = 1
        while chord_peak(theta / n)[1] > ANGLE_RAD:
            n += 1
        clock.append(a)
        samples.append(rotations[i])
        divisions.append(n)
        for step in range(1, n):
            t = float(np.float32(a + (b-a) * step / n))
            require(clock[-1] < t < b, 'Unrepresentable playback time')
            # The ratio at the stored float32 second can differ from step/n.
            u = (t - a) / (b - a)
            q = math.sin((1-u)*theta) * x + math.sin(u*theta) * y
            clock.append(t)
            samples.append(q / np.linalg.norm(q))
    clock.append(times[-1])
    samples.append(rotations[-1])
    return np.asarray(clock, '<f4'), np.asarray(samples, '<f4'), divisions


def playback_copy(document, binary, metadata):
    """Append only needed LINEAR rotation accessors to the isolated original."""
    action, = document['animations']
    structure(document, binary, action)
    fields(metadata, schema=SCHEMA, source_clip=action['name'], engineering='BLOCKED',
           animation_sha256=sha256(encoded(action)).hexdigest(), movement_approved=False,
           eligible_for_assessment=False, public_ready=False)
    doc, blob = deepcopy(document), bytearray(binary)
    output, = doc['animations']
    extras = doc['asset'].setdefault('extras', {})
    require('playback' not in extras and 'diagnostic' not in extras, 'Unexpected diagnostic metadata')
    extras['playback'] = metadata
    edits = []
    seen = set()
    for channel in action['channels']:
        index = channel['sampler']
        old = action['samplers'][index]
        if (channel['target']['path'] != 'rotation' or old.get('interpolation', 'LINEAR') != 'LINEAR'
                or index in seen):
            continue
        seen.add(index)
        times = accessor(document, binary, old['input'])[:, 0]
        rotations = accessor(document, binary, old['output'])
        clock, values, counts = split(times, rotations)
        if len(clock) == len(times):
            continue
        new = output['samplers'][index]
        new.update(input=add(doc, blob, clock, 'SCALAR'), output=add(doc, blob, values, 'VEC4'))
        keys = np.cumsum([0, *counts])
        require(accessor(doc, blob, new['input'])[keys].tobytes() == times.tobytes() and
                accessor(doc, blob, new['output'])[keys].tobytes() == rotations.tobytes(),
                'Changed authored key bytes')
        edits.append(dict(sampler=index, intervals=counts, added=len(clock)-len(times)))
    doc['buffers'][0]['byteLength'] = len(blob)
    return doc, bytes(blob), edits


def extrema(clip):
    """Probe both chord-error peaks of the largest rotation on each clock interval."""
    arcs = {}
    for tracks in clip.tracks.values():
        times, values, mode = tracks['rotation']
        if mode != 'LINEAR':
            continue
        for i, key in enumerate(zip(times, times[1:])):
            arcs[key] = max(arcs.get(key, 0.), span(values[i], values[i+1])[0])
    probes = set()
    for (a, b), theta in arcs.items():
        t, _ = chord_peak(theta)
        probes.update([a + t*(b-a), b - t*(b-a)])
    return probes


def key_neighbors(keys, duration):
    """Both sides of near-key evaluation at 24 and 192 frames per second."""
    return {t for k in keys for u in (1e-5, 1.25e-5, 5e-5, 1e-4, 1.1e-4)
            for t in (k - u/FPS, k + u/FPS) if 0 <= t <= duration}


def compare_playback(original, playback, section, browser, native, ordinary, areas, rate):
    """Compare by index to both CPU decodes, including patch states on the support clock."""
    source, copy = Clip(*original), Clip(*playback)
    skin = body(*original)
    n, names = section['vertices'], section['joints']
    comparisons = {k: [] for k in ('ordinary_original', 'native_original', 'browser_original', 'copy_original',
                                   'native_copy', 'browser_copy', 'browser_native')}
    support = {k: dict(max_gap_error_m=0., disagreements=[]) for k in ('native', 'browser', 'copy', 'ordinary')}
    ticks = 0
    for i, t in enumerate(section['times']):
        def pose(clip):
            world = clip.world(t)
            xyz = posed_vertices(skin, world)
            heads = [np.asarray(world[clip.by_name[name]])[:3, 3] for name in names]
            return np.vstack((xyz, heads))

        values = dict(original=pose(source), copy=pose(copy), browser=browser[i], native=native[i],
                      ordinary=ordinary[i])
        for key, rows in comparisons.items():
            first, second = key.split('_')
            rows.append(error(values[first], values[second], n, names, t))
        tick = round(t * rate)
        if t != tick / rate:
            continue
        ticks += 1
        for name, ids in areas.items():
            target = float(values['original'][ids, 1].min())
            for key, row in support.items():
                gap = float(values[key][ids, 1].min())
                row['max_gap_error_m'] = max(row['max_gap_error_m'], abs(gap - target))
                if band(gap) != band(target):
                    row['disagreements'].append(dict(tick=tick, patch=name, original_m=target, gap_m=gap))
    require(ticks == round(section['duration'] * rate) + 1, 'Missing playback contact ticks')
    return {k: summary(rows) for k, rows in comparisons.items()}, support


def band(gap):
    return -1 if gap < -FLOOR_BAND_M else 1 if gap > FLOOR_BAND_M else 0


def run(run_id, key, curve_id, expected):
    dest, curve = folder(run_id, key), folder(curve_id, key)
    tools = [fingerprint(ROOT / name) for name in (*TOOLS, 'studio/motion_clip_source_curve.py',
             'studio/motion_clip_dense.py', 'studio/motion_clip_dense.mjs', 'studio/motion_clip_playback.py')]
    parent = fingerprint(curve / 'source-curve.json')
    fields(parent, sha256=expected)
    record = read(curve / 'source-curve.json')
    profile = PROFILES[key]
    source = read(curve / 'source.json')
    check_source(source, profile)
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    trace = source['evidence']['patch_slip']
    fields(record, schema='fms-source-curve/2', variation=key, clip=profile.clip, tolerance_m=LIMIT,
           source=fingerprint(curve / 'source.json', curve), pack=source['source'], notice=source['notice'],
           support_clock_hz=rate, support_ticks=trace['samples'], animation_sha256=source['animation_sha256'],
           eligible_for_assessment=False, movement_approved=False, public_ready=False)
    for tool in record['tools']:
        verify_file(tool, ROOT)
    verify_file(source['normalized'], curve)
    g, b, _ = open_pack(profile.pack)
    original = dict(g, animations=[g['animations'][source['index']]]), b
    require(load(curve / 'original.glb') == original, 'Changed original action or binary')
    source_clip = Clip(*original)
    grid = sorted(row['time_s'] for row in source['samples'] + source['holdouts'])
    times = sampler_times(source_clip).union(support_times(grid, source_clip.duration, trace, rate))
    base = plan(original, sorted(times), 66)
    fields(record['inputs'], **fingerprint(curve / 'curve-input.json', curve))
    fields(read(curve / 'curve-input.json'), times=base['times'], fps=FPS, joints=base['joints'],
           glb_sha256=fingerprint(curve / 'original.glb')['sha256'])
    fields(record['stock']['evaluated'], path='stock.f32')
    stock, _ = mapped(curve / 'stock.f32', base, record['stock']['evaluated']['sha256'])
    rows = record['stock']['samples']
    require([r['time'] for r in rows] == base['times'], 'Unexpected stock clock')
    by_time = {s['time']: s for s in rows}
    views = dict(grid=max(grid, key=lambda t: by_time[t]['indexed_m']),
                 dense=max(times, key=lambda t: by_time[t]['indexed_m']))
    meta = dict(schema=SCHEMA, variation=key, source_clip=profile.clip, motion_license=source['license'],
                source_sha256=profile.pack.sha256, notice_sha256=source['notice']['sha256'],
                motion_sha256=source['normalized']['sha256'], animation_sha256=source['animation_sha256'],
                engineering='BLOCKED', movement_approved=False, public_ready=False, eligible_for_assessment=False)
    doc, binary, edits = playback_copy(*original, meta)
    dest.mkdir(parents=True)
    path = dest / 'playback.glb'
    save(path, doc, binary)
    playback = load(path)
    require(playback == (doc, binary) and binary.startswith(b), 'Playback copy did not round-trip')
    digest = fingerprint(path, dest)
    subprocess.run(['node', 'studio/validate_gltf.mjs', str(path.relative_to(ROOT))],
                   cwd=ROOT, check=True, timeout=120)
    validator = dest / 'playback.glb.gltf.json'
    fields(read(validator), status='PASS', glb_sha256=digest['sha256'])
    copy = Clip(*playback)
    keys = sampler_times(copy)
    neighbors = key_neighbors(keys, copy.duration)
    queries = sorted(times.union(keys, neighbors, extrema(source_clip), extrema(copy)))
    section = plan(playback, queries, 66)
    fields(section, **dict(base, times=queries))
    job = dict(review=run_id, variation=key, sha256=digest['sha256'], fps=FPS * SUBDIVISIONS,
               source_sha256=meta['source_sha256'], motion_sha256=meta['motion_sha256'],
               views=views, playback=section)
    write(dest / 'dense-input.json', job)
    request = fingerprint(dest / 'dense-input.json', dest)
    print(key, 'added', sum(e['added'] for e in edits), 'rotation keys, queries', len(queries), flush=True)

    def factory(root, pin):
        subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                        '-P', 'studio/motion_clip_dense.py', '--', str(root), pin['sha256']],
                       cwd=ROOT, check=True, timeout=600)
        fields(read(root / 'playback-native.json'), inputs_sha256=pin['sha256'])
        verify_file(pin, root)
        verify_file(digest, root)
        return mapped(root / 'playback-native.f32', section)

    # Blender can return a neighboring key within a small fraction of a frame.
    # Change scene resolution *before* import. Keep GLB, seconds and probes fixed.
    baseline = dest / 'ordinary'
    baseline.mkdir()
    (baseline / 'playback.glb').write_bytes(path.read_bytes())
    write(baseline / 'dense-input.json', dict(job, fps=FPS))
    ordinary_request = fingerprint(baseline / 'dense-input.json', baseline)
    ordinary, ordinary_pin = factory(baseline, ordinary_request)
    native, native_pin = factory(dest, request)
    native_info = read(dest / 'playback-native.json')
    tail = [str(dest), request['sha256']]
    subprocess.run(['node', 'studio/motion_clip_dense.mjs', *tail], cwd=ROOT, check=True, timeout=600)
    browser = read(dest / 'dense-browser.json')
    check_browser(browser, job, request['sha256'], lanes=('playback',))
    for shot in browser['screenshots']:
        verify_file(dict(path=shot['path'], sha256=shot['sha256']), dest)
    web, web_pin = mapped(dest / 'playback.f32', section, browser['playback']['measurements'][0]['sha256'])
    areas = patches(body(*original), profile.contact, True)
    results, support = compare_playback(original, playback, section, web, native, ordinary, areas, rate)
    for lane, row in results.items():
        print(lane, row['status'], row['peak_skin']['skin_m'], row['peak_joint']['joint_m'], flush=True)
    expected_keys = sorted(sampler_times(source_clip))
    same = sum(np.array_equal(native[i], stock[j]) for i, j in
               zip(np.searchsorted(queries, expected_keys), np.searchsorted(base['times'], expected_keys)))
    for ref in tools + [parent]:
        verify_file(ref, ROOT)
    for ref in (digest, request, native_pin, web_pin):
        verify_file(ref, dest)
    for ref in (digest, ordinary_request, ordinary_pin):
        verify_file(ref, baseline)
    verify_file(record['stock']['evaluated'], curve)
    report = dict(**meta, curve=parent, original_stock_status=record['stock']['status'],
                  original_stock_failures=record['stock']['failures'], stock_queries=len(times),
                  playback=digest, validator=fingerprint(validator, dest), inputs=request,
                  browser=fingerprint(dest / 'dense-browser.json', dest), blender=native_info,
                  web=web_pin, native=native_pin, fps=job['fps'], edits=edits, local_angle_target_rad=ANGLE_RAD,
                  ordinary=dict(directory=baseline.name, fps=FPS, inputs=ordinary_request, native=ordinary_pin,
                                blender=read(baseline / 'playback-native.json')), near_key_queries=len(neighbors),
                  vertices=section['vertices'], joints=len(section['joints']), queries=len(queries),
                  support_rate_hz=rate, support_ticks=trace['samples'], support=support,
                  sampler_times=len(expected_keys), identical_native_keys=same,
                  tolerance_m=LIMIT, comparisons=results, tools=tools)
    write(dest / 'playback.json', report)
    return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--curve', required=True)
    parser.add_argument('--curve-sha256', required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.run, args.variation, args.curve, args.curve_sha256))
