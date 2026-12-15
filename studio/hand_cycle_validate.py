"""Independent sampled bare-hand cycle verification; no anatomy approval.

Reads exported animation at every key and midpoint. Static endpoint reviews do
not approve the intervening motion. Reports only beside the bounded manifest.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

from hand_capabilities_validate import (ROOT,Clip,trs,load,accessor,body,preservation,
    posed_vertices,masks,manifest_path,candidate_path,sha)
from head_support_validate import crossings

OPEN=ROOT/'outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb'
CLOSED=ROOT/'outputs/hand-capabilities/combined-bare/close-composite.glb'
OPEN_HASH='9fdd880d83167e3ebc034f62fd85cbad62767331542e71dbd93dab4035771436'
CLOSED_HASH='93e6331cfa5184d283bdf2001b730b902e7939a3faa75b4971e160094fec9ff1'
POSITION=1e-5
KEY_TIMES=np.arange(181,dtype=np.float64)/30
SAMPLE_TIMES=np.arange(361,dtype=np.float64)/60
MOVING=tuple([f'finger{d}-{s}.L' for d in range(2,6) for s in (1,2,3)]+['metacarpal3.L','metacarpal4.L'])


def q_unit(q):
    q=np.asarray(q,float)
    if q.shape!=(4,) or not np.isfinite(q).all() or np.linalg.norm(q)<1e-12:raise ValueError('Invalid quaternion')
    return q/np.linalg.norm(q)


def q_multiply(a,b):
    a=q_unit(a);b=q_unit(b)
    return np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),a[3]*b[3]-np.dot(a[:3],b[:3])]


def q_power(q,power):
    q=q_unit(q)
    if not np.isfinite(power):raise ValueError('Nonfinite quaternion exponent')
    if q[3]<0:q=-q
    size=np.linalg.norm(q[:3])
    if size<1e-15:return np.array([0.,0,0,1.])
    angle=np.arctan2(size,q[3])*power
    return np.r_[q[:3]/size*np.sin(angle),np.cos(angle)]


def q_between(a,b,fraction):
    a=q_unit(a);b=q_unit(b)
    if not np.isfinite(fraction) or not 0<=fraction<=1:raise ValueError('Invalid interpolation fraction')
    return q_multiply(a,q_power(q_multiply(np.r_[-a[:3],a[3]],b),fraction))


def closure_weight(time):
    if not np.isfinite(time) or not 0<=time<=6:raise ValueError('Time outside six-second cycle')
    if time<=.6 or time>=5.4:return 0.
    if 2.6<=time<=3.4:return 1.
    u=(time-.6)/2 if time<2.6 else (time-3.4)/2
    smooth=u*u*u*(10+u*(-15+6*u))
    return float(smooth if time<2.6 else 1-smooth)


def endpoint_curves(open_clip,closed_clip,kind):
    if kind not in ('reviewed-cycle','closure-cycle'):raise ValueError('Unknown cycle')
    curves={}
    for name in MOVING:
        i=open_clip.by_name[name];j=closed_clip.by_name[name]
        start=q_unit(open_clip.local(i,0)[1]);end=q_unit(closed_clip.local(j,0)[1])
        delta=q_multiply(np.r_[-start[:3],start[3]],end)
        scale=1. if kind=='reviewed-cycle' or name.startswith('metacarpal') else {1:4.,2:5.,3:4.5}[int(name.split('-')[1][0])]
        curves[name]=np.array([q_multiply(start,q_power(delta,scale*closure_weight(t))) for t in KEY_TIMES])
    return curves


def expected_world(open_clip,curves,time):
    # glTF stores float32 times: reproduce LINEAR SLERP of sampled keys, not an
    # unsampled analytic easing curve at the validation half-steps.
    times=KEY_TIMES.astype(np.float32).astype(float)
    upper=min(180,max(1,int(np.searchsorted(times,time,side='right'))));lower=upper-1
    fraction=float(np.clip((time-times[lower])/(times[upper]-times[lower]),0,1))
    local={};world={}
    for i,node in enumerate(open_clip.gltf['nodes']):
        translation,rotation,scale=open_clip.local(i,0)
        if node.get('name') in curves:
            keys=curves[node['name']]
            rotation=q_between(keys[lower],keys[upper],fraction)
        local[i]=np.asarray(trs(translation,rotation,scale))
    def visit(i):
        if i not in world:world[i]=visit(open_clip.parent[i])@local[i] if i in open_clip.parent else local[i]
        return world[i]
    for i in local:visit(i)
    return world,local


def load_cycle(path):
    g,b=load(path)
    if any('matrix' in n for n in g['nodes']):raise ValueError('Matrix-node decoding unsupported')
    if any(n.get('name')=='Dumbbell' for n in g['nodes']):raise ValueError('Bare-hand cycle cannot contain equipment')
    return dict(g=g,b=b,clip=Clip(g,b),data=body(g,b))


def assert_tracks(case,base):
    g=case['g'];clip=case['clip'];data=case['data']
    if len(g.get('animations',[]))!=1 or abs(clip.duration-6)>1e-8:raise ValueError('Expected one six-second cycle')
    if case['b'][:len(base['b'])]!=base['b']:raise ValueError('Original binary prefix changed')
    if g['nodes']!=base['g']['nodes']:raise ValueError('Original node definitions changed')
    channels=g['animations'][0]['channels'];base_channels=base['g']['animations'][0]['channels']
    targets=[(c['target']['node'],c['target']['path']) for c in channels]
    if len(set(targets))!=len(targets) or set(targets)!={(c['target']['node'],c['target']['path']) for c in base_channels}:
        raise ValueError('Animation channel coverage changed')
    for c in channels:
        i,path=c['target']['node'],c['target']['path'];sampler=g['animations'][0]['samplers'][c['sampler']]
        name=g['nodes'][i].get('name');values=accessor(g,case['b'],sampler['output']);times=accessor(g,case['b'],sampler['input'])
        if not np.isfinite(values).all() or not np.isfinite(times).all():raise ValueError('Nonfinite animation data')
        if name in MOVING and path=='rotation':
            if sampler.get('interpolation','LINEAR')!='LINEAR':raise ValueError('Only LINEAR quaternion tracks are supported')
            if times.shape!=(181,1):raise ValueError('Expected scalar time accessor with181rows')
            times=times[:,0]
            np.testing.assert_array_equal(times,KEY_TIMES.astype(np.float32),err_msg='Changed cycle sample times')
            if values.shape!=(181,4) or np.max(abs(np.linalg.norm(values,axis=1)-1))>1e-6:raise ValueError('Invalid rotation keys')
        else:
            original=next(x for x in base_channels if x['target']==c['target'])
            old=base['g']['animations'][0]['samplers'][original['sampler']]
            if sampler!=old:raise ValueError('Unselected held channel changed')


def region_masks(data,clip):
    regions=masks(data,'L');result={k:regions[k] for k in ('hand','palm','thumb','thumb_web','wrist_boundary','forearm')}
    weights=data['attributes']['WEIGHTS_0'];indices=data['attributes']['JOINTS_0'].astype(int)
    for name in MOVING:
        descendants={clip.by_name[name]}
        while True:
            more=descendants|{i for i,p in clip.parent.items() if p in descendants}
            if more==descendants:break
            descendants=more
        mass=np.sum(weights*np.array([j in descendants for j in data['joints']])[indices],axis=1)
        mask=(mass>.02)&(mass<.98);tri=data['tri']
        mask[np.unique(tri[np.any(mask[tri],axis=1)])]=True
        result[name+'/expanded_boundary']=mask
    return result


def prepare_deformation(rest,tri,mask):
    nearby=tri[np.any(mask[tri],axis=1)]
    edges=np.unique(np.sort(np.concatenate([nearby[:,[0,1]],nearby[:,[1,2]],nearby[:,[2,0]]]),axis=1),axis=0)
    edges=edges[np.all(mask[edges],axis=1)];length=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
    eligible=length>=.0005;faces=tri[np.all(mask[tri],axis=1)];x=rest[faces]
    areas=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)/2
    return edges[eligible],length[eligible],faces,areas


def measure_deformation(posed,prepared):
    edges,rest_length,faces,area0=prepared
    if not len(edges) or not len(faces):raise ValueError('Empty deformation region')
    ratios=np.linalg.norm(posed[edges[:,1]]-posed[edges[:,0]],axis=1)/rest_length
    x=posed[faces];area=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)/2
    collapsed=int(np.sum((area0>1e-12)&(area<.1*area0)))
    if not np.isfinite(ratios).all() or not np.isfinite(area).all():raise ValueError('Nonfinite deformation')
    return dict(minimum=float(ratios.min()),maximum=float(ratios.max()),ordinary_edges=len(ratios),triangles=len(faces),
        below_half=int(np.sum(ratios<.5)),over2=int(np.sum(ratios>2)),triangles_below_tenth_area=collapsed,
        passed=bool(ratios.min()>=.5 and ratios.max()<=2 and collapsed==0))


def crossing_faces(data):
    w=data['attributes']['WEIGHTS_0'];j=data['attributes']['JOINTS_0'].astype(int);tri=data['tri']
    faces={}
    for d in range(1,6):
        mass=np.sum(w*np.array([n.startswith(f'finger{d}-') and n.endswith('.L') for n in data['names']])[j],axis=1)
        faces['digit'+str(d)]=tri[np.all((mass>.5)[tri],axis=1)]
    faces['palm']=tri[np.all(masks(data,'L')['palm'][tri],axis=1)]
    if any(not len(f) for f in faces.values()):raise ValueError('Empty collision region')
    return faces


def validate_case(path,kind,base,closed):
    case=load_cycle(path);preserved=preservation(case['data'],base['data']);assert_tracks(case,base)
    clip=case['clip'];data=case['data'];curves=endpoint_curves(base['clip'],closed['clip'],kind)
    regions=region_masks(data,clip);prepared={n:prepare_deformation(data['attributes']['POSITION'],data['tri'],m) for n,m in regions.items()}
    faces=crossing_faces(data);labels=list(faces);cache={};series=[]
    extremes={};max_local=max_world=max_mesh=max_thumb=max_bone=max_orthogonal=0.
    zero_world={i:np.array(m) for i,m in base['clip'].world(0).items()};zero_posed=posed_vertices(data,zero_world)
    pairs=[(i,p) for i,p in clip.parent.items() if i in data['joints'] and p in data['joints']]
    base_lengths=np.array([np.linalg.norm(zero_world[i][:3,3]-zero_world[p][:3,3]) for i,p in pairs])
    thumb_joint=np.array([n.startswith('finger1-') and n.endswith('.L') for n in data['names']])
    w=data['attributes']['WEIGHTS_0'];j=data['attributes']['JOINTS_0'].astype(int)
    pure=(np.sum(w*thumb_joint[j],axis=1)>.999999)&(np.sum(w*~thumb_joint[j],axis=1)==0)
    if not pure.any():raise ValueError('No pure thumb vertices')
    for t in SAMPLE_TIMES:
        actual={i:np.asarray(m) for i,m in clip.world(float(t)).items()};expected,local=expected_world(base['clip'],curves,float(t))
        actual_local={i:np.asarray(trs(*clip.local(i,float(t)))) for i in range(len(clip.gltf['nodes']))}
        max_local=max(max_local,max(float(np.max(abs(actual_local[i]-local[i]))) for i in actual_local))
        max_world=max(max_world,max(float(np.max(abs(actual[i]-expected[i]))) for i in data['joints']))
        lengths=np.array([np.linalg.norm(actual[i][:3,3]-actual[p][:3,3]) for i,p in pairs]);max_bone=max(max_bone,float(np.max(abs(lengths-base_lengths))))
        max_orthogonal=max(max_orthogonal,max(float(np.max(abs(actual[i][:3,:3].T@actual[i][:3,:3]-np.eye(3)))) for i in data['joints']))
        signature=hashlib.sha256(np.stack([actual[i] for i in data['joints']]).tobytes()).hexdigest()
        posed=posed_vertices(data,actual);predicted=posed_vertices(data,expected)
        max_mesh=max(max_mesh,float(np.max(abs(posed-predicted))));max_thumb=max(max_thumb,float(np.max(abs(posed[pure]-zero_posed[pure]))))
        if signature not in cache:
            metrics={name:measure_deformation(posed,p) for name,p in prepared.items()};intersections={}
            for k,a in enumerate(labels):
                for b in labels[k+1:]:
                    record=crossings(posed[faces[a]],posed[faces[b]])
                    intersections[a+'/'+b]={key:record[key] for key in ('proper_triangle_crossing_pairs','with_0_1mm_margin')}
            cache[signature]=dict(deformation=metrics,crossings=intersections)
        record=cache[signature]
        bad=[name for name,m in record['deformation'].items() if name!='forearm' and not m['passed']]
        crossing_count=sum(m['with_0_1mm_margin'] for m in record['crossings'].values())
        series.append(dict(time=float(t),sample_id=signature[:16],deformation_failures=bad,crossing_pairs_with_margin=crossing_count))
        for name,m in record['deformation'].items():
            e=extremes.setdefault(name,dict(minimum=m['minimum'],maximum=m['maximum'],minimum_time=float(t),maximum_time=float(t),
                maximum_collapsed_triangles=0,maximum_edges_below_half=0,maximum_edges_over2=0))
            if m['minimum']<e['minimum']:e.update(minimum=m['minimum'],minimum_time=float(t))
            if m['maximum']>e['maximum']:e.update(maximum=m['maximum'],maximum_time=float(t))
            e['maximum_collapsed_triangles']=max(e['maximum_collapsed_triangles'],m['triangles_below_tenth_area'])
            e['maximum_edges_below_half']=max(e['maximum_edges_below_half'],m['below_half']);e['maximum_edges_over2']=max(e['maximum_edges_over2'],m['over2'])
        if int(round(t*60))%60==0:print(kind,'sample',int(round(t*60)),'unique',len(cache),flush=True)
    first=posed_vertices(data,clip.world(0));last=posed_vertices(data,clip.world(6));loop=float(np.max(abs(first-last)))
    checks=dict(preservation=True,original_binary_prefix=True,expected_local_transforms=max_local<POSITION,
        expected_world_transforms=max_world<POSITION,full_mesh_prediction=max_mesh<POSITION,thumb_fixed=max_thumb<POSITION,
        bone_lengths=max_bone<POSITION,orthonormal=max_orthogonal<POSITION,loop_return=loop<POSITION,
        sampled_deformation=all(not r['deformation_failures'] for r in series),sampled_disjoint_crossings=all(r['crossing_pairs_with_margin']==0 for r in series))
    return dict(id=kind,glb_sha256=sha(path),status='PASS' if all(checks.values()) else 'PARTIAL',technical_pass=all(checks.values()),checks=checks,
        preservation=preserved,sample_count=len(series),unique_geometry_samples=len(cache),series=series,
        deformation_extrema=extremes,geometry_samples={k[:16]:v for k,v in cache.items()},maximum_local_matrix_error=max_local,
        maximum_world_matrix_error=max_world,maximum_full_mesh_error_m=max_mesh,maximum_pure_thumb_error_m=max_thumb,
        maximum_bone_length_error_m=max_bone,maximum_orthonormal_error=max_orthogonal,loop_return_error_m=loop,
        visual_approval='UNREVIEWED',anatomy_approved=False)


def validate(manifest):
    manifest=manifest_path(manifest);mh=sha(manifest);m=json.loads(manifest.read_text());rows=m['cases']
    if m.get('side')!='L' or {r['id'] for r in rows}!={'reviewed-cycle','closure-cycle'} or len(rows)!=2:raise ValueError('Expected two explicit left-hand cycles')
    if sha(OPEN)!=OPEN_HASH or sha(CLOSED)!=CLOSED_HASH:raise ValueError('Reviewed endpoints changed')
    base=load_cycle(OPEN);closed=load_cycle(CLOSED);preservation(closed['data'],base['data'])
    snapshot={manifest:mh,OPEN:OPEN_HASH,CLOSED:CLOSED_HASH,Path(__file__):sha(__file__)};records=[]
    for helper in ('studio/hand_capabilities_validate.py','studio/head_support_validate.py','studio/heatsy_gltf.py','pipeline/qa_glb.py'):
        snapshot[ROOT/helper]=sha(ROOT/helper)
    for row in rows:
        path=candidate_path(manifest.parent,row['glb'])
        if sha(path)!=row['sha256']:raise ValueError('Manifest candidate hash mismatch')
        snapshot[path]=row['sha256'];records.append(validate_case(path,row['id'],base,closed))
    if any(sha(p)!=h for p,h in snapshot.items()):raise ValueError('Inputs changed during validation')
    return dict(schema='hand-capabilities-validation/1',status='PASS' if all(r['technical_pass'] for r in records) else 'PARTIAL',
        diagnostics_complete=True,manifest_sha256=mh,validator_sha256=sha(__file__),cases=records,
        inputs={str(p.relative_to(ROOT)):h for p,h in snapshot.items()},tool_versions=dict(python=sys.version.split()[0],numpy=np.__version__),
        thresholds=dict(position_m=POSITION,minimum_edge_ratio=.5,maximum_edge_ratio=2.,minimum_triangle_area_ratio=.1),
        human_approved=False,anatomy_approved=False,bilaterally_approved=False,
        limitations=['361 discrete time samples do not prove continuous collision safety.',
            'Disjoint majority-weight digit/palm proper crossings exclude mixed faces, same-digit folds, coplanar overlap and containment.',
            'Crossing acceptance retains the existing 0.1mm interior margin; raw proper crossings are also reported.',
            'Forearm deformation is recorded but retains its inherited non-gating status.',
            'Only nondegenerate rest areas above1e-12m2 and ordinary edges at least0.5mm receive the existing deformation screens.',
            'Fixed thumb means joint transforms and pure-thumb vertices; mixed-weight thumb skin can move with palm joints.',
            'Closure target angles are engineering hypotheses, not physiological measurements or natural-fist approval.'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('manifest',type=Path);args=parser.parse_args(argv)
    path=manifest_path(args.manifest);output=path.parent/'validation.json'
    if output.exists():raise FileExistsError('Refusing to overwrite cycle evidence')
    output.write_text(json.dumps(dict(status='BUILDING',diagnostics_complete=False)))
    try:result=validate(path)
    except Exception as error:
        output.write_text(json.dumps(dict(status='FAIL',diagnostics_complete=False,error=str(error)),indent=2));raise
    output.write_text(json.dumps(result,indent=2,allow_nan=False))
    print([(c['id'],c['status'],c['checks']) for c in result['cases']])
    return 0 if result['status']=='PASS' else 2


if __name__=='__main__':sys.exit(main())
