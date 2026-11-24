"""Independent pinned-Blender import correspondence, no asset re-export or edits."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Matrix,Vector,kdtree

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
from hand_capabilities import output_path,digest
from hand_contact_alignment import case_data
from head_support_validate import equipment_triangles


def probe(run,label=None):
    if label:output_path(label)
    folder=output_path(run);destination=folder/('blender-parity'+('-'+label if label else '')+'.json')
    if destination.exists():raise FileExistsError('Refusing to overwrite native evidence')
    manifest=folder/'manifest.json';mh=digest(manifest);rows=json.loads(manifest.read_text())['cases'];results=[]
    c=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
    for row in rows:
        path=folder/row['glb']
        if digest(path)!=row['sha256']:raise ValueError('GLB no longer matches manifest')
        case=case_data(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER')
        bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        node_error=max(float(np.max(abs(np.array(c@(rig.matrix_world@rig.pose.bones[name].head))-case['world'][index][:3,3])))
                       for name,index in zip(case['data']['names'],case['data']['joints']))
        mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
        evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());native=np.array([c@(evaluated.matrix_world@v.co) for v in evaluated.data.vertices])
        # Import may reorder seam wedges. Symmetric nearest-vertex correspondence is separate from exact exported topology preservation.
        def nearest(a,b):
            tree=kdtree.KDTree(len(b))
            for i,p in enumerate(b):tree.insert(Vector(p),i)
            tree.balance();return max(tree.find(Vector(p))[2] for p in a)
        error=max(nearest(native,case['posed']),nearest(case['posed'],native))
        eq=next(o for o in bpy.context.scene.objects if o.name=='Dumbbell')
        expected_eq=case['world'][case['clip'].by_name['Dumbbell']]
        center_error=float(np.linalg.norm(np.array(c@eq.matrix_world.translation)-expected_eq[:3,3]))
        equipment_native=np.array([c@(eq.matrix_world@v.co) for v in eq.data.vertices])
        equipment_local=equipment_triangles(case['g'],case['b']).reshape(-1,3)
        equipment_expected=(np.c_[equipment_local,np.ones(len(equipment_local))]@expected_eq.T)[:,:3]
        equipment_error=max(nearest(equipment_native,equipment_expected),nearest(equipment_expected,equipment_native))
        if not all(np.isfinite(value).all() for value in (native,equipment_native,node_error,error,center_error,equipment_error)):
            raise ValueError('Non-finite native correspondence')
        if digest(path)!=row['sha256']:raise ValueError('GLB changed during native probe')
        results.append(dict(id=row['id'],glb_sha256=digest(path),maximum_joint_error_m=node_error,
            symmetric_nearest_surface_vertex_error_m=error,native_vertices=len(native),exported_vertices=len(case['posed']),
            equipment_center_error_m=center_error,equipment_world_vertex_error_m=equipment_error,
            passed=max(node_error,error,center_error,equipment_error)<1e-5))
        print(row['id'],results[-1],flush=True)
    if digest(manifest)!=mh:raise ValueError('Manifest changed during native probe')
    result=dict(status='PASS' if all(r['passed'] for r in results) else 'PARTIAL',manifest_sha256=mh,
        script_sha256=digest(__file__),blender=bpy.app.version_string,tolerance_m=1e-5,cases=results,
        scope='Native Blender import evaluation vs independently decoded GLB. Nearest-vertex metric is not topology matching; binary preservation checked separately.')
    destination.write_text(json.dumps(result,indent=2));return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run');parser.add_argument('--label')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);probe(args.run,args.label)
