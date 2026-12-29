"""Compare stock Blender source playback with a key-preserving local action.

Run `python studio/motion_clip_source_curve.py <fresh-run> <variation>`.
Add `--support-clock` to compare every material-contact tick and each exact
float32 sampler timestamp as well. See motion_clip_dense.py for viewer replay.
The corrected .blend is a separate, private diagnostic. The GLB and the
original import gate are untouched. Exit 2 denotes a diagnostic, even when
the reopened scene passes its own sampled position checks.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def rotation_handles(start, end):
    """Cubic controls in the imported, shortest-path quaternion basis.

    Blender normalizes four scalar curves. A Hermite cubic with SLERP
    endpoint derivatives has a fifth-order angular error after normalization.
    A symmetric radial derivative of -theta²/10 at the start and +theta²/10
    at the end cancels that term without changing either endpoint direction
    or angular speed. The remaining approximation still needs a skin test.
    """
    pair = np.asarray([start, end], dtype=float)
    if pair.shape != (2, 4) or not np.isfinite(pair).all():
        raise ValueError('Expected two finite quaternions')
    norms = np.linalg.norm(pair, axis=1)
    if np.max(abs(norms - 1.)) > 1e-5:
        raise ValueError('Non-unit rotation key')
    unit = pair / norms[:, None]
    cosine = float(unit[0] @ unit[1])
    if cosine < 0:
        raise ValueError('Expected sign-continuous imported quaternions')
    if cosine > .9995:  # qa_glb.q_slerp also uses normalized linear interpolation here.
        return None
    theta = math.acos(cosine)
    tangent = theta / math.sin(theta)
    radial = theta * theta / 10.
    return pair + norms[:, None] * (tangent * (unit[::-1] - cosine * unit) - radial * unit) / 3.


def curve_keys(rig):
    """Fingerprint *all* imported key coordinates, including translation and scale."""
    action = rig.animation_data.action
    if len(action.slots) != 1 or rig.animation_data.action_slot != action.slots[0]:
        raise ValueError('Expected one active source action slot')
    keys = sorted((f.data_path, f.array_index, [tuple(p.co) for p in f.keyframe_points])
                  for f in action.fcurves)
    return dict(sha256=sha256(json.dumps(keys, allow_nan=False).encode()).hexdigest(),
                curves=len(keys), scalar_keys=sum(len(row[2]) for row in keys))


def adapt_curves(rig, clip, fps):
    """Fit only LINEAR rotation intervals after the stock glTF basis conversion."""
    original = curve_keys(rig)
    curves = rig.animation_data.action.fcurves
    intervals = []
    for bone in rig.pose.bones:
        times, _, mode = clip.tracks[clip.by_name[bone.name]]['rotation']
        path = bone.path_from_id('rotation_quaternion')
        group = [curves.find(path, index=i) for i in range(4)]
        clock = np.asarray(times, dtype=np.float32) * fps
        expected = {'LINEAR': 'LINEAR', 'STEP': 'CONSTANT'}[mode]
        if (bone.rotation_mode != 'QUATERNION' or any(
                not curve or curve.mute or curve.modifiers or
                not np.array_equal([p.co.x for p in curve.keyframe_points], clock) or
                any(p.interpolation != expected for p in curve.keyframe_points) for curve in group)):
            raise ValueError(f'Unexpected rotation curves on {bone.name}')
        if mode == 'STEP':
            continue
        values = np.array([[p.co.y for p in c.keyframe_points] for c in group]).T
        controls = [rotation_handles(a, b) for a, b in zip(values, values[1:])]
        if all(ctrl is None for ctrl in controls):
            continue
        # Free both sides before writing any handle. Leaving an opposite
        # auto handle lets Blender move a fitted tangent in curve.update().
        for curve in group:
            for point in curve.keyframe_points:
                point.handle_left_type = point.handle_right_type = 'FREE'
        for j, ctrl in enumerate(controls):
            if ctrl is None:
                continue
            intervals.append([bone.name, j])
            for axis, curve in enumerate(group):
                a, b = curve.keyframe_points[j:j+2]
                third = (b.co.x - a.co.x) / 3.
                a.interpolation = 'BEZIER'
                a.handle_right = a.co.x + third, ctrl[0, axis]
                b.handle_left = b.co.x - third, ctrl[1, axis]
        for curve in group:
            curve.update()
    if curve_keys(rig) != original:
        raise ValueError('Changed imported keys')
    return intervals


def blender(folder, digest):
    import bpy

    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'pipeline')]
    from carry_native import positions
    from hand_grip_motion_native import checked
    from heatsy_gltf import load
    from qa_glb import Clip

    raw = (folder / 'curve-input.json').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Changed source curve inputs')
    job = json.loads(raw)
    checked(folder, 'original.glb', job['glb_sha256'])
    path = folder / 'original.glb'
    clip = Clip(*load(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = job['fps']
    scene.frame_start, scene.frame_end = 0, round(clip.duration * job['fps'])
    bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)

    def capture(label):
        scene = bpy.context.scene
        rig, = [o for o in scene.objects if o.type == 'ARMATURE']
        mesh, = [o for o in scene.objects if o.type == 'MESH']
        names = sorted(rig.pose.bones.keys())
        if names != job['joints'] or mesh.find_armature() != rig or scene.render.fps != job['fps']:
            raise ValueError('Changed native source rig or clock')
        with (folder / f'{label}.f32').open('xb') as stream:
            for time in job['times']:
                frame = time * job['fps']
                scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
                xyz = positions(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                heads = np.array([rig.matrix_world @ rig.pose.bones[n].head for n in names])
                heads = heads[:, (0, 2, 1)] * [1., 1., -1.]
                stream.write(np.vstack((xyz, heads)).astype('<f4').tobytes())
        return rig

    rig = capture('stock')
    before = curve_keys(rig)
    changed = adapt_curves(rig, clip, job['fps'])
    scene.frame_set(0)
    saved = folder / 'source-curve.blend'
    if saved.exists():
        raise FileExistsError(saved)
    if ('FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True) or
            'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False, use_scripts=False)):
        raise ValueError('Could not save and reopen source action')
    if curve_keys(capture('reopened')) != before:
        raise ValueError('Reopened action changed key coordinates')
    with (folder / 'curves.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(imported_keys=before, intervals=changed, blender=bpy.app.version_string,
                       build=bpy.app.build_hash.decode()), stream, allow_nan=False)


def compare(folder, clip, skin, times):
    """Decode the untouched source independently of both Blender evaluations."""
    from scipy.spatial import cKDTree
    from hand_capabilities_validate import posed_vertices
    from motion_clip_review import LIMIT
    from motion_clips import FPS
    from animation_recipe import fingerprint

    n, names = len(skin['attributes']['POSITION']), sorted(skin['names'])
    if not times or not all(math.isfinite(t) and 0 <= t <= clip.duration + 1e-6 for t in times) or any(
            a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Invalid native evaluation clock')
    results = {}
    poses = {}
    for label in ('stock', 'reopened'):
        file = folder / f'{label}.f32'
        shape = (len(times), n + len(names), 3)
        if file.stat().st_size != 4 * math.prod(shape):
            raise ValueError('Wrong native evaluation length')
        poses[label] = np.memmap(file, dtype='<f4', mode='r', shape=shape)
        if not np.isfinite(poses[label]).all():
            raise ValueError('Nonfinite native evaluation')
        results[label] = dict(evaluated=fingerprint(file, folder), samples=[])
    keys = sampler_times(clip)
    for index, time in enumerate(times):
        # Both registered sources have every animated rotation keyed at
        # the nominal FPS, with a one-frame hold before the first key.
        if ((time in keys or abs(time * FPS - round(time * FPS)) < 1e-6) and
                not np.array_equal(poses['stock'][index], poses['reopened'][index])):
            raise ValueError('Changed native pose at a source frame')
        world = clip.world(time)
        target = posed_vertices(skin, world).astype('<f4')
        joints = np.array([np.asarray(world[clip.by_name[name]])[:3, 3] for name in names])
        target_tree = cKDTree(target)
        for label, frames in poses.items():
            actual = frames[index, :n]
            surface = float(max(target_tree.query(actual)[0].max(), cKDTree(actual).query(target)[0].max()))
            # The pinned, single-primitive sources import unmerged in accessor
            # order. Swapping two rows can leave both nearest distances zero.
            indexed = np.linalg.norm(actual.astype(float) - target, axis=1)
            worst = int(indexed.argmax())
            errors = np.linalg.norm(frames[index, n:] - joints, axis=1)
            joint = float(errors.max())
            results[label]['samples'].append(dict(time=time, skin_m=surface, joint_m=joint,
                                                  indexed_m=float(indexed[worst]), worst_vertex=worst,
                                                  failed_vertices=int(np.count_nonzero(indexed >= LIMIT)),
                                                  worst_joint=names[int(errors.argmax())],
                                                  passed=max(surface, joint, float(indexed[worst])) < LIMIT))
    for row in results.values():
        samples = row['samples']
        failures = sum(not s['passed'] for s in samples)
        row.update(status='FAIL' if failures else 'PASS', failures=failures,
                   max_indexed_m=max(s['indexed_m'] for s in samples),
                   max_skin_m=max(s['skin_m'] for s in samples), max_joint_m=max(s['joint_m'] for s in samples))
    return results


def sampler_times(clip):
    """Original accessor seconds, without rounding onto the nominal FPS grid."""
    return {t for tracks in clip.tracks.values() for times, _, _ in tracks.values() for t in times}


def support_times(probes, duration, trace, rate):
    """Require the complete contact clock to include every existing probe."""
    count = round(duration * rate) + 1
    if (type(trace['rate_hz']) is not int or trace['rate_hz'] != rate or
            type(trace['samples']) is not int or trace['samples'] != count or
            abs((count - 1) / rate - duration) >= 1e-6):
        raise ValueError('Mismatched support clock')
    times = [i / rate for i in range(count)]
    # Adding a quarter step to the previous sample can differ by one ULP
    # from direct integer division. Retain both exact float64 queries.
    indices = [round(t * rate) for t in probes]
    if (not probes or len(set(indices)) != len(probes) or
            any(i < 0 or i >= count or abs(t - times[i]) > math.ulp(times[i])
                for t, i in zip(probes, indices, strict=True))):
        raise ValueError('Support clock omits original probes or repeats a time')
    return sorted(set(times).union(probes))


def run():
    from add_exercise import folder
    from animation_recipe import ROOT, fingerprint
    from heatsy_gltf import load, save
    from motion_clip_build import SUBDIVISIONS, measure_source
    from motion_clip_geometry import SLIP_SUBSTEPS, Clip, body
    from motion_clip_review import BLENDER, LIMIT, read
    from motion_clip_source_native import TOOLS
    from motion_clips import FPS, PROFILES, open_pack, write
    from squat_portable import fields, require

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--support-clock', action='store_true')
    args = parser.parse_args()
    dest = folder(args.run, args.variation)
    tools = [fingerprint(Path(__file__))] + [fingerprint(ROOT / path) for path in TOOLS]
    _, _, _, rows, _, holdouts, _ = measure_source(dest)
    times = sorted(r['time_s'] for r in [*rows, *holdouts.values()])
    source = read(dest / 'source.json')
    profile = PROFILES[args.variation]
    g, b, _ = open_pack(profile.pack)
    original = dict(g, animations=[g['animations'][source['index']]])
    fields(original['animations'][0], name=profile.clip)
    glb = dest / 'original.glb'
    save(glb, original, b)
    require(load(glb) == (original, b), 'Selected source changed')
    subprocess.run(['node', 'studio/validate_gltf.mjs', str(glb.relative_to(ROOT))],
                   cwd=ROOT, check=True, timeout=120)
    validator = dest / 'original.glb.gltf.json'
    digest = fingerprint(glb)['sha256']
    fields(read(validator), status='PASS', glb_sha256=digest)
    clip, skin = Clip(original, b), body(original, b)
    frames = round(clip.duration * FPS) + 1
    require(times[0] == 0 and abs(times[-1] - clip.duration) < 1e-6 and
            {i / FPS for i in range(frames)} <= set(times) and len(times) == len(set(times)) and holdouts,
            'Missing source samples')
    if args.support_clock:
        rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
        times = support_times(times, clip.duration, source['evidence']['patch_slip'], rate)
        times = sorted(sampler_times(clip).union(times))
    inputs = dest / 'curve-input.json'
    write(inputs, dict(glb_sha256=digest, fps=FPS, joints=sorted(skin['names']), times=times))
    job = fingerprint(inputs, dest)
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                    '-P', str(Path(__file__).resolve()), '--', str(dest), job['sha256']],
                   cwd=ROOT, check=True, timeout=600)
    results = compare(dest, clip, skin, times)
    fields(fingerprint(glb), sha256=digest)
    fields(fingerprint(inputs, dest), **job)
    for record in tools:
        fields(fingerprint(ROOT / record['path']), **record)
    curves = read(dest / 'curves.json')
    report = dict(schema='fms-source-curve/2', variation=args.variation, clip=profile.clip, inputs=job,
                  pack=source['source'], notice=source['notice'], animation_sha256=source['animation_sha256'],
                  source=fingerprint(dest / 'source.json', dest), validator=fingerprint(validator, dest),
                  scene=fingerprint(dest / 'source-curve.blend', dest), curves=fingerprint(dest / 'curves.json', dest),
                  tolerance_m=LIMIT, vertices=len(skin['attributes']['POSITION']), joints=len(skin['names']),
                  unchanged_frames=frames, unchanged_sampler_times=len(sampler_times(clip).intersection(times)),
                  changed_intervals=len(curves['intervals']),
                  movement_approved=False, public_ready=False,
                  eligible_for_assessment=False, tools=tools, **results)
    if args.support_clock:
        report.update(support_clock_hz=rate, support_ticks=source['evidence']['patch_slip']['samples'],
                      exact_queries=len(times))
    write(dest / 'source-curve.json', report)
    for name, row in results.items():
        print(name, row['status'], row['failures'], '/', len(times), 'failed, max m',
              row['max_skin_m'], row['max_joint_m'])
    return 2


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        path, digest = sys.argv[sys.argv.index('--') + 1:]
        blender(Path(path), digest)
    else:
        sys.exit(run())
