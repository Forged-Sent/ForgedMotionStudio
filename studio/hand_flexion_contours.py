"""Isolated geometric flexion plane, closure and localized contour comparisons.

No measured anatomical coordinates are inferred from the photo reference.
The old PIP/DIP calibration remains the default; narrower transitions are an
explicit experimental derivative whose acceptance is independently evaluated.
"""
import argparse
import copy
import json
import shutil
import time
import numpy as np
from hand_mcp_web import setup,axis_case,export_pose,run_folder,POSES,JOINT
from hand_deformation_lab import ROOT,SOURCE,worlds,unit,masks,sha
from hand_rig_calibration import calibrate
from hand_reference_contours import hybrid
from hand_reusable_export import pose
from hand_lab_validate import LabClip,self_crossings
from hand_cycle_validate import prepare_deformation,measure_deformation
from hand_cycle import blend


def geometric_plane(case,translations):
    world=worlds(case,{},translations=translations)
    head=lambda n:world[case['clip'].by_name[n]][:3,3]
    origin=head(JOINT);long=unit(head('finger3-2.L')-origin)
    palm_long=unit(origin-head('wrist.L'))
    across=head('finger2-1.L')-head('finger4-1.L')
    palm_across=unit(across-palm_long*np.dot(across,palm_long))
    across=unit(palm_across-long*np.dot(palm_across,long));normal=unit(np.cross(long,across))
    rotation=world[case['clip'].by_name[JOINT]][:3,:3]
    target=across if np.dot(across,rotation[:,0])>=0 else -across
    local=unit(np.linalg.solve(rotation,target))
    return local,dict(origin=origin.tolist(),longitudinal=long.tolist(),across=across.tolist(),normal=normal.tolist(),local_axis=local.tolist(),scope='Neutral calibrated geometry proxy, not an anatomical measurement')


def profiles():
    c,data,t,runtime,_=setup();native=axis_case(c,'native')
    axis,frame=geometric_plane(c,t);plane={**c,'axes':dict(c['axes'])};plane['axes'][JOINT]=axis
    contour,ct,_=calibrate(c,capacity=8,width_scale=(1.8,1.65,1.95),distal_width_scale=(1.8,1.95,1.65))
    if not np.array_equal(data['ibm'],contour['ibm']):raise ValueError('Contour experiment moved pivots')
    return dict(previous=(native,data,t,runtime),plane=(plane,data,t,runtime),contour=(plane,contour,ct,runtime)),frame


def closed_target(extra_mcp=15.):
    if extra_mcp not in (0.,15.):raise ValueError('Unknown reviewed engineering target')
    return {n:a+(extra_mcp if '-1.' in n else 0.) for n,a in POSES['full'].items()}


def comparisons():
    current=closed_target(0);closed=closed_target()
    return {
        'open':(('previous',{}),('plane',{})),
        'axis':(('previous',{JOINT:60}),('plane',{JOINT:60})),
        'closure':(('plane',current),('plane',closed)),
        'contour':(('plane',closed),('contour',closed)),
        'pip':(('previous',{'finger3-2.L':90}),('plane',{'finger3-2.L':90})),
        'pipdip':(('previous',POSES['pipdip']),('plane',POSES['pipdip'])),
        'full':(('previous',current),('plane',closed)),
    }


def build(run):
    states,frame=profiles()
    study=dict(title='Flexion plane and fist contours',description='Geometric plane and fuller MCP closure retain the passing PIP/DIP weights. Narrower contour trial is shown separately and was not adopted. Anatomy remains unapproved.',candidate_label='Candidate for this isolated comparison',baseline_label='Control for this isolated comparison',pose_options=[['open','Neutral'],['axis','Middle MCP plane'],['closure','MCP closure only'],['contour','Contour trial — not adopted'],['pip','Preserved PIP check'],['pipdip','PIP/DIP check'],['full','Combined fist candidate']],default_pose='full',report='../docs/HAND_FLEXION_CONTOURS_REVIEW.md')
    return build_comparison(run,states,comparisons(),study,frame)


def build_comparison(run,states,pairs,study,frame=None):
    """Reuse the same static exporter and viewer contract for bounded studies."""
    out=run_folder(run);out.mkdir(exist_ok=False)
    camera=next(r for r in json.loads(SOURCE.with_name('manifest.json').read_text())['cases'] if r['id']==SOURCE.stem)
    c,data,t,runtime=next(iter(states.values()));rest=data['attributes']['POSITION'];hand=masks(c['data'],'L')['hand'];prep=prepare_deformation(rest,data['tri'],hand)
    ids=np.unique(np.r_[np.flatnonzero(hand),np.linspace(0,len(rest)-1,2048,dtype=int)])
    rows=[];records=[];browser={}
    for mode,pair in pairs.items():
        for variant,(profile,angles) in zip(('original','native'),pair):
            start=time.perf_counter();case,reference,translations,r=states[profile];ident=mode+'-'+variant;path=out/(ident+'.glb')
            info=export_pose(case,reference,translations,r,angles,path);decoded=LabClip(path);p=decoded.posed(3);m=measure_deformation(p,prep)
            row={k:copy.deepcopy(camera[k]) for k in ('focus','contextFocus','contextDistance','handFrame')}
            baseline_profile,baseline_angles=pair[0];bc,bd,bt,br=states[baseline_profile]
            row.update(id=ident,name=profile,profile=profile,angles=angles,glb=path.name,sha256=sha(path),animation=dict(duration=6,loop=False),webFocus=hybrid(bc,bd,bt,baseline_angles,br)[[38395,47559]].mean(axis=0).tolist(),review_status='CONTOUR NOT ADOPTED' if profile=='contour' else 'REVIEW PENDING')
            rows.append(row);records.append(dict(id=ident,sha256=row['sha256'],minimum_edge=m['minimum'],maximum_edge=m['maximum'],technical_pass=m['passed'],seconds=time.perf_counter()-start,**info))
            browser[ident]=dict(indices=ids.tolist(),samples=[dict(time=value,positions=decoded.posed(value)[ids].tolist()) for value in (0,3,6)])
            print(ident,m['minimum'],flush=True)

    manifest=dict(schema='hand-capabilities/1',cases=rows,web_study=True,diagnostic_study=study,bilateral_allowed=False,human_approval='PENDING',frame=frame)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));mh=sha(out/'manifest.json')
    (out/'lab-validation.json').write_text(json.dumps(dict(schema='hand-lab-validation/1',manifest_sha256=mh,cases=records,scope='Static deformation only; collision/trajectory scope is separate'),indent=2))
    (out/'web-browser.json').write_text(json.dumps(dict(manifest_sha256=mh,cases=browser),separators=(',',':')))
    shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')


def add_cycles(run):
    states,_=profiles()
    return append_cycles(run,[('original',states['previous'],closed_target(0)),('native',states['plane'],closed_target())])


def append_cycles(run,cases):
    from hand_flexion_cycle import export_cycle
    out=run_folder(run);dest=out/'cycle-validation.json'
    if dest.exists():raise FileExistsError(dest)
    manifest=json.loads((out/'manifest.json').read_text());validation=json.loads((out/'lab-validation.json').read_text());browser=json.loads((out/'web-browser.json').read_text())
    if any(r['id'].startswith('cycle-') for r in manifest['cases']):raise ValueError('Cycles already added')
    reports=[]
    for variant,state,target in cases:
        case,data,t,runtime=state;path=out/('cycle-'+variant+'.glb');start=time.perf_counter()
        result=export_cycle(case,data,t,runtime,target,path);result.update(id=path.stem,seconds=time.perf_counter()-start);reports.append(result)
        row=copy.deepcopy(next(r for r in manifest['cases'] if r['id']=='full-'+variant));row.update(id=path.stem,glb=path.name,sha256=sha(path),animation={**result['animation'],'loop':True});manifest['cases'].append(row)
        validation['cases'].append(dict(id=row['id'],sha256=row['sha256'],minimum_edge=result['minimum_edge'],maximum_edge=result['maximum_edge'],technical_pass=result['technical_pass'],scope='361 decoded cycle samples, five collision checkpoints'))
        ids=browser['cases']['full-'+variant]['indices'];clip=LabClip(path)
        browser['cases'][row['id']]=dict(indices=ids,samples=[dict(time=value,positions=clip.posed(value)[ids].tolist()) for value in (0,.37,.95,1.5,2.37,3,3.63,4.5,5.05,5.63,6)])
        dest.write_text(json.dumps(dict(status='RUNNING',cases=reports),indent=2));print(row['id'],result['technical_pass'],result['reference_approximation']['maximum_m'],flush=True)
    manifest['diagnostic_study']['pose_options'].append(['cycle','Open / close cycle']);manifest['diagnostic_study']['default_pose']='cycle'
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));mh=sha(out/'manifest.json');validation['manifest_sha256']=browser['manifest_sha256']=mh
    (out/'lab-validation.json').write_text(json.dumps(validation,indent=2));(out/'web-browser.json').write_text(json.dumps(browser,separators=(',',':')))
    dest.write_text(json.dumps(dict(status='PASS' if all(r['technical_pass'] for r in reports) else 'PARTIAL',cases=reports),indent=2))


def validate(run):
    out=run_folder(run);dest=out/'flexion-validation.json'
    if dest.exists():raise FileExistsError(dest)
    states,frame=profiles();c,data,t,runtime=states['previous'];rest=data['attributes']['POSITION'];tri=data['tri'];hand=masks(c['data'],'L')['hand'];prep=prepare_deformation(rest,tri,hand)
    faces=tri[np.all(hand[tri],axis=1)];_,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);records=[]
    for profile in ('previous','plane','contour'):
        case,reference,tr,r=states[profile]
        for mode in ('full','heldout','pip','pipdip'):
            start=time.perf_counter();minimum=1.;maximum=1.;failed=0;collisions=[]
            for value in np.linspace(0,6,361):
                if mode=='heldout':angles=pose('heldout',value)
                else:
                    target=closed_target(0 if profile=='previous' else 15) if mode=='full' else {'finger3-2.L':90} if mode=='pip' else POSES['pipdip']
                    angles={n:a*blend(value) for n,a in target.items()}
                p=hybrid(case,reference,tr,angles,r);m=measure_deformation(p,prep);minimum=min(minimum,m['minimum']);maximum=max(maximum,m['maximum']);failed+=not m['passed']
                if any(abs(value-v)<1e-9 for v in (0,1.5,3,4.5,6)):collisions.append(dict(time=float(value),**self_crossings(p,faces,weld)))
            record=dict(profile=profile,mode=mode,samples=361,minimum_edge=minimum,maximum_edge=maximum,failed_samples=int(failed),collisions=collisions,seconds=time.perf_counter()-start,passed=bool(not failed and all(x['margin']==0 for x in collisions)))
            records.append(record);print(profile,mode,minimum,failed,[x['margin'] for x in collisions],flush=True)
            dest.write_text(json.dumps(dict(status='RUNNING',cases=records),indent=2))
    dest.write_text(json.dumps(dict(status='PASS' if all(x['passed'] for x in records) else 'PARTIAL',cases=records,scope='Exact hybrid trajectories; five collision checkpoints; no anatomical or continuous collision approval'),indent=2))


def audit(run):
    out=run_folder(run);dest=out/'flexion-audit.json'
    if dest.exists():raise FileExistsError(dest)
    states,frame=profiles();original,data,t,runtime,_=setup();states['inferred']=(original,data,t,runtime)
    A=np.array(frame['across']);L=np.array(frame['longitudinal']);N=np.array(frame['normal'])
    rest=data['attributes']['POSITION'];tri=data['tri'];hand=masks(original['data'],'L')['hand'];prep=prepare_deformation(rest,tri,hand)
    faces=tri[np.all(hand[tri],axis=1)];_,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True)
    bind=np.linalg.inv(data['ibm']);k=data['names'].index('finger3-3.L');a=data['attributes'];mass=np.sum(a['WEIGHTS_0']*(a['JOINTS_0']==k),axis=1)
    y=(rest-bind[k,:3,3])@bind[k,:3,1];tips=np.flatnonzero((mass>.99)&(y>=np.quantile(y[mass>.99],.95)))
    w0=worlds(original,{},translations=t);node=original['clip'].by_name;h=lambda w,n:w[node[n]][:3,3];p0=hybrid(original,data,t,{},runtime)[tips].mean(axis=0);trajectories=[]
    for profile in ('inferred','previous','plane'):
        c,d,tr,r=states[profile]
        for angle in (0,15,30,45,60,74):
            q={JOINT:angle};w=worlds(c,q,translations=tr);v=unit(h(w,'finger3-2.L')-h(w,JOINT));p=hybrid(c,d,tr,q,r)
            trajectories.append(dict(profile=profile,degrees=angle,proximal_lateral_mm=float((h(w,'finger3-2.L')-h(w0,'finger3-2.L'))@A*1000),in_plane_degrees=float(np.degrees(np.arctan2(v@N,v@L))),out_of_plane_degrees=float(np.degrees(np.arcsin(np.clip(v@A,-1,1)))),sampled_tip_lateral_mm=float((p[tips].mean(axis=0)-p0)@A*1000),deformation=measure_deformation(p,prep)))
    probes=[]
    for name,profile,mcp,pip,dip in [('current','previous',0,0,0),('mcp15','plane',15,0,0),('pipdip10','previous',0,10,10),('combined-rejected','plane',15,5,5),('narrow-contour','contour',15,0,0)]:
        c,d,tr,r=states[profile];q={n:v+{1:mcp,2:pip,3:dip}[int(n.split('-')[1][0])] for n,v in POSES['full'].items()};p=hybrid(c,d,tr,q,r)
        probes.append(dict(name=name,profile=profile,angles=q,deformation=measure_deformation(p,prep),collisions=self_crossings(p,faces,weld)))
    from head_support_validate import nearest_surface
    palm=masks(original['data'],'L')['palm'];palm_faces=tri[np.all(palm[tri],axis=1)];palm_rows=[]
    for profile,extra in [('previous',0),('plane',15)]:
        c,d,tr,r=states[profile];p=hybrid(c,d,tr,closed_target(extra),r);digits=[]
        for digit in range(2,6):
            k=d['names'].index(f'finger{digit}-3.L');attrs=d['attributes'];mass=np.sum(attrs['WEIGHTS_0']*(attrs['JOINTS_0']==k),axis=1)
            y=(rest-bind[k,:3,3])@bind[k,:3,1];ids=np.flatnonzero((mass>.99)&(y>=np.quantile(y[mass>.99],.95)))
            distance=nearest_surface(p[ids],p[palm_faces]);digits.append(dict(digit=digit,vertex_ids=ids.tolist(),minimum_mm=float(distance.min()*1000),median_mm=float(np.median(distance)*1000)))
        palm_rows.append(dict(profile=profile,digits=digits))
    palm_probe=dict(scope='Sampled terminal5% majority-distal vertices to majority-palm triangles; unsigned separation only, no pad orientation, contact coverage or acceptance.',palm_faces=len(palm_faces),cases=palm_rows)
    report=dict(schema='hand-flexion-audit/1',frame=frame,tip_vertex_ids=tips.tolist(),tip_scope='13 exported samples, not an anatomical fingertip centre',trajectories=trajectories,probes=probes,tip_palm=palm_probe,source_sha256=sha(SOURCE),script_sha256=sha(__file__),decisions=dict(plane='Experimental geometric proxy; human alignment unapproved',mcp15='Selected coupled path only; isolated MCP74 can fail',combined='Rejected for intersections despite passing edge gate',narrow_contour='Not adopted: weak visual benefit and reduced deformation margin'))
    dest.write_text(json.dumps(report,indent=2,allow_nan=False));print(dest,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True);mode=parser.add_mutually_exclusive_group();mode.add_argument('--validate',action='store_true');mode.add_argument('--cycles',action='store_true');mode.add_argument('--audit',action='store_true');args=parser.parse_args();(audit if args.audit else add_cycles if args.cycles else validate if args.validate else build)(args.run)
