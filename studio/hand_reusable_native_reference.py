"""Fresh native Preserve Volume verification of the eight-influence authoring reference."""
import argparse,hashlib,json,sys,subprocess,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DEFAULT_RUN='native-reference-01'
BLENDER=ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
TOL=1e-5

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def destination(run):
    if not run.startswith('native-') or not run.replace('-','').isalnum():raise ValueError('Invalid native reference run')
    return ROOT/'outputs/hand-reusable'/run
def worker(folder):
    print('NATIVE worker started',flush=True)
    import bpy
    from mathutils import Matrix
    folder=Path(folder);job=json.loads((folder/'job.json').read_text())
    out=destination(job.get('run',DEFAULT_RUN))
    if (out/'report.json').exists():raise FileExistsError('Refusing to overwrite native reference report')
    with np.load(folder/'payload.npz',allow_pickle=False) as archive:a={key:archive[key] for key in archive.files}
    def frozen():
        if any(sha(ROOT/p)!=h for p,h in job['inputs'].items()):raise ValueError('Changed source')
        if sha(folder/'payload.npz')!=job['payload_sha256']:raise ValueError('Changed payload')
    frozen();bpy.ops.wm.read_factory_settings(use_empty=True)
    print('NATIVE inputs verified',flush=True)
    arm=bpy.data.armatures.new('calibrated-reference');rig=bpy.data.objects.new('reference-rig',arm);bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for k,name in enumerate(job['names']):
        bone=arm.edit_bones.new(name);bone.head=(0,0,0);bone.tail=(0,.02,0);bone.matrix=Matrix(a['bind'][k].tolist());bone.length=.02
    for k,parent in enumerate(job['parents']):
        if parent>=0:arm.edit_bones[job['names'][k]].parent=arm.edit_bones[job['names'][parent]]
    bpy.ops.object.mode_set(mode='OBJECT')
    print('NATIVE armature created',flush=True)
    mesh=bpy.data.meshes.new('source-geometry');mesh.from_pydata(a['position'].tolist(),[],a['tri'].tolist());mesh.update()
    obj=bpy.data.objects.new('reference-mesh',mesh);bpy.context.collection.objects.link(obj)
    groups=[obj.vertex_groups.new(name=n) for n in job['names']]
    for v,(j,w) in enumerate(zip(a['joints'],a['weights'])):
        merged={}
        for idx,weight in zip(j,w):
            if weight>0:merged[int(idx)]=merged.get(int(idx),0.)+float(weight)
        for idx,weight in merged.items():groups[idx].add([v],weight,'REPLACE')
    mod=obj.modifiers.new('native-preserve-volume','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True;mod.use_vertex_groups=True;mod.use_bone_envelopes=False
    print('NATIVE weights installed',flush=True)
    actual_weights=np.zeros_like(a['weights'],dtype=float)
    max_weight_error=0.
    for v,vertex in enumerate(mesh.vertices):
        actual={g.group:g.weight for g in vertex.groups};expected={}
        for idx,w in zip(a['joints'][v],a['weights'][v]):
            if w>0:expected[int(idx)]=expected.get(int(idx),0.)+float(w)
        if actual.keys()!=expected.keys():raise ValueError('Native influence set differs')
        max_weight_error=max(max_weight_error,max([abs(actual[i]-w) for i,w in expected.items()] or [0.]))
    rest_error=float(np.max(abs(np.array([arm.bones[n].matrix_local for n in job['names']])-a['bind'])))
    rows=[]
    for k,pose in enumerate(job['poses']):
        desired=a[f'world{k}']
        for i,name in enumerate(job['names']):
            pb=rig.pose.bones[name];kwargs={}
            if pb.parent:
                parent=job['parents'][i];kwargs=dict(parent_matrix=Matrix(desired[parent].tolist()),parent_matrix_local=pb.parent.bone.matrix_local)
            pb.matrix_basis=pb.bone.convert_local_to_pose(Matrix(desired[i].tolist()),pb.bone.matrix_local,invert=True,**kwargs)
        bpy.context.view_layer.update()
        native=np.array([v.co[:] for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
        if native.shape!=a['position'].shape or not np.isfinite(native).all():raise ValueError('Native topology/nonfinite failure')
        errors=np.linalg.norm(native-a[f'goal{k}'],axis=1);hand=a['hand'].astype(bool)
        matrix_error=float(np.max(abs(np.array([rig.pose.bones[n].matrix for n in job['names']])-desired)))
        row=dict(id=pose['id'],angles=pose['angles'],all_vertex_max_m=float(errors.max()),hand_vertex_max_m=float(errors[hand].max()),pose_matrix_max_component_error=matrix_error,passed=bool(errors[hand].max()<TOL and matrix_error<TOL))
        rows.append(row);print(row,flush=True)
    frozen()
    result=dict(schema='hand-authoring-reference-native/1',status='PASS' if all(r['passed'] for r in rows) and rest_error<TOL and max_weight_error<1e-7 else 'PARTIAL',inputs=job['inputs'],payload_sha256=job['payload_sha256'],blender=bpy.app.version_string,tolerance_m=TOL,vertices=len(mesh.vertices),hand_vertices=int(a['hand'].sum()),maximum_active_influences=int(np.max(np.count_nonzero(a['weights'],axis=1))),vertices_over_four=int(np.sum(np.count_nonzero(a['weights'],axis=1)>4)),native_weight_max_error=max_weight_error,rest_matrix_max_component_error=rest_error,modifier=dict(type='ARMATURE',preserve_volume=True,envelopes=False),samples=rows,human_approved=False,anatomy_approved=False,limitations=['Authoring reference parity, not compact exported corrective GLB parity.','Vertex identity is preserved by direct native mesh construction; geometry and all positive influences are copied without truncation.','Hand parity gated; all-body discrepancies reported separately.','Discrete poses do not establish continuous deformation or anatomical quality.'])
    result['reference_profile']=job.get('reference_profile','baseline')
    result['calibration_details']=job.get('calibration_details',[])
    (out/'report.json').write_text(json.dumps(result,indent=2,allow_nan=False))

def main(run=DEFAULT_RUN,candidate=False):
    out=destination(run)
    if out.exists() and any(out.iterdir()):raise FileExistsError('Refusing to overwrite native reference evidence')
    out.mkdir(parents=True,exist_ok=True)
    from hand_deformation_lab import fixture,worlds,dqs,masks
    from hand_rig_calibration import calibrate
    print('HOST fixture',flush=True)
    c=fixture()
    if candidate:
        from hand_reference_contours import reference
        data,t,details=reference(c)
    else:data,t,details=calibrate(c,capacity=8)
    names=data['names'];bind=np.linalg.inv(data['ibm'])
    print('HOST calibrated',flush=True)
    parents=[]
    for name in names:
        p=c['clip'].parent.get(c['clip'].by_name[name]);pn=c['g']['nodes'][p].get('name') if p is not None else None
        while p is not None and pn not in names:
            p=c['clip'].parent.get(p);pn=c['g']['nodes'][p].get('name') if p is not None else None
        parents.append(names.index(pn) if pn in names else -1)
    poses=[dict(id='open',angles={}),dict(id='middle-pip-90',angles={'finger3-2.L':90.}),dict(id='full-60-75-45',angles={f'finger{d}-{s}.L':v for d in range(2,6) for s,v in ((1,60.),(2,75.),(3,45.))}),dict(id='fresh-asymmetric',angles={f'finger{d}-{s}.L':v for d,values in ((2,(17.,41.,23.)),(3,(53.,68.,37.)),(4,(29.,19.,51.)),(5,(46.,57.,11.))) for s,v in enumerate(values,1)})]
    if candidate:
        from hand_reusable_export import pose as exercise_pose
        poses.extend([dict(id='minimized-pip-dip',angles={'finger3-2.L':84.,'finger3-3.L':49.}),dict(id='distinct-finger-full',angles=exercise_pose('full',3.)),dict(id='isolated-pinky-extreme',angles={'finger5-1.L':60.,'finger5-2.L':90.})])
    payload=dict(position=data['attributes']['POSITION'],tri=data['tri'],joints=data['attributes']['JOINTS_0'],weights=data['attributes']['WEIGHTS_0'],bind=bind,hand=masks(c['data'],'L')['hand'])
    for k,pose in enumerate(poses):
        print('HOST expectation',pose['id'],flush=True)
        w=worlds(c,pose['angles'],translations=t);payload[f'world{k}']=np.array([w[j] for j in data['joints']]);payload[f'goal{k}']=dqs(data,w)
    paths=[Path(__file__),BLENDER,ROOT/'studio/hand_deformation_lab.py',ROOT/'studio/hand_rig_calibration.py',ROOT/'outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb',ROOT/'outputs/hand-capabilities/combined-bare/close-composite.glb']
    if candidate:paths.extend([ROOT/'studio/hand_reference_contours.py',ROOT/'studio/hand_reusable_export.py'])
    inputs={str(p.relative_to(ROOT)):sha(p) for p in paths}
    with tempfile.TemporaryDirectory(prefix='fms-native-reference-') as tmp:
        folder=Path(tmp);np.savez(folder/'payload.npz',**payload)
        (folder/'job.json').write_text(json.dumps(dict(inputs=inputs,names=names,parents=parents,poses=poses,payload_sha256=sha(folder/'payload.npz'),run=run,reference_profile='asymmetric-contours' if candidate else 'baseline',calibration_details=details)))
        subprocess.run([str(BLENDER),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(Path(__file__).resolve()),'--','--worker',tmp],check=True,cwd=ROOT)
    result=json.loads((out/'report.json').read_text());print(result['status']);return 0 if result['status']=='PASS' else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',default=DEFAULT_RUN);parser.add_argument('--candidate',action='store_true');parser.add_argument('--worker')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if args.worker:worker(args.worker)
    else:sys.exit(main(args.run,args.candidate))
