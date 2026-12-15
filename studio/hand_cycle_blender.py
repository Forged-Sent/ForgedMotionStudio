"""Five-phase native Blender correspondence for new bare-hand cycle evidence."""
import json
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Matrix,Vector,kdtree

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
from hand_cycle_validate import load_cycle,posed_vertices,manifest_path,candidate_path,sha


def probe(manifest):
    manifest=manifest_path(manifest);mh=sha(manifest);destination=manifest.parent/'blender-parity.json'
    if destination.exists():raise FileExistsError('Refusing to overwrite native evidence')
    rows=json.loads(manifest.read_text())['cases'];records=[];snapshot={manifest:mh,Path(__file__):sha(__file__)}
    for helper in ('studio/hand_cycle_validate.py','studio/hand_capabilities_validate.py','studio/heatsy_gltf.py','pipeline/qa_glb.py'):
        snapshot[ROOT/helper]=sha(ROOT/helper)
    conversion=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
    def nearest(a,b):
        if not len(a) or not len(b) or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Invalid native vertex set')
        tree=kdtree.KDTree(len(b))
        for i,p in enumerate(b):tree.insert(Vector(p),i)
        tree.balance();return max(tree.find(Vector(p))[2] for p in a)
    for row in rows:
        path=candidate_path(manifest.parent,row['glb'])
        if sha(path)!=row['sha256']:raise ValueError('Native input differs from manifest')
        snapshot[path]=row['sha256'];case=load_cycle(path)
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
        bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER')
        rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
        samples=[]
        for t in (0.,1.5,3.,4.5,6.):
            bpy.context.scene.frame_set(round(t*30));bpy.context.view_layer.update()
            world=case['clip'].world(t);decoded=posed_vertices(case['data'],world)
            native_joints=np.array([conversion@(rig.matrix_world@rig.pose.bones[n].head) for n in case['data']['names']])
            expected_joints=np.array([np.asarray(world[i])[:3,3] for i in case['data']['joints']])
            if not np.isfinite(native_joints).all():raise ValueError('Nonfinite native joints')
            node_error=float(np.max(abs(native_joints-expected_joints)))
            evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            native=np.array([conversion@(evaluated.matrix_world@v.co) for v in evaluated.data.vertices])
            error=max(nearest(native,decoded),nearest(decoded,native))
            samples.append(dict(time=t,maximum_joint_error_m=node_error,symmetric_nearest_vertex_error_m=error,passed=max(node_error,error)<1e-5))
            print(row['id'],samples[-1],flush=True)
        records.append(dict(id=row['id'],glb_sha256=row['sha256'],samples=samples,passed=all(s['passed'] for s in samples)))
    if any(sha(p)!=h for p,h in snapshot.items()):raise ValueError('Inputs changed during native probe')
    result=dict(status='PASS' if all(r['passed'] for r in records) else 'PARTIAL',manifest_sha256=mh,script_sha256=sha(__file__),
        blender=bpy.app.version_string,tolerance_m=1e-5,cases=records,inputs={str(p.relative_to(ROOT)):h for p,h in snapshot.items()},
        scope='Five sampled native import evaluations; symmetric nearest-vertex metric is not topology matching or continuous-motion acceptance.')
    destination.write_text(json.dumps(result,indent=2,allow_nan=False));return result


if __name__=='__main__':probe(sys.argv[sys.argv.index('--')+1])
