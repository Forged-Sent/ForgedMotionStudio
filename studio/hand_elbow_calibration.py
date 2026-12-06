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
from hand_elbow_weights import WeightField
from hand_coupled_grip_ik import skinned_mesh
from hand_lab_export import add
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


def export_weights(field,offset,seed,path):
    attrs = seed['data']['attributes']
    weights = attrs['WEIGHTS_0'].copy()
    ids = np.flatnonzero(field.active)
    down = (field.initial+offset)[field.index[ids]].astype(np.float32)
    for slot,values in zip(field.slots,(1.-down,down)):
        row,column = np.where(attrs['JOINTS_0'][ids]==slot)
        # Padding often repeats joint 0; neither of these arm joints is padding.
        np.testing.assert_array_equal(row,np.arange(len(ids)))
        weights[ids,column] = values
    np.testing.assert_array_equal(weights>0,attrs['WEIGHTS_0']>0)
    doc,binary = deepcopy(seed['g']),bytearray(seed['b'])
    attr = skinned_mesh(doc)['primitives'][0]['attributes']
    original = attr['WEIGHTS_0']
    attr['WEIGHTS_0'] = add(doc,binary,weights,'VEC4')
    save(path,doc,binary)
    case = case_data(path)
    checked = deepcopy(case['g'])
    skinned_mesh(checked)['primitives'][0]['attributes']['WEIGHTS_0'] = original
    checked['accessors'].pop()
    checked['bufferViews'].pop()
    checked['buffers'] = seed['g']['buffers']
    if checked!=seed['g'] or not case['b'].startswith(seed['b']):
        raise ValueError('Weight export modified an inherited asset')
    np.testing.assert_array_equal(case['data']['attributes']['WEIGHTS_0'],weights)
    np.testing.assert_array_equal(case['posed'][~field.active],seed['posed'][~field.active])
    return case


def weight_packet(run):
    folder = output_path(run)
    diagnosis = json.loads((folder/'diagnosis.json').read_bytes())
    if (folder/'weights.glb').exists():
        raise FileExistsError('Use a fresh weight experiment')
    study = TransportStudy()
    field = WeightField(study)
    offset,detail = field.fit()
    case = export_weights(field,offset,study.base,folder/'weights.glb')
    error = np.linalg.norm(case['posed']-field.points(offset),axis=1).max()
    if error>=PARITY_LIMIT_M:
        raise ValueError('Local evaluator disagrees with the exported derivative')
    detail.update(max_local_readback_error_m=float(error),weld_ids=field.ids.tolist(),
                  lower_before=field.initial.tolist(),lower_after=(field.initial+offset).tolist())
    record(folder,study,diagnosis,'weights',case,detail)


def combined_packet(run):
    folder = output_path(run)
    def read(name):
        return json.loads((folder/name).read_bytes())
    if (folder/'combined.glb').exists():
        raise FileExistsError('Use a fresh combination')
    control,pivot,weights = [read(i+'-measurement.json') for i in ('control','pivot','weights')]
    def improves(candidate):
        r,b = candidate['result'],control['result']
        return (r['grip'] and r['arm_pairs']<=b['arm_pairs'] and r['supplemental_pairs']<=b['supplemental_pairs']
                and r['elbow_compressed']<=b['elbow_compressed'] and r['elbow_collapsed']<=b['elbow_collapsed']
                and r['elbow_min_edge']>=b['elbow_min_edge']-1e-6
                and candidate['geometry']['elbow_deformation']['over2']<=control['geometry']['elbow_deformation']['over2']
                and (r['arm_pairs']<b['arm_pairs'] or r['elbow_compressed']<b['elbow_compressed']))
    if not all(map(improves,(pivot,weights))):
        print('Combination ineligible. At least one isolated family regressed.',flush=True)
        return
    study = TransportStudy()
    field = WeightField(study)
    np.testing.assert_array_equal(field.ids,weights['weld_ids'])
    np.testing.assert_array_equal(field.initial,weights['lower_before'])
    path = folder/'pivot.glb'
    if digest(path)!=pivot['glb_sha256']:
        raise ValueError('Pivot asset changed')
    actual = export_weights(field,np.array(weights['lower_after'])-field.initial,case_data(path),folder/'combined.glb')
    record(folder,study,read('diagnosis.json'),'combined',actual,dict(parents=[pivot['glb_sha256'],weights['glb_sha256']]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    parser.add_argument('packet',choices=('pivot','weights','combined'),nargs='?',default='pivot')
    args = parser.parse_args()
    {'pivot':pivot_packet,'weights':weight_packet,'combined':combined_packet}[args.packet](args.run)
