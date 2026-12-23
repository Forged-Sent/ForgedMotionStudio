"""Recheck an unapproved source action and its exact diagnostic in the real viewer.

Run after motion_clip_source_curve.py --support-clock. Supply independently
recorded source-curve.json and diagnostic.glb digests. All outputs are new.
The original Blender verdict is never replaced by the adapted action.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def capture_native(dest, digest):
    """Record native vertices by index and joint heads, before any comparison."""
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from carry_native import positions
    from hand_grip_motion_native import checked

    raw = (dest / 'dense-input.json').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Changed native dense plan')
    job = json.loads(raw)
    lane = 'playback' if 'playback' in job else 'mpfb'
    plan = job[lane]
    folder = dest if lane == 'playback' else dest.parent.parent / job['review'] / dest.name
    filename = 'playback.glb' if lane == 'playback' else 'diagnostic.glb'
    checked(folder, filename, job['sha256'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = job['fps']
    bpy.ops.import_scene.gltf(filepath=str(folder / filename), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    if mesh.find_armature() != rig or sorted(rig.pose.bones.keys()) != plan['joints']:
        raise ValueError('Changed native rig')
    with (dest / f'{lane}-native.f32').open('xb') as stream:
        for t in plan['times']:
            frame = t * job['fps']
            scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
            graph = bpy.context.evaluated_depsgraph_get()
            xyz = positions(mesh.evaluated_get(graph))
            arm = rig.evaluated_get(graph)
            heads = np.asarray([arm.matrix_world @ arm.pose.bones[n].head for n in plan['joints']])
            if xyz.shape != (plan['vertices'], 3):
                raise ValueError('Changed native vertex count')
            stream.write(np.vstack((xyz, heads[:, (0, 2, 1)] * [1., 1., -1.])).astype('<f4').tobytes())
    with (dest / f'{lane}-native.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(inputs_sha256=digest, blender=bpy.app.version_string,
                       build=bpy.app.build_hash.decode()), stream)


def mapped(path, plan, expected=None):
    from squat_portable import require

    shape = (len(plan['times']), plan['vertices'] + len(plan['joints']), 3)
    require(path.stat().st_size == 4 * math.prod(shape), 'Incorrect dense buffer length')
    values = np.memmap(path, mode='r', dtype='<f4', shape=shape)
    digest = sha256(values).hexdigest()
    require(expected is None or expected == digest, 'Changed dense buffer')
    return values, dict(path=path.name, sha256=digest)


def error(a, b, n, names, time):
    # Also used inside factory Blender, which has NumPy but no SciPy.
    from hand_capabilities_validate import POSITION_TOLERANCE_M

    delta = np.linalg.norm(a.astype(float) - b, axis=1)
    if delta.shape != (n + len(names),) or not np.isfinite(delta).all():
        raise ValueError('Incomplete or nonfinite dense measurement')
    vertex, joint = int(delta[:n].argmax()), int(delta[n:].argmax())
    skin_m, joint_m = float(delta[vertex]), float(delta[n+joint])
    return dict(time=time, skin_m=skin_m, worst_vertex=vertex, joint_m=joint_m, worst_joint=names[joint],
                passed=max(skin_m, joint_m) < POSITION_TOLERANCE_M)


def summary(rows):
    failures = sum(not row['passed'] for row in rows)
    return dict(status='FAIL' if failures else 'PASS', failures=failures,
                peak_skin=max(rows, key=lambda s: s['skin_m']), peak_joint=max(rows, key=lambda s: s['joint_m']),
                samples=rows)


def compare(plan, model, browser, native, stock=None):
    from hand_capabilities_validate import Clip, body
    from motion_clip_shapes import Playback
    from motion_clip_source_native import component_prediction

    clip, skin = Clip(*model), body(*model)
    playback = Playback(clip, skin)
    n, names = plan['vertices'], plan['joints']
    rows = dict(browser_cpu=[], native_cpu=[], browser_native=[])
    if stock is not None:
        rows.update(stock_cpu=[], stock_browser=[], stock_component=[])
    # Keep the independent component-linear prediction out of all reference
    # comparisons. Its only use is to explain the stock import discrepancy.
    times = plan['times']
    for start in range(0, len(times), 64):
        block = times[start:start+64]
        if stock is not None:
            probes = [dict(time=t, vertices=n, joints=names) for t in block]
            raw = component_prediction(*model, dict(clip=plan['clip'], samples=probes))
            predicted = np.frombuffer(raw, '<f4').reshape(len(block), n + len(names), 3)
        for j, t in enumerate(block):
            i = start + j
            world = clip.world(t)
            xyz = playback.posed(world, t).astype('<f4')
            heads = [np.asarray(world[clip.by_name[name]])[:3, 3] for name in names]
            cpu = np.vstack((xyz, heads))
            rows['browser_cpu'].append(error(browser[i], cpu, n, names, t))
            rows['native_cpu'].append(error(native[i], cpu, n, names, t))
            rows['browser_native'].append(error(browser[i], native[i], n, names, t))
            if stock is not None:
                rows['stock_cpu'].append(error(stock[i], cpu, n, names, t))
                rows['stock_browser'].append(error(stock[i], browser[i], n, names, t))
                rows['stock_component'].append(error(stock[i], predicted[j], n, names, t))
    return {label: summary(group) for label, group in rows.items()}


def plan(model, times, count):
    from hand_capabilities_validate import Clip, body
    from squat_portable import require

    clip, skin = Clip(*model), body(*model)
    names = sorted(skin['names'])
    animation, = model[0]['animations']
    require(len(names) == len(set(names)) == count and times == sorted(set(times)) and
            times[0] == 0 and abs(times[-1] - clip.duration) < 1e-6 and
            all(math.isfinite(t) for t in times), 'Unexpected diagnostic skin or clock')
    return dict(clip=animation['name'], duration=clip.duration, times=times, joints=names,
                vertices=len(skin['attributes']['POSITION']))


def boundary_probes(duration, rate, fps):
    """Both outside intervals at support rate, including the sub-key midpoints."""
    end = round(duration * rate)
    span = rate // fps
    if rate % fps or span < 2 or end <= 2*span or abs(duration - end / rate) >= 1e-6:
        raise ValueError('Invalid boundary clock')
    return {tick / rate for i in range(span + 1) for tick in (i, end - i)}


def driver_probes(model, rate):
    """A separate morph clock also needs the reversals and both adjacent arcs."""
    from heatsy_gltf import accessor
    from motion_clip_shapes import separate_clock

    g, b = model
    action, = g['animations']
    weights = [c for c in action['channels'] if c['target']['path'] == 'weights']
    if not weights or not separate_clock(action):
        return set()
    base, = {action['samplers'][c['sampler']]['input'] for c in action['channels'] if c not in weights}
    keys = accessor(g, b, base)[:, 0].astype(float)
    times = accessor(g, b, action['samplers'][weights[0]['sampler']]['input'])[:, 0].astype(float)
    probes = set()
    for t in set(times) - set(keys):
        i = np.searchsorted(keys, t)
        if not 0 < i < len(keys):
            raise ValueError('Morph key outside authored motion')
        a, btime = keys[i-1:i+1]
        probes.update([a, (a+t)/2, t, (t+btime)/2, btime])
        probes.update(tick/rate for tick in range(math.ceil(a*rate), math.floor(btime*rate)+1))
    return probes


def check_browser(browser, job, digest, *, lanes=('source', 'mpfb')):
    from squat_portable import fields, require

    fields(browser, inputs_sha256=digest, errors=[])
    if job.get('schema') == 'fms-wrist-parity/1':
        from motion_clip_wrist import EXPORTS, FIT_SHA, PARENTS
        key = job['variation']
        require(key in EXPORTS and lanes == ('mpfb',) and 'source' not in job and 'playback' not in job,
                'Unexpected wrist comparison')
        fields(job, sha256=EXPORTS[key], parent_sha256=PARENTS[key], wrist_fit_sha256=FIT_SHA)
        fields(browser, study_sha256=job['study_sha256'])
    expected = {}
    for lane in lanes:
        info, section = browser[lane], job[lane]
        fields(info, source=lane == 'source', playback=lane == 'playback',
               source_sha256=job['source_sha256'], motion_sha256=job['motion_sha256'],
               **{k: section[k] for k in ('clip', 'duration', 'vertices', 'joints')})
        rows = info['measurements']
        require(len(rows) == 2, 'Missing dense viewport')
        for width, row in zip((320, 960), rows, strict=True):
            fields(row, width=width, count=len(section['times']), sha256=rows[0]['sha256'])
            for phase, time in job['views'].items():
                views = ('front', 'side', 'rear', 'right') if job.get('schema') == 'fms-knee-parity/1' else (
                    'front', 'side', 'right')
                if job.get('schema') == 'fms-wrist-parity/1':
                    views = ('front', 'side', 'rear', 'left', 'right')
                for view in views:
                    expected[f'capture/{lane}-{view}-{phase}-{width}.png'] = time
    shots = browser['screenshots']
    require(len(shots) == len(expected) and {r['path']: r['time'] for r in shots} == expected,
            'Incomplete dense comparison views')


def run():
    from add_exercise import folder
    from animation_recipe import ROOT, fingerprint, verify_file
    from hand_capabilities_validate import Clip
    from heatsy_gltf import load
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_geometry import SLIP_SUBSTEPS
    from motion_clip_review import BLENDER, LIMIT, TOOLS, check_source, read
    from motion_clip_source_curve import sampler_times, support_times
    from motion_clips import FPS, PROFILES, open_pack, write
    from squat_portable import fields, require

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--review', required=True)
    parser.add_argument('--glb-sha256', required=True)
    parser.add_argument('--curve', required=True)
    parser.add_argument('--curve-sha256', required=True)
    args = parser.parse_args()
    key = args.variation
    dest, review, curve = [folder(name, key) for name in (args.run, args.review, args.curve)]
    profile = PROFILES[key]
    tools = [fingerprint(ROOT / name) for name in (*TOOLS, 'studio/motion_clip_source_native.py',
             'studio/motion_clip_source_curve.py', 'studio/motion_clip_dense.py', 'studio/motion_clip_dense.mjs')]
    glb, report = review / 'diagnostic.glb', curve / 'source-curve.json'
    inputs = [fingerprint(glb), fingerprint(report)]
    fields(inputs[0], sha256=args.glb_sha256)
    fields(inputs[1], sha256=args.curve_sha256)
    target = load(glb)
    source = read(review / 'source.json')
    check_source(source, profile)
    source_pin = fingerprint(review / 'source.json', review)
    meta = target[0]['asset']['extras']['diagnostic']
    fields(meta, variation=key, source_clip=profile.clip, public_ready=False, movement_approved=False,
           motion_sha256=source['normalized']['sha256'], source_sha256=profile.pack.sha256,
           source_receipt_sha256=source_pin['sha256'], notice_sha256=source['notice']['sha256'])
    verify_file(source['normalized'], review)
    g, b, _ = open_pack(profile.pack)
    original = dict(g, animations=[g['animations'][source['index']]]), b
    require(load(curve / 'original.glb') == original, 'Changed original selection')
    record = read(report)
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    trace = source['evidence']['patch_slip']
    fields(record, schema='fms-source-curve/2', variation=key, clip=profile.clip, tolerance_m=LIMIT,
           source=source_pin, pack=source['source'], notice=source['notice'], support_clock_hz=rate,
           support_ticks=trace['samples'], animation_sha256=source['animation_sha256'],
           movement_approved=False, public_ready=False, eligible_for_assessment=False)
    for tool in record['tools']:
        verify_file(tool, ROOT)
    for field, path in [('source','source.json'), ('inputs','curve-input.json'), ('curves','curves.json'),
                        ('scene','source-curve.blend'), ('validator','original.glb.gltf.json')]:
        fields(record[field], path=path)
        verify_file(record[field], curve)
    probes = sorted(r['time_s'] for r in source['samples'] + source['holdouts'])
    clip = Clip(*original)
    times = sorted(sampler_times(clip).union(support_times(probes, clip.duration, trace, rate)))
    source_plan = plan(original, times, 66)
    fields(read(curve / 'curve-input.json'), times=times, fps=FPS, joints=source_plan['joints'],
           glb_sha256=fingerprint(curve / 'original.glb')['sha256'])
    fields(record, exact_queries=len(times), vertices=source_plan['vertices'], joints=66,
           unchanged_sampler_times=len(sampler_times(clip)))
    fields(read(curve / 'original.glb.gltf.json'), status='PASS', glb_sha256=fingerprint(curve / 'original.glb')['sha256'])
    fields(read(review / 'diagnostic.glb.gltf.json'), status='PASS', glb_sha256=args.glb_sha256)
    stock_rows = record['stock']['samples']
    require([s['time'] for s in stock_rows] == times, 'Stock probes differ')
    by_time = {s['time']: s for s in stock_rows}
    def peak(clock):
        return max(clock, key=lambda t: by_time[t]['skin_m'])

    views = dict(grid=peak(probes), dense=peak(times))
    boundary = set()
    if profile.constraint == 'stationary-palm-toe':
        boundary = boundary_probes(clip.duration, rate, FPS)
        require(boundary.issubset(times), 'Missing source boundary probes')
        midpoint = rate // (2 * FPS)
        views.update(launch=(midpoint-1) / rate, brake=(round(clip.duration * rate)-midpoint+1) / rate)
    target_plan = plan(target, sorted(set(probes).union(views.values(), boundary, driver_probes(target, rate))), 163)
    fields(target_plan, clip=key)
    job = dict(review=args.review, variation=key, sha256=args.glb_sha256, fps=FPS, views=views,
               motion_sha256=meta['motion_sha256'], source_sha256=profile.pack.sha256,
               source=source_plan, mpfb=target_plan)
    dest.mkdir(parents=True)
    write(dest / 'dense-input.json', job)
    request = fingerprint(dest / 'dense-input.json', dest)
    tail = [str(dest), request['sha256']]
    subprocess.run(['node', 'studio/motion_clip_dense.mjs', *tail], cwd=ROOT, check=True, timeout=600)
    browser = read(dest / 'dense-browser.json')
    check_browser(browser, job, request['sha256'])
    for shot in browser['screenshots']:
        verify_file(dict(path=shot['path'], sha256=shot['sha256']), dest)
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                    '-P', str(Path(__file__).resolve()), '--', *tail], cwd=ROOT, check=True, timeout=600)
    fields(read(dest / 'mpfb-native.json'), inputs_sha256=request['sha256'])
    results = {}
    for lane, model in [('source', original), ('mpfb', target)]:
        section = job[lane]
        web, web_pin = mapped(dest / (lane + '.f32'), section, browser[lane]['measurements'][0]['sha256'])
        if lane == 'source':
            for label in ('stock', 'reopened'):
                fields(record[label]['evaluated'], path=label + '.f32')
            stock, _ = mapped(curve / 'stock.f32', section, record['stock']['evaluated']['sha256'])
            native, native_pin = mapped(curve / 'reopened.f32', section, record['reopened']['evaluated']['sha256'])
        else:
            stock = None
            native, native_pin = mapped(dest / 'mpfb-native.f32', section)
        rows = compare(section, model, web, native, stock)
        if lane == 'source':
            for label, result in [('stock','stock_cpu'), ('reopened','native_cpu')]:
                fields(record[label], status=rows[result]['status'], failures=rows[result]['failures'])
                for before, after in zip(record[label]['samples'], rows[result]['samples'], strict=True):
                    fields(before, time=after['time'], indexed_m=after['skin_m'], joint_m=after['joint_m'],
                           worst_vertex=after['worst_vertex'], worst_joint=after['worst_joint'], passed=after['passed'])
        for pair, row in rows.items():
            print(lane, pair, row['status'], row['failures'], '/', len(section['times']),
                  row['peak_skin']['skin_m'], row['peak_joint']['joint_m'], flush=True)
        results[lane] = dict(browser=web_pin, native=native_pin, **rows)
    verify_file(request, dest)
    for ref in inputs + tools:
        verify_file(ref, ROOT)
    write(dest / 'dense.json', dict(schema='fms-motion-dense/1', variation=key, tolerance_m=LIMIT,
          engineering='BLOCKED', movement_approved=False, public_ready=False, eligible_for_assessment=False,
          review=inputs[0], curve=inputs[1], tools=tools, inputs=request, source_native='reopened',
          browser=fingerprint(dest / 'dense-browser.json', dest),
          mpfb_native=fingerprint(dest / 'mpfb-native.json', dest), **results))
    return 2


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        path, digest = sys.argv[sys.argv.index('--') + 1:]
        capture_native(Path(path), digest)
    else:
        sys.exit(run())
