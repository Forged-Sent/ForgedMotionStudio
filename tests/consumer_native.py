"""Manual Blender check of a private squat ZIP on every video frame and halfway between frames."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from consumer_bundle import MAX_BYTES, MAX_JSON, destination, read_limited, reopen
from fns_crosswalk import BODYWEIGHT
from hand_capabilities_validate import Clip, body, load, posed_vertices
from hand_grip_motion_native import symmetric_distance
from qa_glb import WATCH
from squat_portable import digest, json_record, require


def compare(path, view):
    """Use the original symmetric vertex-set and watched-head metric at the film's clock."""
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

    def yup(points):
        return np.asarray(points)[:, (0, 2, 1)] * np.array([1., 1., -1.])

    rows = []
    for tick in range(2 * view['frames'] + 1):
        t = tick / (2 * view['fps'])
        scene.frame_set(tick // 2, subframe=(tick % 2) / 2)
        evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points = np.empty((len(evaluated.data.vertices), 3), dtype=np.float32)
        evaluated.data.vertices.foreach_get('co', points.ravel())
        matrix = np.asarray(evaluated.matrix_world)
        native = yup(points @ matrix[:3, :3].T + matrix[:3, 3])
        world = clip.world(t)
        expected = posed_vertices(data, world)
        require(len(native) == len(expected) == 70325 and len(WATCH) == 17, 'Incomplete native geometry')
        heads = yup([rig.matrix_world @ rig.pose.bones[n].head for n in WATCH])
        target = np.array([np.asarray(world[clip.by_name[n]])[:3, 3] for n in WATCH])
        error = float(np.linalg.norm(heads - target, axis=1).max())
        require(np.isfinite(error), 'Nonfinite joint error')
        rows.append(dict(time_s=t, tick=tick, max_joint_error_m=error,
                         symmetric_vertex_set_m=symmetric_distance(native, expected)))
    return rows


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
        rows = compare(path, view)
    maximum = max(max(row['max_joint_error_m'], row['symmetric_vertex_set_m']) for row in rows)
    report = dict(status='PASS' if maximum < 1e-5 else 'FAIL', tolerance_m=1e-5, maximum_m=maximum,
                  blender=bpy.app.version_string, catalog_sha256=expected, archive_sha256=checksum,
                  film_id=manifest['film_id'], glb_sha256=model['sha256'], presentation=view, samples=rows,
                  vertices=70325, watched_joints=17, public_ready=False,
                  scope='Symmetric nearest vertices and joint heads. No indexed or appearance verdict.')
    with out.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    require(report['status'] == 'PASS', 'Native Blender comparison failed')
    print(f'PASS {len(rows)} samples, maximum {maximum * 1e6:.6f} micrometres')


if __name__ == '__main__':
    main()
