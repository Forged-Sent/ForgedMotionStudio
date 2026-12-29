"""Reopen one local MPFB diagnostic and measure Blender against decoded GLB samples."""

import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from carry_native import positions
from hand_grip_motion_native import checked, symmetric_distance


ROOT = Path(__file__).resolve().parents[1] / 'outputs/motion-clips'
LIMIT = 1e-5


def probe(path, *, factory29=False):
    folder = Path(path).resolve()
    scope = folder.parent.parent
    matches_scope = (folder.parent.name == 'retarget' and scope.parent == ROOT.parent
                     and re.fullmatch(r'factory29-[a-z0-9]+(?:-[a-z0-9]+)*', scope.name)
                     and len(scope.name) <= 70) if factory29 else scope == ROOT
    if not matches_scope or not all(
            re.fullmatch('[a-z0-9][a-z0-9_-]*', part) for part in (folder.name, folder.parent.name)):
        raise ValueError('Expected the selected local diagnostic namespace')
    data = (folder / 'parity-samples.json').read_bytes()
    job = json.loads(data)
    duration, fps = job['duration_s'], job['fps']
    times = [s['time'] for s in job['samples']]
    if (job['variation'] != folder.name or job['glb'] != 'diagnostic.glb' or
            type(fps) is not int or not 1 <= fps <= 240 or not 0 < duration < 3600 or
            len(times) < 3 or times[0] != 0 or abs(times[-1] - duration) > 1e-6 or
            not all(a < b for a, b in zip(times, times[1:])) or
            not any(abs(t * fps - round(t * fps)) > 1e-3 for t in times)):
        raise ValueError('Invalid diagnostic identity or missing endpoint/off-grid sample')
    glb = checked(folder, job['glb'], job['sha256'])
    document = json.loads(glb[20:20 + struct.unpack_from('<I', glb, 12)[0]])
    diagnostic = document['asset']['extras']['diagnostic']
    animation, = document['animations']
    if (animation['name'] != folder.name or diagnostic['variation'] != folder.name or
            diagnostic['public_ready'] is not False or
            not re.fullmatch('[0-9a-f]{64}', diagnostic['motion_sha256'])):
        raise ValueError('Wrong diagnostic GLB')

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = fps
    bpy.ops.import_scene.gltf(filepath=str(folder / job['glb']), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    mesh, = [o for o in scene.objects if o.type == 'MESH']
    if mesh.find_armature() != rig or len(rig.pose.bones) != 163:
        raise ValueError('Expected one rigged MPFB body')
    results = []
    for sample in job['samples']:
        frame = sample['time'] * fps
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        graph = bpy.context.evaluated_depsgraph_get()
        native = positions(mesh.evaluated_get(graph))
        raw = checked(folder, sample['surface'], sample['sha256'])
        surface = np.frombuffer(raw, dtype='<f4').reshape(sample['vertices'], 3)
        joints = sample['joints']
        expected = np.array(list(joints.values()), dtype=float)
        if (native.shape != surface.shape or set(joints) != set(rig.pose.bones.keys()) or
                expected.shape != (163, 3) or not np.isfinite(expected).all()):
            raise ValueError('Incomplete skin or joint correspondence')
        # The Blender importer can reorder skin vertices. Compare in both directions.
        skin_m = symmetric_distance(native, surface)
        actual = np.array([rig.matrix_world @ rig.pose.bones[name].head for name in joints])
        delta = actual[:, (0, 2, 1)] * [1., 1., -1.] - expected
        errors = np.linalg.norm(delta, axis=1)
        joint_m = float(errors.max())
        results.append(dict(time=sample['time'], skin_m=skin_m, joint_m=joint_m,
                            worst_joint=list(joints)[int(errors.argmax())], vertices=len(native),
                            joints=len(joints), passed=skin_m < LIMIT and joint_m < LIMIT))
    passed = all(row['passed'] for row in results)
    report = dict(status='PASS' if passed else 'FAIL', variation=folder.name, public_ready=False,
                  blender=bpy.app.version_string, tolerance_m=LIMIT, samples=results,
                  glb_sha256=job['sha256'], motion_sha256=diagnostic['motion_sha256'],
                  samples_sha256=hashlib.sha256(data).hexdigest())
    with (folder / 'blender-parity.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(folder.name, report['status'], 'max skin m', max(row['skin_m'] for row in results),
          'max joint m', max(row['joint_m'] for row in results))
    if not passed:
        raise ValueError('Native playback exceeded the 10 µm skin or joint tolerance')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) not in (1, 2) or args[1:] not in ([], ['--factory29']):
        raise SystemExit('Expected diagnostic folder and optional --factory29')
    probe(args[0], factory29=len(args) == 2)
