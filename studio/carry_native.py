"""Reopen both carry exports and compare Blender's evaluated skin and equipment."""

import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hand_grip_motion_native import checked, symmetric_distance


def positions(obj):
    xyz = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get('co', xyz.ravel())
    transform = np.asarray(obj.matrix_world)
    return (xyz @ transform[:3, :3].T + transform[:3, 3])[:, (0, 2, 1)] * [1., 1., -1.]


def probe(run):
    if not re.fullmatch(r'carry-[a-z0-9]+(?:-[a-z0-9]+)*', run) or len(run) > 70:
        raise ValueError('Invalid carry run')
    folder = Path(__file__).resolve().parents[1]/'outputs/animation-recipes'/run
    plan = (folder/'capture-plan.json').read_bytes()
    data = (folder/'parity-samples.json').read_bytes()
    job = json.loads(data)
    plan_hash = hashlib.sha256(plan).hexdigest()
    if job['plan_sha256'] != plan_hash:
        raise ValueError('Stale native parity inputs')
    cases = []
    passed = True
    for case in job['cases']:
        checked(folder, case['glb'], case['sha256'])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = 25
        bpy.ops.import_scene.gltf(filepath=str(folder/case['glb']), bone_heuristic='BLENDER',
                                  merge_vertices=False, disable_bone_shape=True)
        rig, = [o for o in scene.objects if o.type == 'ARMATURE']
        mesh, = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
        rows = []
        for sample in case['samples']:
            frame = sample['time'] * scene.render.fps
            integer = math.floor(frame)
            scene.frame_set(integer, subframe=frame-integer)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            expected = np.frombuffer(checked(folder, sample['surface'], sample['sha256']), dtype='<f4')
            native = positions(mesh.evaluated_get(depsgraph))
            skin_error = symmetric_distance(native, expected.reshape(sample['vertices'], 3))
            joints = np.array([rig.matrix_world @ rig.pose.bones[name].head for name in sample['joints']])
            joint_error = float(np.linalg.norm(joints[:, (0, 2, 1)] * [1., 1., -1.] -
                                               list(sample['joints'].values()), axis=1).max())
            equipment = {}
            for name, item in sample['equipment_instances'].items():
                obj = scene.objects[name]
                if obj.parent_bone != json.loads(plan)['equipment'][name]:
                    raise ValueError('Blender imported the dumbbell under a different wrist')
                expected = np.frombuffer(checked(folder, item['surface'], item['sha256']), dtype='<f4').reshape(-1, 3)
                equipment[name] = symmetric_distance(positions(obj.evaluated_get(depsgraph)), expected)
            errors = (skin_error, joint_error, *equipment.values())
            if not all(math.isfinite(error) and 0 <= error < 1e-5 for error in errors):
                passed = False
            rows.append(dict(time=sample['time'], skin_m=skin_error, joint_m=joint_error, equipment=equipment))
        cases.append(dict(id=case['id'], glb_sha256=case['sha256'], samples=rows))
        print(case['id'], 'skin m', max(row['skin_m'] for row in rows), flush=True)
    report = dict(status='PASS' if passed else 'FAIL', blender=bpy.app.version_string,
                  plan_sha256=plan_hash, samples_sha256=hashlib.sha256(data).hexdigest(), cases=cases)
    with (folder/'blender-parity.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    if not passed:
        raise ValueError('Native playback exceeded the 10 µm surface tolerance')


if __name__ == '__main__':
    probe(sys.argv[sys.argv.index('--')+1])
