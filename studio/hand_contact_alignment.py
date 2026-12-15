"""Bounded A/B contact-frame experiment on preserved static exported geometry.

A changes only the rigid equipment node. B changes one declared existing arm
joint's held quaternion. Mesh/weights/binds and every finger channel stay intact.
No successful grip, physiological range, or bilateral approval is inferred.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import numpy as np

from hand_capabilities import ROOT, output_path, digest, unit
from hand_capabilities_validate import (Clip, body, load, local_matrices, masks,
    posed_vertices, preservation, screen)
from heatsy_gltf import save, accessor
from head_support_validate import (equipment_triangles, convex_components,
    penetration_depth, nearest_surface, deformation, crossings)
from hand_contact_geometry import closest_surface

SOURCE=ROOT/'outputs/hand-capabilities/combined-support/one-hand-support.glb'
SOURCE_HASH='518eba94b7fe5682c58b5401613309b819a7d00918aa9abb15e3adacf6aa1114'


def rotation(axis,degrees):
    x,y,z=unit(axis);k=np.array([[0,-z,y],[z,0,-x],[-y,x,0.]])
    t=np.deg2rad(degrees)
    return np.eye(3)+np.sin(t)*k+(1-np.cos(t))*(k@k)


def quaternion(matrix):
    """Stable orthogonal polar factor -> glTF xyzw; reject non-rigid inputs."""
    a=np.asarray(matrix,float)
    if a.shape!=(3,3) or not np.isfinite(a).all() or np.max(abs(a.T@a-np.eye(3)))>1e-5 or np.linalg.det(a)<0:
        raise ValueError('Expected a rigid proper rotation')
    u,_,vt=np.linalg.svd(a);a=u@vt
    # Symmetric eigenproblem avoids a trace-near-minus-one division.
    xx,xy,xz=a[0];yx,yy,yz=a[1];zx,zy,zz=a[2]
    k=np.array([[xx-yy-zz,xy+yx,xz+zx,zy-yz],
                [xy+yx,yy-xx-zz,yz+zy,xz-zx],
                [xz+zx,yz+zy,zz-xx-yy,yx-xy],
                [zy-yz,xz-zx,yx-xy,xx+yy+zz]])/3
    _,vectors=np.linalg.eigh(k);q=vectors[:,-1]
    return q if q[3]>=0 else -q


def subtree(index,parents):
    result={index}
    while True:
        new=result|{i for i,p in parents.items() if p in result}
        if new==result:return result
        result=new


def rotate_arm(g,b,joint,axis,degrees):
    """Only declared root changes locally; descendants keep their original keys."""
    if joint not in ('wrist.L','lowerarm01.L') or not 0<abs(degrees)<=20:
        raise ValueError('Unsupported bounded arm test')
    clip=Clip(g,b);world={i:np.asarray(m) for i,m in clip.world(0).items()}
    index=clip.by_name[joint];pivot=world[index][:3,3];r=rotation(axis,degrees)
    t=np.eye(4);t[:3,:3]=r;t[:3,3]=pivot-r@pivot
    expected={i:t@m if i in subtree(index,clip.parent) else m.copy() for i,m in world.items()}
    local=np.linalg.inv(world[clip.parent[index]])@expected[index]
    scales=np.asarray(g['nodes'][index].get('scale',[1.,1.,1.]));q=quaternion(local[:3,:3]/scales)
    channels=[(a,c) for a in g['animations'] for c in a['channels'] if c['target']==dict(node=index,path='rotation')]
    if len(channels)!=1:raise ValueError('Expected one held rotation channel')
    animation,channel=channels[0];sampler=animation['samplers'][channel['sampler']]
    acc=g['accessors'][sampler['output']];view=g['bufferViews'][acc['bufferView']]
    if acc['count']!=1 or acc['type']!='VEC4' or acc['componentType']!=5126 or view.get('byteStride',16)!=16:
        raise ValueError('Expected an isolated float32 held quaternion')
    start=view.get('byteOffset',0)+acc.get('byteOffset',0);changed=bytearray(b)
    changed[start:start+16]=np.asarray(q,dtype='<f4').tobytes()
    g['nodes'][index]['rotation']=q.tolist()
    return bytes(changed),expected,dict(joint=joint,axis_world=list(axis),degrees=degrees,
        pivot_world=pivot.tolist(),changed_binary_span=[start,start+16],scope='Single existing arm-joint rotation; all finger/thumb local channels retained')


def static_morphed_body(g, b, data):
    """Return the body inputs with static glTF POSITION targets applied before skinning."""
    index, node = next((i, n) for i, n in enumerate(g['nodes']) if 'skin' in n)
    mesh = g['meshes'][node['mesh']]
    targets = mesh['primitives'][0].get('targets', [])
    if not targets:
        return data
    if any(channel['target'] == {'node': index, 'path': 'weights'}
           for animation in g.get('animations', []) for channel in animation['channels']):
        raise ValueError('Static fixture cannot contain animated morph weights')
    weights = np.asarray(node.get('weights', mesh.get('weights', np.zeros(len(targets)))), dtype=float)
    if weights.shape != (len(targets),) or not np.isfinite(weights).all():
        raise ValueError('Invalid static morph weights')
    positions = data['attributes']['POSITION'].astype(float)
    for weight, target in zip(weights, targets):
        if weight and 'POSITION' in target:
            delta = accessor(g, b, target['POSITION'])
            if delta.shape != positions.shape or not np.isfinite(delta).all():
                raise ValueError('Invalid static morph positions')
            positions += weight * delta
    return {**data, 'attributes': {**data['attributes'], 'POSITION': positions}}


def case_data(path):
    g,b=load(path);clip=Clip(g,b)
    if clip.duration>1e-8:raise ValueError('Static fixtures only')
    data=body(g,b);world={i:np.asarray(m) for i,m in clip.world(0).items()}
    posed=posed_vertices(static_morphed_body(g,b,data),world)
    return dict(g=g,b=b,clip=clip,data=data,world=world,local=local_matrices(clip),posed=posed)


def frame(case):
    w=case['world'];names=case['clip'].by_name
    point=lambda name:w[names[name]][:3,3]
    long=unit(point('finger3-1.L')-point('wrist.L'))
    normal=unit(np.cross(long,point('finger2-1.L')-point('finger5-1.L')))
    return dict(origin=point('wrist.L').tolist(),longitudinal=long.tolist(),normal=normal.tolist(),across=np.cross(normal,long).tolist(),
                joint_positions={name:point(name).tolist() for name in names if name.endswith('.L') and name.startswith(('finger','wrist','lowerarm'))})


def inspect(case,base,expected,arm,eq_expected):
    data=case['data'];preserved=preservation(data,base['data']);regions=masks(data,'L')
    equipment=equipment_triangles(case['g'],case['b']);np.testing.assert_array_equal(equipment,equipment_triangles(base['g'],base['b']))
    equipment_index=case['clip'].by_name['Dumbbell'];matrix=case['world'][equipment_index]
    np.testing.assert_allclose(matrix,eq_expected,atol=1e-6,rtol=0)
    world_equipment=(np.c_[equipment.reshape(-1,3),np.ones(equipment.size//3)]@matrix.T)[:,:3].reshape(-1,3,3)
    shaft_ids=np.flatnonzero((abs(equipment[:,:,0]).max(axis=1)<.076)&(np.ptp(equipment[:,:,0],axis=1)>.01))
    shaft=world_equipment[shaft_ids];parts=convex_components(equipment)
    local=(np.c_[case['posed'],np.ones(len(case['posed']))]@np.linalg.inv(matrix).T)[:,:3]
    depth=penetration_depth(local,parts);tri=data['tri'];posed=case['posed'];rest=data['attributes']['POSITION']
    # Purely degenerate faces cannot supply normals; expose how many were excluded.
    area=np.linalg.norm(np.cross(posed[tri[:,1]]-posed[tri[:,0]],posed[tri[:,2]]-posed[tri[:,0]]),axis=1)
    rows={};diagnostics=[]
    for region in ('palm','thumb','digit2','digit3','digit4','digit5'):
        if region=='thumb':mask=regions['thumb']
        elif region.startswith('digit'):
            digit=region[-1];names=np.array([n.startswith('finger'+digit+'-') and n.endswith('.L') for n in data['names']])
            mask=(data['attributes']['WEIGHTS_0']*names[data['attributes']['JOINTS_0'].astype(int)]).sum(axis=1)>.5
        else:mask=regions[region]
        face_mask=np.all(mask[tri],axis=1);ids=np.flatnonzero(face_mask&(area>0));faces=posed[tri[ids]]
        near=closest_surface(faces,world_equipment);target=closest_surface(faces,shaft)
        for witness,which in ((near,'equipment'),(target,'shaft')):
            witness['hand_face_index']=int(ids[witness['hand_face_index']])
            if which=='shaft':witness['equipment_face_index']=int(shaft_ids[witness['equipment_face_index']])
        distances=nearest_surface(posed[mask],shaft)
        direction=np.asarray(target['equipment_point'])-target['hand_point']
        # Geometric first-order motion toward this witness under each arm DOF.
        reach={}
        for joint in ('wrist.L','lowerarm01.L'):
            pivot=case['world'][case['clip'].by_name[joint]][:3,3];lever=np.asarray(target['hand_point'])-pivot
            reach[joint]={name:float(np.dot(np.cross(np.asarray(axis),lever),unit(direction)))*np.pi/180*1000 if np.linalg.norm(direction)>1e-12 else 0.
                          for name,axis in frame(base).items() if name in ('across','normal','longitudinal')}
        rows[region]=dict(nearest_equipment=near,shaft=target,vertices=int(mask.sum()),faces=len(ids),
            excluded_degenerate_faces=int((face_mask&(area==0)).sum()),max_penetration_m=float(depth[mask].max()),
            vertices_within_5mm_shaft=int((distances<.005).sum()),nearest_shaft_vertex_gap_m=float(distances.min()),
            available_approach_mm_per_degree=reach,
            approach_scope='Instantaneous rigid-joint surface-witness derivative only; not collision-free or physiological available travel')
        diagnostics.append(dict(region=region+' nearest',handPoint=near['hand_point'],equipmentPoint=near['equipment_point'],
            handNormal=near['hand_normal'],equipmentNormal=near['equipment_normal'],gapMm=near['gap_m']*1000))
    metric={name:deformation(rest,posed,tri,regions[name]) for name in ('hand','wrist_boundary','thumb','thumb_web','forearm')}
    # Expanded moving-root transition includes every incident edge; independent of finger masks.
    if arm:
        affected=subtree(base['clip'].by_name[arm['joint']],base['clip'].parent)
        mass=(data['attributes']['WEIGHTS_0']*np.array([i in affected for i in data['joints']])[data['attributes']['JOINTS_0'].astype(int)]).sum(axis=1)
        boundary=(mass>.02)&(mass<.98);boundary[np.unique(tri[np.any(boundary[tri],axis=1)])]=True
        metric['changed_arm_boundary']=deformation(rest,posed,tri,boundary)
    local_error=max(float(np.max(abs(case['local'][n]-base['local'][n]))) for n in data['names'] if not arm or n!=arm['joint'])
    world_error=max(float(np.max(abs(case['world'][i]-expected[i]))) for i in data['joints'])
    prediction=posed_vertices(data,expected);mesh_error=float(np.max(abs(prediction-posed)))
    bone_error=max(abs(np.linalg.norm(case['world'][i][:3,3]-case['world'][p][:3,3])-np.linalg.norm(base['world'][i][:3,3]-base['world'][p][:3,3]))
                   for i,p in case['clip'].parent.items() if i in data['joints'] and p in data['joints'])
    hand_faces=posed[tri[np.any(regions['hand'][tri],axis=1)]]
    intersect=crossings(hand_faces,world_equipment)
    body_intersect=crossings(posed[tri],world_equipment)
    checks=dict(preservation=True,unselected_local_transforms=local_error<1e-5,expected_joint_transforms=world_error<1e-5,
                full_mesh_prediction=mesh_error<1e-5,bone_lengths=bone_error<1e-5,
                equipment_rigid=np.max(abs(matrix[:3,:3].T@matrix[:3,:3]-np.eye(3)))<1e-5,
                palm_contact=rows['palm']['shaft']['gap_m']<.005,body_vertex_penetration=float(depth.max())<.003,
                hand_equipment_crossings=intersect['with_0_1mm_margin']==0,
                body_equipment_crossings=body_intersect['with_0_1mm_margin']==0)
    checks.update({name+'_deformation':screen(m) for name,m in metric.items() if name!='forearm'})
    # Record all regions independently; no single palm point is a full-grip certificate.
    coverage={name:r['shaft']['gap_m']<.005 for name,r in rows.items()}
    checks={k:bool(v) for k,v in checks.items()}
    return dict(technical_pass=all(checks.values()),checks=checks,preservation=preserved,
        max_local_error=local_error,max_world_error=world_error,max_full_mesh_error_m=mesh_error,
        max_bone_length_error_m=float(bone_error),max_body_penetration_m=float(depth.max()),
        deformation=metric,contacts=rows,contactDiagnostics=diagnostics,frame=frame(case),
        hand_equipment_crossings=intersect,body_equipment_crossings=body_intersect,
        all_region_gap_hypothesis=all(coverage.values()),region_gap_flags=coverage,
        grip_expectation='Generic enveloping shaft hypothesis, not an approved exercise or reference-established per-digit target. All six regions are reported; full grip approval requires additional exact references and visual review.',
        limitations=['Triangle normals follow mesh winding; they are not measured contact forces.',
                    'Contact coverage counts vertices, not area or force; mixed digit faces are excluded from regional gaps.',
                    'Proper crossing test excludes coplanar overlap/containment; vertex penetration alone is incomplete.',
                    'Forearm deformation diagnostic retains its inherited non-gating status; changed arm boundary is screened separately.',
                    'Static endpoint and instantaneous derivatives do not establish collision-free motion, physiological limits or load-bearing.'])


def build(run,fit_path):
    out=output_path(run)
    if out.exists():raise FileExistsError('Refusing to overwrite evidence')
    if digest(SOURCE)!=SOURCE_HASH:raise ValueError('Baseline changed')
    fit=json.loads(Path(fit_path).read_text())
    if fit['source_sha256']!=SOURCE_HASH:raise ValueError('Fit uses a different source')
    base=case_data(SOURCE);source_manifest=json.loads(SOURCE.with_name('manifest.json').read_text())
    template=next(e for e in source_manifest['cases'] if e['id']=='one-hand-support')
    axis=frame(base)['across'];eq=base['world'][base['clip'].by_name['Dumbbell']]
    plans=[dict(id='baseline',name='Before: combined support',equipment_world_matrix=eq.tolist())]
    for candidate in fit['candidates']:
        plan=deepcopy(candidate);plan['name']='Rejected fit: '+plan['name'];plan['rejected_fit']=True
        plans.append(plan)
    plans += [dict(id='b-wrist',name='B: wrist alignment -20 degrees',equipment_world_matrix=eq.tolist(),joint='wrist.L',degrees=-20),
              dict(id='b-forearm',name='B: forearm alignment -10 degrees',equipment_world_matrix=eq.tolist(),joint='lowerarm01.L',degrees=-10)]
    if len(plans)>6 or len({p['id'] for p in plans})!=len(plans):raise ValueError('Expected bounded unique baseline + at most3 A +2 B cases')
    sources=[SOURCE,Path(fit_path),Path(__file__),ROOT/'studio/hand_contact_geometry.py',ROOT/'studio/hand_capabilities_validate.py',ROOT/'studio/head_support_validate.py']
    snapshot={str(p):digest(p) for p in sources};out.mkdir(parents=True)
    entries=[];results=[]
    finger_focus=np.mean([base['world'][base['clip'].by_name[f'finger{i}-2.L']][:3,3] for i in (2,3,4,5)],axis=0)
    wrist_focus=(base['world'][base['clip'].by_name['wrist.L']][:3,3]+base['world'][base['clip'].by_name['lowerarm02.L']][:3,3])/2
    for plan in plans:
        output_path(plan['id']);g=deepcopy(base['g']);b=base['b'];expected=base['world'];arm=None
        target=np.asarray(plan['equipment_world_matrix'],float)
        if plan.get('joint'):b,expected,arm=rotate_arm(g,b,plan['joint'],axis,plan['degrees'])
        else:
            i=base['clip'].by_name['Dumbbell'];node=g['nodes'][i]
            if i in base['clip'].parent:raise ValueError('Equipment must remain root-level')
            node['translation']=target[:3,3].tolist();node['rotation']=quaternion(target[:3,:3]).tolist()
        path=out/(plan['id']+'.glb')
        if plan['id']=='baseline':shutil.copy2(SOURCE,path)
        else:save(path,g,b)
        case=case_data(path);record=inspect(case,base,expected,arm,target)
        entry=deepcopy(template);entry.update(id=plan['id'],name=plan['name'],glb=path.name,sha256=digest(path),
            fingerFocus=finger_focus.tolist(),wristFocus=wrist_focus.tolist(),contactDistance=.42,
            expectedPositions={name:expected[i][:3,3].tolist() for name,i in zip(base['data']['names'],base['data']['joints'])},
            contactDiagnostics=record.pop('contactDiagnostics'),contactAlignment=dict(arm=arm,equipment_world_matrix=target.tolist()),
            notes=('REJECTED COLLISION FIT: proximity is not contact acceptance. ' if plan.get('rejected_fit') else '')+'Fixed finger/thumb local pose. '+('Equipment fixed; only declared arm joint changes.' if arm else 'All body joints fixed; only equipment rigid placement changes.')+' Feasibility diagnostic; no exercise or full-grip approval.')
        entry.pop('placement',None);entries.append(entry)
        results.append(dict(id=plan['id'],glb_sha256=entry['sha256'],status='PASS' if record['technical_pass'] else 'PARTIAL',**record))
        print(plan['id'],results[-1]['status'],{n:round(v['shaft']['gap_m']*1000,3) for n,v in record['contacts'].items()},flush=True)
    for path,h in snapshot.items():
        if digest(path)!=h:raise ValueError('Inputs changed during build')
    manifest=dict(schema='hand-capabilities/1',source_sha256=source_manifest['source_sha256'],cases=entries,side='L',cameraDistance=.65,
                  scope='Bounded contact alignment, static only; bilateral blocked',bilateral_allowed=False,inputs=snapshot,
                  build_source_sha256=digest(__file__),baseline_glb_sha256=SOURCE_HASH)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    result=dict(schema='hand-capabilities-validation/1',status='PARTIAL',manifest_sha256=digest(out/'manifest.json'),cases=results,
        thresholds=dict(contact_m=.005,penetration_m=.003,position_m=1e-5,min_edge=.5,max_edge=2,min_area=.1),
        full_grip_approved=False,human_approved=False,bilaterally_approved=False,inputs=snapshot)
    (out/'validation.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--fit',type=Path,required=True)
    a=parser.parse_args();print(build(a.run,a.fit))
