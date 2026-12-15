"""Frozen held-out profile screen; no pose/weight fitting."""
import copy,itertools,json
import numpy as np
from hand_reference_contours import ROOT,reference,hybrid
from hand_deformation_lab import fixture,masks,prepare_deformation,measure_deformation,sha


def screen():
    out=ROOT/'outputs/hand-contours/heldout.json'
    if out.exists():raise FileExistsError(out)
    c=fixture();old,t,_=reference(c,'baseline');new,nt,_=reference(c)
    runtime=copy.deepcopy(c['data']);runtime['ibm']=old['ibm'];prep=prepare_deformation(runtime['attributes']['POSITION'],runtime['tri'],masks(runtime,'L')['hand'])
    poses=[]
    for values in itertools.product((0.,60.),(0.,90.),(0.,60.)):
        poses.append({f'finger{d}-{s}.L':v for d in range(2,6) for s,v in enumerate(values,1)})
    for d in range(2,6):
        for values in ((60.,90.,60.),(60.,90.,0.),(60.,0.,60.),(0.,90.,60.)):
            poses.append({f'finger{d}-{s}.L':v for s,v in enumerate(values,1)})
    rng=np.random.default_rng(20261125)
    for _ in range(12):poses.append({f'finger{d}-{s}.L':float(rng.uniform(0,limit)) for d in range(2,6) for s,limit in ((1,60),(2,90),(3,60))})
    rows=[]
    for q in poses:
        before=measure_deformation(hybrid(c,old,t,q,runtime),prep);after=measure_deformation(hybrid(c,new,nt,q,runtime),prep)
        rows.append(dict(pose=q,baseline=before,candidate=after,regression=before['passed'] and not after['passed']))
    result=dict(status='PARTIAL' if any(not r['candidate']['passed'] for r in rows) else 'PASS',source_sha256=sha(__file__),profile_sha256=sha(ROOT/'studio/hand_reference_contours.py'),calibration_sha256=sha(ROOT/'studio/hand_rig_calibration.py'),seed=20261125,cases=rows,regressions=sum(r['regression'] for r in rows),scope='36 deformation-only held-out poses; no collision or anatomy approval')
    out.write_text(json.dumps(result,indent=2));print(result['status'],'regressions',result['regressions'],'candidate failures',sum(not r['candidate']['passed'] for r in rows))


if __name__=='__main__':screen()
