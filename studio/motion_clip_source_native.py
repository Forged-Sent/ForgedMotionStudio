"""Measure native source playback and isolate rotation interpolation errors.

Run with the normal Python interpreter and a fresh run ID. Blender imports
the selected action alone so other actions in its pack cannot influence it.
The subdivided copy is a control only. Neither file is a Studio exercise.
"""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


def subdivide_rotations(document, binary, divisions):
    """Append intermediate rotations only. Retain every authored float32 key."""
    from hand_lab_export import add
    from heatsy_gltf import accessor
    from qa_glb import q_slerp

    if type(divisions) is not int or not 2 <= divisions <= 16:
        raise ValueError('Invalid rotation subdivision')
    g, blob = deepcopy(document), bytearray(binary)
    animation, = g['animations']
    changed = set()
    for channel in animation['channels']:
        index = channel['sampler']
        sampler = animation['samplers'][index]
        if (channel['target']['path'] != 'rotation' or sampler.get('interpolation', 'LINEAR') != 'LINEAR'
                or index in changed):
            continue
        times = accessor(document, binary, sampler['input']).ravel().tolist()
        values = accessor(document, binary, sampler['output']).tolist()
        clock, rotations = [], []
        for i in range(len(times) - 1):
            clock.append(times[i])
            rotations.append(values[i])
            for step in range(1, divisions):
                t = step / divisions
                clock.append(times[i] + (times[i+1] - times[i]) * t)
                rotations.append(q_slerp(values[i], values[i+1], t))
        clock.append(times[-1])
        rotations.append(values[-1])
        sampler.update(input=add(g, blob, clock, 'SCALAR'), output=add(g, blob, rotations, 'VEC4'))
        stored = accessor(g, blob, sampler['input']).ravel()
        if (np.any(np.diff(stored) <= 0) or stored[::divisions].tolist() != times or
                accessor(g, blob, sampler['output'])[::divisions].tolist() != values):
            raise ValueError('Rotation control changed original keys')
        changed.add(index)
    if not changed:
        raise ValueError('No interpolated rotations to compare')
    g['buffers'][0]['byteLength'] = len(blob)
    return g, blob, len(changed)


def measure(folder, model, plan):
    """Use the same full-skin and joint metrics as the MPFB Blender receiver."""
    import bpy
    from carry_native import positions
    from hand_grip_motion_native import checked, symmetric_distance
    from motion_clip_native import LIMIT

    checked(folder, model['file'], model['sha256'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = plan['fps']
    bpy.ops.import_scene.gltf(filepath=str(folder / model['file']), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    if mesh.find_armature() != rig or len(rig.pose.bones) != 66:
        raise ValueError('Unexpected source armature')
    results = []
    for sample in plan['samples']:
        frame = sample['time'] * plan['fps']
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        actual = positions(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        data = checked(folder, sample['surface'], sample['sha256'])
        expected = np.frombuffer(data, dtype='<f4').reshape(sample['vertices'], 3)
        joints = sample['joints']
        if actual.shape != expected.shape or set(joints) != set(rig.pose.bones.keys()):
            raise ValueError('Source correspondence changed')
        skin = symmetric_distance(actual, expected)
        heads = np.array([rig.matrix_world @ rig.pose.bones[n].head for n in joints])
        delta = heads[:, (0, 2, 1)] * [1., 1., -1.] - np.array(list(joints.values()))
        errors = np.linalg.norm(delta, axis=1)
        joint = float(errors.max())
        results.append(dict(time=sample['time'], surface=sample['surface'], vertices=len(expected),
                            joints=len(joints), skin_m=skin, joint_m=joint,
                            worst_joint=list(joints)[int(errors.argmax())], passed=skin < LIMIT and joint < LIMIT))
    return dict(**model, samples=results, status='PASS' if results and all(r['passed'] for r in results) else 'FAIL',
                tolerance_m=LIMIT, blender=bpy.app.version_string)


def blender(folder, digest):
    # Only invoked by the parent after preparing and validating both models.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raw = (folder / 'comparison-input.json').read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('Changed source probe inputs')
    job = json.loads(raw)
    data = (folder / 'source-plan.json').read_bytes()
    if sha256(data).hexdigest() != job['plan_sha256']:
        raise ValueError('Changed source plan')
    plan = json.loads(data)
    for label in ('original', 'rotation_control'):
        job[label] = measure(folder, job[label], plan)
        print(job['variation'], label, job[label]['status'], flush=True)
    with (folder / 'source-native.json').open('x', encoding='utf-8') as stream:
        json.dump(job, stream, indent=2, allow_nan=False)


def verify_native(job, report, plan):
    """Bind each result to the parent's model and clock, including failures."""
    from squat_portable import fields, require

    labels = {'original': 'original.glb', 'rotation_control': 'rotation-control.glb'}
    fields(report, **{k: v for k, v in job.items() if k not in labels})
    require(job['original']['sha256'] != job['rotation_control']['sha256'], 'Repeated source control')
    require(plan['samples'] and job['plan_sha256'] == sha256(plan_bytes(plan)).hexdigest(),
            'Changed source sample plan')
    for label, name in labels.items():
        result = report[label]
        fields(job[label], file=name)
        fields(result, **job[label], tolerance_m=1e-5)
        require(len(result['samples']) == len(plan['samples']), 'Incomplete native sampling')
        passed = True
        for actual, expected in zip(result['samples'], plan['samples'], strict=True):
            fields(actual, surface=expected['surface'], time=expected['time'],
                   vertices=expected['vertices'], joints=len(expected['joints']))
            errors = [actual['skin_m'], actual['joint_m']]
            require(all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in errors)
                    and actual['worst_joint'] in expected['joints'], 'Invalid native measurement')
            fields(actual, passed=max(errors) < 1e-5)
            passed &= actual['passed']
        fields(result, status='PASS' if passed else 'FAIL')


def plan_bytes(plan):
    from motion_clips import encoded
    return encoded(plan) + b'\n'


def run():
    from animation_recipe import ROOT, fingerprint
    from heatsy_gltf import load, save
    from motion_clip_build import SUBDIVISIONS, measure_source
    from motion_clip_review import BLENDER, read
    from motion_clips import PROFILES, directory, encoded, open_pack, write
    from squat_portable import fields

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    args = parser.parse_args()
    folder = directory(args.run) / args.variation
    measure_source(folder)
    source = read(folder / 'source.json')
    g, b, _ = open_pack(PROFILES[args.variation].pack)
    animation = g['animations'][source['index']]
    fields(source, animation_sha256=sha256(encoded(animation)).hexdigest())
    original = dict(g, animations=[animation])
    control, extended, count = subdivide_rotations(original, b, SUBDIVISIONS)

    def model(name, document, binary):
        path = folder / name
        save(path, document, binary)
        stored, data = load(path)
        if not data.startswith(b) or data != binary or stored != document:
            raise ValueError('Selected action or source buffer changed')
        subprocess.run(['node', 'studio/validate_gltf.mjs', str(path.relative_to(ROOT))],
                       cwd=ROOT, check=True, timeout=120)
        record = fingerprint(path)
        report = path.with_suffix('.glb.gltf.json')
        fields(read(report), status='PASS', glb_sha256=record['sha256'])
        return dict(file=name, sha256=record['sha256'], validator=fingerprint(report, folder))

    job = dict(schema='fms-source-native/1', variation=folder.name, clip=animation['name'],
               source=fingerprint(folder / 'source.json', folder), pack=source['source'], notice=source['notice'],
               plan_sha256=fingerprint(folder / 'source-plan.json')['sha256'],
               animation_sha256=source['animation_sha256'], binary_sha256=sha256(b).hexdigest(),
               subdivisions=SUBDIVISIONS, rotation_samplers=count, public_ready=False,
               movement_approved=False, original=model('original.glb', original, b),
               rotation_control=model('rotation-control.glb', control, extended),
               tools=[fingerprint(ROOT / file) for file in (
                   'studio/motion_clip_source_native.py', 'studio/motion_clip_native.py',
                   'studio/hand_grip_motion_native.py', 'studio/carry_native.py',
                   'studio/hand_lab_export.py', 'pipeline/qa_glb.py', 'studio/validate_gltf.mjs')])
    inputs = folder / 'comparison-input.json'
    write(inputs, job)
    subprocess.run([str(BLENDER), '-b', '--factory-startup', '--python-exit-code', '1',
                    '-P', str(Path(__file__).resolve()), '--', str(folder), fingerprint(inputs)['sha256']],
                   cwd=ROOT, check=True, timeout=600)
    verify_native(job, read(folder / 'source-native.json'), read(folder / 'source-plan.json'))
    for label in ('original', 'rotation_control'):
        model = job[label]
        fields(fingerprint(folder / model['file']), sha256=model['sha256'])
        fields(fingerprint(folder / model['validator']['path'], folder), **model['validator'])
    return 2  # Independent source evidence only. Never promote the control.


if __name__ == '__main__':
    if '--' in sys.argv and 'bpy' in sys.modules:
        path, digest = sys.argv[sys.argv.index('--') + 1:]
        blender(Path(path), digest)
    else:
        sys.exit(run())
