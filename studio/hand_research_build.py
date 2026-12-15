"""Export an isolated Handhold endpoint and measure it with existing FMS gates.

No animation trajectory, thumb change, equipment relocation or acceptance waiver.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import numpy as np
from hand_cycle import append_tracks, normalized
from heatsy_gltf import load, save
from hand_capabilities_validate import Clip, sha, body, preservation, posed_vertices
from hand_contact_alignment import case_data, inspect
from hand_cycle_validate import region_masks, prepare_deformation, measure_deformation

ROOT=Path(__file__).resolve().parents[1]
ALLOWED={f'finger{d}-{j}.L' for d in range(2,6) for j in range(1,4)}

def contact_acceptance(contacts,required=('palm','thumb','digit2','digit3','digit4','digit5')):
    """A full shaft grasp cannot pass on one nearby palm vertex alone."""
    try:
        gaps=[float(contacts[name]['shaft']['gap_m']) for name in required]
    except (KeyError,TypeError,ValueError):return False
    return bool(gaps and all(np.isfinite(g) and 0<=g<.005 for g in gaps))

def checked_pose(record,source):
    if record['source_sha256']!=sha(source):raise ValueError('Changed solver input')
    rotations=record['rotations']
    if set(rotations)!=ALLOWED:raise ValueError('Exactly twelve non-thumb finger rotations required')
    if any(np.asarray(v).shape!=(4,) or not np.isfinite(v).all() or abs(np.linalg.norm(v)-1)>1e-5 for v in rotations.values()):
        raise ValueError('Expected unit finite solver quaternions')
    return {k:normalized(v) for k,v in rotations.items()}

def build(probe,run):
    if any(not n.startswith('handhold-') or not n.replace('-','').isalnum() for n in (probe,run)):raise ValueError('Invalid isolated run')
    out=ROOT/'outputs/hand-capabilities'/run
    if out.exists():raise FileExistsError(out)
    source=ROOT/'outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb'
    record=json.loads((ROOT/'outputs/hand-research'/probe/'mpfb-pose.json').read_text())
    rotations=checked_pose(record,source)
    basepath=ROOT/'outputs/hand-capabilities/combined-support/one-hand-support.glb'
    base=case_data(basepath);sg,sb=load(source);opened=Clip(sg,sb)
    # Use the solver's exact open palm-ray rotations; only pose channels are appended.
    for name in ('metacarpal3.L','metacarpal4.L'):rotations[name]=normalized(opened.local(opened.by_name[name],0)[1])
    g,b=append_tracks(base['g'],base['b'],{k:np.array([v,v]) for k,v in rotations.items()},[0,1],'Rejected Handhold endpoint')
    # A static endpoint: the second identical key remains unused, never represented as a motion.
    for channel in g['animations'][0]['channels']:
        if g['nodes'][channel['target']['node']].get('name') in rotations and channel['target']['path']=='rotation':
            sampler=g['animations'][0]['samplers'][channel['sampler']]
            g['accessors'][sampler['input']].update(count=1,max=[0.])
            g['accessors'][sampler['output']]['count']=1
    out.mkdir();save(out/'handhold.glb',g,b);shutil.copy2(basepath,out/'baseline.glb')
    case=case_data(out/'handhold.glb');preservation(case['data'],base['data'])
    data=case['data'];metrics=inspect(case,base,case['world'],None,base['world'][base['clip'].by_name['Dumbbell']])
    # inspect's expected-world input is self-derived here: retain geometry evidence only.
    for key in ('expected_joint_transforms','full_mesh_prediction','unselected_local_transforms'):metrics['checks'].pop(key,None)
    for key in ('errors','frame','max_world_error','max_full_mesh_error_m','max_local_error'):metrics.pop(key,None)
    screens={name:measure_deformation(case['posed'],prepare_deformation(data['attributes']['POSITION'],data['tri'],mask)) for name,mask in region_masks(data,case['clip']).items()}
    frozen=max(float(np.max(abs(case['local'][n]-base['local'][n]))) for n in data['names'] if n not in rotations)
    metrics['checks'].update(frozen_unselected=frozen<1e-5,all_digit_contact=contact_acceptance(metrics['contacts']),finger_deformation=all(v['passed'] for k,v in screens.items() if k!='forearm'))
    metrics.update(deformation=screens,frozen_unselected_error=frozen,technical_pass=all(metrics['checks'].values()),scope='Actual endpoint geometry screens; native/browser parity separate. No trajectory, anatomy or force approval.')
    template=json.loads(basepath.with_name('manifest.json').read_text());entry=next(r for r in template['cases'] if r['id']=='one-hand-support')
    rows=[]
    for ident,name in [('baseline','Preserved combined support'),('handhold','Handhold fixed-wrist endpoint — rejected')]:
        p=out/(ident+'.glb');c=case_data(p);r=copy.deepcopy(entry)
        r.update(id=ident,name=name,glb=p.name,sha256=sha(p),expectedPositions={n:c['world'][i][:3,3].tolist() for n,i in c['clip'].by_name.items()},notes='Experimental one-hand comparison. Thumb, original mesh/weights and equipment unchanged. Bilateral blocked.')
        r.pop('placement',None);rows.append(r)
    inputs=[source,basepath,ROOT/'outputs/hand-research'/probe/'mpfb-pose.json',Path(__file__)]
    manifest=dict(schema='hand-capabilities/1',side='L',cameraDistance=.50,cases=rows,bilateral_allowed=False,source_sha256=template['source_sha256'],inputs={str(p.relative_to(ROOT)):sha(p) for p in inputs})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    validation=dict(schema='hand-capabilities-validation/1',status='PARTIAL',manifest_sha256=sha(out/'manifest.json'),cases=[dict(id='baseline',technical_pass=True,glb_sha256=sha(out/'baseline.glb'),scope='Inherited scoped technical PASS; visual PARTIAL, fingers floating'),dict(id='handhold',glb_sha256=sha(out/'handhold.glb'),**metrics)],full_grip_approved=False)
    (out/'validation.json').write_text(json.dumps(validation,indent=2,allow_nan=False))
    shutil.copytree(basepath.parent/'licenses',out/'licenses');shutil.copy2(basepath.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    print(json.dumps({'run':run,'technical':metrics['technical_pass'],'contacts_mm':{n:round(v['shaft']['gap_m']*1000,3) for n,v in metrics['contacts'].items()},'hand_edges':screens['hand']}))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--probe',default='handhold-02');p.add_argument('--run',default='handhold-mpfb');a=p.parse_args();build(a.probe,a.run)
