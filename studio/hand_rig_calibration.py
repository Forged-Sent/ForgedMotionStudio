"""Bounded derivative calibration; geometry and source assets remain unchanged.

Cross-section centres are engineering estimates, not anatomical measurements.
Digit-chain transitions preserve unrelated influences; no joint-angle fitting.
"""
import copy
import argparse
import json
import numpy as np
from hand_deformation_lab import ROOT,fixture,worlds,dqs,posed_vertices,masks,prepare_deformation,measure_deformation
from hand_lab_validate import self_crossings


def calibrate(case,centre=True,redistribute=True,width_scale=1.8,mixed=True,capacity=4,distal_width_scale=None):
    scales=np.broadcast_to(np.asarray(width_scale,dtype=float),(3,))
    distal=scales if distal_width_scale is None else np.broadcast_to(np.asarray(distal_width_scale,dtype=float),(3,))
    if not np.isfinite([scales,distal]).all() or np.any(scales<=0) or np.any(distal<=0):raise ValueError('Invalid transition widths')
    data=copy.deepcopy(case['data']);a=data['attributes'];source_bind=np.linalg.inv(data['ibm']);bind=source_bind.copy()
    if capacity not in (4,8):raise ValueError('Unsupported reference influence capacity')
    if capacity==8:
        for field in ('JOINTS_0','WEIGHTS_0'):a[field]=np.pad(a[field],((0,0),(0,4)))
    names=data['names'];translations={};details=[]
    for digit in range(2,6):
        chain=[f'metacarpal{digit-1}.L']+[f'finger{digit}-{s}.L' for s in (1,2,3)]
        ids=[names.index(n) for n in chain];j=a['JOINTS_0'];w=a['WEIGHTS_0']
        mass=np.sum(w*np.isin(j,ids),axis=1);eligible=mass>.99999
        widths=[];distal_widths=[]
        for segment in (1,2,3):
            idx=ids[segment];p=source_bind[idx,:3,3];rotation=source_bind[idx,:3,:3]
            local=(a['POSITION']-p)@rotation
            section=local[(mass>.5)&(abs(local[:,1])<.002)]
            if len(section)<8:raise ValueError('Insufficient cross-section: '+chain[segment])
            offset=(section.min(axis=0)+section.max(axis=0))/2;offset[1]=0
            # Preserve the scalar route's original NumPy dtype promotion.
            proximal_scale=width_scale if np.isscalar(width_scale) else scales[segment-1]
            distal_scale=proximal_scale if distal_width_scale is None else (distal_width_scale if np.isscalar(distal_width_scale) else distal[segment-1])
            width=float(np.ptp(section[:,2])*proximal_scale);widths.append(width)
            distal_widths.append(float(np.ptp(section[:,2])*distal_scale))
            if centre:bind[idx,:3,3]+=rotation@offset
            details.append(dict(joint=chain[segment],section_vertices=len(section),offset_local_m=offset.tolist() if centre else [0,0,0],width_m=width))
            if distal_width_scale is not None:details[-1]['distal_width_m']=distal_widths[-1]
        if redistribute:
            # Cumulative distal fractions yield a partition of unity, including
            # mixed PIP/DIP vertices, rather than sequential pairwise overwrites.
            fractions=[]
            for segment in (1,2,3):
                idx=ids[segment];y=(a['POSITION']-bind[idx,:3,3])@bind[idx,:3,1]
                # Independent proximal/distal half-supports, identical to the
                # original linear profile when both scales are equal.
                width=widths[segment-1] if distal_width_scale is None else np.where(y<0,widths[segment-1],distal_widths[segment-1])
                fractions.append(np.clip(.5+y/width,0,1))
            f1=fractions[0];f2=np.minimum(f1,fractions[1]);f3=np.minimum(f2,fractions[2])
            new=np.column_stack((1-f1,f1-f2,f2-f3,f3))
            changed=0;skipped=[]
            for vertex in np.flatnonzero(mass>0 if mixed else eligible):
                outside={}
                for joint,weight in zip(j[vertex],w[vertex]):
                    if joint not in ids and weight>0:outside[int(joint)]=outside.get(int(joint),0.)+float(weight)
                values={**outside,**{idx:float(mass[vertex]*value) for idx,value in zip(ids,new[vertex]) if value>0}}
                if len(values)>capacity:skipped.append(int(vertex));continue
                entries=sorted(values.items());j[vertex]=[k for k,v in entries]+[0]*(capacity-len(entries));w[vertex]=[v for k,v in entries]+[0.]*(capacity-len(entries));changed+=1
            details[-1].update(redistributed_vertices=changed,skipped_excess_influences=skipped)
    if centre:
        data['ibm']=np.linalg.inv(bind)
        # Every local translation is computed from simultaneous final rest
        # positions; parent and child offsets are not double-counted.
        deltas={name:bind[k,:3,3]-source_bind[k,:3,3] for k,name in enumerate(names)}
        for name in names:
            node=case['clip'].by_name[name];parent=case['clip'].parent.get(node)
            if parent is None:continue
            pn=case['g']['nodes'][parent].get('name');delta=deltas[name]-deltas.get(pn,np.zeros(3))
            if np.linalg.norm(delta)>1e-12:
                if pn not in names:raise ValueError('Unmapped changed joint parent')
                translations[name]=np.linalg.solve(source_bind[names.index(pn),:3,:3],delta)
    return data,translations,details


def probe(run):
    if not run.startswith('calibration-') or not run.replace('-','').isalnum():raise ValueError('Invalid run')
    out=ROOT/'outputs/hand-reusable'/run;out.mkdir(exist_ok=False)
    c=fixture();rest=c['data']['attributes']['POSITION'];hand=masks(c['data'],'L')['hand'];prep=prepare_deformation(rest,c['data']['tri'],hand)
    _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);faces=c['data']['tri'][np.all(hand[c['data']['tri']],axis=1)]
    report={}
    for name,centre,weights in [('source',False,False),('centres',True,False),('chain-weights',False,True),('combined',True,True)]:
        data,t,details=calibrate(c,centre,weights);rows=[]
        neutral=float(np.max(abs(posed_vertices(data,worlds(c,{},translations=t,rest=True))-posed_vertices(c['data'],worlds(c,{},rest=True)))))
        for digit in range(2,6):
            for segment,maximum in ((1,65),(2,90),(3,60)):
                joint=f'finger{digit}-{segment}.L';samples=[]
                for angle in (0,15,30,45,maximum):
                    p=dqs(data,worlds(c,{joint:angle},translations=t));samples.append(dict(angle=angle,**measure_deformation(p,prep)))
                rows.append(dict(joint=joint,samples=samples))
        target={f'finger{i}-{s}.L':a for i in range(2,6) for s,a in ((1,60),(2,75),(3,45))}
        p=dqs(data,worlds(c,target,translations=t));full=dict(**measure_deformation(p,prep),crossings=self_crossings(p,faces,weld))
        report[name]=dict(joints=rows,rest_error_m=neutral,calibration=details,full=full)
        np.savez_compressed(out/(name+'.npz'),position=p,weights=data['attributes']['WEIGHTS_0'],joints=data['attributes']['JOINTS_0'],ibm=data['ibm'])
        (out/'report.json').write_text(json.dumps(report,indent=2));print(name,'full',full['minimum'],full['maximum'],full['crossings']['margin'],'rest',neutral,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',default='calibration-03');probe(p.parse_args().run)
