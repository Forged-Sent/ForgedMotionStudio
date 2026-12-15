"""Compare one coordinated held pose and one local elbow corrective."""

import argparse
from copy import deepcopy
import json
import shutil

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import Clip, preservation
from hand_contact_alignment import case_data, static_morphed_body
from hand_coupled_grip_ik import skinned_mesh
from hand_deformation_lab import dqs
from hand_elbow_diagnostics import CHECKPOINT, DISTAL, UPPER, arm_crossing_pairs, read_previous
from hand_grip_motion import PARITY_LIMIT_M, REGIONS, counts, parity_samples
from hand_grip_transport import ELBOW, PRIOR, TransportStudy, rigid_frame, skin_groups
from hand_index_feasibility import write_json
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import save


ROLL_LIMIT_DEG = 30.
TARGET = 'ElbowDualQuaternionReference'
ARM = (UPPER, ELBOW, DISTAL)


def joint_world(doc, binary):
    return {i:np.asarray(m) for i,m in Clip(doc, binary).world(0.).items()}


def write_world_rotation(study, doc, joint, desired):
    index = study.names[joint]
    parent = study.base['clip'].parent[index]
    parent_world = rigid_frame(joint_world(doc, study.base['b'])[parent])
    doc['nodes'][index]['rotation'] = (Rotation.from_matrix(parent_world[:3,:3]).inv() * desired).as_quat().tolist()


def coordinate_held(study, path, diagnosed_roll):
    """Redistribute bind-relative roll while holding the distal arm/palm target."""
    base = study.base
    doc = deepcopy(base['g'])
    correction = float(np.clip(diagnosed_roll, -ROLL_LIMIT_DEG, ROLL_LIMIT_DEG))
    upper_axis, lower_axis = map(unit, study.segments(base['world']))
    rolls = dict(zip((UPPER, ELBOW), (.5*correction, -.5*correction)))
    for joint, axis in zip((UPPER, ELBOW), (upper_axis, lower_axis)):
        before = rigid_frame(base['world'][study.names[joint]])
        desired = Rotation.from_rotvec(axis*np.deg2rad(rolls[joint])) * Rotation.from_matrix(before[:3,:3])
        write_world_rotation(study, doc, joint, desired)
    distal = rigid_frame(base['world'][study.names[DISTAL]])
    write_world_rotation(study, doc, DISTAL, Rotation.from_matrix(distal[:3,:3]))
    save(path, doc, base['b'])
    decoded = case_data(path)
    copy = deepcopy(decoded['g'])
    for joint in ARM:
        i = study.names[joint]
        copy['nodes'][i]['rotation'] = base['g']['nodes'][i]['rotation']
    if copy != base['g'] or decoded['b'] != base['b']:
        raise ValueError('Coordination changed a frozen joint or original GLB payload')
    # Check actual descendants, including wrist/fingers. The original thumb,
    # grip layers, dumbbell coordinates and segment translations remain pinned.
    changed = {study.names[key] for key in (UPPER, ELBOW)}
    transforms = {i:float(np.abs(m-base['world'][i]).max()) for i,m in decoded['world'].items() if i not in changed}
    pivots = {name:float(np.linalg.norm(decoded['world'][study.names[name]][:3,3]-base['world'][study.names[name]][:3,3]))
              for name in (*ARM, 'wrist.L')}
    if max(max(transforms.values()), max(pivots.values())) >= PARITY_LIMIT_M:
        raise ValueError('Coordination moved the fixed wrist or joint targets beyond the existing correspondence tolerance')
    matrices = {joint:dict(local_before=base['g']['nodes'][study.names[joint]]['rotation'],
                          local_after=decoded['g']['nodes'][study.names[joint]]['rotation'],
                          world_before=base['world'][study.names[joint]].tolist(),
                          world_after=decoded['world'][study.names[joint]].tolist()) for joint in (*ARM, 'wrist.L')}
    return decoded, dict(proximal_roll_before_deg=diagnosed_roll,
        bind_relative_roll_reduction_target_deg=abs(correction), applied_world_rolls_deg=rolls,
        max_frozen_world_matrix_change=max(transforms.values()), joint_pivot_translation_m=pivots, matrices=matrices)


def local_skin_support(study, data):
    attrs = data['attributes']
    j, w = attrs['JOINTS_0'].astype(int), attrs['WEIGHTS_0']
    names = data['names']
    upstream = names.index(UPPER)
    downstream = names.index(ELBOW)
    mask = ((j==upstream) & (w>0.)).any(axis=1) & ((j==downstream) & (w>0.)).any(axis=1)
    mask &= ~((w>0.) & (j!=upstream) & (j!=downstream)).any(axis=1)
    weld = study.grip.study.weld
    fully_local = np.ones(int(weld.max())+1, dtype=bool)
    np.logical_and.at(fully_local, weld, mask)
    return fully_local[weld]


def local_corrective(study, path, seed):
    """Bake one pose-local dual-quaternion reference through the original LBS."""
    data = static_morphed_body(seed['g'], seed['b'], seed['data'])
    active = local_skin_support(study, data)
    protected = np.unique(np.concatenate(tuple(study.contact_ids.values())))
    if not active.any() or active[protected].any() or (active & study.grip.study.regions['wrist_boundary']).any():
        raise ValueError('Corrective support extends into the wrist or the verified grip')
    weld = study.grip.study.weld
    before = seed['posed']
    reference = dqs(data, seed['world'], selection=active)
    position_delta = reference - before
    normal_delta = smooth_normals(reference, study.tri, weld)-smooth_normals(before, study.tri, weld)
    normal_active = np.linalg.norm(normal_delta, axis=1) > 1e-12
    if normal_active[protected].any() or (normal_active & study.grip.study.regions['wrist_boundary']).any():
        raise ValueError('Normal field reaches a protected wrist or grip vertex')
    operators = skin_linear(data, seed['world'])
    if np.linalg.svd(operators[active|normal_active], compute_uv=False).min() < .05:
        raise ValueError('The actual LBS map cannot reliably carry a residual')
    doc, binary = deepcopy(seed['g']), bytearray(seed['b'])
    mesh = skinned_mesh(doc)
    node = next(n for n in doc['nodes'] if 'skin' in n)
    if 'weights' in node:
        raise ValueError('This held fixture should carry its original weights on the mesh')
    target = {}
    for prop, delta, selection in (('POSITION', position_delta, active), ('NORMAL', normal_delta, normal_active)):
        pre_skin = np.zeros_like(before)
        pre_skin[selection] = np.linalg.solve(operators[selection], delta[selection,:,None])[...,0]
        target[prop] = sparse(doc, binary, pre_skin)
    mesh['primitives'][0]['targets'].append(target)
    mesh['weights'].append(1.)
    mesh['extras']['targetNames'].append(TARGET)
    save(path, doc, binary)
    decoded = case_data(path)
    stripped = deepcopy(decoded['g'])
    m = skinned_mesh(stripped)
    if (m['extras']['targetNames'].pop() != TARGET or m['weights'].pop() != 1.
            or set(m['primitives'][0]['targets'].pop()) != {'POSITION', 'NORMAL'}):
        raise ValueError('Expected exactly one added elbow morph')
    for key in ('accessors', 'bufferViews'):
        stripped[key] = stripped[key][:len(seed['g'][key])]
    stripped['buffers'] = seed['g']['buffers']
    if stripped != seed['g'] or not decoded['b'].startswith(seed['b']):
        raise ValueError('Corrective modified an inherited scene, mesh, or binary attribute')
    preservation(decoded['data'], seed['data'])
    np.testing.assert_array_equal(decoded['posed'][~active], before[~active])
    delta = np.linalg.norm(reference-before,axis=1)
    error = float(np.linalg.norm(decoded['posed']-reference,axis=1).max())
    if error >= PARITY_LIMIT_M:
        raise ValueError('The independent decoder could not reproduce the elbow corrective')
    return decoded, dict(method='Dual-quaternion reference limited to vertices blended by the two elbow joints',
                         position_vertices=int(active.sum()), normal_vertices=int(normal_active.sum()),
                         max_corrective_displacement_m=float(delta.max()),
                         max_export_readback_error_m=error, frozen_handedness='left', fixed_grip_vertex_count=len(protected))


def extra_pair_scopes(study):
    body = study.base['data']
    attributes = body['attributes']
    nodes = np.asarray(body['joints'])[attributes['JOINTS_0'].astype(int)]
    return {joint:skin_groups(study.tri, nodes, attributes['WEIGHTS_0'], {study.names[joint]}) for joint in (UPPER, ELBOW)}


def compare(study, case, scopes):
    metrics = study.measure(case, 0.)
    points = case['posed']
    weld = study.grip.study.weld
    _, main = arm_crossing_pairs(points, study.tri, weld, study.groups)
    main_pairs = set(map(tuple, main.tolist()))
    if len(main_pairs) != metrics['arm_self_crossings']['margin']:
        raise ValueError('Exact witness scan disagrees with inherited crossing gate')
    extra = set()
    for groups in scopes.values():
        _, pairs = arm_crossing_pairs(points, study.tri, weld, groups)
        extra.update(map(tuple, pairs.tolist()))
    metrics['arm_self_crossings']['all_face_pairs'] = sorted(main_pairs)
    metrics['extra_coordinated_face_pairs'] = sorted(extra-main_pairs)
    metrics['full_pass'] = metrics['full_pass'] and not metrics['extra_coordinated_face_pairs']
    return metrics


def summary(metrics):
    elbow = metrics['elbow_deformation']
    return dict(contacts=counts(metrics['grip']), grip=metrics['grip_pass'], gate_a=metrics['full_pass'],
        arm_pairs=metrics['arm_self_crossings']['margin'], supplemental_pairs=len(metrics['extra_coordinated_face_pairs']),
        elbow_min_edge=elbow['minimum'], elbow_compressed=elbow['below_half'], elbow_collapsed=elbow['triangles_below_tenth_area'])


def stamp(folder, named, study):
    previous = json.loads((PRIOR/'manifest.json').read_bytes())['cases'][0]
    # Use the original hand axes while centering the matched close-up on the elbow.
    pivot = study.base['world'][study.elbow][:3,3]
    around = pivot + np.array([0., .064, .028])
    entries, parity = [], []
    for ident, case, result, detail in named:
        path = folder/(ident+'.glb')
        label = {'control':'Original held elbow', 'coordinated':'Coordinated held elbow', 'corrective':'Local elbow morph'}[ident]
        manifest_row = {key:previous[key] for key in ('handFrame', 'contextFocus', 'contextDistance', 'wristFocus')}
        manifest_row.update(id=ident,name=label,glb=path.name,sha256=digest(path),focus=around.tolist(),
                            fingerFocus=previous['fingerFocus'],contactDistance=.45,
                            notes='Experimental held grip. See the arm and contact gates in the review.')
        entries.append(manifest_row)
        parity.append(parity_samples(folder, manifest_row, [(0., case['world'], case['posed'])], study.grip))
        detail.update(result=summary(result), geometry=result, glb_sha256=manifest_row['sha256'])
    manifest = folder/'manifest.json'
    write_json(manifest, dict(schema='hand-capabilities/1', bilateral_allowed=False, side='L', cameraDistance=.47, cases=entries))
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(manifest), cases=parity))


def build(run):
    folder = output_path(run)
    diagnosis = folder/'diagnosis.json'
    evidence = json.loads(diagnosis.read_bytes())
    if evidence['checkpoint'] != CHECKPOINT or evidence['crossing_counts']['held']['margin'] != 98:
        raise ValueError('Reproduce the sealed elbow diagnostic first')
    if any((folder/name).exists() for name in ('manifest.json', 'control.glb', 'coordinated.glb', 'corrective.glb')):
        raise FileExistsError('Use a fresh comparison output')
    study = TransportStudy()
    read_previous(study)
    scopes = extra_pair_scopes(study)
    shutil.copyfile(PRIOR/'control.glb', folder/'control.glb')
    shutil.copyfile(PRIOR/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copytree(PRIOR/'licenses', folder/'licenses')
    control = compare(study, study.base, scopes)
    if not control['grip_pass'] or counts(control['grip']) != REGIONS or control['full_pass']:
        raise ValueError('Expected the verified static grip and failed original arm')
    named = [('control', study.base, control, {})]
    print('Original held', summary(control), flush=True)
    coordinated, detail = coordinate_held(study, folder/'coordinated.glb', evidence['joint_audit']['proximal_roll_relative_to_bind_swing_deg'])
    coordinated_result = compare(study, coordinated, scopes)
    named.append(('coordinated', coordinated, coordinated_result, detail))
    print('Coordinated held', summary(coordinated_result), flush=True)
    if not coordinated_result['full_pass']:
        # Only seed from the joint candidate when both arm failure counts improve
        # and it retains all original contact. Otherwise isolate the skinning test.
        c0, c1 = summary(control), summary(coordinated_result)
        take_joint_pose = c1['grip'] and c1['arm_pairs'] < c0['arm_pairs'] and c1['elbow_compressed'] < c0['elbow_compressed']
        seed = coordinated if take_joint_pose else study.base
        corrective, detail = local_corrective(study, folder/'corrective.glb', seed)
        detail['seed'] = 'coordinated' if take_joint_pose else 'control'
        measure = compare(study, corrective, scopes)
        named.append(('corrective', corrective, measure, detail))
        print('One localized corrective', summary(measure), flush=True)
    stamp(folder, named, study)
    passing = [key for key, _, metrics, _ in named if metrics['full_pass']]
    write_json(folder/'gate-a.json', dict(schema='mpfb-elbow-gate-a/1', checkpoint=CHECKPOINT,
        diagnosis_sha256=digest(diagnosis), grip_control_sha256=digest(folder/'control.glb'),
        gate_a='PASS' if passing else 'BLOCKED', gate_b='ELIGIBLE' if passing else 'BLOCKED',
        gate_c='PENDING' if passing else 'BLOCKED', accepted_motion_range_deg=None,
        human_approved=False, exercise_approved=False, bilateral='BLOCKED',
        cases={key:detail for key, _, _, detail in named}))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='mpfb-elbow-recovery-reviewed')
    build(parser.parse_args().run)
