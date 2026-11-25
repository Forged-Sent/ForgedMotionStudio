"""Held-out pose evaluation. Never generates or adjusts corrective shapes."""
import argparse
import copy
import json
import time
from pathlib import Path
import numpy as np
from hand_reusable import Library,skin_linear,smooth_normals
from hand_reusable_export import pose
from hand_deformation_lab import fixture,worlds,dqs,masks,posed_vertices,prepare_deformation,measure_deformation,sha
from hand_lab_validate import self_crossings
from hand_lab_export import normals


def evaluate(folder,label='heldout.json',fresh=False):
    lib=Library(folder);out=Path(folder)/label
    if out.exists():raise FileExistsError(out)
    start=time.perf_counter();before=sha(lib.folder/'library.json');c=fixture();data=copy.deepcopy(c['data'])
    data['ibm']=lib.arrays['ibm'];data['attributes']['JOINTS_0']=lib.arrays['joints'];data['attributes']['WEIGHTS_0']=lib.arrays['weights']
    reference=copy.deepcopy(data);reference['attributes']['JOINTS_0']=lib.arrays['reference_joints'];reference['attributes']['WEIGHTS_0']=lib.arrays['reference_weights']
    hand=masks(c['data'],'L')['hand'];selection=masks(c['data'],'L')['nonthumb_core'];rest=data['attributes']['POSITION'];prep=prepare_deformation(rest,data['tri'],hand)
    _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);faces=data['tri'][np.all(hand[data['tri']],axis=1)]
    poses=[('open',{})]
    for q in (([11.7,32.9,19.4],[24.8,79.6,34.1],[48.3,71.8,46.2],[0.,77.4,48.7]) if fresh else ([13.2,37.1,23.7],[27.4,81.5,36.8],[51.7,69.3,48.6],[0.,82.3,51.2])):
        poses.append(('middle-'+','.join(map(str,q)),{f'finger3-{s}.L':a for s,a in zip((1,2,3),q)}))
    if lib.meta['calibration']=='full':
        poses += [('fist-engineering',pose('full',3)),('asymmetric',pose('heldout',1.83 if fresh else 2.37))]
        for d in (2,4,5):poses.append((f'individual-{d}',{f'finger{d}-{s}.L':a for s,a in zip((1,2,3),((33.7,71.1,38.9) if fresh else (36.3,73.7,41.4)))}))
    else:poses += [('isolated-pip-'+str(a),{'finger3-2.L':a}) for a in ((9.3,28.4,59.1,84.7) if fresh else (8.1,31.3,57.7,86.2))]
    report={'schema':'hand-library-heldout/1','library_sha256':before,'library_npz_sha256':lib.meta['npz_sha256'],'cases':[],'human':'PENDING','scope':'Fixed basis. Reference approximation and representation parity are separate; no continuous collision guarantee.'}
    for name,angles in poses:
        world=worlds(c,angles,translations=lib.meta['translations']);delta,dnormal=lib.deltas(angles)
        corrected={**data,'attributes':{**data['attributes'],'POSITION':rest+delta}}
        actual=posed_vertices(corrected,world);target=dqs(reference,world);lbs=posed_vertices(data,world);target[~selection]=lbs[~selection]
        linear=skin_linear(data,world);singular=np.linalg.svd(linear[selection],compute_uv=False)
        error=np.linalg.norm(actual-target,axis=1);skin_normal=np.einsum('nij,nj->ni',linear,data['attributes']['NORMAL']+dnormal);skin_normal/=np.maximum(np.linalg.norm(skin_normal,axis=1)[:,None],1e-12)
        geom=smooth_normals(actual,data['tri'],weld);dot=np.clip(np.sum(skin_normal[selection]*geom[selection],axis=1),-1,1);normal_error=np.degrees(np.arccos(dot))
        crossings=self_crossings(actual,faces,weld);metrics=measure_deformation(actual,prep);ref_metrics=measure_deformation(target,prep)
        record=dict(name=name,pose=angles,metrics=metrics,reference_metrics=ref_metrics,crossings=crossings,maximum_reference_approximation_error_m=float(error.max()),reference_error_p95_m=float(np.quantile(error[selection],.95)),
            normal_error_degrees_p95=float(np.quantile(normal_error,.95)),normal_error_degrees_max=float(normal_error.max()),minimum_skin_singular_value=float(singular.min()),
            outside_hand_error_m=float(np.max(abs(actual[~hand]-lbs[~hand]))),technical_pass=bool(metrics['passed'] and crossings['margin']==0 and singular.min()>=.05))
        # Per-digit construction poses are fixed in metadata. Open is the
        # neutral control; all other tested active joint tuples are held out.
        active=[np.array([angles.get(f'finger{d}-{s}.L',0.) for s in (1,2,3)]) for d in lib.meta['digits']]
        record['construction_pose_overlap']=any(np.any(q) and np.any(np.all(np.isclose(lib.grid,q,atol=1e-9),axis=1)) for q in active)
        report['cases'].append(record);print(name,metrics['minimum'],metrics['maximum'],'cross',crossings['margin'],'approxmm',error.max()*1000,flush=True)
    report['seconds']=time.perf_counter()-start;report['status']='PASS' if all(r['technical_pass'] for r in report['cases']) else 'PARTIAL'
    if sha(lib.folder/'library.json')!=before or sha(lib.folder/'library.npz')!=lib.meta['npz_sha256']:raise ValueError('Library changed during held-out test')
    out.write_text(json.dumps(report,indent=2));return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('library');p.add_argument('--label',default='heldout.json');p.add_argument('--fresh',action='store_true');a=p.parse_args();evaluate(a.library,a.label,a.fresh)
