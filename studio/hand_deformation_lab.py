"""Controlled MPFB hand derivatives. No protected file is ever overwritten.

Source geometry and target angles are shared; each initial case changes one cause.
Existing deformation thresholds are imported unchanged, never tuned here.
"""
import argparse
import copy
import json
from pathlib import Path
import time
import numpy as np
from scipy.spatial.transform import Rotation
from hand_cycle import normalized, multiply, local_delta, append_tracks, blend
from hand_cycle_validate import load_cycle, region_masks, prepare_deformation, measure_deformation
from hand_capabilities_validate import posed_vertices, sha, masks
from heatsy_gltf import save
from qa_glb import trs

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb'
SOURCE_SHA='9fdd880d83167e3ebc034f62fd85cbad62767331542e71dbd93dab4035771436'
JOINT='finger3-2.L'


def unit(v):
    v=np.asarray(v,float)
    if not np.isfinite(v).all() or np.linalg.norm(v)<1e-10:raise ValueError('Degenerate axis')
    return v/np.linalg.norm(v)


def quat(axis,degrees):
    a=np.deg2rad(degrees)/2
    return np.r_[unit(axis)*np.sin(a),np.cos(a)]


def fixture():
    if sha(SOURCE)!=SOURCE_SHA:raise ValueError('Changed protected source')
    c=load_cycle(SOURCE)
    end=load_cycle(ROOT/'outputs/hand-capabilities/combined-bare/close-composite.glb')
    c['axes']={n:unit(local_delta(c['clip'].local(c['clip'].by_name[n],0)[1],end['clip'].local(end['clip'].by_name[n],0)[1])[:3])
        for n in c['data']['names'] if n.startswith('finger') and n.endswith('.L') and not n.startswith('finger1-')}
    return c


def worlds(case,angles,axis_mode='inferred',translations=None,rest=False):
    clip=case['clip'];local={};out={}
    for i,n in enumerate(case['g']['nodes']):
        t,q,s=clip.local(i,0) if not rest else (n.get('translation',[0,0,0]),n.get('rotation',[0,0,0,1]),n.get('scale',[1,1,1]))
        name=n.get('name')
        if translations and name in translations:t=np.asarray(t)+translations[name]
        if name in angles:
            axis=case['axes'][name] if axis_mode=='inferred' else np.array([np.sign(case['axes'][name][0]),0,0])
            q=multiply(q,quat(axis,angles[name]))
        local[i]=np.asarray(trs(t,q,s))
    def visit(i):
        if i not in out:out[i]=visit(clip.parent[i])@local[i] if i in clip.parent else local[i]
        return out[i]
    for i in local:visit(i)
    return out


def qmul(a,b):
    return np.concatenate((a[...,3,None]*b[...,:3]+b[...,3,None]*a[...,:3]+np.cross(a[...,:3],b[...,:3]),
        (a[...,3]*b[...,3]-np.sum(a[...,:3]*b[...,:3],axis=-1))[...,None]),axis=-1)


def dqs(data,world,selection=None):
    """Normalized dual quaternion blend; rigid operators only (float tolerance)."""
    ops=np.array([world[j] for j in data['joints']])@data['ibm']
    rigidity=np.max(abs(ops[:,:3,:3].transpose(0,2,1)@ops[:,:3,:3]-np.eye(3)))
    if rigidity>1e-5:raise ValueError('DQS input contains nonrigid transform')
    real=Rotation.from_matrix(ops[:,:3,:3]).as_quat()
    dual=.5*qmul(np.c_[ops[:,:3,3],np.zeros(len(ops))],real)
    j=data['attributes']['JOINTS_0'].astype(int);w=data['attributes']['WEIGHTS_0']
    r=real[j];d=dual[j];ref=r[np.arange(len(r)),w.argmax(axis=1)]
    sign=np.where(np.sum(r*ref[:,None,:],axis=2)<0,-1.,1.)
    qr=np.sum(r*(w*sign)[...,None],axis=1);qd=np.sum(d*(w*sign)[...,None],axis=1)
    norm=np.linalg.norm(qr,axis=1);qr/=norm[:,None];qd/=norm[:,None]
    qd-=qr*np.sum(qr*qd,axis=1)[:,None]
    conj=qr.copy();conj[:,:3]*=-1
    x=data['attributes']['POSITION'];p=qmul(qmul(qr,np.c_[x,np.zeros(len(x))]),conj)[:,:3]+2*qmul(qd,conj)[:,:3]
    if selection is not None:
        original=posed_vertices(data,world);original[selection]=p[selection];return original
    return p


def weight_variant(case,kind):
    data=copy.deepcopy(case['data']);attrs=data['attributes'];j=attrs['JOINTS_0'].astype(int);w=attrs['WEIGHTS_0'].astype(float)
    parent=data['names'].index('finger3-1.L');child=data['names'].index(JOINT)
    wp=np.sum(w*(j==parent),axis=1);wc=np.sum(w*(j==child),axis=1)
    bind=np.linalg.inv(data['ibm']);pivot=bind[child,:3,3];direction=unit(bind[child,:3,1]);x=attrs['POSITION']
    axial=(x-pivot)@direction;region=(wp+wc>.99999)&(abs(axial)<.018)
    fraction=wc.copy()
    if kind=='smooth':
        # Weld UV duplicates for neighbour aggregation; never touch other joints/regions.
        _,inverse=np.unique(np.round(x,7),axis=0,return_inverse=True)
        tri=inverse[data['tri']];edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
        count=np.bincount(inverse);mass=np.bincount(inverse,weights=wc)/count;eligible=np.bincount(inverse,weights=region)/count>.999
        a,b=edges.T;degree=np.bincount(np.r_[a,b],minlength=len(mass))
        for _ in range(8):
            total=np.bincount(np.r_[a,b],weights=np.r_[mass[b],mass[a]],minlength=len(mass))
            updated=total/np.maximum(degree,1);mass[eligible]=.5*(mass[eligible]+updated[eligible])
        fraction=mass[inverse]
    elif kind in ('axial','shifted'):
        # A bounded 16mm linear longitudinal transition, optional +2mm placement.
        centre=.002 if kind=='shifted' else 0.
        target=np.clip(.5+(axial-centre)/.016,0,1)
        taper=np.clip((.018-abs(axial))/.004,0,1)
        fraction=wc*(1-taper)+target*taper
    else:raise ValueError(kind)
    attrs['JOINTS_0']=j.copy();attrs['WEIGHTS_0']=w.astype(np.float32)
    attrs['JOINTS_0'][region]=[parent,child,0,0]
    attrs['WEIGHTS_0'][region]=np.c_[1-fraction[region],fraction[region],np.zeros((region.sum(),2))]
    return data,region


def pivot_variant(case):
    data=copy.deepcopy(case['data']);bind=np.linalg.inv(data['ibm']);idx=data['names'].index(JOINT)
    p=bind[idx,:3,3];direction=unit(bind[idx,:3,1]);x=data['attributes']['POSITION']
    j=data['attributes']['JOINTS_0'];w=data['attributes']['WEIGHTS_0'];pair=[data['names'].index('finger3-1.L'),idx]
    selected=np.sum(w*np.isin(j,pair),axis=1)>.9999
    section=x[selected&(abs((x-p)@direction)<.002)]
    if len(section)<8:raise ValueError('Insufficient pivot cross-section')
    local=(section-p)@bind[idx,:3,:3];offset=(local.min(axis=0)+local.max(axis=0))/2;offset[1]=0
    delta=bind[idx,:3,:3]@offset;new=bind[idx].copy();new[:3,3]+=delta;data['ibm'][idx]=np.linalg.inv(new)
    clip=case['clip'];node=clip.by_name[JOINT];parent=clip.parent[node];parentname=case['g']['nodes'][parent]['name']
    pb=bind[data['names'].index(parentname)]
    translations={JOINT:np.linalg.solve(pb[:3,:3],delta)}
    for child in case['g']['nodes'][node].get('children',[]):
        translations[case['g']['nodes'][child]['name']]=-np.linalg.solve(bind[idx,:3,:3],delta)
    return data,translations,dict(offset_local_m=offset.tolist(),section_vertices=len(section))


def strain_corrector(data,selection,*,edge_floor=.56):
    """Offline local strain projection, a geometric candidate, not a skin model.

    Weld split UV vertices, pin every unselected vertex, constrain ordinary edges.
    A safety margin inside the unchanged acceptance interval allows export error.
    """
    if not .5 < edge_floor <= 1.:raise ValueError('Expected an authoring margin above the deformation floor')
    rest=data['attributes']['POSITION'];unique,inverse=np.unique(np.round(rest,7),axis=0,return_inverse=True)
    tri=inverse[data['tri']];edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    count=np.bincount(inverse);movable=np.bincount(inverse,weights=selection)/count>.999
    lengths=np.linalg.norm(unique[edges[:,1]]-unique[edges[:,0]],axis=1)
    keep=(lengths>=.0005)&np.any(movable[edges],axis=1);edges=edges[keep];lengths=lengths[keep]
    a,b=edges.T;mob=movable.astype(float);denom=mob[a]+mob[b]
    faces=tri[np.any(movable[tri],axis=1)]
    v=unique[faces];area0=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)/2
    # Greedy edge colors permit independent simultaneous Gauss-Seidel projections.
    colors=[];remaining=np.arange(len(edges))
    while len(remaining):
        used=set();chosen=[];later=[]
        for e in remaining:
            if int(a[e]) in used or int(b[e]) in used:later.append(e)
            else:chosen.append(e);used.update((int(a[e]),int(b[e])))
        colors.append(np.array(chosen));remaining=np.array(later,dtype=int)
    def correct(posed,iterations=160):
        p=np.column_stack([np.bincount(inverse,weights=posed[:,k])/count for k in range(3)])
        original=p.copy()
        for iteration in range(iterations):
            worst=0.
            for ids in colors:
                va,vb=a[ids],b[ids];v=p[vb]-p[va];l=np.linalg.norm(v,axis=1);goal=np.clip(l,edge_floor*lengths[ids],1.85*lengths[ids]);diff=l-goal
                worst=max(worst,float(abs(diff).max(initial=0)))
                direction=v/np.maximum(l[:,None],1e-12);delta=direction*(diff/denom[ids])[:,None]
                p[va]+=delta*mob[va,None];p[vb]-=delta*mob[vb,None]
            v=p[faces];normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);area=np.linalg.norm(normal,axis=1)/2
            bad=np.flatnonzero((area0>1e-12)&(area<.15*area0))
            for f in bad:
                ids=faces[f];x=p[ids];cross=np.cross(x[1]-x[0],x[2]-x[0]);n=unit(cross)
                gradients=np.array([np.cross(x[1]-x[2],n),np.cross(x[2]-x[0],n),np.cross(x[0]-x[1],n)])/2
                delta=(.15*area0[f]-np.linalg.norm(cross)/2)/np.sum(mob[ids,None]*gradients**2)
                p[ids]+=delta*mob[ids,None]*gradients
                worst=max(worst,abs(delta)*np.linalg.norm(gradients,axis=1).max())
            if worst<1e-8:break
        result=posed.copy();result[selection]=p[inverse[selection]]
        return result,dict(iterations=iteration+1,maximum_displacement_m=float(np.linalg.norm(p-original,axis=1).max()),remaining_projection_error_m=worst)
    return correct


def initial(run):
    if not run.startswith('lab-') or not run.replace('-','').isalnum():raise ValueError('Invalid lab run')
    out=ROOT/'outputs/hand-deformation'/run;out.mkdir(exist_ok=False)
    c=fixture();data=c['data'];mask=region_masks(data,c['clip'])[JOINT+'/expanded_boundary']
    prepared=prepare_deformation(data['attributes']['POSITION'],data['tri'],mask)
    variants={'original':(data,'inferred',None,'lbs'),'native-axis':(data,'native',None,'lbs'),'dqs':(data,'inferred',None,'dqs')}
    changes={}
    for kind in ('smooth','axial','shifted'):
        d,m=weight_variant(c,kind);variants['weight-'+kind]=(d,'inferred',None,'lbs');changes[kind]=int(m.sum())
    d,t,p=pivot_variant(c);variants['pivot-centre']=(d,'inferred',t,'lbs')
    rest_error=np.max(abs(posed_vertices(d,worlds(c,{},translations=t,rest=True))-posed_vertices(data,worlds(c,{},rest=True))))
    report={'schema':'hand-deformation-lab/1','source_sha256':sha(SOURCE),'script_sha256':sha(__file__),'joint':JOINT,'axis_local':c['axes'][JOINT].tolist(),
        'native_axis_difference_deg':float(np.degrees(np.arccos(abs(c['axes'][JOINT][0])))),'pivot':dict(**p,rest_preservation_error_m=float(rest_error)),
        'weight_changed_vertices':changes,'angles_degrees':list(range(0,91,5)),'cases':{},'thresholds':{'edge_min':.5,'edge_max':2.,'area_min':.1},'human':'PENDING'}
    for name,(d,axis,translation,method) in variants.items():
        series=[];start=time.perf_counter();positions=[]
        for angle in report['angles_degrees']:
            world=worlds(c,{JOINT:angle},axis,translation);posed=dqs(d,world) if method=='dqs' else posed_vertices(d,world)
            series.append(dict(angle=angle,**measure_deformation(posed,prepared)));positions.append(posed)
        report['cases'][name]={'samples':series,'first_fail_degrees':next((r['angle'] for r in series if not r['passed']),None),'seconds':time.perf_counter()-start}
        np.savez_compressed(out/(name+'.npz'),positions=np.array(positions),joints=d['attributes']['JOINTS_0'],weights=d['attributes']['WEIGHTS_0'],ibm=d['ibm'])
        print(name,[(r['angle'],round(r['minimum'],3),r['below_half']) for r in series[::3]],flush=True)
    np.savez_compressed(out/'source.npz',positions=data['attributes']['POSITION'],triangles=data['tri'],region=mask)
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',default='lab-01');args=parser.parse_args();initial(args.run)
