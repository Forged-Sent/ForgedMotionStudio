"""Constrained two-bone closure of the tissue fold around the retained MPFB hold."""

import argparse
from copy import copy
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, eye, hstack, vstack
from scipy.spatial.transform import Rotation

from hand_contact_geometry import _point_triangle, _segments
from hand_cycle_validate import measure_deformation
from hand_elbow_calibration import export_weights
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_field import crossing_depth
from hand_elbow_surface import DEFAULT, WEIGHT_LIMIT, SurfaceField, as_set, output_path, paired_gaps, read
from hand_elbow_surface_trial import exact_record, hits, place
from hand_elbow_weights import separating_axes
from hand_index_feasibility import write_json


def nearest_axis(a,b):
    """Closest-feature normal for coplanar separated pairs lacking a positive SAT axis."""
    vector = np.zeros((len(a),3))
    best = np.full(len(a),np.inf)
    def consider(v):
        d = np.sum(v*v,axis=1)
        win = d<best
        best[win],vector[win] = d[win],v[win]
    for i in range(3):
        consider(_point_triangle(a[:,i],b)-a[:,i])
        consider(b[:,i]-_point_triangle(b[:,i],a))
        for j in range(3):
            l,r = _segments(a[:,i],a[:,(i+1)%3],b[:,j],b[:,(j+1)%3])
            consider(r-l)
    return vector/np.maximum(np.sqrt(best)[:,None],1e-20)


def supporting_rows(field,ids,coeff):
    """Sparse normal derivative with one column per welded weight, frozen corners omitted."""
    n = len(ids)
    row = np.repeat(np.arange(n),ids.shape[1])
    col = field.index[ids].ravel()
    keep = col<len(field.ids)
    return coo_matrix((coeff.ravel()[keep],(row[keep],col[keep])),shape=(n,len(field.ids))).tocsr()


def support(s):
    # Only welds on the intersecting crease and its two mesh-edge rings can move.
    pairs = s.pairs[s.proper & ~s.torso_face[s.pairs].any(axis=1)]
    tri = s.weld[s.tri]
    region = np.unique(tri[pairs])
    for _ in range(2):
        region = np.unique(tri[np.isin(tri,region).any(axis=1)])
    return np.isin(s.field.ids,region)


def geometry_rows(f,p):
    ids = f.edges
    edge = p[ids[:,1]]-p[ids[:,0]]
    length = np.linalg.norm(edge,axis=1)
    axis = edge/length[:,None]
    jac = supporting_rows(f,ids,1000*np.einsum('nvc,nc->nv',f.delta[ids],axis)*[-1,1])
    faces = f.faces
    t = p[faces]
    normals = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    area = np.linalg.norm(normals,axis=1)
    normal = normals/area[:,None]
    # Normalize doubled area to a characteristic length for conditioning.
    scale = 1000/np.sqrt(f.area)
    area_coeff = np.column_stack([scale*np.sum(f.delta[faces[:,i]]*np.cross(
        t[:,(i+1)%3]-t[:,(i+2)%3],normal),axis=1) for i in range(3)])
    mat = vstack((-jac,jac,-supporting_rows(f,faces,area_coeff)))
    rhs = np.r_[1000*(length-.501*f.length),1000*(1.999*f.length-length),scale*(area-.101*f.area)]
    return mat,rhs


def fit(s,kind,joint=None):
    """Use separation of entire triangles, including all reachable initially disjoint pairs."""
    f,p = s.field,s.p
    total_seed = np.zeros(len(f.ids))
    angle = 0.
    angular = np.zeros_like(p)
    if joint is not None:
        angle,total_seed = joint
        f = copy(f)
        rotation = Rotation.from_rotvec(np.deg2rad(angle)*s.axis)
        pivot = np.eye(4)
        pivot[:3,:3] = rotation.as_matrix()
        pivot[:3,3] = s.origin-rotation.apply(s.origin)
        f.operators = [pivot@op for op in f.operators]
        vertex_offset = np.r_[total_seed,0.][f.index]
        p = s.points(angle,total_seed)
        angular = np.deg2rad(1.)*np.cross(s.axis,rotation.apply(s.vector+vertex_offset[:,None]*f.delta))
        f.base,f.delta,f.initial,f.w = p,rotation.apply(f.delta),f.initial+total_seed,f.w+vertex_offset
    mobile = support(s)
    step_limit = WEIGHT_LIMIT if joint is None else .05
    radius = step_limit*np.linalg.norm(f.delta,axis=1)*np.r_[mobile,False][f.index]+np.linalg.norm(angular,axis=1)
    face_radius = radius[s.tri].max(axis=1)
    nearby = s.pairs[(face_radius[s.pairs]>0.).any(axis=1)]
    raw,_ = crossing_flags(p,s.tri,nearby)
    gap = paired_gaps(p,s.tri,nearby,raw)
    keep = gap<=face_radius[nearby].sum(axis=1)+.0003
    pairs,raw = nearby[keep],raw[keep]
    left,right = s.tri[pairs[:,0]],s.tri[pairs[:,1]]
    a,b = p[left],p[right]
    sat,axes = separating_axes(a,b)
    parallel = (~raw)&(sat<1e-9)
    if parallel.any():
        axes[parallel] = nearest_axis(a[parallel],b[parallel])
    if kind=='ordered':
        ordered,normals = f.planes(pairs[raw])
        lookup = dict(zip(map(tuple,ordered),normals))
        for i in np.flatnonzero(raw):
            if tuple(pairs[i]) in lookup:
                axes[i] = lookup[tuple(pairs[i])]
    # A previously disjoint pair must retain a separating plane throughout the
    # affine weight edit. Existing piercings alone can carry a separation slack.
    proj_a = np.einsum('nvc,nc->nv',a,axes)*1000
    proj_b = np.einsum('nvc,nc->nv',b,axes)*1000
    base_gap = proj_b.min(axis=1)-proj_a.max(axis=1)
    goal = np.where(raw,.12,np.minimum(.12,np.maximum(0.,base_gap)*.5))
    alpha = np.einsum('nvc,nc->nv',f.delta[left],axes)*1000
    beta = np.einsum('nvc,nc->nv',f.delta[right],axes)*1000
    l,r = np.broadcast_arrays(left[:,:,None],right[:,None,:])
    coeff = np.broadcast_arrays(alpha[:,:,None],-beta[:,None,:])
    rhs = (proj_b[:,None,:]-proj_a[:,:,None]-goal[:,None,None]).ravel()
    ids = np.column_stack((l.ravel(),r.ravel()))
    jac = supporting_rows(f,ids,np.column_stack([v.ravel() for v in coeff]))
    w = len(f.ids)
    nr = int(raw.sum())
    slackrows = np.flatnonzero(np.repeat(raw,9))
    slack = coo_matrix((-np.ones(len(slackrows)),(slackrows,np.repeat(np.arange(nr),9))),shape=(len(rhs),nr))
    geom,grhs = geometry_rows(f,p)
    if joint is not None:
        # One additional scalar controls the chord swivel in degrees. Crease
        # planes live in the common rotating frame of the two elbow operators.
        # The other rows keep their world frames, including all torso constraints.
        da = np.einsum('nvc,nc->nv',angular[left],axes)*1000
        db = np.einsum('nvc,nc->nv',angular[right],axes)*1000
        angle_col = da[:,:,None]-db[:,None,:]
        common = s.rigid|f.active
        angle_col[common[s.tri[pairs]].all(axis=(1,2))] = 0.
        jac = hstack((jac,coo_matrix(angle_col.reshape(-1,1)))).tocsr()
        # Differentiate actual edge lengths and doubled areas at the seed.
        dv = angular[f.edges[:,1]]-angular[f.edges[:,0]]
        diff = p[f.edges[:,1]]-p[f.edges[:,0]]
        edge = 1000*np.sum(diff*dv,axis=1)/np.linalg.norm(diff,axis=1)
        t = p[f.faces]
        cross = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        normal = cross/np.linalg.norm(cross,axis=1)[:,None]
        darea = sum(np.sum(angular[f.faces[:,i]]*np.cross(t[:,(i+1)%3]-t[:,(i+2)%3],normal),axis=1)
                    for i in range(3))*1000/np.sqrt(f.area)
        geom = hstack((geom,coo_matrix(np.r_[-edge,edge,-darea][:,None])))
        w += 1
    I = eye(w,format='csr')
    z = lambda rows,cols: coo_matrix((rows,cols))
    matrix = vstack((hstack((jac,slack,z(len(rhs),w))),hstack((geom,z(len(grhs),nr+w))),
                     hstack((I,z(w,nr),-I)),hstack((-I,z(w,nr),-I)))).tocsr()
    lo = np.where(mobile,np.maximum.reduce([np.full_like(total_seed,-step_limit),-WEIGHT_LIMIT-total_seed,.00001-f.initial]),0.)
    hi = np.where(mobile,np.minimum.reduce([np.full_like(total_seed,step_limit),WEIGHT_LIMIT-total_seed,.99999-f.initial]),0.)
    linear = np.zeros(w)
    if joint is not None:
        lo,hi = np.r_[lo,-1.],np.r_[hi,1.]
        linear[-1] = .04  # Prefer less total swivel if clearance is equivalent.
    lhs = np.r_[rhs,grhs,np.zeros(2*w)]
    def solve(slack_bounds):
        return linprog(np.r_[linear,np.ones(nr),np.full(w,.03)],A_ub=matrix,b_ub=lhs,
                       bounds=list(zip(lo,hi))+[slack_bounds]*nr+[(0,None)]*w,method='highs')
    strict = solve((0,0)) if joint is not None else None
    result = strict if strict is not None and strict.success else solve((0,None))
    detail = dict(plane_policy=kind,mobile_welds=int(mobile.sum()),reachable_pairs=len(pairs),
        protected_initially_separated=int((~raw).sum()),piercing_constraints=nr,lp_status=result.message)
    if strict is not None:
        detail.update(strict_linear_clearance_feasible=bool(strict.success),strict_solver_message=strict.message,
                      starting_angle_deg=angle,local_angle_trust_deg=1.,local_weight_trust=step_limit)
    if not result.success:
        return np.zeros(w),detail
    proposal = result.x[:w]
    # Nonlinear area and upper edge checks govern the actual step. Fractions
    # are a bounded line search on one direction, never independently fitted poses.
    choices = []
    tested = []
    original_raw = as_set(s.pairs[s.proper])
    original_deep = as_set(s.pairs[s.margin])
    for fraction in (1.,.75,.5,.25,.125):
        offset = total_seed+fraction*proposal[:len(f.ids)]
        degrees = angle+(fraction*proposal[-1] if joint is not None else 0.)
        points = s.points(degrees,offset) if joint is not None else f.points(offset)
        elbow = measure_deformation(points,s.study.transition)
        lower = measure_deformation(points,s.study.grip.study.prepared['forearm'])
        r,d = hits(points,s.tri,s.pairs)
        entered_raw,entered_deep = as_set(r)-original_raw,as_set(d)-original_deep
        depth = crossing_depth(points,s.tri,r)
        peak = float(depth.max(initial=0))
        passed = elbow['passed'] and lower['passed'] and not entered_raw and not entered_deep
        tested.append(dict(fraction=fraction,raw=len(r),qualified=len(d),new_raw=len(entered_raw),
            new_qualified=len(entered_deep),elbow=elbow,forearm=lower,worst_straddle_m=peak,admissible=passed))
        choices.append(((not passed,len(d),len(r),peak,-fraction),offset))
    score,offset = min(choices,key=lambda v:v[0])
    detail.update(steps=tested,chosen_fraction=-score[-1],admissible=not score[0],slack_sum_mm=float(result.x[w:w+nr].sum()),
        max_weight_change=float(abs(offset).max()),weld_ids=f.ids.tolist(),lower_before=s.field.initial.tolist(),
        lower_after=(s.field.initial+offset).tolist())
    if joint is not None:
        detail['degrees'] = float(angle-score[-1]*proposal[-1])
    return offset,detail


def run_weights(folder,s,kind,ident):
    if (folder/(ident+'.glb')).exists():
        raise FileExistsError('Use a fresh trial')
    offset,detail = fit(s,kind)
    if not np.any(offset):
        write_json(folder/(ident+'-infeasible.json'),detail)
        print(detail['lp_status'],flush=True)
        return
    case = export_weights(s.field,offset,s.seed,folder/(ident+'.glb'))
    np.testing.assert_allclose(case['posed'],s.points(0,offset),atol=3e-7,rtol=0)
    exact_record(s,case,ident,folder,detail)


def run_joint(folder,s):
    if (folder/'joint.glb').exists():
        raise FileExistsError('Use a fresh joint trial')
    b,c = [read(folder/(name+'-measurement.json')) for name in ('placement','weights')]
    if not all(row['geometry']['elbow_deformation']['passed'] and not row['expanded']['raw_entered']
               and not row['expanded']['margin_entered'] for row in (b,c)):
        raise ValueError('Individual calibration regressed')
    if b['expanded']['torso_raw'] or c['expanded']['crease_raw']>=int((s.proper & ~s.torso_face[s.pairs].any(axis=1)).sum()):
        raise ValueError('Separate trials did not clear or improve their target interfaces')
    seed_offset = np.array(c['detail']['lower_after'])-s.field.initial
    offset,detail = fit(s,'ordered',joint=(b['detail']['degrees'],seed_offset))
    if 'degrees' not in detail:
        write_json(folder/'joint-infeasible.json',detail)
        return
    with TemporaryDirectory(dir=folder) as tmp:
        placed = place(s,detail['degrees'],Path(tmp)/'placed.glb')
        case = export_weights(s.field,offset,placed,folder/'joint.glb')
    np.testing.assert_allclose(case['posed'],s.points(detail['degrees'],offset),rtol=0,atol=3e-7)
    exact_record(s,case,'joint',folder,detail)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    parser.add_argument('--policy',choices=('ordered','nearest','joint'),default='ordered')
    args = parser.parse_args()
    if args.policy=='joint':
        run_joint(output_path(args.run),SurfaceField())
    else:
        run_weights(output_path(args.run),SurfaceField(),args.policy,'weights' if args.policy=='ordered' else 'nearest')
