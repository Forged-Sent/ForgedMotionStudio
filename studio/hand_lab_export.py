"""Export controlled lab cycles, including pre-skin corrective morph targets."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import time
import numpy as np
from hand_deformation_lab import (ROOT, SOURCE, fixture, worlds, quat, multiply, normalized,
    weight_variant, pivot_variant, dqs, strain_corrector, masks, sha)
from hand_cycle import append_tracks,blend
from heatsy_gltf import save,load,accessor
from hand_capabilities_validate import Clip,body,posed_vertices


def add(g,b,values,kind,component=5126):
    values=np.asarray(values,dtype={5126:'<f4',5123:'<u2'}[component]);b.extend(b'\0'*(-len(b)%4))
    view=len(g['bufferViews']);g['bufferViews'].append(dict(buffer=0,byteOffset=len(b),byteLength=values.nbytes))
    a=dict(bufferView=view,componentType=component,count=len(values),type=kind)
    if kind in ('VEC3','SCALAR'):
        rows=values.reshape(len(values),-1);a.update(min=rows.min(axis=0).tolist(),max=rows.max(axis=0).tolist())
    result=len(g['accessors']);g['accessors'].append(a);b.extend(values.tobytes());return result


def normals(p,tri):
    n=np.zeros_like(p,dtype=float);x=p[tri];face=np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
    for k in range(3):np.add.at(n,tri[:,k],face)
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)


def morph_values(g,b,time):
    node=next(i for i,n in enumerate(g['nodes']) if 'skin' in n)
    primitive=g['meshes'][g['nodes'][node]['mesh']]['primitives'][0];targets=primitive.get('targets',[])
    if not targets:return None
    ch=next(c for c in g['animations'][0]['channels'] if c['target']==dict(node=node,path='weights'))
    s=g['animations'][0]['samplers'][ch['sampler']];t=accessor(g,b,s['input'])[:,0];v=accessor(g,b,s['output']).reshape(len(t),len(targets))
    weights=np.array([np.interp(time,t,v[:,k]) for k in range(len(targets))])
    return sum(weights[k]*accessor(g,b,target['POSITION']) for k,target in enumerate(targets))


def decoded(g,b,t):
    data=body(g,b);delta=morph_values(g,b,t)
    if delta is not None:data['attributes']['POSITION']=data['attributes']['POSITION']+delta
    return posed_vertices(data,Clip(g,b).world(t))


def export(run,refined=False):
    if not run.startswith('deform-') or not run.replace('-','').isalnum():raise ValueError('Invalid lab export')
    out=ROOT/'outputs/hand-capabilities'/run;out.mkdir(exist_ok=False)
    c=fixture();original=c['data'];source_manifest=json.loads(SOURCE.with_name('manifest.json').read_text())
    camera=next(r for r in source_manifest['cases'] if r['id']=='thumb-plane-m20')
    rows=[];record={'source_sha256':sha(SOURCE),'script_sha256':sha(__file__),'lab_sha256':sha(ROOT/'studio/hand_deformation_lab.py'),'cases':{}}
    for mode in ('pip','full'):
        target={'finger3-2.L':90.} if mode=='pip' else {f'finger{i}-{s}.L':a for i in range(2,6) for s,a in [(1,60),(2,75),(3,45)]}
        variants=('original','centred-wide-dqs','hand-wide-dqs') if refined else ('original','native-axis','weight-axial','pivot-centre','dqs','corrective','pivot-corrective')
        for variant in variants:
            ident=mode+'-'+variant;start=time.perf_counter();data=original;trans=None;axis='native' if variant=='native-axis' else 'inferred'
            if variant=='weight-axial':data,_=weight_variant(c,'axial')
            if variant.startswith('pivot'):data,trans,_=pivot_variant(c)
            if variant=='centred-wide-dqs':
                from hand_lab_refine import wide_weights
                data,trans,_=pivot_variant(c);data,_=wide_weights(data)
            if variant=='hand-wide-dqs':
                from hand_lab_refine import hand_candidate
                data,trans,_=hand_candidate(c)
            times=np.arange(181)/30;tracks={}
            for name,angle in target.items():
                a=c['axes'][name] if axis=='inferred' else [np.sign(c['axes'][name][0]),0,0]
                base=c['clip'].local(c['clip'].by_name[name],0)[1]
                tracks[name]=np.array([normalized(multiply(base,quat(a,angle*blend(t)))) for t in times])
            g,blob=append_tracks(c['g'],c['b'],tracks,times,ident);b=bytearray(blob)
            node=next(i for i,n in enumerate(g['nodes']) if 'skin' in n);skin=g['skins'][g['nodes'][node]['skin']];primitive=g['meshes'][g['nodes'][node]['mesh']]['primitives'][0]
            if variant in ('weight-axial','centred-wide-dqs','hand-wide-dqs'):
                primitive['attributes']['JOINTS_0']=add(g,b,data['attributes']['JOINTS_0'],'VEC4',5123)
                primitive['attributes']['WEIGHTS_0']=add(g,b,data['attributes']['WEIGHTS_0'],'VEC4')
            if trans:
                skin['inverseBindMatrices']=add(g,b,data['ibm'].transpose(0,2,1).reshape(-1,16),'MAT4')
                for name,delta in trans.items():
                    n=c['clip'].by_name[name];g['nodes'][n]['translation']=(np.array(g['nodes'][n].get('translation',[0,0,0]))+delta).tolist()
                    for ch in g['animations'][0]['channels']:
                        if ch['target']==dict(node=n,path='translation'):
                            s=g['animations'][0]['samplers'][ch['sampler']];s['output']=add(g,b,accessor(g,bytes(b),s['output'])+delta,'VEC3')
            projection=[];morph=variant in ('dqs','corrective','pivot-corrective','centred-wide-dqs','hand-wide-dqs')
            if morph:
                selection=masks(original,'L')['nonthumb_core']
                correct=strain_corrector(original,selection);rest=data['attributes']['POSITION'];base_norm=normals(rest,data['tri'])
                steps=np.linspace(0,1,33);targets=[]
                for u in steps:
                    w=worlds(c,{n:a*u for n,a in target.items()},axis,trans);lbs=posed_vertices(data,w)
                    if variant.endswith('dqs'):goal=dqs(data,w,selection)
                    else:goal,info=correct(lbs);projection.append(info)
                    operators=np.array([w[j] for j in data['joints']])@data['ibm'];j=data['attributes']['JOINTS_0'].astype(int);weights=data['attributes']['WEIGHTS_0']
                    linear=np.sum(operators[j,:3,:3]*weights[...,None,None],axis=1)
                    # glTF applies morph BEFORE skinning. Invert the actual blended linear map.
                    delta=np.linalg.solve(linear,(goal-lbs)[...,None])[...,0];delta[~selection]=0
                    target_norm=normals(rest+delta,data['tri'])-base_norm
                    target_norm[~selection]=0
                    targets.append(dict(POSITION=add(g,b,delta,'VEC3'),NORMAL=add(g,b,target_norm,'VEC3')))
                primitive['targets']=targets;g['meshes'][g['nodes'][node]['mesh']]['weights']=[0.]*len(steps)
                g['meshes'][g['nodes'][node]['mesh']].setdefault('extras',{})['targetNames']=[f'closure-{k}' for k in range(len(steps))]
                weights=np.zeros((len(times),len(steps)))
                for i,t in enumerate(times):
                    u=blend(t)*(len(steps)-1);lo=min(int(u),len(steps)-2);weights[i,lo]=1-(u-lo);weights[i,lo+1]=u-lo
                animation=g['animations'][0];s=len(animation['samplers']);animation['samplers'].append(dict(input=add(g,b,times,'SCALAR'),output=add(g,b,weights.ravel(),'SCALAR'),interpolation='LINEAR'));animation['channels'].append(dict(sampler=s,target=dict(node=node,path='weights')))
            path=out/(ident+'.glb');save(path,g,b)
            row={k:copy.deepcopy(camera[k]) for k in ('focus','contextFocus','contextDistance','handFrame')}
            row.update(id=ident,name=ident,glb=path.name,sha256=sha(path),animation=dict(duration=6.,fps=30,key_count=181,loop=True),
                notes='Experimental deformation comparison. No equipment or approved anatomy. Bilateral blocked.',statuses=dict(technical='pending',visual='pending',human='pending',movement='unapproved'))
            clip=Clip(g,bytes(b));row['expectedSamples']=[dict(time=t,positions={n:np.asarray(clip.world(t)[clip.by_name[n]])[:3,3].tolist() for n in original['names']}) for t in (0.,1.5,3.,4.5,6.)];row['expectedPositions']=row['expectedSamples'][0]['positions'];rows.append(row)
            record['cases'][ident]=dict(bytes=path.stat().st_size,seconds=time.perf_counter()-start,morph_targets=33 if morph else 0,projection=projection,target_degrees=target,axis=axis,mesh_weights_changed=variant in ('weight-axial','centred-wide-dqs','hand-wide-dqs'),binds_changed=bool(trans))
            print(ident,record['cases'][ident]['bytes'],flush=True)
    manifest=dict(schema='hand-capabilities/1',cases=rows,bilateral_allowed=False,cameraDistance=.50,side='L',inputs={str(SOURCE.relative_to(ROOT)):sha(SOURCE)},human_approval='PENDING')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));(out/'build.json').write_text(json.dumps(record,indent=2,allow_nan=False))
    shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',default='deform-01');p.add_argument('--refined',action='store_true');a=p.parse_args();export(a.run,a.refined)
