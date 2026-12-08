"""Decode exported lab skin+morphs independently of the producer's goals."""
import argparse
import json
from pathlib import Path
import time
import numpy as np
from scipy.spatial import cKDTree
from heatsy_gltf import load,accessor
from hand_capabilities_validate import body,Clip,posed_vertices,masks,sha
from hand_cycle_validate import prepare_deformation,measure_deformation,region_masks
from head_support_validate import segment_triangle_hits


class LabClip:
    def __init__(self,path):
        self.g,self.b=load(path);self.clip=Clip(self.g,self.b);self.data=body(self.g,self.b)
        self.targets=[];self.times=None
        for ch in self.g['animations'][0]['channels']:
            if ch['target']['path']!='weights':continue
            node=self.g['nodes'][ch['target']['node']];p=self.g['meshes'][node['mesh']]['primitives'][0]
            self.targets=[accessor(self.g,self.b,t['POSITION']) for t in p['targets']]
            sampler=self.g['animations'][0]['samplers'][ch['sampler']]
            if sampler.get('interpolation','LINEAR')!='LINEAR':raise ValueError('Unsupported morph interpolation')
            self.times=accessor(self.g,self.b,sampler['input'])[:,0]
            self.values=accessor(self.g,self.b,sampler['output']).reshape(len(self.times),len(self.targets))
    def posed(self,t):
        data=self.data
        if self.targets:
            w=np.array([np.interp(t,self.times,self.values[:,k]) for k in range(len(self.targets))])
            data={**data,'attributes':{**data['attributes'],'POSITION':data['attributes']['POSITION'].astype(float).copy()}}
            for i in np.flatnonzero(w):data['attributes']['POSITION']+=w[i]*self.targets[i]
        return posed_vertices(data,self.clip.world(t))


def self_crossings(posed,faces,weld,*,broad_phase=None):
    """Proper nonadjacent intersections; excludes coplanar overlap/containment."""
    triangles=posed[faces];centres=triangles.mean(axis=1);radii=np.linalg.norm(triangles-centres[:,None],axis=2).max(axis=1)
    pairs=(cKDTree(centres).query_pairs(2*radii.max(),output_type='ndarray') if broad_phase is None
           else broad_phase(triangles,centres,radii))
    if not len(pairs):return dict(proper=0,margin=0,pairs=[])
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    welded = weld[faces]
    proper_count = margin_count = 0
    witnesses = []
    # A single long face can admit millions of broad-phase pairs. Bound the
    # indexed box/corner arrays as well as the triangle intersection scratch.
    for start in range(0, len(pairs), 8192):
        a, b = pairs[start:start+8192].T
        overlap = np.ones(len(a), dtype=bool)
        for axis in range(3):
            overlap &= (lo[a, axis] <= hi[b, axis] + 1e-12) & (lo[b, axis] <= hi[a, axis] + 1e-12)
        a, b = a[overlap], b[overlap]
        disjoint = ~np.any(welded[a, :, None] == welded[b, None, :], axis=(1, 2))
        a, b = a[disjoint], b[disjoint]
        if not len(a):
            continue
        p, q = triangles[a], triangles[b]
        h = np.zeros(len(p), bool)
        m = h.copy()
        for k in range(3):
            for left,right in ((p,q),(q,p)):
                hit,margin=segment_triangle_hits(left[:,k],left[:,(k+1)%3],right,proper=True);h|=hit;m|=margin
        proper_count += int(h.sum())
        margin_count += int(m.sum())
        if len(witnesses) < 10:
            witnesses.extend(np.column_stack((a[m], b[m]))[:10-len(witnesses)].tolist())
    return dict(proper=proper_count,margin=margin_count,pairs=witnesses,scope='Weld-adjacent faces excluded; proper intersections only, existing0.1mm margin; no coplanar/containment claim')


def validate(run):
    root=Path(__file__).resolve().parents[1];folder=root/'outputs/hand-capabilities'/run
    destination=folder/'lab-validation.json'
    if destination.exists():raise FileExistsError(destination)
    manifest=json.loads((folder/'manifest.json').read_text());baseline=LabClip(folder/'pip-original.glb');data=baseline.data
    regions=region_masks(data,baseline.clip);prepared={n:prepare_deformation(data['attributes']['POSITION'],data['tri'],regions[n]) for n in ('hand','finger3-2.L/expanded_boundary')}
    _,weld=np.unique(np.round(data['attributes']['POSITION'],7),axis=0,return_inverse=True)
    faces=data['tri'][np.all(regions['hand'][data['tri']],axis=1)]
    result={'schema':'hand-lab-validation/1','manifest_sha256':sha(folder/'manifest.json'),'script_sha256':sha(__file__),'cases':[],'human':'PENDING','thresholds':{'min_edge':.5,'max_edge':2.,'min_area':.1,'parity_m':1e-5}}
    for row in manifest['cases']:
        start=time.perf_counter();path=folder/row['glb'];assert sha(path)==row['sha256'];c=LabClip(path)
        samples=[];collisions=[];edge_min=1e9;edge_max=0.;fails=0;areas=0;unaffected=0
        for t in np.arange(361)/60:
            p=c.posed(t);metrics={n:measure_deformation(p,v) for n,v in prepared.items()}
            m=metrics['hand'];edge_min=min(edge_min,m['minimum']);edge_max=max(edge_max,m['maximum']);areas=max(areas,m['triangles_below_tenth_area']);fails+=not m['passed']
            if len(samples)<1 or not m['passed'] and all(s['metrics']['hand']['passed'] for s in samples):samples.append(dict(time=float(t),metrics=metrics))
        for t in (0.,1.5,3.,4.5,6.):
            p=c.posed(t);collisions.append(dict(time=t,**self_crossings(p,faces,weld)))
        ref=LabClip(folder/('full-original.glb' if row['id'].startswith('full') else 'pip-original.glb'))
        outside=~regions['hand']
        for t in (0.,1.5,3.,4.5,6.):unaffected=max(unaffected,float(np.max(abs(c.posed(t)[outside]-ref.posed(t)[outside]))))
        loop=float(np.max(abs(c.posed(0)-c.posed(6))))
        record=dict(id=row['id'],sha256=sha(path),samples=361,deformation_failed_samples=int(fails),minimum_edge=edge_min,maximum_edge=edge_max,max_collapsed_triangles=areas,
            first_samples=samples,collisions=collisions,loop_error_m=loop,unaffected_error_m=unaffected,
            technical_pass=bool(fails==0 and all(x['margin']==0 for x in collisions) and loop<1e-5 and unaffected<1e-5),seconds=time.perf_counter()-start)
        result['cases'].append(record);print(row['id'],{k:record[k] for k in ('minimum_edge','deformation_failed_samples','technical_pass','seconds')},'crossings',[(x['time'],x['margin']) for x in collisions],flush=True)
        destination.write_text(json.dumps(result,indent=2,allow_nan=False))
    result['status']='PASS' if all(c['technical_pass'] for c in result['cases']) else 'PARTIAL'
    result['scope']='Full361-sample deformation, five-phase self-crossing screen. Anatomy, continuous collision safety and physiological joint limits not approved.'
    destination.write_text(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',default='deform-01');validate(p.parse_args().run)
