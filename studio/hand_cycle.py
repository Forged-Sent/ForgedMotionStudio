"""Append two unapproved bare-hand cycles to a protected static MPFB GLB.

This separate animation experiment does not alter or bypass the static cupping
gate. Its larger closure target is inferred, can fail deformation/collision
checks, and is neither a measured reference angle nor exercise instruction.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from heatsy_gltf import load,save,accessor
from hand_capabilities import output_path,support_prerequisites
from hand_capabilities_validate import Clip,body,preservation,sha

PREREQUISITE_RUN='combined-bare'
OPEN_SHA='9fdd880d83167e3ebc034f62fd85cbad62767331542e71dbd93dab4035771436'
REVIEWED_SHA='93e6331cfa5184d283bdf2001b730b902e7939a3faa75b4971e160094fec9ff1'
ALLOWED=tuple(['metacarpal3.L','metacarpal4.L']+
              [f'finger{digit}-{segment}.L' for digit in range(2,6) for segment in (1,2,3)])
DURATION=6.
FPS=30
REFERENCE_URL='https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/'


def normalized(q):
    q=np.asarray(q,float)
    if q.shape!=(4,) or not np.isfinite(q).all() or np.linalg.norm(q)<1e-12:
        raise ValueError('Expected finite nonzero xyzw quaternion')
    return q/np.linalg.norm(q)


def multiply(a,b):
    """Hamilton product, glTF xyzw storage; applies b then a."""
    a=np.asarray(a,float);b=np.asarray(b,float)
    return np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),a[3]*b[3]-np.dot(a[:3],b[:3])]


def local_delta(base,reviewed):
    base=normalized(base);reviewed=normalized(reviewed)
    inverse=base.copy();inverse[:3]*=-1
    delta=normalized(multiply(inverse,reviewed))
    if delta[3]<0:delta=-delta
    return delta


def power(q,amount):
    q=normalized(q)
    if not np.isfinite(amount):raise ValueError('Nonfinite quaternion power')
    if q[3]<0:q=-q
    sine=float(np.linalg.norm(q[:3]))
    if sine<1e-12:return np.array([0.,0.,0.,1.])
    half_angle=np.arctan2(sine,q[3])*amount
    return np.r_[q[:3]/sine*np.sin(half_angle),np.cos(half_angle)]


def blend(time):
    """C2 piecewise smootherstep; glTF interpolates the sampled keys by SLERP."""
    if not np.isfinite(time) or time<0 or time>DURATION:raise ValueError('Cycle time outside0..6s')
    def smooth(u):return u*u*u*(u*(u*6-15)+10)
    if time<=.6:return 0.
    if time<2.6:return smooth((time-.6)/2)
    if time<=3.4:return 1.
    if time<5.4:return 1-smooth((time-3.4)/2)
    return 0.


def closure_scale(name):
    if name not in ALLOWED:raise ValueError('Joint is outside fixed14-joint experiment')
    if name.startswith('metacarpal'):return 1.
    return {'1':4.,'2':5.,'3':4.5}[name.split('-')[1][0]]


def sampled_rotation(base,delta,scale,times):
    base=normalized(base)
    values=np.array([normalized(multiply(base,power(delta,scale*blend(float(t))))) for t in times])
    for i in range(1,len(values)):
        if np.dot(values[i-1],values[i])<0:values[i]*=-1
    return values.astype('<f4')


def append_tracks(original,blob,tracks,times,name,*,allowed=ALLOWED):
    """Preserve old binary/accessors/views; replace only allowed rotation samplers."""
    if len(original.get('animations',[]))!=1:raise ValueError('One protected source animation required')
    if not tracks or not set(tracks)<=set(allowed):raise ValueError('Unsupported moving channels')
    times=np.asarray(times,dtype='<f4')
    if times.ndim!=1 or len(times)<2 or not np.isfinite(times).all() or times[0]<0 or np.any(np.diff(times)<=0):
        raise ValueError('Animation keys must strictly increase')
    result=copy.deepcopy(original);binary=bytearray(blob)
    def append(values,kind):
        values=np.asarray(values,dtype='<f4');binary.extend(b'\0'*(-len(binary)%4))
        view=len(result['bufferViews']);result['bufferViews'].append(dict(buffer=0,byteOffset=len(binary),byteLength=values.nbytes))
        index=len(result['accessors']);record=dict(bufferView=view,componentType=5126,count=len(values),type=kind)
        if kind=='SCALAR':record.update(min=[float(values.min())],max=[float(values.max())])
        result['accessors'].append(record);binary.extend(values.tobytes());return index
    time_id=append(times,'SCALAR');animation=result['animations'][0];animation['name']=name
    names={node['name']:i for i,node in enumerate(result['nodes']) if 'name' in node}
    for joint,values in tracks.items():
        if joint not in names:raise ValueError('Moving joint absent from source')
        matches=[ch for ch in animation['channels'] if ch['target']==dict(node=names[joint],path='rotation')]
        if len(matches)!=1:raise ValueError('Expected one original rotation channel per moving joint')
        sampler=matches[0]['sampler']
        if sum(ch['sampler']==sampler for ch in animation['channels'])!=1:
            raise ValueError('Cannot replace a shared sampler')
        values=np.asarray(values,dtype='<f4')
        if values.shape!=(len(times),4) or not np.isfinite(values).all() or np.max(abs(np.linalg.norm(values,axis=1)-1))>1e-6:
            raise ValueError('Invalid sampled quaternion track')
        animation['samplers'][sampler]=dict(input=time_id,output=append(values,'VEC4'),interpolation='LINEAR')
    result['buffers']=[dict(byteLength=len(binary))]
    return result,bytes(binary)


def build(run='hand-cycle'):
    if run!='hand-cycle' and not run.startswith('hand-cycle-'):raise ValueError('Use a separate hand-cycle run')
    out=output_path(run)
    if out.exists():raise FileExistsError('Refusing to overwrite a hand-cycle run')
    prerequisites=support_prerequisites(PREREQUISITE_RUN,('thumb-plane-m20','close-composite'))
    folder=output_path(PREREQUISITE_RUN);open_path=folder/'thumb-plane-m20.glb';reviewed_path=folder/'close-composite.glb'
    if sha(open_path)!=OPEN_SHA or sha(reviewed_path)!=REVIEWED_SHA:raise ValueError('Unexpected reviewed endpoints')
    source_manifest=json.loads((folder/'manifest.json').read_text())
    camera=next(e for e in source_manifest['cases'] if e['id']=='thumb-plane-m20')
    original,blob=load(open_path);reviewed,reviewed_blob=load(reviewed_path)
    opened=Clip(original,blob);closed=Clip(reviewed,reviewed_blob)
    if opened.duration>1e-8 or closed.duration>1e-8:raise ValueError('Protected endpoints must be static')
    if len([n for n in original['nodes'] if 'mesh' in n])!=1 or any(n.get('name')=='Dumbbell' for n in original['nodes']):
        raise ValueError('Bare hand source must contain only the skinned character')
    if original['nodes']!=reviewed['nodes']:raise ValueError('Endpoint node definitions differ')
    data=body(original,blob);preservation(body(reviewed,reviewed_blob),data)
    if opened.by_name.keys()!=closed.by_name.keys():raise ValueError('Endpoint joint names differ')
    recipes=[];bases={};deltas={};discarded_endpoint_drift={}
    for joint,index in opened.by_name.items():
        before=opened.local(index,0);after=closed.local(closed.by_name[joint],0)
        nonrotation_error={label:float(np.max(abs(np.asarray(before[channel])-np.asarray(after[channel]))))
            for label,channel in (('translation_component_m',0),('scale_component',2))}
        if joint in ALLOWED:
            # Exported static poses have submicrometre/float precision drift.
            # This animation takes rotations only; original open T/S tracks remain exact.
            if max(nonrotation_error.values())>=1e-5:raise ValueError('Reviewed endpoint nonrotation discrepancy exceeds existing matrix/position tolerance')
            discarded_endpoint_drift[joint]=nonrotation_error
        elif any(nonrotation_error.values()):raise ValueError('Unapproved endpoint translation/scale difference: '+joint)
        if joint not in ALLOWED:
            if before[1]!=after[1]:raise ValueError('Unapproved endpoint rotation difference: '+joint)
            continue
        base=normalized(before[1]);delta=local_delta(base,after[1]);sine=np.linalg.norm(delta[:3])
        angle=float(np.degrees(2*np.arctan2(sine,delta[3])))
        if sine<1e-8 or not 5<angle<20:raise ValueError('Unexpected reviewed rotation increment: '+joint)
        bases[joint]=base;deltas[joint]=delta
        recipes.append(dict(joint=joint,base_quaternion_xyzw=list(before[1]),reviewed_quaternion_xyzw=list(after[1]),
            local_delta_quaternion_xyzw=delta.tolist(),local_delta_axis= (delta[:3]/sine).tolist(),
            reviewed_delta_degrees=angle,closure_scale=closure_scale(joint),
            closure_total_delta_degrees=angle*closure_scale(joint),
            intended_nominal_closure_degrees=10 if joint.startswith('metacarpal') else {'1':60,'2':75,'3':45}[joint.split('-')[1][0]]))
    if set(bases)!=set(ALLOWED):raise ValueError('Missing required moving joints')
    inputs=[open_path,reviewed_path,folder/'manifest.json',folder/'validation.json',folder/'visual-review.json',
        Path(__file__),ROOT/'studio/heatsy_gltf.py',ROOT/'studio/hand_capabilities.py',ROOT/'studio/hand_capabilities_validate.py',ROOT/'pipeline/qa_glb.py']
    snapshots={p:sha(p) for p in inputs}
    times=np.arange(181,dtype=float)/FPS;out.mkdir(parents=True,exist_ok=False);rows=[]
    for id_,larger in (('reviewed-cycle',False),('closure-cycle',True)):
        tracks={joint:sampled_rotation(bases[joint],deltas[joint],closure_scale(joint) if larger else 1.,times) for joint in ALLOWED}
        generated,binary=append_tracks(original,blob,tracks,times,id_)
        if binary[:len(blob)]!=blob:raise ValueError('Original binary prefix changed')
        file=out/(id_+'.glb');save(file,generated,binary)
        output,output_blob=load(file)
        if output_blob[:len(blob)]!=blob:raise ValueError('Saved binary prefix changed')
        preservation(body(output,output_blob),data)
        produced=Clip(output,output_blob);samples=[]
        for time in (0.,1.5,3.,4.5,6.):
            world=produced.world(time)
            samples.append(dict(time=time,positions={name:np.asarray(world[produced.by_name[name]])[:3,3].tolist() for name in data['names']}))
        row=dict(id=id_,name='Open → reviewed modest curl → open' if not larger else 'Open → inferred full-closure candidate → open',
            glb=file.name,sha256=sha(file),**{key:copy.deepcopy(camera[key]) for key in ('focus','contextFocus','contextDistance','handFrame')},
            animation=dict(duration=DURATION,fps=FPS,key_count=181,interpolation='LINEAR',loop=True),
            expectedSamples=samples,expectedPositions=samples[0]['positions'],
            expected_samples_scope='Producer-decoded appended GLB positions; not native Blender parity or independent acceptance.',
            statuses=dict(technical='pending',visual='pending',movement='unapproved',human='unreviewed'),
            control=False,role='reviewed-amplitude control' if not larger else 'single larger closure diagnostic',
            recipe=dict(mode='reviewed' if not larger else 'closure',formula='qbase * (inverse(qbase) * qreviewed)^(scale * blend(time))',
                quaternion_order='xyzw',delta_path='shortest',axis_space='frozen local endpoint delta',
                joints=[dict(r,applied_scale=r['closure_scale'] if larger else 1.,applied_total_delta_degrees=r['closure_total_delta_degrees'] if larger else r['reviewed_delta_degrees']) for r in recipes]),
            notes='Bare-hand experimental cycle. Thumb and all unlisted local channels stay fixed. Larger target angles are inferred engineering values, not reference measurements or physiological limits. No exercise or anatomical approval.')
        rows.append(row)
    shutil.copytree(folder/'licenses',out/'licenses');shutil.copy2(folder/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    for path,digest in snapshots.items():
        if sha(path)!=digest:raise ValueError('Inputs changed during cycle generation: '+str(path))
    # Recheck source review and browser evidence after generation as well.
    if support_prerequisites(PREREQUISITE_RUN,('thumb-plane-m20','close-composite'))!=prerequisites:
        raise ValueError('Prerequisite review changed during build')
    manifest=dict(schema='hand-capabilities/1',side='L',cameraDistance=.50,cases=rows,
        source_sha256=OPEN_SHA,open_source_sha256=OPEN_SHA,reviewed_source_sha256=REVIEWED_SHA,
        source_paths=dict(open=open_path.relative_to(ROOT).as_posix(),reviewed=reviewed_path.relative_to(ROOT).as_posix()),
        source_hashes={p.relative_to(ROOT).as_posix():h for p,h in snapshots.items()},script_sha256=snapshots[Path(__file__)],
        source_sample_time_s=0.,upstream_motion_sha256=source_manifest['source_sha256'],
        upstream_motion_sample_time_s=source_manifest['source_sample_time_s'],
        original_binary_prefix=dict(byte_length=len(blob),sha256=hashlib.sha256(blob).hexdigest()),
        reviewed_endpoint_nonrotation_drift=dict(values=discarded_endpoint_drift,
            handling='Recorded only; never copied. Original open translation and scale sampler dictionaries/accessors remain exact.'),
        animation=dict(duration=DURATION,fps=FPS,key_count=181,interpolation='LINEAR'),
        timeline=dict(open_hold=[0,.6],closing=[.6,2.6],closed_hold=[2.6,3.4],opening=[3.4,5.4],final_open_hold=[5.4,6],
            easing='S(u)=6u^5-15u^4+10u^3; close S(u), open1-S(u); sample at exact i/30 before float32 time storage'),
        scope='Separate bare-left-hand diagnostic; no equipment, bilateral pose or new exercise animation. Static cupping limits and deformation gates unchanged; candidate may fail.',
        prerequisites=prerequisites,reference=dict(url=REFERENCE_URL,section='Exercise1 photographs',
            coordinator_observation='Straight fingers, hook shape, then fingers folded toward palm; thumb stays outside and wrist steady.',
            use='Qualitative shape only. These two cycles do not reproduce the photographed hook-stage sequence or its clinical protocol. No angle or timing was measured from the source.',
            clinical_instruction=False,media_redistributed=False),
        tool_versions=dict(python=sys.version.split()[0],numpy=np.__version__),
        rig_degrees_of_freedom=copy.deepcopy(source_manifest['rig_degrees_of_freedom']),
        bilateral_allowed=False,human_approval='PENDING',technical_status='PENDING INDEPENDENT VALIDATION')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(manifest=str(out/'manifest.json'),cases={row['id']:row['sha256'] for row in rows},status='BUILT_UNVALIDATED')))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',default='hand-cycle')
    build(parser.parse_args().run)
