"""Bounded, held-only arm placement and local MPFB skin-field experiments."""

import argparse
from copy import deepcopy
import json
import shutil

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_contact_alignment import case_data
from hand_cycle_validate import prepare_deformation, measure_deformation
from hand_elbow_diagnostics import UPPER, DISTAL, arm_crossing_pairs, read_previous
from hand_elbow_field import DEFAULT, PREVIOUS, crossing_depth
from hand_elbow_recovery import compare, extra_pair_scopes, summary, write_world_rotation
from hand_grip_motion import PARITY_LIMIT_M, REGIONS, parity_samples
from hand_grip_transport import ELBOW, PRIOR, TransportStudy, rigid_frame, skin_groups
from hand_index_feasibility import write_json
from heatsy_gltf import save


SHOULDER = 'upperarm01.L'
SWIVEL_LIMIT_DEG = 15.
LABELS = {'control':'Original hold','pivot':'Fixed-endpoint swivel',
          'weights':'Local weight field','combined':'Swivel and weight field'}


def descendants(study, name):
    root = study.names[name]
    todo = [root]
    found = set()
    while todo:
        node = todo.pop()
        found.add(node)
        todo.extend(study.base['g']['nodes'][node].get('children',[]))
    return found


def swivel_groups(study):
    moved = descendants(study,SHOULDER)-descendants(study,DISTAL)
    attrs = study.base['data']['attributes']
    joints = np.asarray(study.base['data']['joints'])[attrs['JOINTS_0'].astype(int)]
    return moved, skin_groups(study.tri,joints,attrs['WEIGHTS_0'],moved)


def torso_constraints(study, diagnosis):
    """Orient archived immutable face pairs using their actual torso influences."""
    pairs = []
    for group in diagnosis['clusters']:
        for pair in group['immutable_pairs_on_mixed_support']:
            torso = [any(n.startswith('spine') for n in group['faces'][str(f)]) for f in pair]
            if sum(torso)!=1:
                raise ValueError('The measured pair needs a different placement hypothesis')
            body,arm = pair if torso[0] else pair[::-1]
            pairs.append([body,arm])
    return np.asarray(pairs,dtype=int)


def calibrate_swivel(study,diagnosis,path):
    """Rotate around the shoulder-to-distal chord to clear the torso-side witnesses."""
    case = study.base
    world = case['world']
    start = world[study.names[SHOULDER]][:3,3]
    axis = unit(world[study.names[DISTAL]][:3,3]-start)
    lateral = unit(start-world[study.names['upperarm01.R']][:3,3])
    moved,_ = swivel_groups(study)
    data = case['data']
    attrs = data['attributes']
    # Each moved bone applies the same extra world rotation about this chord.
    # The infinitesimal motion includes the torso's own arm weights.
    joints = np.asarray(data['joints'])[attrs['JOINTS_0'].astype(int)]
    points = np.c_[attrs['POSITION'],np.ones(len(joints))]
    velocity = np.zeros(len(joints))
    for j in moved.intersection(data['joints']):
        mass = np.sum((joints==j)*attrs['WEIGHTS_0'],axis=1)
        ids = np.flatnonzero(mass)
        operator = world[j] @ data['ibm'][data['joints'].index(j)]
        p = points[ids]@operator[:3].T
        velocity[ids] += mass[ids]*(np.cross(axis,p-start)@lateral)
    pairs = torso_constraints(study,diagnosis)
    body,arm = (study.tri[pairs[:,i]] for i in (0,1))
    pos = case['posed']@lateral
    gap = pos[arm][:,:,None]-pos[body][:,None,:]
    speed = velocity[arm][:,:,None]-velocity[body][:,None,:]
    direction = np.sign(np.median(speed))
    rates = direction*speed
    required = (.0001-gap)/np.maximum(rates,1e-12)
    angle = direction*np.clip(np.max(required),0.,np.deg2rad(SWIVEL_LIMIT_DEG))
    swivel = Rotation.from_rotvec(axis*angle)
    doc = deepcopy(case['g'])
    for joint,change in ((SHOULDER,swivel),(DISTAL,Rotation.identity())):
        rotation = Rotation.from_matrix(rigid_frame(world[study.names[joint]])[:3,:3])
        write_world_rotation(study,doc,joint,change*rotation)
    save(path,doc,case['b'])
    actual = case_data(path)
    checked = deepcopy(actual['g'])
    for joint in (SHOULDER,DISTAL):
        idx = study.names[joint]
        checked['nodes'][idx]['rotation'] = case['g']['nodes'][idx]['rotation']
    if checked!=case['g'] or actual['b']!=case['b']:
        raise ValueError('Swivel changed a frozen transform or binary attribute')
    fixed = [i for i in world if i not in moved]
    if max(np.abs(world[i]-actual['world'][i]).max() for i in fixed)>=PARITY_LIMIT_M:
        raise ValueError('Swivel moved a distal or off-chain frame')
    lengths = [np.linalg.norm(a)-np.linalg.norm(b) for a,b in
               zip(study.segments(world),study.segments(actual['world']))]
    if max(map(abs,lengths))>=PARITY_LIMIT_M:
        raise ValueError('The swivel changed segment lengths')
    return actual,dict(chord_axis_world=axis.tolist(),lateral_world=lateral.tolist(),pivot_origin_m=start.tolist(),
        degrees=float(np.rad2deg(angle)),requested_linearized_deg=float(direction*np.rad2deg(required.max())),
        elbow_travel_m=float(np.linalg.norm(actual['world'][study.elbow][:3,3]-world[study.elbow][:3,3])),
        segment_length_changes_m=lengths,torso_witness_pairs=pairs.tolist())


def measure(study,case,diagnosis):
    scopes = extra_pair_scopes(study)
    metrics = compare(study,case,scopes)
    _,partition = swivel_groups(study)
    tri,points = study.tri,case['posed']
    _,pairs = arm_crossing_pairs(points,tri,study.grip.study.weld,partition)
    main = set(map(tuple,metrics['arm_self_crossings']['all_face_pairs']))
    supplemental = set(map(tuple,metrics['extra_coordinated_face_pairs']))
    new = set(map(tuple,pairs.tolist()))-main-supplemental
    metrics['additional_swivel_pairs'] = sorted(new)
    attrs = study.base['data']['attributes']
    boundary = prepare_deformation(attrs['POSITION'],tri[partition[2]],np.ones(len(points),dtype=bool))
    metrics['swivel_boundary'] = measure_deformation(points,boundary)
    metrics['full_pass'] = bool(metrics['full_pass'] and not new and metrics['swivel_boundary']['passed'])
    known = set(map(tuple,np.sort(torso_constraints(study,diagnosis),axis=1).tolist()))
    metrics['retained_torso_witness_pairs'] = sorted(main&known)
    all_pairs = np.array(sorted(main|supplemental|new), dtype=int).reshape(-1,2)
    depth = crossing_depth(points,tri,all_pairs)
    metrics['max_gated_straddle_m'] = float(depth.max(initial=0.))
    metrics['max_original_scope_straddle_m'] = float(crossing_depth(points,tri,
        np.asarray(sorted(main),dtype=int).reshape(-1,2)).max(initial=0.))
    return metrics


def record(folder,study,diagnosis,ident,case,detail):
    p = folder/(ident+'.glb')
    metrics = measure(study,case,diagnosis)
    compact = summary(metrics)
    if not compact['grip'] or compact['contacts']!=REGIONS or any(
        metrics['grip']['contacts'][name]['patch_faces']!=study.archived_static['contacts'][name]['patch_faces']
        for name in REGIONS):
        raise ValueError('Original six-region contact changed')
    frozen = np.unique(np.concatenate(tuple(study.contact_ids.values())))
    shift = np.linalg.norm(case['posed'][frozen]-study.base['posed'][frozen],axis=1).max()
    if shift>=PARITY_LIMIT_M:
        raise ValueError('The held pad target moved')
    item = dict(id=ident,glb_sha256=digest(p),result=compact,geometry=metrics,
                max_grip_vertex_shift_m=float(shift),**detail)
    write_json(folder/(ident+'-measurement.json'),item)
    print(ident,compact,'other crossings',len(metrics['additional_swivel_pairs']),flush=True)
    return item


def pivot_packet(run):
    folder = output_path(run)
    if any((folder/f).exists() for f in ('control.glb','pivot.glb')):
        raise FileExistsError('Use a fresh calibration run')
    diagnosis = json.loads((folder/'diagnosis.json').read_bytes())
    study = TransportStudy()
    read_previous(study)
    shutil.copyfile(PRIOR/'control.glb',folder/'control.glb')
    shutil.copyfile(PRIOR/'ATTRIBUTION.md',folder/'ATTRIBUTION.md')
    shutil.copytree(PRIOR/'licenses',folder/'licenses')
    original = record(folder,study,diagnosis,'control',study.base,{})
    prior = json.loads((PREVIOUS/'gate-a.json').read_bytes())['cases']['control']
    if original['result']!=prior['result']:
        raise ValueError('Control does not reproduce the frozen arm/grip gate')
    case,detail = calibrate_swivel(study,diagnosis,folder/'pivot.glb')
    record(folder,study,diagnosis,'pivot',case,detail)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    pivot_packet(parser.parse_args().run)
