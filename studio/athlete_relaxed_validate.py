"""Compare the exported relaxed athlete to its saved and neutral controls."""
import argparse
from copy import deepcopy
import json

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import fingerprint
from athlete_relaxed_build import PARENT, verify_build
from athlete_wrist_build import ATHLETE, MOTION, directory
from hand_capabilities_validate import Clip, body, load, masks, posed_vertices
from hand_collision_candidates import incident_pairs
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_diagnostics import crossing_flags
from hand_grip_rig import HandRig, angle_between
from hand_skin_basis import json_file
from hand_thumb_relaxation import RELAXED_ADDUCTION_DEG, thumb_adduction_axis
from squat_pelvis_consumers import shading_angles


PHASES = {'standing': 0, 'descent': 29, 'bottom': 45, 'return': 75, 'endpoint': 90}
POSITION_LIMIT_M = 1e-5
ROTATION_LIMIT_DEG = .001
THUMB_GAIN_M = .010  # Improvement over the prior neutral-wrist control.


def check_derivative(neutral, revised, support_web):
    """Only the added thumb tracks and optional weight accessor may differ."""
    before, after = deepcopy(neutral.gltf), deepcopy(revised.gltf)
    if not revised.blob.startswith(neutral.blob):
        raise ValueError('Existing GLB binary data changed')
    for key in ('accessors', 'bufferViews'):
        original = before.pop(key)
        if after.pop(key)[:len(original)] != original:
            raise ValueError(f'Existing {key} changed')
    if before.pop('buffers')[0]['byteLength'] != len(neutral.blob):
        raise ValueError('Unexpected source buffer length')
    if after.pop('buffers')[0]['byteLength'] != len(revised.blob):
        raise ValueError('Unexpected derivative buffer length')
    source_weights = before['meshes'][0]['primitives'][0]['attributes']['WEIGHTS_0']
    weights = after['meshes'][0]['primitives'][0]['attributes']
    if (source_weights != weights['WEIGHTS_0']) != support_web:
        raise ValueError('Unexpected thumb web weight accessor')
    weights['WEIGHTS_0'] = source_weights
    first, = before['animations']
    second, = after['animations']
    changed = set()
    for channel in first['channels']:
        target, i = channel['target'], channel['sampler']
        if first['samplers'][i]['output'] == second['samplers'][i]['output']:
            continue
        joint = neutral.nodes[target['node']]['name']
        if target['path'] != 'rotation' or joint not in ('finger1-1.L', 'finger1-1.R'):
            raise ValueError(f'Unexpected animation change on {joint}')
        changed.add(joint)
        second['samplers'][i]['output'] = first['samplers'][i]['output']
    if before != after or changed != {'finger1-1.L', 'finger1-1.R'}:
        raise ValueError('Derivative changed unrelated GLB structure or channels')
    return sorted(changed)


def terminal_rows(rig, digit):
    """Fix the exported terminal surface witness once in wrist bind space."""
    finger = rig.fingers[digit]
    joint = finger['names'][-1]
    axis = np.asarray(finger['tip']) - rig.pivot(joint)
    vertices = np.flatnonzero(rig.joint_mass[joint] > .9)
    along = (rig.points[vertices] - rig.pivot(joint)) @ axis
    return vertices[along >= np.quantile(along, .90)]


def hand_frame(rig, world, points, tips):
    wrist = world[rig.joints[rig.wrist]['node']]
    forearm = world[rig.joints[rig.arm[-2]]['node']]
    pivot, orientation = wrist[:3, 3], wrist[:3, :3]
    local = Rotation.from_matrix(np.linalg.solve(forearm, wrist)[:3, :3])
    long = world[rig.joints[rig.chains['middle'][0]]['node']][:3, 3] - pivot
    thumb, index = (points[ids].mean(axis=0) for ids in tips)
    normal = rig.frame['normal']
    rays = (np.stack((thumb, index)) - pivot) @ orientation
    depths = rays @ normal
    projected = rays - depths[:, None] * normal
    return dict(wrist_error_deg=float(np.rad2deg((rig.wrist_rest.inv()*local).magnitude())),
        wrist_relative_xyzw=local.as_quat().tolist(), wrist_world_matrix=wrist.tolist(),
        distal_forearm_world_matrix=forearm.tolist(),
        forearm_to_palm_deg=float(np.rad2deg(angle_between(pivot - forearm[:3, 3], long))),
        projected_tip_splay_deg=float(np.rad2deg(angle_between(*projected))),
        tip_gap_m=float(np.linalg.norm(thumb - index)), thumb_depth_m=float(depths[0]))


def crossing_pairs(points, tri, weld, patches):
    pairs = incident_pairs(points[tri], patches)
    a, b = weld[tri[pairs[:, 0]]], weld[tri[pairs[:, 1]]]
    pairs = pairs[~((a[:, :, None] == b[:, None, :]).any(axis=(1, 2)))]
    hit, margin = crossing_flags(points, tri, pairs)
    return pairs[hit], int(margin.sum())


def measure(out):
    manifest = verify_build(out)
    models = {name: Clip(*load(path)) for name, path in (
        ('saved', ATHLETE), ('neutral', PARENT), ('rotation-only', out/'rotation-only.glb'), ('relaxed', out/'relaxed.glb'))}
    skins = {name: body(model.gltf, model.blob) for name, model in models.items()}
    neutral, data = models['neutral'], skins['neutral']
    rest, tri = data['attributes']['POSITION'], data['tri']
    _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)
    rigs = {side: HandRig.from_skin(neutral, data, side) for side in 'LR'}
    changed_tracks = {name: check_derivative(neutral, models[name], name == 'relaxed')
                      for name in ('rotation-only', 'relaxed')}
    attrs = data['attributes']
    joints, weights = attrs['JOINTS_0'], attrs['WEIGHTS_0']
    revised_weights = skins['relaxed']['attributes']['WEIGHTS_0']
    changed_weights = (weights != revised_weights).any(axis=1)
    if (not changed_weights.any() or not np.array_equal(weights > 0, revised_weights > 0)
            or int(changed_weights.sum()) != manifest['models']['relaxed']['calibration']['blend_rows']):
        raise ValueError('Unexpected active thumb web influences')
    thumb = np.zeros(len(rest), bool)
    patches, prepared, tips, normal_faces = {}, {}, {}, {}
    for side, rig in rigs.items():
        regions = masks(data, side)
        mass = sum(rig.joint_mass[name] for name in rig.chains['thumb'])
        side_thumb = (mass > 0.) | (changed_weights & regions['thumb_web'])
        thumb |= side_thumb
        patches[side] = np.flatnonzero(side_thumb[tri].any(axis=1))
        incident = np.zeros(len(rest), bool)
        incident[tri[patches[side]].ravel()] = True
        prepared[side] = {region: prepare_deformation(rest, tri, mask) for region, mask in (
            ('affected', incident), *((k, regions[k]) for k in ('wrist_boundary', 'forearm', 'hand', 'thumb_web')))}
        tips[side] = [terminal_rows(rig, name) for name in ('thumb','index')]
        normal_faces[side] = {name: np.flatnonzero(regions[name][tri].all(axis=1))
                              for name in ('wrist_boundary', 'thumb_web')}
        if np.any(changed_weights & side_thumb & (~regions['thumb_web'] | (mass == 0) | (mass >= .999998))):
            raise ValueError('Weight correction escaped the mixed thumb web')
    hand_slots = np.array([name.startswith(('wrist.', 'metacarpal', 'finger')) for name in data['names']])
    hand = (hand_slots[joints] & (weights > 0.)).any(axis=1)
    elbow = (weights != skins['saved']['attributes']['WEIGHTS_0']).any(axis=1)
    body_nodes = np.array(data['joints'])[~hand_slots]
    wrist_nodes = [rig.joints[rig.wrist]['node'] for rig in rigs.values()]
    if np.any(changed_weights & ~thumb) or np.any(thumb & ~hand):
        raise ValueError('Movement or weight support outside the hand')

    keys = np.asarray(neutral.tracks[wrist_nodes[0]]['rotation'][0])
    source = json.loads(MOTION.read_bytes())['frames']
    if len(keys) != 91 or len(source) != len(keys) or keys[0] != 0. or keys[-1] != 4.:
        raise ValueError('Unexpected Counterbalance keyframes or duration')
    times = np.sort(np.r_[keys, (keys[:-1] + keys[1:])/2])
    phase_at = {2*i: name for name, i in PHASES.items()}
    cases = {name: {
        'sha256': fingerprint(out/(name+'.glb') if name in changed_tracks else (ATHLETE if name == 'saved' else PARENT))['sha256'],
        'min_edge': {s: {} for s in rigs}, 'max_edge': {s: {} for s in rigs},
        'failed_samples': {s: {} for s in rigs}, 'max_collapsed_faces': {s: {} for s in rigs},
        'maximum_wrist_error_deg': 0., 'max_crossings': 0, 'max_crossings_at_margin': 0,
        'first_crossing': None,
    } for name in models}
    maximum = dict(outside_thumb_m=0., outside_hand_elbow_m=0., wrist_path_from_saved_m=0.,
                   body_joint_delta=0., neutral_wrist_matrix_delta=0., thumb_depth_delta_m=0.,
                   thumb_cmc_target_error_deg=0., loop_m=0.)
    gain = {side: 1. for side in rigs}
    phases, first = {}, None
    for i, time in enumerate(times):
        world = {}
        for name, model in models.items():
            evaluated = model.world(time)
            world[name] = np.asarray([evaluated[node] for node in range(len(model.nodes))])
        points = {name: posed_vertices(skins[name], value) for name, value in world.items()}
        relaxed, saved, baseline = (points[name] for name in ('relaxed','saved','neutral'))
        if first is None:
            first = relaxed
        current, original, fixed = (world[name] for name in ('relaxed','saved','neutral'))
        maximum['outside_thumb_m'] = max(maximum['outside_thumb_m'], float(np.linalg.norm((relaxed-baseline)[~thumb], axis=1).max()))
        maximum['outside_hand_elbow_m'] = max(maximum['outside_hand_elbow_m'], float(np.linalg.norm((relaxed-saved)[~(hand|elbow)], axis=1).max()))
        maximum['wrist_path_from_saved_m'] = max(maximum['wrist_path_from_saved_m'], float(np.linalg.norm((current-original)[wrist_nodes,:3,3], axis=1).max()))
        maximum['body_joint_delta'] = max(maximum['body_joint_delta'], float(abs((current-original)[body_nodes]).max()))
        maximum['neutral_wrist_matrix_delta'] = max(maximum['neutral_wrist_matrix_delta'], float(abs((current-fixed)[wrist_nodes]).max()))
        phase = phase_at.get(i)
        if phase:
            dirs = source[PHASES[phase]]['dirs']
            phases[phase] = dict(seconds=float(time), key_index=PHASES[phase], source_directions={s:{
                'upper_arm':dirs['upper_arm.'+s], 'forearm':dirs['forearm.'+s], 'hand':dirs['hand.'+s],
                'hand_from_forearm_deg':float(np.rad2deg(angle_between(np.asarray(dirs['forearm.'+s]),np.asarray(dirs['hand.'+s])))),
            } for s in rigs}, models={})
        frames = {}
        for name, case in cases.items():
            surface = points[name]
            frames[name] = {}
            for side, rig in rigs.items():
                frame = hand_frame(rig, world[name], surface, tips[side])
                frames[name][side] = frame
                case['maximum_wrist_error_deg'] = max(case['maximum_wrist_error_deg'], frame['wrist_error_deg'])
                for region, plan in prepared[side].items():
                    row = measure_deformation(surface, plan)
                    for stat, value, reducer, initial in (
                            ('min_edge', row['minimum'], min, 10.), ('max_edge', row['maximum'], max, 0.),
                            ('max_collapsed_faces', row['triangles_below_tenth_area'], max, 0)):
                        stats = case[stat][side]
                        stats[region] = reducer(stats.get(region, initial), value)
                    failures = case['failed_samples'][side]
                    failures[region] = failures.get(region, 0) + int(not row['passed'])
                if phase:
                    frame['normal_to_face_deg'] = {}
                    for region, ids in normal_faces[side].items():
                        values, valid = shading_angles(skins[name], world[name], ids, surface)
                        frame['normal_to_face_deg'][region] = dict(maximum=float(values[valid].max()),
                            p95=float(np.percentile(values[valid], 95.)))
            if name in changed_tracks or phase:
                found, gated = crossing_pairs(surface, tri, weld, list(patches.values()))
                case['max_crossings'] = max(case['max_crossings'], len(found))
                case['max_crossings_at_margin'] = max(case['max_crossings_at_margin'], gated)
                if len(found) and case['first_crossing'] is None:
                    case['first_crossing'] = dict(seconds=float(time), pair=found[0].tolist())
        for side, rig in rigs.items():
            old, new = (frames[name][side] for name in ('neutral','relaxed'))
            gain[side] = min(gain[side], old['tip_gap_m'] - new['tip_gap_m'])
            maximum['thumb_depth_delta_m'] = max(maximum['thumb_depth_delta_m'], abs(old['thumb_depth_m'] - new['thumb_depth_m']))
            cmc = rig.chains['thumb'][0]
            expected = rig.joints[cmc]['neutral'] * Rotation.from_rotvec(thumb_adduction_axis(rig) * np.deg2rad(RELAXED_ADDUCTION_DEG))
            actual = Rotation.from_quat(models['relaxed'].local(rig.joints[cmc]['node'], time)[1])
            maximum['thumb_cmc_target_error_deg'] = max(maximum['thumb_cmc_target_error_deg'],
                float(np.rad2deg((expected.inv()*actual).magnitude())))
        if phase:
            phases[phase]['models'] = frames
    maximum['loop_m'] = float(np.linalg.norm(first-relaxed, axis=1).max())
    checks = dict(neutral_wrist=cases['relaxed']['maximum_wrist_error_deg'] < ROTATION_LIMIT_DEG,
        thumb_target=maximum['thumb_cmc_target_error_deg'] < ROTATION_LIMIT_DEG,
        thumb_splay=min(gain.values()) > THUMB_GAIN_M and maximum['thumb_depth_delta_m'] < POSITION_LIMIT_M,
        strain=not any(x for row in cases['relaxed']['failed_samples'].values() for x in row.values()),
        no_thumb_incident_crossings=cases['relaxed']['max_crossings'] == 0,
        isolation=max(maximum[x] for x in ('outside_thumb_m', 'outside_hand_elbow_m', 'wrist_path_from_saved_m',
            'body_joint_delta', 'neutral_wrist_matrix_delta')) < POSITION_LIMIT_M,
        loop=maximum['loop_m'] < POSITION_LIMIT_M)
    return dict(schema='fms-athlete-relaxed-geometry/1', build=fingerprint(out/'build.json'),
        status='PASS' if all(checks.values()) else 'BLOCKED', checks=checks, samples=len(times),
        scope='Exported linear blend skin at 91 keys and 90 midpoints. Non-weld-adjacent proper crossings '
              'incident to either changing thumb versus the entire body. Controls without thumb changes '
              'have crossing checks at five named phases. Coplanar overlap and containment are outside this check.',
        changed_weight_rows=int(changed_weights.sum()), changed_rotation_channels=changed_tracks,
        tip_witnesses={s:[v.tolist() for v in ids] for s,ids in tips.items()},
        minimum_tip_gap_reduction_m=gain, phase_matrices=phases, maximum=maximum, cases=cases,
        appearance='pending', movement='pending', human_review='pending', public_ready=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    out = directory(parser.parse_args().run)
    report = out/'geometry.json'
    if report.exists():
        parser.exit(1, 'Use a fresh build to retain the existing geometry report.\n')
    result = measure(out)
    json_file(report, result)
    print(result['status'], result['checks'], result['maximum'])
    raise SystemExit(0 if result['status'] == 'PASS' else 2)
