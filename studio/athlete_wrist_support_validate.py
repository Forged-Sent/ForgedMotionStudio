"""Measure the wrist support on exported skin across the retained squat."""

import argparse
import json

import numpy as np

from athlete_elbow_blend import weighted_binary
from athlete_relaxed_validate import PHASES, crossing_pairs, hand_frame, terminal_rows
from athlete_wrist_build import ATHLETE, MOTION, directory
from athlete_wrist_support_build import CONTROL, PARENT, TARGET, verify_build
from hand_capabilities_validate import Clip, body, load, masks, posed_vertices
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_grip_rig import HandRig, angle_between
from hand_skin_basis import json_file
from hand_skin_support import HandSkinSupport
from squat_pelvis_consumers import shading_angles


SCHEMA = 'fms-athlete-wrist-support-geometry/1'
POSITION_LIMIT_M = 1e-5
ANGLE_LIMIT_DEG = .001


def summarize(row, points, region, time):
    measured = measure_deformation(points, region)
    edges, lengths, _, _ = region
    if measured['minimum'] < row.get('minimum', np.inf):
        ratios = np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1) / lengths
        row.update(minimum=measured['minimum'], minimum_edge=edges[ratios.argmin()].tolist(),
                   minimum_time_s=float(time))
    row['maximum'] = max(row.get('maximum', 0.), measured['maximum'])
    row['failed_samples'] = row.get('failed_samples', 0) + int(not measured['passed'])
    row['maximum_collapsed_faces'] = max(row.get('maximum_collapsed_faces', 0), measured['triangles_below_tenth_area'])


def evaluate(out):
    build = verify_build(out)
    clips = {name: Clip(*load(path)) for name, path in (
        ('saved', ATHLETE), ('neutral', PARENT), ('relaxed', CONTROL), ('supported', out/TARGET))}
    skins = {name: body(clip.gltf, clip.blob) for name, clip in clips.items()}
    base, model = clips['relaxed'], clips['supported']
    original, candidate = skins['relaxed'], skins['supported']
    source_weights, weights = (skin['attributes']['WEIGHTS_0'] for skin in (original, candidate))
    changed = (source_weights != weights).any(axis=1)
    if (base.gltf != model.gltf or model.blob != weighted_binary(base.gltf, base.blob, original, weights)
            or not changed.any() or not np.array_equal(source_weights > 0., weights > 0.)):
        raise ValueError('Expected only replacement of the active four-weight skin payload')

    support = HandSkinSupport(base, original)
    rest, tri, weld = support.rest, support.tri, support.weld
    rigs = {side: HandRig.from_skin(base, original, side) for side in 'LR'}
    band, reference, plans, patches, tips, wrists = {}, {}, {}, [], {}, []
    changed_count = np.zeros(len(rest), dtype=int)
    for side, rig in rigs.items():
        region = masks(original, side)
        a, b = (original['names'].index(name) for name in rig.arm[1:3])
        pair = np.isin(support.joints, [a, b])
        side_changed = ((source_weights != weights) & pair).any(axis=1)
        changed_count += side_changed
        if (np.any((source_weights != weights)[side_changed] & ~pair[side_changed])
                or np.any((weights > source_weights) & (support.joints == a))
                or np.any((weights < source_weights) & (support.joints == b))
                or not np.allclose((weights*pair).sum(axis=1, dtype=float),
                                   (source_weights*pair).sum(axis=1, dtype=float), rtol=0., atol=1e-7)
                or side_changed.sum() != build['calibration']['sides'][side]['vertices']):
            raise ValueError(f'Unexpected changed weight pair on {side}')
        held = support.sides[side]
        if np.any(side_changed[np.isin(weld, weld[np.r_[held.palm, held.distal]])]):
            raise ValueError(f'Unexpected palm or terminal-pad movement on {side}')

        band[side] = region['wrist_boundary']
        band_rows = np.flatnonzero(band[side])
        paired = ((source_weights * (support.joints == b)).sum(axis=1) > 0.)[band_rows]
        # In the paired band, evaluate the actual contribution from the old
        # proximal operator relative to the distal one. Other joints stay as
        # decoded in each clip, so thumb flexion cannot affect this witness.
        reference[side] = dict(proximal=a, distal=b, rows=band_rows, paired=paired,
            samples=np.c_[rest[band_rows], np.ones(len(band_rows))])
        faces = np.flatnonzero(side_changed[tri].any(axis=1))
        patches.append(faces)
        incident = np.zeros(len(rest), dtype=bool)
        incident[tri[faces].ravel()] = True
        plans[side] = {name: prepare_deformation(rest, tri, selected) for name, selected in (
            ('incident', incident), *((key, region[key]) for key in ('forearm', 'wrist_boundary', 'hand', 'thumb_web')))}
        tips[side] = [terminal_rows(rig, digit) for digit in ('thumb', 'index')]
        wrists.append(rig.joints[rig.wrist]['node'])
    if np.any(changed_count != changed) or not np.array_equal(changed, support.whole_welds(changed)[weld]):
        raise ValueError('The changed skin escapes the two welded forearm pairs')

    keys = np.asarray(base.tracks[wrists[0]]['rotation'][0], dtype=float)
    frames = json.loads(MOTION.read_bytes())['frames']
    if len(keys) != 91 or len(frames) != len(keys) or keys[0] != 0. or keys[-1] != 4.:
        raise ValueError('The source and exported four-second pose schedules differ')
    phases = {float(keys[key]): (label, key) for label, key in PHASES.items()}
    off_grid = keys[1:-1:4] + .271 * np.diff(keys)[1::4]
    samples = np.sort(np.r_[keys, (keys[:-1]+keys[1:])/2., off_grid])
    reports = {name: {side: {region: {} for region in plans[side]} for side in rigs} for name in clips}
    maximum = dict(surface_change_m=0., outside_changed_rows_m=0., added_split_seam_m=0.,
        neutral_wrist_matrix_delta=0., saved_wrist_path_delta_m=0., corrected_wrist_angle_deg=0.)
    leak = {side: {name: 0. for name in ('relaxed', 'supported')} for side in rigs}
    worst_leak = {side: {} for side in rigs}
    phase_rows, collisions = {}, []
    maximum_pairs = maximum_gated = 0
    first = None
    for time in samples:
        world, surfaces = {}, {}
        for name in ('saved', 'neutral', 'relaxed', 'supported'):
            evaluated = clips[name].world(time) if name != 'supported' else world['relaxed']
            world[name] = np.asarray([evaluated[i] for i in range(len(base.nodes))])
            surfaces[name] = posed_vertices(skins[name], world[name])
        before, after = surfaces['relaxed'], surfaces['supported']
        if first is None:
            first = after
        delta = after - before
        for name, value in (
            ('surface_change_m', delta), ('outside_changed_rows_m', delta[~changed]),
            ('added_split_seam_m', delta[changed] - delta[support.first][weld[changed]]),
            ('saved_wrist_path_delta_m', (world['supported'] - world['saved'])[wrists, :3, 3]),
        ):
            maximum[name] = max(maximum[name], float(np.linalg.norm(value, axis=1).max()))
        maximum['neutral_wrist_matrix_delta'] = max(maximum['neutral_wrist_matrix_delta'],
            float(abs((world['supported'] - world['neutral'])[wrists]).max()))
        pairs, gated = crossing_pairs(after, tri, weld, patches)
        maximum_pairs, maximum_gated = max(maximum_pairs, len(pairs)), max(maximum_gated, gated)
        if len(pairs):
            collisions.append(dict(seconds=float(time), pairs=pairs.tolist()))

        phase = phases.get(time)
        if phase:
            label, key = phase
            phase_record = phase_rows[label] = dict(seconds=float(time), source_key=key, sides={})
        for side, rig in rigs.items():
            local = hand_frame(rig, world['supported'], after, tips[side])
            maximum['corrected_wrist_angle_deg'] = max(maximum['corrected_wrist_angle_deg'], local['wrist_error_deg'])
            spec = reference[side]
            a, b, rows = (spec[key] for key in ('proximal', 'distal', 'rows'))
            a_op, b_op = [world['relaxed'][original['joints'][slot]] @ original['ibm'][slot] for slot in (a, b)]
            gap = np.linalg.norm(spec['samples'] @ (a_op - b_op)[:3, :].T, axis=1) * spec['paired']
            for name, matrix in (('relaxed', source_weights), ('supported', weights)):
                mass = (matrix[rows] * (support.joints[rows] == a)).sum(axis=1)
                distance = gap * mass
                i = distance.argmax()
                if distance[i] > leak[side][name]:
                    leak[side][name] = float(distance[i])
                    worst_leak[side][name] = dict(vertex=int(rows[i]), seconds=float(time))
            for name in clips:
                for region, plan in plans[side].items():
                    summarize(reports[name][side][region], surfaces[name], plan, time)
            if phase:
                dirs = frames[key]['dirs']
                aims = [np.asarray(dirs[f'{name}.{side}']) for name in ('forearm', 'hand')]
                side_row = phase_record['sides'][side] = dict(
                    source_directions={name: dirs[f'{name}.{side}'] for name in ('upper_arm','forearm','hand')},
                    source_hand_from_forearm_deg=float(np.rad2deg(angle_between(*aims))),
                    models={})
                for name in clips:
                    entry = side_row['models'][name] = hand_frame(rig, world[name], surfaces[name], tips[side])
                    ids = np.flatnonzero(band[side][tri].all(axis=1))
                    normals, valid = shading_angles(skins[name], world[name], ids, surfaces[name])
                    entry['wrist_corner_to_face_p95_deg'] = float(np.percentile(normals[valid], 95.))

    maximum['loop_m'] = float(np.linalg.norm(first - after, axis=1).max())
    checks = dict(wrist_calibrated=maximum['corrected_wrist_angle_deg'] < ANGLE_LIMIT_DEG,
        wrist_matrices_fixed=maximum['neutral_wrist_matrix_delta'] == 0. and maximum['saved_wrist_path_delta_m'] == 0.,
        skin_isolated=maximum['outside_changed_rows_m'] == 0. and maximum['added_split_seam_m'] < POSITION_LIMIT_M,
        strain=all(row['failed_samples'] == 0 for side in reports['supported'].values() for row in side.values()),
        no_proper_crossings=maximum_pairs == 0,
        proximal_leak_reduced=all(row['supported'] < row['relaxed'] for row in leak.values()),
        wrist_edges_improved=all(reports['supported'][s]['wrist_boundary']['minimum'] >
            reports['relaxed'][s]['wrist_boundary']['minimum'] for s in rigs),
        seam=maximum['loop_m'] < POSITION_LIMIT_M)
    return dict(schema=SCHEMA, asset=build['asset'], controls=build['inputs'],
        status='PASS' if all(checks.values()) else 'BLOCKED', checks=checks,
        samples=len(samples), sample_times_s=samples.tolist(), off_grid_samples=len(off_grid),
        changed_vertices=int(changed.sum()), changed_faces=sum(len(faces) for faces in patches),
        maximum=maximum, proximal_forearm_leak_m=leak, leak_witnesses=worst_leak, deformation=reports,
        crossings=dict(maximum_proper_pairs=maximum_pairs, maximum_pairs_at_margin=maximum_gated, witnesses=collisions),
        phase_matrices=phase_rows,
        scope='Every changed face versus all nearby body triangles. Weld-adjacent, coplanar and containment cases are excluded. '
              'Wrist compression uses original MPFB rest lengths. The thumb and relaxed digits use the retained rotation tracks.',
        appearance='pending', movement='pending', human_review='pending', public_ready=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    out = directory(parser.parse_args().run)
    if (out/'geometry.json').exists():
        parser.exit(1, 'Use a fresh run to retain the existing geometry report.\n')
    result = evaluate(out)
    json_file(out/'geometry.json', result)
    print(result['status'], result['samples'], result['checks'], result['maximum'])
    raise SystemExit(0 if result['status'] == 'PASS' else 2)
