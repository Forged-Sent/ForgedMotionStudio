"""Bounded middle-MCP axis comparison; exact static surface exports, no refit.

The native-X hypothesis changes one local axis, not weights, pivots or anatomy.
Static morph bakes make each diagnostic pose portable; they are not a reusable
corrective library or a validated interpolation between poses.
"""
import argparse
import copy
import json
import shutil
import time
import numpy as np
from hand_deformation_lab import ROOT, SOURCE, fixture, worlds, masks, sha, normalized, multiply, quat
from hand_reference_contours import reference, hybrid
from hand_reusable import correction
from hand_reusable_export import pose, sparse
from hand_cycle import append_tracks
from hand_lab_export import add
from hand_lab_validate import LabClip, self_crossings
from hand_cycle_validate import prepare_deformation, measure_deformation
from heatsy_gltf import accessor, save

JOINT='finger3-1.L'
POSES={'open':{}, 'index':{'finger2-1.L':60}, 'middle':{JOINT:60},
       'both':{'finger2-1.L':60,JOINT:60},
       'pipdip':{'finger3-2.L':84,'finger3-3.L':49}, 'full':pose('full',3)}


def run_folder(run):
    if not run.startswith('deform-') or not run.replace('-','').isalnum():raise ValueError('Invalid run')
    return ROOT/'outputs/hand-capabilities'/run


def axis_case(case, variant):
    if variant not in ('original','native'):raise ValueError('Unknown MCP strategy')
    result={**case,'axes':dict(case['axes'])}
    if variant=='native':result['axes'][JOINT]=np.array([1.,0.,0.])
    return result


def setup():
    case=fixture();data,translations,details=reference(case)
    runtime=copy.deepcopy(case['data']);runtime['ibm']=data['ibm'].copy()
    return case,data,translations,runtime,details


def skeleton_case(case,data,translations,poses,times,clip_name):
    """Shared calibrated skeleton assembly for static or sampled diagnostics."""
    if len(poses)!=len(times):raise ValueError('Pose/time count mismatch')
    tracks={}
    for name in case['axes']:
        base=case['clip'].local(case['clip'].by_name[name],0)[1]
        tracks[name]=np.array([normalized(multiply(base,quat(case['axes'][name],angles.get(name,0)))) for angles in poses])
    g,blob=append_tracks(case['g'],case['b'],tracks,times,clip_name);b=bytearray(blob)
    node=next(i for i,n in enumerate(g['nodes']) if 'skin' in n)
    mesh=g['meshes'][g['nodes'][node]['mesh']];primitive=mesh['primitives'][0]
    g['skins'][g['nodes'][node]['skin']]['inverseBindMatrices']=add(g,b,data['ibm'].transpose(0,2,1).reshape(-1,16),'MAT4')
    for name,delta in translations.items():
        n=case['clip'].by_name[name];g['nodes'][n]['translation']=(np.asarray(g['nodes'][n].get('translation',[0,0,0]))+delta).tolist()
        for ch in g['animations'][0]['channels']:
            if ch['target']==dict(node=n,path='translation'):
                sampler=g['animations'][0]['samplers'][ch['sampler']]
                sampler['output']=add(g,b,accessor(g,bytes(b),sampler['output'])+delta,'VEC3')
    return g,b,node,mesh,primitive


def export_pose(case,data,translations,runtime,angles,path):
    times=np.array([0.,6.]);g,b,node,mesh,primitive=skeleton_case(case,data,translations,[angles,angles],times,path.stem)
    selection=masks(case['data'],'L')['nonthumb_core']
    p,n,minimum=correction(case,runtime,translations,angles,selection,reference=data)
    primitive['targets']=[dict(POSITION=sparse(g,b,p),NORMAL=sparse(g,b,n))]
    mesh['weights']=[1.];mesh.setdefault('extras',{})['targetNames']=['exact-static-diagnostic']
    mesh['extras']['scope']='Static diagnostic pose only; no interpolation or reusable corrective claim'
    animation=g['animations'][0];i=len(animation['samplers'])
    animation['samplers'].append(dict(input=add(g,b,times,'SCALAR'),output=add(g,b,np.ones(2),'SCALAR'),interpolation='LINEAR'))
    animation['channels'].append(dict(sampler=i,target=dict(node=node,path='weights')))
    save(path,g,b)
    decoded=LabClip(path);expected=hybrid(case,data,translations,angles,runtime)
    error=float(np.linalg.norm(decoded.posed(3)-expected,axis=1).max())
    if error>1e-5:raise ValueError('Static export parity failed')
    return dict(bytes=path.stat().st_size,exact_export_error_m=error,minimum_skin_singular_value=minimum)


def build(run):
    out=run_folder(run);out.mkdir(exist_ok=False)
    c,data,t,runtime,details=setup();rest=data['attributes']['POSITION'];hand=masks(c['data'],'L')['hand']
    prep=prepare_deformation(rest,data['tri'],hand)
    camera=next(r for r in json.loads(SOURCE.with_name('manifest.json').read_text())['cases'] if r['id']==SOURCE.stem)
    rows=[];records=[];browser={};ids=np.unique(np.r_[np.flatnonzero(hand),np.linspace(0,len(rest)-1,2048,dtype=int)])
    for mode,angles in POSES.items():
        for variant in ('original','native'):
            start=time.perf_counter();case=axis_case(c,variant);ident=mode+'-'+variant;path=out/(ident+'.glb')
            export=export_pose(case,data,t,runtime,angles,path)
            decoded=LabClip(path);p=decoded.posed(3);m=measure_deformation(p,prep)
            row={k:copy.deepcopy(camera[k]) for k in ('focus','contextFocus','contextDistance','handFrame')}
            row.update(id=ident,name=ident,glb=path.name,sha256=sha(path),animation=dict(duration=6,loop=False),
                       webFocus=hybrid(axis_case(c,'original'),data,t,angles,runtime)[[38395,47559]].mean(axis=0).tolist(),
                       notes='Static exact surface bake. Experimental axis hypothesis; anatomy unapproved.')
            rows.append(row);record=dict(id=ident,sha256=row['sha256'],minimum_edge=m['minimum'],maximum_edge=m['maximum'],technical_pass=m['passed'],seconds=time.perf_counter()-start,**export)
            records.append(record);browser[ident]=dict(indices=ids.tolist(),samples=[dict(time=v,positions=decoded.posed(v)[ids].tolist()) for v in (0,3,6)])
            print(ident,m['minimum'],export['exact_export_error_m'],flush=True)
    manifest=dict(schema='hand-capabilities/1',cases=rows,web_study=True,bilateral_allowed=False,human_approval='PENDING')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));mh=sha(out/'manifest.json')
    (out/'lab-validation.json').write_text(json.dumps(dict(schema='hand-lab-validation/1',manifest_sha256=mh,cases=records,status='PARTIAL',scope='Static export geometry only; expected original middle-MCP failure'),indent=2))
    (out/'web-browser.json').write_text(json.dumps(dict(manifest_sha256=mh,cases=browser),separators=(',',':')))
    (out/'calibration.json').write_text(json.dumps(details,indent=2))
    shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')


def regression(run):
    out=run_folder(run);dest=out/'web-regression.json'
    if dest.exists():raise FileExistsError(dest)
    c,data,t,runtime,_=setup();rest=data['attributes']['POSITION'];hand=masks(c['data'],'L')['hand']
    prep=prepare_deformation(rest,data['tri'],hand);faces=data['tri'][np.all(hand[data['tri']],axis=1)]
    _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True)
    records=[]
    for variant in ('original','native'):
        case=axis_case(c,variant)
        for mode in ('full','heldout'):
            start=time.perf_counter();minimum=1.;maximum=1.;fails=0;crossings=[]
            for value in np.linspace(0,6,361):
                p=hybrid(case,data,t,pose(mode,value),runtime);m=measure_deformation(p,prep)
                minimum=min(minimum,m['minimum']);maximum=max(maximum,m['maximum']);fails+=not m['passed']
                if any(abs(value-v)<1e-9 for v in (0,1.5,3,4.5,6)):crossings.append(dict(time=float(value),**self_crossings(p,faces,weld)))
            records.append(dict(variant=variant,mode=mode,samples=361,minimum_edge=minimum,maximum_edge=maximum,failed_samples=int(fails),collisions=crossings,seconds=time.perf_counter()-start,passed=bool(not fails and all(x['margin']==0 for x in crossings))))
            print(records[-1],flush=True)
            dest.write_text(json.dumps(dict(status='RUNNING',cases=records),indent=2))
    dest.write_text(json.dumps(dict(status='PASS' if all(r['passed'] for r in records) else 'PARTIAL',cases=records,scope='Exact hybrid, not static bake interpolation; five collision checkpoints exclude coplanar overlap'),indent=2))


def diagnose(run):
    from hand_mcp_web_metrics import prepare_web,measure_web,bisect_onset
    out=run_folder(run);dest=out/'web-diagnostics.json'
    if dest.exists():raise FileExistsError(dest)
    c,data,t,runtime,details=setup();rest=data['attributes']['POSITION'];tri=data['tri']
    prep=prepare_web(rest,tri,data);rows=[];sweeps={}
    for variant in ('original','native'):
        case=axis_case(c,variant)
        for mode,angles in POSES.items():
            world=worlds(case,angles,translations=t);p=hybrid(case,data,t,angles,runtime)
            rows.append(dict(variant=variant,pose=mode,**measure_web(rest,p,tri,data,world,prep)))
        samples=[]
        for angle in np.arange(0,60.01,.5):
            p=hybrid(case,data,t,{JOINT:angle},runtime)
            ratio=float(np.linalg.norm(p[38395]-p[47559])/np.linalg.norm(rest[38395]-rest[47559]))
            samples.append(dict(degrees=float(angle),witness_ratio=ratio))
        sweep=dict(samples=samples,monotone_nonincreasing=bool(np.all(np.diff([s['witness_ratio'] for s in samples])<=1e-8)))
        failing=next((i for i,s in enumerate(samples) if s['witness_ratio']<.5),None)
        if failing:
            def evaluate(angle):
                p=hybrid(case,data,t,{JOINT:angle},runtime)
                return np.linalg.norm(p[38395]-p[47559])/np.linalg.norm(rest[38395]-rest[47559])
            sweep['onset']=bisect_onset(evaluate,samples[failing-1]['degrees'],samples[failing]['degrees'])
        sweeps[variant]=sweep
    bind=np.linalg.inv(data['ibm']);sourcebind=np.linalg.inv(c['data']['ibm'])
    restworld=worlds(c,{},translations=t,rest=True)
    transforms=[]
    for name in ('finger2-1.L',JOINT):
        k=data['names'].index(name)
        transforms.append(dict(joint=name,inferred_axis=c['axes'][name].tolist(),angle_from_native_x_deg=float(np.rad2deg(np.arccos(c['axes'][name][0]))),calibrated_pivot_m=bind[k,:3,3].tolist(),source_pivot_m=sourcebind[k,:3,3].tolist(),pivot_shift_mm=((bind-sourcebind)[k,:3,3]*1000).tolist()))
    max_bind=float(max(np.max(abs(restworld[node]@data['ibm'][k]-np.eye(4))) for k,node in enumerate(data['joints'])))
    report=dict(schema='hand-mcp-web-investigation/1',source_sha256=sha(SOURCE),manifest_sha256=sha(out/'manifest.json'),cases=rows,sweeps=sweeps,transforms=transforms,rest_world_times_inverse_bind_max_component=max_bind,calibration=details,
        strategy_count=1,scope='One changed axis; engineering threshold onset is not first visible defect. No anatomical pivot certification. Static bakes are an export representation, not a second repair strategy.')
    dest.write_text(json.dumps(report,indent=2,allow_nan=False));print(dest,flush=True)


def root_surfaces(run):
    from hand_mcp_web_metrics import prepare_web
    from head_support_validate import nearest_surface
    dest=run_folder(run)/'web-root-surfaces.json'
    if dest.exists():raise FileExistsError(dest)
    c,data,t,runtime,_=setup();rest=data['attributes']['POSITION'];tri=data['tri']
    roots=prepare_web(rest,tri,data)['root_samples']
    faces={k:tri[np.all(np.isin(tri,roots[k]),axis=1)] for k in ('index','middle')}
    edges,length,*_=prepare_deformation(rest,tri,masks(c['data'],'L')['hand']);rows=[]
    for variant in ('original','native'):
        for name,angles in POSES.items():
            p=hybrid(axis_case(c,variant),data,t,angles,runtime)
            ratios=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)/length;i=int(ratios.argmin())
            distances={k:float(nearest_surface(p[roots[k]],p[faces[other]]).min()) for k,other in [('index','middle'),('middle','index')]}
            rows.append(dict(variant=variant,pose=name,worst_edge=edges[i].tolist(),minimum_ratio=float(ratios[i]),sampled_vertex_to_opposite_triangles_m=distances))
    dest.write_text(json.dumps(dict(scope='Fixed majority-influence MCP patches. Vertex-to-triangle sampled minimum, not complete continuous surface clearance, self collision or contact acceptance.',face_counts={k:len(v) for k,v in faces.items()},cases=rows),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True);mode=parser.add_mutually_exclusive_group();mode.add_argument('--regression',action='store_true');mode.add_argument('--diagnose',action='store_true');mode.add_argument('--roots',action='store_true');args=parser.parse_args()
    (root_surfaces if args.roots else diagnose if args.diagnose else regression if args.regression else build)(args.run)
