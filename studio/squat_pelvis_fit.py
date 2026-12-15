"""Fit a single bind-space skin against posed edge, hinge and contact constraints."""
import numpy as np
from scipy.sparse import coo_matrix, diags, eye, vstack
from scipy.sparse.linalg import spsolve

from hand_arm_lattice import fold_gradient
from hand_elbow_weights import separating_axes
from squat_pelvis_audit import prepare_shape


def skin_corners(data, world, slots, homogeneous):
    operators = np.asarray([world[n] for n in data['joints']]) @ data['ibm']
    return np.einsum('nsij,nj->nsi', operators[slots,:3,:], homogeneous)


def face_normals(points):
    a,b,c = points.transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    lengths = np.maximum(np.linalg.norm(cross,axis=1),1e-30)
    return cross/lengths[:,None], lengths


def angles(normals, hinges):
    a,b = normals[hinges[:,0]],normals[hinges[:,1]]
    return np.arctan2(np.linalg.norm(np.cross(a,b),axis=1),(a*b).sum(1))


class SkinFit:
    def __init__(self, data, clip, rest, first, weld, joints, seed, pairs):
        attrs = data['attributes']
        changed = ((attrs['JOINTS_0']!=joints)|(attrs['WEIGHTS_0']!=seed)).any(1)
        edges,self.length,faces,self.area,hinges = prepare_shape(data,first,weld,changed)
        hinge_faces,self.hinges = np.unique(hinges,return_inverse=True)
        self.hinges = self.hinges.reshape(-1,2)
        tri = data['tri']
        pairs = pairs[changed[tri[pairs]].any(axis=(1,2))]
        patch = np.unique(weld[np.r_[tri[hinge_faces].ravel(),tri[pairs].ravel(),edges.ravel(),tri[faces].ravel()]])
        lookup = np.full(len(first),-1)
        lookup[patch] = np.arange(len(patch))
        self.edges = lookup[weld[edges]]
        self.faces = lookup[weld[tri[faces]]]
        self.hinge_faces = lookup[weld[tri[hinge_faces]]]
        self.contacts = lookup[weld[tri[pairs]]]
        self.vertices = first[patch]
        self.weld_ids = patch
        self.homogeneous = np.c_[rest[patch],np.ones(len(patch))]
        self.slots = joints[self.vertices]
        self.seed = seed[self.vertices].astype(float)
        self.seed /= self.seed.sum(1,keepdims=True)
        # Mobile rows are sorted by descending weight. Treat the largest slot
        # as the remainder so every iterate represents a normalized glTF skin.
        self.free = (self.seed>1e-7) & changed[self.vertices,None]
        self.free[:,0] = False
        self.mobile = self.free.any(1)
        self.variables = np.full(self.free.shape,-1)
        self.variables[self.free] = np.arange(self.free.sum())
        self.initial = self.seed[self.free]
        self.data, self.clip = data,clip
        self.anchors = []
        self.extra = {}
        self.flat_brackets = None

    def weights(self,x):
        weights = self.seed.copy()
        weights[self.free] = x
        weights[self.mobile,0] = 1-weights[self.mobile,1:].sum(1)
        return weights

    def project(self,x):
        weights = self.weights(np.maximum(0,x))
        excess = weights[:,0]<0
        if excess.any():
            values = weights[excess,1:]
            sorted_values = np.sort(values,axis=1)[:,::-1]
            offsets = (np.cumsum(sorted_values,axis=1)-1)/np.arange(1,4)
            active = (sorted_values>offsets).sum(1)
            weights[excess,1:] = np.maximum(0,values-offsets[np.arange(len(values)),active-1,None])
        return weights[self.free]

    def pose(self,t):
        world = self.clip.world(t)
        attrs = self.data['attributes']
        before = skin_corners(self.data,world,attrs['JOINTS_0'][self.vertices],self.homogeneous)
        parent = np.einsum('ns,nsi->ni',attrs['WEIGHTS_0'][self.vertices],before)
        corners = skin_corners(self.data,world,self.slots,self.homogeneous)
        normals,_ = face_normals(parent[self.hinge_faces])
        return parent,corners,angles(normals,self.hinges)

    def add_anchor(self,t):
        parent,corners,parent_angles = self.pose(t)
        seed = np.einsum('ns,nsi->ni',self.seed,corners)
        a,b = seed[self.contacts[:,0]],seed[self.contacts[:,1]]
        gaps,axes = separating_axes(a,b)
        self.anchors.append((parent,corners,parent_angles+np.deg2rad(6),axes,np.clip(gaps*.5,0,.0015)))

    def flat_intervals(self,times):
        """Bracket a parent's zero fold when its two faces change bend direction.

        An unsigned dihedral can reach zero and rise again between samples.
        Require a near-flat candidate at BOTH ends of each such interval.
        A sign change near 180 degrees is a different event.
        """
        faces = self.hinge_faces[self.hinges]
        shared = (faces[:,0,:,None]==faces[:,1,None,:]).any(axis=2)
        edge = faces[:,0][shared].reshape(-1,2)
        signs,acute = [],[]
        for t in times:
            parent,_,bend = self.pose(t)
            normal,_ = face_normals(parent[self.hinge_faces])
            a,b = normal[self.hinges[:,0]],normal[self.hinges[:,1]]
            signs.append(np.einsum('ni,ni->n',np.cross(a,b),parent[edge[:,1]]-parent[edge[:,0]]))
            acute.append(bend<np.pi/2)
        signs,acute = np.array(signs),np.array(acute)
        events = (signs[:-1]*signs[1:]<=0) & acute[:-1] & acute[1:]
        result = np.zeros(signs.shape,dtype=bool)
        result[:-1] |= events
        result[1:] |= events
        return result

    def find_hinges(self,times,x):
        """Add each hinge's worst sampled excess. Keep previous cuts on later passes."""
        weights = self.weights(x)
        if self.flat_brackets is None:
            self.flat_brackets = self.flat_intervals(times)
        worst = np.full(len(self.hinges),np.deg2rad(8.))
        selected = {}
        for i,t in enumerate(times):
            _,corners,parent_angles = self.pose(t)
            parent_angles[self.flat_brackets[i]] = 0.
            points = np.einsum('ns,nsi->ni',weights,corners)
            normals,_ = face_normals(points[self.hinge_faces])
            change = angles(normals,self.hinges)-parent_angles
            for h in np.flatnonzero(change>worst):
                worst[h] = change[h]
                ids = self.hinge_faces[self.hinges[h]].ravel()
                selected[h] = ((i,h),ids,corners[ids],parent_angles[h]+np.deg2rad(5))
        for key,ids,corners,cap in selected.values():
            self.extra[key] = ids,corners,cap
        if self.extra:
            ids,corners,cap = zip(*self.extra.values())
            self.extra_data = np.array(ids),np.array(corners),np.array(cap)
        return len(selected),float(np.rad2deg(worst.max()))

    def evaluate(self,x,jacobian):
        weights = self.weights(x)
        parts,matrices = [],[]
        def append(residual,vertices,coefficients):
            parts.append(residual)
            if jacobian:
                columns = self.variables[vertices]
                active = columns>=0
                rows = np.broadcast_to(np.arange(len(residual))[:,None,None],columns.shape)
                matrices.append(coo_matrix((coefficients[active],(rows[active],columns[active])),
                                           shape=(len(residual),len(x))).tocsr())

        for parent,corners,cap,axes,clearance in self.anchors:
            points = np.einsum('ns,nsi->ni',weights,corners)
            operator = corners-corners[:,:1]
            def stencil(residual,ids,direction):
                ids = ids.reshape(len(residual),-1)
                coeff = np.einsum('rvki,rvi->rvk',operator[ids],direction) if jacobian else None
                append(residual,ids,coeff)

            # A soft position tether retains the parent shape wherever it fits.
            ids = np.flatnonzero(self.mobile)
            for axis in range(3):
                direction = np.zeros((len(ids),1,3))
                direction[:,:,axis] = .8
                stencil(.8*(points[ids,axis]-parent[ids,axis]),ids,direction)

            i,j = self.edges.T
            edge = points[j]-points[i]
            size = np.linalg.norm(edge,axis=1)
            ratio = size/self.length
            strain = ratio-np.clip(ratio,.54,1.94)
            active = np.flatnonzero(strain)
            if len(active):
                vector = edge[active]/np.maximum(size[active]*self.length[active],1e-30)[:,None]
                stencil(strain[active],self.edges[active],np.stack((-vector,vector),1))

            a,b,c = points[self.faces].transpose(1,0,2)
            normal,area = face_normals(points[self.faces])
            ratio = area/self.area
            low = np.flatnonzero(ratio<.16)
            if len(low):
                da = np.cross(b[low]-c[low],normal[low])
                db = np.cross(c[low]-a[low],normal[low])
                stencil(ratio[low]-.16,self.faces[low],np.stack((da,db,-da-db),1)/self.area[low,None,None])

            normals,lengths = face_normals(points[self.hinge_faces])
            bend = angles(normals,self.hinges)-cap
            high = np.flatnonzero(bend>0)
            if len(high):
                hinges = self.hinges[high]
                gradient = fold_gradient(points,self.hinge_faces,normals,lengths,hinges)
                stencil(bend[high],self.hinge_faces[hinges],gradient)

            a,b = self.contacts[:,0],self.contacts[:,1]
            rows = np.arange(len(a))
            left = a[rows,np.einsum('nvi,ni->nv',points[a],axes).argmax(1)]
            right = b[rows,np.einsum('nvi,ni->nv',points[b],axes).argmin(1)]
            gap = np.einsum('ni,ni->n',points[right]-points[left],axes)-clearance
            close = np.flatnonzero(gap<0)
            if len(close):
                direction = axes[close]*120
                stencil(120*gap[close],np.stack((left[close],right[close]),1),np.stack((-direction,direction),1))

        if self.extra:
            ids,corners,cap = self.extra_data
            points = np.einsum('rvs,rvsi->rvi',weights[ids],corners).reshape(-1,3)
            faces = np.arange(len(points)).reshape(-1,3)
            normal,lengths = face_normals(points[faces])
            hinges = np.arange(len(faces)).reshape(-1,2)
            excess = angles(normal,hinges)-cap
            high = np.flatnonzero(excess>0)
            if len(high):
                grad = fold_gradient(points,faces,normal,lengths,hinges[high])
                op = corners[high]-corners[high,:,:1]
                append(excess[high],ids[high],np.einsum('rvki,rvi->rvk',op,grad))

        parts.append(.035*(x-self.initial))
        if jacobian:
            matrices.append(.035*eye(len(x),format='csr'))
        return np.concatenate(parts),vstack(matrices,format='csr') if jacobian else None


def minimize_fit(problem,x,iterations):
    damping = .5
    for iteration in range(iterations):
        residual,jac = problem.evaluate(x,True)
        cost = residual@residual
        gradient = jac.T@residual
        frozen = (x<1e-9)&(gradient>0)
        matrix = (jac.T@jac).tocsc()+diags(damping+1e6*frozen)
        step = spsolve(matrix,-gradient)
        for attempt in range(12):
            trial = problem.project(x+step*(.5**attempt))
            residual,_ = problem.evaluate(trial,False)
            new_cost = residual@residual
            if new_cost<cost:
                x = trial
                damping = max(.002,damping*.7) if attempt==0 else min(1e4,damping*1.2)
                break
        else:
            damping *= 8
        if damping>1e7 or abs(cost-new_cost)<1e-12:
            break
    if not np.isfinite(x).all():
        raise ValueError('Nonfinite fitted weights')
    return x,dict(iterations=iteration+1,objective=float(min(cost,new_cost)))


def fit(data,clip,rest,first,weld,joints,seed,pairs,times):
    problem = SkinFit(data,clip,rest,first,weld,joints,seed,pairs)
    for t in (0.,22/30,31/30,46/30):
        problem.add_anchor(t)
    x,record = minimize_fit(problem,problem.initial,110)
    history = [record]
    for _ in range(8):
        count,peak = problem.find_hinges(times,x)
        history[-1].update(hinges_over_8deg=count,maximum_or_8_deg=peak)
        print(history[-1],flush=True)
        if peak<9.5:
            break
        x,record = minimize_fit(problem,x,65)
        history.append(record)
    result = seed[first].copy()
    result[problem.weld_ids[problem.mobile]] = np.maximum(0,problem.weights(x)[problem.mobile])
    return result[weld],history
