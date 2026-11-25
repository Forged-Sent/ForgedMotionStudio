"""Validate the actual hybrid reference sidecars, not a regenerated candidate."""
import argparse,copy,json,time
import numpy as np
from hand_reference_contours import ROOT,surface,reference,hybrid
from hand_deformation_lab import fixture,masks,prepare_deformation,measure_deformation,sha,worlds,dqs
from hand_cycle_validate import load_cycle
from hand_lab_validate import self_crossings
from hand_reusable_export import pose


def load(folder,row):
    for key in ('glb','reference'):
        if sha(folder/row[key])!=row['sha256' if key=='glb' else 'reference_sha256']:raise ValueError('Changed artifact')
    c=load_cycle(folder/row['glb']);runtime=c['data'];data=copy.deepcopy(runtime)
    for key in ('JOINTS_0','WEIGHTS_0'):data['attributes'][key]=np.pad(data['attributes'][key],((0,0),(0,4)))
    ref=json.loads((folder/row['reference']).read_text());ids=np.array(ref['indices']);selection=np.zeros(len(runtime['attributes']['POSITION']),bool);selection[ids]=True
    if ref['names']!=[n.replace('.','') for n in data['names']]:raise ValueError('Reference rig mismatch')
    data['attributes']['JOINTS_0'][ids]=ref['joints'];data['attributes']['WEIGHTS_0'][ids]=ref['weights']
    return c,data,runtime,selection


def validate(run):
    folder=ROOT/'outputs/hand-capabilities'/run;out=folder/'reference-validation.json'
    if out.exists():raise FileExistsError(out)
    manifest=json.loads((folder/'manifest.json').read_text());mh=sha(folder/'manifest.json')
    report=dict(schema='hand-reference-validation/1',manifest_sha256=mh,cases=[],human_approval='PENDING',bilateral_allowed=False)
    browser=dict(manifest_sha256=mh,cases={});start=time.perf_counter()
    for row in manifest['cases']:
        c,data,runtime,selection=load(folder,row);rest=runtime['attributes']['POSITION'];hand=masks(runtime,'L')['hand'];prep=prepare_deformation(rest,runtime['tri'],hand)
        _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);faces=runtime['tri'][np.all(hand[runtime['tri']],axis=1)]
        minimum=1.;maximum=1.;fails=0;collapsed=0;small_min=1.;crossings=[]
        # Keep the existing gate; separately disclose sub-0.5mm edge distortion.
        edges=np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1),axis=0);length=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1);small=(length>1e-6)&(length<.0005)
        for t in np.linspace(0,6,361):
            p=surface(data,c['clip'].world(float(t)),runtime,selection);m=measure_deformation(p,prep)
            minimum=min(minimum,m['minimum']);maximum=max(maximum,m['maximum']);fails+=not m['passed'];collapsed=max(collapsed,m['triangles_below_tenth_area'])
            if small.any():small_min=min(small_min,float((np.linalg.norm(p[edges[small,1]]-p[edges[small,0]],axis=1)/length[small]).min()))
            if any(abs(t-v)<1e-9 for v in (0,1.5,3,4.5,6)):crossings.append(dict(time=float(t),**self_crossings(p,faces,weld)))
        ids=np.unique(np.r_[np.flatnonzero(hand),np.linspace(0,len(rest)-1,2048,dtype=int)])
        samples=[]
        for t in (0,.37,.95,1.5,2.37,3,3.63,4.5,5.05,5.63,6):
            p=surface(data,c['clip'].world(t),runtime,selection);samples.append(dict(time=t,positions=p[ids].tolist()))
        browser['cases'][row['id']]=dict(indices=ids.tolist(),samples=samples)
        loop=float(np.max(abs(surface(data,c['clip'].world(0),runtime,selection)-surface(data,c['clip'].world(6),runtime,selection))))
        record=dict(id=row['id'],reference_sha256=row['reference_sha256'],glb_sha256=row['sha256'],samples=361,minimum_edge=minimum,maximum_edge=maximum,failed_samples=int(fails),collapsed_triangles=collapsed,sub_half_mm_edge_minimum=small_min,collisions=crossings,loop_error_m=loop,technical_pass=bool(not fails and all(x['margin']==0 for x in crossings) and loop<1e-5))
        report['cases'].append(record);print(row['id'],minimum,maximum,fails,[x['margin'] for x in crossings],flush=True)
    report['seconds']=time.perf_counter()-start;report['status']='PASS' if all(r['technical_pass'] for r in report['cases']) else 'PARTIAL'
    report['scope']='Exact hybrid at361 frames, five collision checkpoints; no continuous collision, anatomy, physiological limit or natural contour approval.'
    if sha(folder/'manifest.json')!=mh:raise ValueError('Changed manifest')
    out.write_text(json.dumps(report,indent=2));(folder/'reference-browser.json').write_text(json.dumps(browser,separators=(',',':')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);validate(p.parse_args().run)
