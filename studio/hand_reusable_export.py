"""Export new clips through a frozen corrective library; never fit on a clip."""
import argparse
import copy
import json
import shutil
import time
import numpy as np
from hand_reusable import Library
from hand_deformation_lab import ROOT,SOURCE,fixture,normalized,multiply,quat,sha
from hand_cycle import append_tracks,blend
from hand_lab_export import add
from heatsy_gltf import accessor,save
from hand_capabilities_validate import masks


def sparse(g,b,values):
    a=np.asarray(values,dtype='<f4');ids=np.flatnonzero(np.any(a!=0,axis=1)).astype('<u4')
    if not len(ids):ids=np.array([0],dtype='<u4')
    views=[]
    for data in (ids,a[ids]):
        b.extend(b'\0'*(-len(b)%4));views.append(len(g['bufferViews']));g['bufferViews'].append(dict(buffer=0,byteOffset=len(b),byteLength=data.nbytes));b.extend(data.tobytes())
    result=len(g['accessors']);g['accessors'].append(dict(componentType=5126,type='VEC3',count=len(a),min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist(),sparse=dict(count=len(ids),indices=dict(bufferView=views[0],componentType=5125),values=dict(bufferView=views[1]))))
    return result


def positive_weights(weights):
    """Exact signed-basis split; avoids pinned Blender import range clipping."""
    weights=np.asarray(weights);out=np.zeros(weights.shape[:-1]+(1+2*(weights.shape[-1]-1),))
    out[...,0]=weights[...,0];out[...,1::2]=np.maximum(weights[...,1:],0);out[...,2::2]=np.maximum(-weights[...,1:],0)
    if not np.isfinite(out).all() or out.max()>1:raise ValueError('Portable coefficient outside supported0..1 range')
    return out


def pose(mode,t):
    if mode=='pip':return {'finger3-2.L':90*blend(t)}
    if mode=='full':
        # Distinct engineering targets, not measured anatomical joint limits.
        targets=((54,78,42),(59,84,49),(56,81,47),(51,76,43))
        return {f'finger{d}-{s}.L':angles[s-1]*blend(t) for d,angles in zip(range(2,6),targets) for s in (1,2,3)}
    if mode=='heldout':
        # Independently phased joints: not the construction grid or old closure.
        result={}
        envelope=np.sin(np.pi*t/6)**2
        for digit in range(2,6):
            for segment,limit in ((1,57.),(2,87.),(3,57.)):
                result[f'finger{digit}-{segment}.L']=float(limit*envelope*(.55+.4*np.sin(t*(.7+.12*segment)+digit*.43+segment*.7)**2))
        return result
    raise ValueError('Unknown pose sequence')


def export(run,full_library,pip_library):
    if not run.startswith('deform-') or not run.replace('-','').isalnum():raise ValueError('Invalid export run')
    out=ROOT/'outputs/hand-capabilities'/run;out.mkdir(exist_ok=False);c=fixture();times=np.arange(181)/30;rows=[];records=[]
    camera=json.loads(SOURCE.with_name('manifest.json').read_text())['cases'][0]
    for mode in ('pip','full','heldout'):
        lib=Library(pip_library if mode=='pip' else full_library)
        library_hash=sha(lib.folder/'library.json');poses=[pose(mode,t) for t in times]
        driver=lib.portable_driver();driver['bones']={name:dict(base=c['clip'].local(c['clip'].by_name[name],0)[1],axis=c['axes'][name].tolist()) for name in c['axes']}
        driver_file='driver-'+mode+'.json';(out/driver_file).write_text(json.dumps(driver,separators=(',',':')))
        ids=np.flatnonzero(masks(c['data'],'L')['nonthumb_core']);reference=dict(schema='hand-exact-reference/1',library_sha256=library_hash,indices=ids.tolist(),joints=lib.arrays['reference_joints'][ids].tolist(),weights=lib.arrays['reference_weights'][ids].tolist(),names=[n.replace('.','') for n in c['data']['names']])
        reference_file='reference-'+mode+'.json';(out/reference_file).write_text(json.dumps(reference,separators=(',',':')))
        for corrected in (False,True):
            start=time.perf_counter();ident=mode+('-compact' if corrected else '-original');tracks={}
            for name in sorted(set().union(*(p.keys() for p in poses))):
                base=c['clip'].local(c['clip'].by_name[name],0)[1];tracks[name]=np.array([normalized(multiply(base,quat(c['axes'][name],p.get(name,0.)))) for p in poses])
            g,blob=append_tracks(c['g'],c['b'],tracks,times,ident);b=bytearray(blob)
            node=next(i for i,n in enumerate(g['nodes']) if 'skin' in n);mesh=g['meshes'][g['nodes'][node]['mesh']];primitive=mesh['primitives'][0];before=len(b)
            if corrected:
                primitive['attributes']['JOINTS_0']=add(g,b,lib.arrays['joints'],'VEC4',5123);primitive['attributes']['WEIGHTS_0']=add(g,b,lib.arrays['weights'],'VEC4')
                g['skins'][g['nodes'][node]['skin']]['inverseBindMatrices']=add(g,b,lib.arrays['ibm'].transpose(0,2,1).reshape(-1,16),'MAT4')
                for name,delta in lib.meta['translations'].items():
                    n=c['clip'].by_name[name];g['nodes'][n]['translation']=(np.asarray(g['nodes'][n].get('translation',[0,0,0]))+delta).tolist()
                    for ch in g['animations'][0]['channels']:
                        if ch['target']==dict(node=n,path='translation'):
                            s=g['animations'][0]['samplers'][ch['sampler']];s['output']=add(g,b,accessor(g,bytes(b),s['output'])+delta,'VEC3')
                shapes=[(lib.arrays['position'][0],lib.arrays['normal'][0])]
                for p,n in zip(lib.arrays['position'][1:],lib.arrays['normal'][1:]):shapes.extend([(p,n),(-p,-n)])
                morph_start=len(b);primitive['targets']=[dict(POSITION=sparse(g,b,p),NORMAL=sparse(g,b,n)) for p,n in shapes];morph_bytes=len(b)-morph_start
                mesh['weights']=[0.]*len(shapes);mesh.setdefault('extras',{})['targetNames']=['neutral-reference']+[f'pose-basis-{i}-{sign}' for i in range(1,lib.meta['targets']) for sign in ('positive','negative')]
                weights=positive_weights(np.array([lib.weights(p) for p in poses]));animation=g['animations'][0];s=len(animation['samplers']);animation['samplers'].append(dict(input=add(g,b,times,'SCALAR'),output=add(g,b,weights.ravel(),'SCALAR'),interpolation='LINEAR'));animation['channels'].append(dict(sampler=s,target=dict(node=node,path='weights')))
                mesh['extras']['correctiveLibrary']=dict(manifest_sha256=library_hash,npz_sha256=lib.meta['npz_sha256'],calibration=lib.meta['calibration'],scope='Reusable offline pose library; clip contains ordinary weight channels')
            else:morph_bytes=0
            path=out/(ident+'.glb');save(path,g,b)
            row={k:copy.deepcopy(camera[k]) for k in ('focus','contextFocus','contextDistance','handFrame')}
            row.update(id=ident,name=ident,glb=path.name,sha256=sha(path),animation=dict(duration=6,fps=30,key_count=181,loop=True),notes='Experimental reusable deformation. Full-hand and human approval remain separate. No equipment.',library=str(lib.folder.relative_to(ROOT)),library_sha256=library_hash,driver=driver_file,driver_sha256=sha(out/driver_file))
            rows.append(row);records.append(dict(id=ident,bytes=path.stat().st_size,seconds=time.perf_counter()-start,targets=len(shapes) if corrected else 0,sparse_morph_bytes=morph_bytes,incremental_weight_channel_bytes=len(times)*(1+len(shapes))*4 if corrected else 0))
            if corrected:row.update(reference=reference_file,reference_sha256=sha(out/reference_file),morph_encoding='positive-negative-pairs')
            print(ident,path.stat().st_size,flush=True)
        if sha(lib.folder/'library.json')!=library_hash:raise ValueError('Library changed during export')
    manifest=dict(schema='hand-capabilities/1',cases=rows,reusable=True,bilateral_allowed=False,human_approval='PENDING',side='L')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));(out/'build.json').write_text(json.dumps(records,indent=2));shutil.copytree(SOURCE.parent/'licenses',out/'licenses');shutil.copy2(SOURCE.parent/'ATTRIBUTION.md',out/'ATTRIBUTION.md')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--full-library',required=True);p.add_argument('--pip-library',required=True);a=p.parse_args();export(a.run,a.full_library,a.pip_library)
