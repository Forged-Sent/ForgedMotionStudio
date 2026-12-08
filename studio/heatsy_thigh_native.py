"""Observe native rest reconstruction while the original eight-pose verifier runs."""

import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from io_scene_gltf2.blender.imp.node import BlenderNode
from io_scene_gltf2.blender.imp.vnode import VNode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heatsy_squat_blender as verifier
from heatsy_thigh_basis import PARENT_SHA, SAMPLE_SHA, folder_for
from heatsy_gltf import accessor, load
from heatsy_squat import sample
from heatsy_validate import sha


def whole_surface(out):
    """Independent dense check in native vertex order, qualified at rest first."""
    path = out/'heatsy-squat.glb'
    g, b = load(path)
    attrs = g['meshes'][0]['primitives'][0]['attributes']
    rest = accessor(g, b, attrs['POSITION'])
    obj, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    count = len(rest)
    if len(obj.data.vertices) != count:
        raise ValueError('Native mesh changed size')

    def coordinates(mesh):
        buffer = np.empty((count, 3), dtype=np.float32)
        mesh.vertices.foreach_get('co', buffer.ravel())
        return buffer

    def gltf_axes(points):
        return points[:, [0, 2, 1]] * [1., 1., -1.]

    # This particular importer and pinned primitive preserve vertex order.
    # Prove that order separately from the historical nearest-record sample.
    # Compare each row's three anatomical fields AND its named influences.
    local = gltf_axes(coordinates(obj.data))
    rest_max = float(np.max(abs(local-rest)))
    if not np.isfinite(rest_max) or rest_max >= 1e-5:
        raise ValueError('Index correspondence of native rest positions failed')
    for key, prop, width in [('_PART_ID', 'value', 1), ('_TENDON', 'value', 1), ('_FIBER', 'vector', 3)]:
        values = np.empty((count, width), dtype=np.float32)
        obj.data.attributes[key].data.foreach_get(prop, values.ravel())
        np.testing.assert_allclose(values, accessor(g, b, attrs[key]), rtol=0, atol=1e-7)
    palette = {group.index:group.name for group in obj.vertex_groups}
    names = [g['nodes'][node]['name'] for node in g['skins'][0]['joints']]
    joints, weights = (accessor(g, b, attrs[k]) for k in ('JOINTS_0','WEIGHTS_0'))
    for i, vertex in enumerate(obj.data.vertices):
        actual = {palette[group.group]:group.weight for group in vertex.groups if group.weight > 0}
        expected = {names[j]:w for j, w in zip(joints[i], weights[i]) if w > 0}
        if actual.keys() != expected.keys() or any(abs(expected[n]-v) >= 2e-7 for n,v in actual.items()):
            raise ValueError(f'Native named influences do not match vertex {i}')
    part = accessor(g, b, attrs['_PART_ID']).ravel()
    scene = bpy.context.scene
    rows = []
    for phase in (0, .25, .5, .75, 1, .123, .337, .611):
        frame = phase*3*30
        scene.frame_set(math.floor(frame), subframe=frame-math.floor(frame))
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrix = np.array(evaluated.matrix_world, dtype=np.float32)
        points = gltf_axes(coordinates(evaluated.data) @ matrix[:3, :3].T + matrix[:3, 3])
        expected, _ = sample(g, b, phase*3)
        delta = abs(points-expected)
        if not np.isfinite(delta).all():
            raise ValueError('Nonfinite dense native readback')
        i, axis = np.unravel_index(delta.argmax(), delta.shape)
        rows.append(dict(phase=phase, maximum_component_m=float(delta[i,axis]), vertex=int(i),
                         axis=int(axis), part_id=int(part[i]), vertices_over_limit=int((delta.max(axis=1)>=1e-5).sum())))
    maximum = max(row['maximum_component_m'] for row in rows)
    report = dict(glb_sha256=sha(path), vertices=count, samples=rows, tolerance_m=1e-5,
                  rest_component_m=rest_max, maximum_component_m=maximum, passed=maximum<1e-5)
    (out/'native-whole-surface.json').write_text(json.dumps(report, indent=2))
    print('Dense native surface:', count, 'vertices, maximum', maximum, 'm', flush=True)


def probe(out):
    parent_control = out.name == 'parent-control'
    run = out.parent if parent_control else out
    if run != folder_for(run.name) or any((out/f).exists() for f in ('native-rest.json','blender-parity.json','native-whole-surface.json')):
        raise ValueError('Expected a fresh derivative in the thigh-basis lane')
    timing = json.loads((out/'retarget.json').read_bytes())
    receipt = json.loads((run/'equivalence.json').read_bytes())
    expected = timing['glb_sha256']
    if (sha(out/'heatsy-squat.glb') != expected or (PARENT_SHA if parent_control else receipt['glb_sha256']) != expected or
            receipt['parent_sha256'] != PARENT_SHA or not receipt['geometry_pass'] or
            sha(out/'sample-indices.json') != SAMPLE_SHA or
            (timing['duration'], timing['source_frames'], timing['fps']) != (3, 91, 30)):
        raise ValueError('Expected an identified asset and fresh native evidence')
    create = BlenderNode.create_bones
    records = {}

    def observe(gltf, armature_id):
        create(gltf, armature_id)
        obj = gltf.vnodes[armature_id].blender_object
        for vnode in gltf.vnodes.values():
            if vnode.type != VNode.Bone or vnode.blender_bone_name not in obj.data.bones:
                continue
            name = vnode.blender_bone_name
            intended = np.array(vnode.editbone_arma_mat)
            actual = np.array(obj.data.bones[name].matrix_local)
            parent = gltf.vnodes[vnode.parent]
            relative = np.linalg.solve(np.array(parent.editbone_arma_mat), intended) if parent.type == VNode.Bone else intended
            records[name] = dict(intended=intended.tolist(), native=actual.tolist(),
                                 parent_local_y=relative[:3, 1].tolist(),
                                 maximum_component=float(np.max(abs(intended-actual))),
                                 intended_singular_values=np.linalg.svd(intended[:3,:3], compute_uv=False).tolist(),
                                 native_singular_values=np.linalg.svd(actual[:3,:3], compute_uv=False).tolist())

    verifier.OUT = out
    BlenderNode.create_bones = staticmethod(observe)
    try:
        try:
            verifier.main()
        except AssertionError:
            # Only the identified parent is expected to breach the historical
            # sampled gate. Preserve its FAIL and still measure every vertex.
            if not parent_control or not (out/'blender-parity.json').exists():
                raise
            if json.loads((out/'blender-parity.json').read_bytes())['status'] != 'FAIL':
                raise
        whole_surface(out)
    finally:
        BlenderNode.create_bones = staticmethod(create)
        record = dict(glb_sha256=expected, blender=bpy.app.version_string,
                      blender_build=bpy.app.build_hash.decode('ascii'), bones=records)
        (out/'native-rest.json').write_text(json.dumps(record, indent=2))


if __name__ == '__main__':
    probe(Path(sys.argv[sys.argv.index('--')+1]).resolve())
