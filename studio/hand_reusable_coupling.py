"""One coupled MCP residual library; constructed without any held-out poses."""
import argparse
import copy
import itertools
import json
import time
import numpy as np
from hand_reusable import Library,correction,NORMAL_SCALE
from hand_deformation_lab import ROOT,fixture,masks,sha


def build(source,run,rank=12):
    if not run.startswith('library-') or not run.replace('-','').isalnum():raise ValueError('Invalid library run')
    lib=Library(source)
    if 'coupling' in lib.meta:raise ValueError('Already-coupled input cannot be extended again')
    out=ROOT/'outputs/hand-reusable'/run;out.mkdir(exist_ok=False);start=time.perf_counter();c=fixture()
    data=copy.deepcopy(c['data']);data['ibm']=lib.arrays['ibm']
    data['attributes']['JOINTS_0']=lib.arrays['joints'];data['attributes']['WEIGHTS_0']=lib.arrays['weights'];reference=copy.deepcopy(data)
    reference['attributes']['JOINTS_0']=lib.arrays['reference_joints'];reference['attributes']['WEIGHTS_0']=lib.arrays['reference_weights'];selection=masks(c['data'],'L')['nonthumb_core']
    joints=[f'finger{d}-1.L' for d in range(2,6)];grid=np.array(list(itertools.product((0.,30.,60.),repeat=4)))
    base,bn,_=correction(c,data,lib.meta['translations'],{},selection,reference);single={}
    for name in joints:
        for angle in (0.,30.,60.):
            p,n,_=correction(c,data,lib.meta['translations'],{name:angle},selection,reference);single[name,angle]=(p-base,n-bn)
    positions=[];normals=[]
    for q in grid:
        p,n,_=correction(c,data,lib.meta['translations'],dict(zip(joints,q)),selection,reference);p-=base;n-=bn
        for name,angle in zip(joints,q):p-=single[name,angle][0];n-=single[name,angle][1]
        p[abs(p)<1e-10]=0;n[abs(n)<1e-8]=0;positions.append(p);normals.append(n)
    p=np.array(positions);n=np.array(normals);ids=np.flatnonzero(np.any(p!=0,axis=(0,2))|np.any(n!=0,axis=(0,2)));split=len(ids)*3
    matrix=np.c_[p[:,ids].reshape(len(grid),-1),NORMAL_SCALE*n[:,ids].reshape(len(grid),-1)]
    u,s,v=np.linalg.svd(matrix,full_matrices=False);coeff=u[:,:rank]*s[:rank];dp=[];dn=[]
    for k in range(rank):
        if v[k,np.argmax(abs(v[k]))]<0:v[k]*=-1;coeff[:,k]*=-1
        pp=np.zeros_like(base);nn=np.zeros_like(bn);pp[ids]=v[k,:split].reshape(-1,3);nn[ids]=v[k,split:].reshape(-1,3)/NORMAL_SCALE;dp.append(pp);dn.append(nn)
    coeff[0]=0;arrays=dict(lib.arrays);arrays['position']=np.concatenate([arrays['position'],np.asarray(dp,dtype=np.float32)]);arrays['normal']=np.concatenate([arrays['normal'],np.asarray(dn,dtype=np.float32)]);arrays['coupled_coefficients']=coeff
    np.savez_compressed(out/'library.npz',**arrays);meta=copy.deepcopy(lib.meta);meta.update(npz_sha256=sha(out/'library.npz'),targets=len(arrays['position']),parent_library_sha256=sha(lib.folder/'library.json'),coupling=dict(joints=joints,grid=grid.tolist(),scale=[60.]*4,rank=rank,support_vertices=len(ids),construction_max_pre_skin_error_m=float(np.linalg.norm((matrix[:,:split]-(coeff@v[:rank])[:,:split]).reshape(len(grid),-1,3),axis=2).max())),coupling_generation_seconds=time.perf_counter()-start)
    (out/'library.json').write_text(json.dumps(meta,indent=2));print(meta['coupling'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--run',required=True);a=p.parse_args();build(a.source,a.run)
