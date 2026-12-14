"""Experimental upper shirt solve for the existing Counterbalance garment keys."""
import numpy as np
import athlete_garments as g
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import factorized
from athlete_tee_check import hinges


def transport(bind,faces,matrix,start,frames,neutral,operators):
    """Share the bind cut's tensile response in a transported upper panel."""
    x,y,z=bind.T
    neck=g.neckline(x,y,z)
    sleeve=np.maximum(.203-abs(x),.155-(.58*(abs(x)-.20)-.815*(y-1.386)))
    border=np.minimum(neck,sleeve)
    neckband=g.ramp((.105-neck)/.055)*g.ramp((1.0-abs(x)/.16)/.3)
    chest=g.ramp((y-1.145)/.055)*g.ramp((z-.051)/.055)*g.ramp((.18-abs(x))/.052)
    upper=g.ramp((y-1.315)/.065)*g.ramp((.28-abs(x))/.046)
    region=np.maximum.reduce([upper,chest,neckband])*g.ramp((border-.002)/.015)
    region[start:]=0
    ids=np.flatnonzero(region>0)
    if not len(ids):
        return np.zeros_like(frames)
    e=np.unique(np.sort(np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
    a,b=e[np.any(region[e]>0,axis=1)].T
    chord=neutral[b]-neutral[a]
    if not np.all(np.linalg.norm(chord,axis=1)>0):
        raise ValueError('Collapsed shirt edge')
    w=np.clip(.008/np.linalg.norm(chord,axis=1),.35,2.5)
    rows=np.tile(np.arange(len(a)),2)
    gradient=coo_matrix((np.r_[-w,w],(rows,np.r_[a,b])),shape=(len(a),len(bind))).tocsr()[:,ids]
    anchor=.6+((1-region[ids])/region[ids])**2
    solve=factorized((gradient.T@gradient+diags(anchor)).tocsc())
    result=np.zeros_like(frames)
    for i,(frame,op) in enumerate(zip(frames,operators,strict=True)):
        # Use a smoothly varying material frame. Fit its edge vectors and
        # resist drift toward the body with a screened Poisson solve.
        field=g.smooth(matrix,op[:,:3,:3].reshape(len(bind),9),6).reshape(-1,3,3)
        u,_,v=np.linalg.svd(field,full_matrices=False)
        rotation=u@v
        target=np.einsum('nij,nj->ni',.5*(rotation[a]+rotation[b]),chord)
        error=target-(frame[b]-frame[a])
        result[i,ids]=solve(gradient.T@(error*w[:,None]))
    return result


def share_tension(bind, faces, matrix, start, original, fitted):
    """Unload the posterior arm seam against both standing cuts."""
    x,y,z = bind.T
    pocket = g.ramp((.068-abs(abs(x)-.197))/.028)*g.ramp((.061-abs(y-1.329))/.027)
    back = pocket*g.ramp((-.030-z)/.018)*g.ramp((y-1.312)/.014)
    back[start:] = 0
    edges = np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)])
    edges = np.unique(np.sort(edges,axis=1),axis=0)
    u,v = edges[np.any(back[edges]>0,axis=1)].T
    fixed = np.linalg.norm(original[0,u]-original[0,v],axis=1)
    own = np.linalg.norm(fitted[0,u]-fitted[0,v],axis=1)
    # An edge cannot earn a larger allowance by changing the standing shirt.
    # This is a soft target. Measure actual peaks between keys after export.
    target = np.minimum(fixed,own)*1.64
    if not np.all(np.isfinite(target) & (target>0)):
        raise ValueError('Invalid standing underarm edge')
    degree = np.bincount(np.r_[u,v],minlength=len(bind))
    for q in fitted[1:]:
        base = q.copy()
        for _ in range(60):
            d = q[v]-q[u]
            length = np.linalg.norm(d,axis=1)
            active = length>target
            if not active.any():
                break
            a,b = u[active],v[active]
            pull = d[active]*(1-target[active]/length[active])[:,None]
            delta = np.zeros_like(q)
            np.add.at(delta,a,pull)
            np.add.at(delta,b,-pull)
            count = np.bincount(np.r_[a,b],minlength=len(bind))
            delta *= (.65/np.maximum(1,count+.1*degree))[:,None]
            shift = q-base
            delta += .018*(matrix@shift-shift)
            q += back[:,None]*g.smooth(matrix,delta,1,.32)


def bridge_fold(bind, faces, start, fitted):
    """Lift concave ridges only. Do not contract both walls of a narrow fold."""
    x,y,z = bind.T
    left,right,pair = hinges(faces)
    u,v = pair.T
    crease = (g.ramp((.042-abs(abs(x)-.199))/.020) * g.ramp((.043-abs(y-1.302))/.023)
              * g.ramp((.042-abs(z-.003))/.014))
    crease[start:] = 0
    for q in fitted:
        a,b,c = q[faces].transpose(1,0,2)
        normal = np.cross(b-a,c-a)
        area = np.linalg.norm(normal,axis=1)
        if not np.all(np.isfinite(area) & (area>0)):
            raise ValueError('Invalid shirt face')
        normal /= area[:,None]
        length = np.linalg.norm(q[u]-q[v],axis=1)
        height = np.minimum(area[left],area[right])/length
        # A concave neighbour lies in front of the first face. Limit its
        # rise to a quarter of the smaller altitude and 0.76 mm absolute.
        inward = np.einsum('ij,ij->i',q[faces[right]].mean(1)-q[u],normal[left])>0
        dot = np.einsum('ij,ij->i',normal[left],normal[right])
        lift = np.minimum(.00076,.25*height)*g.ramp(-dot/.55)*inward
        amount = np.zeros(len(bind))
        np.maximum.at(amount,u,lift)
        np.maximum.at(amount,v,lift)
        q += (amount*crease)[:,None]*g.fold_clearance(q,faces)


def support_shirt(bind, faces, matrix, start, frames, neutral, operators):
    """Return posed displacements for the outer shell, leaving sewn trim fixed."""
    trial = frames+transport(bind,faces,matrix,start,frames,neutral,operators)
    bridge_fold(bind,faces,start,trial)
    share_tension(bind,faces,matrix,start,frames,trial)
    delta = trial-frames
    if not np.all(np.linalg.norm(delta,axis=-1)<.010) or np.any(delta[:,start:]):
        raise ValueError('Changed trim or excessive upper panel movement')
    return delta
