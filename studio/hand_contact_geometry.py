"""Actual triangle-surface closest witnesses; no nominal contact markers.

All coordinates are in the supplied common frame, in metres. Returned normals
are unit face-winding normals, not inferred outward normals or contact forces.
The candidate features match head_support_validate.surface_gap: vertex/face,
edge/edge and edge/face piercing. Its conservative AABB broad phase is reused.
"""
import numpy as np

from head_support_validate import box_pairs


def _surface(value):
    triangles=np.asarray(value,dtype=float)
    if triangles.ndim!=3 or triangles.shape[1:]!=(3,3) or not len(triangles) or not np.isfinite(triangles).all():
        raise ValueError('Expected nonempty finite (faces,3,3) triangle surface')
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    lengths=np.linalg.norm(normals,axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths==0):
        raise ValueError('Degenerate triangles cannot supply contact normals')
    return triangles,normals/lengths[:,None]


def _point_triangle(point,triangle):
    """Closest points on corresponding nondegenerate triangles."""
    a,b,c=triangle[:,0],triangle[:,1],triangle[:,2]
    e0,e1=b-a,c-a;normal=np.cross(e0,e1);norm2=np.sum(normal*normal,axis=1)
    projected=point-(np.sum((point-a)*normal,axis=1)/norm2)[:,None]*normal
    # Cross-product barycentrics avoid the Gram determinant's cancellation.
    u=np.sum(np.cross(projected-a,e1)*normal,axis=1)/norm2
    v=np.sum(np.cross(e0,projected-a)*normal,axis=1)/norm2
    inside=(u>=0)&(v>=0)&(u+v<=1)
    result=a.copy();best=np.full(len(point),np.inf)
    for start,end in ((a,b),(b,c),(c,a)):
        edge=end-start;t=np.clip(np.sum((point-start)*edge,axis=1)/np.sum(edge*edge,axis=1),0,1)
        candidate=start+t[:,None]*edge;distance=np.sum((point-candidate)**2,axis=1)
        update=distance<best;result[update]=candidate[update];best[update]=distance[update]
    result[inside]=projected[inside]
    return result


def _segments(a,b,c,d):
    """Closest witnesses on corresponding finite segments, including parallel."""
    u,v,w=b-a,d-c,a-c
    aa=np.sum(u*u,axis=1);bb=np.sum(u*v,axis=1);cc=np.sum(v*v,axis=1)
    dd=np.sum(u*w,axis=1);ee=np.sum(v*w,axis=1)
    # |u cross v|² is more stable than aa*cc-bb² for near parallel edges.
    den=np.sum(np.cross(u,v)**2,axis=1);s=np.zeros(len(a));t=s.copy()
    nonparallel=den>0
    np.divide(bb*ee-cc*dd,den,out=s,where=nonparallel)
    np.divide(aa*ee-bb*dd,den,out=t,where=nonparallel)
    interior=nonparallel&(s>=0)&(s<=1)&(t>=0)&(t<=1)
    left=a.copy();right=c.copy();best=np.full(len(a),np.inf)
    for point,start,edge,length,swap in ((a,c,v,cc,False),(b,c,v,cc,False),(c,a,u,aa,True),(d,a,u,aa,True)):
        fraction=np.clip(np.sum((point-start)*edge,axis=1)/length,0,1)
        projected=start+fraction[:,None]*edge
        p,q=(projected,point) if swap else (point,projected)
        distance=np.sum((p-q)**2,axis=1);update=distance<best
        left[update]=p[update];right[update]=q[update];best[update]=distance[update]
    p=a+s[:,None]*u;q=c+t[:,None]*v;distance=np.sum((p-q)**2,axis=1)
    update=interior&(distance<best);left[update]=p[update];right[update]=q[update]
    return left,right


def _piercing(start,end,triangle):
    a,b,c=triangle[:,0],triangle[:,1],triangle[:,2]
    e0,e1=b-a,c-a;normal=np.cross(e0,e1);direction=end-start
    denominator=np.sum(direction*normal,axis=1);fraction=np.zeros(len(start))
    valid=denominator!=0
    np.divide(np.sum((a-start)*normal,axis=1),denominator,out=fraction,where=valid)
    point=start+fraction[:,None]*direction;norm2=np.sum(normal*normal,axis=1)
    u=np.sum(np.cross(point-a,e1)*normal,axis=1)/norm2
    v=np.sum(np.cross(e0,point-a)*normal,axis=1)/norm2
    hit=valid&(fraction>=0)&(fraction<=1)&(u>=0)&(v>=0)&(u+v<=1)
    return point,hit


def closest_surface(hand_triangles,equipment_triangles):
    """Minimum surface gap with witnesses and indices into the original arrays.

    Intersections return coincident witnesses and zero gap. This is an unsigned
    distance, not penetration depth; containment alone does not imply zero.
    Degenerate input faces are rejected, including faces outside the final pair.
    Closest witnesses need not be unique; the returned pair is deterministic.
    """
    hand,hand_normals=_surface(hand_triangles);equipment,equipment_normals=_surface(equipment_triangles)
    best=np.inf;winner=None
    def consider(left,right,hi,ei,valid=None):
        nonlocal best,winner
        distance=np.sum((left-right)**2,axis=1)
        if valid is not None:distance=np.where(valid,distance,np.inf)
        index=int(np.argmin(distance))
        if distance[index]<best:
            best=float(distance[index]);winner=(left[index].copy(),right[index].copy(),int(hi[index]),int(ei[index]))
    # A small distributed vertex sample supplies a valid upper bound; it does
    # not approximate the final result. Every closer AABB pair is examined.
    for index in np.unique(np.linspace(0,len(hand)-1,min(16,len(hand)),dtype=int)):
        point=np.broadcast_to(hand[index,0],(len(equipment),3))
        projected=_point_triangle(point,equipment)
        consider(point,projected,np.full(len(equipment),index),np.arange(len(equipment)))
    pairs=box_pairs(hand,equipment,np.sqrt(best))
    for start in range(0,len(pairs),2048):
        indices=pairs[start:start+2048];hi,ei=indices[:,0],indices[:,1]
        p,q=hand[hi],equipment[ei]
        for j in range(3):
            consider(p[:,j],_point_triangle(p[:,j],q),hi,ei)
            consider(_point_triangle(q[:,j],p),q[:,j],hi,ei)
            point,hit=_piercing(p[:,j],p[:,(j+1)%3],q);consider(point,point,hi,ei,hit)
            point,hit=_piercing(q[:,j],q[:,(j+1)%3],p);consider(point,point,hi,ei,hit)
            for k in range(3):
                left,right=_segments(p[:,j],p[:,(j+1)%3],q[:,k],q[:,(k+1)%3])
                consider(left,right,hi,ei)
        if best==0:break
    if winner is None or not np.isfinite(best):raise ValueError('No finite closest surface witness')
    left,right,hi,ei=winner
    return dict(gap_m=float(np.linalg.norm(left-right)),hand_point=left.tolist(),equipment_point=right.tolist(),
        hand_normal=hand_normals[hi].tolist(),equipment_normal=equipment_normals[ei].tolist(),
        hand_face_index=hi,equipment_face_index=ei)
