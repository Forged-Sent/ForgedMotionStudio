"""Compare stock, directly sampled and timeline-driven Blender poses at 24 fps.

Run on a registered original action or a pinned private MPFB study. Report
full indexed maxima without persisting dense surfaces. Exit 2 is diagnostic.
Use --timeline for an additional reverse-order frame_change_pre replay.
In a fresh factory Blender, pass -- <folder> <sampled.json SHA> --preview
to play the checked timeline in memory. Saving a .blend does not install it.
Neither adapter can replace the stock import or qualify a motion.
"""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def probes(clip, morph):
    """Keep actual accessor times. Probe both sides of body keys and crowded shape keys."""
    from motion_clip_source_curve import sampler_times

    keys = sorted(sampler_times(clip) | {0.})
    times = set(keys)
    if morph is not None:
        clock = morph[0]
        for a, b in zip(clock, clock[1:]):
            if (b - a) * 24 < .01:
                times.update((a, b, a - .000099 / 24, b + .000099 / 24))
                times.update(a + u * (b - a) for u in (.25, .5, .75))
    for a, b in zip(keys, keys[1:]):
        # Keep each near-key query inside this interval even when adjacent
        # accessor times are closer than Blender's nominal probe offset.
        offset = min(.000099 / 24, (b - a) / 8)
        times.update((a + offset, b - offset, (a + b) / 2))
        if morph is None:
            times.update(a + u * (b - a) for u in (.25, .75))
    # Prior off-grid failures are independent from the systematic sweep.
    times.update((742/768, 2971/3072, .9583291884651184, 1.21875, 3737/3072))
    return sorted(t for t in times if 0 <= t <= clip.duration)


def factory_import(path, plan):
    """Load the same native armature for measurement and local preview."""
    import bpy
    from hand_capabilities_validate import Clip
    from heatsy_gltf import load
    from motion_clip_sampler import ImportedSampler

    clip = Clip(*load(path))
    names, n = plan['joints'], plan['vertices']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 24, 1.
    bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    if (sorted(rig.pose.bones.keys()) != names or mesh.find_armature() != rig or
            len(mesh.data.vertices) != n or clip.gltf['animations'][0]['name'] != plan['clip']):
        raise ValueError('Wrong imported armature or geometry')
    sampler = ImportedSampler(clip, rig, mesh.data.shape_keys, scene.render.fps)
    return scene, rig, mesh, clip, sampler


def surface_reader(clip, morph, rows=None):
    """Decode the same morph-before-skin surface for full poses or selected material rows."""
    from hand_capabilities_validate import body, posed_vertices
    from heatsy_gltf import accessor

    g, b = clip.gltf, clip.blob
    skin = body(g, b)
    if rows is not None:
        skin = dict(skin, attributes={k: v[rows] for k, v in skin['attributes'].items()})
    if morph is not None:
        keys, values, _ = morph
        targets = g['meshes'][0]['primitives'][0]['targets']
        select = slice(None) if rows is None else rows
        delta = np.array([accessor(g, b, s['POSITION'])[select] for s in targets])
        active = delta.any(axis=(0, 2))
        delta = delta[:, active].astype(float)

    def surface(t, world=None):
        data = skin
        if morph is not None:
            coeff = np.array([np.interp(t, keys, v) for v in values.T])
            attrs = skin['attributes']
            pos = attrs['POSITION'].astype(float)
            pos[active] += np.einsum('i,inj->nj', coeff, delta)
            data = dict(skin, attributes=dict(attrs, POSITION=pos))
        return posed_vertices(data, clip.world(t) if world is None else world)

    return surface


def indexed_reference(clip, names, morph):
    """Decode glTF in skin index order, independently of both native consumers."""
    surface = surface_reader(clip, morph)

    def reference(t):
        world = clip.world(t)
        xyz = surface(t, world).astype('<f4')
        return np.vstack((xyz, [np.asarray(world[clip.by_name[k]])[:3, 3] for k in names]))

    return reference


def measure(path, plan, *, timeline=False):
    """Evaluate the stock action before overriding any local values."""
    import bpy
    from carry_native import positions
    from motion_clip_dense import error, summary
    from motion_clip_sampler import Timeline

    scene, rig, mesh, clip, sampler = factory_import(path, plan)
    names, n = plan['joints'], plan['vertices']
    reference = indexed_reference(clip, names, sampler.morph)

    def native():
        graph = bpy.context.evaluated_depsgraph_get()
        xyz = positions(mesh.evaluated_get(graph))
        arm = rig.evaluated_get(graph)
        heads = np.array([arm.matrix_world @ arm.pose.bones[k].head for k in names])
        return np.vstack((xyz, heads[:, (0, 2, 1)] * [1., 1., -1.])).astype('<f4')

    def capture(label, driver=None):
        rows, digest = [], sha256()
        times = plan['times']
        for t in (reversed(times) if driver else times):
            frame = t * 24
            if driver:
                prior = driver.updates
            scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
            if driver and (driver.updates != prior + 1 or driver.failure is not None):
                raise ValueError('Missing or failed Blender timeline update')
            if label == 'sampled':
                sampler.seek(t)
            actual = native()
            digest.update(np.ascontiguousarray(actual))
            row = error(actual, reference(t), n, names, t)
            if driver:
                row['scene_time'] = driver.seconds
            rows.append(row)
        if driver:
            rows.reverse()
        return dict(**summary(rows), evaluated_sha256=digest.hexdigest())

    results = dict(stock=capture('stock'))
    if timeline:
        with Timeline(scene, sampler, rig, mesh.data.shape_keys) as driver:
            results['timeline'] = capture('timeline', driver)
    # Isolated, unsaved import. Prevent a second animation evaluation
    # from overwriting pose channels during graph updates.
    for owner in (rig, mesh.data.shape_keys):
        if owner is not None:
            owner.animation_data.use_nla = False
            owner.animation_data.action = None
    results['sampled'] = capture('sampled')
    return dict(blender=bpy.app.version_string, build=bpy.app.build_hash.decode(),
                lost_shape_keys=sampler.lost_shape_keys, **results)


def review_input(dest, digest):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from hand_grip_motion_native import checked
    root = Path(__file__).resolve().parents[1] / 'outputs/motion-clips'
    if dest.resolve().parent.parent != root:
        raise ValueError('Unexpected Blender review directory')
    raw = (dest / 'sample-input.json').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Changed sample plan')
    job = json.loads(raw)
    folder = dest if job['review'] is None else dest.parent.parent / job['review'] / dest.name
    if folder.resolve().parent.parent != root or job['variation'] != dest.name:
        raise ValueError('Unexpected Blender input directory')
    filename = 'original.glb' if job['review'] is None else 'diagnostic.glb'
    checked(folder, filename, job['glb_sha256'])
    return job, folder / filename


def preview(dest, digest):
    """Open only a previously measured pair of file and Blender build."""
    import bpy

    raw = (dest / 'sampled.json').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Changed Blender preview receipt')
    proof = json.loads(raw)
    job, path = review_input(dest, proof['inputs_sha256'])
    from motion_clip_sampler import Timeline

    if ('--factory-startup' not in sys.argv[:sys.argv.index('--')] or bpy.data.filepath or
            any(proof.get(k) != v for k, v in job.items()) or job.get('timeline_replay') is not True
            or proof['build'] != bpy.app.build_hash.decode() or proof['timeline']['status'] != 'PASS'
            or job['engineering'] != 'BLOCKED' or job['movement_approved'] is not False
            or job['public_ready'] is not False or job['eligible_for_assessment'] is not False):
        raise ValueError('Expected a measured, blocked timeline in a fresh factory process')
    scene, rig, mesh, clip, sampler = factory_import(path, job['plan'])
    scene.frame_start, scene.frame_end = 0, round(24 * clip.duration)
    scene.name = 'Unapproved timeline - ' + job['variation']
    scene['glb_sha256'] = job['glb_sha256']
    scene['movement_approved'] = scene['public_ready'] = False
    driver = Timeline(scene, sampler, rig, mesh.data.shape_keys).attach()
    scene.frame_set(0)
    if driver.failure or driver.seconds != 0.:
        raise ValueError('Timeline did not start')
    from mathutils import Vector
    from carry_native import positions
    points = positions(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    lo, hi = points.min(axis=0), points.max(axis=0)
    x, y, z = (lo + hi) / 2
    eye = Vector((-1., 0., -.1) if hi[2] - lo[2] > hi[1] - lo[1] else (0., 1., -.1))
    for area in (bpy.context.screen.areas if bpy.context.screen else ()):
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            view = space.region_3d
            view.view_perspective = 'ORTHO'
            view.view_location = (x, -z, y)
            view.view_distance = max(hi - lo) * 1.6
            view.view_rotation = eye.to_track_quat('-Z', 'Y')
    print(scene.name, 'stock misses', proof['stock']['failures'], 'lost keys', proof['lost_shape_keys'])


def blender(dest, digest):
    job, path = review_input(dest, digest)
    result = measure(path, job['plan'], timeline=job.get('timeline_replay', False))
    review_input(dest, digest)
    with (dest / 'sampled.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(inputs_sha256=digest, **job, **result), stream, allow_nan=False)


def check_study(record, meta, key, digest):
    """Bind the study type and its fit pins to the actual GLB, including direct controls."""
    from motion_clip_flank_review import FIT_SHA, INTERVALS, UNAPPROVED
    from motion_clip_gait import CONTROL, check_control
    from motion_clip_leg_review import LEG_SHA, PINS, ankle_field, knee_field
    from squat_portable import fields, require

    if key == CONTROL:
        return check_control(record, meta, digest)

    if 'touchdown' in meta or record.get('schema') == 'fms-touchdown-study/1':
        from motion_clip_touchdown import EXPORT_SHA, KEY, STUDY_SHA
        from motion_clip_wrist import EXPORTS, FIT_SHA as WRIST_SHA
        from motion_clips import encoded
        require(key == KEY and digest == EXPORT_SHA and
                sha256(encoded(record) + b'\n').hexdigest() == STUDY_SHA, 'Expected pinned touchdown study')
        fields(meta, variation=key, generation_state='research-only', touchdown=True,
               parent_sha256=EXPORTS[key], wrist_fit_sha256=WRIST_SHA, contacts='unqualified',
               playback='single-play', **UNAPPROVED)
        return

    if 'wrist_fit_sha256' in meta or record.get('schema') == 'fms-wrist-study/1':
        from motion_clip_wrist import EXPORTS, NAMES, identity
        require(key in EXPORTS and digest == EXPORTS[key], 'Expected pinned wrist study')
        fields(meta, generation_state='research-only', **identity(key))
        fields(record, schema='fms-wrist-study/1', glb_sha256=digest, rig_joints=163,
               targets=NAMES, **identity(key))
        return

    knee = 'knee_fit_sha256' in meta
    schema = 'fms-knee-study/1' if knee else 'fms-ankle-study/1'
    common = dict(variation=key, parent_sha256=PINS[key], held_out=key not in INTERVALS,
                  flank_fit_sha256=FIT_SHA, leg_fit_sha256=LEG_SHA, ankle_mode='directional',
                  ankle_fit_sha256=ankle_field.FIT_SHA, contacts='unqualified', **UNAPPROVED)
    if knee:
        common.update(knee_mode='directional', knee_fit_sha256=knee_field.FIT_SHA)
    else:
        require(not any('knee_mode' in row or 'knee_fit_sha256' in row for row in (record, meta)),
                'Unexpected knee field in ankle study')
    fields(meta, generation_state='research-only', **common)
    fields(record, schema=schema, rig_joints=163, ankle_rows=0, glb_sha256=digest, **common)


def run(run_id, key, review=None, expected=None, timeline=False):
    from hand_capabilities_validate import Clip, body, sha, POSITION_TOLERANCE_M
    from heatsy_gltf import save
    from motion_clip_dense import plan, summary
    from motion_clip_flank_review import UNAPPROVED
    from motion_clip_gait import CONTROL, check_take
    from motion_clip_holdout import CONTROLS_ONLY, source
    from motion_clip_leg_review import PINS
    from motion_clip_review import BLENDER, LIMIT, read
    from motion_clip_rig import bind_body
    from motion_clip_sampler import morph_track
    from motion_clips import ROOT, PROFILES, candidate, directory, encoded, open_pack, pinned_glb, selected, write
    from squat_portable import fields, require

    require((key in PINS or key == CONTROL) and (review is None) == (expected is None),
            'Expected a known take and paired review pin')
    require(POSITION_TOLERANCE_M == LIMIT == 1e-5, 'Unexpected parity threshold')
    dest = directory(run_id) / key
    require(dest == dest.resolve() and not dest.exists(), 'Expected fresh comparison directory')
    if key in PROFILES:
        data, receipt = selected(candidate(key))
        pack = PROFILES[key].pack
    else:
        control = key.removesuffix('-control')
        data, _, receipt, _, _ = source(control)
        pack = CONTROLS_ONLY[control][0]
        if key == CONTROL:
            check_take(data, receipt)
    motion_sha = sha256(encoded(data) + b'\n').hexdigest()
    g, b, rights = open_pack(pack)
    action = g['animations'][receipt['index']]
    fields(receipt, animation_sha256=sha256(encoded(action)).hexdigest())
    evidence = {}
    if review is None:
        model = dict(g, animations=[action]), b
        dest.mkdir(parents=True)
        path = dest / 'original.glb'
        save(path, *model)
        expected = sha(path)
        require(pinned_glb(path, expected)[:2] == model, 'Original action or binary changed')
        count = 66
    else:
        folder = directory(review) / key
        path = folder / 'diagnostic.glb'
        model = pinned_glb(path, expected)[:2]
        evidence = {name: sha(folder / name) for name in ('study.json', 'diagnostic.glb.gltf.json')}
        meta = model[0]['asset']['extras']['diagnostic']
        record = read(folder / 'study.json')
        check_study(record, meta, key, expected)
        if record['schema'] in ('fms-wrist-study/1', 'fms-touchdown-study/1'):
            fields(record['source'], **rights, index=receipt['index'],
                   animation_sha256=receipt['animation_sha256'])
        if record['schema'] == 'fms-touchdown-study/1':
            evidence.update({name: sha(folder / name) for name in ('motion.json', 'source.json')})
            require(evidence['motion.json'] == motion_sha and
                    evidence['source.json'] == meta['source_receipt_sha256'], 'Changed touchdown inputs')
        if key == CONTROL:
            fields(record, source=receipt)
            evidence.update({name: sha(folder / name) for name in ('motion.json', 'source.json', 'bake.json')})
            require(evidence['motion.json'] == motion_sha and evidence['source.json'] == meta['source_receipt_sha256']
                    and evidence['bake.json'] == record['bake_sha256'], 'Changed gait inputs')
        fields(read(folder / 'diagnostic.glb.gltf.json'), status='PASS', glb_sha256=expected)
        fields(meta, motion_sha256=motion_sha, source_sha256=pack.sha256, source_clip=action['name'])
        skin, bind = body(*model), body(*bind_body())
        require(skin['names'] == bind['names'] and skin['joints'] == bind['joints']
                and np.array_equal(skin['ibm'], bind['ibm']) and np.array_equal(skin['tri'], bind['tri'])
                and np.array_equal(skin['attributes']['POSITION'], bind['attributes']['POSITION']),
                'Changed MPFB bind geometry')
        dest.mkdir(parents=True)
        count = 163
    clip = Clip(*model)
    morph = morph_track(clip)
    times = probes(clip, morph)
    if timeline and morph is not None:
        # Include all exact scalar knots and both quarters of every body
        # interval, in addition to the crowded and near-key comparisons.
        times = sorted(set(times).union(morph[0], probes(clip, None)))
    if review is not None and record['schema'] == 'fms-touchdown-study/1':
        times = sorted(set(times) | {foot['time_s'] for event in record['events']
                                    for foot in event['feet'].values()})
    job = dict(schema='fms-sampled-blender/1', variation=key, review=review, glb_sha256=expected,
               animation_sha256=receipt['animation_sha256'], motion_sha256=motion_sha,
               fps=24, tolerance_m=LIMIT, rights=rights, receipts=evidence,
               plan=plan(model, times, count), **UNAPPROVED)
    if timeline:
        job.update(timeline_replay=True)
    inputs = dest / 'sample-input.json'
    write(inputs, job)
    digest = sha(inputs)
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--disable-autoexec', '-t', '3',
                    '--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--', str(dest), digest],
                   cwd=ROOT, check=True, timeout=600)
    result = read(dest / 'sampled.json')
    fields(result, inputs_sha256=digest, **job)
    require(sha(inputs) == digest and sha(path) == expected, 'Changed comparison inputs')
    require(all(sha(path.parent / name) == pin for name, pin in evidence.items()), 'Changed study evidence')
    for label in (('stock', 'sampled', 'timeline') if timeline else ('stock', 'sampled')):
        rows = result[label]['samples']
        require([r['time'] for r in rows] == times, 'Changed sample times')
        for row in rows:
            if label == 'timeline':
                require(math.isfinite(row['scene_time']) and
                        abs(row['time'] - row['scene_time']) < 1e-7, 'Changed Blender scene time')
            errors = row['skin_m'], row['joint_m']
            require(all(math.isfinite(v) and v >= 0 for v in errors), 'Invalid position error')
            fields(row, passed=max(errors) < LIMIT)
        fields(result[label], **summary(rows))
        print(key, label, result[label]['failures'], '/', len(times), 'peak skin/joint m',
              result[label]['peak_skin']['skin_m'], result[label]['peak_joint']['joint_m'])
    return 2


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        args = sys.argv[sys.argv.index('--') + 1:]
        if len(args) == 3 and args[2] == '--preview':
            preview(Path(args[0]), args[1])
        else:
            folder, pin = args
            blender(Path(folder), pin)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('run_id')
        parser.add_argument('key')
        parser.add_argument('--review')
        parser.add_argument('--sha256', dest='expected')
        parser.add_argument('--timeline', action='store_true')
        sys.exit(run(**vars(parser.parse_args())))
