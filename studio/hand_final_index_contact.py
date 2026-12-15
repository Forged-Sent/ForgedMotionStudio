"""Isolated index-pad contact test on the preserved five-region MPFB fixture."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import product
import json
import shutil
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import posed_vertices, preservation
from hand_contact_alignment import case_data, static_morphed_body
from hand_coupled_grip_ik import MATRIX_TOLERANCE, CoupledGrip, connected_triplets, skinned_mesh, subset_body
from hand_cycle_validate import prepare_deformation
from hand_index_feasibility import write_json
from hand_index_pad_diagnostics import diagnose_pad, face_margins, write_face_table
from hand_little_finger_reach import SEARCH_CLEARANCE_M, influenced_vertices
from hand_reference_contours import surface
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_transverse_grip import CONTACT_BANDS, POSE_LIMITS, assemble, measure_case, solve_bounded
from head_support_validate import crossings, influence_masks, surface_gap
from heatsy_gltf import accessor, save


BASE = output_path('little-finger-reach-proof')
PINS = {
    'little-finger.glb': '6f17e40774e8bc3616b193ca4ad50e30fd847f79dc7c88b3f6cc653092a4dd3c',
    'manifest.json': '03e62027a4cf44b2a908ef6a25b40121b106313db19c2840d797249c343420e9',
    'validation.json': '671575a8b0034dde6305a59b761dd508c35c5656bc924978e135e8a5e4b1da29',
    'grip-frame.json': 'ad583970ac051c5c787d0adbba041043d824632c57354929e9307f8e5a6d684a',
}
HELD = ('palm', 'thumb', 'middle', 'ring', 'little')
AXES = ('mcp', 'pip', 'dip', 'steer')
GRID_OFFSETS = (tuple(range(-4, 5, 2)), tuple(range(-6, 7, 2)), tuple(range(-6, 1, 2)), tuple(range(-3, 4)))
SENSITIVITY_DEGREES = .25
REFERENCE_TARGET = 'FinalIndexReference'


def steering_axis(flexion, proximal, pivot, hand_point, target):
    """Orient the neutral MCP side axis toward the limiting pad sample's target."""
    axis = unit(np.cross(flexion, proximal))
    moment = float(np.cross(axis, hand_point - pivot) @ (target - hand_point))
    return (axis if moment >= 0. else -axis), abs(moment)


class IndexStudy:
    def __init__(self, grip, held, diagnostic):
        self.grip, self.base, self.data = grip, grip.frozen, grip.data
        self.chain = grip.chains[0]
        tri = self.data['tri']
        self.held_faces = {name: np.asarray(held['contact'][name]['patch_faces'], dtype=int) for name in HELD}
        slots = [self.data['joints'].index(node) for node in self.chain.nodes]
        self.active = influenced_vertices(self.data['attributes'], grip.reference['attributes'], grip.selection, slots)
        if (self.active & (grip.regions['forearm'] | grip.regions['wrist_boundary'] | grip.regions['thumb'])).any():
            raise ValueError('Index channels affect a frozen limb region')
        if any(self.active[tri[self.held_faces[name]]].any() for name in HELD if name != 'palm'):
            raise ValueError('Index channels affect an established digit pad')
        self.runtime = subset_body(self.data, self.active)
        self.reference = subset_body(grip.reference, self.active)
        self.selection = grip.selection[self.active]
        self.reference_base = surface(self.reference, self.base['world'], self.runtime, self.selection)
        initial_error = np.linalg.norm(self.reference_base - self.base['posed'][self.active], axis=1).max()
        if initial_error >= MATRIX_TOLERANCE:
            raise ValueError('Index reference differs from the archived skin calibration')

        neutral, _ = self.chain.transforms(np.zeros(3))
        self.pivot = neutral[0, :3, 3]
        self.neutral_flexion = neutral[0, :3, :3] @ self.chain.driver[0, :, 0]
        target = diagnostic['best_oriented_triplet']
        self.side_axis, self.target_moment = steering_axis(self.neutral_flexion, neutral[1, :3, 3] - self.pivot,
            self.pivot, np.asarray(target['hand_point_world_m']), np.asarray(target['shaft_point_world_m']))
        self.parent_rotation = Rotation.from_matrix(self.chain.parent[:3, :3])
        self.neutral_local = Rotation.from_quat(self.chain.locals[0][1])

        region_geometry = [prepare_deformation(self.data['attributes']['POSITION'], tri, grip.regions[name])
                           for name in ('hand', 'wrist_boundary', 'thumb_web')]
        edge_ids, base_lengths, face_ids, base_areas = [], [], [], []
        for edge, length, face, area in region_geometry:
            moved_edge = self.active[edge].any(axis=1)
            moved_face = self.active[face].any(axis=1) & (area > 1e-12)
            edge_ids.append(edge[moved_edge])
            base_lengths.append(length[moved_edge])
            face_ids.append(face[moved_face])
            base_areas.append(area[moved_face])
        edges, faces = np.concatenate(edge_ids), np.concatenate(face_ids)
        self.rest_lengths, self.rest_areas = np.concatenate(base_lengths), np.concatenate(base_areas)
        pad = tri[grip.scene.face_ids['index']]
        palm = tri[self.held_faces['palm']]
        self.ids = np.unique(np.concatenate((np.flatnonzero(self.active), pad.ravel(), palm.ravel(),
                                             edges.ravel(), faces.ravel())))
        self.edges, self.faces, self.pad, self.palm = (np.searchsorted(self.ids, a) for a in (edges, faces, pad, palm))
        self.triplets = connected_triplets(pad, grip.scene.thumb_rig.weld)
        self.within_subset = self.active[self.ids]

    def pose(self, angles):
        matrices, tracks = self.chain.transforms(angles[:3])
        if angles[3]:
            steering = Rotation.from_rotvec(self.side_axis * np.deg2rad(angles[3]))
            matrices[:, :3, :3] = steering.as_matrix() @ matrices[:, :3, :3]
            matrices[:, :3, 3] = self.pivot + steering.apply(matrices[:, :3, 3] - self.pivot)
            steering_local = self.parent_rotation.inv() * steering * self.parent_rotation
            tracks[0] = (steering_local * Rotation.from_quat(tracks[0])).as_quat()
        return {**self.base['world'], **dict(zip(self.chain.nodes, matrices))}, dict(zip(self.chain.nodes, tracks))

    def active_surface(self, world):
        evaluated = surface(self.reference, world, self.runtime, self.selection)
        return self.base['posed'][self.active] + (evaluated - self.reference_base)

    def screen(self, angles):
        world, tracks = self.pose(angles)
        root = self.neutral_local.inv() * Rotation.from_quat(tracks[self.chain.nodes[0]])
        envelope = self.chain.bounds[0][1] - float(np.rad2deg(root.magnitude()))
        points = self.base['posed'][self.ids].copy()
        points[self.within_subset] = self.active_surface(world)
        equipment = self.grip.equipment
        local = (points - equipment[:3, 3]) @ equipment[:3, :3]
        scene = self.grip.scene
        index, _, _, _, _ = face_margins(local[self.pad], scene.polygon, scene.half, CONTACT_BANDS['index'])
        palm, _, _, _, _ = face_margins(local[self.palm], scene.polygon, scene.half, CONTACT_BANDS['palm'])
        clearance = [float((local[self.within_subset] @ n.T - o).max(axis=1).min()) for n, o in self.grip.parts]
        ratios = np.linalg.norm(local[self.edges[:, 1]] - local[self.edges[:, 0]], axis=1) / self.rest_lengths
        a, b, c = local[self.faces].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b-a, c-a), axis=1) / (2 * self.rest_areas)
        return dict(angles_degrees=angles.tolist(), index_margin_m=float(index[self.triplets].min(axis=1).max()),
                    palm_margin_m=float(palm.min()), plane_clearance_m=clearance,
                    min_edge=float(ratios.min()), max_edge=float(ratios.max()), min_area=float(area.min()),
                    mcp_bound_slack_degrees=envelope)


def safety_margins(row):
    lo, hi, area = POSE_LIMITS
    return np.array((row['min_edge']-lo, hi-row['max_edge'], row['min_area']-area,
                     *[(clear-SEARCH_CLEARANCE_M)*100 for clear in row['plane_clearance_m']],
                     row['palm_margin_m']*100, row['mcp_bound_slack_degrees']/10))


def sample_grid(initial, limits):
    axes = []
    for start, offsets, (lo, hi) in zip(initial, GRID_OFFSETS, (*limits, (-3., 3.))):
        axes.append(np.unique(np.clip(start + np.asarray(offsets, dtype=float), lo, hi)))
    return list(product(*axes)), [(axis.min(), axis.max()) for axis in axes]


def export_index(path, problem, degrees):
    world, rotations = problem.pose(degrees)
    base, active = problem.base, problem.active
    expected = base['posed'].copy()
    expected[active] = problem.active_surface(world)
    baked = static_morphed_body(base['g'], base['b'], problem.data)
    before_corrective = posed_vertices(subset_body(baked, active), world)
    linear = skin_linear(problem.runtime, world)
    least_singular = float(np.linalg.svd(linear, compute_uv=False).min())
    if least_singular < .05:
        raise ValueError('Ill-conditioned skin operator')

    document, binary = deepcopy(base['g']), bytearray(base['b'])
    mesh = skinned_mesh(document)
    primitive = mesh['primitives'][0]
    current_normal = problem.data['attributes']['NORMAL'][active].astype(float)
    for weight, target in zip(mesh['weights'], primitive['targets']):
        current_normal += weight * accessor(document, binary, target['NORMAL'])[active]
    desired_normal = smooth_normals(expected, problem.data['tri'], problem.grip.scene.thumb_rig.weld)[active]
    position = np.zeros_like(expected)
    normal = np.zeros_like(expected)
    position[active] = np.linalg.solve(linear, (expected[active] - before_corrective)[..., None])[..., 0]
    normal[active] = np.linalg.solve(linear, desired_normal[..., None])[..., 0] - current_normal
    primitive['targets'].append({'POSITION': sparse(document, binary, position), 'NORMAL': sparse(document, binary, normal)})
    mesh['weights'].append(1.)
    mesh['extras']['targetNames'].append(REFERENCE_TARGET)
    for node, quat in rotations.items():
        document['nodes'][node]['rotation'] = quat.tolist()
    if path.exists():
        raise FileExistsError(path)
    save(path, document, binary)

    decoded = case_data(path)
    expected_doc, unchanged_doc = deepcopy(base['g']), deepcopy(decoded['g'])
    for node, quat in rotations.items():
        expected_doc['nodes'][node]['rotation'] = quat.tolist()
    appended = skinned_mesh(unchanged_doc)
    if (set(appended['primitives'][0]['targets'].pop()) != {'POSITION', 'NORMAL'} or
            appended['weights'].pop() != 1. or appended['extras']['targetNames'].pop() != REFERENCE_TARGET):
        raise ValueError('Unexpected derivative corrective')
    for key in ('bufferViews', 'accessors'):
        unchanged_doc[key] = unchanged_doc[key][:len(expected_doc[key])]
    unchanged_doc['buffers'] = expected_doc['buffers']
    if unchanged_doc != expected_doc or not decoded['b'].startswith(base['b']):
        raise ValueError('Original document or binary changed')
    preservation(decoded['data'], base['data'])
    fixed = set(world) - rotations.keys()
    for node in fixed:
        np.testing.assert_array_equal(base['world'][node], decoded['world'][node])
    np.testing.assert_array_equal(decoded['posed'][~active], base['posed'][~active])
    skin_error = float(np.linalg.norm(expected - decoded['posed'], axis=1).max())
    transform_error = max(float(np.abs(decoded['world'][i] - matrix).max()) for i, matrix in world.items())
    if max(transform_error, skin_error) >= MATRIX_TOLERANCE:
        raise ValueError('Independent GLB readback exceeds existing parity tolerance')
    return decoded, dict(fixed_nodes=len(fixed), fixed_vertices=int((~active).sum()), original_binary_prefix_identical=True,
                         max_skin_error_m=skin_error, max_transform_error=transform_error,
                         max_pre_skin_delta_m=float(np.linalg.norm(position, axis=1).max()),
                         minimum_skin_operator_singular_value=least_singular)


def exact_metrics(path, decoded, problem, head_gap):
    grip, scene = problem.grip, problem.grip.scene
    metrics = measure_case(path, scene)
    data, points = decoded['data'], decoded['posed']
    tri = data['tri']
    local = (points - grip.equipment[:3, 3]) @ grip.equipment[:3, :3]
    movement = np.linalg.norm(points - problem.base['posed'], axis=1)
    retained = {}
    for name, ids in problem.held_faces.items():
        faces = tri[ids]
        margin, qualifies, _, _, _ = face_margins(local[faces], scene.polygon, scene.half, CONTACT_BANDS[name])
        retained[name] = dict(held_faces=len(ids), still_qualifying=int(qualifies.sum()),
                              maximum_vertex_motion_m=float(movement[faces].max()), minimum_margin_m=float(margin.min()))
    attrs = data['attributes']
    digit_masks = influence_masks(data['names'], attrs['JOINTS_0'].astype(int), attrs['WEIGHTS_0'])['L']
    tissue = {name: points[tri[digit_masks[key][tri].all(axis=1)]]
              for name, key in (('index', 'digit2'), ('thumb', 'digit1'), ('middle', 'digit3'))}
    adjacent = {name: dict(gap_m=surface_gap(tissue['index'], tissue[name]),
                           crossings=crossings(tissue['index'], tissue[name])) for name in ('thumb', 'middle')}
    metrics['checks'].update(
        held_patch_faces=all(info['held_faces'] == info['still_qualifying'] for info in retained.values()),
        adjacent_clearance=all(info['gap_m'] > 0 and info['crossings']['with_0_1mm_margin'] == 0 for info in adjacent.values()),
        little_head_clearance_retained=abs(metrics['heads']['negative']['arm_gap_m'] - head_gap) <= 1e-9,
        frozen_frame_and_original_skin=True, exported_surface_parity=True)
    metrics.update(held_patch_evidence=retained, adjacent_index_evidence=adjacent,
                   thumb_index_web_motion_m=float(movement[grip.regions['thumb_web']].max()),
                   index_influenced_palm_motion_m=float(movement[grip.regions['palm']].max()),
                   geometry_pass=all(metrics['checks'].values()))
    metrics.pop('technical_pass')
    return metrics


def ranked_key(row):
    # Prefer slack on both the contact side and the non-penetrating side.
    balanced = min(row['index_margin_m'], min(row['plane_clearance_m']) - SEARCH_CLEARANCE_M, row['palm_margin_m'])
    return balanced, row['index_margin_m']


def audit_contact_samples(problem, rows):
    """Apply the existing proper-crossing test to the same grid's contact poses."""
    faces = problem.data['tri']
    changed = faces[problem.active[faces].any(axis=1)]
    parts = problem.grip.scene.parts
    shaft = parts[1]['triangles']
    heads = np.concatenate((parts[0]['triangles'], parts[-1]['triangles']))
    eq = problem.grip.equipment
    rejection = Counter()
    shaft_slack = []
    potential = []
    for row in rows:
        if row['index_margin_m'] <= 0:
            continue
        world, _ = problem.pose(np.asarray(row['angles_degrees']))
        points = problem.base['posed'].copy()
        points[problem.active] = problem.active_surface(world)
        local = (points[changed] - eq[:3, 3]) @ eq[:3, :3]
        failures = []
        if safety_margins(row)[:3].min() < 0:
            failures.append('deformation')
        if row['palm_margin_m'] < 0:
            failures.append('archived palm face')
        if row['mcp_bound_slack_degrees'] < -1e-8:
            failures.append('MCP magnitude')
        if min(row['plane_clearance_m']) <= -.003:
            failures.append('vertex depth')
        if crossings(local, shaft)['with_0_1mm_margin']:
            failures.append('proper shaft crossing')
        if crossings(local, heads)['with_0_1mm_margin']:
            failures.append('proper head crossing')
        shaft_slack.append(row['plane_clearance_m'][1])
        if failures:
            rejection[tuple(failures)] += 1
        else:
            potential.append(row)
    return dict(sample_family_size=len(rows), pad_proxy_passes=len(shaft_slack),
                failure_combinations=[dict(reasons=list(k), samples=v) for k,v in sorted(rejection.items())],
                minimum_signed_shaft_margin_m=min(shaft_slack, default=None),
                maximum_signed_shaft_margin_m=max(shaft_slack, default=None)), potential


def choose(folder, problem, initial, head_gap):
    start = perf_counter()
    grid, bounds = sample_grid(initial, problem.chain.bounds)
    rows = [problem.screen(np.asarray(params)) for params in grid]
    safe = [row for row in rows if min(safety_margins(row)) >= -1e-8]
    eligible = sorted((row for row in safe if row['index_margin_m'] > 0.), key=ranked_key, reverse=True)
    collision_audit, actual_candidates = audit_contact_samples(problem, rows)
    inside_guard = [row['angles_degrees'] for row in eligible]
    outside_guard = [row for row in actual_candidates if row['angles_degrees'] not in inside_guard]
    candidate, rejected, rejected_reasons = None, None, []
    for row in eligible + sorted(outside_guard, key=ranked_key, reverse=True):
        path = folder/'index-trial.glb'
        decoded, audit = export_index(path, problem, np.asarray(row['angles_degrees']))
        metrics = exact_metrics(path, decoded, problem, head_gap)
        if metrics['geometry_pass']:
            candidate = (row, path, decoded, metrics, audit)
            break
        rejected_reasons.append(dict(sample=row, failed_checks=[k for k, v in metrics['checks'].items() if not v]))
        path.unlink()

    closest_safe = max(safe, key=lambda row: row['index_margin_m'], default=None)
    baseline = problem.screen(initial)
    refinement = None
    if candidate is None and closest_safe and closest_safe['index_margin_m'] > baseline['index_margin_m']:
        seed = np.array(closest_safe['angles_degrees'])
        local_bounds = [(max(lo, value-1.5), min(hi, value+1.5)) for (lo, hi), value in zip(bounds, seed)]
        cached = None

        def score(values):
            nonlocal cached
            if cached is None or not np.array_equal(cached[0], values):
                row = problem.screen(values)
                cached = (values.copy(), -100*ranked_key(row)[0], safety_margins(row))
            return cached[1:]

        values, refinement = solve_bounded(score, seed, local_bounds, maxiter=45)
        row = problem.screen(values)
        if row['mcp_bound_slack_degrees'] < -1e-8:
            raise ValueError('Refined MCP exceeds the existing angular interval')
        path = folder/'index-trial.glb'
        decoded, audit = export_index(path, problem, values)
        metrics = exact_metrics(path, decoded, problem, head_gap)
        item = (row, path, decoded, metrics, audit)
        if metrics['geometry_pass']:
            candidate = item
        else:
            rejected = item

    # Keep one near-miss with the original contacts still passing in the proxy.
    safe_misses = [r for r in safe if r['index_margin_m'] <= 0 and r['angles_degrees'] != initial.tolist()]
    if rejected is None and safe_misses:
        row = max(safe_misses, key=lambda item: item['index_margin_m'])
        path = folder/'index-near-miss.glb'
        decoded, audit = export_index(path, problem, np.asarray(row['angles_degrees']))
        metrics = exact_metrics(path, decoded, problem, head_gap)
        if metrics['geometry_pass'] and candidate is None:
            candidate = (row, path, decoded, metrics, audit)
        elif not metrics['geometry_pass']:
            rejected = (row, path, decoded, metrics, audit)
        else:
            path.unlink()
    result = dict(grid_samples=len(rows), contact_screen_pass=sum(row['index_margin_m'] > 0 for row in rows),
                  solid_palm_and_deformation_screen_pass=len(safe), combined_screen_pass=len(eligible),
                  baseline_screen=baseline, best_safe_screen=closest_safe, exact_rejections=rejected_reasons,
                  bounds_degrees=bounds, grid_offsets_degrees=GRID_OFFSETS, local_refinement=refinement,
                  search_seconds=perf_counter()-start)
    return candidate, rejected, result, {**collision_audit, 'outside_guard_candidates': outside_guard}


def perturb(folder, problem, selected, head_gap):
    start = np.asarray(selected['angles_degrees'])
    rows = []
    for i, sign in product(range(4), (-1, 1)):
        values = start.copy()
        values[i] += sign*SENSITIVITY_DEGREES
        row = problem.screen(values)
        if (i < 3 and not problem.chain.bounds[i][0] <= values[i] <= problem.chain.bounds[i][1] or
                row['mcp_bound_slack_degrees'] < -1e-8 or abs(values[3]) > 3.):
            rows.append(dict(axis=AXES[i], delta_degrees=sign*SENSITIVITY_DEGREES, status='OUTSIDE_DECLARED_JOINT_RANGE'))
            continue
        path = folder/'index-perturbation.glb'
        decoded, _ = export_index(path, problem, values)
        measured = exact_metrics(path, decoded, problem, head_gap)
        rows.append(dict(axis=AXES[i], delta_degrees=sign*SENSITIVITY_DEGREES, angles_degrees=values.tolist(),
                         status='PASS' if measured['geometry_pass'] else 'FAIL', checks=measured['checks'],
                         index_face_count=len(measured['contact']['index']['patch_faces']),
                         index_patch_maximum_m=measured['contact']['index']['patch_maximum_m'],
                         index_gap_m=measured['contact']['index']['witness']['gap_m'],
                         head_gap_m={k: v['arm_gap_m'] for k, v in measured['heads'].items()},
                         body_depth_m=measured['max_body_depth_m'], crossings=measured['equipment_crossings']['with_0_1mm_margin']))
        path.unlink()
    return rows


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    if any(digest(BASE/name) != expected for name, expected in PINS.items()):
        raise ValueError('The reviewed five-region fixture changed')
    parent = case_data(BASE/'little-finger.glb')
    grip = CoupledGrip(assemble(), parent)
    held = measure_case(BASE/'little-finger.glb', grip.scene)
    archive = next(row for row in json.loads((BASE/'validation.json').read_bytes())['cases'] if row['id']=='little-finger')
    for key in ('contact', 'heads', 'deformation', 'equipment_world'):
        if held[key] != archive[key]:
            raise ValueError('The five-region control did not reproduce ' + key)
    if not all(held['contact'][name]['passed'] for name in HELD) or held['contact']['index']['passed']:
        raise ValueError('Unexpected control contact result')
    frame = json.loads((BASE/'grip-frame.json').read_bytes())
    initial = np.r_[frame['solver']['deformation_aware_ik']['selected_degrees'][:3], 0.]
    head_gap = held['heads']['negative']['arm_gap_m']
    diagnostic = diagnose_pad(parent, grip)
    problem = IndexStudy(grip, held, diagnostic)
    for i in problem.chain.nodes:
        np.testing.assert_allclose(problem.pose(initial)[0][i], parent['world'][i], atol=1e-12, rtol=0)
    folder.mkdir()
    write_json(folder/'index-control-faces.json', diagnostic)
    write_face_table(folder/'index-control-faces.csv', diagnostic['faces'])
    print('Stage A recorded. Screening the bounded index-only family.', flush=True)
    candidate, rejected, search, grid_audit = choose(folder, problem, initial, head_gap)
    print('Stage B and any local refinement complete.', 'Found a static geometry pass.' if candidate else 'Index gate remains open.', flush=True)
    shutil.copyfile(BASE/'little-finger.glb', folder/'control.glb')
    if digest(folder/'control.glb') != PINS['little-finger.glb']:
        raise ValueError('Copied control failed its fingerprint')
    shutil.copyfile(BASE/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copytree(BASE/'licenses', folder/'licenses')
    control_metrics = exact_metrics(folder/'control.glb', parent, problem, head_gap)
    cases = [('control', 'Five-region checkpoint', parent, control_metrics, diagnostic, None)]
    for name, title, item in (('index-candidate', 'Isolated index fit', candidate), ('index-rejected', 'Index diagnostic near-miss', rejected)):
        if item is None:
            continue
        _, path, decoded, metrics, audit = item
        target = folder/(name+'.glb')
        if target.exists():
            raise FileExistsError(target)
        path.rename(target)
        face_report = diagnose_pad(decoded, grip)
        write_json(folder/(name+'-faces.json'), face_report)
        write_face_table(folder/(name+'-faces.csv'), face_report['faces'])
        cases.append((name, title, decoded, metrics, face_report, audit))

    prior = json.loads((BASE/'manifest.json').read_bytes())
    template = next(row for row in prior['cases'] if row['id']=='little-finger')
    entries, checks = [], []
    for name, title, decoded, metrics, _, audit in cases:
        glb = folder/(name+'.glb')
        sha = digest(glb)
        np.asarray(decoded['posed'], dtype='<f4').tofile(folder/(name+'-surface.f32'))
        notes = {'control': 'Archived fixture with five passing patches and an unresolved index pad.',
                 'index-candidate': 'Experimental static comparison. Consumer, visual and human review are tracked separately.',
                 'index-rejected': 'Diagnostic comparison. Consult the measured gate failure.'}
        entries.append({**template, 'id':name, 'name':title, 'glb':glb.name, 'sha256':sha, 'notes':notes[name],
                        'contactDiagnostics':metrics.pop('contactDiagnostics'),
                        'expectedPositions':{joint: decoded['world'][decoded['clip'].by_name[joint]][:3, 3].tolist()
                                             for joint in template['expectedPositions']}})
        checks.append(dict(id=name, glb_sha256=sha, export_audit=audit, **metrics))
    manifest = folder/'manifest.json'
    write_json(manifest, {**prior, 'cases':entries})
    write_json(folder/'geometry-validation.json', dict(status='STATIC_GEOMETRY_PASS' if candidate else 'PARTIAL',
               manifest_sha256=digest(manifest), cases=checks, scope='Exported static surfaces; consumer evidence is separate.'))
    write_json(folder/'grip-frame.json', {**frame, 'fit_scope':'Isolated three-joint index test of the fixed five-region case.'})
    sensitivity = perturb(folder, problem, candidate[0], head_gap) if candidate else []
    experiment = folder/'index-experiment.json'
    write_json(experiment, dict(checkpoint='bea9cf1', input_sha256=PINS, initial_degrees=initial.tolist(),
               axes_order=AXES, index_steering_axis_world=problem.side_axis.tolist(), steering_target_moment=problem.target_moment,
               neutral_mcp_flexion_axis_world=problem.neutral_flexion.tolist(), rotation_driver_local=problem.chain.driver.tolist(),
               held_joint_flexion_axes_world=[(parent['world'][node][:3, :3] @ problem.chain.driver[i, :, i]).tolist()
                                              for i, node in enumerate(problem.chain.nodes)],
               index_joints=[parent['g']['nodes'][node]['name'] for node in problem.chain.nodes],
               held_joint_centers_world_m=[parent['world'][node][:3, 3].tolist() for node in problem.chain.nodes],
               shaft_transform_world=grip.equipment.tolist(), search=search, selected=candidate[0] if candidate else None,
               rejected=rejected[0] if rejected else None, sensitivity=sensitivity,
               sensitivity_status='EVALUATED' if candidate else 'NOT APPLICABLE TO A FAILED STATIC GATE',
               movement='NOT EVALUATED', human_approval='PENDING', handhold='BLOCKED', bilateral='BLOCKED'))
    write_json(folder/'grid-actual-collision.json', dict(source_sha256=digest(experiment), **grid_audit))
    print('Static geometry PASS_PENDING_CORRESPONDENCE' if candidate else 'Static geometry PARTIAL', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
