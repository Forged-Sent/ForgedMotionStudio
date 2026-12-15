"""Portable baked cycle along one fixed pose path; no reusable-library fitting.

Approximation to the exact authoring surface is measured separately from native
or browser decoder parity. This helper does not establish either parity gate.
"""
from pathlib import Path
import numpy as np
from hand_deformation_lab import ROOT, masks, sha
from hand_reference_contours import hybrid
from hand_reusable import correction
from hand_reusable_export import sparse
from hand_cycle import blend
from hand_lab_export import add
from hand_lab_validate import LabClip, self_crossings
from hand_cycle_validate import prepare_deformation, measure_deformation
from heatsy_gltf import accessor, save


def reference_errors(actual,expected):
    """Fail closed at every reference probe, including between stored keys."""
    actual=np.asarray(actual);expected=np.asarray(expected)
    if actual.shape!=expected.shape or actual.ndim!=2 or actual.shape[1]!=3 or not len(actual):
        raise ValueError('Invalid reference correspondence arrays')
    if not np.isfinite(actual).all() or not np.isfinite(expected).all():
        raise ValueError('Nonfinite reference correspondence')
    errors=np.linalg.norm(actual-expected,axis=1)
    if not np.isfinite(errors).all():raise ValueError('Nonfinite reference error')
    return errors


def export_cycle(case, data, translations, runtime, target, path, steps=65):
    """Export a six-second open/target/open cycle and return decoded evidence.

    ``target`` maps allowed digit joints to endpoint angles in degrees. The
    caller owns publication of the returned report and all acceptance decisions.
    Only a new GLB at ``path`` is written; existing files are never replaced.
    """
    from hand_mcp_web import skeleton_case
    path=Path(path).resolve();root=(ROOT/'outputs/hand-capabilities').resolve()
    if path.suffix!='.glb' or path.parent.parent!=root or not path.parent.name.startswith('deform-'):
        raise ValueError('Cycle output must be a new lab-run GLB')
    if path.exists():raise FileExistsError(path)
    if type(steps) is not int or steps<2:raise ValueError('At least two basis states required')
    if not target or set(target)-set(case['axes']) or not np.isfinite(list(target.values())).all():
        raise ValueError('Invalid endpoint joint coordinates')
    if runtime['attributes']['WEIGHTS_0'].shape[1]!=4 or not np.array_equal(runtime['ibm'],data['ibm']):
        raise ValueError('Runtime four-influence skin must use the calibrated binds')
    # Keep the compact spatial basis, but reduce temporal interpolation error.
    # The 30fps trial exceeded10um between keys despite sub-micron basis error.
    times=np.arange(721,dtype=float)/120
    poses=[{name:float(angle*blend(t)) for name,angle in target.items()} for t in times]
    g,b,node,mesh,primitive=skeleton_case(case,data,translations,poses,times,path.stem)
    # The morph inverse is valid only for the exact skin serialized below.
    for name in ('POSITION','JOINTS_0','WEIGHTS_0'):
        if not np.array_equal(accessor(g,b,primitive['attributes'][name]),runtime['attributes'][name]):
            raise ValueError('Serialized runtime skin differs from correction skin: '+name)
    selection=masks(case['data'],'L')['nonthumb_core'];minimum=float('inf');targets=[]
    for u in np.linspace(0.,1.,steps):
        angles={name:float(angle*u) for name,angle in target.items()}
        p,n,singular=correction(case,runtime,translations,angles,selection,reference=data)
        if not np.isfinite(p).all() or not np.isfinite(n).all():raise ValueError('Nonfinite morph basis')
        minimum=min(minimum,singular)
        targets.append(dict(POSITION=sparse(g,b,p),NORMAL=sparse(g,b,n)))
    primitive['targets']=targets;mesh['weights']=[1.]+[0.]*(steps-1)
    mesh.setdefault('extras',{})['targetNames']=[f'path-{k:03d}' for k in range(steps)]
    mesh['extras']['scope']='Fixed-path morph bake; no arbitrary-pose or reusable corrective claim'
    weights=np.zeros((len(times),steps))
    for i,t in enumerate(times):
        value=float(np.clip(blend(t),0.,1.))*(steps-1);lo=min(int(value),steps-2);fraction=value-lo
        weights[i,lo]=1-fraction;weights[i,lo+1]=fraction
    if np.min(weights)<0 or np.max(weights)>1 or not np.allclose(weights.sum(axis=1),1.,atol=1e-12):
        raise ValueError('Invalid convex path weights')
    animation=g['animations'][0]
    if any(ch['target']['path']=='weights' for ch in animation['channels']):raise ValueError('Unexpected preexisting morph channel')
    sampler=len(animation['samplers'])
    animation['samplers'].append(dict(input=add(g,b,times,'SCALAR'),output=add(g,b,weights.ravel(),'SCALAR'),interpolation='LINEAR'))
    animation['channels'].append(dict(sampler=sampler,target=dict(node=node,path='weights')))
    if path.exists():raise FileExistsError(path)
    save(path,g,b)
    clip=LabClip(path);rest=case['data']['attributes']['POSITION'];hand=masks(case['data'],'L')['hand']
    prepared=prepare_deformation(rest,case['data']['tri'],hand)
    _,weld=np.unique(np.round(rest,7),axis=0,return_inverse=True)
    faces=case['data']['tri'][np.all(hand[case['data']['tri']],axis=1)]
    rows=[];collisions=[];approximation_max=0.;approximation_squared=0.;sample_count=0
    for t in np.linspace(0.,6.,361):
        actual=clip.posed(float(t))
        if not np.isfinite(actual).all():raise ValueError('Nonfinite decoded geometry')
        metrics=measure_deformation(actual,prepared)
        expected=hybrid(case,data,translations,{name:float(angle*blend(t)) for name,angle in target.items()},runtime)
        errors=reference_errors(actual,expected)
        error=float(errors.max());approximation_max=max(approximation_max,error)
        approximation_squared+=float(errors@errors);sample_count+=len(errors)
        rows.append(dict(time=float(t),reference_approximation_max_m=error,**metrics))
        if any(abs(t-checkpoint)<1e-9 for checkpoint in (0.,1.5,3.,4.5,6.)):
            collisions.append(dict(time=float(t),**self_crossings(actual,faces,weld)))
    half_keys=[]
    for index in np.linspace(0,719,37,dtype=int):
        t=(float(index)+.5)/120
        actual=clip.posed(t);expected=hybrid(case,data,translations,{name:float(angle*blend(t)) for name,angle in target.items()},runtime)
        error=float(reference_errors(actual,expected).max());approximation_max=max(approximation_max,error)
        half_keys.append(dict(time=t,maximum_error_m=error))
    loop=float(np.max(np.linalg.norm(clip.posed(0)-clip.posed(6),axis=1)))
    deformation_pass=all(row['passed'] for row in rows);crossing_pass=all(row['margin']==0 for row in collisions)
    return dict(schema='hand-flexion-cycle/1',sha256=sha(path),bytes=path.stat().st_size,
        animation=dict(duration=6.,fps=120,key_count=721),morph_targets=steps,target_degrees=target,
        minimum_skin_singular_value=minimum,samples=rows,sample_count=361,
        minimum_edge=min(row['minimum'] for row in rows),maximum_edge=max(row['maximum'] for row in rows),
        failed_deformation_samples=sum(not row['passed'] for row in rows),deformation_pass=deformation_pass,
        collisions=collisions,sampled_crossing_pass=crossing_pass,loop_error_m=loop,
        reference_approximation=dict(maximum_m=approximation_max,rms_m=float(np.sqrt(approximation_squared/sample_count)),
            tolerance_m=1e-5,passed=approximation_max<=1e-5,half_key_samples=half_keys,
            scope='All decoded vertices at361 phases plus37 half-key phases against exact hybrid. RMS covers361 phases only. Additional sampled10um check, separate from native/browser decoder parity.'),
        technical_pass=bool(deformation_pass and crossing_pass and loop<=1e-5 and approximation_max<=1e-5),
        parity_status='NOT_VERIFIED',human_approved=False,
        limitations=['Fixed endpoint path only; no arbitrary-pose library claim.',
            'Deformation measured at361 60Hz phases (every other120Hz key);37 half-key probes measure reference approximation only. Proper intersections at five checkpoints.',
            'Intersection test excludes welded-adjacent faces, coplanar overlap and containment.',
            'Reference approximation uses an additional sampled10um check; it does not replace native/browser parity.',
            'Normals are exported but not independently validated by this geometry report.'])
