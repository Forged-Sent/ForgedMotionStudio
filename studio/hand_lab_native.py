"""Independent pinned-Blender parity for deform-01 and native Preserve Volume.

Host Python computes LabClip/DQS expectations using its existing SciPy. Blender
receives only temporary numeric arrays; no dependency installation is required.
The sole persistent output is deform-01/native-parity.json. No GLB is modified.
"""
import hashlib
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'outputs/hand-capabilities/deform-01'
DESTINATION=FOLDER/'native-parity.json'
BLENDER=ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
TOLERANCE=1e-5


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_report(record):DESTINATION.write_text(json.dumps(record,indent=2,allow_nan=False))


def worker(directory):
    import bpy
    from mathutils import Matrix,Vector,kdtree
    directory=Path(directory);job=json.loads((directory/'job.json').read_text())
    if sha(directory/'expected.npz')!=job['expected_sha256']:raise ValueError('Changed expectation payload')
    expected=np.load(directory/'expected.npz',allow_pickle=False)
    def frozen():
        if any(sha(ROOT/path)!=value for path,value in job['inputs'].items()):raise ValueError('Probe inputs changed')
    frozen();conversion=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
    def nearest(a,b):
        if not len(a) or not len(b) or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Invalid vertex correspondence input')
        tree=kdtree.KDTree(len(b))
        for i,p in enumerate(b):tree.insert(Vector(p),i)
        tree.balance();return max(tree.find(Vector(p))[2] for p in a)
    def symmetric(a,b):return max(nearest(a,b),nearest(b,a))
    def load_case(row):
        path=FOLDER/row['file']
        if path.resolve().parent!=FOLDER.resolve() or sha(path)!=row['sha256']:raise ValueError('Unexpected native input')
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
        bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER')
        rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
        return rig,mesh
    def evaluate(mesh,time):
        frame=time*30;integer=math.floor(frame)
        bpy.context.scene.frame_set(integer,subframe=frame-integer);bpy.context.view_layer.update()
        evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return np.array([conversion@(evaluated.matrix_world@v.co) for v in evaluated.data.vertices])
    records=[]
    for row in job['cases']:
        rig,mesh=load_case(row);samples=[]
        modifiers=[dict(type=m.type,preserve_volume=getattr(m,'use_deform_preserve_volume',None)) for m in mesh.modifiers]
        for item in row['samples']:
            native=evaluate(mesh,item['time']);decoded=expected[item['vertices']]
            vertex_error=symmetric(native,decoded)
            joints=np.array([conversion@(rig.matrix_world@rig.pose.bones[name].head) for name in job['joint_names']])
            if not np.isfinite(joints).all():raise ValueError('Nonfinite native joint')
            joint_error=float(np.max(abs(joints-expected[item['joints']])))
            samples.append(dict(time=item['time'],symmetric_nearest_vertex_error_m=vertex_error,
                maximum_joint_component_error_m=joint_error,native_vertices=len(native),decoded_vertices=len(decoded),passed=max(vertex_error,joint_error)<TOLERANCE))
        record=dict(id=row['id'],glb_sha256=row['sha256'],modifiers=modifiers,samples=samples,passed=all(s['passed'] for s in samples))
        records.append(record);print('NATIVE',row['id'],record['passed'],max(s['symmetric_nearest_vertex_error_m'] for s in samples),flush=True)
    row=next(r for r in job['cases'] if r['id']=='pip-original');rig,mesh=load_case(row)
    modifiers=[m for m in mesh.modifiers if m.type=='ARMATURE']
    if len(modifiers)!=1:raise ValueError('Expected one armature modifier')
    armature=modifiers[0];armature.use_deform_preserve_volume=True
    names={g.index:g.name for g in mesh.vertex_groups}
    native_hand=np.array([sum(g.weight for g in v.groups if names[g.group].endswith('.L') and names[g.group].startswith(('wrist.','metacarpal','finger')))>.5 for v in mesh.data.vertices])
    dqs_samples=[]
    for item in job['dqs_samples']:
        native=evaluate(mesh,item['time'])
        if len(native)!=len(native_hand):raise ValueError('Native hand mask topology changed')
        predicted=expected[item['vertices']];error=symmetric(native[native_hand],predicted)
        dqs_samples.append(dict(degrees=item['degrees'],actual_degrees=item['actual_degrees'],time=item['time'],
            native_hand_vertices=int(native_hand.sum()),analytic_hand_vertices=len(predicted),symmetric_nearest_vertex_error_m=error,passed=error<TOLERANCE))
        print('PRESERVE_VOLUME',dqs_samples[-1],flush=True)
    frozen()
    result=dict(schema='hand-lab-native-parity/1',status='PASS' if all(r['passed'] for r in records) and all(r['passed'] for r in dqs_samples) else 'PARTIAL',
        manifest_sha256=job['manifest_sha256'],inputs=job['inputs'],script_sha256=sha(__file__),blender=bpy.app.version_string,
        host_tool_versions=job['tool_versions'],tolerance_m=TOLERANCE,cases=records,
        native_export_parity_pass=all(r['passed'] for r in records),
        preserve_volume_dqs=dict(source='pip-original',source_sha256=row['sha256'],modifiers=[dict(type=m.type,preserve_volume=getattr(m,'use_deform_preserve_volume',None)) for m in mesh.modifiers],
            samples=dqs_samples,passed=all(r['passed'] for r in dqs_samples),scope='Same exported skin weights/rest geometry/world transforms; majority-weight left hand only. Native Preserve Volume affects other body regions too; no whole-body DQS equivalence claim.'),
        human_approved=False,anatomy_approved=False,
        limitations=['Five discrete native phases per exported case are not continuous-animation verification.',
            'Symmetric nearest-vertex correspondence handles import seam reordering but does not establish topology or winding equality.',
            'Native compatibility does not approve deformation, nonintersection, physiological range or the strain-projection model.',
            'Morphs are evaluated by Blender before skinning; no re-export or alternate representation is substituted.'])
    write_report(result)


def main():
    if DESTINATION.exists():raise FileExistsError('Refusing to overwrite native evidence')
    sys.path.insert(0,str(ROOT/'studio'))
    from hand_lab_validate import LabClip
    from hand_deformation_lab import dqs
    from hand_capabilities_validate import masks
    manifest=FOLDER/'manifest.json';mh=sha(manifest);document=json.loads(manifest.read_text())
    paths=[manifest,Path(__file__),BLENDER]+[ROOT/p for p in ('studio/hand_lab_validate.py','studio/hand_deformation_lab.py',
        'studio/hand_capabilities_validate.py','studio/hand_cycle_validate.py','studio/heatsy_gltf.py','pipeline/qa_glb.py')]
    snapshots={str(p.relative_to(ROOT)):sha(p) for p in paths};payload={};rows=[];names=None;original=None
    for number,row in enumerate(document['cases']):
        path=FOLDER/row['glb']
        if path.resolve().parent!=FOLDER.resolve() or sha(path)!=row['sha256']:raise ValueError('Manifest GLB mismatch')
        snapshots[str(path.relative_to(ROOT))]=row['sha256'];case=LabClip(path)
        if names is None:names=case.data['names']
        if case.data['names']!=names:raise ValueError('Joint identities differ')
        samples=[]
        for phase,t in enumerate((0.,1.5,3.,4.5,6.)):
            key=f'case{number}_phase{phase}';p=case.posed(t);world=case.clip.world(t)
            if not np.isfinite(p).all():raise ValueError('Nonfinite independent expectation')
            payload[key]=p;payload[key+'_joints']=np.array([np.asarray(world[i])[:3,3] for i in case.data['joints']])
            samples.append(dict(time=t,vertices=key,joints=key+'_joints'))
        rows.append(dict(id=row['id'],file=row['glb'],sha256=row['sha256'],samples=samples))
        if row['id']=='pip-original':original=case
    if original is None:raise ValueError('Missing pip-original DQS control')
    index=original.clip.by_name['finger3-2.L'];start=np.asarray(original.clip.local(index,0)[1]);start/=np.linalg.norm(start)
    def angle(t):
        q=np.asarray(original.clip.local(index,t)[1]);q/=np.linalg.norm(q)
        return float(np.rad2deg(2*np.arccos(np.clip(abs(q@start),-1,1))))
    hand=masks(original.data,'L')['hand'];dqs_rows=[]
    for target in (15.,30.,75.,90.):
        if target==90.:t=3.
        else:
            low,high=.6,2.6
            for _ in range(60):
                middle=(low+high)/2
                if angle(middle)<target:low=middle
                else:high=middle
            t=(low+high)/2
        key=f'dqs{int(target)}';payload[key]=dqs(original.data,original.clip.world(t))[hand]
        if not np.isfinite(payload[key]).all():raise ValueError('Nonfinite DQS expectation')
        dqs_rows.append(dict(degrees=target,actual_degrees=angle(t),time=t,vertices=key))
    write_report(dict(status='BUILDING',manifest_sha256=mh))
    try:
        import scipy
        with tempfile.TemporaryDirectory(prefix='fms-hand-native-') as temp:
            directory=Path(temp);np.savez(directory/'expected.npz',**payload)
            job=dict(cases=rows,dqs_samples=dqs_rows,joint_names=names,manifest_sha256=mh,inputs=snapshots,
                expected_sha256=sha(directory/'expected.npz'),tool_versions=dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__))
            (directory/'job.json').write_text(json.dumps(job,allow_nan=False))
            subprocess.run([str(BLENDER),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
                '--python',str(Path(__file__).resolve()),'--','--run',FOLDER.name,'--worker',str(directory)],cwd=ROOT,check=True)
        report=json.loads(DESTINATION.read_text())
        if report['status']=='BUILDING':raise ValueError('Native worker did not finish')
        print('NATIVE_REPORT',report['status'],flush=True)
        return 0 if report['status']=='PASS' else 2
    except Exception as error:
        write_report(dict(status='FAIL',error=str(error),manifest_sha256=mh));raise


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='deform-01')
    parser.add_argument('--worker')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if not args.run.startswith('deform-') or not args.run.replace('-','').isalnum():raise ValueError('Invalid lab run')
    FOLDER=ROOT/'outputs/hand-capabilities'/args.run
    DESTINATION=FOLDER/'native-parity.json'
    if args.worker:worker(args.worker)
    else:sys.exit(main())
