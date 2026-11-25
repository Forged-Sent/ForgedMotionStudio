"""Isolated exact-reference transition experiment; no corrective library refit.

Frozen earlier PIP exports stay independent. This derivative changes only the
full-hand authoring weight distribution, retaining mesh, pivots and target pose.
"""
import argparse
import copy
import json
import shutil
from pathlib import Path
import numpy as np
from hand_deformation_lab import ROOT,SOURCE,fixture,worlds,dqs,masks,posed_vertices,sha,normalized,multiply,quat
from hand_rig_calibration import calibrate
from hand_reusable import Library
from hand_reusable_export import pose
from hand_cycle import append_tracks
from hand_lab_export import add
from heatsy_gltf import accessor,save


def reference(case,variant='candidate'):
    if variant not in ('baseline','candidate'):raise ValueError('Unknown reference variant')
    # Widen distal PIP/proximal DIP, not the PIP support entering the palm.
    if variant=='baseline':return calibrate(case,capacity=8)
    return calibrate(case,capacity=8,width_scale=(1.8,1.8,2.1),distal_width_scale=(1.8,2.1,1.8))


def hybrid(case,data,translations,angles,runtime):
    world=worlds(case,angles,translations=translations)
    selection=masks(case['data'],'L')['nonthumb_core']
    return surface(data,world,runtime,selection)


def surface(data,world,runtime,selection):
    # Evaluate only the DQS core; every other vertex retains the runtime4 path.
    result=posed_vertices(runtime,world)
    subset={**data,'attributes':{k:v[selection] for k,v in data['attributes'].items()}}
    result[selection]=dqs(subset,world)
    return result


def build(run):
    if not run.startswith('deform-') or not run.replace('-','').isalnum():raise ValueError('Invalid run')
    out=ROOT/'outputs/hand-capabilities'/run;out.mkdir(exist_ok=False)
    c=fixture();lib=Library(ROOT/'outputs/hand-reusable/library-full-final');identity=sha(lib.folder/'library.json')
    runtime=copy.deepcopy(c['data']);runtime['ibm']=lib.arrays['ibm']
    runtime['attributes']['JOINTS_0']=lib.arrays['joints'];runtime['attributes']['WEIGHTS_0']=lib.arrays['weights']
    camera=next(r for r in json.loads(SOURCE.with_name('manifest.json').read_text())['cases'] if r['id']==SOURCE.stem)
    ids=np.flatnonzero(masks(c['data'],'L')['nonthumb_core']);rows=[];states={}
    for variant in ('baseline','candidate'):
        data,t,details=reference(c,variant)
        if not np.allclose(data['ibm'],runtime['ibm'],atol=1e-12):raise ValueError('Unexpected pivot change')
        states[variant]=(data,t)
        path=out/('reference-'+variant+'.json')
        payload=dict(schema='hand-exact-reference/1',library_sha256=identity,indices=ids.tolist(),joints=data['attributes']['JOINTS_0'][ids].tolist(),weights=data['attributes']['WEIGHTS_0'][ids].tolist(),names=[n.replace('.','') for n in data['names']])
        path.write_text(json.dumps(payload,separators=(',',':')))
    for mode in ('full','heldout'):
        times=np.arange(181)/30;poses=[pose(mode,t) for t in times];tracks={}
        for name in sorted(set().union(*(p.keys() for p in poses))):
            base=c['clip'].local(c['clip'].by_name[name],0)[1]
            tracks[name]=np.array([normalized(multiply(base,quat(c['axes'][name],p.get(name,0.)))) for p in poses])
        g,blob=append_tracks(c['g'],c['b'],tracks,times,'reference-'+mode);b=bytearray(blob)
        node=next(i for i,n in enumerate(g['nodes']) if 'skin' in n);primitive=g['meshes'][g['nodes'][node]['mesh']]['primitives'][0]
        primitive['attributes']['JOINTS_0']=add(g,b,lib.arrays['joints'],'VEC4',5123)
        primitive['attributes']['WEIGHTS_0']=add(g,b,lib.arrays['weights'],'VEC4')
        g['skins'][g['nodes'][node]['skin']]['inverseBindMatrices']=add(g,b,lib.arrays['ibm'].transpose(0,2,1).reshape(-1,16),'MAT4')
        for name,delta in lib.meta['translations'].items():
            n=c['clip'].by_name[name];g['nodes'][n]['translation']=(np.asarray(g['nodes'][n].get('translation',[0,0,0]))+delta).tolist()
            for ch in g['animations'][0]['channels']:
                if ch['target']==dict(node=n,path='translation'):
                    s=g['animations'][0]['samplers'][ch['sampler']];s['output']=add(g,b,accessor(g,bytes(b),s['output'])+delta,'VEC3')
        path=out/(mode+'-skeleton.glb');save(path,g,b)
        driver=lib.portable_driver();driver['bones']={name:dict(base=c['clip'].local(c['clip'].by_name[name],0)[1],axis=c['axes'][name].tolist()) for name in c['axes']}
        dp=out/('driver-'+mode+'.json');dp.write_text(json.dumps(driver,separators=(',',':')))
        for variant,suffix in [('baseline','original'),('candidate','compact')]:
            rp=out/('reference-'+variant+'.json');row={k:copy.deepcopy(camera[k]) for k in ('focus','contextFocus','contextDistance','handFrame')}
            row.update(id=mode+'-'+suffix,name=variant,glb=path.name,sha256=sha(path),animation=dict(duration=6,fps=30,loop=True),library_sha256=identity,driver=dp.name,driver_sha256=sha(dp),reference=rp.name,reference_sha256=sha(rp),notes='Exact CPU reference only. Skeleton GLB alone is not the corrected surface.')
            rows.append(row)
    (out/'manifest.json').write_text(json.dumps(dict(schema='hand-capabilities/1',cases=rows,reusable=True,reference_study=True,bilateral_allowed=False,human_approval='PENDING'),indent=2))
    shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    print(out)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);build(p.parse_args().run)
