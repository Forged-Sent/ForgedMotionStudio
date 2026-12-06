"""Conservative swept neighborhoods for a bounded MPFB elbow swivel and weight edit."""

import argparse
from copy import copy
import json

import numpy as np

from hand_capabilities import digest, output_path, unit
from hand_collision_candidates import grouped_pairs
from hand_contact_alignment import case_data, static_morphed_body
from hand_cycle_validate import prepare_deformation
from hand_elbow_calibration import DISTAL, SHOULDER, swivel_groups
from hand_elbow_diagnostics import crossing_flags, vertex_influences
from hand_elbow_field import crossing_depth
from hand_elbow_weights import WeightField
from hand_grip_transport import TransportStudy, deformation_witnesses
from hand_index_feasibility import write_json
from head_support_validate import segment_distances


DEFAULT = 'elbow-full-surface'
PRIOR = output_path('elbow-calibration-reviewed')
SEED_SHA = '0c1543794072a45dea24324661b15429e04b2e8be64a7b80fc0839d4413ff010'
SEAL_SHA = '99bce2fa96159d80f737937767c3f26da632b82737c3aee752cb6a72de281cdf'
ANGLE_LIMIT = 12.
WEIGHT_LIMIT = .12
# One half of this padding is assigned to each face box.
PAD = .0003


def as_set(pairs):
    return set(map(tuple,np.asarray(pairs,dtype=int).reshape(-1,2).tolist()))


def read(path):
    return json.loads(path.read_bytes())


def projected_motion(vector,axis):
    radial = vector-(vector@axis)[:,None]*axis
    tangent = np.cross(axis,radial)
    return radial,tangent


def box_extent(vector,axis,weight_radius):
    radial,tangent = projected_motion(vector,axis)
    angle = np.deg2rad(ANGLE_LIMIT)
    return (1-np.cos(angle))*abs(radial)+np.sin(angle)*abs(tangent)+weight_radius[:,None]+PAD/2


def candidate_pairs(points,tri,weld,world_extent,rotating_extent,moving,rigid):
    """Intersect two conservative swept-box tests. Unaffected relative poses cost no pairs."""
    def boxes(extent):
        return (points-extent)[tri].min(axis=1),(points+extent)[tri].max(axis=1)
    lo,hi = boxes(world_extent)
    lo2,hi2 = boxes(rotating_extent)
    region = moving.any(axis=1)
    nearby = np.flatnonzero(((hi>=lo[region].min(axis=0))&(lo<=hi[region].max(axis=0))).all(axis=1))
    bounds = np.stack((lo[nearby],hi[nearby]),axis=1)
    mid = bounds.mean(axis=1)
    pairs = nearby[grouped_pairs(bounds,mid,np.linalg.norm(hi[nearby]-mid,axis=1))]
    a,b = pairs.T
    keep = (region[a]|region[b]) & ~(rigid[a]&rigid[b])
    keep &= ((lo2[a]<=hi2[b])&(lo2[b]<=hi2[a])).all(axis=1)
    pairs = pairs[keep]
    wa,wb = (weld[tri[pairs[:,i]]] for i in (0,1))
    return pairs[~np.any(wa[:,:,None]==wb[:,None,:],axis=(1,2))]


def unit_normals(t):
    n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)


def paired_gaps(points,tri,pairs,proper):
    """Euclidean clearance using piercing, interior projections and all nine edge pairs."""
    out = np.empty(len(pairs))
    for i in range(0,len(pairs),4096):
        chunk = pairs[i:i+4096]
        a,b = (points[tri[chunk[:,k]]] for k in (0,1))
        best = np.full(len(chunk),np.inf)
        for t,q in ((a,b),(b,a)):
            normal = unit_normals(q)
            for k in range(3):
                d = np.einsum('nc,nc->n',t[:,k]-q[:,0],normal)
                projection = t[:,k]-d[:,None]*normal
                side = [np.sum(np.cross(q[:,(j+1)%3]-q[:,j],projection-q[:,j])*normal,axis=1) for j in range(3)]
                inside = (np.min(side,axis=0)>=-1e-16)&(np.sum(normal**2,axis=1)>.9)
                best = np.minimum(best,np.where(inside,abs(d),np.inf))
        for j in range(3):
            for k in range(3):
                best = np.minimum(best,segment_distances(a[:,j],a[:,(j+1)%3],b[:,k],b[:,(k+1)%3]))
        out[i:i+len(chunk)] = np.where(proper[i:i+len(chunk)],0.,best)
    return out


class SurfaceField:
    def __init__(self):
        if digest(PRIOR/'combined.glb')!=SEED_SHA or digest(PRIOR/'validation.json')!=SEAL_SHA:
            raise ValueError('Wrong combined hold or validation seal')
        seal = read(PRIOR/'validation.json')
        for name in ('combined-measurement.json','remaining-folds.json','diagnosis.json'):
            if digest(PRIOR/name)!=seal['repeat_sha256'][name]:
                raise ValueError('Previous measurements changed')
        self.study = TransportStudy()
        self.seed = case_data(PRIOR/'combined.glb')
        proxy = copy(self.study)
        proxy.base = self.seed
        self.field = WeightField(proxy)
        self.tri,self.weld = self.study.tri,self.study.grip.study.weld
        self.p = self.seed['posed']
        self.old = read(PRIOR/'combined-measurement.json')['geometry']
        data,world = self.seed['data'],self.seed['world']
        attrs = data['attributes']
        self.origin = world[self.study.names[SHOULDER]][:3,3]
        self.axis = unit(world[self.study.names[DISTAL]][:3,3]-self.origin)
        moved,groups = swivel_groups(self.study)
        self.boundary = prepare_deformation(attrs['POSITION'],self.tri[groups[2]],np.ones(len(self.p),dtype=bool))
        x = static_morphed_body(self.seed['g'],self.seed['b'],data)['attributes']['POSITION']
        x = np.c_[x,np.ones(len(x))]
        j,w = attrs['JOINTS_0'],attrs['WEIGHTS_0']
        self.vector = np.zeros_like(self.p)
        slots = [slot for slot,node in enumerate(data['joints']) if node in moved]
        for slot in slots:
            mass = ((j==slot)*w).sum(axis=1)
            ids = np.flatnonzero(mass)
            op = world[data['joints'][slot]]@data['ibm'][slot]
            self.vector[ids] += mass[ids,None]*(x[ids]@op[:3].T-self.origin)
        stationary = ~((w>0)&np.isin(j,slots)).any(axis=1)
        rigid = ~((w>0)&~np.isin(j,slots)).any(axis=1)
        self.mobile = ~stationary
        self.rigid = rigid&~self.field.active
        self.radius = WEIGHT_LIMIT*np.linalg.norm(self.field.delta,axis=1)
        self.pairs = candidate_pairs(self.p,self.tri,self.weld,
            box_extent(self.vector,self.axis,self.radius),
            box_extent(self.p-self.origin-self.vector,self.axis,self.radius),
            self.mobile[self.tri],self.rigid[self.tri].all(axis=1))
        # Preserve both inherited scopes even for pairs that are mutually rigid.
        main = as_set(self.old['arm_self_crossings']['all_face_pairs'])
        extra = as_set(self.old['extra_coordinated_face_pairs'])
        self.pairs = np.array(sorted(as_set(self.pairs)|main|extra),dtype=int)
        self.proper,self.margin = crossing_flags(self.p,self.tri,self.pairs)
        self.crease = self.field.active[self.tri[self.pairs]].any(axis=(1,2))
        torso_slots = [i for i,n in enumerate(data['names']) if n.startswith(('spine','breast'))]
        self.torso_face = ((w>0)&np.isin(j,torso_slots)).any(axis=1)[self.tri].any(axis=1)
        self.torso_pair = self.torso_face[self.pairs].sum(axis=1)==1
        self.main,self.extra = main,extra
        if not main|extra<=as_set(self.pairs[self.margin]) or len(main)!=56 or len(extra)!=50:
            raise ValueError('Historical crossing witnesses did not reproduce')

    def points(self,angle,offset=None):
        from scipy.spatial.transform import Rotation
        if abs(angle)>ANGLE_LIMIT+1e-9:
            raise ValueError('Swivel outside swept field')
        rotation = Rotation.from_rotvec(np.deg2rad(angle)*self.axis)
        result = self.p+(rotation.apply(self.vector)-self.vector)
        if offset is not None:
            if abs(offset).max()>WEIGHT_LIMIT+1e-7:
                raise ValueError('Weight outside swept field')
            result += rotation.apply(self.field.delta)*np.r_[offset,0.][self.field.index,None]
        return result

    def write(self,folder):
        t = self.p[self.tri]
        normals = unit_normals(t)
        pairs = self.pairs
        # Store columns compactly with their units and joins in the JSON index.
        gaps = paired_gaps(self.p,self.tri,pairs,self.proper)
        ids = np.unique(pairs)
        vertices = np.unique(self.tri[ids])
        data = self.seed['data']
        raw = data['attributes']
        field = folder/'neighborhood.npz'
        with field.open('xb') as f:
            np.savez_compressed(f,pairs=pairs.astype('i4'),gap_m=gaps,straddle_m=crossing_depth(self.p,self.tri,pairs),
                proper=self.proper,qualified=self.margin,normal_dot=np.sum(normals[pairs[:,0]]*normals[pairs[:,1]],axis=1),
                face_ids=ids.astype('i4'),corners=self.tri[ids].astype('i4'),welded=self.weld[self.tri[ids]].astype('i4'),
                face_normals=normals[ids],vertex_ids=vertices.astype('i4'),held_m=self.p[vertices],
                joint_slots=raw['JOINTS_0'][vertices],weights=raw['WEIGHTS_0'][vertices],swivel_vectors_m=self.vector[vertices],
                weight_derivative_m=self.field.delta[vertices],weight_weld_index=self.field.index[vertices],
                torso_pair=self.torso_pair,weight_affected_pair=self.crease)
        summary = dict(checkpoint='64c6ec8',source_sha256=SEED_SHA,prior_seal_sha256=SEAL_SHA,
            angle_trust_deg=ANGLE_LIMIT,weight_trust=WEIGHT_LIMIT,padding_m=PAD,
            candidate_pairs=len(pairs),proper_before_margin=int(self.proper.sum()),qualified=int(self.margin.sum()),
            separated=int((gaps>1e-9).sum()),faces=len(ids),vertices=len(vertices),
            original_crease=sorted(p for p in self.main if not self.torso_face[list(p)].any()),
            original_torso=sorted(p for p in self.main if self.torso_face[list(p)].any()),supplemental=sorted(self.extra),
            wider_baseline=deformation_witnesses(self.p,self.boundary),
            columns_file=field.name,columns_sha256=digest(field),joint_slot_names=data['names'],joint_node_ids=data['joints'],
            weight_weld_ids=self.field.ids.tolist(),swivel_origin_m=self.origin.tolist(),swivel_axis=self.axis.tolist(),
            scope='All body triangles with variable relative motion. Two conservative swept AABB tests in stationary and co-rotating frames, then original welded adjacency exclusions. Historical qualified pairs are always included.',
            units='gap_m is triangle surface distance, zero on intersection. straddle_m is the inherited two-sided edge-to-plane severity. Proper crossings exclude coplanar overlap. Row i in each pair array describes pairs[i]. Face and vertex arrays join using face_ids and vertex_ids.')
        write_json(folder/'collision-field.json',summary)
        print('Swept pairs, separated, proper, qualified:',len(pairs),summary['separated'],self.proper.sum(),self.margin.sum(),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    folder = output_path(parser.parse_args().run)
    folder.mkdir()
    SurfaceField().write(folder)
