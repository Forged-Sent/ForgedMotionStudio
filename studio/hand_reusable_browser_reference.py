"""Hash-bound arbitrary-pose expectations for compact and exact development views."""
import argparse
import copy
import json
from pathlib import Path
import numpy as np
from hand_reusable import Library
from hand_deformation_lab import ROOT,fixture,worlds,dqs,posed_vertices,masks,sha


def build(run):
    if not run.startswith('deform-') or not run.replace('-','').isalnum():raise ValueError('Invalid run')
    folder=ROOT/'outputs/hand-capabilities'/run;out=folder/'live-reference.json'
    if out.exists():raise FileExistsError(out)
    manifest=json.loads((folder/'manifest.json').read_text());row=next(r for r in manifest['cases'] if r['id']=='full-compact');lib=Library(ROOT/row['library'])
    if sha(lib.folder/'library.json')!=row['library_sha256']:raise ValueError('Changed library')
    c=fixture();data=copy.deepcopy(c['data']);data['ibm']=lib.arrays['ibm'];data['attributes']['JOINTS_0']=lib.arrays['joints'];data['attributes']['WEIGHTS_0']=lib.arrays['weights']
    reference=copy.deepcopy(data);reference['attributes']['JOINTS_0']=lib.arrays['reference_joints'];reference['attributes']['WEIGHTS_0']=lib.arrays['reference_weights']
    selection=masks(c['data'],'L')['nonthumb_core'];ids=np.unique(np.r_[np.flatnonzero(masks(c['data'],'L')['hand']),np.linspace(0,len(selection)-1,2048,dtype=int),14660,56182])
    poses=[{}, {'finger3-1.L':24.8,'finger3-2.L':79.6,'finger3-3.L':34.1}, {f'finger{d}-{s}.L':v for d,values in ((2,(17.,41.,23.)),(3,(53.,68.,37.)),(4,(29.,19.,51.)),(5,(46.,57.,11.))) for s,v in enumerate(values,1)}]
    samples=[]
    for pose in poses:
        world=worlds(c,pose,translations=lib.meta['translations']);delta,_=lib.deltas(pose)
        compact=posed_vertices({**data,'attributes':{**data['attributes'],'POSITION':data['attributes']['POSITION']+delta}},world)
        exact=dqs(reference,world);lbs=posed_vertices(data,world);exact[~selection]=lbs[~selection]
        samples.append(dict(pose=pose,original=posed_vertices(c['data'],worlds(c,pose))[ids].tolist(),compact=compact[ids].tolist(),exact=exact[ids].tolist()))
    out.write_text(json.dumps(dict(manifest_sha256=sha(folder/'manifest.json'),library_sha256=row['library_sha256'],indices=ids.tolist(),samples=samples),separators=(',',':')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);build(p.parse_args().run)
