"""Follow-up after isolated interventions: bounded centred-pivot/wide-transition DQS."""
import copy
import json
import numpy as np
from hand_deformation_lab import (ROOT,fixture,pivot_variant,unit,worlds,JOINT,dqs,posed_vertices,
    masks,prepare_deformation,measure_deformation)
from hand_lab_validate import self_crossings


def wide_weights(data,width=.032,joint=JOINT):
    result=copy.deepcopy(data);a=result['attributes'];j=a['JOINTS_0'];w=a['WEIGHTS_0'];digit=joint.split('-')[0];segment=int(joint.split('-')[1][0])
    parent=data['names'].index(f'{digit}-{segment-1}.L');child=data['names'].index(joint)
    bind=np.linalg.inv(data['ibm']);position=a['POSITION'];y=(position-bind[child,:3,3])@unit(bind[child,:3,1])
    mass=np.sum(w*np.isin(j,[parent,child]),axis=1);region=(mass>.99999)&(abs(y)<.04)
    fraction=np.clip(.5+y/width,0,1);a['JOINTS_0'][region]=[parent,child,0,0];a['WEIGHTS_0'][region]=np.c_[1-fraction[region],fraction[region],np.zeros((region.sum(),2))]
    return result,region


def centred_joint(case,data,joint):
    result=copy.deepcopy(data);bind=np.linalg.inv(data['ibm']);idx=data['names'].index(joint);p=bind[idx,:3,3]
    digit=joint.split('-')[0];segment=int(joint.split('-')[1][0]);parentname=f'{digit}-{segment-1}.L'
    parent=data['names'].index(parentname);a=data['attributes'];mass=np.sum(a['WEIGHTS_0']*np.isin(a['JOINTS_0'],[parent,idx]),axis=1)
    local=(a['POSITION']-p)@bind[idx,:3,:3];section=local[(mass>.9999)&(abs(local[:,1])<.002)]
    if len(section)<8:raise ValueError('Insufficient cross-section')
    offset=(section.min(axis=0)+section.max(axis=0))/2;offset[1]=0;delta=bind[idx,:3,:3]@offset;new=bind[idx].copy();new[:3,3]+=delta;result['ibm'][idx]=np.linalg.inv(new)
    translations={joint:np.linalg.solve(bind[parent,:3,:3],delta)}
    node=case['clip'].by_name[joint]
    for child in case['g']['nodes'][node].get('children',[]):translations[case['g']['nodes'][child]['name']]=-np.linalg.solve(bind[idx,:3,:3],delta)
    # Scale the32mm middle transition by this cross-section's flexion-plane thickness.
    return result,translations,dict(offset_m=offset.tolist(),thickness_m=float(np.ptp(section[:,2])))


def centred_fingers(case,segments=(2,)):
    data=case['data'];translations={};details=[]
    _,_,middle=centred_joint(case,data,JOINT)
    for digit in range(2,6):
        for segment in segments:
            joint=f'finger{digit}-{segment}.L';data,t,detail=centred_joint(case,data,joint)
            for name,v in t.items():translations[name]=translations.get(name,np.zeros(3))+v
            width=.032*detail['thickness_m']/middle['thickness_m'];data,region=wide_weights(data,width,joint)
            details.append(dict(joint=joint,width_m=width,changed_vertices=int(region.sum()),**detail))
    return data,translations,details


def chain_weights(data,joint,width):
    """Redistribute proximal/distal mass including3-way PIP/DIP blends.

    Preserve distal2:3 proportion and all other-bone contributions. At most the
    existing four slots are retained; reject instead of truncating influences.
    """
    result=copy.deepcopy(data);a=result['attributes'];digit=joint.split('-')[0]
    ids=[data['names'].index(f'{digit}-{s}.L') for s in (1,2,3)];bind=np.linalg.inv(data['ibm']);j=a['JOINTS_0'];w=a['WEIGHTS_0']
    mass=np.array([np.sum(w*(j==i),axis=1) for i in ids]).T;total=mass.sum(axis=1)
    y=(a['POSITION']-bind[ids[1],:3,3])@unit(bind[ids[1],:3,1]);region=(total>.99999)&(abs(y)<.04)
    fraction=np.clip(.5+y/width,0,1);distal=mass[:,1:].sum(axis=1);ratio=np.divide(mass[:,2],distal,out=np.zeros(len(w)),where=distal>1e-10)
    desired=np.c_[total*(1-fraction),total*fraction*(1-ratio),total*fraction*ratio]
    for v in np.flatnonzero(region):
        weights={int(i):float(x) for i,x in zip(j[v],w[v]) if x>0 and i not in ids}
        weights.update({i:float(x) for i,x in zip(ids,desired[v]) if x>1e-9})
        if len(weights)>4:raise ValueError('Chain correction would exceed four influences')
        row=sorted(weights.items(),key=lambda kv:-kv[1]);j[v]=[i for i,x in row]+[0]*(4-len(row));w[v]=[x for i,x in row]+[0.]*(4-len(row))
        w[v]/=w[v].sum()
    return result,region


def hand_candidate(case,chain=True):
    data=case['data'];translations={};details=[];_,_,middle=centred_joint(case,data,JOINT)
    for digit in range(2,6):
        joint=f'finger{digit}-2.L';data,t,detail=centred_joint(case,data,joint)
        for name,v in t.items():translations[name]=translations.get(name,np.zeros(3))+v
        width=.032*detail['thickness_m']/middle['thickness_m']
        data,region=chain_weights(data,joint,width) if chain else wide_weights(data,width,joint)
        details.append(dict(joint=joint,width_m=width,changed_vertices=int(region.sum()),**detail))
    return data,translations,details


def probe():
    out=ROOT/'outputs/hand-deformation/refined-pip';out.mkdir(exist_ok=False)
    c=fixture();base=c['data'];pivot,trans,detail=pivot_variant(c);rest=base['attributes']['POSITION'];hand=masks(base,'L')['hand']
    prep=prepare_deformation(rest,base['tri'],hand);_,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);faces=base['tri'][np.all(hand[base['tri']],axis=1)]
    report={'cases':{},'pivot':detail,'width_m':.032,'angles':list(range(0,91,5))}
    for usepivot in (False,True):
        for method in ('lbs','dqs'):
            data,mask=wide_weights(pivot if usepivot else base);translation=trans if usepivot else None;rows=[]
            for angle in report['angles']:
                w=worlds(c,{JOINT:angle},translations=translation);p=dqs(data,w) if method=='dqs' else posed_vertices(data,w)
                row={'angle':angle,**measure_deformation(p,prep)}
                if angle in (0,30,60,90):row['self_crossings']=self_crossings(p,faces,weld)
                rows.append(row)
            name=('centred-' if usepivot else '')+'wide-'+method;report['cases'][name]=rows
            np.savez_compressed(out/(name+'.npz'),positions=p,weights=data['attributes']['WEIGHTS_0'],joints=data['attributes']['JOINTS_0'],ibm=data['ibm'])
            print(name,all(r['passed'] for r in rows),[(r['angle'],round(r['minimum'],3),r.get('self_crossings',{}).get('margin')) for r in rows if r['angle']%30==0],flush=True)
    (out/'report.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':probe()
