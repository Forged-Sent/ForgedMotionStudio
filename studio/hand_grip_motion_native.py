"""Compare isolated grip exports with Blender's evaluated skin and equipment."""

import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector, kdtree
import numpy as np


def checked(folder, name, digest):
    if not re.fullmatch(r'[a-z0-9_-]+\.(glb|f32)', name):
        raise ValueError('Invalid evidence filename')
    data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected asset bytes in {name}')
    return data


def symmetric_distance(a, b):
    def nearest(source, target):
        tree = kdtree.KDTree(len(target))
        for i, p in enumerate(target):
            tree.insert(Vector(p), i)
        tree.balance()
        return max(tree.find(Vector(p))[2] for p in source)

    if not len(a) or not len(b) or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Missing or nonfinite evidence vertices')
    return max(nearest(a, b), nearest(b, a))


def probe(run):
    if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,70}', run):
        raise ValueError('Invalid run')
    folder = Path(__file__).resolve().parents[1] / 'outputs' / 'hand-capabilities' / run
    evidence = (folder/'parity-samples.json').read_bytes()
    job = json.loads(evidence)
    manifest = hashlib.sha256((folder/'manifest.json').read_bytes()).hexdigest()
    if job['manifest_sha256'] != manifest:
        raise ValueError('Parity expectations are stale')
    conversion = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    cases = []
    for case in job['cases']:
        checked(folder, case['glb'], case['glb_sha256'])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = 30
        bpy.ops.import_scene.gltf(filepath=str(folder/case['glb']), bone_heuristic='BLENDER')
        rig = next(o for o in scene.objects if o.type == 'ARMATURE')
        mesh = next(o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers))
        eq = next(o for o in scene.objects if o.name == 'Dumbbell')
        rows = []
        for row in case['samples']:
            frame = row['time'] * scene.render.fps
            integer = math.floor(frame)
            scene.frame_set(integer, subframe=frame-integer)
            bpy.context.view_layer.update()
            evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            native = np.array([conversion @ (evaluated.matrix_world @ v.co) for v in evaluated.data.vertices])
            surface = np.frombuffer(checked(folder, row['surface'], row['sha256']), dtype='<f4').reshape(row['vertices'], 3)
            surface_error = symmetric_distance(native, surface)
            joints = np.array([conversion @ (rig.matrix_world @ rig.pose.bones[n].head) for n in row['joints']])
            joint_error = float(np.linalg.norm(joints - list(row['joints'].values()), axis=1).max())
            eq_surface = np.frombuffer(checked(folder, row['equipment_surface'], row['equipment_sha256']), dtype='<f4').reshape(-1, 3)
            native_eq = np.array([conversion @ (eq.matrix_world @ v.co) for v in eq.data.vertices])
            equipment_error = symmetric_distance(native_eq, eq_surface)
            center_error = float(np.linalg.norm(np.asarray(conversion @ eq.matrix_world.translation) - np.array(row['equipment'])[:3,3]))
            errors = (surface_error, joint_error, equipment_error, center_error)
            rows.append(dict(time=row['time'], native_vertices=len(native), surface_m=surface_error, joint_m=joint_error,
                equipment_m=equipment_error, equipment_center_m=center_error,
                passed=all(math.isfinite(e) and e < 1e-5 for e in errors)))
        passed = all(r['passed'] for r in rows)
        print(case['id'], 'PASS' if passed else 'FAIL', max(r['surface_m'] for r in rows), flush=True)
        cases.append(dict(id=case['id'], glb_sha256=case['glb_sha256'], passed=passed, samples=rows))
    passed = all(case['passed'] for case in cases)
    report = dict(status='PASS' if passed else 'FAIL', blender=bpy.app.version_string, tolerance_m=1e-5,
                  manifest_sha256=manifest, samples_sha256=hashlib.sha256(evidence).hexdigest(), cases=cases)
    with (folder/'blender-parity.json').open('x') as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
    if not passed:
        raise ValueError('Native parity exceeded 10 µm')


if __name__ == '__main__':
    probe(sys.argv[sys.argv.index('--')+1])
