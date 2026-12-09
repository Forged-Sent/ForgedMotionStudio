"""Blender worker for hand_axilla_native.py; the saved review needs no Python callbacks."""
import hashlib
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector, kdtree
import numpy as np


TO_GLTF = np.array([[1., 0., 0.], [0., 0., 1.], [0., -1., 0.]])
MATERIAL_NORMAL = 'glTF grip normal'
TRANSPORT = 'Skin material normals'
PROBE = 'Material normal endpoints'
POSITION_LIMIT_M = 1e-5
# The baseline bind readback measured 0.0284 degrees on the reference patch.
NORMAL_LIMIT_DEG = .05


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value):
    length = np.linalg.norm(value, axis=-1, keepdims=True)
    if not np.isfinite(length).all() or np.min(length) < 1e-8:
        raise ValueError('Missing or nonfinite material normal')
    return value / length


def angle(a, b):
    # Chord length retains precision for the near-parallel seam normals.
    return np.degrees(2*np.arcsin(np.clip(np.linalg.norm(normalized(a)-normalized(b), axis=-1)/2, 0, 1)))


def array(collection, key, width, dtype):
    values = np.empty(len(collection)*width, dtype=dtype)
    collection.foreach_get(key, values)
    return values.reshape(-1, width)


def surface(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh, matrix = evaluated.data, np.asarray(evaluated.matrix_world)
    points = array(mesh.vertices, 'co', 3, 'f4')
    return mesh, matrix, (points@matrix[:3, :3].T + matrix[:3, 3])@TO_GLTF.T


def correspondence(obj, ref):
    mesh, _, points = surface(obj)
    tri = ref['tri']
    if len(mesh.polygons) != len(tri) or len(mesh.loops) != 3*len(tri):
        raise ValueError('Unexpected native topology')
    vertices = array(mesh.loops, 'vertex_index', 1, 'i4').reshape(-1, 3)
    points_by_face = points[vertices]
    centers = kdtree.KDTree(len(tri))
    for i, center in enumerate(points_by_face.mean(axis=1)):
        centers.insert(center, i)
    centers.balance()
    expected = ref['points'][tri]
    faces = np.fromiter((centers.find(center)[1] for center in expected.mean(axis=1)), int, count=len(tri))
    delta = np.linalg.norm(expected[:, :, None] - points_by_face[faces, None], axis=-1)
    corner = delta.argmin(axis=-1)
    if (len(np.unique(faces)) != len(tri) or not np.all(np.sort(corner, axis=1) == [0, 1, 2])
            or delta.min(axis=-1).max() >= POSITION_LIMIT_M):
        raise ValueError('Cannot match all source triangles and native face corners')
    loops = 3*faces[:, None] + corner
    native_vertex = vertices.ravel()[loops]
    gltf_by_native = np.full(len(points), -1)
    gltf_by_native[native_vertex] = tri
    if (len(points) != len(ref['points']) or np.any(gltf_by_native < 0)
            or not np.array_equal(gltf_by_native[native_vertex], tri)):
        raise ValueError('Unexpected welded or split native vertex at a material normal')
    return loops, gltf_by_native


def geometry_modifier(obj, name):
    tree = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    modifier = obj.modifiers.new(name, 'NODES')
    modifier.node_group = tree
    source = tree.nodes.new('NodeGroupInput')
    sink = tree.nodes.new('NodeGroupOutput')
    source.location, sink.location = (-780, 220), (480, 220)
    return tree, source, sink


def transport(body, ref, gltf_by_native):
    # A normal's anchored endpoints receive the same four weights. Subtraction
    # after the armature cancels bone translations, leaving the glTF skin's
    # weighted linear transform. The hidden endpoint copy shares the mesh,
    # fixed grip shape keys, vertex groups, armature and animation of the body.
    attr = body.data.attributes.new(MATERIAL_NORMAL, 'FLOAT_VECTOR', 'POINT')
    local = ref['normal'][gltf_by_native] @ TO_GLTF
    if not np.allclose(np.asarray(body.matrix_world)[:3, :3], np.eye(3), atol=1e-6):
        raise ValueError('Expected the original axis-converted MPFB mesh')
    attr.data.foreach_set('vector', np.ascontiguousarray(local, dtype='f4').ravel())
    tip = body.copy()
    tip.name = PROBE
    body.users_collection[0].objects.link(tip)
    tip.hide_render = True
    tip.hide_set(True)
    tree, source, sink = geometry_modifier(tip, 'Offset each endpoint in bind space')
    tip.modifiers.move(len(tip.modifiers)-1, 0)
    attribute = tree.nodes.new('GeometryNodeInputNamedAttribute')
    attribute.data_type = 'FLOAT_VECTOR'
    attribute.inputs['Name'].default_value = MATERIAL_NORMAL
    attribute.location = (-780, -40)
    offset = tree.nodes.new('GeometryNodeSetPosition')
    offset.location = (-50, 220)
    tree.links.new(source.outputs['Geometry'], offset.inputs['Geometry'])
    tree.links.new(attribute.outputs['Attribute'], offset.inputs['Offset'])
    tree.links.new(offset.outputs['Geometry'], sink.inputs['Geometry'])

    tree, source, sink = geometry_modifier(body, TRANSPORT)
    endpoint = tree.nodes.new('GeometryNodeObjectInfo')
    endpoint.inputs['Object'].default_value = tip
    endpoint.location = (-780, -10)
    index = tree.nodes.new('GeometryNodeInputIndex')
    index.location = (-780, -420)
    position = tree.nodes.new('GeometryNodeInputPosition')
    position.location = (-780, -320)
    sample = tree.nodes.new('GeometryNodeSampleIndex')
    sample.domain, sample.data_type = 'POINT', 'FLOAT_VECTOR'
    sample.location = (-520, 0)
    tree.links.new(endpoint.outputs['Geometry'], sample.inputs['Geometry'])
    tree.links.new(index.outputs['Index'], sample.inputs['Index'])
    tree.links.new(position.outputs['Position'], sample.inputs['Value'])
    vector = tree.nodes.new('ShaderNodeVectorMath')
    vector.operation = 'SUBTRACT'
    vector.location = (-280, 0)
    tree.links.new(sample.outputs['Value'], vector.inputs[0])
    tree.links.new(position.outputs['Position'], vector.inputs[1])
    setter = tree.nodes.new('GeometryNodeSetMeshNormal')
    setter.mode, setter.domain = 'FREE', 'POINT'
    setter.location = (100, 220)
    tree.links.new(source.outputs['Geometry'], setter.inputs['Mesh'])
    tree.links.new(vector.outputs['Vector'], setter.inputs['Custom Normal'])
    tree.links.new(setter.outputs['Mesh'], sink.inputs['Geometry'])


def review_camera(scene, bind):
    # Same 40-degree oblique camera as the original 714-corner comparison.
    target = np.array([.197939873689, 1.302961372855, .009212368121] if bind else
                      [.176226057696, 1.309680649848, .017951909401])
    eye = target + [.009797958971, -.097979589711, .068585712798]
    eye, target = Vector(eye@TO_GLTF), Vector(target@TO_GLTF)
    back = (eye-target).normalized()
    right = Vector((0, 0, 1)).cross(back).normalized()
    transform = Matrix((right, back.cross(right), back)).transposed().to_4x4()
    transform.translation = eye
    camera = bpy.data.cameras.new('Axillary review')
    obj = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(obj)
    scene.camera = obj
    obj.matrix_world = transform
    camera.clip_start, camera.angle = .001, radians(40)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.display.render_aa = '16'
    scene.display.shading.color_type = 'OBJECT'
    scene.display.shading.show_specular_highlight = False
    scene.display.shading.background_type = 'WORLD'
    scene.world = bpy.data.worlds.new('Reference background')
    scene.world.color = (.021, .029, .041)
    scene.render.image_settings.color_mode = 'RGB'
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False


def build(model, expected, scene_path, ref):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(model), bone_heuristic='BLENDER')
    scene.frame_set(0)
    body, = [obj for obj in scene.objects if obj.type == 'MESH' and any(m.type == 'ARMATURE' for m in obj.modifiers)]
    _, gltf_by_native = correspondence(body, ref)
    review_camera(scene, scene_path.stem == 'bind')
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.color = (.71, .64, .54, 1.) if obj == body else (.22, .30, .39, 1.)
    transport(body, ref, gltf_by_native)
    body['normal_source_sha256'] = expected
    scene.frame_start = 0
    scene.frame_end = max(1, round(ref['times'][-1]*scene.render.fps))
    text = bpy.data.texts.new('Internal review and attribution')
    text.write(model.with_name('ATTRIBUTION.md').read_text(encoding='utf-8'))
    text.write('\nSource GLB SHA-256 ' + expected + '\nMaterial normals follow the live armature. '
               'The original default import is a separate appearance control. Human review is pending.\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path), compress=True)


def verify(scene_path, expected, ref):
    scene = bpy.context.scene
    body, = [obj for obj in scene.objects if TRANSPORT in obj.modifiers]
    if body.get('normal_source_sha256') != expected:
        raise ValueError('Unexpected source identity on reopened body')
    modifier = body.modifiers[TRANSPORT]
    endpoint = scene.objects.get(PROBE)
    if (not modifier.show_viewport or not modifier.show_render or endpoint is None
            or not endpoint.hide_render or not endpoint.hide_get() or endpoint.data != body.data):
        raise ValueError('Expected live material normal transport and its hidden, shared-mesh endpoint copy')
    scene.frame_set(0)
    loops, gltf_by_native = correspondence(body, ref)
    by_source = np.argsort(gltf_by_native)
    tri, faces = ref['tri'], ref['faces']
    rest, normal = ref['rest'], ref['normal']
    weights, joints = ref['weights'], ref['joints']
    times, operators = ref['times'], ref['operators']
    seam_faces, seam = ref['seam_faces'], ref['seam']
    seam_loops = loops[seam_faces[:, None], seam]
    seam_vertices = tri[seam_faces[:, None], seam]
    worst, worst_surface, rows = 0., 0., []
    for i, time in enumerate(times):
        frame = float(time)*scene.render.fps
        scene.frame_set(int(frame), subframe=frame-int(frame))
        # Whole shell at quarter seconds and two extra between-key times. Keep every patch corner on
        # the 64 Hz grid, including the return and loop boundary.
        full = i % 16 == 0 or i in (17, 93)
        selected = np.arange(len(tri)) if full else faces
        ids, inverse = np.unique(tri[selected], return_inverse=True)
        transform = np.einsum('vs,vsij->vij', weights[ids], operators[i][joints[ids]])
        target_norm = normalized(np.einsum('vij,vj->vi', transform[:, :3, :3], normal[ids]))
        target_pos = np.einsum('vij,vj->vi', transform[:, :3, :3], rest[ids]) + transform[:, :3, 3]
        target_seam = target_norm[np.searchsorted(ids, seam_vertices)]
        expected_step = angle(*target_seam)
        phases = {}
        for label, enable in [('default_import', False), ('transported', True)]:
            modifier.show_viewport = enable
            bpy.context.view_layer.update()
            mesh, matrix, points = surface(body)
            cn = array(mesh.corner_normals, 'vector', 3, 'f4')
            native = cn[loops[selected]] @ np.linalg.inv(matrix[:3, :3]) @ TO_GLTF.T
            errors = angle(native, target_norm[inverse.reshape(-1, 3)])
            steps = angle(*cn[seam_loops])
            position_error = float(np.linalg.norm(points[by_source[ids]]-target_pos, axis=1).max())
            phases[label] = dict(max_corner_error_deg=float(errors.max()),
                                 patch_max_deg=float(errors[faces if full else slice(None)].max()),
                                 witness_step_deg=steps.tolist(), max_position_error_m=position_error)
            if enable:
                if not np.array_equal(initial, points):
                    raise ValueError('Normal modifier changed a native body position')
                worst = max(worst, float(errors.max()))
                worst_surface = max(worst_surface, position_error)
            else:
                initial = points
            if len(times) == 1 or i == 64:
                modifier.show_render = enable
                scene.render.filepath = str(scene_path.parent / (label+'.png'))
                bpy.ops.render.render(write_still=True)
        rows.append(dict(time_s=float(time), faces=len(selected), gltf_step_deg=expected_step.tolist(), **phases))
    passed = worst <= NORMAL_LIMIT_DEG and worst_surface < POSITION_LIMIT_M
    report = dict(status='PASS' if passed else 'PARTIAL', glb_sha256=expected, blend_sha256=digest(scene_path),
                  blender=bpy.app.version_string, build=bpy.app.build_hash.decode(),
                  normal_limit_deg=NORMAL_LIMIT_DEG, position_limit_m=POSITION_LIMIT_M,
                  max_corner_error_deg=worst, max_surface_error_m=worst_surface,
                  unchanged_native_positions=len(by_source), patch_faces=len(faces), samples=rows,
                  movement_approved=False, appearance_approved=False, public_ready=False)
    (scene_path.parent / 'readback.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    operation, model, expected, scene_path, reference = sys.argv[sys.argv.index('--')+1:]
    model, scene_path = Path(model), Path(scene_path)
    if digest(model) != expected:
        raise ValueError('Native worker received different GLB bytes')
    with np.load(reference, allow_pickle=False) as ref:
        if operation == 'build':
            build(model, expected, scene_path, ref)
        elif operation == 'verify':
            verify(scene_path, expected, ref)
        else:
            raise ValueError('Expected build or verify')
