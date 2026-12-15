"""Local topology/influence inventory and independent MCP/PIP/DIP sweeps."""
import json
import numpy as np
from hand_deformation_lab import ROOT,fixture,worlds,posed_vertices,masks,prepare_deformation,measure_deformation,sha
from hand_cycle_validate import region_masks


def main():
    out=ROOT/'outputs/hand-deformation/joint-diagnostics.json'
    if out.exists():raise FileExistsError(out)
    c=fixture();d=c['data'];a=d['attributes'];rest=a['POSITION'];tri=d['tri'];regions=region_masks(d,c['clip'])
    _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True);hand=masks(d,'L')['hand'];faces=tri[np.all(hand[tri],axis=1)]
    canonical=np.sort(weld[faces],axis=1);_,counts=np.unique(canonical,axis=0,return_counts=True)
    x=rest[faces];areas=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)/2
    report={'source':'combined-bare/thumb-plane-m20.glb','script_sha256':sha(__file__),
        'topology':{'hand_faces':len(faces),'duplicate_geometric_faces':int(np.sum(counts-1)),'degenerate_faces':int(np.sum(areas<1e-12)),
            'minimum_area_m2':float(areas.min()),'area_quantiles_m2':np.quantile(areas,[.01,.5,.99]).tolist(),'topology_changed':False},'joints':{}}
    weights=a['WEIGHTS_0'];indices=a['JOINTS_0'].astype(int)
    for digit in range(2,6):
        for segment,maximum in ((1,60),(2,90),(3,45)):
            name=f'finger{digit}-{segment}.L';region=regions[name+'/expanded_boundary'];prep=prepare_deformation(rest,tri,region);edges=prep[0]
            slot=d['names'].index(name);mass=np.sum(weights*(indices==slot),axis=1);gradient=abs(mass[edges[:,1]]-mass[edges[:,0]])/prep[1]
            cross=np.sum(weights*np.array([n.startswith('finger') and n.endswith('.L') and not n.startswith(f'finger{digit}-') for n in d['names']])[indices],axis=1)
            rows=[]
            for angle in range(0,maximum+1,5):rows.append(dict(angle=angle,**measure_deformation(posed_vertices(d,worlds(c,{name:angle})),prep)))
            report['joints'][name]=dict(vertices=int(region.sum()),ordinary_edges=len(edges),faces=len(prep[2]),cross_digit_weighted_vertices=int(np.sum(region&(cross>1e-6))),
                max_weight_gradient_per_m=float(gradient.max()),samples=rows,first_fail_degrees=next((r['angle'] for r in rows if not r['passed']),None))
    out.write_text(json.dumps(report,indent=2,allow_nan=False));print({k:v['first_fail_degrees'] for k,v in report['joints'].items()})


if __name__=='__main__':main()
