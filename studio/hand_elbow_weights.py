"""Fit the existing two elbow weights to welded edge and fold constraints offline."""

import numpy as np
from scipy.optimize import linprog, minimize
from scipy.sparse import coo_matrix, eye, hstack, vstack
from scipy.spatial.transform import Rotation

from hand_elbow_diagnostics import UPPER, crossing_flags
from hand_elbow_recovery import local_skin_support
from hand_grip_transport import ELBOW
from hand_index_pad_corrective import unique_edges
from head_support_validate import box_pairs


def separating_axes(a,b):
    """Signed separating axes for pairs of disjoint triangles, in the same frame."""
    ea,eb = np.roll(a,-1,axis=1)-a,np.roll(b,-1,axis=1)-b
    candidates = np.concatenate((np.cross(ea[:,0],ea[:,1])[:,None],np.cross(eb[:,0],eb[:,1])[:,None],
        np.cross(ea[:,:,None],eb[:,None,:]).reshape(-1,9,3)),axis=1)
    norm = np.linalg.norm(candidates,axis=2)
    candidates /= np.maximum(norm[:,:,None],1e-30)
    pa,pb = np.einsum('nvc,nkc->nkv',a,candidates),np.einsum('nvc,nkc->nkv',b,candidates)
    plus,minus = pb.min(axis=2)-pa.max(axis=2),pa.min(axis=2)-pb.max(axis=2)
    gaps = np.where(norm>1e-12,np.maximum(plus,minus),-np.inf)
    i = np.arange(len(a))
    k = gaps.argmax(axis=1)
    return gaps[i,k], candidates[i,k]*np.where(plus[i,k]>=minus[i,k],1.,-1.)[:,None]


class WeightField:
    """One scalar per exclusively two-bone weld, with every other position pinned."""
    def __init__(self,study):
        case,data = study.base,study.base['data']
        attrs = data['attributes']
        self.tri,self.weld = study.tri,study.grip.study.weld
        self.active = local_skin_support(study,data)
        self.raw = attrs['POSITION'].astype(float)
        self.base = case['posed']
        slots = [data['names'].index(n) for n in (UPPER,ELBOW)]
        self.slots = slots
        j,w = attrs['JOINTS_0'],attrs['WEIGHTS_0']
        self.w = np.sum((j==slots[1])*w,axis=1)
        self.operators = [case['world'][data['joints'][k]]@data['ibm'][k] for k in slots]
        self.pivot = np.linalg.inv(data['ibm'][slots[1]])[:3,3]
        self.delta = np.c_[self.raw,np.ones(len(j))]@(self.operators[1]-self.operators[0])[:3].T
        self.delta[~self.active] = 0.
        self.ids,first = np.unique(self.weld[self.active],return_index=True)
        self.initial = self.w[self.active][first].astype(float)
        self.index = np.full(len(j),len(self.ids))
        self.index[self.active] = np.searchsorted(self.ids,self.weld[self.active])
        np.testing.assert_array_equal(self.w[self.active],self.initial[self.index[self.active]])
        self.faces = self.tri[self.active[self.tri].any(axis=1)]
        self.edges = unique_edges(self.faces)
        self.length = np.linalg.norm(np.diff(self.raw[self.edges],axis=1)[:,0],axis=1)
        keep = self.length>=.0005
        self.edges,self.length = self.edges[keep],self.length[keep]
        t = self.raw[self.faces]
        self.area = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
        keep = self.area>2e-12
        self.faces,self.area = self.faces[keep],self.area[keep]
        self.pair_skin = ((w==0.)|np.isin(j,slots)).all(axis=1)
        self.pool = np.flatnonzero(self.pair_skin[self.tri].all(axis=1))
        self.s = np.flatnonzero(self.active[self.tri].any(axis=1) & self.pair_skin[self.tri].all(axis=1))

    def points(self,offset):
        return self.base+self.delta*np.r_[offset,0.][self.index,None]

    def local_pairs(self,points):
        t = points[self.tri]
        i,j = box_pairs(t[self.s],t[self.pool]).T
        pairs = np.unique(np.sort(np.column_stack((self.s[i],self.pool[j])),axis=1),axis=0)
        a,b = (self.weld[self.tri[pairs[:,i]]] for i in (0,1))
        pairs = pairs[~np.any(a[:,:,None]==b[:,None,:],axis=(1,2))]
        _,hits = crossing_flags(points,self.tri,pairs)
        return pairs[hits]

    def planes(self,pairs):
        """Use the last separated bend sample to choose which sheet belongs on each side."""
        A,B = self.operators
        relative = Rotation.from_matrix(np.linalg.solve(A[:3,:3],B[:3,:3])).as_rotvec()
        tris = self.tri[pairs]
        raw,w = self.raw[tris],self.w[tris]
        normals = np.zeros((len(pairs),3))
        valid = np.zeros(len(pairs),dtype=bool)
        for step in np.arange(20)/20:
            rot = Rotation.from_rotvec(relative*step)
            rotated = (raw-self.pivot)@rot.as_matrix().T+self.pivot
            partial = raw+w[...,None]*(rotated-raw)
            gap,n = separating_axes(partial[:,0],partial[:,1])
            clear = gap>1e-7
            rotation = Rotation.from_rotvec(w.mean(axis=(1,2))[:,None]*(1-step)*relative)
            normals[clear] = rotation.apply(n)[clear]@A[:3,:3].T
            valid |= clear
        return pairs[valid],normals[valid]/np.linalg.norm(normals[valid],axis=1)[:,None]

    def fit(self,observe=None):
        # Active-set refinement only adds newly detected fold constraints.
        # All three rounds use identical bounds, residuals and protected anchors.
        offset = np.zeros(len(self.ids))
        seen,history = set(),[]
        for _ in range(3):
            collisions = set(map(tuple,self.local_pairs(self.points(offset)).tolist()))
            if not collisions-seen:
                break
            seen |= collisions
            pairs,normals = self.planes(np.asarray(sorted(seen),dtype=int))
            bounds = list(zip(np.maximum(-.35,.0001-self.initial),np.minimum(.35,.9999-self.initial)))
            result = minimize(self.energy,offset,args=(pairs,normals),jac=True,method='L-BFGS-B',bounds=bounds,
                options={'maxiter':250,'ftol':1e-12,'gtol':1e-7,'maxcor':12})
            offset = result.x
            if not np.isfinite(offset).all() or not np.isfinite(result.fun):
                raise ValueError('Nonfinite constrained fit')
            history.append(dict(constraints=len(pairs),observed=len(collisions),iterations=result.nit,
                                objective=float(result.fun),optimizer_message=str(result.message)))
            if observe is not None:
                observe(len(history),offset.copy())
        return offset,dict(fit_history=history,final_local_crossings=len(self.local_pairs(self.points(offset))),
            fitted_welds=len(offset),active_vertices=int(self.active.sum()),maximum_weight_change=float(abs(offset).max()))

    def energy(self,offset,pairs,normals):
        # Coordinates are millimetres for the optimizer. The hard gates use metres.
        # Evaluate only the incident region and collision witnesses here.
        off = np.r_[offset,0.]
        def xyz(ids):
            return (self.base[ids]+self.delta[ids]*off[self.index[ids],None])*1000
        grad = np.zeros(len(off))
        def accumulate(ids,force):
            value = np.einsum('...k,...k->...',force,self.delta[ids])*1000
            grad[:] += np.bincount(self.index[ids].ravel(),weights=value.ravel(),minlength=len(off))
        # Weak regularizers choose among weights with similar geometric residuals.
        cost = .01*float(offset@offset)
        grad[:-1] = .02*offset
        a,b = self.edges.T
        shift = off[self.index[b]]-off[self.index[a]]
        cost += .03*float(shift@shift)
        np.add.at(grad,self.index[a],-.06*shift)
        np.add.at(grad,self.index[b],.06*shift)
        v = xyz(b)-xyz(a)
        length = np.maximum(np.linalg.norm(v,axis=1),1e-12)
        r = length-np.clip(length,530*self.length,1950*self.length)
        cost += float(r@r)
        force = (2*r/length)[:,None]*v
        accumulate(a,-force)
        accumulate(b,force)
        t = xyz(self.faces)
        normal = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        area = np.maximum(np.linalg.norm(normal,axis=1),1e-12)
        scale = np.sqrt(self.area)*1000
        r = np.minimum(0.,(area-.13*scale**2)/scale)
        cost += float(r@r)
        for i in range(3):
            v = t[:,(i+1)%3]-t[:,(i+2)%3]
            accumulate(self.faces[:,i],(2*r/(scale*area))[:,None]*np.cross(v,normal))
        left,right = self.tri[pairs[:,0]],self.tri[pairs[:,1]]
        left_p = np.einsum('nvc,nc->nv',xyz(left),normals)
        right_p = np.einsum('nvc,nc->nv',xyz(right),normals)
        r = np.minimum(0.,right_p[:,None,:]-left_p[:,:,None]-.2)
        cost += float(np.sum(r*r))
        accumulate(left,-2*r.sum(axis=2)[:,:,None]*normals[:,None,:])
        accumulate(right,2*r.sum(axis=1)[:,:,None]*normals[:,None,:])
        return cost,grad[:-1]

    def project_strain(self,seed):
        """Minimal L1 weight displacement into the edge corridor, rechecking curvature."""
        offset = seed.copy()
        size = len(offset)
        identity = eye(size,format='csr')
        steps = []
        for _ in range(4):
            p = self.points(offset)
            a,b = self.edges.T
            v = p[b]-p[a]
            length = np.linalg.norm(v,axis=1)
            ratios = length/self.length
            steps.append(dict(minimum=float(ratios.min()),maximum=float(ratios.max())))
            if ratios.min()>=.5 and ratios.max()<=2.:
                break
            unit = v/np.maximum(length[:,None],1e-12)
            row = np.tile(np.arange(len(a)),2)
            col = np.r_[self.index[a],self.index[b]]
            values = np.r_[-np.sum(unit*self.delta[a],axis=1),np.sum(unit*self.delta[b],axis=1)]
            jac = coo_matrix((1000*values,(row,col)),shape=(len(a),size+1)).tocsr()[:,:size]
            limits = vstack((jac,-jac))
            matrix = vstack((hstack((limits,coo_matrix(limits.shape))),
                hstack((identity,-identity)),hstack((-identity,-identity)))).tocsr()
            rhs = np.r_[1000*(1.99*self.length-length),1000*(length-.505*self.length),np.zeros(2*size)]
            bounds = list(zip(np.maximum(-.35,.0001-self.initial)-offset,
                              np.minimum(.35,.9999-self.initial)-offset))
            result = linprog(np.r_[np.zeros(size),np.ones(size)],A_ub=matrix,b_ub=rhs,
                             bounds=bounds+[(0.,None)]*size,method='highs')
            if not result.success:
                return offset,dict(edge_projection=steps,termination=result.message)
            offset += result.x[:size]
        return offset,dict(edge_projection=steps,projection_changed_welds=int(np.sum(abs(offset-seed)>1e-9)))
