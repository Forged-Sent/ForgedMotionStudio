"""Read the delivered squat back in native Blender at keyed and in-between poses."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'studio'))
from hand_capabilities_validate import Clip, body, load, posed_vertices
from hand_grip_motion_native import symmetric_distance
from qa_glb import WATCH


def main():
    path, report = map(Path, sys.argv[sys.argv.index('--')+1:])
    gltf, blob = load(path)
    data = body(gltf, blob)
    clip = Clip(gltf, blob)
    times = clip.tracks[clip.by_name['root']]['translation'][0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()), bone_heuristic='BLENDER', merge_vertices=False, disable_bone_shape=True)
    mesh, = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    def yup(points):
        return np.asarray(points)[:, (0,2,1)] * np.array([1.,1.,-1.])
    rows = []
    for key in (0., .5, 10.5, 22., 45., 67.5, 89.5, 90.):
        t = float(np.interp(key, np.arange(len(times)), times))
        frame = t * scene.render.fps
        scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame))
        obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points = np.empty((len(obj.data.vertices),3),dtype=np.float32)
        obj.data.vertices.foreach_get('co',points.ravel())
        matrix = np.asarray(obj.matrix_world)
        native = yup(points @ matrix[:3,:3].T + matrix[:3,3])
        world = clip.world(t)
        expected = posed_vertices(data,world)
        actual_joints = yup([rig.matrix_world @ rig.pose.bones[n].head for n in WATCH])
        expected_joints = np.array([np.asarray(world[clip.by_name[n]])[:3,3] for n in WATCH])
        if len(native) != len(expected):
            raise ValueError('Unexpected native vertex count')
        rows.append(dict(time_s=t, vertices=len(native), joints=len(WATCH),
                         symmetric_vertex_set_m=symmetric_distance(native,expected),
                         max_joint_error_m=float(np.linalg.norm(actual_joints-expected_joints,axis=1).max())))
    maximum = max(max(r['symmetric_vertex_set_m'],r['max_joint_error_m']) for r in rows)
    result = dict(status='PASS' if maximum < 1e-5 else 'FAIL',
                  glb_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),blender=bpy.app.version_string,
                  tolerance_m=1e-5, maximum_m=maximum,samples=rows,
                  scope='Symmetric nearest-vertex set and named joint-head distances in world metres. No normal or triangle correspondence claim.')
    report.write_text(json.dumps(result, indent=2, allow_nan=False),encoding='utf-8')
    if result['status'] != 'PASS':
        raise ValueError(f'Native comparison maximum {maximum} m')


if __name__ == '__main__':
    main()
