"""Bounded offline local collision projection feasibility, never a physics engine."""
import numpy as np
from scipy.spatial import cKDTree
from head_support_validate import segment_triangle_hits


def pairs(p,faces):
    tri=p[faces];centres=tri.mean(axis=1);radius=np.linalg.norm(tri-centres[:,None],axis=2).max(axis=1)
    pairs=cKDTree(centres).query_pairs(2*radius.max(),output_type='ndarray')
    if not len(pairs):return pairs
    a,b=pairs.T;lo,hi=tri.min(axis=1),tri.max(axis=1)
    keep=np.all(np.maximum(lo[a],lo[b])<=np.minimum(hi[a],hi[b])+1e-12,axis=1)&~np.any(faces[a,:,None]==faces[b,None,:],axis=(1,2))
    pairs=pairs[keep];out=[]
    for start in range(0,len(pairs),8192):
        chunk=pairs[start:start+8192];left=tri[chunk[:,0]];right=tri[chunk[:,1]];hit=np.zeros(len(chunk),bool)
        for k in range(3):
            for x,y in ((left,right),(right,left)):hit|=segment_triangle_hits(x[:,k],x[:,(k+1)%3],y,proper=True)[0]
        out.extend(chunk[hit].tolist())
    return np.array(out,dtype=int).reshape(-1,2)


def project(data,posed,selection,iterations=16):
    rest=data['attributes']['POSITION'];_,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);count=np.bincount(weld)
    p=np.column_stack([np.bincount(weld,weights=posed[:,k])/count for k in range(3)])
    movable=np.bincount(weld,weights=selection)/count>.999
    tri=weld[data['tri']];tri=tri[np.all(movable[tri],axis=1)]
    original=p.copy();history=[]
    for _ in range(iterations):
        contacts=pairs(p,tri);history.append(len(contacts))
        if not len(contacts):break
        for a,b in contacts:
            ia,ib=tri[a],tri[b];x,y=p[ia],p[ib]
            na=np.cross(x[1]-x[0],x[2]-x[0]);nb=np.cross(y[1]-y[0],y[2]-y[0]);na/=max(np.linalg.norm(na),1e-12);nb/=max(np.linalg.norm(nb),1e-12)
            direction=na-nb
            if np.linalg.norm(direction)<.1:direction=x.mean(axis=0)-y.mean(axis=0)
            direction/=max(np.linalg.norm(direction),1e-12)
            if np.dot(x.mean(axis=0)-y.mean(axis=0),direction)<0:direction*=-1
            gap=(x@direction).min()-(y@direction).max()
            if gap<.00005:
                correction=direction*min((.00005-gap)/2,.0004)
                p[ia]+=correction;p[ib]-=correction
    result=posed.copy();result[selection]=p[weld[selection]]
    return result,dict(crossing_history=history,remaining_pairs=len(pairs(p,tri)),maximum_displacement_m=float(np.linalg.norm(p-original,axis=1).max()),scope='Local triangle-plane separation; may create strain/contour defects. Not approved.')
