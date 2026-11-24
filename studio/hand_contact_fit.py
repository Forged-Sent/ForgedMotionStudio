"""Bounded rigid-equipment feasibility against one unchanged exported hand.

Three measured shaft axes, one deterministic translation fit each. No pose,
mesh, weight, equipment or tolerance edits. Hypotheses are engineering targets,
not contact requirements established by the unmatched goblet reference.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from hand_capabilities_validate import Clip,load,body,posed_vertices,sha,support_surface
from head_support_validate import equipment_triangles,convex_components,influence_masks,penetration_depth,crossings
from hand_contact_geometry import closest_surface
from hand_capabilities import output_path

SOURCE=ROOT/'outputs/hand-capabilities/combined-support/one-hand-support.glb'
SOURCE_SHA='518eba94b7fe5682c58b5401613309b819a7d00918aa9abb15e3adacf6aa1114'
OUT=output_path('alignment-fit')
REGIONS=('palm','digit1','digit2','digit3','digit4','digit5')


def unit(x):
    x=np.asarray(x,float);length=np.linalg.norm(x)
    if not np.isfinite(length) or length<1e-10:raise ValueError('Degenerate measured direction')
    return x/length


def shaft_rotation(axis,normal):
    x=unit(axis);y=unit(normal-x*np.dot(normal,x));z=unit(np.cross(x,y))
    return np.column_stack([x,y,z])


def lateral_distances(points,polygon,xmin,xmax):
    """Exact point distance to a finite extruded polygon's lateral rectangles.

    Used only for fitting actual mesh vertices. Final measurement compares full
    hand triangles and equipment triangles, including edge/face intersections.
    """
    points=np.asarray(points,float);polygon=np.asarray(polygon,float)
    if len(polygon)<3 or xmin>=xmax:raise ValueError('Invalid extruded shaft')
    start=polygon;end=np.roll(polygon,-1,axis=0);edge=end-start
    denom=np.sum(edge*edge,axis=1)
    if np.any(denom<1e-20):raise ValueError('Duplicate polygon boundary vertices')
    offset=points[:,None,1:]-start
    t=np.clip(np.sum(offset*edge,axis=2)/denom,0,1)
    radial=np.min(np.sum((offset-t[:,:,None]*edge)**2,axis=2),axis=1)
    axial=np.maximum(np.maximum(xmin-points[:,0],points[:,0]-xmax),0)
    return np.sqrt(radial+axial*axial)


def bounded_pattern_search(objective,start,bounds):
    """At most 121 evaluations, fixed 16/8/4/2/1-mm steps, no angle search."""
    bounds=np.asarray(bounds,float);current=np.clip(np.asarray(start,float),bounds[:,0],bounds[:,1])
    result=objective(current);history=[dict(parameters_m=current.tolist(),**result)];evaluations=1
    for step in (.016,.008,.004,.002,.001):
        for _ in range(4):
            best=(current,result)
            for dimension in range(3):
                for sign in (-1,1):
                    trial=current.copy();trial[dimension]=np.clip(trial[dimension]+sign*step,*bounds[dimension])
                    if np.array_equal(trial,current):continue
                    value=objective(trial);evaluations+=1
                    if value['objective_mm']<best[1]['objective_mm']-1e-9:best=(trial,value)
            if np.array_equal(best[0],current):break
            current,result=best;history.append(dict(parameters_m=current.tolist(),step_m=step,**result))
    return current,result,dict(evaluations=evaluations,history=history,
        limitation='Single seed, bounded coordinate descent; not global infeasibility proof or a collision-free placement path.')


def world_triangles(triangles,matrix):
    return triangles@matrix[:3,:3].T+matrix[:3,3]


def minimum_clearance_lift(points,components,direction,clearance=.0004,maximum=.020):
    """First non-forbidden translation along one fixed direction, from vertices.

    Each vertex/convex-part pair defines a forbidden interval under translation.
    Merge all intervals touching the current displacement; no angle search and
    no sampling of alternative poses. Exact triangle crossings are checked later.
    """
    points=np.asarray(points,float);direction=unit(direction);intervals=[]
    for part in components:
        dot=part['normals']@direction
        value=points@part['normals'].T-part['offsets']-clearance
        positive=dot>1e-12;negative=dot<-1e-12;parallel=~(positive|negative)
        lower=np.max(value[:,positive]/dot[positive],axis=1) if positive.any() else np.full(len(points),-np.inf)
        upper=np.min(value[:,negative]/dot[negative],axis=1) if negative.any() else np.full(len(points),np.inf)
        valid=(lower<=upper)&(upper>=0)
        if parallel.any():valid&=np.all(value[:,parallel]<=0,axis=1)
        intervals.extend(zip(lower[valid].tolist(),upper[valid].tolist()))
    lift=0.
    for left,right in sorted(intervals):
        if right<lift:continue
        if left>lift:break
        lift=right+1e-7  # 0.1 micrometre to avoid rounding onto the expanded boundary
        if lift>maximum:return None
    return lift


def restore_clearance():
    plan_path=OUT/'placements.json';raw_report_path=OUT/'report.json'
    destination=OUT/'placements-clearance.json';measurement_path=OUT/'report-clearance.json'
    if destination.exists() or measurement_path.exists():raise FileExistsError('Clearance evidence already exists')
    inputs=[SOURCE,plan_path,raw_report_path,Path(__file__),ROOT/'studio/hand_contact_geometry.py',
        ROOT/'studio/head_support_validate.py',ROOT/'studio/hand_capabilities_validate.py',
        ROOT/'pipeline/qa_glb.py',ROOT/'studio/heatsy_gltf.py']
    hashes={p:sha(p) for p in inputs};plan=json.loads(plan_path.read_text())
    if hashes[SOURCE]!=SOURCE_SHA or plan['source_sha256']!=SOURCE_SHA:raise ValueError('Unexpected source')
    g,b=load(SOURCE);clip=Clip(g,b);data=body(g,b);world=clip.world(0);points=posed_vertices(data,world);tri=data['tri']
    if clip.duration>1e-8:raise ValueError('Expected static fixture')
    equipment=equipment_triangles(g,b);parts=convex_components(equipment)
    regions=influence_masks(data['names'],data['attributes']['JOINTS_0'].astype(int),data['attributes']['WEIGHTS_0'])['L']
    normal=unit(plan['frame']['normal_world']);candidates=[];measurements=[]
    for raw in plan['candidates']:
        original=np.array(raw['equipment_world_matrix']);local=(np.c_[points,np.ones(len(points))]@np.linalg.inv(original).T)[:,:3]
        direction=original[:3,:3].T@normal
        lift=minimum_clearance_lift(local,parts,direction)
        if lift is None:
            candidates.append(dict(id=raw['id'],name=raw['name'],status='REJECTED',equipment_world_matrix=None,
                reason='No vertex-clear placement within the experiment-configured20mm normal lift',raw_equipment_world_matrix=original.tolist()))
            print(json.dumps(dict(id=raw['id'],status='REJECTED',reason='20mm lift insufficient')),flush=True)
            continue
        matrix=original.copy();matrix[:3,3]+=normal*lift
        local=(np.c_[points,np.ones(len(points))]@np.linalg.inv(matrix).T)[:,:3]
        actual=world_triangles(equipment,matrix);shaft=world_triangles(support_surface(parts,matrix,'shaft'),matrix)
        depth=penetration_depth(local,parts)
        signed=max(float((-np.max(local@p['normals'].T-p['offsets'],axis=1)).max()) for p in parts)
        hand_faces=points[tri[np.all(regions['hand'][tri],axis=1)]]
        crossing=crossings(hand_faces,actual)
        rows={}
        for label in REGIONS:
            ids=np.flatnonzero(np.all(regions[label][tri],axis=1));hand=points[tri[ids]]
            left=closest_surface(hand,shaft);right=closest_surface(hand,actual)
            left['body_triangle_index']=int(ids[left['hand_face_index']]);right['body_triangle_index']=int(ids[right['hand_face_index']])
            rows[label]=dict(shaft=left,equipment=right,majority_faces=len(ids),
                maximum_vertex_penetration_mm=float(depth[regions[label]].max()*1000))
        # A lifted endpoint is usable for review only when BOTH tests pass.
        cleared=signed<=-.0004+1e-10 and crossing['proper_triangle_crossing_pairs']==0
        candidates.append(dict(id=raw['id'],name=raw['name']+'; normal clearance restored',
            status='CLEARED_FOR_REVIEW' if cleared else 'REJECTED',equipment_world_matrix=matrix.tolist() if cleared else None,
            diagnostic_equipment_world_matrix=matrix.tolist(),raw_equipment_world_matrix=original.tolist(),
            lift_m=lift,lift_direction_world=normal.tolist(),minimum_vertex_convex_plane_clearance_m=-signed,
            raw_fit_rejected_reason='Raw fit intersects hand/equipment; proximity cannot establish a hold.',
            hand_equipment_crossings=crossing))
        measurements.append(dict(id=raw['id'],regions=rows,lift_m=lift,
            all_body_maximum_vertex_penetration_mm=float(depth.max()*1000),minimum_vertex_convex_plane_clearance_m=-signed,
            hand_equipment_crossings=crossing,
            all_six_shaft_surface_gaps_below_5mm=all(r['shaft']['gap_m']<.005 for r in rows.values())))
        print(json.dumps(dict(id=raw['id'],lift_mm=lift*1000,clearance_mm=-signed*1000,
            crossings=crossing,shaft_gap_mm={k:r['shaft']['gap_m']*1000 for k,r in rows.items()},status=candidates[-1]['status'])),flush=True)
    for path,digest in hashes.items():
        if sha(path)!=digest:raise ValueError('Input changed during clearance projection')
    result=dict(schema='hand-contact-clearance-plan/1',source_glb=plan['source_glb'],source_sha256=SOURCE_SHA,
        static_time_s=0.,source_clip_duration_s=clip.duration,source_hashes={p.relative_to(ROOT).as_posix():h for p,h in hashes.items()},
        raw_fit_plan='placements.json',candidates=candidates,
        scope='Same3 measured orientations; first all-body vertex-clear interval within20mm lift along fixed palm normal, followed by exact hand-majority-face/equipment crossings. No grasp or force approval; no pose changes.',
        human_approval='PENDING',bilateral_allowed=False)
    destination.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    measurement_path.write_text(json.dumps(dict(schema='hand-contact-clearance-results/1',placements_sha256=sha(destination),
        candidates=measurements,scope='Exact triangle witnesses and winding normals; majority-weight masks exclude mixed faces; proper crossing limitations retained.'),indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    if OUT.exists():raise FileExistsError('Fresh alignment-fit directory required')
    manifest_path=SOURCE.with_name('manifest.json')
    inspected_reference=ROOT/'work/reference-media/assets/b191d09c2fd29b5d13da0fbd18b049787cee7d9f79baf93b33b44475a19a21e7.jpg'
    inputs=[SOURCE,manifest_path,Path(__file__),ROOT/'studio/hand_contact_geometry.py',
        ROOT/'studio/head_support_validate.py',ROOT/'studio/hand_capabilities_validate.py',
        ROOT/'pipeline/qa_glb.py',ROOT/'studio/heatsy_gltf.py',inspected_reference,
        ROOT/'reference-library/packets/goblet-development.json']
    hashes={p:sha(p) for p in inputs}
    if hashes[SOURCE]!=SOURCE_SHA:raise ValueError('Unexpected fixed hand source')
    manifest=json.loads(manifest_path.read_text());entry=next(e for e in manifest['cases'] if e['id']=='one-hand-support')
    if entry['sha256']!=SOURCE_SHA:raise ValueError('Manifest/source mismatch')
    g,b=load(SOURCE);clip=Clip(g,b)
    if clip.duration>1e-8 or any('matrix' in n for n in g['nodes']):raise ValueError('Expected supported static export')
    data=body(g,b);world=clip.world(0);points=posed_vertices(data,world);triangles=data['tri']
    equipment=equipment_triangles(g,b);parts=convex_components(equipment)
    shaft=min(parts,key=lambda p:abs(p['center'][0]));vertices=np.unique(shaft['triangles'].reshape(-1,3),axis=0)
    xmin,xmax=vertices[:,0].min(),vertices[:,0].max()
    ring=vertices[abs(vertices[:,0]-xmin)<1e-7,1:]
    ring=np.unique(ring,axis=0);ring=ring[np.linalg.norm(ring,axis=1)>.9*np.linalg.norm(ring,axis=1).max()]
    polygon=ring[np.argsort(np.arctan2(ring[:,1],ring[:,0]))]
    regions=influence_masks(data['names'],data['attributes']['JOINTS_0'].astype(int),data['attributes']['WEIGHTS_0'])['L']
    masks={name:regions[name] for name in REGIONS}
    face_ids={name:np.flatnonzero(np.all(mask[triangles],axis=1)) for name,mask in masks.items()}
    if any(not len(x) for x in face_ids.values()):raise ValueError('Empty contact region')
    def joint(name):return np.asarray(world[clip.by_name[name+'.L']])[:3,3]
    origin=joint('wrist');normal=unit(entry['handFrame']['normal']);across=unit(entry['handFrame']['across']);long=unit(np.cross(across,normal))
    translation_frame=np.column_stack([across,long,normal]);projected=(points-origin)@translation_frame
    mcp=np.array([joint(f'finger{i}-1') for i in (2,3,4,5)])
    mcp_mean=((mcp-origin)@translation_frame).mean(axis=0)
    hand_u=projected[regions['hand'],0]
    start=np.array([(hand_u.min()+hand_u.max())/2,mcp_mean[1],mcp_mean[2]+.023])
    bounds=np.column_stack([start-np.array([.020,.035,.035]),start+np.array([.020,.035,.035])])
    hypotheses=[('a-across','A: retained transverse shaft axis',across),
        ('a-mcp-line','A: shaft follows measured MCP line',joint('finger2-1')-joint('finger5-1')),
        ('a-pip-line','A: shaft follows measured PIP line',joint('finger2-2')-joint('finger5-2'))]
    compact_planes=[]
    for part in parts:
        planes=np.c_[part['normals'],part['offsets']]
        _,indices=np.unique(np.round(planes,12),axis=0,return_index=True)
        compact_planes.append(planes[indices])
    region_indices={name:np.flatnonzero(mask) for name,mask in masks.items()}
    used=np.unique(np.concatenate(list(region_indices.values())))
    used_masks={name:mask[used] for name,mask in masks.items()}
    elo,ehi=equipment.min(axis=(0,1))-.002,equipment.max(axis=(0,1))+.002
    candidates=[]
    for id_,name,axis in hypotheses:
        rotation=shaft_rotation(axis,normal)
        def objective(parameters):
            center=origin+translation_frame@parameters;local=(points-center)@rotation
            vertex_distances=lateral_distances(local[used],polygon,xmin,xmax)
            gaps={label:float(vertex_distances[mask].min()*1000) for label,mask in used_masks.items()}
            nearby=local[np.all((local>=elo)&(local<=ehi),axis=1)]
            signed=-np.inf
            if len(nearby):
                signed=max(float((-np.max(nearby@p[:,:3].T-p[:,3],axis=1)).max()) for p in compact_planes)
            violation=max(0,signed+.0004)*1000
            # Generic all-six-region proximity objective, not a new acceptance gate.
            value=max(gaps.values())+.1*float(np.mean(list(gaps.values())))+100*violation
            return dict(objective_mm=value,region_vertex_gaps_mm=gaps,
                maximum_vertex_penetration_mm=max(0,signed)*1000,
                clearance_0_4mm_penalty_violation_mm=violation)
        parameters,result,search=bounded_pattern_search(objective,start,bounds)
        matrix=np.eye(4);matrix[:3,:3]=rotation;matrix[:3,3]=origin+translation_frame@parameters
        candidates.append(dict(id=id_,name=name,equipment_world_matrix=matrix.tolist(),
            source_equipment_world_matrix=np.asarray(world[clip.by_name['Dumbbell']]).tolist(),
            fit=dict(parameters_m=parameters.tolist(),bounds_m=bounds.tolist(),seed_m=start.tolist(),
                **result,**search),axis_world=rotation[:,0].tolist(),
            angle_from_original_axis_degrees=float(np.degrees(np.arccos(np.clip(rotation[:,0]@across,-1,1))))))
        print(json.dumps(dict(id=id_,fit=result,matrix=matrix.tolist())),flush=True)
    for path,digest in hashes.items():
        if sha(path)!=digest:raise ValueError('Input changed during fit: '+str(path))
    OUT.mkdir(parents=True,exist_ok=False)
    plan=dict(schema='hand-contact-fit/1',source_glb=SOURCE.relative_to(ROOT).as_posix(),source_sha256=SOURCE_SHA,
        static_time_s=0.,source_clip_duration_s=clip.duration,
        source_hashes={p.relative_to(ROOT).as_posix():h for p,h in hashes.items()},
        frame=dict(origin_world=origin.tolist(),across_world=across.tolist(),longitudinal_world=long.tolist(),normal_world=normal.tolist(),
            mcp_joint_positions_world=mcp.tolist(),translation_frame_columns='across,longitudinal,normal'),
        objective='Minimize maximum six-region actual-mesh-vertex to polygonal lateral-shaft gap + .1 mean gap, plus100 times actual-convex-vertex .4mm clearance violation. This fit proxy is followed by exact triangle-surface measurement.',
        assumptions='All five digits plus palm are measured simultaneously as an unapproved generic shaft-grasp feasibility hypothesis. The inspected goblet upper-head photo does not establish these contact targets.',
        reference=dict(id='ref.eb00db6a14bb',observation='Palms below upper-head lower corners and fingers along outer sides; thumbs obscured. Not a matched one-hand shaft reference.',inspected_date='2026-11-24'),
        no_joint_or_mesh_changes=True,candidates=candidates,human_approval='PENDING',bilateral_allowed=False)
    (OUT/'placements.json').write_text(json.dumps(plan,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('PLACEMENTS_READY '+str(OUT/'placements.json'),flush=True)
    measured=[]
    baseline=dict(id='baseline',name='Original combined support',equipment_world_matrix=np.asarray(world[clip.by_name['Dumbbell']]).tolist())
    for candidate in [baseline]+candidates:
        matrix=np.array(candidate['equipment_world_matrix']);local=(np.c_[points,np.ones(len(points))]@np.linalg.inv(matrix).T)[:,:3]
        actual_equipment=world_triangles(equipment,matrix);shaft_tri=support_surface(parts,matrix,'shaft');actual_shaft=world_triangles(shaft_tri,matrix)
        depth=penetration_depth(local,parts);rows={}
        for label in REGIONS:
            ids=face_ids[label];hand_faces=points[triangles[ids]]
            shaft_witness=closest_surface(hand_faces,actual_shaft);whole_witness=closest_surface(hand_faces,actual_equipment)
            shaft_witness['body_triangle_index']=int(ids[shaft_witness['hand_face_index']])
            whole_witness['body_triangle_index']=int(ids[whole_witness['hand_face_index']])
            distances=lateral_distances(local[region_indices[label]],polygon,xmin,xmax)
            rows[label]=dict(majority_faces=len(ids),vertices=int(masks[label].sum()),shaft=shaft_witness,equipment=whole_witness,
                actual_vertex_count_within_5mm_of_shaft=int((distances<.005).sum()),
                maximum_vertex_penetration_mm=float(depth[masks[label]].max()*1000))
        hand_faces=points[triangles[np.all(regions['hand'][triangles],axis=1)]]
        intersections=crossings(hand_faces,actual_equipment)
        measured.append(dict(id=candidate['id'],equipment_world_matrix=matrix.tolist(),regions=rows,
            all_body_maximum_vertex_penetration_mm=float(depth.max()*1000),
            nonhand_maximum_vertex_penetration_mm=float(depth[~regions['hand']].max()*1000),
            hand_equipment_crossings=intersections,
            all_six_surface_gaps_below_5mm=all(r['shaft']['gap_m']<.005 for r in rows.values()),
            scope='Exact triangle witnesses and face-winding normals; majority-weight hand masks exclude mixed faces. Vertex depth plus proper crossings do not prove absence of containment/coplanar/mixed-face collisions. Six-region gap boolean is diagnostic, not approval.'))
        print(json.dumps(dict(id=candidate['id'],exact_gap_mm={k:r['shaft']['gap_m']*1000 for k,r in rows.items()},
            penetration_mm=float(depth.max()*1000),crossings=intersections['with_0_1mm_margin'])),flush=True)
    for path,digest in hashes.items():
        if sha(path)!=digest:raise ValueError('Input changed during exact measurement: '+str(path))
    report=dict(schema='hand-contact-fit-results/1',placements_sha256=sha(OUT/'placements.json'),
        source_hashes=plan['source_hashes'],static_time_s=0.,candidates=measured,
        pose_change=False,export_parity='PENDING ROOT EXPORT',visual='UNREVIEWED',human='PENDING',bilateral_allowed=False)
    (OUT/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--restore-clearance',action='store_true')
    parser.add_argument('--run',default='alignment-fit')
    args=parser.parse_args()
    OUT=output_path(args.run)
    restore_clearance() if args.restore_clearance else main()
