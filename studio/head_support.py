"""MPFB upper-head support preset; implementation assumptions, not source poses.

The asset dimensions and character rest mesh remain unchanged. Thumb root is
finger1-1, not metacarpal1 (which supports the index finger in this rig).
"""
import json
import math
import os
import numpy as np

STRATEGIES = {
    'tilted': dict(palm_lateral_m=.061,palm_height_above_center_m=.050,palm_tilt_degrees=25.,finger_flex_degrees=[12.,32.,20.],palm_frame='tilted'),
    'knuckle-rim': dict(palm_lateral_m=.052,palm_height_above_center_m=.023,palm_tilt_degrees=10.,finger_flex_degrees=[20.,45.,25.],palm_frame='tilted'),
    'underside-front': dict(palm_lateral_m=.036,palm_height_above_center_m=.052,palm_tilt_degrees=90.,finger_flex_degrees=[32.,40.,25.],palm_frame='front'),
    'underside-rim': dict(palm_lateral_m=.116,palm_height_above_center_m=.050,palm_tilt_degrees=90.,finger_flex_degrees=[85.,5.,5.],palm_frame='rim'),
}
STRATEGY=os.environ.get('FMS_HEAD_SUPPORT_STRATEGY','tilted')
if STRATEGY not in STRATEGIES:raise ValueError('Unknown bounded head-support strategy')
PRESET = dict(id='dumbbell-goblet-head-support', revision=1,strategy=STRATEGY,
    **STRATEGIES[STRATEGY],thumb_flex_degrees=[8.,12.,10.],
    contact_surface='Upper head underside and lateral rim, not shaft',
    evidence='Visible upper-head cradle; hidden thumb opposition is an unverified engineering assumption')


def frame_rotation(longitudinal, knuckle_span, side_sign, tilt_degrees=25.,palm_frame='tilted'):
    longitudinal=np.array(longitudinal,float);longitudinal/=np.linalg.norm(longitudinal)
    normal=np.cross(longitudinal,np.array(knuckle_span))*side_sign
    normal/=np.linalg.norm(normal)
    rest=np.column_stack([longitudinal,normal,np.cross(longitudinal,normal)])
    angle=math.radians(tilt_degrees)
    if palm_frame in ('rim','front'):
        direction=np.array([-side_sign,0.,0.]) if palm_frame=='rim' else np.array([0.,-1.,0.])
        support=np.array([0.,0.,1.])
    else:
        direction=np.array([side_sign*math.sin(angle),0.,math.cos(angle)])
        support=np.array([-side_sign*math.cos(angle),0.,math.sin(angle)])
    return np.column_stack([direction,support,np.cross(direction,support)])@rest.T


def apply(rig,body,center,existing,out):
    import bpy
    from mathutils import Vector,Matrix,Quaternion
    from goblet_build import elbow_position
    for side,sign in [('L',1),('R',-1)]:
        suffix='.'+side;wrist=rig.pose.bones['wrist'+suffix]
        # Remove the inherited bodyweight finger pose before transporting rest axes.
        for bone in rig.pose.bones:
            if bone.name.endswith(suffix) and bone.name.startswith(('metacarpal','finger')):
                bone.matrix_basis=Matrix.Identity(4)
        restdir=rig.data.bones['finger3-1'+suffix].head_local-wrist.bone.head_local
        across=rig.data.bones['finger2-1'+suffix].head_local-rig.data.bones['finger5-1'+suffix].head_local
        rotation=Matrix(frame_rotation(restdir,across,sign,PRESET['palm_tilt_degrees'],PRESET['palm_frame']).tolist())
        rest_palm=(wrist.bone.head_local+sum((rig.data.bones[f'finger{f}-1'+suffix].head_local for f in (2,3,4,5)),Vector())/4)/2
        contact=center+Vector((sign*PRESET['palm_lateral_m'],0,PRESET['palm_height_above_center_m']))
        target=contact-rotation@(rest_palm-wrist.bone.head_local)
        shoulder=rig.pose.bones['upperarm01'+suffix].head.copy()
        upper=sum(rig.data.bones[n+suffix].length for n in ('upperarm01','upperarm02'))
        lower=sum(rig.data.bones[n+suffix].length for n in ('lowerarm01','lowerarm02'))
        elbow=Vector(elbow_position(shoulder,target,upper,lower,shoulder+Vector((sign*.12,-.08,-.5))))
        for prefix,direction in [('upperarm',(elbow-shoulder).normalized()),('lowerarm',(target-elbow).normalized())]:
            for segment in ('01','02'):existing.aim_bone(rig.pose.bones[prefix+segment+suffix],direction,0)
        wrist.rotation_mode='QUATERNION'
        wrist.matrix=Matrix.Translation(wrist.head)@(rotation@wrist.bone.matrix_local.to_3x3()).to_4x4()
        bpy.context.view_layer.update()
        # Flex each digit around its transported palm axis, keeping inherited roll.
        # No world-space aiming from unrelated rest axes and no segment reversals.
        normal=rotation@Vector(np.cross(np.array(restdir.normalized()),np.array(across))*sign)
        normal.normalize()
        for finger in range(1,6):
            angles=PRESET['thumb_flex_degrees'] if finger==1 else PRESET['finger_flex_degrees']
            for segment,angle in enumerate(angles,1):
                bone=rig.pose.bones[f'finger{finger}-{segment}'+suffix]
                current=bone.matrix.to_quaternion()
                direction=current@Vector((0,1,0))
                axis=direction.cross(normal).normalized()
                desired=Quaternion(axis,math.radians(angle))@current
                bone.rotation_mode='QUATERNION'
                bone.matrix=Matrix.Translation(bone.head)@desired.to_matrix().to_4x4()
                bpy.context.view_layer.update()
    (out/'grip-preset.json').write_text(json.dumps(PRESET,indent=2))


def metadata(static):
    return dict(id=PRESET['id'],name='Experimental upper-head support goblet squat',
        gripRecipe=PRESET,staticPrototype=static,
        duration=0 if static else 3,end_time=0 if static else 3,frames=1 if static else 91,
        scope='Already-held stationary grip prototype; no repetition or pickup.' if static else 'Already-held setup plus synthetic repetition; no pickup or approved instruction.',
        setupSteps=['Begins already holding the dumbbell; no pickup demonstrated.',
                    'Target: upper-head support. This prototype has failed contact checks; it is not a successful hold.',
                    'Hidden thumb contact is an implementation assumption. Standing source pose retained; no new squat playback.'],
        visualLimitations=['Smoother thumb web does not resolve floating fingers, intersections or wrist posture. Static investigation only.'],
        referenceVariation='dumbbell-goblet-head-support',technical='pending',visual='pending')
