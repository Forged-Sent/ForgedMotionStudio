"""Independent native parity for bounded static/cycle hand diagnostics."""
import hashlib
import argparse
import json
import math
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'outputs/hand-capabilities/deform-mcp-web-01'
DESTINATION=FOLDER/'web-native.json'
BLENDER=ROOT/'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
TOLERANCE=1e-5


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_report(record):
    with DESTINATION.open('x') as handle:handle.write(json.dumps(record,indent=2,allow_nan=False))


def worker(directory):
    import bpy
    from mathutils import Matrix,Vector,kdtree
    directory=Path(directory);job=json.loads((directory/'job.json').read_text())
    if sha(directory/'expected.npz')!=job['expected_sha256']:raise ValueError('Changed expectation payload')
    with np.load(directory/'expected.npz',allow_pickle=False) as archive:expected={k:archive[k] for k in archive.files}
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
            joint_error=float(np.max(np.linalg.norm(joints-expected[item['joints']],axis=1)))
            samples.append(dict(time=item['time'],symmetric_nearest_vertex_error_m=vertex_error,
                maximum_joint_distance_error_m=joint_error,native_vertices=len(native),decoded_vertices=len(decoded),passed=max(vertex_error,joint_error)<TOLERANCE))
        rest_native=np.array([conversion.to_4x4()@rig.matrix_world@rig.data.bones[name].matrix_local for name in job['joint_names']])
        rest_error=float(np.max(abs(rest_native-expected[row['bind']])))
        record=dict(rest_matrix_max_component_error=rest_error,rest_matrix_component_gate_pass=rest_error<TOLERANCE,id=row['id'],glb_sha256=row['sha256'],modifiers=modifiers,samples=samples,passed=all(s['passed'] for s in samples))
        records.append(record);print('NATIVE',row['id'],record['passed'],max(s['symmetric_nearest_vertex_error_m'] for s in samples),flush=True)
    frozen()
    result=dict(schema='hand-mcp-web-native/1',status='PASS' if all(r['passed'] for r in records) else 'PARTIAL',
        manifest_sha256=job['manifest_sha256'],inputs=job['inputs'],blender=bpy.app.version_string,tolerance_m=TOLERANCE,
        cases=records,geometry_and_joint_parity_pass=all(r['passed'] for r in records),
        rest_matrix_component_gate_pass=all(r['rest_matrix_component_gate_pass'] for r in records),
        limitations=['Checkpoints are recorded per clip. This is sampled parity, not continuous interpolation acceptance.',
        'Symmetric vertex correspondence does not establish topology or orientation equality.',
        'Rest matrix components mix dimensionless rotations and metre translations and are reported separately.',
        'Previous native-reference-01 strict rest-matrix PARTIAL is unchanged; this report does not supersede it.',
        'No deformation, anatomy, movement or human approval.'],human_approved=False)
    write_report(result)


def main(extra_phases=()):
    if DESTINATION.exists():raise FileExistsError('Refusing to overwrite native evidence')
    if any(not math.isfinite(t) or not 0. <= t <= 6. for t in extra_phases):
        raise ValueError('Additional loop checkpoints must be finite seconds in [0, 6]')
    from hand_lab_validate import LabClip
    manifest=FOLDER/'manifest.json';document=json.loads(manifest.read_text())
    if not isinstance(document['cases'],list) or not 1<=len(document['cases'])<=100:raise ValueError('Expected one to100 diagnostic cases')
    if len({row['id'] for row in document['cases']})!=len(document['cases']):raise ValueError('Duplicate diagnostic case identity')
    paths=[manifest,Path(__file__).resolve(),BLENDER]+[ROOT/p for p in ('studio/hand_lab_validate.py','studio/hand_capabilities_validate.py','studio/heatsy_gltf.py','pipeline/qa_glb.py')]
    snapshots={str(p.relative_to(ROOT)):sha(p) for p in paths};payload={};rows=[];names=None
    for number,row in enumerate(document['cases']):
        path=FOLDER/row['glb']
        if path.resolve().parent!=FOLDER.resolve() or sha(path)!=row['sha256']:raise ValueError('Manifest GLB mismatch')
        snapshots[str(path.relative_to(ROOT))]=row['sha256'];case=LabClip(path)
        if names is None:names=case.data['names']
        if names!=case.data['names']:raise ValueError('Joint identities differ')
        samples=[];bind=f'bind{number}';payload[bind]=np.linalg.inv(case.data['ibm'])
        checkpoints=sorted({0.,1.5,3.,4.5,6.,*extra_phases}) if row.get('animation',{}).get('loop') is True else (0.,3.,6.)
        for phase,t in enumerate(checkpoints):
            key=f'case{number}_phase{phase}';payload[key]=case.posed(t);world=case.clip.world(t)
            payload[key+'_joints']=np.array([np.asarray(world[i])[:3,3] for i in case.data['joints']])
            if not np.isfinite(payload[key]).all():raise ValueError('Nonfinite expectation')
            samples.append(dict(time=t,vertices=key,joints=key+'_joints'))
        rows.append(dict(id=row['id'],file=row['glb'],sha256=row['sha256'],samples=samples,bind=bind))
    with tempfile.TemporaryDirectory(prefix='fms-web-native-') as temp:
        directory=Path(temp);np.savez(directory/'expected.npz',**payload)
        job=dict(cases=rows,joint_names=names,manifest_sha256=sha(manifest),inputs=snapshots,expected_sha256=sha(directory/'expected.npz'))
        (directory/'job.json').write_text(json.dumps(job,allow_nan=False))
        subprocess.run([str(BLENDER),'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(Path(__file__).resolve()),'--','--run',FOLDER.name,'--report',DESTINATION.name,'--worker',str(directory)],cwd=ROOT,check=True)
    report=json.loads(DESTINATION.read_text());print('WEB_NATIVE',report['status'],flush=True)
    return 0 if report['status']=='PASS' else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='deform-mcp-web-01')
    parser.add_argument('--report',default='web-native.json')
    parser.add_argument('--extra-phase',action='append',type=float,default=[])
    parser.add_argument('--worker')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if not re.fullmatch(r'deform-[a-z0-9]+(?:-[a-z0-9]+)*',args.run):raise ValueError('Invalid native run name')
    if not re.fullmatch(r'(?:web|flexion)-native(?:-[a-z0-9]+)*\.json',args.report):raise ValueError('Invalid native report name')
    parent=(ROOT/'outputs/hand-capabilities').resolve()
    FOLDER=(parent/args.run).resolve()
    DESTINATION=(FOLDER/args.report).resolve()
    if FOLDER.parent!=parent or DESTINATION.parent!=FOLDER:raise ValueError('Native path escaped output scope')
    if args.worker:worker(args.worker)
    else:sys.exit(main(args.extra_phase))
