"""Compare actual held exports against both historical and full-surface collision gates."""

import argparse
from copy import deepcopy
import shutil

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data
from hand_elbow_calibration import DISTAL, SHOULDER, extra_pair_scopes, measure, write_world_rotation
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_field import crossing_depth
from hand_elbow_surface import ANGLE_LIMIT, DEFAULT, PRIOR, SEED_SHA, SurfaceField, as_set, candidate_pairs, read
from hand_grip_motion import PARITY_LIMIT_M, REGIONS, counts, parity_samples
from hand_grip_transport import deformation_witnesses, rigid_frame
from hand_index_feasibility import write_json
from heatsy_gltf import save


def hits(points,tri,pairs):
    vertices = points[tri]
    lo,hi = vertices.min(axis=1),vertices.max(axis=1)
    a,b = pairs.T
    nearby = pairs[np.all((lo[a]<=hi[b]+1e-12)&(lo[b]<=hi[a]+1e-12),axis=1)]
    raw,deep = crossing_flags(points,tri,nearby)
    return nearby[raw],nearby[deep]


def in_partition(pairs,groups,nfaces):
    label = np.empty(nfaces,dtype='i1')
    for i,ids in enumerate(groups):
        label[ids] = i
    a,b = label[pairs].T
    return (a!=b)|(a==2)


def exact_record(s,case,ident,folder,detail):
    p = case['posed']
    # Broad-phase rebuilt from the decoded endpoint, independently of swept box membership.
    zero = np.full_like(p,1e-8)
    actual = candidate_pairs(p,s.tri,s.weld,zero,zero,s.mobile[s.tri],s.rigid[s.tri].all(axis=1))
    pairs = np.array(sorted(as_set(actual)|s.main|s.extra),dtype=int)
    raw,deep = hits(p,s.tri,pairs)
    r,d = as_set(raw),as_set(deep)
    if ident!='control' and not r<=as_set(s.pairs):
        raise ValueError('Decoded geometry escaped the predicted swept neighborhood')
    g = measure(s.study,case,read(PRIOR/'diagnosis.json'))
    main = as_set(g['arm_self_crossings']['all_face_pairs'])
    supplement = as_set(g['extra_coordinated_face_pairs'])
    original_mask = in_partition(raw,s.study.groups,len(s.tri))
    other_mask = np.logical_or.reduce([in_partition(raw,scope,len(s.tri)) for scope in extra_pair_scopes(s.study).values()])
    if not main|supplement<=d or int(original_mask.sum())!=g['arm_self_crossings']['proper']:
        raise ValueError('Independent endpoint broad phase lost a historical hit')
    base_raw,base_deep = as_set(s.pairs[s.proper]),as_set(s.pairs[s.margin])
    differences = dict(raw_entered=sorted(r-base_raw),raw_cleared=sorted(base_raw-r),
                       margin_entered=sorted(d-base_deep),margin_cleared=sorted(base_deep-d))
    torso = s.torso_face[raw].any(axis=1)
    depth = crossing_depth(p,s.tri,raw)
    expanded = dict(raw=sorted(r),margin=sorted(d),historical_original_raw=int(original_mask.sum()),
        historical_supplemental_raw=int((other_mask&~original_mask).sum()),other_qualified=sorted(d-main-supplement),
        torso_raw=int(torso.sum()),crease_raw=int((~torso).sum()),
        torso_straddle_m=float(depth[torso].max(initial=0)),crease_straddle_m=float(depth[~torso].max(initial=0)),**differences)
    grip = g['grip']
    frozen_ids = np.unique(np.concatenate(tuple(s.study.contact_ids.values())))
    contact_change = float(np.linalg.norm(p[frozen_ids]-s.p[frozen_ids],axis=1).max())
    identical_patches = all(row['patch_faces']==s.old['grip']['contacts'][key]['patch_faces'] for key,row in grip['contacts'].items())
    if not g['grip_pass'] or counts(grip)!=REGIONS or not identical_patches or contact_change>=PARITY_LIMIT_M:
        raise ValueError('Frozen grip moved')
    geometry_pass = bool(not original_mask.any() and not other_mask.any() and not main and not supplement
        and not differences['raw_entered'] and not differences['margin_entered'] and g['elbow_deformation']['passed']
        and grip['deformation']['forearm']['passed'] and g['grip_pass'])
    result = dict(id=ident,glb_sha256=digest(folder/(ident+'.glb')),geometry=g,expanded=expanded,
        grip_vertex_shift_m=contact_change,geometry_gate=geometry_pass,wider_strain_pass=g['swivel_boundary']['passed'],
        boundary_witnesses=deformation_witnesses(p,s.boundary),detail=detail)
    write_json(folder/(ident+'-measurement.json'),result)
    print(ident,'original/supplement',len(main),len(supplement),'raw',len(r),'entering raw/qualified',
          len(r-base_raw),len(d-base_deep),'edge min/max',g['elbow_deformation']['minimum'],g['elbow_deformation']['maximum'],flush=True)
    return result


def place(s,angle,path):
    seed = s.seed
    doc = deepcopy(seed['g'])
    rotation = Rotation.from_rotvec(s.axis*np.deg2rad(angle))
    for name,extra in ((SHOULDER,rotation),(DISTAL,Rotation.identity())):
        target = rigid_frame(seed['world'][s.study.names[name]])
        write_world_rotation(s.study,doc,name,extra*Rotation.from_matrix(target[:3,:3]))
    save(path,doc,seed['b'])
    decoded = case_data(path)
    stripped = deepcopy(decoded['g'])
    for name in (SHOULDER,DISTAL):
        i = s.study.names[name]
        stripped['nodes'][i]['rotation'] = seed['g']['nodes'][i]['rotation']
    if stripped!=seed['g'] or decoded['b']!=seed['b']:
        raise ValueError('Placement changed immutable source data')
    np.testing.assert_allclose(decoded['posed'],s.points(angle),atol=PARITY_LIMIT_M,rtol=0.)
    for i in (s.study.wrist,s.study.equipment):
        np.testing.assert_allclose(decoded['world'][i],seed['world'][i],atol=1e-6,rtol=0.)
    for a,b in zip(s.study.segments(seed['world']),s.study.segments(decoded['world'])):
        if abs(np.linalg.norm(a)-np.linalg.norm(b))>1e-6:
            raise ValueError('Arm segment length changed')
    return decoded


def placement(s):
    # All swept pairs touching a torso-influenced face participate, including
    # both sides of the shoulder blend. New faces can enter at every query.
    pairs = s.pairs[s.torso_face[s.pairs].any(axis=1)]
    samples = []
    def inspect(angle):
        p = s.points(angle)
        raw,deep = hits(p,s.tri,pairs)
        depth = crossing_depth(p,s.tri,raw)
        samples.append(dict(degrees=float(angle),raw=len(raw),qualified=len(deep),peak_m=float(depth.max(initial=0))))
        return depth
    high = ANGLE_LIMIT
    if not len(inspect(high)):
        low = 0.
        for _ in range(9):
            mid = (low+high)/2
            if len(inspect(mid)):
                low = mid
            else:
                high = mid
        angle = min(ANGLE_LIMIT,high+.25)
    else:
        # Minimum total squared piercing depth is only a generator. Per-pair
        # entry and shape gates are always rerun on the resulting export.
        def objective(angle):
            depth = inspect(angle)*1000
            return float(depth@depth)
        minimize_scalar(objective,bounds=(0.,high),method='bounded',options={'xatol':.05,'maxiter':14})
        angle = min(samples,key=lambda r:(r['qualified'],r['peak_m'],r['raw'],r['degrees']))['degrees']
    return angle,dict(degrees=angle,swept_torso_pairs=len(pairs),queries=samples,distal_world_fixed=True)


def build_placement(folder,s):
    if (folder/'control.glb').exists() or not (folder/'collision-field.json').is_file():
        raise ValueError('A fresh diagnosed run is required')
    for ident,file in (('control','control.glb'),('combined','combined.glb')):
        path = folder/(ident+'.glb')
        shutil.copyfile(PRIOR/file,path)
        exact_record(s,case_data(path),ident,folder,dict(source=PRIOR.name+'/'+file))
    shutil.copyfile(PRIOR/'ATTRIBUTION.md',folder/'ATTRIBUTION.md')
    shutil.copytree(PRIOR/'licenses',folder/'licenses')
    angle,detail = placement(s)
    case = place(s,angle,folder/'placement.glb')
    exact_record(s,case,'placement',folder,detail)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    args = parser.parse_args()
    build_placement(output_path(args.run),SurfaceField())
