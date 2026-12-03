"""Static reachability of the existing left index pad with the shaft frame fixed."""

import argparse
from collections import Counter
from copy import deepcopy
import json
import shutil

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import ROOT, digest, output_path, unit
from hand_capabilities_validate import Clip, load, masks
from hand_contact_alignment import SOURCE, SOURCE_HASH, case_data, frame, inspect
from hand_contact_geometry import _point_triangle, closest_surface
from hand_cycle_validate import prepare_deformation
from hand_pad_seating import repaired_state
from hand_palm_closure import PalmDiagnostics, distribution
from head_support_validate import crossings, equipment_triangles, influence_masks, nearest_surface


INDEX = tuple(f'finger2-{segment}.L' for segment in (1, 2, 3))
NEUTRAL = SOURCE.with_name('thumb-plane-m20.glb')
BARE = output_path('deform-opposition-refinement-01')
PINS = {
    SOURCE: SOURCE_HASH,
    NEUTRAL: '9fdd880d83167e3ebc034f62fd85cbad62767331542e71dbd93dab4035771436',
    BARE / 'cycle-native.glb': '7571364327e8d53d9b1a29e6d6c357256f588637c22c0b61f4228eef9f084b55',
    BARE / 'opposition-dense.json': 'e55510faf757afda9773dd5084e396ea61d3bfa5cc5282c09da6c523e510625d',
}
CONTACT_BAND = .002
EDGE_MIN, EDGE_MAX = .5, 2.
# Conservative error guard for floating-point proof bounds, not a pose tolerance.
BOUND_GUARD_M = 1e-8


def angular_range(coefficients, start, stop):
    """Range of a + b cos(t) + c sin(t) over an entire closed angle interval."""
    offset, cosine, sine = coefficients
    ends = [offset + cosine * np.cos(t) + sine * np.sin(t) for t in (start, stop)]
    phase = np.arctan2(sine, cosine)
    radius = np.hypot(cosine, sine)
    maximum_inside = (phase - start) % (2 * np.pi) <= stop - start
    minimum_inside = (phase + np.pi - start) % (2 * np.pi) <= stop - start
    return (np.where(minimum_inside, offset - radius, np.minimum(*ends)),
            np.where(maximum_inside, offset + radius, np.maximum(*ends)))


def rotation_terms(axis, vector):
    along = (vector @ axis)[..., None] * axis
    return along, vector - along, np.cross(axis, vector)


def certify_flexion(axis, lever, forward, pip_limit, edges, rest, fixed, moving,
                     off_axis_deg, parent_error):
    """Reject intervals using distal reach or an edge unaffected by PIP/DIP.

    Cover the complete measured flexion circle, allowing any rotation within
    off_axis_deg of that circle. No distal angles, pose scoring or pose exports.
    An unresolved interval is reported as such even if very small.
    """
    delta = 2 * np.sin(np.deg2rad(off_axis_deg) / 2) + parent_error
    pip_coefficients = np.array(rotation_terms(axis, lever)) @ forward
    pip_allowance = delta * np.linalg.norm(lever) + BOUND_GUARD_M
    terms = np.array(rotation_terms(axis, moving))
    # ||fixed + R moving||² = ||fixed||² + ||moving||² + 2 fixed·R moving.
    strain_coefficients = 2 * np.einsum('tei,ei->te', terms, fixed)
    strain_coefficients[0] += (fixed**2 + moving**2).sum(axis=1)
    allowance = delta * np.linalg.norm(moving, axis=1) + BOUND_GUARD_M
    intervals = []
    pending = [(-np.pi, np.pi, 0)]
    while pending:
        start, stop, depth = pending.pop()
        interval = dict(delta_degrees=np.rad2deg([start, stop]).tolist())
        lower, _ = angular_range(pip_coefficients, start, stop)
        if lower - pip_allowance > pip_limit:
            intervals.append(dict(interval, reason='reach', pip_forward_lower_m=float(lower - pip_allowance)))
            continue
        lower, upper = angular_range(strain_coefficients, start, stop)
        minimum = (np.sqrt(np.maximum(lower, 0)) - allowance) / rest
        maximum = (np.sqrt(np.maximum(upper, 0)) + allowance) / rest
        compression, stretch = int(maximum.argmin()), int(minimum.argmax())
        if maximum[compression] < EDGE_MIN:
            intervals.append(dict(interval, reason='compression', edge=edges[compression].tolist(),
                                  ratio_upper=float(maximum[compression])))
        elif minimum[stretch] > EDGE_MAX:
            intervals.append(dict(interval, reason='stretch', edge=edges[stretch].tolist(),
                                  ratio_lower=float(minimum[stretch])))
        elif depth == 12:
            intervals.append(dict(interval, reason='unresolved'))
        else:
            middle = (start + stop) / 2
            pending.extend(((middle, stop, depth + 1), (start, middle, depth + 1)))
    counts = Counter(interval['reason'] for interval in intervals)
    return dict(off_axis_deg=off_axis_deg, excluded=not counts['unresolved'],
                counts=dict(counts), intervals=intervals)


def distal_reach(data, vertices, joint_ids, parent, local):
    """Enclose every pad point in a ball about PIP, granting free distal rotation."""
    attrs = data['attributes']
    indices, weights = attrs['JOINTS_0'][vertices], attrs['WEIGHTS_0'][vertices]
    if not np.isin(indices[weights > 0], joint_ids[1:]).all():
        raise ValueError('Unexpected pad influences outside the two distal bones')
    if np.any(weights < 0) or not np.allclose(weights.sum(axis=1), 1, atol=1e-7, rtol=0):
        raise ValueError('Expected normalized convex pad weights')
    positions = attrs['POSITION'][vertices].astype(float)
    offsets = [positions @ data['ibm'][joint, :3, :3].T + data['ibm'][joint, :3, 3]
               for joint in joint_ids[1:]]
    scale = [np.linalg.norm(matrix[:3, :3], 2) for matrix in local]
    mcp_scale = np.linalg.norm(parent, 2) * scale[0]
    # Fixed local scale factors bound every rotation of the two distal bones.
    pip_radius = mcp_scale * scale[1] * np.linalg.norm(offsets[0], axis=1)
    pip_to_dip = np.linalg.norm(local[2][:3, 3])
    dip_radius = mcp_scale * scale[1] * (pip_to_dip + scale[2] * np.linalg.norm(offsets[1], axis=1))
    samples = (weights * (np.where(indices == joint_ids[1], pip_radius[:, None], dip_radius[:, None]))).sum(axis=1)
    return float(samples.max() + BOUND_GUARD_M)


def mesh_target(case, positions, forward):
    equipment = equipment_triangles(case['g'], case['b'])
    shaft_ids = np.flatnonzero((abs(equipment[:, :, 0]).max(axis=1) < .076) &
                               (np.ptp(equipment[:, :, 0], axis=1) > .01))
    matrix = case['world'][case['clip'].by_name['Dumbbell']]
    shaft = equipment[shaft_ids] @ matrix[:3, :3].T + matrix[:3, 3]
    # Select the exposed facet closest to MCP and its companion triangle. This
    # defines the index-side approach sector before any pose evaluation.
    mcp = positions[0]
    closest = _point_triangle(np.broadcast_to(mcp, (len(shaft), 3)), shaft)
    distances = np.linalg.norm(closest - mcp, axis=1)
    normals = np.cross(shaft[:, 1] - shaft[:, 0], shaft[:, 2] - shaft[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    eligible = np.flatnonzero(normals @ forward > 0)
    facet = eligible[distances[eligible].argmin()]
    patch = np.flatnonzero(normals @ normals[facet] > 1 - 1e-7)
    if len(shaft_ids) != 48 or len(patch) != 2:
        raise ValueError('Unexpected faceted shaft topology')
    return shaft, shaft_ids, patch, dict(
        shaft_face_ids=shaft_ids.tolist(), patch_face_ids=shaft_ids[patch].tolist(),
        patch_triangles_world_m=shaft[patch].tolist(), patch_normal_world=normals[facet].tolist(),
        center_witness_world_m=closest[facet].tolist(), center_witness_face_id=int(shaft_ids[facet]),
        axis_world=matrix[:3, 0].tolist(), world_matrix=matrix.tolist(),
        radius_m=float(np.linalg.norm(equipment[shaft_ids, :, 1:], axis=2).max()),
        axial_extent_local_m=[float(equipment[shaft_ids, :, 0].min()), float(equipment[shaft_ids, :, 0].max())],
        mcp_to_shaft_m=float(distances.min()))


def pad_witness(positions, triangles, faces, target, target_ids):
    witness = closest_surface(positions[triangles[faces]], target)
    witness['hand_face_index'] = int(faces[witness['hand_face_index']])
    witness['equipment_face_index'] = int(target_ids[witness['equipment_face_index']])
    witness['normal_dot'] = float(np.dot(witness['hand_normal'], witness['equipment_normal']))
    return witness


def solve_bounds(case, neutral, cycle, pad_vertices, shaft):
    data, clip, posed = case['data'], case['clip'], case['posed']
    nodes = [clip.by_name[name] for name in INDEX]
    if [clip.parent[n] for n in nodes[1:]] != nodes[:-1] or any(
            clip.gltf['nodes'][node].get('children', []) != nodes[i+1:i+2] for i, node in enumerate(nodes)):
        raise ValueError('Expected one isolated three-joint index chain')
    joint_ids = [data['joints'].index(i) for i in nodes]
    worlds = [case['world'][i] for i in nodes]
    local = [case['local'][name] for name in INDEX]
    positions = np.array([matrix[:3, 3] for matrix in worlds])
    lengths = np.linalg.norm(np.diff(positions, axis=0), axis=1)
    mcp, pip, _ = positions
    lever = pip - mcp
    forward = np.asarray(frame(case)['longitudinal'])
    parent = case['world'][clip.parent[nodes[0]]][:3, :3]
    reach = distal_reach(data, pad_vertices, joint_ids, parent, local)
    forward_shaft = float(np.max((shaft - mcp) @ forward))
    pip_limit = forward_shaft + reach + CONTACT_BAND

    parent_rotation = Rotation.from_matrix(parent)
    parent_error = 2 * np.linalg.norm(parent - parent_rotation.as_matrix(), 2) / np.linalg.svd(parent, compute_uv=False).min()
    neutral_local = [Rotation.from_quat(neutral['clip'].local(neutral['clip'].by_name[name], 0)[1]) for name in INDEX]
    base_local = [Rotation.from_quat(clip.local(node, 0)[1]) for node in nodes]
    flexion = [(start.inv() * end).as_rotvec() for start, end in zip(neutral_local, base_local)]
    axis = parent_rotation.apply(base_local[0].apply(unit(flexion[0])))
    neutral_lever = parent_rotation.apply((neutral_local[0] * base_local[0].inv()).apply(parent_rotation.inv().apply(lever)))
    neutral_angle = np.arccos(np.clip(unit(neutral_lever) @ forward, -1, 1))
    late_angles = [float((Rotation.from_quat(cycle.local(cycle.by_name[name], 0)[1]).inv() *
                          Rotation.from_quat(cycle.local(cycle.by_name[name], 3)[1])).magnitude()) for name in INDEX]
    projection_guard = 2 * parent_error * lengths[0] + BOUND_GUARD_M
    best_pip = lengths[0] * np.cos(min(np.pi, neutral_angle + late_angles[0])) - projection_guard
    minimum_turn = np.arccos(np.clip((pip_limit + projection_guard) / lengths[0], -1, 1)) - neutral_angle

    attrs = data['attributes']
    weights = attrs['WEIGHTS_0'].astype(float)
    indices = attrs['JOINTS_0']
    hand = masks(data, 'L')['hand']
    edges, rest, *_ = prepare_deformation(attrs['POSITION'], data['tri'], hand)
    root_mass = (weights * (indices == joint_ids[0])).sum(axis=1)
    distal_mass = (weights * np.isin(indices, joint_ids[1:])).sum(axis=1)
    select = (distal_mass[edges] == 0).all(axis=1) & (root_mass[edges] > 0).any(axis=1)
    edges, rest = edges[select], rest[select]
    if not len(edges):
        raise ValueError('Expected MCP-only hand transition edges')
    operator = worlds[0] @ data['ibm'][joint_ids[0]]
    moving = (attrs['POSITION'] @ operator[:3, :3].T + operator[:3, 3] - mcp) * root_mass[:, None]
    moving = moving[edges[:, 1]] - moving[edges[:, 0]]
    fixed = posed[edges[:, 1]] - posed[edges[:, 0]] - moving
    # A 15° neighborhood covers as much off-axis rotation as the original
    # isolated index MCP increment. It is an engineering sensitivity test.
    envelopes = [certify_flexion(axis, lever, forward, pip_limit, edges, rest, fixed, moving,
                                 margin, parent_error) for margin in (0., 15.)]
    return dict(index_joints=[dict(name=name, origin_world_m=world[:3, 3].tolist(),
                                   frame_world=world.tolist(), local_matrix=matrix.tolist(),
                                   measured_flexion_axis_local=unit(vector).tolist(),
                                   baseline_flexion_deg=float(np.rad2deg(np.linalg.norm(vector))),
                                   late_bare_cycle_deg=float(np.rad2deg(angle)))
                              for name, world, matrix, vector, angle in zip(INDEX, worlds, local, flexion, late_angles)],
                phalanx_joint_spans_m=lengths.tolist(), pad_radius_about_pip_upper_m=reach,
                maximal_shaft_forward_from_mcp_m=forward_shaft,
                required_pip_forward_maximum_m=pip_limit,
                best_pip_inside_validated_mcp_angle_m=float(best_pip),
                minimum_gap_inside_validated_mcp_angle_m=float(best_pip - reach - forward_shaft),
                minimum_mcp_turn_from_neutral_deg=float(np.rad2deg(max(0, minimum_turn))),
                validated_angle_envelope_excluded=bool(best_pip > pip_limit),
                forward_world=forward.tolist(), flexion_axis_world=axis.tolist(),
                parent_linear_rotation_error_bound=float(parent_error), mcp_only_ordinary_edges=len(edges),
                flexion_proofs=envelopes)


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    if any(digest(path) != sha for path, sha in PINS.items()):
        raise ValueError('A pinned control or validation report changed')
    dense = json.loads((BARE / 'opposition-dense.json').read_bytes())
    if not dense['passed'] or dense['samples'] != 5761 or dense['candidate_sha256'] != PINS[BARE / 'cycle-native.glb']:
        raise ValueError('The bare comparison must retain passing dense evidence')
    case, neutral = case_data(SOURCE), case_data(NEUTRAL)
    cycle = Clip(*load(BARE / 'cycle-native.glb'))
    diagnostic = PalmDiagnostics(repaired_state()[0])
    data, posed = case['data'], case['posed']
    tri = data['tri']
    np.testing.assert_array_equal(tri, diagnostic.tri)
    np.testing.assert_array_equal(data['attributes']['POSITION'], diagnostic.rest)
    samples = diagnostic.pads[2]
    on_pad = np.isin(diagnostic.weld, diagnostic.weld[samples])
    faces = np.flatnonzero(on_pad[tri].all(axis=1))
    positions = np.array([case['world'][case['clip'].by_name[name]][:3, 3] for name in INDEX])
    shaft, shaft_ids, patch, target = mesh_target(case, positions, np.asarray(frame(case)['longitudinal']))
    all_shaft = pad_witness(posed, tri, faces, shaft, shaft_ids)
    selected = pad_witness(posed, tri, faces, shaft[patch], shaft_ids[patch])
    bounds = solve_bounds(case, neutral, cycle, np.unique(tri[faces]), shaft)
    blocked = bounds['validated_angle_envelope_excluded'] and bounds['flexion_proofs'][-1]['excluded']
    baseline = inspect(case, case, case['world'], None, np.asarray(target['world_matrix']))
    if not baseline['technical_pass']:
        raise ValueError('Preserved fixture no longer passes its scoped gates')
    attrs = data['attributes']
    regions = influence_masks(data['names'], attrs['JOINTS_0'], attrs['WEIGHTS_0'])['L']
    surfaces = {name: posed[tri[regions[region][tri].all(axis=1)]] for name, region in
                dict(palm='palm', thumb='digit1', index='digit2', middle='digit3', ring='digit4', little='digit5').items()}
    collisions = {name: crossings(surfaces['index'], other) for name, other in surfaces.items() if name != 'index'}
    target.update(closest_baseline_pad=selected,
                  center_witness_support_clearance_m={name: float(nearest_surface([target['center_witness_world_m']], surfaces[name])[0])
                                                      for name in ('palm', 'thumb')})
    gap_samples = nearest_surface(posed[samples], shaft)
    pad_triangles = posed[tri[faces]]
    normals = np.cross(pad_triangles[:, 1] - pad_triangles[:, 0], pad_triangles[:, 2] - pad_triangles[:, 0])
    if any(digest(path) != sha for path, sha in PINS.items()):
        raise ValueError('Pinned inputs changed during assessment')
    folder.mkdir()
    shutil.copyfile(SOURCE, folder / 'baseline.glb')
    shutil.copytree(SOURCE.parent / 'licenses', folder / 'licenses')
    shutil.copyfile(SOURCE.with_name('ATTRIBUTION.md'), folder / 'ATTRIBUTION.md')
    source_manifest = json.loads(SOURCE.with_name('manifest.json').read_bytes())
    row = deepcopy(next(item for item in source_manifest['cases'] if item['id'] == 'one-hand-support'))
    row.update(id='baseline', name='Preserved static support', glb='baseline.glb',
               expectedPositions={name: case['world'][node][:3, 3].tolist() for name, node in zip(data['names'], data['joints'])} |
                                 {'Dumbbell': np.asarray(target['world_matrix'])[:3, 3].tolist()},
               fingerFocus=((np.asarray(selected['hand_point']) + selected['equipment_point']) / 2).tolist(),
               wristFocus=case['world'][case['clip'].by_name['wrist.L']][:3, 3].tolist(), contactDistance=.39,
               contactDiagnostics=[dict(region='Distal index pad to selected shaft facet', handPoint=selected['hand_point'],
                                        equipmentPoint=selected['equipment_point'], handNormal=selected['hand_normal'],
                                        equipmentNormal=selected['equipment_normal'], gapMm=selected['gap_m'] * 1000)],
               notes='Experiment A only. Preserved static support and measured index gap. No accepted index contact.')
    manifest = dict(schema='hand-capabilities/1', side='L', cases=[row], cameraDistance=.65,
                    bilateral_allowed=False, proof_outcome='BLOCKED' if blocked else 'UNRESOLVED')
    write_json(folder / 'manifest.json', manifest)
    baseline.pop('contactDiagnostics')
    write_json(folder / 'validation.json', dict(schema='hand-capabilities-validation/1', status='PASS',
               manifest_sha256=digest(folder / 'manifest.json'),
               cases=[dict(id='baseline', glb_sha256=SOURCE_HASH, status='PASS', **baseline)]))
    report = dict(outcome=manifest['proof_outcome'], baseline_sha256=SOURCE_HASH, target=target, bounds=bounds,
                  gates=dict(contact_band_m=CONTACT_BAND, minimum_edge_ratio=EDGE_MIN, maximum_edge_ratio=EDGE_MAX,
                             patch='At least 3 edge-connected pad triangles within 2 mm at all corners and centroids, with opposed normals (dot <= -0.5); separate penetration and crossing gates.'),
                  pad=dict(sample_vertices=samples.tolist(), faces=faces.tolist(),
                           area_m2=float(np.linalg.norm(normals, axis=1).sum() / 2),
                           area_weighted_normal_world=unit(normals.sum(axis=0)).tolist(),
                           sample_gap_m=distribution(gap_samples), closest=all_shaft,
                           face_count_in_band=0 if all_shaft['gap_m'] > CONTACT_BAND else None,
                           area_in_band_m2=0 if all_shaft['gap_m'] > CONTACT_BAND else None),
                  baseline_index_crossings=collisions, modified_pose=None, human_approval='PENDING',
                  limits='Rig stores free local rotations. Scope covers the reviewed MCP angle and the measured flexion plane with the declared angular neighborhood, granting unconstrained PIP/DIP. No physiological joint limits or motion acceptance inferred.',
                  inputs={path.relative_to(ROOT).as_posix(): sha for path, sha in PINS.items()})
    write_json(folder / 'reachability.json', report)
    print(report['outcome'], folder / 'reachability.json', flush=True)
    return report


def write_json(path, value):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    build(args.run)
