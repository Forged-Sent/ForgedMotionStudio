"""Compare the axillary seam's exported and native Blender corner normals on matched triangles."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np


# Worst native seam in the independent 238-face review of the two historical chest hinges.
FACES = [62839, 62703]


def unit(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if not np.isfinite(lengths).all() or (lengths < 1e-10).any():
        raise ValueError('Unusable normal at an axillary witness')
    return vectors/lengths


def degrees(a, b):
    return np.rad2deg(np.arccos(np.clip((unit(a)*unit(b)).sum(axis=-1), -1., 1.)))


def native(model, time, expected_path, result_path, merge):
    """Blender can reorder and merge vertices. Match each of the six corners by its posed position."""
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(model), bone_heuristic='BLENDER', merge_vertices=merge)
    frame = time*scene.render.fps
    scene.frame_set(int(frame), subframe=frame-int(frame))
    bpy.context.view_layer.update()
    obj, = [obj for obj in scene.objects if obj.type == 'MESH' and any(m.type == 'ARMATURE' for m in obj.modifiers)]
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    matrix = np.asarray(evaluated.matrix_world)
    to_gltf = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
    points = np.empty(len(mesh.vertices)*3, dtype='f4')
    mesh.vertices.foreach_get('co', points)
    points = (points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]) @ to_gltf.T
    loops = np.empty(len(mesh.loops), dtype='i4')
    mesh.loops.foreach_get('vertex_index', loops)
    if len(loops) != len(mesh.polygons)*3:
        raise ValueError('Expected a triangulated native mesh')
    triangles = points[loops.reshape(-1, 3)]
    centers = triangles.mean(axis=1)
    expected = np.load(expected_path, allow_pickle=False)
    faces = [int(np.linalg.norm(centers-c, axis=1).argmin()) for c in expected.mean(axis=1)]
    if len(set(faces)) != len(expected):
        raise ValueError('Ambiguous native face correspondence')
    delta = np.linalg.norm(expected[:, :, None]-triangles[faces][:, None], axis=-1)
    order = delta.argmin(axis=-1)
    if not np.all(np.sort(order, axis=1) == [0, 1, 2]):
        raise ValueError('Ambiguous native corner correspondence')
    normals = np.empty(len(mesh.corner_normals)*3, dtype='f4')
    mesh.corner_normals.foreach_get('vector', normals)
    normals = unit(normals.reshape(-1, 3) @ np.linalg.inv(matrix[:3, :3]) @ to_gltf.T)
    reordered = normals.reshape(-1, 3, 3)[faces][np.arange(len(faces))[:, None], order]
    np.savez(result_path, normals=reordered, error_m=delta.min(axis=-1).max(), faces=faces,
             version=bpy.app.version_string, build=bpy.app.build_hash.decode())


def compare(model, time, report, merge):
    from hand_axillary_support import PARENT, PINS
    from hand_capabilities import digest
    from hand_capabilities_validate import Clip, body, posed_vertices
    from hand_contact_alignment import static_morphed_body
    from hand_coupled_grip_ik import skinned_mesh
    from hand_grip_motion import PARITY_LIMIT_M
    from hand_reusable import skin_linear
    from heatsy_gltf import accessor, load
    from squat_contact_build import BLENDER

    if report.exists():
        raise FileExistsError(report)
    if digest(PARENT/'held.glb') != PINS['held.glb']:
        raise ValueError('The original lattice topology is required to locate the seam')
    control = body(*load(PARENT/'held.glb'))
    gltf, binary = load(model)
    data = body(gltf, binary)
    np.testing.assert_array_equal(data['tri'], control['tri'])
    np.testing.assert_array_equal(data['attributes']['POSITION'], control['attributes']['POSITION'])
    clip = Clip(gltf, binary)
    if not 0 <= time <= clip.duration:
        raise ValueError('Sample time is outside the supplied clip')
    world = clip.world(time)
    tri = data['tri'][FACES]
    positions = posed_vertices(static_morphed_body(gltf, binary, data), world)[tri]
    mesh = skinned_mesh(gltf)
    node, = [n for n in gltf['nodes'] if 'skin' in n]
    normals = data['attributes']['NORMAL'].astype(float)
    for weight, target in zip(node.get('weights', mesh['weights']), mesh['primitives'][0]['targets']):
        if weight and 'NORMAL' in target:
            normals += weight*accessor(gltf, binary, target['NORMAL'])
    exported = unit(np.einsum('nij,nj->ni', skin_linear(data, world), normals)[tri])
    _, weld = np.unique(np.round(control['attributes']['POSITION'], 7), axis=0, return_inverse=True)
    left, right = np.where(weld[tri[0], None] == weld[tri[1]])
    if len(left) != 2:
        raise ValueError('Expected two welded corners at the shared edge')
    report.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=report.parent) as tmp:
        expected, measured = (Path(tmp)/name for name in ('expected.npy', 'measured.npz'))
        np.save(expected, positions, allow_pickle=False)
        subprocess.run([str(BLENDER), '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
                        '--python', str(Path(__file__).resolve()), '--', 'native', str(model.resolve()), str(time),
                        str(expected.resolve()), str(measured.resolve()), str(int(merge))], check=True)
        with np.load(measured, allow_pickle=False) as result:
            error = float(result['error_m'])
            if not 0 <= error < PARITY_LIMIT_M:
                raise ValueError('The native face positions do not match the exported witnesses')
            native_normals = result['normals']
            observation = dict(model_sha256=digest(model), time_s=time, source_faces=FACES, welds=weld[tri[0, left]].tolist(),
                               native_faces=result['faces'].tolist(), max_corner_position_error_m=error,
                               blender=str(result['version']), build=str(result['build']), merge_vertices=merge,
                               exported_seam_deg=degrees(exported[0, left], exported[1, right]).tolist(),
                               native_seam_deg=degrees(native_normals[0, left], native_normals[1, right]).tolist(),
                               corner_disagreement_deg=degrees(exported, native_normals).tolist(), human_review='pending')
    with report.open('x', encoding='utf-8') as stream:
        json.dump(observation, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print('Measured welded seam (degrees)', observation['exported_seam_deg'], observation['native_seam_deg'])


if __name__ == '__main__':
    if '--' in sys.argv:
        command, model, time, expected, measured, merge = sys.argv[sys.argv.index('--')+1:]
        if command != 'native':
            raise ValueError('Expected native readback')
        native(Path(model), float(time), Path(expected), Path(measured), bool(int(merge)))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('model', type=Path)
        parser.add_argument('time_s', type=float)
        parser.add_argument('new_report', type=Path)
        parser.add_argument('--merge-vertices', action='store_true')
        args = parser.parse_args()
        compare(args.model, args.time_s, args.new_report, args.merge_vertices)
