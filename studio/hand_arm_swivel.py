"""Probe a fixed-wrist 3-degree swivel on the qualified axillary hold."""

import argparse
from copy import deepcopy
from hashlib import sha256
import shutil

import numpy as np
from scipy.spatial.transform import Rotation

from hand_axillary_check import ArmShell, qualified
from hand_axillary_support import PARENT
from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import Clip, posed_vertices
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_calibration import DISTAL, SHOULDER, measure
from hand_elbow_surface import PRIOR, SurfaceField, read
from hand_elbow_surface_trial import hits
from hand_grip_motion import PARITY_LIMIT_M, parity_samples
from hand_grip_transport import ELBOW, WRIST, rigid_frame
from hand_index_feasibility import write_json
from hand_lab_export import add
from hand_upper_limb_reference import support
from hand_upper_limb_support import load_checkpoint
from heatsy_gltf import load, save


KEYS = np.arange(17)/8
TIMES = np.arange(129)/64
PARITY_TIMES = {0., .3125, .5, .8125, 1., 1.1875, 1.5, 1.6875, 2.}


def encode(model, path):
    doc, binary = deepcopy(model['g']), bytearray(model['b'])
    world, names, parents = model['world'], model['clip'].by_name, model['clip'].parent
    root, end = names[SHOULDER], names[DISTAL]
    origin = world[root][:3, 3]
    axis = unit(world[end][:3, 3] - origin)
    lateral = origin - world[names['upperarm01.R']][:3, 3]
    if np.cross(axis, world[names[ELBOW]][:3, 3]-origin) @ lateral < 0:
        axis = -axis
    phase = np.clip((1-abs(KEYS-1)-.125)/.875, 0, 1)
    degrees = 3*(phase**2)*(3-2*phase)
    time_index = add(doc, binary, KEYS, 'SCALAR')
    clip = dict(name='FixedWristSwivelStudy', samplers=[], channels=[])
    # Rotate the proximal subtree about the shoulder-to-distal chord. The
    # distal counterrotation holds the original world frame at the other end.
    for node in (root, end):
        base = Rotation.from_quat(doc['nodes'][node]['rotation'])
        basis = Rotation.from_matrix(rigid_frame(world[parents[node]])[:3, :3])
        local_axis = basis.inv().apply(axis) * (1 if node == root else -1)
        values = (Rotation.from_rotvec(np.deg2rad(degrees)[:, None]*local_axis) * base).as_quat()
        if np.min(np.sum(values[:-1]*values[1:], axis=1)) <= 0:
            raise ValueError('Discontinuous quaternion sign')
        track = len(clip['samplers'])
        clip['samplers'].append(dict(input=time_index, output=add(doc, binary, values, 'VEC4'), interpolation='LINEAR'))
        clip['channels'].append(dict(sampler=track, target=dict(node=node, path='rotation')))
    doc['animations'] = [clip]
    save(path, doc, binary)
    g, b = load(path)
    if not b.startswith(model['b']) or g['nodes'] != model['g']['nodes'] or g['skins'] != model['g']['skins']:
        raise ValueError('Swivel altered the static rig')
    return Clip(g, b), axis


def descendants(model, node):
    result = {node}
    for child in model['g']['nodes'][node].get('children', []):
        result.update(descendants(model, child))
    return result


def write_probe_manifest(seed, folder, model, entry, samples, grip):
    manifest = read(seed/'manifest.json')
    control = next(item for item in manifest['cases'] if item['id'] == 'control')
    trial = {**control, **entry}
    manifest['cases'] = [control, trial]
    write_json(folder/'manifest.json', manifest)
    cases = []
    for item, values in ((control, [(0., model['world'], model['posed'])]), (trial, samples)):
        record = parity_samples(folder, item, values, grip)
        for sample, (_, world, _) in zip(record['samples'], values):
            data = model['data']
            sample['joints'] = {n:world[i][:3, 3].tolist() for n, i in zip(data['names'], data['joints'])}
        cases.append(record)
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(folder/'manifest.json'), cases=cases))


def run(held_run, run_name):
    seed = qualified(held_run)
    model = case_data(seed/'held.glb')
    source, _, witnesses = load_checkpoint()
    field = SurfaceField()
    parent = case_data(PARENT/'held.glb')
    data = model['data']
    names = model['clip'].by_name
    moving = descendants(model, names[SHOULDER]) - descendants(model, names[DISTAL])
    joints = np.array(data['joints'])[data['attributes']['JOINTS_0']]
    moved = (np.isin(joints, list(moving)) & (data['attributes']['WEIGHTS_0'] > 0)).any(axis=1)
    support_ids, _, distal = support(field, source, witnesses)
    mask = np.isin(field.weld, np.unique(field.weld[moved | (support_ids >= 0)]))
    folder = output_path(run_name)
    folder.mkdir()
    shutil.copytree(seed/'licenses', folder/'licenses')
    shutil.copyfile(seed/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copyfile(seed/'held.glb', folder/'held.glb')
    clip, axis = encode(model, folder/'swivel.glb')
    return audit_arc(seed, folder, model, clip, axis, field, source, parent, witnesses, mask, distal)


def audit_arc(seed, folder, model, clip, axis, field, source, parent, witnesses, mask, distal,
              receipt='held-readback.json', parity_times=PARITY_TIMES):
    """Measure the delivered channels against the original material, contacts and fixed collar."""
    shell = ArmShell(field, mask, source, parent, model)
    diagnosis = read(PRIOR/'diagnosis.json')
    data = static_morphed_body(model['g'], model['b'], model['data'])
    names = model['clip'].by_name
    samples, poses, seen, expectations = [], [], {}, []
    _, first, inverse = np.unique(field.weld, return_index=True, return_inverse=True)
    for time in TIMES:
        world = {i:np.array(m) for i, m in clip.world(time).items()}
        identity = sha256(np.array([world[i] for i in sorted(world)]).tobytes()).digest()
        if identity not in seen or time in parity_times:
            points = posed_vertices(data, world)
        if time in parity_times:
            expectations.append((time, world, points))
        if identity not in seen:
            row = shell.measure(points, world)
            metrics = measure(field.study, dict(world=world, posed=points), diagnosis)
            raw, _ = hits(points, field.tri, field.pairs)
            patches = {key:r['patch_faces'] for key, r in metrics['grip']['contacts'].items()}
            shift = np.linalg.norm(points-model['posed'], axis=1)
            wrist = world[names[WRIST]]
            wrist0 = model['world'][names[WRIST]]
            row.update(time_s=float(time), historical_raw_pairs=raw.tolist(), full_grip_arm=metrics['full_pass'],
                       wrist_position_m=float(np.linalg.norm(wrist[:3, 3]-wrist0[:3, 3])),
                       wrist_orientation_rad=float(Rotation.from_matrix(
                           rigid_frame(wrist)[:3,:3] @ rigid_frame(wrist0)[:3,:3].T).magnitude()),
                       distal_shift_m=float(shift[distal].max()), outside_shift_m=float(shift[~mask].max()),
                       weld_gap_m=float(np.linalg.norm(points[mask]-points[first[inverse[mask]]], axis=1).max()),
                       elbow_excursion_m=float(np.linalg.norm(world[names[ELBOW]][:3, 3]-model['world'][names[ELBOW]][:3, 3])),
                       identical_patches=patches == witnesses['six_contact_patches'],
                       wider=metrics['swivel_boundary'], forearm=metrics['grip']['deformation']['forearm'],
                       elbow=metrics['elbow_deformation'], shaft_gap_m=metrics['shaft_clearance_m'],
                       head_gaps_m=metrics['grip']['head_gaps_m'],
                       equipment_error_m=metrics['equipment_attachment_vertex_error_m'],
                       equipment_shift_m=metrics['equipment_excursion_m'])
            row['passed'] = bool(row['passed'] and not len(raw) and row['full_grip_arm'] and row['identical_patches']
                                 and row['weld_gap_m'] == 0 and row['wrist_orientation_rad'] < 1e-5
                                 and max(row[k] for k in ('distal_shift_m', 'outside_shift_m', 'wrist_position_m',
                                     'equipment_error_m', 'equipment_shift_m')) < PARITY_LIMIT_M)
            seen[identity] = len(poses)
            poses.append(row)
            if time in parity_times:
                print(time, 'shell/arm', row['passed'], 'fold', row['max_added_fold_deg'],
                      'elbow mm', 1000*row['elbow_excursion_m'], flush=True)
        samples.append(dict(time_s=float(time), pose=seen[identity]))
    passed = all(p['passed'] for p in poses)
    if samples[0]['pose'] != samples[-1]['pose'] or max(p['elbow_excursion_m'] for p in poses) <= .001:
        raise ValueError('The exported swivel must move the elbow and return to its first pose')
    report = dict(geometry_status='PASS' if passed else 'PARTIAL', held_sha256=digest(seed/'held.glb'),
                  held_readback_sha256=digest(seed/receipt), arc_sha256=digest(folder/'swivel.glb'),
                  axis_world=axis.tolist(), keyed_maximum_deg=3., seconds=2., samples=samples, poses=poses,
                  human_review='pending', scope='64 Hz decoded GLB poses, including interpolated times.')
    write_json(folder/'swivel.json', report)

    mode = 'Sampled geometry passed' if passed else 'Rejected by sampled geometry checks'
    entry = dict(id='swivel', name='Fixed-wrist shoulder swivel', glb='swivel.glb', sha256=report['arc_sha256'],
                 animation=dict(duration=2., fps=30, reviewView='context', geometryPassed=passed),
                 notes=mode+'. Experimental 3-degree arm swivel. Human review pending.')
    write_probe_manifest(seed, folder, model, entry, expectations, field.study.grip)
    print(report['geometry_status'], len(samples), 'samples', len(poses), 'distinct decoded matrix sets', flush=True)
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('held_run')
    parser.add_argument('fresh_run')
    args = parser.parse_args()
    raise SystemExit(0 if run(args.held_run, args.fresh_run) else 2)
