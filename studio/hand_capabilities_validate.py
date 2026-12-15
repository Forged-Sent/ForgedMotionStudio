"""Independent static hand diagnostics; numerical screens are not anatomy approval.

Read one manifest and its exported GLBs. Only run/validation.json is written.
An expected failing wrist-only control remains a reported failure, never an
excuse to relax the deformation, contact or consumer-parity thresholds.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LANE=ROOT/'outputs/hand-capabilities'
sys.path.insert(0,str(ROOT/'pipeline'))
from qa_glb import Clip,trs
from heatsy_gltf import load,accessor
from head_support_validate import (canonical_triangles,convex_components,deformation,
    equipment_triangles,influence_masks,penetration_depth,surface_gap,crossings)

POSITION_TOLERANCE_M=1e-5
MATRIX_TOLERANCE=1e-5


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest_path(value):
    path=Path(value).resolve()
    if path.name!='manifest.json' or not path.is_relative_to(LANE.resolve()) or path.parent==LANE.resolve():
        raise ValueError('Manifest must belong to a run under outputs/hand-capabilities')
    return path


def candidate_path(directory,name):
    if not isinstance(name,str) or Path(name).name!=name or not name.endswith('.glb'):
        raise ValueError('Case GLB must be a simple filename')
    path=(directory/name).resolve()
    if path.parent!=directory.resolve():raise ValueError('Case GLB escapes its run')
    return path


def body(g,b):
    nodes=[n for n in g['nodes'] if 'skin' in n]
    if len(nodes)!=1:raise ValueError('Expected exactly one skinned MPFB body')
    node=nodes[0];primitives=g['meshes'][node['mesh']]['primitives']
    if len(primitives)!=1:raise ValueError('All body primitives must be accounted for')
    primitive=primitives[0];attributes={k:accessor(g,b,v) for k,v in primitive['attributes'].items()}
    skin=g['skins'][node['skin']]
    result=dict(attributes=attributes,tri=accessor(g,b,primitive['indices']).reshape(-1,3).astype(int),
        joints=skin['joints'],names=[g['nodes'][i]['name'] for i in skin['joints']],
        ibm=accessor(g,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))
    weights=attributes['WEIGHTS_0'];indices=attributes['JOINTS_0']
    if not np.isfinite(weights).all() or weights.min()<0 or np.max(abs(weights.sum(axis=1)-1))>2e-7:
        raise ValueError('Invalid skin weight normalization')
    if indices.min()<0 or indices.max()>=len(skin['joints']):raise ValueError('Invalid skin joint index')
    return result


def preservation(current,baseline):
    """Every decoded body attribute, topology and bind remains the same."""
    if current['attributes'].keys()!=baseline['attributes'].keys():raise ValueError('Body attribute set changed')
    if current['names']!=baseline['names']:raise ValueError('Skin joint identities changed')
    for name in current['attributes']:
        np.testing.assert_array_equal(current['attributes'][name],baseline['attributes'][name],err_msg='Changed body '+name)
    np.testing.assert_array_equal(current['tri'],baseline['tri'],err_msg='Body topology changed')
    np.testing.assert_array_equal(current['ibm'],baseline['ibm'],err_msg='Inverse binds changed')
    return dict(decoded_attributes_identical=sorted(current['attributes']),topology_identical=True,
                inverse_binds_identical=True,skin_joint_names_identical=True)


def posed_vertices(data,world):
    x=np.c_[data['attributes']['POSITION'],np.ones(len(data['attributes']['POSITION']))]
    indices=data['attributes']['JOINTS_0'].astype(int);weights=data['attributes']['WEIGHTS_0']
    operators=np.asarray([world[i] for i in data['joints']])@data['ibm']
    result=sum(weights[:,k,None]*np.einsum('nij,nj->ni',operators[indices[:,k]],x)[:,:3] for k in range(4))
    if not np.isfinite(result).all():raise ValueError('Nonfinite exported surface')
    return result


def masks(data,side):
    indices=data['attributes']['JOINTS_0'].astype(int);weights=data['attributes']['WEIGHTS_0']
    def mass(prefixes):
        selected=np.array([n.endswith('.'+side) and n.startswith(prefixes) for n in data['names']])
        return np.sum(weights*selected[indices],axis=1)
    hand=mass(('wrist.','finger','metacarpal'));lowerarm=mass(('lowerarm',));thumb=mass(('finger1-',))
    standard=influence_masks(data['names'],indices,weights)[side]
    return dict(core=hand>.999999,hand=hand>.5,palm=standard['palm'],
                wrist_boundary=(hand>.02)&(lowerarm>.02),forearm=lowerarm>.5,
                thumb_web=standard['thumb_web'],thumb=thumb>.5,index=mass(('finger2-','metacarpal1.'))>.5,
                nonthumb_core=(hand>.999999)&(thumb==0))


def thumb_crossings(data,posed,regions):
    triangles=data['tri'];thumb_mask=regions['thumb']
    thumb=triangles[np.all(thumb_mask[triangles],axis=1)]
    result={}
    for label in ('palm','index'):
        mask=regions[label]&~thumb_mask
        other=triangles[np.all(mask[triangles],axis=1)]
        if not len(thumb) or not len(other):raise ValueError('Empty disjoint thumb collision region')
        result[label]=dict(**crossings(posed[thumb],posed[other]),thumb_faces=len(thumb),other_faces=len(other),
            excluded_faces=len(triangles)-len(thumb)-len(other))
    result['scope']='Disjoint majority-weight thumb versus palm/index faces; mixed-region faces excluded. Proper crossings only; coplanar overlap and containment are not tested.'
    return result


def articulation_target(spec,base_world,names,parent,side):
    """Derive the requested rotation from base joint positions, not producer matrices."""
    root='finger1-1.'+side
    if (spec.get('joint')!=root or spec.get('base')!='forearm-rotation'
            or spec.get('axis') not in ('longitudinal','across','thumb-plane')
            or type(spec.get('degrees')) not in (int,float) or not 0<abs(spec['degrees'])<=30):
        raise ValueError('Unsupported isolated thumb articulation')
    world={i:np.asarray(m,float) for i,m in base_world.items()}
    def point(name):return world[names[name+'.'+side]][:3,3]
    def unit(v):
        length=np.linalg.norm(v)
        if not np.isfinite(length) or length<1e-8:raise ValueError('Degenerate independently derived hand axis')
        return v/length
    longitudinal=unit(point('finger3-1')-point('wrist'))
    normal=unit(np.cross(longitudinal,point('finger2-1')-point('finger5-1')))
    across=unit(np.cross(normal,longitudinal))
    axis={'longitudinal':longitudinal,'across':across,
          'thumb-plane':unit(np.cross(unit(point('finger1-2')-point('finger1-1')),normal))}[spec['axis']]
    x,y,z=axis;skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    angle=np.deg2rad(spec['degrees']);rotation=np.eye(3)+np.sin(angle)*skew+(1-np.cos(angle))*(skew@skew)
    pivot=world[names[root]][:3,3];transport=np.eye(4)
    transport[:3,:3]=rotation;transport[:3,3]=pivot-rotation@pivot
    descendants={names[root]}
    while True:
        expanded=descendants|{i for i,p in parent.items() if p in descendants}
        if expanded==descendants:break
        descendants=expanded
    return {i:transport@m if i in descendants else m.copy() for i,m in world.items()},axis


def articulation_errors(spec,base,case,side):
    target,axis=articulation_target(spec,base['world'],base['clip'].by_name,base['clip'].parent,side)
    root=spec['joint'];local_error=0.;world_error=0.
    for name in case['data']['names']:
        index=base['clip'].by_name[name];actual=case['clip'].by_name[name]
        expected_local=base['local'][name]
        if name==root:
            expected_local=np.linalg.inv(target[base['clip'].parent[index]])@target[index]
        local_error=max(local_error,float(np.max(abs(case['local'][name]-expected_local))))
        world_error=max(world_error,float(np.max(abs(np.asarray(case['world'][actual])-target[index]))))
    predicted=posed_vertices(base['data'],target)
    mesh_error=float(np.max(abs(predicted-case['posed'])))
    return dict(axis_world=axis.tolist(),maximum_local_matrix_error=local_error,
                maximum_world_matrix_error=world_error,maximum_full_mesh_position_error_m=mesh_error,
                passed=local_error<MATRIX_TOLERANCE and world_error<MATRIX_TOLERANCE and mesh_error<POSITION_TOLERANCE_M)


def cupping_target(spec,base,side):
    if side!='L' or spec.get('base')!='thumb-plane-m20' or not isinstance(spec.get('rotations'),list) or not spec['rotations']:
        raise ValueError('Unsupported cupping base/rotations')
    names=base['clip'].by_name;parent=base['clip'].parent
    world={i:np.asarray(m,float).copy() for i,m in base['world'].items()}
    def unit(v):
        length=np.linalg.norm(v)
        if not np.isfinite(length) or length<1e-8:raise ValueError('Degenerate cupping axis')
        return v/length
    def point(n):return world[names[n]][:3,3]
    long=unit(point('finger3-1.L')-point('wrist.L'))
    normal=unit(np.cross(long,point('finger2-1.L')-point('finger5-1.L')))
    allowed={f'finger{d}-{s}.L':f'finger{d}-{s+1}.L' for d in range(2,6) for s in (1,2)}
    allowed.update({f'metacarpal{d}.L':f'finger{d+1}-1.L' for d in range(1,5)})
    distal={f'finger{d}-3.L':f'finger{d}-2.L' for d in range(2,6)}
    seen=set();affected=set();axes=[]
    for row in spec['rotations']:
        joint=row.get('joint');degree=row.get('degrees')
        if joint not in allowed.keys()|distal.keys() or joint in seen or row.get('axis') not in ('digit-flexion','palm-longitudinal','distal-flexion') or type(degree) not in (int,float) or not 0<abs(degree)<=30:
            raise ValueError('Invalid/duplicate cupping rotation')
        if (row['axis']=='distal-flexion')!=(joint in distal):
            raise ValueError('Distal-flexion is required and restricted to terminal nonthumb finger joints')
        if row['axis']=='palm-longitudinal' and not joint.startswith('metacarpal'):
            raise ValueError('Palm-longitudinal rotation is restricted to metacarpals')
        root=names[joint];desc={root}
        while True:
            expanded=desc|{i for i,p in parent.items() if p in desc}
            if expanded==desc:break
            desc=expanded
        if any(names[n] in desc for n in seen):raise ValueError('Cupping rotations must be parent before child')
        if row['axis']=='palm-longitudinal':axis=long
        elif row['axis']=='distal-flexion':
            # glTF has no terminal tail: preceding PIP->DIP direction is a geometric proxy.
            axis=unit(np.cross(unit(point(joint)-point(distal[joint])),normal))
        else:axis=unit(np.cross(unit(point(allowed[joint])-point(joint)),normal))
        x,y,z=axis
        skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);angle=np.deg2rad(degree)
        rotation=np.eye(3)+np.sin(angle)*skew+(1-np.cos(angle))*(skew@skew)
        pivot=point(joint).copy();transport=np.eye(4);transport[:3,:3]=rotation;transport[:3,3]=pivot-rotation@pivot
        for i in desc:world[i]=transport@world[i]
        seen.add(joint);affected|=desc;axes.append(dict(joint=joint,axis_world=axis.tolist(),degrees=degree,
            axis_definition='Previous PIP origin to DIP origin crossed with fixed base palm normal; geometric proxy, not anatomical calibration.' if joint in distal else 'Current joint direction crossed with fixed base palm normal, or fixed palm longitudinal axis.'))
    return world,affected,axes


def cupping_errors(spec,base,case,regions):
    target,affected,axes=cupping_target(spec,base,'L');names=base['clip'].by_name;parent=base['clip'].parent
    local_error=world_error=thumb_error=0.
    for name in case['data']['names']:
        i=names[name];actual=case['clip'].by_name[name]
        expected=np.linalg.inv(target[parent[i]])@target[i] if i in parent else target[i]
        local_error=max(local_error,float(np.max(abs(case['local'][name]-expected))))
        world_error=max(world_error,float(np.max(abs(np.asarray(case['world'][actual])-target[i]))))
        if name.startswith('finger1-') and name.endswith('.L'):
            thumb_error=max(thumb_error,float(np.max(abs(np.asarray(case['world'][actual])-np.asarray(base['world'][i])))),float(np.max(abs(case['local'][name]-base['local'][name]))))
    data=base['data'];indices=data['attributes']['JOINTS_0'].astype(int);weights=data['attributes']['WEIGHTS_0']
    def mass(predicate):return np.sum(weights*np.array([predicate(n,j) for n,j in zip(data['names'],data['joints'])])[indices],axis=1)
    moved=mass(lambda n,j:j in affected);thumb=mass(lambda n,j:n.startswith('finger1-') and n.endswith('.L'))
    nonthumb=mass(lambda n,j:not (n.startswith('finger1-') and n.endswith('.L')))
    pure=(thumb>.999999)&(nonthumb==0);mixed=(thumb>0)&~pure
    if not pure.any():raise ValueError('Empty pure thumb region')
    delta=np.linalg.norm(case['posed']-base['posed'],axis=1)
    mesh_error=float(np.max(abs(posed_vertices(data,target)-case['posed'])))
    deformation_masks={'whole_hand':regions['hand'],'palm':regions['palm'],'joint_boundary':(moved>.02)&(moved<.98)}
    for row in spec['rotations']:
        joint=row['joint'];prefix=joint.split('-')[0]+'-' if joint.startswith('finger') else joint
        deformation_masks[joint]=mass(lambda n,j:n.startswith(prefix) and n.endswith('.L'))>.5
        subtree={names[joint]}
        while True:
            expanded=subtree|{i for i,p in parent.items() if p in subtree}
            if expanded==subtree:break
            subtree=expanded
        joint_mass=mass(lambda n,j:j in subtree)
        deformation_masks[joint+'/boundary']=(joint_mass>.02)&(joint_mass<.98)
    for label,mask in list(deformation_masks.items()):
        if label=='joint_boundary' or label.endswith('/boundary'):
            expanded=mask.copy()
            expanded[np.unique(data['tri'][np.any(mask[data['tri']],axis=1)])]=True
            deformation_masks[label+'/one_ring']=expanded
    metrics={k:deformation(data['attributes']['POSITION'],case['posed'],data['tri'],mask) for k,mask in deformation_masks.items()}
    faces={f'digit{d}':data['tri'][np.all((mass(lambda n,j:n.startswith(f'finger{d}-') and n.endswith('.L'))>.5)[data['tri']],axis=1)] for d in range(1,6)}
    faces['palm']=data['tri'][np.all(regions['palm'][data['tri']],axis=1)]
    intersections={};labels=list(faces)
    for k,a in enumerate(labels):
        for b in labels[k+1:]:
            if not len(faces[a]) or not len(faces[b]):raise ValueError('Empty cupping crossing region')
            intersections[a+'/'+b]=dict(**crossings(case['posed'][faces[a]],case['posed'][faces[b]]),left_faces=len(faces[a]),right_faces=len(faces[b]))
    record=dict(axes=axes,maximum_local_matrix_error=local_error,maximum_world_matrix_error=world_error,
        maximum_full_mesh_position_error_m=mesh_error,maximum_thumb_matrix_error=thumb_error,
        pure_thumb_vertices=int(pure.sum()),maximum_pure_thumb_displacement_m=float(delta[pure].max()),
        unchanged_vertices=int((moved==0).sum()),maximum_unchanged_vertex_displacement_m=float(delta[moved==0].max()),
        mixed_thumb_vertices=int(mixed.sum()),maximum_mixed_thumb_displacement_m=float(delta[mixed].max()) if mixed.any() else 0.,
        deformation=metrics,crossings=intersections,
        crossing_scope='Disjoint majority-weight digit/palm triangles only; mixed faces, coplanar overlap and containment excluded.',
        passed=local_error<MATRIX_TOLERANCE and world_error<MATRIX_TOLERANCE and mesh_error<POSITION_TOLERANCE_M and float(delta[moved==0].max())<POSITION_TOLERANCE_M,
        thumb_frozen=thumb_error<MATRIX_TOLERANCE and float(delta[pure].max())<POSITION_TOLERANCE_M,
        deformation_passed=all(screen(v) for v in metrics.values()),crossings_passed=all(v['with_0_1mm_margin']==0 for v in intersections.values()))
    return record,regions['nonthumb_core']&(moved==0)


def screen(record):
    """No empty region may pass; this is a fixed engineering deformation screen."""
    return bool(record['ordinary_edges']>0 and record['triangles']>0
                and record['minimum'] is not None and record['maximum'] is not None
                and record['minimum']>=.5 and record['maximum']<=2
                and record['triangles_below_tenth_area']==0)


def matched_endpoint(a,b):
    a=np.asarray(a);b=np.asarray(b)
    rotation=float(np.max(abs(a[:3,:3]-b[:3,:3])))
    position=float(np.max(abs(a[:3,3]-b[:3,3])))
    return dict(rotation_component_error=rotation,position_component_error_m=position,
                passed=rotation<MATRIX_TOLERANCE and position<POSITION_TOLERANCE_M)


def node_parity(expected,world,names):
    if set(expected)!=set(names):raise ValueError('Expected Blender positions must cover every skin joint exactly')
    errors={}
    for name in names:
        point=np.asarray(expected[name],float)
        if point.shape!=(3,) or not np.isfinite(point).all():raise ValueError('Invalid expected joint position')
        actual=np.asarray(world[names[name]])[:3,3]
        if not np.isfinite(actual).all():raise ValueError('Invalid exported joint position')
        errors[name]=float(np.max(abs(point-actual)))
    return dict(max_component_error_m=max(errors.values()),tolerance_m=POSITION_TOLERANCE_M,
                joints=len(errors),worst_joint=max(errors,key=errors.get),
                passed=max(errors.values())<POSITION_TOLERANCE_M)


def rigid_core_error(neutral,posed,neutral_wrist,wrist,mask):
    if not mask.any():raise ValueError('Empty core hand region')
    transport=np.asarray(wrist)@np.linalg.inv(neutral_wrist)
    expected=(np.c_[neutral[mask],np.ones(int(mask.sum()))]@transport.T)[:,:3]
    if not np.isfinite(expected).all() or not np.isfinite(posed[mask]).all():raise ValueError('Nonfinite rigid-core comparison')
    return float(np.max(abs(expected-posed[mask])))


def local_matrices(clip):
    return {node['name']:np.asarray(trs(*clip.local(i,0)),float)
            for i,node in enumerate(clip.gltf['nodes']) if 'name' in node}


def support_surface(components,matrix,selected):
    if selected=='shaft':
        component=min(components,key=lambda c:abs(c['center'][0]));surface=component['triangles']
        return surface[np.ptp(surface[:,:,0],axis=1)>.01]
    if selected=='upper-head-underside':
        component=max(components,key=lambda c:(matrix@np.r_[c['center'],1])[1])
        sign=np.sign(component['center'][0]);coordinate=sign*component['triangles'][:,:,0]
        boundary=np.min(coordinate)
    elif selected=='lower-head-base':
        heads=[c for c in components if abs(c['center'][0])>.05]
        if len(heads)!=2:raise ValueError('Expected two unchanged dumbbell heads')
        component=min(heads,key=lambda c:(matrix@np.r_[c['center'],1])[1])
        sign=np.sign(component['center'][0]);coordinate=sign*component['triangles'][:,:,0]
        boundary=np.max(coordinate)
    else:raise ValueError('Unknown support surface')
    surface=component['triangles'][np.all(abs(coordinate-boundary)<1e-6,axis=1)]
    if not len(surface):raise ValueError('Selected actual head endcap is empty')
    return surface


def support_metrics(entry,g,b,data,world,posed,regions):
    if 'Dumbbell' not in {n.get('name') for n in g['nodes']}:
        if entry.get('supportSurface'):raise ValueError('Support case has no equipment')
        return None
    selected=entry.get('supportSurface')
    if selected not in ('upper-head-underside','shaft','lower-head-base'):
        raise ValueError('Equipment case needs explicit supported supportSurface')
    baseline=ROOT/'outputs/equipment-library/dumbbell.glb';bg,bb=load(baseline)
    triangles=equipment_triangles(g,b)
    np.testing.assert_allclose(canonical_triangles(triangles),canonical_triangles(equipment_triangles(bg,bb)),atol=1e-7,rtol=0,
                               err_msg='Equipment geometry changed')
    node=next(i for i,n in enumerate(g['nodes']) if n.get('name')=='Dumbbell')
    matrix=np.asarray(world[node]);singular=np.linalg.svd(matrix[:3,:3],compute_uv=False)
    if np.max(abs(singular-1))>MATRIX_TOLERANCE:raise ValueError('Equipment resizing is not a hand correction')
    local=(np.c_[posed,np.ones(len(posed))]@np.linalg.inv(matrix).T)[:,:3]
    components=convex_components(triangles)
    surface=support_surface(components,matrix,selected)
    palm_triangles=data['tri'][np.all(regions['palm'][data['tri']],axis=1)]
    gap=surface_gap(local[palm_triangles],surface)
    depth=penetration_depth(local,components)
    hand_depth=float(depth[regions['hand']].max());body_depth=float(depth[~regions['hand']].max())
    return dict(surface=selected,palm_surface_gap_m=gap,hand_penetration_m=hand_depth,body_penetration_m=body_depth,
                equipment_sha256=sha(baseline),equipment_geometry_unchanged=True,
                checks=dict(palm_contact=gap<.005,hand_penetration=hand_depth<.003,body_penetration=body_depth<.003),
                scope='Actual selected equipment triangles/palm triangles; all body vertex depths into convex equipment parts. No bilateral, goblet-technique, force or stability approval.')


def causal_assessment(checks,control):
    if not all(checks[key] for key in ('preservation','bone_lengths','orthonormal_transforms','blender_node_parity','hand_local_dofs','rigid_core')) or not checks.get('isolated_articulation',True) or not checks.get('cupping_transforms',True) or not checks.get('thumb_pose_frozen',True):
        return 'Transform/representation or unintended local-motion discrepancy remains; do not attribute the result solely to skin weights.'
    if not checks['wrist_boundary_screen'] or not checks['thumb_web_screen'] or not checks.get('thumb_screen',True) or not checks.get('cupping_deformation',True):
        return ('Rigid transforms, specified hand local DOFs and core transport pass, while a weighted transition fails the engineering screen. '
                'This isolates the defect from global/core transport; skin blending and local topology remain coupled hypotheses, not independently proven causes.'
                + (' Wrist-only control deliberately concentrates relative rotation.' if control else ''))
    if not all(checks.values()):
        return 'Transform and endpoint deformation screens pass, but another required diagnostic fails; inspect the named contact, crossing or intermediate-screen checks. No anatomical approval.'
    return 'Tested transform and deformation screens pass; anatomical DOF adequacy, topology quality and natural hand shape remain unapproved.'


def validate(path):
    path=manifest_path(path);directory=path.parent;manifest_hash=sha(path)
    manifest=json.loads(path.read_text());rows=manifest['cases'];side=manifest['side']
    if manifest.get('schema')!='hand-capabilities/1' or side not in ('L','R'):raise ValueError('Unsupported manifest/side')
    ids=[row['id'] for row in rows]
    if len(ids)!=len(set(ids)) or not {'neutral','wrist-only-control','forearm-rotation','wrist-flexion'}<=set(ids):
        raise ValueError('Required unique capability cases are missing')
    source=ROOT/'outputs/bodyweight/squat-technical.glb'
    if sha(source)!=manifest['source_sha256']:raise ValueError('Source GLB hash mismatch')
    baseline_path=ROOT/'outputs/equipment-library/goblet.glb';baseline_hash=sha(baseline_path)
    bg,bb=load(baseline_path);baseline=body(bg,bb)
    baseline_clip=Clip(bg,bb);baseline_world=baseline_clip.world(0)
    cases={}
    for entry in rows:
        file=candidate_path(directory,entry['glb'])
        if sha(file)!=entry['sha256']:raise ValueError('Case GLB hash mismatch: '+entry['id'])
        g,b=load(file)
        if any('matrix' in node for node in g['nodes']):raise ValueError('Clip does not decode matrix-node transforms')
        clip=Clip(g,b)
        if clip.duration>1e-8:raise ValueError('Capabilities require static time-zero exports')
        data=body(g,b);preserved=preservation(data,baseline)
        world=clip.world(0);posed=posed_vertices(data,world)
        cases[entry['id']]=dict(entry=entry,path=file,g=g,b=b,clip=clip,data=data,world=world,posed=posed,
                                local=local_matrices(clip),preservation=preserved)
    neutral=cases['neutral'];neutral_names=neutral['clip'].by_name
    regions=masks(neutral['data'],side);wrist_name='wrist.'+side
    descendants=[name for name in neutral['data']['names'] if name.endswith('.'+side) and name.startswith(('metacarpal','finger'))]
    if not descendants:raise ValueError('No hand descendant joints')
    results=[]
    for id_ in ids:
        case=cases[id_];data=case['data'];world=case['world'];clip=case['clip'];entry=case['entry']
        names={name:clip.by_name[name] for name in data['names']}
        parity=node_parity(entry['expectedPositions'],world,names)
        local_error=max(float(np.max(abs(case['local'][name]-neutral['local'][name]))) for name in descendants)
        orthonormal=0.;length_error=0.;length_count=0
        for name,index in names.items():
            rotation=np.asarray(world[index])[:3,:3]
            orthonormal=max(orthonormal,float(np.max(abs(rotation.T@rotation-np.eye(3)))),abs(float(np.linalg.det(rotation))-1))
            parent=clip.parent.get(index)
            if parent is not None and g_name(case['g'],parent) in data['names']:
                parent_name=g_name(case['g'],parent)
                length=np.linalg.norm(np.asarray(world[index])[:3,3]-np.asarray(world[parent])[:3,3])
                original=np.linalg.norm(np.asarray(baseline_world[baseline_clip.by_name[name]])[:3,3]-np.asarray(baseline_world[baseline_clip.by_name[parent_name]])[:3,3])
                length_error=max(length_error,float(abs(length-original)));length_count+=1
        articulation=None;cupping=None;core_mask=regions['core']
        if 'cupping' in entry:
            required=dict(joint='finger1-1.L',axis='thumb-plane',degrees=-20,base='forearm-rotation')
            if entry.get('articulation')!=required or side!='L':raise ValueError('Cupping must preserve the specified left thumb -20 base')
            cup_base=cases['thumb-plane-m20']
            if cup_base['entry'].get('articulation')!=required or 'cupping' in cup_base['entry']:
                raise ValueError('Cupping base must be isolated thumb-plane-m20')
            cupping,core_mask=cupping_errors(entry['cupping'],cup_base,case,regions)
        if 'articulation' in entry:
            articulation=articulation_errors(entry['articulation'],cases['forearm-rotation'],cup_base if cupping else case,side)
            local_error=cupping['maximum_local_matrix_error'] if cupping else articulation['maximum_local_matrix_error']
            if not cupping:core_mask=regions['nonthumb_core']
        core=rigid_core_error(neutral['posed'],case['posed'],neutral['world'][neutral_names[wrist_name]],world[names[wrist_name]],core_mask)
        metrics={name:deformation(data['attributes']['POSITION'],case['posed'],data['tri'],core_mask if name=='core' else regions[name])
                 for name in ('core','wrist_boundary','thumb_web','forearm')}
        checks=dict(preservation=True,bone_lengths=length_error<POSITION_TOLERANCE_M,
            orthonormal_transforms=orthonormal<MATRIX_TOLERANCE,blender_node_parity=parity['passed'],
            hand_local_dofs=local_error<MATRIX_TOLERANCE,rigid_core=core<POSITION_TOLERANCE_M,
            wrist_boundary_screen=screen(metrics['wrist_boundary']),thumb_web_screen=screen(metrics['thumb_web']))
        if articulation:
            metrics['thumb']=deformation(data['attributes']['POSITION'],case['posed'],data['tri'],regions['thumb'])
            checks['isolated_articulation']=articulation['passed']
            checks['thumb_screen']=screen(metrics['thumb'])
            articulation['self_intersection']=thumb_crossings(data,case['posed'],regions)
            checks['thumb_disjoint_crossings']=all(articulation['self_intersection'][key]['with_0_1mm_margin']==0 for key in ('palm','index'))
            spec=entry['articulation'];base=cases['forearm-rotation'];samples=[]
            degrees=float(spec['degrees']);angles=[0.]+[float(x*np.sign(degrees)) for x in np.arange(5,abs(degrees),5)]+[degrees]
            for angle in angles:
                target=base['world'] if angle==0 else articulation_target({**spec,'degrees':angle},base['world'],base['clip'].by_name,base['clip'].parent,side)[0]
                predicted=posed_vertices(base['data'],target)
                sample={key:deformation(data['attributes']['POSITION'],predicted,data['tri'],regions[key]) for key in ('thumb','thumb_web')}
                samples.append(dict(degrees=angle,deformation=sample,passed=all(screen(v) for v in sample.values())))
            articulation['analytic_intermediate_samples']=samples
            articulation['intermediate_scope']='Analytic 5-degree samples plus endpoint, not exported animation or continuous collision verification.'
            checks['thumb_intermediate_screens']=all(sample['passed'] for sample in samples)
        if cupping:
            articulation['expectation_scope']='Isolated thumb expectation checks the declared thumb base; cupping independently checks all candidate joint transforms and full-mesh skinning.'
            checks.update(cupping_transforms=cupping['passed'],thumb_pose_frozen=cupping['thumb_frozen'],
                cupping_deformation=cupping['deformation_passed'],cupping_crossings=cupping['crossings_passed'])
        support=support_metrics(entry,case['g'],case['b'],data,world,case['posed'],regions)
        if support:checks.update({'support_'+k:v for k,v in support['checks'].items()})
        endpoint=None
        if id_=='wrist-only-control':
            other=cases['forearm-rotation']
            endpoint=matched_endpoint(world[names[wrist_name]],other['world'][other['clip'].by_name[wrist_name]])
            checks['matched_control_endpoint']=endpoint['passed']
        results.append(dict(id=id_,glb_sha256=entry['sha256'],control=entry.get('control',False),
            status='PASS' if all(checks.values()) else 'PARTIAL',technical_pass=all(checks.values()),checks=checks,
            preservation=case['preservation'],blender_node_parity=parity,
            maximum_bone_length_change_m=length_error,bone_length_comparisons=length_count,
            maximum_orthonormal_component_error=orthonormal,unchanged_hand_local_joint_count=len(descendants)-(1 if articulation else 0)-(len(entry['cupping']['rotations']) if cupping else 0),
            maximum_hand_descendant_local_matrix_error=local_error,core_vertices=int(core_mask.sum()),articulation=articulation,cupping=cupping,
            maximum_rigid_core_position_error_m=core,deformation=metrics,support=support,matched_control_endpoint=endpoint,
            recorded_hand_frame=entry['handFrame'],causal_assessment=causal_assessment(checks,entry.get('control',False)),
            visual_approval='UNREVIEWED',anatomy_approved=False))
    if sha(path)!=manifest_hash or sha(baseline_path)!=baseline_hash or sha(source)!=manifest['source_sha256']:
        raise ValueError('Inputs changed during validation')
    for case in cases.values():
        if sha(case['path'])!=case['entry']['sha256']:raise ValueError('Candidate changed during validation')
    return dict(status='PASS' if all(r['technical_pass'] for r in results) else 'PARTIAL',diagnostics_complete=True,
        schema='hand-capabilities-validation/1',manifest_sha256=manifest_hash,baseline_glb_sha256=baseline_hash,
        source_glb_sha256=manifest['source_sha256'],validator_sha256=sha(__file__),cases=results,
        thresholds=dict(position_m=POSITION_TOLERANCE_M,rigid_matrix=MATRIX_TOLERANCE,minimum_edge_ratio=.5,
                        maximum_edge_ratio=2.,minimum_triangle_area_ratio=.1,contact_m=.005,penetration_m=.003),
        bilaterally_approved=False,human_approved=False,
        limitations=['Engineering region masks use exported skin weights, not anatomical ground truth.',
                    'Rest-edge deformation excludes edges shorter than0.5mm and rest areas≤1e-12m².',
                    'Rigid-core error is measured against neutral under the wrist rigid transform; boundary weighting is intentionally separate.',
                    'Bone lengths cover parent/child joint-origin distances; terminal bone tail lengths are not encoded by glTF.',
                    'Forearm metrics are reported separately; fixed transition screens do not certify natural shape or joint physiology.',
                    'No broad causal claim separates skin weights from topology without additional controlled evidence.'])


def g_name(g,index):
    return g['nodes'][index].get('name','')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('manifest',type=Path)
    args=parser.parse_args(argv);path=manifest_path(args.manifest);output=path.parent/'validation.json'
    output.write_text(json.dumps(dict(status='BUILDING',diagnostics_complete=False)))
    try:result=validate(path)
    except Exception as error:
        output.write_text(json.dumps(dict(status='FAIL',diagnostics_complete=False,error=str(error)),indent=2));raise
    output.write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
    for case in result['cases']:print(case['id'],case['status'],json.dumps(case['checks']))
    return 0 if result['status']=='PASS' else 2


if __name__=='__main__':sys.exit(main())
