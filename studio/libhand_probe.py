"""Read-only LibHand Blender compatibility inventory; never saves the source file."""
import bpy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'work/hand-research/libhand/hand_model/blender/hand.blend'
out=ROOT/'outputs/hand-research/libhand-inventory.json'
before=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
report={'schema':'libhand-inventory/1','source_sha256':before,'blender':bpy.app.version_string,
        'objects':[],'actions':[],'approval':'UNAPPROVED','scope':'Native load and inventory only; no MPFB replacement'}
for o in bpy.data.objects:
    row={'name':o.name,'type':o.type,'dimensions':list(o.dimensions)}
    if o.type=='ARMATURE':
        row['bones']=[{'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local),'parent':b.parent.name if b.parent else None} for b in o.data.bones]
    if o.type=='MESH':
        row.update(vertices=len(o.data.vertices),polygons=len(o.data.polygons),modifiers=[{'type':m.type,'name':m.name} for m in o.modifiers])
    report['objects'].append(row)
for a in bpy.data.actions:
    report['actions'].append({'name':a.name,'frame_range':list(a.frame_range)})
report['source_unchanged']=before==hashlib.sha256(source.read_bytes()).hexdigest()
with out.open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
