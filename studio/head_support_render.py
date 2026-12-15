"""Matched static prototype renders, always into the isolated derivative lane."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from equipment_paths import output_path
args=sys.argv[sys.argv.index('--')+1:]
source=Path(args[0]).resolve();out=output_path(args[1])
if not out.is_relative_to(ROOT/'outputs/equipment-library/head-support'):
    raise ValueError('Prototype render requires head-support derivative path')
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source),bone_heuristic='BLENDER')
scene=bpy.context.scene;scene.render.fps=30;scene.frame_set(0)
data=bpy.data.cameras.new('Matched inspection');camera=bpy.data.objects.new('Matched inspection',data)
scene.collection.objects.link(camera);scene.camera=camera;data.type='ORTHO'
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.studiolight_rotate_z=.25
scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='WORLD'
scene.display.shading.background_type='WORLD';scene.world=bpy.data.worlds.new('Background');scene.world.color=(.035,.045,.06)
scene.render.image_settings.file_format='PNG'
views={'front':((0,-2,1.32),.52),'side':((2,-.33,1.32),.52),
       'three':((.65,-1.5,1.6),.52),'thumb':((.22,-.65,1.6),.30)}
for name,(location,scale) in views.items():
    target=Vector((0,-.33,1.36));camera.location=location
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.ortho_scale=scale
    for size in (960,320):
        scene.render.resolution_x=size;scene.render.resolution_y=size;scene.render.resolution_percentage=100
        scene.render.filepath=str(out/f'{name}-{size}.png');bpy.ops.render.render(write_still=True)
