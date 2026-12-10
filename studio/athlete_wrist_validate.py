"""Check the exported wrist change and the original supporting motion."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import fingerprint, verify_file
from athlete_wrist_build import ATHLETE, ROOT, directory, input_records
from hand_capabilities_validate import Clip, body, load, masks, posed_vertices, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_lab_validate import self_crossings
from hand_relaxed import FLEXION, OPEN_RELAXED, PRESETS, SIDES, WRISTS


LIMIT_M = 1e-5


def targets_for(preset):
    return set(WRISTS) | ({f'finger{digit}-{segment}.{side}' for side in SIDES
                           for digit in FLEXION for segment in (1, 2, 3)} if preset == OPEN_RELAXED else set())


def check_track_isolation(before, after, preset):
    old, source = before.gltf, before.blob
    new, candidate = after.gltf, after.blob
    untouched = set(old) - {'animations', 'bufferViews', 'accessors', 'buffers'}
    if (old.keys() != new.keys() or any(old[key] != new[key] for key in untouched)
            or candidate[:len(source)] != source
            or any(new[key][:len(old[key])] != old[key] for key in ('bufferViews', 'accessors'))):
        raise ValueError('Base GLB geometry, hierarchy, bind or material changed.')
    original, = old['animations']
    alternate, = new['animations']
    if original['channels'] != alternate['channels'] or len(original['samplers']) != len(alternate['samplers']):
        raise ValueError('Animation channel definitions changed.')
    changed = set()
    for channel in original['channels']:
        i = channel['sampler']
        old_sampler, new_sampler = original['samplers'][i], alternate['samplers'][i]
        if old_sampler == new_sampler:
            continue
        joint = before.nodes[channel['target']['node']]['name']
        if (channel['target']['path'] != 'rotation' or dict(new_sampler, output=old_sampler['output']) != old_sampler
                or new_sampler['output'] < len(old['accessors'])):
            raise ValueError(f'Unexpected animation change on {joint}.')
        changed.add(joint)
    if changed != targets_for(preset) or before.duration != after.duration:
        raise ValueError('Incorrect rotation coverage or duration.')
    return sorted(changed)


def measurements(path, preset, baseline, skin):
    clip = Clip(*load(path))
    changed = check_track_isolation(baseline, clip, preset) if preset else []
    keys = np.asarray(baseline.tracks[baseline.by_name['wrist.L']]['rotation'][0])
    if len(keys) != 91 or (keys[0], keys[-1]) != (0., 4.):
        raise ValueError('Expected the pinned 91-key timeline.')
    times = np.sort(np.r_[keys, (keys[:-1] + keys[1:]) / 2])
    phases = {2 * i: name for i, name in ((0, 'standing'), (15, 'shallow'), (29, 'descent'), (45, 'bottom'),
                                         (61, 'ascent'), (75, 'returning'), (90, 'end'))}
    bind = dict(zip(skin['names'], np.linalg.inv(skin['ibm'].astype(float)), strict=True))
    neutral = {s:Rotation.from_matrix(np.linalg.solve(bind['lowerarm02.'+s], bind['wrist.'+s])[:3,:3])
               for s in SIDES}
    wrist_nodes = {baseline.by_name[j] for j in WRISTS}
    hand_nodes = wrist_nodes.copy()
    while children := {i for i, p in baseline.parent.items() if p in hand_nodes} - hand_nodes:
        hand_nodes.update(children)
    body_nodes = set(skin['joints']) - hand_nodes
    ids, weights = (skin['attributes'][key] for key in ('JOINTS_0', 'WEIGHTS_0'))
    affected = (np.isin(np.asarray(skin['joints'])[ids], list(hand_nodes)) & (weights > 0)).any(axis=1)
    rest, tri = skin['attributes']['POSITION'], skin['tri']
    _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)
    selection = {s:masks(skin, s) for s in SIDES}
    region_names = ('wrist_boundary', 'forearm', 'hand', 'thumb_web')
    prepared = {s:{name:prepare_deformation(rest, tri, selection[s][name]) for name in region_names} for s in SIDES}
    faces = {s:tri[selection[s]['hand'][tri].all(axis=1)] for s in SIDES}
    summary = {s:{region:dict(minimum=1e9, maximum=0., failed_samples=0, max_collapsed_faces=0)
                  for region in region_names} for s in SIDES}
    max_neutral, max_body, max_wrist, max_hand, max_joint_matrix = 0., 0., 0., 0., 0.
    poses = {}
    first = None
    for index, t in enumerate(times):
        matrices = clip.world(t)
        world = np.asarray([matrices[i] for i in range(len(clip.nodes))])
        points = posed_vertices(skin, world)
        if preset:
            initial = baseline.world(t)
            control = posed_vertices(skin, initial)
            delta = np.linalg.norm(points - control, axis=1)
            max_body = max(max_body, float(delta[~affected].max()))
            max_hand = max(max_hand, float(delta[affected].max()))
            max_wrist = max(max_wrist, *(float(np.linalg.norm(world[i, :3, 3] - np.asarray(initial[i])[:3, 3]))
                                         for i in wrist_nodes))
            max_joint_matrix = max(max_joint_matrix, *(float(np.max(abs(world[i] - initial[i]))) for i in body_nodes))
        if first is None:
            first = points
        phase = phases.get(index)
        if phase:
            poses[phase] = {'seconds':float(t), 'key_index':index//2}
        for side in SIDES:
            w, fore, middle = (world[baseline.by_name[n+'.'+side]] for n in ('wrist','lowerarm02','finger3-1'))
            relative = Rotation.from_matrix(np.linalg.solve(fore, w)[:3,:3])
            error = float(np.degrees((neutral[side].inv() * relative).magnitude()))
            max_neutral = max(max_neutral, error)
            for name, args in prepared[side].items():
                result = measure_deformation(points, args)
                item = summary[side][name]
                item['minimum'] = min(item['minimum'], result['minimum'])
                if result['maximum'] > item['maximum']:
                    edges, lengths, _, _ = args
                    edge = int(np.argmax(np.linalg.norm(points[edges[:,0]]-points[edges[:,1]], axis=1) / lengths))
                    item.update(maximum=result['maximum'], longest_edge=edges[edge].tolist(), longest_edge_time_s=float(t))
                item['failed_samples'] += int(not result['passed'])
                item['max_collapsed_faces'] = max(item['max_collapsed_faces'], result['triangles_below_tenth_area'])
            if phase:
                a, b = w[:3,3]-fore[:3,3], middle[:3,3]-w[:3,3]
                poses[phase][side] = dict(wrist_position_m=w[:3,3].tolist(),
                    wrist_world_xyzw=Rotation.from_matrix(w[:3,:3]).as_quat().tolist(),
                    wrist_relative_xyzw=relative.as_quat().tolist(), neutral_error_deg=error,
                    forearm_to_palm_deg=float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b)),a@b))),
                    hand_crossings=self_crossings(points, faces[side], weld))
    loop = float(np.linalg.norm(first - points, axis=1).max())
    checks = dict(wrist_hand_deformation=all(not row['failed_samples'] for side in summary.values()
                                           for name,row in side.items() if name != 'forearm'),
        forearm_deformation=all(not summary[s]['forearm']['failed_samples'] for s in SIDES),
        phase_hand_separation=all(row[s]['hand_crossings']['margin']==0 for row in poses.values() for s in SIDES),
        frame_preservation=max(max_body, max_wrist, max_joint_matrix) < LIMIT_M,
        loop=loop < LIMIT_M, neutral_wrist=max_neutral < .001)
    status = 'PASS' if all(checks.values()) else 'FAIL'
    if preset and not checks['forearm_deformation'] and all(v for k,v in checks.items() if k != 'forearm_deformation'):
        status = 'PARTIAL'
    return dict(glb_sha256=sha(path), status=status, checks=checks,
                changed_rotation_channels=changed, scope='Exported LBS at all keys and midpoints. Proper nonadjacent hand crossings at named phases.',
                samples=len(times), phases=poses, deformation=summary,
                worst_neutral_error_deg=max_neutral, max_outside_vertices_m=max_body,
                max_hand_region_delta_m=max_hand, max_wrist_trajectory_delta_m=max_wrist,
                max_other_joint_matrix_delta=max_joint_matrix, max_loop_delta_m=loop)


def validate(run):
    out = directory(run)
    build = out/'build.json'
    manifest = json.loads(build.read_bytes())
    if manifest['schema'] != 'fms-athlete-unloaded-hand/1' or manifest['inputs'] != input_records():
        raise ValueError('Unverified wrist study input.')
    if set(manifest['models']) != set(PRESETS):
        raise ValueError('Missing candidate preset.')
    for record in manifest['sources'] + manifest['notices']:
        verify_file(record, ROOT)
    doc, blob = load(ATHLETE)
    original, skin = Clip(doc, blob), body(doc, blob)
    results = {'saved-athlete':measurements(ATHLETE, None, original, skin)}
    for name in PRESETS:
        model = out/(name+'.glb')
        if manifest['models'][name]['asset'] != fingerprint(model):
            raise ValueError(f'Candidate hash mismatch for {name}.')
        results[name] = measurements(model, name, original, skin)
    statuses = {results[name]['status'] for name in PRESETS}
    status = 'FAIL' if 'FAIL' in statuses else 'PARTIAL' if 'PARTIAL' in statuses else 'PASS'
    return dict(schema='fms-athlete-wrist-geometry/1', build=fingerprint(build),
                validator=fingerprint(Path(__file__)), cases=results,
                tracking='Both wrists and forearms, actual GLB surfaces and original source animation.',
                appearance='pending', movement='pending', human_review='pending', public_ready=False,
                status=status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    args = parser.parse_args()
    report = directory(args.run)/'geometry-review.json'
    if report.exists():
        parser.exit(1, f'Use a fresh build to retain {report.name}.\n')
    result = validate(args.run)
    with report.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(result['status'], report)
    return {'PASS': 0, 'FAIL': 1, 'PARTIAL': 2}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
