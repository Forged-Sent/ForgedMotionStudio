"""Fixed pose-space corrective library, independent of animation timing.

Per-digit coupled pose samples feed a compact SVD basis and cubic RBF weights.
This approximates a calibrated DQS reference; it does not repair a bad reference.
All fitting inputs and support bounds are frozen before held-out evaluation.
"""
import argparse
import copy
import itertools
import json
import time
from pathlib import Path
import numpy as np
from scipy.interpolate import RBFInterpolator
from hand_deformation_lab import ROOT,fixture,worlds,dqs,pivot_variant,masks,posed_vertices,sha
from hand_lab_refine import wide_weights
from hand_rig_calibration import calibrate

GRID=np.array(list(itertools.product((0.,20.,40.,60.),(0.,15.,30.,45.,60.,75.,90.),(0.,20.,40.,60.))))
SCALE=np.array([60.,90.,60.])
NORMAL_SCALE=.002


def smooth_normals(points,triangles,weld):
    """Area-weighted normals shared across rest-position UV seam duplicates."""
    normals=np.zeros((int(weld.max())+1,3));p=points[triangles];face=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    for k in range(3):np.add.at(normals,weld[triangles[:,k]],face)
    normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
    return normals[weld]


def skin_linear(data,world):
    operators=np.array([world[j] for j in data['joints']])@data['ibm']
    return np.sum(operators[data['attributes']['JOINTS_0'].astype(int),:3,:3]*data['attributes']['WEIGHTS_0'][...,None,None],axis=1)


def calibrated(case,kind):
    if kind=='pip':
        data,t,detail=pivot_variant(case);data,_=wide_weights(data);return data,t,detail
    if kind=='full':return calibrate(case,capacity=8)
    raise ValueError('Unknown calibration')


def correction(case,data,translations,angles,selection,reference=None):
    world=worlds(case,angles,translations=translations);lbs=posed_vertices(data,world);goal=dqs(reference if reference is not None else data,world)
    goal[~selection]=lbs[~selection]
    linear=skin_linear(data,world);singular=np.linalg.svd(linear[selection],compute_uv=False)
    if singular.min()<.05:raise ValueError('Ill-conditioned pre-skin correction')
    delta=np.zeros_like(goal);delta[selection]=np.linalg.solve(linear[selection],(goal-lbs)[selection,...,None])[...,0]
    # Geometric posed normals pulled back through the actual Three.js LBS
    # normal map, not normals of rest+delta followed by another deformation.
    if 'normal_weld' not in data:_,data['normal_weld']=np.unique(np.round(data['attributes']['POSITION'],7),axis=0,return_inverse=True)
    desired=smooth_normals(goal,data['tri'],data['normal_weld']);normal_delta=np.zeros_like(goal)
    normal_delta[selection]=np.linalg.solve(linear[selection],desired[selection,...,None])[...,0]-data['attributes']['NORMAL'][selection]
    return delta,normal_delta,float(singular.min())


class Library:
    def __init__(self,folder):
        self.folder=Path(folder).resolve();self.meta=json.loads((self.folder/'library.json').read_text())
        path=self.folder/'library.npz'
        if sha(path)!=self.meta['npz_sha256']:raise ValueError('Changed corrective library')
        with np.load(path,allow_pickle=False) as archive:self.arrays={name:archive[name] for name in archive.files}
        self.models=[]
        self.grid=np.asarray(self.meta['grid'],float);self.scale=np.asarray(self.meta['scale'],float)
        if self.grid.ndim!=2 or self.grid.shape[1]!=3 or self.scale.shape!=(3,) or not np.isfinite(self.grid).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0):raise ValueError('Invalid library pose domain')
        if self.meta['digits'] not in ([3],[2,3,4,5]):raise ValueError('Invalid library digit set')
        for i,digit in enumerate(self.meta['digits']):
            coefficients=self.arrays[f'coefficients{i}']
            if coefficients.shape[0]!=len(self.grid) or not np.isfinite(coefficients).all():raise ValueError('Invalid coefficient grid')
            model=RBFInterpolator(self.grid/self.scale,coefficients,kernel='cubic',degree=1,smoothing=0.)
            self.models.append(model)
        self.coupled=None
        if 'coupling' in self.meta:
            entry=self.meta['coupling'];self.coupled=RBFInterpolator(np.asarray(entry['grid'])/np.asarray(entry['scale']),self.arrays['coupled_coefficients'],kernel='cubic',degree=1,smoothing=0.)
    def weights(self,pose):
        allowed={f'finger{digit}-{s}.L' for digit in self.meta['digits'] for s in (1,2,3)}
        if set(pose)-allowed:raise ValueError('Unsupported pose coordinate')
        result=[1.]
        for digit,model in zip(self.meta['digits'],self.models):
            q=np.array([pose.get(f'finger{digit}-{s}.L',0.) for s in (1,2,3)])
            if not np.isfinite(q).all() or np.any(q<0) or np.any(q>self.scale):raise ValueError('Pose outside construction bounds')
            # Exact identity at the construction origin, independent of small
            # solver residuals. No new shape is generated here.
            result.extend(np.zeros(model([[0,0,0]]).shape[1]) if not np.any(q) else model((q/self.scale)[None])[0])
        if self.coupled is not None:
            entry=self.meta['coupling'];q=np.array([pose.get(name,0.) for name in entry['joints']]);scale=np.asarray(entry['scale'])
            result.extend(np.zeros(self.arrays['coupled_coefficients'].shape[1]) if not np.any(q) else self.coupled((q/scale)[None])[0])
        return np.asarray(result)
    def deltas(self,pose):
        w=self.weights(pose);return np.tensordot(w,self.arrays['position'],axes=1),np.tensordot(w,self.arrays['normal'],axes=1)
    def portable_driver(self):
        x=self.grid/self.scale;r=np.linalg.norm(x[:,None]-x[None,:],axis=2);p=np.c_[np.ones(len(x)),x]
        matrix=np.block([[r**3,p],[p.T,np.zeros((4,4))]])
        models=[]
        for i,digit in enumerate(self.meta['digits']):
            values=self.arrays[f'coefficients{i}'];coeff=np.linalg.solve(matrix,np.r_[values,np.zeros((4,values.shape[1]))])
            models.append(dict(digit=digit,coefficients=coeff.tolist()))
        if self.coupled is not None:
            entry=self.meta['coupling'];q=np.asarray(entry['grid'])/np.asarray(entry['scale']);p=np.c_[np.ones(len(q)),q];matrix=np.block([[np.linalg.norm(q[:,None]-q[None,:],axis=2)**3,p],[p.T,np.zeros((5,5))]])
            values=self.arrays['coupled_coefficients'];coeff=np.linalg.solve(matrix,np.r_[values,np.zeros((5,values.shape[1]))])
            models.append(dict(joints=entry['joints'],points=q.tolist(),scale=entry['scale'],coefficients=coeff.tolist()))
        return dict(schema='hand-pose-driver/1',library_sha256=sha(self.folder/'library.json'),points=x.tolist(),scale=self.scale.tolist(),models=models)


def build(run,kind,rank):
    if not run.startswith('library-') or not run.replace('-','').isalnum():raise ValueError('Invalid library run')
    if not 1<=rank<=20:raise ValueError('Rank outside bounded experiment')
    out=ROOT/'outputs/hand-reusable'/run;out.mkdir(exist_ok=False);start=time.perf_counter()
    c=fixture();reference,t,details=calibrated(c,kind);data=copy.deepcopy(reference)
    if kind=='full':
        for field in ('JOINTS_0','WEIGHTS_0'):data['attributes'][field]=c['data']['attributes'][field].copy()
    selection=masks(c['data'],'L')['nonthumb_core']
    base,base_normal,minimum=correction(c,data,t,{},selection,reference);positions=[base];normal_targets=[base_normal];digits=[3] if kind=='pip' else [2,3,4,5]
    arrays={};records=[]
    for index,digit in enumerate(digits):
        residuals=[];normal_residuals=[]
        for q in GRID:
            pose={f'finger{digit}-{s}.L':float(a) for s,a in zip((1,2,3),q)}
            p,n,condition=correction(c,data,t,pose,selection,reference);minimum=min(minimum,condition)
            residuals.append(p-base);normal_residuals.append(n-base_normal)
        p=np.array(residuals);n=np.array(normal_residuals)
        # A0.1nm numerical zero threshold eliminates roundoff in unaffected
        # regions; normal threshold1e-8 is measured separately in validation.
        p[abs(p)<1e-10]=0.;n[abs(n)<1e-8]=0.
        support=np.any(p!=0,axis=(0,2))|np.any(n!=0,axis=(0,2));ids=np.flatnonzero(support)
        matrix=np.concatenate((p[:,ids].reshape(len(GRID),-1),NORMAL_SCALE*n[:,ids].reshape(len(GRID),-1)),axis=1)
        u,s,v=np.linalg.svd(matrix,full_matrices=False);r=min(rank,len(s));coefficients=u[:,:r]*s[:r]
        # SVD sign is arbitrary; fix by largest-magnitude basis entry.
        for k in range(r):
            if v[k,np.argmax(abs(v[k]))]<0:v[k]*=-1;coefficients[:,k]*=-1
            dp=np.zeros_like(base);dn=np.zeros_like(base_normal);split=len(ids)*3
            dp[ids]=v[k,:split].reshape(-1,3);dn[ids]=v[k,split:].reshape(-1,3)/NORMAL_SCALE
            positions.append(dp);normal_targets.append(dn)
        zero=int(np.flatnonzero(np.all(GRID==0,axis=1))[0]);coefficients[zero]=0
        arrays[f'coefficients{index}']=coefficients
        reconstruction=coefficients@v[:r];error=np.linalg.norm((matrix[:,:len(ids)*3]-reconstruction[:,:len(ids)*3]).reshape(len(GRID),-1,3),axis=2)
        records.append(dict(digit=digit,support_vertices=len(ids),rank=r,construction_max_pre_skin_error_m=float(error.max()),singular_values=s.tolist()))
        print('basis',digit,'support',len(ids),'rank',r,'construction_error_m',error.max(),flush=True)
    arrays.update(position=np.asarray(positions,dtype=np.float32),normal=np.asarray(normal_targets,dtype=np.float32),joints=data['attributes']['JOINTS_0'],weights=data['attributes']['WEIGHTS_0'],ibm=data['ibm'],reference_joints=reference['attributes']['JOINTS_0'],reference_weights=reference['attributes']['WEIGHTS_0'])
    np.savez_compressed(out/'library.npz',**arrays)
    meta=dict(schema='hand-pose-library/1',calibration=kind,digits=digits,grid=GRID.tolist(),scale=SCALE.tolist(),rank=rank,targets=len(positions),
        source_sha256=sha(ROOT/'outputs/hand-capabilities/combined-bare/thumb-plane-m20.glb'),npz_sha256=sha(out/'library.npz'),
        translations={n:v.tolist() for n,v in t.items()},calibration_details=details,construction=records,minimum_skin_singular_value=minimum,
        generation_seconds=time.perf_counter()-start,normal_method='rest-welded area-weighted posed normals pulled back through blended LBS normal map',
        limitations=['DQS reference quality and fitted approximation are separate gates.','Per-digit coupling is fitted; cross-digit residuals are additive and unproven.','RBF weights are offline authoring data; standard glTF contains sampled weight channels, not a procedural solver.'],human='PENDING',bilateral_allowed=False)
    (out/'library.json').write_text(json.dumps(meta,indent=2));print(out,meta['generation_seconds'],flush=True)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--kind',choices=('pip','full'),default='pip');p.add_argument('--rank',type=int,default=8);args=p.parse_args();build(args.run,args.kind,args.rank)
