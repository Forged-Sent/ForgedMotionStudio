"""Save a review scene with the checked playback clock already set.

The original-source verdict is independent. The scene must reproduce every
float32 skin position and joint head from the high-rate factory import after
a file reopen. No drivers or scripts are installed in the scene.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def diagnostic_keys(rig, shapes, get_bag):
    """The shape driver and the armature share an action, each in its own slot."""
    body, morph = rig.animation_data, shapes.animation_data
    action = body.action
    if (not action or morph.action != action or len(action.slots) != 2 or
            not body.action_slot or not morph.action_slot or body.action_slot == morph.action_slot):
        raise ValueError('Expected separate body and shape slots on one action')

    def snapshot(slot):
        bag = get_bag(action, slot)
        if not bag or not bag.fcurves:
            raise ValueError('Missing diagnostic curves')
        keys = sorted((f.data_path, f.array_index, [(tuple(p.co), p.interpolation) for p in f.keyframe_points])
                      for f in bag.fcurves)
        if any(not row[2] for row in keys):
            raise ValueError('Empty diagnostic curve')
        return dict(slot=slot.identifier, curves=len(keys), scalar_keys=sum(len(row[2]) for row in keys),
                    sha256=sha256(json.dumps(keys, allow_nan=False).encode()).hexdigest())

    return dict(body=snapshot(body.action_slot), shapes=snapshot(morph.action_slot))


def reopen(dest, digest):
    import bpy
    from mathutils import Vector
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from carry_native import positions
    from hand_grip_motion_native import checked
    from motion_clip_source_curve import curve_keys

    def checked_job(path, expected):
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError('Changed playback scene plan')
        return json.loads(raw)

    job = checked_job(dest / 'scene-input.json', digest)
    parent = dest.parent.parent / job['run'] / dest.name
    diagnostic = job.get('diagnostic', False)
    data = checked_job((dest if diagnostic else parent) / 'dense-input.json', job['inputs'])
    plan = data['mpfb' if diagnostic else 'playback']
    filename = 'diagnostic.glb' if diagnostic else 'playback.glb'
    if data['sha256'] != job['glb'] or data['review'] != job['run'] or data['variation'] != dest.name:
        raise ValueError('Wrong playback model or source')
    checked(parent, filename, job['glb'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    fps = data['fps']
    scene.render.fps, scene.render.fps_base = fps, 1.
    scene.frame_start, scene.frame_end = 0, round(fps * plan['duration'])
    scene.sync_mode = 'FRAME_DROP'
    bpy.ops.import_scene.gltf(filepath=str(parent / filename), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    scene.name = ('Blocked MPFB diagnostic - ' if diagnostic else 'Unapproved playback copy - ') + plan['clip']
    scene['source_sha256'] = data['source_sha256']
    scene['playback_sha256'] = job['glb']
    scene['movement_approved'] = scene['public_ready'] = False
    scene.frame_set(0)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']

    def curves(armature):
        if not diagnostic:
            return curve_keys(armature)
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
        obj, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        return diagnostic_keys(armature, obj.data.shape_keys, action_get_channelbag_for_slot)

    before = curves(rig)
    # Frame the whole sweep and leave the armature available for inspection.
    lower, upper = np.array(job['bounds'])
    x, y, z = (upper + lower) / 2
    side = (upper-lower)[2] > (upper-lower)[1]
    look = Vector((-1., 0., -.1) if side else (0., 1., -.1))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.overlay.show_overlays = False
                view = space.region_3d
                view.view_perspective = 'ORTHO'
                view.view_location = (x, -z, y)
                view.view_distance = max(upper-lower) * 1.6
                view.view_rotation = look.to_track_quat('-Z', 'Y')
    path = dest / ('diagnostic.blend' if diagnostic else 'playback.blend')
    if (path.exists() or 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
            or 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)):
        raise ValueError('Could not create a fresh playback scene')
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    names = plan['joints']
    if (mesh.find_armature() != rig or sorted(rig.pose.bones.keys()) != names or curves(rig) != before
            or scene.render.fps != fps or scene.render.fps_base != 1 or scene.frame_start != 0
            or scene.frame_end != round(fps * plan['duration']) or scene.frame_current != 0
            or scene['playback_sha256'] != job['glb'] or scene['movement_approved'] or scene['public_ready']):
        raise ValueError('Reopened rig, keys, timebase or review state changed')
    result = sha256()
    for t in plan['times']:
        frame = t * fps
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        graph = bpy.context.evaluated_depsgraph_get()
        xyz = positions(mesh.evaluated_get(graph))
        arm = rig.evaluated_get(graph)
        heads = np.asarray([arm.matrix_world @ arm.pose.bones[n].head for n in names])
        if xyz.shape != (plan['vertices'], 3):
            raise ValueError('Reopened vertex count differs')
        result.update(np.vstack((xyz, heads[:, (0, 2, 1)] * [1., 1., -1.])).astype('<f4').tobytes())
    if result.hexdigest() != job['native']:
        raise ValueError('Reopened coordinates differ from the measured import')
    with (dest / 'reopened.json').open('x', encoding='utf-8') as f:
        json.dump(dict(input_sha256=digest, blender=bpy.app.version_string, build=bpy.app.build_hash.decode(),
                       fps=fps, end_frame=scene.frame_end, keys=before, samples=len(plan['times']),
                       evaluated_sha256=result.hexdigest()), f, allow_nan=False)


def check_comparisons(results, times, limit):
    """Require the working clock to pass. Keep ordinary-clock failures visible."""
    from motion_clip_dense import summary
    from squat_portable import fields, require

    require(set(results) == {'ordinary_original', 'native_original', 'browser_original', 'copy_original',
                             'native_copy', 'browser_copy', 'browser_native'}, 'Missing playback comparisons')
    for key, group in results.items():
        rows = group['samples']
        require([r['time'] for r in rows] == times, 'Changed playback queries')
        for r in rows:
            errors = [r['skin_m'], r['joint_m']]
            require(all(type(x) in (float, int) and math.isfinite(x) and x >= 0 for x in errors),
                    'Bad playback distance')
            fields(r, passed=max(errors) < limit)
        fields(group, **summary(rows))
        if key != 'ordinary_original':
            fields(group, status='PASS')


def diagnostic_times(knots, duration, fps, bake_rate):
    """Probe both sides of every stored body and shape key near the snap window."""
    from squat_portable import require

    times = {0., duration}
    require(0 < fps < bake_rate and math.isfinite(duration) and duration > 0 and
            knots and min(knots) == 0 and max(knots) == duration, 'Incomplete diagnostic clock')
    for key in knots:
        require(math.isfinite(key) and 0 <= key <= duration, 'Invalid diagnostic key')
        for rate in (fps, bake_rate):
            for sign in (-1, 1):
                t = key + sign * .000099 / rate
                if 0 < t < duration:
                    times.add(t)
    return sorted(times)


def check_import(folder, job, model, fps):
    """Keep the byte digest and per-time maxima, not a second permanent skin cache."""
    from tempfile import TemporaryDirectory
    from hand_capabilities_validate import Clip, body
    from motion_clip_dense import error, summary
    from motion_clip_review import BLENDER, read
    from motion_clip_shapes import Playback
    from motion_clips import ROOT, OUTPUT, fingerprint, write
    from squat_portable import fields, require

    plan = job['mpfb']
    n, names = plan['vertices'], plan['joints']
    clip = Clip(*model)
    playback = Playback(clip, body(*model))
    rows, digest = [], sha256()
    lower, upper = np.full(3, np.inf), np.full(3, -np.inf)
    with TemporaryDirectory(dir=OUTPUT, prefix='clock-') as temp:
        scratch = Path(temp) / folder.name
        scratch.mkdir()
        request = scratch / 'dense-input.json'
        write(request, dict(job, fps=fps))
        pin = fingerprint(request)['sha256']
        subprocess.run([str(BLENDER), '-b', '--factory-startup', '--disable-autoexec', '-t', '3',
                        '--python-exit-code', '1', '-P', str(ROOT / 'studio/motion_clip_dense.py'),
                        '--', str(scratch), pin], cwd=ROOT, check=True, timeout=600)
        receipt = read(scratch / 'mpfb-native.json')
        fields(receipt, inputs_sha256=pin)
        fields(fingerprint(request), sha256=pin)
        size = (n + len(names)) * 12
        with (scratch / 'mpfb-native.f32').open('rb') as stream:
            for t in plan['times']:
                raw = stream.read(size)
                require(len(raw) == size, 'Missing native diagnostic frame')
                digest.update(raw)
                native = np.frombuffer(raw, dtype='<f4').reshape(-1, 3)
                lower = np.minimum(lower, native[:n].min(axis=0))
                upper = np.maximum(upper, native[:n].max(axis=0))
                world = clip.world(t)
                xyz = playback.posed(world, t).astype('<f4')
                cpu = np.vstack((xyz, [np.asarray(world[clip.by_name[k]])[:3, 3] for k in names]))
                rows.append(error(native, cpu, n, names, t))
            require(not stream.read(1), 'Extra native diagnostic frame')
    result = summary(rows)
    print(folder.name, fps, result['status'], result['failures'], '/', len(rows), 'peak m',
          result['peak_skin']['skin_m'], result['peak_joint']['joint_m'], flush=True)
    return dict(fps=fps, readback=receipt, evaluated_sha256=digest.hexdigest(),
                bounds=[lower.tolist(), upper.tolist()], **result)


def diagnostic_scene(args):
    """Reopen the exact MPFB export at bake rate, retaining ordinary import failures."""
    from add_exercise import folder
    from animation_recipe import ROOT, fingerprint, verify_file
    from hand_capabilities_validate import Clip, body
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_dense import plan
    from motion_clip_review import BLENDER, LIMIT, TOOLS, read
    from motion_clip_shapes import Playback
    from motion_clips import FPS, PROFILES, pinned_glb, write
    from squat_portable import fields, require

    parent, dest = (folder(run, args.key) for run in (args.review, args.run))
    profile = PROFILES[args.key]
    tools = [fingerprint(ROOT / path) for path in (*TOOLS, 'studio/motion_clip_dense.py',
             'studio/motion_clip_scene.py', 'studio/motion_clip_source_curve.py')]
    glb = parent / 'diagnostic.glb'
    model = pinned_glb(glb, args.sha256)[:2]
    clip = Clip(*model)
    meta = model[0]['asset']['extras']['diagnostic']
    fields(meta, variation=args.key, source_clip=profile.clip, source_sha256=profile.pack.sha256,
           generation_state='diagnostic', movement_approved=False, public_ready=False,
           motion_sha256=fingerprint(parent / 'motion.json')['sha256'],
           retarget_sha256=fingerprint(parent / 'retarget.json')['sha256'],
           source_receipt_sha256=fingerprint(parent / 'source.json')['sha256'])
    fields(read(parent / 'diagnostic.glb.gltf.json'), status='PASS', glb_sha256=args.sha256)
    playback = Playback(clip, body(*model))
    require(playback.values is not None, 'Expected the MPFB shape control')
    knots = {t for channels in clip.tracks.values() for times, _, _ in channels.values() for t in times}
    knots.update(map(float, playback.times))
    rate = FPS * SUBDIVISIONS
    times = diagnostic_times(knots, clip.duration, FPS, rate)
    data = dict(review=args.review, variation=args.key, sha256=args.sha256, fps=rate,
                source_sha256=profile.pack.sha256, motion_sha256=meta['motion_sha256'], mpfb=plan(model, times, 163))
    dest.mkdir(parents=True)
    write(dest / 'dense-input.json', data)
    inputs = fingerprint(dest / 'dense-input.json', dest)
    ordinary, native = [check_import(parent, data, model, fps) for fps in (FPS, rate)]
    fields(native['readback'], inputs_sha256=inputs['sha256'], build=ordinary['readback']['build'])
    request = dest / 'scene-input.json'
    write(request, dict(diagnostic=True, run=args.review, inputs=inputs['sha256'], glb=args.sha256,
                        native=native['evaluated_sha256'], bounds=native['bounds']))
    pin = fingerprint(request, dest)
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--disable-autoexec', '-t', '3',
                    '--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--', str(dest),
                    pin['sha256']], cwd=ROOT, check=True, timeout=600)
    result = read(dest / 'reopened.json')
    fields(result, input_sha256=pin['sha256'], samples=len(times), fps=rate,
           evaluated_sha256=native['evaluated_sha256'], build=native['readback']['build'])
    for ref in tools:
        verify_file(ref, ROOT)
    for ref in (inputs, pin):
        verify_file(ref, dest)
    fields(fingerprint(glb), sha256=args.sha256)
    write(dest / 'scene.json', dict(schema='fms-mpfb-scene/1', variation=args.key,
          glb=fingerprint(glb), inputs=inputs, request=pin, scene=fingerprint(dest / 'diagnostic.blend', dest),
          tools=tools, tolerance_m=LIMIT, engineering='BLOCKED', movement_approved=False, public_ready=False,
          eligible_for_assessment=False, knots=len(knots), ordinary=ordinary, native=native, readback=result))
    print(args.key, len(times), 'reopened diagnostic poses matched', result['evaluated_sha256'])
    return 2


def run(args):
    from add_exercise import folder
    from animation_recipe import ROOT, fingerprint, verify_file
    from motion_clip_build import SUBDIVISIONS
    from motion_clip_dense import mapped
    from motion_clip_playback import SCHEMA
    from motion_clip_review import BLENDER, LIMIT, read
    from motion_clips import FPS, PROFILES, write
    from squat_portable import fields, require

    parent, dest = folder(args.playback, args.key), folder(args.run, args.key)
    report = parent / 'playback.json'
    pin = fingerprint(report)
    fields(pin, sha256=args.sha256)
    proof = read(report)
    profile = PROFILES[args.key]
    fields(proof, schema=SCHEMA, variation=args.key, source_clip=profile.clip, source_sha256=profile.pack.sha256,
           public_ready=False, movement_approved=False, eligible_for_assessment=False, engineering='BLOCKED',
           fps=FPS*SUBDIVISIONS, tolerance_m=LIMIT)
    for ref in proof['tools'] + [proof['curve']]:
        verify_file(ref, ROOT)
    stock = read(ROOT / proof['curve']['path'])['stock']
    fields(proof, original_stock_status=stock['status'], original_stock_failures=stock['failures'])
    files = {'playback': 'playback.glb', 'inputs': 'dense-input.json', 'native': 'playback-native.f32',
             'web': 'playback.f32', 'browser': 'dense-browser.json', 'validator': 'playback.glb.gltf.json'}
    for tag, filename in files.items():
        fields(proof[tag], path=filename)
        verify_file(proof[tag], parent)
    data = read(parent / 'dense-input.json')
    fields(data, review=args.playback, variation=args.key, fps=proof['fps'], sha256=proof['playback']['sha256'])
    plan = data['playback']
    require(plan['times'] and len(plan['times']) == proof['queries'] and
            plan['times'] == sorted(set(plan['times'])), 'Invalid playback clock')
    check_comparisons(proof['comparisons'], plan['times'], LIMIT)
    frames, _ = mapped(parent / 'playback-native.f32', plan, proof['native']['sha256'])
    xyz = frames[:, :plan['vertices']]
    bounds = [op(xyz, axis=(0, 1)).tolist() for op in (np.min, np.max)]
    dest.mkdir(parents=True)
    job = dest / 'scene-input.json'
    write(job, dict(run=args.playback, inputs=proof['inputs']['sha256'], glb=proof['playback']['sha256'],
                    native=proof['native']['sha256'], bounds=bounds, report=pin))
    request, tool = fingerprint(job, dest), fingerprint(Path(__file__))
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--disable-autoexec', '-t', '3',
                    '--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--', str(dest),
                    request['sha256']], cwd=ROOT, check=True, timeout=600)
    verify_file(request, dest)
    verify_file(pin, ROOT)
    verify_file(tool, ROOT)
    result = read(dest / 'reopened.json')
    fields(result, input_sha256=request['sha256'], samples=proof['queries'], fps=proof['fps'],
           evaluated_sha256=proof['native']['sha256'], build=proof['blender']['build'])
    write(dest / 'scene.json', dict(schema='fms-playback-scene/1', variation=args.key,
          report=pin, inputs=request, scene=fingerprint(dest / 'playback.blend', dest),
          tools=[tool], engineering='BLOCKED', movement_approved=False, public_ready=False,
          eligible_for_assessment=False, original_stock_status=stock['status'], readback=result))
    print(args.key, result['samples'], 'reopened poses matched', result['evaluated_sha256'])
    return 2


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        path, digest = sys.argv[sys.argv.index('--') + 1:]
        reopen(Path(path), digest)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('run')
        parser.add_argument('key')
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--playback', help='Checked source playback run, supply playback.json SHA-256')
        mode.add_argument('--review', help='MPFB shape diagnostic run, supply diagnostic.glb SHA-256')
        parser.add_argument('--sha256', required=True)
        args = parser.parse_args()
        raise SystemExit(diagnostic_scene(args) if args.review else run(args))
