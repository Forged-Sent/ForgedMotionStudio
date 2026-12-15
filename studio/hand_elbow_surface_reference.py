"""Compare scalar reweighting and one extra local corrective direction in the same linear clearance model."""

import argparse
from copy import copy

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, hstack, vstack
from scipy.spatial.transform import Rotation

from hand_contact_alignment import case_data
from hand_cycle_validate import measure_deformation
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_surface import DEFAULT, WEIGHT_LIMIT, SurfaceField, as_set, candidate_pairs, output_path, paired_gaps, read
from hand_elbow_surface_trial import hits
from hand_elbow_surface_weights import geometry_rows, nearest_axis, support, supporting_rows
from hand_elbow_weights import separating_axes
from hand_index_feasibility import write_json


def probe(folder,s):
    row = read(folder/'joint-measurement.json')
    p = case_data(folder/'joint.glb')['posed']
    original = s.field
    f = copy(original)
    d = row['detail']
    shift = np.array(d['lower_after'])-original.initial
    rotation = Rotation.from_rotvec(np.deg2rad(d['degrees'])*s.axis)
    f.base,f.delta = p,rotation.apply(original.delta)
    mobile = support(s)
    enabled = np.r_[mobile,False][f.index]
    # Area-weighted welded surface normals. Remove the existing weight-line
    # component so the added coordinate tests an independent displacement.
    tri = p[s.tri]
    face_n = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals = np.zeros((int(s.weld.max())+1,3))
    for i in range(3):
        np.add.at(normals,s.weld[s.tri[:,i]],face_n)
    axis = f.delta/np.maximum(np.linalg.norm(f.delta,axis=1)[:,None],1e-30)
    normal = normals[s.weld]
    normal = normal-np.sum(normal*axis,axis=1)[:,None]*axis
    second = copy(f)
    second.delta = .0015*normal/np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-20)*enabled[:,None]
    bound = (np.linalg.norm(f.delta,axis=1)*.05+.0015)*enabled
    extent = np.repeat((bound+.00015)[:,None],3,axis=1)
    pairs = candidate_pairs(p,s.tri,s.weld,extent,extent,enabled[s.tri],np.zeros(len(tri),bool))
    raw,deep = crossing_flags(p,s.tri,pairs)
    reach = bound[s.tri].max(axis=1)
    keep = paired_gaps(p,s.tri,pairs,raw)<=reach[pairs].sum(axis=1)+.0003
    pairs,raw,deep = pairs[keep],raw[keep],deep[keep]
    if int(raw.sum())!=len(row['expanded']['raw']):
        raise ValueError('Counterfactual omits a remaining crossing')
    left,right = s.tri[pairs[:,0]],s.tri[pairs[:,1]]
    gap,axes = separating_axes(p[left],p[right])
    flat = (~raw)&(gap<1e-9)
    if flat.any():
        axes[flat] = nearest_axis(p[left[flat]],p[right[flat]])
    old_pairs,rest_axes = original.planes(pairs[raw])
    lut = dict(zip(map(tuple,old_pairs),rotation.apply(rest_axes)))
    for i in np.flatnonzero(raw):
        axes[i] = lut.get(tuple(pairs[i]),axes[i])
    la,rb = np.einsum('nvc,nc->nv',p[left],axes)*1000,np.einsum('nvc,nc->nv',p[right],axes)*1000
    gap = rb.min(axis=1)-la.max(axis=1)
    target = np.where(raw,.12,np.minimum(.12,np.maximum(0.,gap)*.5))
    rhs = (rb[:,None,:]-la[:,:,None]-target[:,None,None]).ravel()
    l,r = np.broadcast_arrays(left[:,:,None],right[:,None,:])
    ids = np.column_stack((l.ravel(),r.ravel()))
    def columns(field):
        a = np.einsum('nvc,nc->nv',field.delta[left],axes)*1000
        b = np.einsum('nvc,nc->nv',field.delta[right],axes)*1000
        va,vb = np.broadcast_arrays(a[:,:,None],-b[:,None,:])
        jac = supporting_rows(field,ids,np.column_stack((va.ravel(),vb.ravel())))
        geo,limits = geometry_rows(field,p)
        return vstack((jac,geo)).tocsr()[:,mobile],limits
    weight,limits = columns(f)
    extra,_ = columns(second)
    rhs = np.r_[rhs,limits]
    extra_slack = coo_matrix(np.r_[-np.repeat(raw,9).astype(float),np.zeros(len(limits))][:,None])
    lo = np.maximum.reduce([np.full_like(shift,-.05),-WEIGHT_LIMIT-shift,.00001-original.initial-shift])
    hi = np.minimum.reduce([np.full_like(shift,.05),WEIGHT_LIMIT-shift,.99999-original.initial-shift])
    width = int(mobile.sum())
    rows = {}
    for augmented in (False,True):
        base = hstack((weight,extra)) if augmented else weight
        matrix = hstack((base,extra_slack)).tocsr()
        bounds = list(zip(lo[mobile],hi[mobile]))+([(-1.,1.)]*width if augmented else [])+[(0,None)]
        # The optimum is an achievable bound on fixed plane residuals in this
        # linear model, not a collision count and not an authored reference.
        solution = linprog(np.r_[np.zeros(base.shape[1]),1.],A_ub=matrix,b_ub=rhs,bounds=bounds,method='highs')
        if not solution.success:
            raise ValueError(solution.message)
        w = np.zeros(len(f.ids))
        w[mobile] = solution.x[:width]
        trial = p+f.delta*np.r_[w,0.][f.index,None]
        if augmented:
            n = np.zeros_like(w)
            n[mobile] = solution.x[width:2*width]
            trial += second.delta*np.r_[n,0.][f.index,None]
        rr,dd = hits(trial,s.tri,pairs)
        rows['weight_and_cross_line_normal' if augmented else 'weight_only'] = dict(max_plane_deficit_mm=float(solution.x[-1]),
            raw=len(rr),qualified=len(dd),entering_raw=sorted(as_set(rr)-as_set(pairs[raw])),
            entering_qualified=sorted(as_set(dd)-as_set(pairs[deep])),
            elbow=measure_deformation(trial,s.study.transition),forearm=measure_deformation(trial,s.study.grip.study.prepared['forearm']))
    write_json(folder/'reference-space.json',dict(glb_sha256=row['glb_sha256'],movable_welds=width,
        nearby_pairs=len(pairs),proper_constraints=int(raw.sum()),max_extra_displacement_m=.0015,cases=rows,
        scope='Analytical fixed-wrist reference-space comparison. Same linearized strain/area inequalities and separating planes. Exact endpoint checks on proposed arrays. No GLB corrective or angle interpolation is approved by this probe.'))
    print(rows,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    probe(output_path(parser.parse_args().run),SurfaceField())
