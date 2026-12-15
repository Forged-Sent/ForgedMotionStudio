"""Evaluate authored LibHand poses using the source Blender weights and bind."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
from libhand_fist_source import BLEND, ROOT, SKELETON, matching_frame, read_binding, verified_sources


GLTF_AXES = np.array(((1., 0., 0.), (0., 0., 1.), (0., -1., 0.)))


def joint_world(local, parents, deltas):
    world = []
    for index, (name, matrix) in enumerate(local):
        rotated = matrix.copy()
        if name in deltas:
            rotated[:3, :3] = matrix[:3, :3] @ deltas[name]
        world.append(world[parents[index]] @ rotated if index in parents else rotated)
    return np.array(world)


def calibrate(rig):
    records, parents = read_binding(SKELETON.read_bytes())
    local, bind = [], []
    for index, (name, xyz, xyzw) in enumerate(records):
        bone = rig.data.bones[name]
        parent = records[parents[index]][0] if index in parents else None
        if (bone.parent.name if bone.parent else None) != parent:
            raise ValueError(f'LibHand bone hierarchy differs at {name}')
        matrix = np.eye(4)
        matrix[:3, :3] = Quaternion((xyzw[3], *xyzw[:3])).normalized().to_matrix()
        matrix[:3, 3] = xyz
        local.append((name, matrix))
        bind.append(np.array(bone.matrix_local))
    bind = np.array(bind)
    ogre = joint_world(local, parents, {})
    old, native = ogre[:, :3, 3], bind[:, :3, 3]
    left, _, right = np.linalg.svd((old - old.mean(0)).T @ (native - native.mean(0)))
    rotation = right.T @ left.T
    if np.linalg.det(rotation) < 0.:
        raise ValueError('Expected a proper rotation between the source bind coordinate systems')
    shift = native.mean(0) - rotation @ old.mean(0)
    adapters = bind[:, :3, :3].transpose(0, 2, 1) @ rotation @ ogre[:, :3, :3]
    return local, parents, bind, adapters, rotation, shift


def source_transform(rig, request):
    bones = rig.data.bones
    wrist, middle, index, little = (np.array(bones[name].head_local) for name in
                                    ('metacarpals', 'finger3joint1', 'finger4joint1', 'finger1joint1'))
    # The precurled neutral middle finger identifies which side of the palm is volar.
    volar = np.array(bones['finger3joint3'].tail_local) - middle
    frame = matching_frame(wrist, middle, index, little, volar)
    target = np.array(request['palm_frame'])
    scale = request['palm_span_m'] / np.linalg.norm(middle - wrist)
    linear = scale * target @ frame.T
    origin = np.array(request['wrist'])
    translation = origin - linear @ wrist
    return linear, translation, frame, float(scale), wrist, middle


def angles_between(open_pose, closed_pose, amount):
    return {name: (1. - amount)*start + amount*closed_pose[name] for name, start in open_pose.items()}


def evaluate(rig, skin, calibration, angles):
    local, parents, _, adapters, rotation, shift = calibration
    deltas = {}
    for index, (name, _) in enumerate(local):
        bend, side, twist = angles.get(name, (0., 0., 0.))
        # LibHand saves [bend, side, twist] but builds X-bend, Y-twist, Z-side.
        source = np.array(Matrix.Rotation(bend, 3, 'X') @ Matrix.Rotation(twist, 3, 'Y') @
                          Matrix.Rotation(side, 3, 'Z'))
        deltas[name] = source
        adapter = adapters[index]
        bone = rig.pose.bones[name]
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = Matrix((adapter @ source @ adapter.T).tolist()).to_quaternion()
    bpy.context.view_layer.update()
    expected = joint_world(local, parents, deltas)[:, :3, 3] @ rotation.T + shift
    heads = np.array([rig.pose.bones[name].head for name, _ in local])
    evaluated = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    surface = evaluated.to_mesh()
    try:
        to_rig = rig.matrix_world.inverted() @ evaluated.matrix_world
        normal_to_rig = to_rig.to_3x3().inverted().transposed()
        points = np.array([to_rig @ vertex.co for vertex in surface.vertices])
        normals = np.array([normal_to_rig @ vertex.normal for vertex in surface.vertices])
    finally:
        evaluated.to_mesh_clear()
    return points, normals, float(np.linalg.norm(heads - expected, axis=1).max())


def write_native(folder):
    request = json.loads((folder / 'input.json').read_bytes())
    sources, poses = verified_sources()
    bpy.ops.wm.open_mainfile(filepath=str(BLEND), load_ui=False, use_scripts=False)
    rig, skin = bpy.data.objects['Armature'], bpy.data.objects['hand_mesh']
    if (len(skin.modifiers) != 1 or skin.modifiers[0].type != 'ARMATURE'
            or skin.modifiers[0].object != rig or skin.modifiers[0].use_deform_preserve_volume
            or any(bone.constraints for bone in rig.pose.bones)):
        raise ValueError('Expected the original LibHand linear-blend skin')
    calibration = calibrate(rig)
    names = [name for name, _ in calibration[0]]
    linear, translation, frame, scale, wrist, middle = source_transform(rig, request)
    skin.data.calc_loop_triangles()
    faces = np.array([triangle.vertices[:] for triangle in skin.data.loop_triangles], dtype=np.int32)
    mirrored = np.linalg.det(linear) < 0.
    if mirrored:
        faces = faces[:, [0, 2, 1]]
    groups = {group.index: names.index(group.name) for group in skin.vertex_groups if group.name in names}
    weights = np.zeros((len(skin.data.vertices), len(names)), dtype=np.float32)
    for vertex in skin.data.vertices:
        for group in vertex.groups:
            if group.group in groups:
                weights[vertex.index, groups[group.group]] = group.weight

    # The original open preset bends the wrist through the metacarpals control.
    # Lock that joint to the relaxed preset for a matched wrist comparison.
    source_open_wrist = poses['open']['metacarpals'].tolist()
    poses['open']['metacarpals'] = poses['relaxed']['metacarpals']
    poses['half'] = angles_between(poses['open'], poses['closed'], .5)
    payload = dict(faces=faces, weights=weights, names=np.array(names),
                   rest_bone_heads=calibration[2][:, :3, 3] @ linear.T + translation)
    posed_errors = {}
    for name, pose in poses.items():
        points, normals, source_error = evaluate(rig, skin, calibration, pose)
        if len(points) != len(weights) or not np.isfinite(points).all():
            raise ValueError(f'Unexpected native mesh at {name}')
        posed_errors[name] = scale * source_error
        transformed = normals @ (linear / scale).T
        lengths = np.linalg.norm(transformed, axis=1)
        if not np.isfinite(lengths).all() or min(lengths) < 1e-10:
            raise ValueError(f'Invalid native normals at {name}')
        payload[name] = points @ linear.T + translation
        payload[name + '_normals'] = transformed / lengths[:, None]
    if max(posed_errors.values()) >= request['parity_tolerance_m']:
        raise ValueError('Authored joint positions disagree with independent OGRE forward kinematics')
    if verified_sources()[0] != sources:
        raise ValueError('LibHand source changed during the comparison')

    with (folder / 'native-surfaces.npz').open('xb') as destination:
        np.savez_compressed(destination, **payload)
    result = dict(blender=bpy.app.version_string, sources=sources, positions=len(weights), triangles=len(faces),
                  maximum_influences=int((weights > 1e-8).sum(1).max()),
                  vertices_above_four_influences=int(((weights > 1e-8).sum(1) > 4).sum()),
                  native_skinning='source linear blend', ogre_joint_errors_m=posed_errors,
                  original_open_wrist_radians=source_open_wrist,
                  pose_radians={name: {bone: radians.tolist() for bone, radians in pose.items()}
                                for name, pose in poses.items()},
                  source_anchor=wrist.tolist(), source_middle_mcp=middle.tolist(), frame=frame.tolist(),
                  source_to_mpfb_linear=linear.tolist(), translation_m=translation.tolist(),
                  scale_m_per_unit=scale, mirrored=bool(mirrored), winding_reversed=bool(mirrored))
    with (folder / 'native.json').open('x', encoding='utf-8') as destination:
        json.dump(result, destination, indent=2, allow_nan=False)


def import_static(folder):
    """Check the rendered mesh positions after a fresh native Blender import."""
    from mathutils import Vector, kdtree

    def nearest_one_way(a, b):
        tree = kdtree.KDTree(len(b))
        for i, point in enumerate(b):
            tree.insert(Vector(point), i)
        tree.balance()
        return max(tree.find(Vector(point))[2] for point in a)

    report = {}
    with np.load(folder / 'native-surfaces.npz', allow_pickle=False) as archive:
        for name in ('open', 'relaxed', 'half', 'closed'):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(folder / f'libhand-{name}.glb'))
            (mesh,) = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
            imported = np.array([GLTF_AXES @ (mesh.matrix_world @ vertex.co) for vertex in mesh.data.vertices])
            source = archive[name]
            report[name] = max(nearest_one_way(source, imported), nearest_one_way(imported, source))
    with (folder / 'blender-import.json').open('x', encoding='utf-8') as destination:
        json.dump(dict(blender=bpy.app.version_string, symmetric_vertex_error_m=report), destination, indent=2)


if __name__ == '__main__':
    command, location = sys.argv[sys.argv.index('--') + 1:]
    if command not in ('evaluate', 'import'):
        raise ValueError('Expected evaluate or import')
    target = Path(location).resolve()
    if target.parent != (ROOT / 'outputs/hand-capabilities').resolve():
        raise ValueError('Expected a hand capabilities output folder')
    action = write_native if command == 'evaluate' else import_static
    action(target)
