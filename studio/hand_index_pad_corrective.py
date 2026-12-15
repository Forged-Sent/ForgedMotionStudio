"""One localized MPFB index pad test on the frozen two-face grip."""

import argparse
from copy import deepcopy
import json
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path
from hand_capabilities_validate import Clip, masks, posed_vertices, preservation
from hand_contact_alignment import case_data, static_morphed_body
from hand_coupled_grip_ik import MATRIX_TOLERANCE, skinned_mesh, subset_body
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_index_feasibility import write_json
from hand_index_pad_diagnostics import diagnose_pad, enters_solid, face_margins, write_face_table
from hand_knuckle_creases import bump, smooth01
from hand_lab_validate import self_crossings
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_transverse_grip import CONTACT_BANDS, assemble, connected_patch, measure_case
from head_support_validate import crossings, influence_masks, penetration_depth, surface_gap
from heatsy_gltf import save


CONTROL = output_path('final-index-reviewed')
PINS = {
    'control.glb': '6f17e40774e8bc3616b193ca4ad50e30fd847f79dc7c88b3f6cc653092a4dd3c',
    'index-rejected.glb': '3e999a38d6a733aee132ef3ad6828f27071433b10da088c9c9bd9dc44b20df63',
    'manifest.json': 'a142bb2d9b6b7a295e54fd4f870ad6936b86c735e67505fa38df54ee9c9f2488',
    'validation.json': 'b0f171f3c4d3865406f8be4b097c48894c19cae518ef8cc6c775891cb6c2d386',
    'grip-frame.json': 'addf513707be773033b3f99f908d911682fea57420b00bf5d2a9e1bf7200a407',
    'index-experiment.json': '12fbf12252936fa49e4fc5c5d88ecc261f57e206a347a80105c5a04823b47622',
    'index-rejected-faces.json': 'd475b0275ba24b75f05fe89e82156c9232798585ff516f981ead46c09978d894',
}
TARGET_NAME = 'LocalizedIndexPad'
ANCHOR_CLEARANCE_M = .0002
TARGET_GAP_M = .0018  # Leave 0.2 mm inside the unchanged 2 mm band.
DISTAL_OWNERSHIP = .95
ANGLE_PROBE_DEG = .25
SHAFT_PROBE_M = .0001


def unique_edges(triangles):
    edges = np.unique(np.sort(triangles[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0)
    return edges[edges[:, 0] != edges[:, 1]]


def pad_strength(distance, radius, gap, center_gap):
    """Compact geodesic taper with a smooth, fixed near-contact anchor."""
    return bump(distance / radius) * smooth01((gap - ANCHOR_CLEARANCE_M) / (center_gap - ANCHOR_CLEARANCE_M))


def tissues(data):
    attrs = data['attributes']
    digits = influence_masks(data['names'], attrs['JOINTS_0'].astype(int), attrs['WEIGHTS_0'])['L']
    return {name: data['tri'][digits[key][data['tri']].all(axis=1)]
            for name, key in (('index', 'digit2'), ('thumb', 'digit1'), ('middle', 'digit3'))}


def adjacent_metrics(points, triangles):
    target = points[triangles['index']]
    return {name: dict(gap_m=surface_gap(target, points[triangles[name]]),
                       proper_crossings=crossings(target, points[triangles[name]])['with_0_1mm_margin'])
            for name in ('thumb', 'middle')}


def local_shape(rest, held, after, triangles, active):
    touched = triangles[active[triangles].any(axis=1)]
    edges = unique_edges(touched)
    initial = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    eligible = initial >= .0005
    before_lengths = np.linalg.norm(held[edges[:, 0]] - held[edges[:, 1]], axis=1)
    after_lengths = np.linalg.norm(after[edges[:, 0]] - after[edges[:, 1]], axis=1)
    boundary = active[edges].sum(axis=1) == 1
    ref = rest[touched]
    before = held[touched]
    current = after[touched]
    area_ref = np.linalg.norm(np.cross(ref[:, 1]-ref[:, 0], ref[:, 2]-ref[:, 0]), axis=1) / 2
    a = np.cross(before[:, 1]-before[:, 0], before[:, 2]-before[:, 0])
    b = np.cross(current[:, 1]-current[:, 0], current[:, 2]-current[:, 0])
    valid = area_ref > 1e-12
    area_after = np.linalg.norm(b, axis=1) / 2
    area_before = np.linalg.norm(a, axis=1) / 2
    dot = np.einsum('ij,ij->i', a[valid], b[valid])
    scale = 4*area_before[valid]*area_after[valid]
    facing = np.divide(dot, scale, out=np.zeros_like(dot), where=scale>0.)
    ratio = after_lengths[eligible] / initial[eligible]
    boundary_ratio = after_lengths[eligible & boundary] / initial[eligible & boundary]
    delta = after - held
    boundary_gradient = np.linalg.norm(delta[edges[eligible & boundary, 0]] -
                                       delta[edges[eligible & boundary, 1]], axis=1) / before_lengths[eligible & boundary]
    return dict(touched_triangles=len(touched), eligible_edges=int(eligible.sum()),
                min_edge_ratio=float(ratio.min()), max_edge_ratio=float(ratio.max()),
                max_edge_change_relative_to_held=float(np.abs(after_lengths[eligible] / before_lengths[eligible]-1).max()),
                min_triangle_area_ratio=float((area_after[valid]/area_ref[valid]).min()),
                max_triangle_area_ratio=float((area_after[valid]/area_ref[valid]).max()),
                area_change_relative_to_held=[float((area_after[valid]/area_before[valid]).min()),
                                              float((area_after[valid]/area_before[valid]).max())],
                max_face_turn_degrees=float(np.rad2deg(np.arccos(np.clip(facing.min(), -1, 1)))),
                faces_reversed=int(np.count_nonzero(facing <= 0.)),
                boundary_edges=int(boundary.sum()), boundary_edge_ratio=[float(boundary_ratio.min()), float(boundary_ratio.max())],
                max_boundary_displacement_gradient=float(boundary_gradient.max()))


class PadStudy:
    def __init__(self, base, scene, archived):
        self.base, self.scene, self.archived = base, scene, archived
        self.data, self.weld = base['data'], scene.thumb_rig.weld
        self.tri = self.data['tri']
        self.equipment = base['world'][base['clip'].by_name['Dumbbell']]
        np.testing.assert_allclose(self.equipment, scene.matrix, rtol=0, atol=1e-9)
        self.regions = masks(self.data, 'L')
        self.tissues = tissues(self.data)
        self.held_faces = {name:np.asarray(row['patch_faces'], dtype=int) for name, row in archived['contact'].items()}
        self.head_gaps = {key:row['arm_gap_m'] for key, row in archived['heads'].items()}
        self.prepared = {name:prepare_deformation(self.data['attributes']['POSITION'], self.tri, self.regions[name])
                         for name in ('hand', 'wrist_boundary', 'thumb_web', 'forearm')}
        self.arm = self.regions['hand'] | self.regions['forearm'] | self.regions['wrist_boundary']

    def local(self, points, equipment=None):
        eq = self.equipment if equipment is None else equipment
        return (points - eq[:3, 3]) @ eq[:3, :3]

    def field(self, diagnostic):
        target = diagnostic['best_oriented_triplet']
        if target['worst_sample_index'] >= 3:
            raise ValueError('Expected the reviewed limiting corner')
        source = int(self.tri[target['worst_sample_face'], target['worst_sample_index']])
        if source != 65931 or self.held_faces['index'].tolist() != [65598, 65599]:
            raise ValueError('Contact topology differs from the reviewed near-miss')
        start = self.base['posed'][source]
        closest = np.asarray(target['shaft_point_world_m'])
        toward = closest - start
        separation = float(np.linalg.norm(toward))
        direction = toward/separation
        points = self.base['posed']
        _, first = np.unique(self.weld, return_index=True)
        edges = unique_edges(self.weld[self.tri])
        u, v = edges.T
        length = np.linalg.norm(points[first[u]] - points[first[v]], axis=1)
        graph = coo_matrix((length, (u, v)), shape=(len(first), len(first))).tocsr()
        distance = dijkstra(graph, directed=False, indices=int(self.weld[source]))
        normals = smooth_normals(points, self.tri, self.weld)
        facing = normals @ direction
        attrs = self.data['attributes']
        distal_slot = self.data['names'].index('finger2-3.L')
        distal = (attrs['WEIGHTS_0']*(attrs['JOINTS_0'] == distal_slot)).sum(axis=1)
        allowed = (distal >= DISTAL_OWNERSHIP) & (facing > 0.)
        # The first non-pad-facing point or non-distal influence stops the taper.
        allowed_group = np.ones(len(first), dtype=bool)
        np.logical_and.at(allowed_group, self.weld, allowed)
        radius = float(distance[~allowed_group].min())
        if not np.isfinite(radius) or radius <= 0:
            raise ValueError('No local distal pad boundary')
        solid = self.scene.parts[1]
        local = self.local(points)
        gap = (local @ solid['normals'].T - solid['offsets']).max(axis=1)
        amount = separation - TARGET_GAP_M
        if amount <= 0 or 1.875*amount >= gap[source] - ANCHOR_CLEARANCE_M:
            raise ValueError('The field cannot maintain its signed shaft-clearance bound')
        strength = pad_strength(distance[self.weld], radius, gap, gap[source])
        strength[~allowed] = 0.
        shared = np.ones(len(first))
        np.minimum.at(shared, self.weld, strength)
        delta = (shared[self.weld]*amount)[:, None]*direction
        active = np.linalg.norm(delta, axis=1) > 0
        protected = np.unique(np.concatenate([self.tri[ids].ravel() for name, ids in self.held_faces.items() if name!='index']))
        if active[protected].any() or np.any(active & (self.regions['palm'] | self.regions['thumb'] |
                                                       self.regions['forearm'] | self.regions['wrist_boundary'])):
            raise ValueError('Corrective support reaches established equipment or limb tissue')
        incident = np.flatnonzero((self.weld[self.tri] == self.weld[source]).any(axis=1))
        touched = np.flatnonzero(active[self.tri].any(axis=1))
        vertices = np.flatnonzero(active)
        old_pad = np.unique(self.tri[self.held_faces['index']])
        into_shaft = self.equipment[:3, :3].T @ direction
        evidence = dict(limiting_vertex=source, welded_vertex=int(self.weld[source]),
                        paired_support_vertex=int(old_pad[np.argmin(gap[old_pad])]),
                        original_pad_faces=self.held_faces['index'].tolist(), selected_triplet=target['face_ids'],
                        corner_incident_faces=incident.tolist(), corner_incident_vertices=self.tri[incident].tolist(),
                        affected_faces=touched.tolist(), affected_vertices=vertices.tolist(),
                        world_direction=direction.tolist(), direction_in_shaft_frame=into_shaft.tolist(),
                        source_corner_world_m=start.tolist(), closest_shaft_point_world_m=closest.tolist(),
                        tissue_normal_world=normals[source].tolist(), shaft_normal_world=(-direction).tolist(),
                        direction_dot_tissue_normal=float(facing[source]), geodesic_radius_m=radius,
                        maximum_displacement_m=float(np.linalg.norm(delta, axis=1).max()),
                        original_gap_m=separation, designed_corner_gap_m=TARGET_GAP_M, anchor_clearance_m=ANCHOR_CLEARANCE_M,
                        gap_taper_clearance_bound=1.875*amount/(gap[source]-ANCHOR_CLEARANCE_M),
                        within_pad_weld_groups=int(np.unique(self.weld[active]).size),
                        vertex_rows=[dict(id=int(i), weld_id=int(self.weld[i]), geodesic_m=float(distance[self.weld[i]]),
                                          source_world_m=points[i].tolist(), world_delta_m=delta[i].tolist(),
                                          distal_weight=float(distal[i]), signed_shaft_gap_m=float(gap[i])) for i in vertices])
        return delta, active, evidence

    def evaluate(self, points, equipment, active):
        """Preflight the full posed mesh before creating any corrective GLB."""
        scene, tri = self.scene, self.tri
        local = self.local(points, equipment)
        contacts, retained = {}, {}
        for name, allowed in scene.face_ids.items():
            band = CONTACT_BANDS[name]
            contacts[name] = connected_patch(tri, allowed, self.weld, points, local, scene.polygon, scene.half, band)
            ids = self.held_faces[name]
            _, qualifies, _, _, _ = face_margins(local[tri[ids]], scene.polygon, scene.half, band)
            retained[name] = dict(original_faces=ids.tolist(), retained_faces=ids[qualifies].tolist())
        index_faces = tri[np.array(contacts['index']['patch_faces'], dtype=int)]
        if len(index_faces):
            _, _, gap, opposition, _ = face_margins(local[index_faces], scene.polygon, scene.half, CONTACT_BANDS['index'])
            patch = dict(sample_min_m=float(gap.min()), sample_median_m=float(np.median(gap)), sample_max_m=float(gap.max()),
                         worst_corner_m=float(gap[:, :3].max()), median_normal_dot=float(np.median(opposition)),
                         least_opposed_dot=float(opposition.max()))
        else:
            patch = None
        deformation = {name:measure_deformation(points, prepared) for name, prepared in self.prepared.items()}
        chosen = self.regions['hand']
        equipment_triangles = np.concatenate([part['triangles'] for part in scene.parts])
        body_cross = crossings(local[tri], equipment_triangles)['with_0_1mm_margin']
        hand_cross = self_crossings(points, tri[chosen[tri].all(axis=1)], self.weld)['margin']
        arm_faces = tri[self.arm[tri].any(axis=1)]
        head_gaps = {label:surface_gap(local[arm_faces], part['triangles'])
                     for label, part in (('negative', scene.parts[0]), ('positive', scene.parts[-1]))}
        depth = float(penetration_depth(local, scene.parts).max())
        index_gap = surface_gap(local[self.tissues['index']], equipment_triangles)
        adjacent = adjacent_metrics(points, self.tissues)
        changed = self.tri[active[self.tri].any(axis=1)]
        shaft = scene.parts[1]
        entering = sum(enters_solid(face, shaft['normals'], shaft['offsets']) for face in local[changed])
        checks = dict(patch_contacts=all(p['passed'] for p in contacts.values()), depth=depth < .003,
                      equipment_crossings=body_cross==0, hand_self_crossings=hand_cross==0,
                      head_clearance=all(gap > 0. for gap in head_gaps.values()),
                      hand_deformation=all(deformation[k]['passed'] for k in ('hand','wrist_boundary','thumb_web')),
                      held_patch_faces=all(r['retained_faces']==r['original_faces'] for r in retained.values()),
                      adjacent_clearance=all(v['gap_m'] > 0. and v['proper_crossings']==0 for v in adjacent.values()),
                      local_surface_clearance=entering==0)
        return dict(checks=checks, contacts=contacts, patch_sampling=patch, retained=retained, head_gaps_m=head_gaps,
                    adjacent=adjacent, deformation=deformation, equipment_crossings=body_cross, hand_crossings=hand_cross,
                    penetration_m=depth, index_equipment_clearance_m=index_gap, moved_faces_entering_shaft=entering)

    def shape(self, points, active):
        return local_shape(self.data['attributes']['POSITION'], self.base['posed'], points, self.tri, active)


def intact_shape(shape):
    return (.5 <= shape['min_edge_ratio'] and shape['max_edge_ratio'] <= 2. and
            shape['min_triangle_area_ratio'] >= .1 and shape['faces_reversed']==0)


def append_corrective(path, study, delta, active):
    base, tri, weld = study.base, study.tri, study.weld
    before = base['posed']
    expected = before + delta
    # Retain the original rendered normals and add only the geometric change.
    normal_delta = smooth_normals(expected, tri, weld) - smooth_normals(before, tri, weld)
    normal_active = np.linalg.norm(normal_delta, axis=1) > 1e-12
    doc, binary = deepcopy(base['g']), bytearray(base['b'])
    mesh = skinned_mesh(doc)
    target = {}
    max_pre_skin_delta = 0.
    for kind, change, mask in (('POSITION', delta, active), ('NORMAL', normal_delta, normal_active)):
        skin = skin_linear(subset_body(study.data, mask), base['world'])
        if np.linalg.svd(skin, compute_uv=False).min() < .05:
            raise ValueError('Ill-conditioned corrective')
        packed = np.zeros_like(before)
        packed[mask] = np.linalg.solve(skin, change[mask, :, None])[..., 0]
        if kind=='POSITION':
            max_pre_skin_delta = float(np.linalg.norm(packed, axis=1).max())
        target[kind] = sparse(doc, binary, packed)
    mesh['primitives'][0]['targets'].append(target)
    mesh['weights'].append(1.)
    mesh['extras']['targetNames'].append(TARGET_NAME)
    if path.exists():
        raise FileExistsError(path)
    save(path, doc, binary)

    decoded = case_data(path)
    stripped = deepcopy(decoded['g'])
    stripped_mesh = skinned_mesh(stripped)
    last = stripped_mesh['primitives'][0]['targets'].pop()
    if set(last) != {'POSITION', 'NORMAL'} or stripped_mesh['weights'].pop() != 1. or stripped_mesh['extras']['targetNames'].pop() != TARGET_NAME:
        raise ValueError('Export did not append exactly the localized corrective')
    for field in ('accessors', 'bufferViews'):
        stripped[field] = stripped[field][:len(base['g'][field])]
    stripped['buffers'] = base['g']['buffers']
    if stripped != base['g'] or not decoded['b'].startswith(base['b']):
        raise ValueError('Export altered the original document or binary payload')
    preservation(decoded['data'], base['data'])
    for node, world in base['world'].items():
        np.testing.assert_array_equal(decoded['world'][node], world)
    np.testing.assert_array_equal(decoded['posed'][~active], before[~active])
    error = float(np.linalg.norm(decoded['posed'] - expected, axis=1).max())
    if error >= MATRIX_TOLERANCE:
        raise ValueError('Corrective readback failed the existing position tolerance')
    return decoded, dict(max_readback_error_m=error, pre_skin_position_max_m=max_pre_skin_delta,
                         equal_transforms=len(base['world']), position_vertices=int(active.sum()),
                         normal_vertices=int(normal_active.sum()), original_binary_prefix_identical=True,
                         equal_position_vertices=int((~active).sum()), original_targets=len(mesh['weights'])-1)


def stamp_geometry(path, case, study, active):
    measured = measure_case(path, study.scene)
    local = study.evaluate(case['posed'], study.equipment, active)
    for name, passed in measured['checks'].items():
        if passed != local['checks'][name]:
            raise ValueError('In-memory and exported geometry disagree on ' + name)
    measured.pop('technical_pass')
    measured['checks'].update(local['checks'])
    measured['checks'].update(frozen_frame_and_original_skin=True, exported_surface_parity=True,
        little_head_clearance_retained=abs(measured['heads']['negative']['arm_gap_m']-study.head_gaps['negative']) <= 1e-9,
        positive_head_clearance_retained=abs(measured['heads']['positive']['arm_gap_m']-study.head_gaps['positive']) <= 1e-9)
    measured.update(geometry_pass=all(measured['checks'].values()),
                    held_patch_evidence=local['retained'], patch_sampling=local['patch_sampling'],
                    adjacent_index_evidence=local['adjacent'], index_equipment_clearance_m=local['index_equipment_clearance_m'])
    return measured


def perturbations(case, study, active, evidence):
    """Keep the corrective coefficients fixed and inspect seven nearby holds."""
    data = static_morphed_body(case['g'], case['b'], case['data'])
    settings = json.loads((CONTROL/'index-experiment.json').read_bytes())
    drivers = np.asarray(settings['rotation_driver_local'])
    names = case['clip'].by_name
    equipment_node = names['Dumbbell']
    radial = np.asarray(evidence['world_direction'])
    shaft_axis = study.equipment[:3, 0]
    rows = []
    for probe, sign in (('pip', -1), ('pip', 1), ('dip', -1), ('radial', -1), ('radial', 1), ('axial', -1), ('axial', 1)):
        doc = deepcopy(case['g'])
        if probe in ('pip','dip'):
            slot = 1 if probe=='pip' else 2
            node = doc['nodes'][names[f'finger2-{slot+1}.L']]
            rotation = Rotation.from_quat(node['rotation'])
            turn = sign*ANGLE_PROBE_DEG
            node['rotation'] = (rotation * Rotation.from_rotvec(drivers[slot, :, slot]*np.deg2rad(turn))).as_quat().tolist()
            step = dict(delta_degrees=turn)
        else:
            # The archived equipment node is the scene root for the dumbbell.
            if equipment_node in case['clip'].parent:
                raise ValueError('Expected world-frame dumbbell translation')
            node = doc['nodes'][equipment_node]
            displacement = sign*SHAFT_PROBE_M*(radial if probe=='radial' else shaft_axis)
            node['translation'] = (np.asarray(node['translation'])+displacement).tolist()
            step = dict(delta_world_m=displacement.tolist())
        world = {i:np.asarray(matrix) for i,matrix in Clip(doc, case['b']).world(0).items()}
        points = posed_vertices(data, world)
        metrics = study.evaluate(points, world[equipment_node], active)
        rows.append(dict(probe=probe, sign=sign, **step, passes=all(metrics['checks'].values()), checks=metrics['checks'],
                         index_faces=len(metrics['contacts']['index']['patch_faces']), patch=metrics['patch_sampling'],
                         index_equipment_clearance_m=metrics['index_equipment_clearance_m'], head_gaps_m=metrics['head_gaps_m'],
                         equipment_crossings=metrics['equipment_crossings'], penetration_m=metrics['penetration_m'],
                         hand_edge_bounds=[metrics['deformation']['hand'][key] for key in ('minimum','maximum')],
                         retained_face_counts={name:len(r['retained_faces']) for name,r in metrics['retained'].items()}))
    return dict(status='PASS' if all(row['passes'] for row in rows) else 'PARTIAL', poses=rows,
                scope='Single-axis static sensitivity, holding the exported corrective coefficients fixed. DIP extension only at the existing upper bound.')


def build(run):
    output = output_path(run)
    if output.exists():
        raise FileExistsError(output)
    if any(digest(CONTROL/name) != sha for name,sha in PINS.items()):
        raise ValueError('Archived fixture changed')
    baseline_path = CONTROL/'index-rejected.glb'
    baseline = case_data(baseline_path)
    scene = assemble()
    archived = next(row for row in json.loads((CONTROL/'validation.json').read_bytes())['cases'] if row['id']=='index-rejected')
    study = PadStudy(baseline, scene, archived)
    readback = measure_case(baseline_path, scene)
    for key in ('contact','heads','deformation','equipment_world'):
        if readback[key] != archived[key]:
            raise ValueError('Archived geometry did not reproduce ' + key)
    grip = SimpleNamespace(scene=scene, equipment=study.equipment)
    baseline_diagnostic = diagnose_pad(baseline, grip)
    delta, active, field = study.field(baseline_diagnostic)
    proposed = baseline['posed'] + delta
    preflight = study.evaluate(proposed, study.equipment, active)
    shape = study.shape(proposed, active)
    feasible = (all(preflight['checks'].values()) and intact_shape(shape) and
                all(abs(preflight['head_gaps_m'][key]-gap)<=1e-9 for key,gap in study.head_gaps.items()))
    output.mkdir()
    write_json(output/'feasibility.json', dict(status='PASS' if feasible else 'PARTIAL', checkpoint='e80168c',
               source_sha256=PINS, plan=field, predicted=preflight, local_shape=shape))
    write_json(output/'index-control-faces.json', baseline_diagnostic)
    write_face_table(output/'index-control-faces.csv', baseline_diagnostic['faces'])
    print('Pre-export feasibility', 'PASS' if feasible else 'PARTIAL', flush=True)

    shutil.copyfile(baseline_path, output/'control.glb')
    if digest(output/'control.glb') != PINS['index-rejected.glb']:
        raise ValueError('Control copy changed')
    shutil.copyfile(CONTROL/'ATTRIBUTION.md', output/'ATTRIBUTION.md')
    shutil.copytree(CONTROL/'licenses', output/'licenses')
    baseline_metrics = stamp_geometry(baseline_path, baseline, study, active)
    cases = [('control','Preserved two-face index pose',baseline,baseline_metrics,None)]
    robustness = dict(status='NOT APPLICABLE', poses=[])
    if feasible:
        candidate_path = output/'index-candidate.glb'
        candidate, audit = append_corrective(candidate_path, study, delta, active)
        measured = stamp_geometry(candidate_path, candidate, study, active)
        measured['local_shape'] = study.shape(candidate['posed'], active)
        measured['checks']['local_surface_continuity'] = intact_shape(measured['local_shape'])
        measured['geometry_pass'] = all(measured['checks'].values())
        if measured['geometry_pass']:
            robustness = perturbations(candidate, study, active, field)
        diagnostic = diagnose_pad(candidate, grip)
        write_json(output/'index-candidate-faces.json', diagnostic)
        write_face_table(output/'index-candidate-faces.csv', diagnostic['faces'])
        cases.append(('index-candidate','Localized index pad corrective',candidate,measured,audit))
    write_json(output/'robustness.json', robustness)

    prior = json.loads((CONTROL/'manifest.json').read_bytes())
    template = next(row for row in prior['cases'] if row['id']=='index-rejected')
    entries, checks = [], []
    for name, title, case, measured, audit in cases:
        path = output/(name+'.glb')
        sha = digest(path)
        np.asarray(case['posed'], dtype='<f4').tofile(output/(name+'-surface.f32'))
        entries.append({**template, 'id':name, 'name':title, 'glb':path.name, 'sha256':sha,
                        'notes':'Experimental static comparison. Human approval is pending.',
                        'contactDiagnostics':measured.pop('contactDiagnostics')})
        checks.append(dict(id=name, glb_sha256=sha, export_audit=audit, **measured))
    manifest = output/'manifest.json'
    write_json(manifest, {**prior, 'cases':entries})
    geometry_status = 'STATIC_GEOMETRY_PASS' if any(r['geometry_pass'] for r in checks) else 'PARTIAL'
    write_json(output/'geometry-validation.json', dict(status=geometry_status,
               manifest_sha256=digest(manifest), cases=checks, scope='Exported static surfaces. Consumer, visual and human review remain separate.'))
    frame = json.loads((CONTROL/'grip-frame.json').read_bytes())
    write_json(output/'grip-frame.json', {**frame, 'source_fit_outcome':frame['outcome'], 'outcome':geometry_status,
               'fit_scope':'One localized pad field with all central-case transforms frozen.'})
    print('Exported geometry', checks[-1]['geometry_pass'], 'robustness', robustness['status'], flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
