"""Compare Blender's imported tee normals with smooth shading on the same rig.

Local Cycles review only. Run in a fresh background process after the ordinary
unmodified import audit. Never save the adjusted scene over the measured GLB.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from athlete_apparel_native import vertices
from athlete_frame_check import frames
from heatsy_gltf import accessor, load


def shade_tee(tee):
    # Blender 4.5 imports custom split normals that can turn inward above
    # the badge after deformation. Keep the other imported layers untouched.
    with bpy.context.temp_override(object=tee, active_object=tee, selected_objects=[tee],
                                   selected_editable_objects=[tee]):
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if tee.data.has_custom_normals:
        raise ValueError('Could not clear imported tee normals')
    tee.data.polygons.foreach_set('use_smooth', np.ones(len(tee.data.polygons), dtype=bool))
    tee.data.update()


def review(capture, out):
    lane = Path(__file__).resolve().parents[1]/'outputs/realistic-athlete'
    model = lane/'apparel-v11/apparel.glb'
    sha = hashlib.sha256(model.read_bytes()).hexdigest()
    if not bpy.app.background or sha != '1d8627330bf8adf70d9ab67a2344f8258b0370d127474b6ce528b1d7fe5f7eaa':
        raise ValueError('Expected background Blender and the reviewed apparel-v11')
    wrist = hashlib.sha256((lane/'wrist-distal-cycle011/wrist-supported.glb').read_bytes()).hexdigest()
    timeline = frames(capture, sha, wrist, 4)
    shots = json.loads((capture/'journey.json').read_bytes())['views'][0]
    if shots['width'] != 960:
        raise ValueError('Expected the 960 Studio camera record')
    out.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(model), bone_heuristic='BLENDER',
                              merge_vertices=False, disable_bone_shape=True)
    tee = scene.objects['Training tee']
    doc, binary = load(model)
    part, = doc['meshes'][1]['primitives']
    ids = accessor(doc, binary, part['indices']).ravel()
    uv = accessor(doc, binary, part['attributes']['TEXCOORD_0'])[ids]
    camera = bpy.data.objects.new('Print review', bpy.data.cameras.new('Print review'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.angle = math.radians(35)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Neutral')
    scene.world.color = (.32, .32, .32)
    for side in (-1, 1):
        light = bpy.data.lights.new('Softbox', 'AREA')
        light.energy, light.size = 55, 2
        obj = bpy.data.objects.new('Softbox', light)
        scene.collection.objects.link(obj)
        obj.location = (side*1.35, side*2, 2.6)
        obj.rotation_euler = (Vector((0,0,1.1))-obj.location).to_track_quat('-Z','Y').to_euler()

    def render(view, seconds, stage):
        shot, = [s for s in shots['captures'] if s['model']==sha and s['time']==seconds
                 and s['view']==view and s['file'].startswith('clothed-')]
        def native(x,y,z):
            return Vector((x,-z,y))
        camera.location = native(*shot['camera'])
        camera.rotation_euler = (native(*shot['target'])-camera.location).to_track_quat('-Z','Y').to_euler()
        path = out/f'{stage}-{view}-{int(seconds)}.png'
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        return dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), studio=shot)

    report = dict(blender=bpy.app.version_string, model=sha, images=[], public_ready=False,
                  human_review='pending', scope='Shading inspection only. Original import remains the geometry control.')
    for stage in ('imported','smooth'):
        if stage == 'smooth':
            shade_tee(tee)
        report[stage] = []
        for t in timeline:
            scene.frame_set(int(30*t), subframe=(30*t)%1)
            deps = bpy.context.evaluated_depsgraph_get()
            mesh = tee.evaluated_get(deps).data
            indices = np.empty(len(mesh.loops), np.int32)
            mesh.loops.foreach_get('vertex_index', indices)
            corners = np.empty((len(mesh.loops),2), np.float32)
            mesh.uv_layers.active.data.foreach_get('uv', corners.ravel())
            corners[:,1] = 1-corners[:,1]
            if not np.array_equal(indices, ids) or not np.all(abs(corners-uv) < 6e-8):
                raise ValueError('Unexpected native tee topology or UVs')
            layers = [vertices(scene.objects[name],deps) for name in ('Human','Training tee','Gym shorts','Graphite eyes')]
            if t==0:
                x,y,z = layers[1][ids].reshape(-1,3,3).mean(1).T
                front = (abs(x)<.15) & (y>1.28) & (y<1.45) & (z>.065)
            faces = np.empty((len(mesh.polygons),3), np.float32)
            split = np.empty((len(mesh.loops),3), np.float32)
            mesh.polygons.foreach_get('normal', faces.ravel())
            mesh.corner_normals.foreach_get('vector', split.ravel())
            dots = np.einsum('ijk,ik->ij', split.reshape(-1,3,3), faces)
            hashes = [hashlib.sha256(p.tobytes()).hexdigest() for p in layers]
            if stage=='smooth' and (hashes != report['imported'][round(24*t)]['positions'] or
                                    not np.all(dots[front]>0)):
                raise ValueError('Changed positions or reversed chest shading')
            report[stage].append(dict(seconds=t, positions=hashes, chest_faces=int(front.sum()),
                chest_min_dot=float(dots[front].min()), reversed_corners=int((dots<0).sum())))
            if t in (0,2):
                report['images'].extend(render(view,t,stage) for view in ('chest','back-print'))
    with (out/'shading.json').open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    review(*map(Path, sys.argv[sys.argv.index('--')+1:]))
