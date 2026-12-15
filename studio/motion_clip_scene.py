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
    data = checked_job(parent / 'dense-input.json', job['inputs'])
    plan = data['playback']
    checked(parent, 'playback.glb', job['glb'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    fps = data['fps']
    scene.render.fps, scene.render.fps_base = fps, 1.
    scene.frame_start, scene.frame_end = 0, round(fps * plan['duration'])
    scene.sync_mode = 'FRAME_DROP'
    bpy.ops.import_scene.gltf(filepath=str(parent / 'playback.glb'), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    scene.name = 'Unapproved playback copy - ' + plan['clip']
    scene['source_sha256'] = data['source_sha256']
    scene['playback_sha256'] = job['glb']
    scene['movement_approved'] = scene['public_ready'] = False
    scene.frame_set(0)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    before = curve_keys(rig)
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
    path = dest / 'playback.blend'
    if (path.exists() or 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
            or 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)):
        raise ValueError('Could not create a fresh playback scene')
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    names = plan['joints']
    if (mesh.find_armature() != rig or sorted(rig.pose.bones.keys()) != names or curve_keys(rig) != before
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
        parser.add_argument('--playback', required=True)
        parser.add_argument('--sha256', required=True)
        raise SystemExit(run(parser.parse_args()))
