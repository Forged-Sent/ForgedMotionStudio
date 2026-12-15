"""Independent exported-surface checks for an unapproved upper-head grip.

Reads one explicit GLB. Reports are confined to equipment-library/head-support.
Distances use decoded triangles; influence-defined regions are engineering masks,
not anatomical segmentation, contact force measurements or human approval.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from qa_glb import Clip
from heatsy_gltf import load, accessor

CONTACT_M = .005
PENETRATION_M = .003
REPORT_ROOT = ROOT / 'outputs/equipment-library/head-support'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def report_path(path):
    selected = Path(path).resolve()
    if not selected.is_relative_to(REPORT_ROOT.resolve()) or selected.suffix != '.json':
        raise ValueError('Report must be JSON inside outputs/equipment-library/head-support')
    return selected


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length < 1e-12:
        raise ValueError('Degenerate orientation vector')
    return vector / length


def point_triangle_distances(points, triangles):
    """All pair distances, including triangle interiors and degenerate edges."""
    p = np.asarray(points, float)[:, None, :]
    a, b, c = (np.asarray(triangles, float)[None, :, k] for k in range(3))
    normal = np.cross(b-a, c-a)
    norm2 = np.sum(normal*normal, axis=-1)
    signed = np.sum((p-a)*normal, axis=-1)
    projected = p - (signed / np.maximum(norm2, 1e-30))[..., None]*normal
    v0, v1, v2 = b-a, c-a, projected-a
    d00 = np.sum(v0*v0, axis=-1); d01 = np.sum(v0*v1, axis=-1)
    d11 = np.sum(v1*v1, axis=-1); d20 = np.sum(v2*v0, axis=-1); d21 = np.sum(v2*v1, axis=-1)
    denominator = d00*d11-d01*d01
    u = (d11*d20-d01*d21)/np.maximum(denominator, 1e-30)
    v = (d00*d21-d01*d20)/np.maximum(denominator, 1e-30)
    inside = (norm2 > 1e-24) & (u >= -1e-12) & (v >= -1e-12) & (u+v <= 1+1e-12)
    distance2 = np.where(inside, signed*signed/np.maximum(norm2, 1e-30), np.inf)
    for start, end in ((a,b), (b,c), (c,a)):
        edge = end-start
        t = np.clip(np.sum((p-start)*edge, axis=-1)/np.maximum(np.sum(edge*edge, axis=-1), 1e-30), 0, 1)
        distance2 = np.minimum(distance2, np.sum((p-start-t[...,None]*edge)**2, axis=-1))
    return np.sqrt(np.maximum(distance2, 0))


def nearest_surface(points, triangles):
    if len(points) == 0 or len(triangles) == 0:
        raise ValueError('Empty surface region cannot establish contact')
    return np.concatenate([point_triangle_distances(points[i:i+128], triangles).min(axis=1)
                           for i in range(0, len(points), 128)])


def segment_distances(a, b, c, d):
    """Distance for corresponding finite segment pairs, not infinite lines."""
    u, v, w = b-a, d-c, a-c
    aa = np.sum(u*u, axis=1); bb = np.sum(u*v, axis=1); cc = np.sum(v*v, axis=1)
    dd = np.sum(u*w, axis=1); ee = np.sum(v*w, axis=1)
    den = aa*cc-bb*bb
    s = (bb*ee-cc*dd)/np.maximum(den, 1e-30)
    t = (aa*ee-bb*dd)/np.maximum(den, 1e-30)
    interior = (den > 1e-24) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    result = np.where(interior, np.linalg.norm(w+s[:,None]*u-t[:,None]*v, axis=1), np.inf)
    for point, start, edge, length in ((a,c,v,cc), (b,c,v,cc), (c,a,u,aa), (d,a,u,aa)):
        fraction = np.clip(np.sum((point-start)*edge, axis=1)/np.maximum(length, 1e-30), 0, 1)
        result = np.minimum(result, np.linalg.norm(point-start-fraction[:,None]*edge, axis=1))
    return result


def segment_triangle_hits(start, end, triangle, proper=False):
    """Corresponding segment/triangle tests; coplanar cases are excluded."""
    a,b,c = triangle[:,0],triangle[:,1],triangle[:,2]
    direction = end-start; e1=b-a; e2=c-a
    h=np.cross(direction,e2); determinant=np.sum(e1*h,axis=1)
    valid=abs(determinant)>1e-14
    inverse=np.zeros(len(start)); inverse[valid]=1/determinant[valid]
    s=start-a; u=inverse*np.sum(s*h,axis=1); q=np.cross(s,e1)
    v=inverse*np.sum(direction*q,axis=1); t=inverse*np.sum(e2*q,axis=1)
    eps=1e-6 if proper else -1e-10
    hit=valid&(u>eps)&(v>eps)&(u+v<1-eps)&(t>eps)&(t<1-eps)
    normal=np.cross(e1,e2); norm=np.maximum(np.linalg.norm(normal,axis=1),1e-30)
    margin=np.minimum(abs(np.sum((start-a)*normal,axis=1)),abs(np.sum((end-a)*normal,axis=1)))/norm
    return hit,hit&(margin>.0001)


def box_pairs(a, b, maximum_gap=0.):
    """Conservative broad phase; every closer triangle pair survives."""
    if not len(a) or not len(b):return np.empty((0,2),dtype=int)
    # Cull against the other complete surface's box before pairwise allocation.
    # Opposite hands contain many triangles but overlap in a very small region.
    alo,ahi=a.min(axis=(0,1)),a.max(axis=(0,1))
    blo,bhi=b.min(axis=(0,1)),b.max(axis=(0,1))
    ai=np.flatnonzero(np.linalg.norm(np.maximum(np.maximum(a.min(axis=1)-bhi,blo-a.max(axis=1)),0),axis=1)<=maximum_gap+1e-12)
    bi=np.flatnonzero(np.linalg.norm(np.maximum(np.maximum(b.min(axis=1)-ahi,alo-b.max(axis=1)),0),axis=1)<=maximum_gap+1e-12)
    a,b=a[ai],b[bi]
    lo,hi=b.min(axis=1),b.max(axis=1)
    chunks=[]
    for start in range(0,len(a),128):
        aa=a[start:start+128]
        gap=np.maximum(np.maximum(aa.min(axis=1)[:,None,:]-hi,lo-aa.max(axis=1)[:,None,:]),0)
        i,j=np.nonzero(np.linalg.norm(gap,axis=2)<=maximum_gap+1e-12)
        if len(i):chunks.append(np.column_stack([ai[i+start],bi[j]]))
    return np.concatenate(chunks) if chunks else np.empty((0,2),dtype=int)


def surface_gap(a,b):
    """Exact triangle-surface minimum including face piercing and edge contacts."""
    if not len(a) or not len(b):
        raise ValueError('Empty triangle region cannot establish contact')
    maximum=min(float(nearest_surface(np.unique(a.reshape(-1,3),axis=0),b).min()),
                float(nearest_surface(np.unique(b.reshape(-1,3),axis=0),a).min()))
    pairs=box_pairs(a,b,maximum)
    for start in range(0,len(pairs),8192):
        indices=pairs[start:start+8192];p=a[indices[:,0]];q=b[indices[:,1]]
        for j in range(3):
            if segment_triangle_hits(p[:,j],p[:,(j+1)%3],q)[0].any() or segment_triangle_hits(q[:,j],q[:,(j+1)%3],p)[0].any():
                return 0.
            for k in range(3):
                maximum=min(maximum,float(segment_distances(p[:,j],p[:,(j+1)%3],q[:,k],q[:,(k+1)%3]).min()))
    return maximum


def crossings(a,b):
    pairs=box_pairs(a,b); raw=deep=0;samples=[]
    for start in range(0,len(pairs),8192):
        indices=pairs[start:start+8192];p=a[indices[:,0]];q=b[indices[:,1]]
        hit=np.zeros(len(indices),bool);margin=hit.copy()
        for j in range(3):
            for left,right in ((p,q),(q,p)):
                h,m=segment_triangle_hits(left[:,j],left[:,(j+1)%3],right,proper=True)
                hit|=h;margin|=m
        raw+=int(hit.sum());deep+=int(margin.sum())
        for index in np.flatnonzero(margin)[:max(0,5-len(samples))]:
            samples.append(dict(left_triangle_world=p[index].tolist(),right_triangle_world=q[index].tolist()))
    return dict(proper_triangle_crossing_pairs=raw,with_0_1mm_margin=deep,
                broad_phase_pairs=len(pairs),coplanar_and_containment_tested=False,sample_crossing_triangles=samples)


def convex_components(triangles):
    """Recover actual disconnected convex equipment surfaces after vertex welding."""
    _,index=np.unique(np.round(triangles.reshape(-1,3),8),axis=0,return_inverse=True)
    index=index.reshape(-1,3);parents=np.arange(index.max()+1)
    def find(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]];i=parents[i]
        return i
    for row in index:
        for i in row[1:]:parents[find(i)]=find(row[0])
    labels=np.array([find(row[0]) for row in index]);components=[]
    for code in np.unique(labels):
        tri=triangles[labels==code];vertices=np.unique(tri.reshape(-1,3),axis=0);center=vertices.mean(axis=0)
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(normals,axis=1)
        valid=length>1e-12;normals=normals[valid]/length[valid,None];points=tri[valid,0]
        normals[np.sum(normals*(points-center),axis=1)<0]*=-1
        offsets=np.sum(normals*points,axis=1)
        if not len(normals) or np.max(vertices@normals.T-offsets)>1e-6:
            raise ValueError('Equipment component is not a supported convex surface')
        components.append(dict(triangles=tri,center=center,normals=normals,offsets=offsets))
    if len(components)!=3:
        raise ValueError('Expected unchanged shaft and two head components')
    return components


def penetration_depth(points,components):
    """Maximum depth into an actual convex part; outside points have zero depth."""
    depth=np.zeros(len(points))
    for component in components:
        planes=points@component['normals'].T-component['offsets']
        depth=np.maximum(depth,np.maximum(0,-planes.max(axis=1)))
    return depth


def influence_masks(names,joints,weights):
    def influence(predicate):
        return np.sum(weights*np.array([predicate(n) for n in names])[joints],axis=1)
    result={}
    for side in ('L','R'):
        suffix='.'+side
        mass=lambda prefixes:influence(lambda n:n.endswith(suffix) and n.startswith(prefixes))
        thumb=mass(('finger1-',));index=mass(('finger2-','metacarpal1.'));palm=mass(('wrist.','metacarpal'))
        result[side]={'hand':mass(('wrist.','metacarpal','finger'))>.5,'palm':palm>.5,
                      'thumb_web':(thumb>.02)&((palm+index)>.02)}
        for digit in range(1,6):result[side]['digit'+str(digit)]=mass(('finger'+str(digit)+'-',))>.5
    return result


def deformation(rest,posed,triangles,mask):
    nearby=triangles[np.any(mask[triangles],axis=1)]
    edges=np.unique(np.sort(np.vstack([nearby[:,[0,1]],nearby[:,[1,2]],nearby[:,[2,0]]]),axis=1),axis=0)
    edges=edges[np.all(mask[edges],axis=1)]
    rest_length=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
    length=np.linalg.norm(posed[edges[:,1]]-posed[edges[:,0]],axis=1)
    eligible=rest_length>=.0005
    r=length[eligible]/rest_length[eligible]
    selected=triangles[np.all(mask[triangles],axis=1)]
    a=rest[selected];b=posed[selected]
    area0=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2
    area1=np.linalg.norm(np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=1)/2
    return dict(vertices=int(mask.sum()),ordinary_edges=len(r),excluded_short_edges=int((~eligible).sum()),
                minimum=float(r.min()) if len(r) else None,p01=float(np.quantile(r,.01)) if len(r) else None,
                p99=float(np.quantile(r,.99)) if len(r) else None,maximum=float(r.max()) if len(r) else None,
                below_half=int(np.sum(r<.5)),over2=int(np.sum(r>2)),
                max_absolute_change_mm=float(np.max(abs(length[eligible]-rest_length[eligible]))*1000) if len(r) else None,
                triangles=len(selected),triangles_below_tenth_area=int(np.sum((area0>1e-12)&(area1<area0*.1))))


def equipment_triangles(g,b):
    node=next(n for n in g['nodes'] if n.get('name')=='Dumbbell')
    output=[]
    for primitive in g['meshes'][node['mesh']]['primitives']:
        if primitive.get('mode',4)!=4:raise ValueError('Equipment must contain triangles')
        x=accessor(g,b,primitive['attributes']['POSITION'])
        output.append(x[accessor(g,b,primitive['indices']).reshape(-1,3).astype(int)])
    return np.concatenate(output).astype(float)


def canonical_triangles(triangles):
    values=[]
    for triangle in triangles:
        values.append(sorted(map(tuple,triangle)))
    return np.asarray(sorted(values))


def validate(path):
    path=Path(path).resolve();digest=sha(path);g,b=load(path)
    if any('matrix' in node for node in g['nodes']):raise ValueError('Matrix-node decoding is not supported by Clip')
    clip=Clip(g,b);animated=bool(g.get('animations')) and clip.duration>1e-8
    if animated and abs(clip.duration-3)>1e-6:raise ValueError('Expected the unchanged three-second source interval')
    nodes=[node for node in g['nodes'] if 'skin' in node]
    if len(nodes)!=1:raise ValueError('Expected one MPFB skinned body')
    node=nodes[0];primitives=g['meshes'][node['mesh']]['primitives']
    if len(primitives)!=1:raise ValueError('All body primitives must be explicitly supported')
    primitive=primitives[0];attrs=primitive['attributes'];rest=accessor(g,b,attrs['POSITION']).astype(float)
    joints=accessor(g,b,attrs['JOINTS_0']).astype(int);weights=accessor(g,b,attrs['WEIGHTS_0']).astype(float)
    if not np.isfinite(weights).all() or weights.min()<0 or np.max(abs(weights.sum(axis=1)-1))>2e-7:
        raise ValueError('Invalid exported skin weights')
    tri=accessor(g,b,primitive['indices']).reshape(-1,3).astype(int)
    skin=g['skins'][node['skin']];names=[g['nodes'][i]['name'] for i in skin['joints']]
    ibm=accessor(g,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    regions=influence_masks(names,joints,weights)
    equipment=equipment_triangles(g,b)
    baseline_path=ROOT/'outputs/equipment-library/dumbbell.glb';bg,bb=load(baseline_path)
    np.testing.assert_allclose(canonical_triangles(equipment),canonical_triangles(equipment_triangles(bg,bb)),rtol=0,atol=1e-7,
                               err_msg='Equipment geometry changed from reusable baseline')
    components=convex_components(equipment)
    source_path=ROOT/'outputs/bodyweight/squat-technical.glb';sg,sb=load(source_path);source=Clip(sg,sb)
    hp=np.c_[rest,np.ones(len(rest))];records=[];start=None;relative0=None;worst_lower=0.
    times=np.linspace(0,3,181) if animated else [0.]
    allhand=regions['L']['hand']|regions['R']['hand']
    selected_faces={side:{name:tri[np.all(mask[tri],axis=1)] for name,mask in masks.items()}
                    for side,masks in regions.items()}
    if any(len(faces)==0 for side in selected_faces.values() for name,faces in side.items() if name!='thumb_web'):
        raise ValueError('Missing palm/digit surface segmentation; cannot establish contact')
    for t in times:
        world=clip.world(float(t));operators=np.array([world[i] for i in skin['joints']])@ibm
        posed=sum(weights[:,k,None]*np.einsum('nij,nj->ni',operators[joints[:,k]],hp)[:,:3] for k in range(4))
        if not np.isfinite(posed).all():raise ValueError('Nonfinite posed geometry')
        matrix=np.asarray(world[clip.by_name['Dumbbell']]);singular=np.linalg.svd(matrix[:3,:3],compute_uv=False)
        if np.max(abs(singular-1))>1e-5:raise ValueError('Equipment scaling is not a grip correction')
        local=(np.c_[posed,np.ones(len(posed))]@np.linalg.inv(matrix).T)[:,:3]
        head=max(components,key=lambda c:(matrix@np.r_[c['center'],1])[1])
        if abs(head['center'][0])<.05:raise ValueError('Equipment axis does not identify an upper head')
        sign=np.sign(head['center'][0]);support_x=np.min(sign*head['triangles'][:,:,0])
        underside=head['triangles'][np.all(abs(sign*head['triangles'][:,:,0]-support_x)<1e-6,axis=1)]
        if not len(underside):raise ValueError('No actual upper-head underside triangles')
        depth=penetration_depth(local,components)
        relative=np.linalg.inv(np.asarray(world[clip.by_name['spine01']]))@matrix
        if start is None:start=posed.copy();relative0=relative.copy()
        lower=source.world(float(t)+1/30)
        for name in ('root','foot.L','foot.R','upperleg01.L','upperleg01.R','lowerleg01.L','lowerleg01.R'):
            worst_lower=max(worst_lower,float(np.max(abs(np.asarray(world[clip.by_name[name]])-np.asarray(lower[source.by_name[name]])))))
        record=dict(time=float(t),hands={},nonhand_penetration_m=float(depth[~allhand].max()),
                    equipment_chest_component_drift=float(np.max(abs(relative-relative0))),
                    equipment_vertical_alignment=float(abs(unit(matrix[:3,0])[1])))
        record['worst_penetration_vertices']=[dict(vertex=int(i),depth_mm=float(depth[i]*1000),
            equipment_local=local[i].tolist(),world_position=posed[i].tolist(),
            influences={names[j]:float(w) for j,w in zip(joints[i],weights[i]) if w>0})
            for i in np.argsort(depth)[-10:][::-1] if depth[i]>0]
        for side in ('L','R'):
            masks=regions[side];faces=selected_faces[side]
            palm=local[faces['palm']]
            wrist=np.asarray(world[clip.by_name['wrist.'+side]])
            ip=np.asarray(world[clip.by_name['finger2-1.'+side]])[:3,3]
            pp=np.asarray(world[clip.by_name['finger5-1.'+side]])[:3,3]
            # Equivalent sign to cross(wrist-to-knuckles, index-minus-pinky)
            # used by the existing MPFB palm calibration; opposite on each side.
            normal=-unit(np.cross(ip-wrist[:3,3],pp-wrist[:3,3]))*(1 if side=='L' else -1)
            digits={}
            for digit in range(1,6):
                name='digit'+str(digit);vertices=local[masks[name]]
                digits[name]=dict(surface_gap_m=surface_gap(local[faces[name]],head['triangles']),
                                  max_penetration_m=float(depth[masks[name]].max()),
                                  vertices_within_5mm=int(np.sum(nearest_surface(vertices,head['triangles'])<CONTACT_M)))
            record['hands'][side]=dict(palm_support_gap_m=surface_gap(palm,underside),digits=digits,
                max_penetration_m=float(depth[masks['hand']].max()),palm_up_alignment=float(normal[1]),
                palm_normal_world=normal.tolist(),wrist_world_axes=wrist[:3,:3].tolist(),
                wrist_to_knuckles_world=unit((ip+pp)/2-wrist[:3,3]).tolist(),
                deformation={name:deformation(rest,posed,tri,masks[name]) for name in ('hand','digit1','thumb_web')})
        record['opposite_hand_crossings']=crossings(posed[selected_faces['L']['hand']],posed[selected_faces['R']['hand']])
        records.append(record)
    contacts=[h for r in records for h in r['hands'].values()]
    checks=dict(palms_on_upper_head=all(h['palm_support_gap_m']<CONTACT_M for h in contacts),
                each_finger_near_upper_head=all(h['digits'][f'digit{i}']['surface_gap_m']<CONTACT_M for h in contacts for i in (2,3,4,5)),
                thumbs_near_upper_head=all(h['digits']['digit1']['surface_gap_m']<CONTACT_M for h in contacts),
                hand_penetration=all(h['max_penetration_m']<PENETRATION_M for h in contacts),
                body_penetration=all(r['nonhand_penetration_m']<PENETRATION_M for r in records),
                opposing_hand_crossings=all(r['opposite_hand_crossings']['with_0_1mm_margin']==0 for r in records),
                palms_upward=all(h['palm_up_alignment']>.7 for h in contacts),
                equipment_vertical=all(r['equipment_vertical_alignment']>.99 for r in records),
                equipment_chest_stability=all(r['equipment_chest_component_drift']<1e-4 for r in records),
                lower_body_preserved=worst_lower<1e-5)
    seam=float(np.max(abs(posed-start))) if animated else None
    if animated:checks['mesh_loop']=seam<1e-5
    if sha(path)!=digest:raise ValueError('Candidate changed during validation')
    return dict(status='PASS' if all(checks.values()) else 'PARTIAL',technical_pass=all(checks.values()),
                scope='animated' if animated else 'static_only',glb_sha256=digest,
                equipment_baseline_sha256=sha(baseline_path),source_lower_body_sha256=sha(source_path),
                samples=len(records),duration=clip.duration,checks=checks,records=records,
                maximum_lower_body_world_matrix_error=worst_lower,mesh_seam_m=seam,
                thresholds=dict(contact_m=CONTACT_M,penetration_m=PENETRATION_M,palm_up_alignment=.7),
                anatomy_approved=False,movement_approved=False,human_approved=False,
                limitations=['Contact is geometric proximity, not load-bearing force or a validated grip.',
                    'Thumb proximity is an explicit engineering requirement; hidden source thumb contacts remain unverified.',
                    'Region masks require >0.5 named bone influence; thumb web is a >0.02 mixed thumb/palm/index influence region.',
                    'Finger1 is thumb. Metacarpal1 belongs to index/palm, never thumb.',
                    'Penetration measures vertices inside each actual convex equipment component, not triangle-only body penetrations.',
                    'Hand crossings exclude coplanar contact and containment; deformation statistics do not confer visual approval.',
                    'Static PASS does not establish animated contact, synchronization or loop closure.'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb',type=Path);parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args(argv);output=report_path(args.report)
    if output.resolve()==args.glb.resolve():raise ValueError('Report cannot replace input')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(dict(status='BUILDING',technical_pass=False)))
    try:
        result=validate(args.glb)
        output.write_text(json.dumps(result,indent=2,allow_nan=False))
    except Exception as error:
        output.write_text(json.dumps(dict(status='FAIL',technical_pass=False,error=str(error)),indent=2))
        raise
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))
    return 0 if result['technical_pass'] else 2


if __name__=='__main__':sys.exit(main())
