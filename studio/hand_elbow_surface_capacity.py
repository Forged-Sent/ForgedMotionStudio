"""Check what the existing scalar weights can certify on the remaining crease pairs."""

import argparse
from itertools import product

import numpy as np
from scipy.spatial.transform import Rotation

from hand_contact_alignment import case_data
from hand_elbow_surface import DEFAULT, WEIGHT_LIMIT, SurfaceField, output_path, read
from hand_elbow_surface_weights import support
from hand_elbow_weights import separating_axes
from hand_index_feasibility import write_json


def orient(a,b,c,d):
    return np.sum(np.cross(b-a,c-a)*(d-a),axis=-1)


def certified_piercing(low,high):
    """Prove edge/triangle piercing throughout an independent five-vertex line box.

    Each oriented volume is affine in each independent vertex. Strict signs at
    the box corners therefore hold on the complete box, including welded subsets.
    This certifies intersection, not the metric 0.1 mm crossing depth.
    """
    corners = np.array(list(product((0,1),repeat=5)),dtype=bool)
    a,b,c,u,v = np.where(corners[:,:,None],high,low).transpose(1,0,2)
    signs = np.stack((orient(a,b,c,u),orient(a,b,c,v),orient(u,v,a,b),orient(u,v,b,c),orient(u,v,c,a)))
    tol = 1e-14
    direction = np.where(signs.min(axis=1)>tol,1,np.where(signs.max(axis=1)<-tol,-1,0))
    return bool(direction[0]*direction[1]==-1 and abs(direction[2:].sum())==3)


def capacity(folder,s):
    row = read(folder/'joint-measurement.json')
    case = case_data(folder/'joint.glb')
    f = s.field
    angle = row['detail']['degrees']
    offset = np.array(row['detail']['lower_after'])-f.initial
    rot = Rotation.from_rotvec(np.deg2rad(angle)*s.axis)
    delta = rot.apply(f.delta)
    moving = support(s)
    lo = np.where(moving,np.maximum(-WEIGHT_LIMIT,.00001-f.initial)-offset,0.)
    hi = np.where(moving,np.minimum(WEIGHT_LIMIT,.99999-f.initial)-offset,0.)
    p = case['posed']
    low = p+np.r_[lo,0.][f.index,None]*delta
    high = p+np.r_[hi,0.][f.index,None]*delta
    pairs = np.array(row['expanded']['raw'],dtype=int)
    if not (s.rigid|f.active)[s.tri[pairs]].all():
        raise ValueError('Capacity proof assumes both crease sheets share the same rigid swivel')
    results = []
    # Recover the two tested choices of side, without assuming either normal
    # proves that no possible triangle-separating direction exists.
    ordered,n = f.planes(pairs)
    order_map = dict(zip(map(tuple,ordered),rot.apply(n)))
    _,nearest = separating_axes(p[s.tri[pairs[:,0]]],p[s.tri[pairs[:,1]]])
    for idx,pair in enumerate(pairs):
        left,right = s.tri[pair]
        proof = []
        for a,b in ((left,right),(right,left)):
            for j in range(3):
                ids = np.r_[a,b[j],b[(j+1)%3]]
                if certified_piercing(low[ids],high[ids]):
                    proof.append(ids.tolist())
        bounds = {}
        for label,axis in (('rest_ordered',order_map.get(tuple(pair))),('nearest',nearest[idx])):
            if axis is None:
                continue
            # Optimistic bound: allow each corner to choose its favorable
            # endpoint independently and ignore every strain/neighbor constraint.
            l = np.minimum(low[left]@axis,high[left]@axis).max()
            r = np.maximum(low[right]@axis,high[right]@axis).min()
            bounds[label] = float(r-l)
        results.append(dict(faces=pair.tolist(),optimistic_plane_gap_m=bounds,certified_edges=proof))
    write_json(folder/'representation.json',dict(glb_sha256=row['glb_sha256'],weight_trust=WEIGHT_LIMIT,
        pairs=results,unavoidable_raw_pairs=sum(bool(r['certified_edges']) for r in results),
        impossible_ordered_planes=sum(r['optimistic_plane_gap_m'].get('rest_ordered',1)<0 for r in results),
        impossible_nearest_planes=sum(r['optimistic_plane_gap_m']['nearest']<0 for r in results),
        scope='All named variable weights inside their full +/-0.12 trust interval around the previous combined field. Every other weight is frozen. An extra common arm swivel does not change intersection between these sheets. Plane bounds alone do not prove triangle intersection.'))
    print('Certified invariant piercings:',sum(bool(r['certified_edges']) for r in results),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    capacity(output_path(parser.parse_args().run),SurfaceField())
