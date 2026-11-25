"""Isolated LibHand source-weight/native-skinning comparison and morph bake.

Run with pinned Blender --background --disable-autoexec --python this_file.
Only outputs/hand-deformation/libhand-01 is written. Source assets stay intact.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import numpy as np
import bpy
from mathutils import Vector,Quaternion,kdtree

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
from head_support_validate import deformation,crossings
from heatsy_gltf import load,accessor

SOURCE=ROOT/'work/hand-research/libhand/hand_model/blender/hand.blend'
OUT=ROOT/'outputs/hand-deformation/libhand-01'
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if OUT.exists():raise FileExistsError('Refusing to overwrite reference evidence')
    sources=[SOURCE,Path(__file__),SOURCE.parent/'hand_model_license.txt',
        ROOT/'work/hand-research/libhand/hand_cpp/source/hand_pose.cc',
        ROOT/'work/hand-research/libhand/hand_cpp/source/hand_renderer.cc',
        ROOT/'work/hand-research/libhand/hand_model/scene_spec.yml']
    hashes={p:sha(p) for p in sources};OUT.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Armature'];hand=bpy.data.objects['hand_mesh'];mod=next(m for m in hand.modifiers if m.type=='ARMATURE')
    for bone in rig.pose.bones:
        if np.max(abs(np.array(bone.matrix_basis)-np.eye(4)))>1e-6:raise ValueError('Expected original unposed source')
    if any(p.constraints for p in rig.pose.bones):raise ValueError('Unexpected source constraints')
    hand.data.calc_loop_triangles();tri=np.array([t.vertices[:] for t in hand.data.loop_triangles],int)
    groups={g.index:g.name for g in hand.vertex_groups};bone_names=set(rig.data.bones.keys())
    counts=[sum(g.weight>1e-8 and groups[g.group] in bone_names for g in v.groups) for v in hand.data.vertices]
    # Explicit unit normalization: source has arbitrary units, not human metres.
    scale=.0299762/rig.data.bones['finger3joint2'].length
    source_world=np.array([hand.matrix_world@v.co for v in hand.data.vertices]);center=(source_world.min(axis=0)+source_world.max(axis=0))/2
    def pose(angles,preserve):
        mod.use_deform_preserve_volume=preserve
        for p in rig.pose.bones:
            p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion((1,0,0),math.radians(angles.get(p.name,0.)))
        bpy.context.view_layer.update()
        evaluated=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
        points=np.array([evaluated.matrix_world@v.co for v in mesh.vertices]);evaluated.to_mesh_clear()
        if len(points)!=len(source_world) or not np.isfinite(points).all():raise ValueError('Source evaluation topology/finiteness changed')
        return (points-center)*scale
    rest=pose({},False)
    def mass(prefixes):return np.array([sum(g.weight for g in v.groups if groups[g.group].startswith(prefixes)) for v in hand.data.vertices])
    palm=mass(('metacarpals','carpals','root','Bone'))>.5
    regions={'whole_hand':np.ones(len(rest),bool),'middle':mass(('finger3joint',))>.5,'palm':palm}
    distal=mass(('finger3joint2','finger3joint3'));boundary=(distal>.02)&(distal<.98)
    boundary[np.unique(tri[np.any(boundary[tri],axis=1)])]=True;regions['middle_pip_expanded_boundary']=boundary
    faces={f'digit{d}':tri[np.all((mass((f'finger{d}joint',))>.5)[tri],axis=1)] for d in range(1,6)}
    faces['palm']=tri[np.all(palm[tri],axis=1)]
    # Determine bend sign with two fixed source-axis controls, not an angle fit.
    # This is geometric approach to the source palm, not calibrated anatomy.
    palm_center=rest[palm].mean(axis=0);signs={};controls={}
    for d in range(1,5):
        costs={}
        for sign in (-1,1):
            pose({f'finger{d}joint{s}':sign*a for s,a in ((1,60),(2,75),(3,45))},False)
            tip=np.array(rig.matrix_world@rig.pose.bones[f'finger{d}joint3'].tail)
            costs[sign]=float(np.linalg.norm((tip-center)*scale-palm_center))
        signs[d]=min(costs,key=costs.get);controls[str(d)]={str(k):v for k,v in costs.items()}
    source_info=dict(vertices=len(rest),triangles=len(tri),bones=len(rig.data.bones),max_active_influences=max(counts),
        vertices_above_four_influences=sum(c>4 for c in counts),unit_scale_to_metres=scale,
        normalization='Uniformly match MPFB middle PIP bone length29.9762mm; source scale is not anatomical ground truth.',
        original_world_bbox=[source_world.min(axis=0).tolist(),source_world.max(axis=0).tolist()],source_center=center.tolist(),
        middle_pip=dict(name='finger3joint2',head=list(rig.data.bones['finger3joint2'].head_local),tail=list(rig.data.bones['finger3joint2'].tail_local),
            rest_matrix=[list(r) for r in rig.data.bones['finger3joint2'].matrix_local]),
        bone_parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones},
        constraints={b.name:[c.type for c in b.constraints] for b in rig.pose.bones},
        sign_control_tip_distance_m=controls,selected_signs=signs,thumb='finger5joint1..3 remain identity; no source-calibrated opposition pose was available')
    all_cases=[];prepared=[]
    for motion in ('middle-pip','combined-fingers'):
        for preserve in (False,True):
            name=motion+('-preserve-volume' if preserve else '-lbs');states=[];samples=[]
            for step in range(7):
                fraction=step/6
                angles={'finger3joint2':signs[3]*75*fraction} if motion=='middle-pip' else {f'finger{d}joint{s}':signs[d]*a*fraction for d in range(1,5) for s,a in ((1,60),(2,75),(3,45))}
                points=pose(angles,preserve);states.append(points)
                metrics={r:deformation(rest,points,tri,mask) for r,mask in regions.items()}
                collisions={};labels=list(faces)
                for k,a in enumerate(labels):
                    for b in labels[k+1:]:
                        if len(faces[a]) and len(faces[b]):
                            x=crossings(points[faces[a]],points[faces[b]])
                            collisions[a+'/'+b]={n:x[n] for n in ('proper_triangle_crossing_pairs','with_0_1mm_margin')}
                samples.append(dict(fraction=fraction,angles_degrees=angles,deformation=metrics,crossings=collisions))
            prepared.append((name,states));all_cases.append(dict(id=name,native_skinning='Preserve Volume' if preserve else 'LBS',motion=motion,samples=samples))
            print('NATIVE_COMPLETE',name,[(s['fraction'],s['deformation']['whole_hand']['minimum']) for s in samples],flush=True)
    # Export disconnected shape-key bakes; source rig and >4 influences do not
    # enter the runtime asset. Each native sampled state remains reproducible.
    for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
    scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=0;scene.frame_end=180
    for record,(name,states) in zip(all_cases,prepared):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(states[0].tolist(),[],tri.tolist());mesh.update()
        obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
        for poly in mesh.polygons:poly.use_smooth=True
        obj.shape_key_add(name='Basis')
        for i,state in enumerate(states[1:],1):
            key=obj.shape_key_add(name=f'native-{i}')
            key.data.foreach_set('co',np.asarray(state,np.float32).ravel())
        for step in range(13):
            index=step if step<=6 else 12-step;frame=step*15
            for i,key in enumerate(mesh.shape_keys.key_blocks[1:],1):
                key.value=1. if i==index else 0.;key.keyframe_insert('value',frame=frame)
        for curve in mesh.shape_keys.animation_data.action.fcurves:
            for point in curve.keyframe_points:point.interpolation='LINEAR'
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;scene.frame_set(0)
        path=OUT/(name+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_animations=True,
            export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True,export_skins=False,
            export_morph=True,export_morph_normal=True,export_normals=True,export_try_sparse_sk=False,export_materials='NONE',export_cameras=False)
        g,blob=load(path);primitive=g['meshes'][0]['primitives'][0]
        if 'skins' in g or len(primitive.get('targets',[]))!=6:raise ValueError('Expected six animated morph targets and no skin')
        if any('NORMAL' not in t for t in primitive['targets']):raise ValueError('Morph normal deltas missing')
        base=accessor(g,blob,primitive['attributes']['POSITION']);target=[accessor(g,blob,t['POSITION']) for t in primitive['targets']]
        # Export can split normal seams; compare symmetric vertex locations.
        def nearest(a,b):
            tree=kdtree.KDTree(len(b))
            for i,p in enumerate(b):tree.insert(Vector(p),i)
            tree.balance();return max(tree.find(Vector(p))[2] for p in a)
        error=0.
        for i,state in enumerate(states):
            expected=state@C.T;actual=base if i==0 else base+target[i-1]
            error=max(error,nearest(actual,expected),nearest(expected,actual))
        record.update(glb=path.name,sha256=sha(path),exported_vertices=len(base),morph_targets=6,glb_bytes=path.stat().st_size,
            maximum_baked_state_vertex_error_m=error,baked_state_parity_pass=error<1e-5)
        # Simple native matched evidence: same neutral material, camera and size.
        scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='SINGLE'
        scene.display.shading.single_color=(.65,.68,.73);scene.display.shading.show_shadows=True
        scene.display.shading.show_cavity=True;scene.world.color=(.1,.1,.1)
        camera_data=bpy.data.cameras.new('ReferenceCamera');camera=bpy.data.objects.new('ReferenceCamera',camera_data);scene.collection.objects.link(camera);scene.camera=camera
        cameras={}
        for view,location in {'source-z':(0,0,.5),'source-side':(0,-.5,.08),'three-quarter':(-.25,-.35,.3)}.items():
            camera.location=location;camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler();camera_data.type='ORTHO';camera_data.ortho_scale=.235
            cameras[view]=dict(position=list(location),target=[0,0,0],ortho_scale=.235)
            scene.frame_set(90)
            for size in (960,320):
                scene.render.resolution_x=scene.render.resolution_y=size;scene.render.resolution_percentage=100
                scene.render.filepath=str(OUT/f'{name}-{view}-{size}.png');bpy.ops.render.render(write_still=True)
        record['cameras_blender_world']=cameras
        bpy.data.objects.remove(camera,do_unlink=True);bpy.data.objects.remove(obj,do_unlink=True)
        print('EXPORT_COMPLETE',name,error,flush=True)
    shutil.copy2(SOURCE.parent/'hand_model_license.txt',OUT/'LICENSE-CC-BY-3.0.txt')
    (OUT/'ATTRIBUTION.md').write_text('LibHand model by Marin Šarić / LibHand. Source revision d4e85aea22cd4e591e97befb3a24ab37dcd05664.\nhttps://github.com/libhand/libhand\nModel: CC BY 3.0 Unported, https://creativecommons.org/licenses/by/3.0/\nChanges: uniform declared metric normalization, source-local-X engineering articulation, native LBS/Preserve Volume evaluation, morph-only sampled geometry export, neutral diagnostic shading. No anatomical approval.\nAcademic use of LibHand software must also follow its citation condition: Marin Šarić, LibHand: A Library for Hand Articulation,2011,Version0.9,http://www.libhand.org/.\n',encoding='utf-8')
    if any(sha(p)!=h for p,h in hashes.items()):raise ValueError('Protected reference input changed')
    result=dict(schema='hand-lab-reference/1',status='PARTIAL',source_sha256=hashes[SOURCE],inputs={str(p.relative_to(ROOT)):h for p,h in hashes.items()},
        tool_versions=dict(blender=bpy.app.version_string,numpy=np.__version__),source=source_info,cases=all_cases,human_approved=False,anatomy_approved=False,
        axis_source='hand_pose.cc72 bend maps to Euler X; hand_renderer.cc466 rotates each bone in local space after reset. Blender source rest matrices are retained.',
        limitations=['Source-zero pose is a pre-bent rest hand, not an independently calibrated fully open posture.',
            'Combined60/75/45degree four-finger targets are engineering reference poses; original fist YAML is unavailable and thumb opposition remains unchanged.',
            'Seven native states are baked; linear morph interpolation between them is not equivalent to continuous native skinning and is not claimed validated.',
            'Source uses up to9 active influences. Runtime assets contain only POSITION/NORMAL morph targets, no truncated or custom-runtime skinning.',
            'Metrics use declared uniform size normalization; hand proportions differ from MPFB.',
            'Crossings screen disjoint majority-weight regions only; same-digit folds, mixed faces, coplanar overlap and containment are excluded.',
            'Native skinning comparison and exported endpoint correspondence do not establish natural articulation, grasp or human approval.'])
    (OUT/'manifest.json').write_text(json.dumps(result,indent=2,allow_nan=False));print('REFERENCE_DONE',OUT,flush=True)


if __name__=='__main__':main()
