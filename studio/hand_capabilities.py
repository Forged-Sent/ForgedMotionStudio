"""Isolated MPFB hand capabilities. No bilateral solve or source mesh edits."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LANE=ROOT/'outputs/hand-capabilities'
CASES=('neutral','wrist-only-control','forearm-rotation','wrist-flexion')
THUMB_CASES={f'thumb-plane-{sign}{angle}':dict(joint='finger1-1.L',axis='thumb-plane',degrees=direction*angle,base='forearm-rotation')
             for sign,direction in (('m',-1),('p',1)) for angle in (15,30)}
THUMB_CASES['thumb-plane-m20']=dict(joint='finger1-1.L',axis='thumb-plane',degrees=-20,base='forearm-rotation')
CUPPING_CASES={
    'cup-index-mcp':dict(rotations=[dict(joint='finger2-1.L',axis='digit-flexion',degrees=15)]),
    'cup-middle-mcp':dict(rotations=[dict(joint='finger3-1.L',axis='digit-flexion',degrees=15)]),
    'cup-pinky-mcp':dict(rotations=[dict(joint='finger5-1.L',axis='digit-flexion',degrees=15)]),
    'cup-middle-pip':dict(rotations=[dict(joint='finger3-2.L',axis='digit-flexion',degrees=15)]),
    'cup-pinky-ray':dict(rotations=[dict(joint='metacarpal4.L',axis='palm-longitudinal',degrees=-10)]),
    'cup-ring-ray':dict(rotations=[dict(joint='metacarpal3.L',axis='palm-longitudinal',degrees=-10)]),
}
DEFAULT_CUPPING_TESTS=tuple(CUPPING_CASES)
CUPPING_CASES['cup-composite']=dict(
    requires=['cup-ring-ray','cup-pinky-ray','cup-index-mcp','cup-middle-mcp','cup-middle-pip','cup-pinky-mcp'],
    rotations=[rotation.copy() for name in ('cup-ring-ray','cup-pinky-ray','cup-index-mcp','cup-middle-mcp','cup-middle-pip','cup-pinky-mcp')
               for rotation in CUPPING_CASES[name]['rotations']])
# New closure probes are opt-in, preserving the original six-case experiment.
CLOSURE_CASES={
    'close-ring-mcp':dict(rotations=[dict(joint='finger4-1.L',axis='digit-flexion',degrees=15)]),
    **{f'close-{name}-pip':dict(rotations=[dict(joint=f'finger{digit}-2.L',axis='digit-flexion',degrees=15)])
       for digit,name in ((2,'index'),(4,'ring'),(5,'pinky'))},
    **{f'close-{name}-dip':dict(rotations=[dict(joint=f'finger{digit}-3.L',axis='distal-flexion',degrees=10)])
       for digit,name in ((2,'index'),(3,'middle'),(4,'ring'),(5,'pinky'))},
}
CUPPING_CASES.update(CLOSURE_CASES)
CUPPING_CASES['close-composite']=dict(
    requires=['cup-composite',*CLOSURE_CASES],
    rotations=[r.copy() for case in ['cup-composite',*CLOSURE_CASES]
               for r in CUPPING_CASES[case]['rotations']])


def cupping_child(joint):
    finger=re.fullmatch(r'finger([2-5])-([12])\.L',joint)
    if finger:return f'finger{finger[1]}-{int(finger[2])+1}.L'
    metacarpal=re.fullmatch(r'metacarpal([1-4])\.L',joint)
    if metacarpal:return f'finger{int(metacarpal[1])+1}-1.L'
    raise ValueError('Unsupported finger/palm joint')


def flexion_direction_pair(joint,axis):
    """Terminal glTF joints have no tail: use incoming phalanx as an explicit proxy."""
    if axis=='distal-flexion' and re.fullmatch(r'finger[2-5]-3\.L',joint):
        return joint.replace('-3.L','-2.L'),joint
    if axis=='digit-flexion':return joint,cupping_child(joint)
    raise ValueError('Unsupported flexion axis/joint pair')


def output_path(run):
    if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,60}',run):raise ValueError('Run must be a simple new name')
    return LANE/run


def unit(x):
    x=np.asarray(x,float);length=np.linalg.norm(x)
    if not np.isfinite(length) or length<1e-10:raise ValueError('Degenerate hand frame')
    return x/length


def signed_roll(normal,target,axis):
    axis=unit(axis);a=unit(normal-axis*np.dot(normal,axis));b=unit(target-axis*np.dot(target,axis))
    return math.atan2(np.dot(axis,np.cross(a,b)),np.clip(np.dot(a,b),-1,1))


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def support_prerequisites(run,required=('neutral','forearm-rotation','wrist-flexion')):
    folder=output_path(run)
    manifest=folder/'manifest.json';validation=folder/'validation.json';review=folder/'visual-review.json'
    v=json.loads(validation.read_text());r=json.loads(review.read_text())
    if v['manifest_sha256']!=digest(manifest) or r['manifest_sha256']!=digest(manifest) or r['validation_sha256']!=digest(validation):
        raise ValueError('Stale single-hand prerequisites')
    m=json.loads(manifest.read_text())
    for entry in m['cases']:
        file=(folder/entry['glb']).resolve()
        if file.parent!=folder.resolve() or digest(file)!=entry['sha256']:
            raise ValueError('Changed prerequisite GLB')
    reports=[p for p in (folder/'capture').rglob('report.json') if digest(p)==r.get('browser_report_sha256')]
    if len(reports)!=1:raise ValueError('Missing or ambiguous reviewed browser evidence')
    browser=json.loads(reports[0].read_text())
    if browser['status']!='PASS' or digest(manifest) not in browser['file_sha256'].values():
        raise ValueError('Browser evidence does not match prerequisites')
    for id_ in required:
        if not next(c for c in v['cases'] if c['id']==id_)['technical_pass'] or not r['cases'][id_]['visual'].startswith('PASS'):
            raise ValueError('Required pose technical/visual review must pass first: '+id_)
    return dict(run=run,manifest_sha256=digest(manifest),validation_sha256=digest(validation),visual_review_sha256=digest(review),
                review_scope='Assistant engineering visual review only; human approval pending; bilateral work remains blocked')


def require_reviewed_poses(rows,prerequisites,required=('neutral','forearm-rotation','wrist-flexion')):
    """New recipes must not inherit an older pose's visual review."""
    path=output_path(prerequisites['run'])/'manifest.json'
    if digest(path)!=prerequisites['manifest_sha256']:raise ValueError('Prerequisites changed during build')
    previous={c['id']:c['sha256'] for c in json.loads(path.read_text())['cases']}
    current={c['id']:c['sha256'] for c in rows}
    for id_ in required:
        if current.get(id_)!=previous[id_]:raise ValueError('Changed pose requires fresh visual review: '+id_)


def reviewed_component_groups(runs,components):
    """Resolve each required pose to exactly one reviewed source, never first-match."""
    runs=[runs] if isinstance(runs,str) else list(runs)
    if not runs or len(set(runs))!=len(runs):raise ValueError('Component source runs must be unique')
    available={run:{c['id'] for c in json.loads((output_path(run)/'manifest.json').read_text())['cases']} for run in runs}
    required={run:[] for run in runs}
    for component in components:
        owners=[run for run in runs if component in available[run]]
        if len(owners)!=1:raise ValueError('Missing or ambiguous reviewed component: '+component)
        required[owners[0]].append(component)
    if any(not ids for ids in required.values()):raise ValueError('Unused component source')
    return [dict(review=support_prerequisites(run,tuple(ids)),required=ids) for run,ids in required.items()]


def support_translation(points,palm_mask,hand_mask,center,axis,long,normal):
    """Bounded equipment-only placement over the measured palm.

    For each of nine centerlines within the palm, lift the unchanged convex
    cylinder envelopes above every body vertex. Select the smallest palm gap.
    Independent validation uses actual exported triangles, not this placement fit.
    """
    points=np.asarray(points);center=np.asarray(center)
    u=(points-center)@axis;v=(points-center)@long;n=(points-center)@normal
    candidates=[]
    for shift in np.linspace(-.015,.045,9):
        in_strip=hand_mask&(abs(v-shift)<.055)
        if not in_strip.any():continue
        lateral=(u[in_strip].min()+u[in_strip].max())/2
        height=-np.inf
        for c,half,radius in ((0,.075,.017),(-.098,.0275,.055),(.098,.0275,.055)):
            inside=(abs(u-lateral-c)<=half)&(abs(v-shift)<radius)
            if inside.any():height=max(height,float(np.max(n[inside]+np.sqrt(np.maximum(0,radius**2-(v[inside]-shift)**2)))))
        if not np.isfinite(height):continue
        height+=.0004 # envelope clearance; the resulting palm gap may still FAIL
        eligible=palm_mask&(abs(u-lateral)<.0705)
        gaps=np.sqrt((v[eligible]-shift)**2+(n[eligible]-height)**2)-.017
        if not len(gaps):continue
        gap=float(np.min(abs(gaps)))
        candidates.append(dict(shift_m=float(shift),lateral_m=float(lateral),height_m=float(height),palm_vertex_gap_m=gap))
    if not candidates:raise ValueError('No palm placement candidates')
    best=min(candidates,key=lambda c:(c['palm_vertex_gap_m'],abs(c['shift_m'])))
    return center+axis*best['lateral_m']+long*best['shift_m']+normal*best['height_m'],dict(selected=best,candidates=candidates)


def lower_head_base_translation(points,palm_mask,center,across,long,normal):
    """Separate upright contact fixture; the unchanged negative-X head rests on palm.

    Only rigid equipment placement changes. Conservative circular envelopes avoid
    body vertices; independent validation measures the actual polygonal endcap.
    This is not the shaft fixture or a goblet grip, and is not a force simulation.
    """
    points=np.asarray(points);center=np.asarray(center)
    u=(points-center)@across;v=(points-center)@long;n=(points-center)@normal
    candidates=[]
    for shift in np.linspace(-.015,.045,9):
        for lateral in (-.015,0.,.015):
            radius=np.hypot(u-lateral,v-shift)
            body=radius<.055;palm=palm_mask&(radius<.054)
            if not body.any() or not palm.any():continue
            height=float(n[body].max())+.0004
            gap=height-float(n[palm].max())
            candidates.append(dict(shift_m=float(shift),lateral_m=lateral,height_m=height,palm_vertex_gap_m=gap))
    if not candidates:raise ValueError('No lower-head palm placement')
    best=min(candidates,key=lambda c:(round(c['palm_vertex_gap_m'],8),c['shift_m']**2+c['lateral_m']**2))
    position=center+across*best['lateral_m']+long*best['shift_m']+normal*(best['height_m']+.1255)
    return position,dict(selected=best,candidates=candidates,scope='Upright lower-head endcap; distinct from horizontal shaft support')


def export_run(run,support_from=None,thumb_tests=False,thumb_support_from=None,thumb_pose=None,
               cup_tests=False,cup_support_from=None,cup_pose=None,cup_combine_from=None,cup_test_poses=None,support_surface='shaft'):
    import bpy
    from mathutils import Vector,Matrix,Quaternion
    prerequisites=support_prerequisites(support_from) if support_from else None
    if (thumb_tests or thumb_support_from) and not prerequisites:raise ValueError('Thumb work requires reviewed neutral/wrist prerequisites')
    if thumb_tests and thumb_support_from:raise ValueError('Review isolated thumb tests before equipment support')
    if (thumb_pose is not None)!=(thumb_support_from is not None) or thumb_pose is not None and thumb_pose not in THUMB_CASES:
        raise ValueError('Select a known isolated thumb pose with its reviewed run')
    thumb_review=support_prerequisites(thumb_support_from,(thumb_pose,)) if thumb_support_from else None
    cupping_requested=cup_tests or cup_support_from or cup_combine_from
    if cupping_requested and (not thumb_review or thumb_pose!='thumb-plane-m20' or thumb_tests):
        raise ValueError('Cupping requires the reviewed, fixed -20 degree thumb pose')
    if sum(bool(x) for x in (cup_tests,cup_support_from,cup_combine_from))>1:raise ValueError('Select one cupping stage')
    if cup_test_poses and (not cup_tests or len(set(cup_test_poses))!=len(cup_test_poses)
        or any(k not in CUPPING_CASES or CUPPING_CASES[k].get('requires') for k in cup_test_poses)):
        raise ValueError('Selected isolated cupping tests must be unique known single cases')
    if bool(cup_pose)!=bool(cup_support_from or cup_combine_from) or cup_pose and cup_pose not in CUPPING_CASES:
        raise ValueError('Select a known cupping pose and its prerequisite review')
    components=CUPPING_CASES[cup_pose].get('requires',[]) if cup_pose else []
    if cup_combine_from and not components:raise ValueError('Composition requires reviewed isolated components')
    cup_review=support_prerequisites(cup_support_from,(cup_pose,)) if cup_support_from else None
    component_reviews=reviewed_component_groups(cup_combine_from,components) if cup_combine_from else []
    if support_surface not in ('shaft','lower-head-base') or support_surface=='lower-head-base' and not cup_review:
        raise ValueError('Lower-head fixture requires separately reviewed cupping')
    out=output_path(run);out.mkdir(parents=True,exist_ok=False)
    source=ROOT/'outputs/bodyweight/squat-technical.glb'
    source_hash=digest(source);script_hash=digest(__file__)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Retain the already-reviewed fixture sample: imported frame 1 at 24 fps.
    # Export is one held key; this is not a new 30-fps source-motion sample.
    bpy.context.scene.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(source),bone_heuristic='BLENDER')
    scene=bpy.context.scene;scene.render.fps=30;scene.frame_set(1)
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    body=next(o for o in scene.objects if o.type=='MESH')
    rig.animation_data_clear();scene.frame_start=0;scene.frame_end=0
    # Keep the source standing body; one arm only is an isolated test fixture.
    for bone in rig.pose.bones:
        if bone.name.endswith('.L') and bone.name.startswith(('upperarm','lowerarm','wrist','metacarpal','finger')):
            bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    def swing(bone,target):
        current=bone.matrix.to_quaternion();direction=current@Vector((0,1,0))
        q=direction.rotation_difference(Vector(target))
        bone.rotation_mode='QUATERNION'
        bone.matrix=Matrix.Translation(bone.head)@(q@current).to_matrix().to_4x4()
        bpy.context.view_layer.update()
    for name in ('upperarm01.L','upperarm02.L'):swing(rig.pose.bones[name],(0,0,-1))
    for name in ('lowerarm01.L','lowerarm02.L'):swing(rig.pose.bones[name],(0,-1,0))
    neutral={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
    def frame():
        wrist=rig.pose.bones['wrist.L'].head
        middle=rig.pose.bones['finger3-1.L'].head
        span=rig.pose.bones['finger2-1.L'].head-rig.pose.bones['finger5-1.L'].head
        long=(middle-wrist).normalized();normal=long.cross(span).normalized()
        return long,normal,normal.cross(long).normalized()
    long,normal,across=frame()
    forearm=rig.pose.bones['lowerarm02.L'].matrix.to_quaternion()@Vector((0,1,0))
    angle=signed_roll(np.array(normal),np.array([0,0,1]),np.array(forearm))
    lengths=[rig.data.bones[n].length for n in ('lowerarm01.L','lowerarm02.L')]
    split=lengths[0]/sum(lengths)
    C=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
    def twist(name,radians,axis=None):
        bone=rig.pose.bones[name];q=bone.matrix.to_quaternion();axis=q@Vector((0,1,0)) if axis is None else axis
        bone.rotation_mode='QUATERNION'
        bone.matrix=Matrix.Translation(bone.head)@(Quaternion(axis,radians)@q).to_matrix().to_4x4()
        bpy.context.view_layer.update()
    rows=[]
    thumb_ids=tuple(THUMB_CASES) if thumb_tests else ((thumb_pose,) if thumb_review else ())
    cup_ids=(tuple(cup_test_poses) if cup_test_poses else DEFAULT_CUPPING_TESTS) if cup_tests else tuple(components)+(cup_pose,) if cup_combine_from else (cup_pose,) if cup_support_from else ()
    support_ids=('one-hand-support',) if prerequisites and not (thumb_tests or cup_tests or cup_combine_from) else ()
    for id_ in CASES+thumb_ids+cup_ids+support_ids:
        rig.animation_data_clear()
        for bone in rig.pose.bones:bone.matrix_basis=neutral[bone.name]
        bpy.context.view_layer.update()
        if id_=='wrist-only-control':twist('wrist.L',angle,forearm)
        elif id_ in ('forearm-rotation','wrist-flexion','one-hand-support') or id_ in THUMB_CASES or id_ in CUPPING_CASES:
            twist('lowerarm01.L',angle*split);twist('lowerarm02.L',angle*(1-split))
        if id_=='wrist-flexion':
            long,normal,across=frame();wrist=rig.pose.bones['wrist.L']
            q=Quaternion(across,math.radians(20))@wrist.matrix.to_quaternion()
            wrist.matrix=Matrix.Translation(wrist.head)@q.to_matrix().to_4x4();bpy.context.view_layer.update()
        cup_recipe=CUPPING_CASES.get(id_,CUPPING_CASES.get(cup_pose) if id_=='one-hand-support' else None)
        articulation=THUMB_CASES.get(id_,THUMB_CASES.get(thumb_pose) if id_=='one-hand-support' or cup_recipe else None)
        if articulation:
            require_reviewed_poses(rows,prerequisites)
            long,normal,across=frame()
            direction=(rig.pose.bones['finger1-2.L'].head-rig.pose.bones['finger1-1.L'].head).normalized()
            axis=direction.cross(normal).normalized()
            twist('finger1-1.L',math.radians(articulation['degrees']),axis)
        fixed_frame=None
        if cup_recipe:
            require_reviewed_poses(rows,thumb_review,(thumb_pose,))
            if id_==cup_pose:
                for group in component_reviews:require_reviewed_poses(rows,group['review'],tuple(group['required']))
            long,normal,across=frame()
            fixed_frame=(long.copy(),normal.copy(),across.copy())
            fixed_focus=(rig.pose.bones['wrist.L'].head+rig.pose.bones['finger3-3.L'].tail)/2
            fixed_center=(rig.pose.bones['wrist.L'].head+sum((rig.pose.bones[f'finger{i}-1.L'].head for i in (2,3,4,5)),Vector())/4)/2
            for rotation in cup_recipe['rotations']:
                name=rotation['joint']
                if rotation['axis']=='palm-longitudinal':axis=long
                else:
                    proximal,distal=flexion_direction_pair(name,rotation['axis'])
                    direction=(rig.pose.bones[distal].head-rig.pose.bones[proximal].head).normalized()
                    axis=direction.cross(normal).normalized()
                twist(name,math.radians(rotation['degrees']),axis)
        placement=None
        if id_=='one-hand-support':
            require_reviewed_poses(rows,prerequisites)
            if thumb_review:require_reviewed_poses(rows,thumb_review,(thumb_pose,))
            if cup_review:require_reviewed_poses(rows,cup_review,(cup_pose,))
            long,normal,across=fixed_frame or frame()
            evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
            if len(mesh.vertices)!=len(body.data.vertices):raise ValueError('Unexpected topology change')
            transform=rig.matrix_world.inverted()@body.matrix_world
            points=np.array([transform@v.co for v in mesh.vertices]);evaluated.to_mesh_clear()
            group_names={g.index:g.name for g in body.vertex_groups}
            def mask(prefixes):return np.array([sum(g.weight for g in v.groups if group_names[g.group].endswith('.L') and group_names[g.group].startswith(prefixes))>.5 for v in body.data.vertices])
            palm=mask(('wrist','metacarpal'));hand=mask(('wrist','metacarpal','finger'))
            center=fixed_center if fixed_frame else (rig.pose.bones['wrist.L'].head+sum((rig.pose.bones[f'finger{i}-1.L'].head for i in (2,3,4,5)),Vector())/4)/2
            if support_surface=='shaft':position,placement=support_translation(points,palm,hand,np.array(center),np.array(across),np.array(long),np.array(normal))
            else:position,placement=lower_head_base_translation(points,palm,np.array(center),np.array(across),np.array(long),np.array(normal))
            before=set(scene.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'outputs/equipment-library/dumbbell.glb'))
            equipment=next(o for o in scene.objects if o not in before and o.type=='MESH');equipment.name='Dumbbell'
            rotation=Matrix(np.column_stack([across,-long,normal] if support_surface=='shaft' else [normal,across,-long]).tolist()).to_4x4()
            equipment.matrix_world=rig.matrix_world@Matrix.Translation(Vector(position))@rotation
        for bone in rig.pose.bones:
            bone.rotation_mode='QUATERNION'
            for channel in ('location','rotation_quaternion','scale'):bone.keyframe_insert(channel,frame=0)
        bpy.context.view_layer.update()
        long,normal,across=fixed_frame or frame()
        focus=fixed_focus if fixed_frame else (rig.pose.bones['wrist.L'].head+rig.pose.bones['finger3-3.L'].tail)/2
        context=(rig.pose.bones['upperarm01.L'].head+rig.pose.bones['wrist.L'].head)/2
        positions={p.name:list(C@(rig.matrix_world@p.head)) for p in rig.pose.bones}
        file=out/(id_+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',export_animations=True,
            export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True,
            export_skins=True,export_morph=False,export_rest_position_armature=True)
        rows.append(dict(id=id_,name='Wrist bend (20 degrees)' if id_=='wrist-flexion' else id_.replace('-',' ').title(),glb=file.name,sha256=digest(file),
            focus=list(C@(rig.matrix_world@focus)),contextFocus=list(C@(rig.matrix_world@context)),contextDistance=1.15,
            handFrame=dict(longitudinal=list(C@rig.matrix_world.to_3x3()@long),normal=list(C@rig.matrix_world.to_3x3()@normal),across=list(C@rig.matrix_world.to_3x3()@across)),
            expectedPositions=positions,roll_degrees=math.degrees(angle) if id_!='neutral' else 0,
            wrist_bend_degrees=20 if id_=='wrist-flexion' else 0,
            statuses=dict(technical='pending',visual='pending',human='unreviewed'),
            control=id_=='wrist-only-control'))
        if placement:
            rows[-1].update(name='One-hand shaft support (diagnostic)' if support_surface=='shaft' else 'Upright lower-head palm support (diagnostic)',supportSurface=support_surface,placement=placement,
                notes='Static equipment contact fixture; support requires independent technical and visual review. No force simulation or goblet technique is claimed.')
        if articulation:
            rows[-1]['articulation']=articulation
            rows[-1]['notes']='Single thumb-root rotation in its measured plane; all other local hand transforms unchanged. '+rows[-1].get('notes','No equipment; isolated articulation test, not an anatomical range claim.')
        if cup_recipe:
            rows[-1]['cupping']=dict(base='thumb-plane-m20',rotations=cup_recipe['rotations'])
            rows[-1]['notes']='Fixed validated thumb joint pose; only declared finger/metacarpal rotations change. Camera and equipment reference frame are frozen to the thumb baseline. Mixed-weight skin may move and is validated separately. '+('Equipment support requires separate review; no force or exercise approval.' if placement else 'Isolated static cupping study; no equipment.')
            if placement and support_surface=='lower-head-base':rows[-1]['notes']+=' Upright dumbbell rests on its lower flat head; this is a distinct support contact, not a shaft hold or goblet grip.'
    if digest(source)!=source_hash or digest(__file__)!=script_hash:raise ValueError('Inputs changed during build')
    result=dict(schema='hand-capabilities/1',source_sha256=source_hash,script_sha256=script_hash,
                source_sample_time_s=1/24,source_import_fps=24,
                cameraDistance=.65,cases=rows,side='L',split_forearm_proximal_fraction=split,
                scope='Static single-hand engineering diagnostics. No bilateral grip, movement or anatomy approval.',
                prerequisites=dict(neutral='pending',wrist='pending',one_hand_support='not generated'),bilateral_allowed=False)
    if prerequisites:result['support_prerequisites']=prerequisites;result['prerequisites']['one_hand_support']='pending validation and visual review'
    if thumb_tests:result['prerequisites']['one_hand_support']='blocked until isolated thumb technical/visual review'
    if thumb_review:result['thumb_prerequisites']=thumb_review
    if cup_review:result['cupping_prerequisites']=cup_review
    if len(component_reviews)==1:result['component_prerequisites']=component_reviews[0]['review']
    elif component_reviews:result['component_prerequisite_groups']=component_reviews
    if cup_tests or cup_combine_from:result['prerequisites']['one_hand_support']='blocked until cupping technical/visual review'
    result['tool_versions']=dict(blender=bpy.app.version_string,numpy=np.__version__)
    result['rig_degrees_of_freedom']={p.name:dict(rotation_mode=p.rotation_mode,
        locked_rotation=list(p.lock_rotation),constraints=len(p.constraints),parent=p.parent.name if p.parent else None)
        for p in rig.pose.bones if p.name.endswith('.L') and p.name.startswith(('lowerarm','wrist','metacarpal','finger'))}
    shutil.copytree(ROOT/'outputs/bodyweight/licenses',out/'licenses')
    shutil.copy2(ROOT/'outputs/bodyweight/ATTRIBUTION.md',out/'ATTRIBUTION.md')
    (out/'manifest.json').write_text(json.dumps(result,indent=2))
    print(out/'manifest.json')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--support-from')
    parser.add_argument('--thumb-tests',action='store_true');parser.add_argument('--thumb-support-from');parser.add_argument('--thumb-pose')
    parser.add_argument('--cup-tests',action='store_true');parser.add_argument('--cup-support-from');parser.add_argument('--cup-pose');parser.add_argument('--cup-combine-from',action='append')
    parser.add_argument('--cup-test-pose',action='append',dest='cup_test_poses')
    parser.add_argument('--support-surface',choices=('shaft','lower-head-base'),default='shaft')
    options=parser.parse_args(args);export_run(options.run,options.support_from,options.thumb_tests,options.thumb_support_from,options.thumb_pose,
        options.cup_tests,options.cup_support_from,options.cup_pose,options.cup_combine_from,options.cup_test_poses,options.support_surface)
