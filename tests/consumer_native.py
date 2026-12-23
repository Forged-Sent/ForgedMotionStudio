"""Manual Blender replay at film ticks, half ticks, packed keys and independent offsets."""

import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from consumer_bundle import MAX_BYTES, MAX_JSON, destination, read_limited, reopen
from carry_native import positions
from fns_crosswalk import BODYWEIGHT
from hand_capabilities_validate import Clip, body, load, posed_vertices
from hand_grip_motion_native import symmetric_distance
from qa_glb import WATCH
from squat_pelvis_consumers import maximum_distance
from squat_portable import digest, json_record, require


def sample_clock(clip, view):
    """Do not snap binary key times to the rational film grid."""
    fps = view['fps']
    ticks = {i / (2 * fps): i for i in range(2 * view['frames'] + 1)}
    keys = {float(t) for track in clip.tracks.values() for times, _, _ in track.values() for t in times}
    require(keys and min(keys) == 0 and max(keys) == clip.duration, 'Missing packed endpoints')
    rng = Random(20261216016)
    offsets = {.413, 1.383, 1.25 / fps, 17.413 / fps, (view['frames'] - 1.25) / fps,
               *(rng.uniform(.003, clip.duration - .003) for _ in range(31))}
    require(len(offsets) == 36 and all(min(abs(t - k) for k in keys | ticks.keys()) > 1e-6 for t in offsets),
            'Irregular witness too close to a key or half-frame')
    for t in sorted(keys | ticks.keys() | offsets):
        yield dict(time_s=t, tick=ticks.get(t), packed_key=t in keys, irregular=t in offsets)


def compare(path, view):
    """Keep the original symmetric and watched-head checks alongside indexed comparisons."""
    gltf, blob = load(path)
    clip, data = Clip(gltf, blob), body(gltf, blob)
    require(len(gltf['skins']) == 1 and len(gltf['skins'][0]['joints']) == 163
            and clip.duration == view['duration_s'], 'Incorrect rig or animation duration')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = view['fps']
    bpy.ops.import_scene.gltf(filepath=str(path), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    mesh, = [o for o in scene.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']

    names = data['names']
    require(mesh.find_armature() == rig and len(set(names)) == 163 and set(names) == set(rig.pose.bones.keys()),
            'Wrong rig or joint set')
    watched = [names.index(n) for n in WATCH]
    require(len(watched) == 17, 'Incomplete watched joint list')
    rest, _ = maximum_distance(positions(mesh), data['attributes']['POSITION'])
    corners = np.empty(data['tri'].size, dtype=np.int32)
    rows = []
    for sample in sample_clock(clip, view):
        t = sample['time_s']
        frame = t * view['fps'] if sample['tick'] is None else sample['tick'] / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        require(len(evaluated.data.polygons) == len(data['tri']) and len(evaluated.data.loops) == len(corners),
                'Triangle count changed')
        evaluated.data.loops.foreach_get('vertex_index', corners)
        require(np.array_equal(corners.reshape(-1, 3), data['tri']), 'Indexed triangle correspondence failed')
        native = positions(evaluated)
        world = clip.world(t)
        expected = posed_vertices(data, world)
        require(len(native) == len(expected) == 70325, 'Incomplete native geometry')
        indexed, vertex = maximum_distance(native, expected)
        heads = np.asarray([rig.matrix_world @ rig.pose.bones[n].head for n in names])[:, (0, 2, 1)] * [1., 1., -1.]
        target = np.array([np.asarray(world[i])[:3, 3] for i in data['joints']])
        joint, index = maximum_distance(heads, target)
        rows.append(dict(**sample, max_joint_error_m=maximum_distance(heads[watched], target[watched])[0],
                         all_heads_m=joint, worst_joint=names[index], indexed_m=indexed, worst_vertex=vertex,
                         symmetric_vertex_set_m=symmetric_distance(native, expected)))
    return rows, rest, len(data['tri'])


def main():
    folder, expected, output = sys.argv[sys.argv.index('--') + 1:]
    out = destination(Path(output))
    require(out.suffix == '.json' and not out.exists(), 'Choose a new JSON report')
    catalog = read_limited(Path(folder) / 'catalog.json', MAX_JSON)
    require(digest(catalog) == expected, 'Wrong catalog SHA-256')
    checksum = json_record(catalog)['films'][0]['bundle']['sha256']
    require(len(checksum) == 64 and all(c in '0123456789abcdef' for c in checksum), 'Invalid bundle digest')
    raw = read_limited(Path(folder) / (checksum + '.zip'), MAX_BYTES)
    manifest, plan = reopen(raw, catalog, expected, 'Goblet Squat', BODYWEIGHT)
    model, = [r for r in plan['members'] if r['role'] == 'model']
    # Only the verified model range is copied, always to a fresh, fixed-name scratch file.
    view = plan['film']['presentation']
    with TemporaryDirectory(dir=out.parent) as scratch:
        path = Path(scratch) / 'model.glb'
        path.write_bytes(raw[model['start']:model['start'] + model['bytes']])
        require(digest(path.read_bytes()) == model['sha256'], 'Scratch model differs')
        rows, rest, triangles = compare(path, view)
    maximum = max(rest, max(row[key] for row in rows for key in
                            ('max_joint_error_m', 'symmetric_vertex_set_m', 'all_heads_m', 'indexed_m')))
    report = dict(status='PASS' if maximum < 1e-5 else 'FAIL', tolerance_m=1e-5, maximum_m=maximum,
                  blender=bpy.app.version_string, catalog_sha256=expected, archive_sha256=checksum,
                  film_id=manifest['film_id'], glb_sha256=model['sha256'], presentation=view, samples=rows,
                  blender_build=bpy.app.build_hash.decode('ascii'), rest_m=rest, triangles=triangles,
                  vertices=70325, watched_joints=17, joints=163, public_ready=False,
                  scope='Indexed and nearest positions and joint heads. No appearance or movement approval.')
    with out.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    require(report['status'] == 'PASS', 'Native Blender comparison failed')
    print(f'PASS {len(rows)} samples, maximum {maximum * 1e6:.6f} micrometres')


if __name__ == '__main__':
    main()
