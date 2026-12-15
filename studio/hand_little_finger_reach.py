"""Test one MPFB little finger on the fixed coupled-grip dumbbell fixture."""

import argparse
from copy import deepcopy
from itertools import chain, product
import json
import shutil
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import posed_vertices, preservation
from hand_contact_alignment import case_data, static_morphed_body
from hand_coupled_grip_ik import (MATRIX_TOLERANCE, CoupledGrip, connected_triplets, patch_fit,
                                  skinned_mesh, subset_body)
from hand_index_feasibility import write_json
from hand_reference_contours import surface
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_transverse_grip import CONTACT_BANDS, assemble, measure_case
from heatsy_gltf import accessor, save


CONTROL = output_path('coupled-grip-ik-proof')
PINS = {
    'coupled-dqs.glb': '2111aeb148c46498f1c69085cdbbc9014622ea6ac0955e18cb9dd7f74f894dd7',
    'manifest.json': '059ecd61a492c5b06ffbddff3729fa8a7eca522bf569ecfd8f34a666db48fc03',
    'grip-frame.json': '13cc883e32e04edc20d11e6423bd3e0ca9edde50ef1c163f211b9c208c820f8e',
    'validation.json': '1de6c56a39c90f36318b7c22c6ceeef75211a35cc2983db6470075c1a8d910af',
}
HELD_CONTACTS = ('palm', 'thumb', 'middle', 'ring')
REQUIRED_CHECKS = ('depth', 'equipment_crossings', 'hand_self_crossings', 'head_clearance',
                   'hand_deformation', 'frozen_frame_and_contacts', 'exported_surface_parity')
SEARCH_CLEARANCE_M = .0002  # Same conservative vertex proxy as the prior solve.


def influenced_vertices(runtime, reference, selection, slots):
    def influenced(attrs):
        return (np.isin(attrs['JOINTS_0'], slots) & (attrs['WEIGHTS_0'] > 0)).any(axis=1)
    # The baseline corrective and the new reference use different skin paths.
    return influenced(runtime) | (selection & influenced(reference))


def isolated_pass(metrics):
    checks = metrics['checks']
    return (all(checks.get(name, False) for name in REQUIRED_CHECKS) and
            all(value for name, value in checks.items() if name != 'patch_contacts') and
            all(metrics['contact'][name]['passed'] for name in (*HELD_CONTACTS, 'little')))


class LittleFinger:
    def __init__(self, grip, held):
        self.grip = grip
        self.control, self.data = grip.frozen, grip.data
        self.chain = grip.chains[-1]
        slots = [self.data['joints'].index(node) for node in self.chain.nodes]
        self.active = influenced_vertices(self.data['attributes'], grip.reference['attributes'], grip.selection, slots)
        tri = self.data['tri']
        self.held_faces = {name: held['contact'][name]['patch_faces'] for name in HELD_CONTACTS}
        if any(not faces or self.active[tri[faces]].any() for faces in self.held_faces.values()):
            raise ValueError('Little-finger influences reach a protected contact patch')
        for name in ('wrist_boundary', 'forearm', 'thumb'):
            if (self.active & grip.regions[name]).any():
                raise ValueError('Little-finger influences reach the frozen ' + name)
        self.runtime = subset_body(self.data, self.active)
        self.reference = subset_body(grip.reference, self.active)
        self.selection = grip.selection[self.active]
        pad = tri[grip.scene.face_ids['little']]
        if not self.active[pad].all():
            raise ValueError('Unexpected fixed vertices in the little-finger pad')
        self.pad = np.searchsorted(np.flatnonzero(self.active), pad)
        self.groups = connected_triplets(pad, grip.scene.thumb_rig.weld)
        neutral, _ = self.chain.transforms(np.zeros(3))
        self.pivot = neutral[0, :3, 3]
        proximal = neutral[1, :3, 3] - self.pivot
        self.axis_world = unit(np.cross(proximal, grip.equipment[:3, 0]))
        self.parent_rotation = Rotation.from_matrix(self.chain.parent[:3, :3])
        self.neutral_mcp = Rotation.from_quat(self.chain.locals[0][1])

    def pose(self, angles):
        matrices, quaternions = self.chain.transforms(angles[:3])
        steering = Rotation.from_rotvec(self.axis_world * np.deg2rad(angles[3]))
        if angles[3]:
            matrices[:, :3, :3] = steering.as_matrix() @ matrices[:, :3, :3]
            matrices[:, :3, 3] = self.pivot + steering.apply(matrices[:, :3, 3] - self.pivot)
            quaternions[0] = (self.parent_rotation.inv() * steering * self.parent_rotation *
                              Rotation.from_quat(quaternions[0])).as_quat()
        world = {**self.control['world'], **dict(zip(self.chain.nodes, matrices))}
        return world, dict(zip(self.chain.nodes, quaternions))

    def screen(self, angles):
        world, rotations = self.pose(angles)
        root_turn = (self.neutral_mcp.inv() * Rotation.from_quat(rotations[self.chain.nodes[0]])).magnitude()
        points = surface(self.reference, world, self.runtime, self.selection)
        equipment = self.grip.equipment
        local = (points - equipment[:3, 3]) @ equipment[:3, :3]
        scene = self.grip.scene
        loss, margin = patch_fit(local[self.pad], self.groups, scene.polygon, scene.half, CONTACT_BANDS['little'])
        clearances = [float((local @ n.T - o).max(axis=1).min()) for n, o in self.grip.parts]
        within_bound = bool(np.rad2deg(root_turn) <= self.chain.bounds[0][1] + 1e-8)
        return dict(angles_degrees=angles.tolist(), patch_margin=margin, patch_loss=loss,
                    vertex_plane_clearance_m=clearances, in_mcp_envelope=within_bound)

    def export(self, path, angles):
        world, tracks = self.pose(angles)
        control, active = self.control, self.active
        goal = control['posed'].copy()
        goal[active] = surface(self.reference, world, self.runtime, self.selection)
        morphed = static_morphed_body(control['g'], control['b'], self.data)
        current = posed_vertices(subset_body(morphed, active), world)
        linear = skin_linear(self.runtime, world)
        minimum_singular = np.linalg.svd(linear, compute_uv=False).min()
        if minimum_singular < .05:
            raise ValueError('Ill-conditioned pre-skin corrective')
        position = np.zeros_like(goal)
        position[active] = np.linalg.solve(linear, (goal[active] - current)[..., None])[..., 0]
        document, binary = deepcopy(control['g']), bytearray(control['b'])
        mesh = skinned_mesh(document)
        targets = mesh['primitives'][0]['targets']
        original_normal = self.data['attributes']['NORMAL'][active] + accessor(document, binary, targets[0]['NORMAL'])[active]
        target_normal = smooth_normals(goal, self.data['tri'], self.grip.scene.thumb_rig.weld)[active]
        normal = np.zeros_like(goal)
        normal[active] = np.linalg.solve(linear, target_normal[..., None])[..., 0] - original_normal
        targets.append({'POSITION': sparse(document, binary, position), 'NORMAL': sparse(document, binary, normal)})
        mesh['weights'].append(1.)
        mesh['extras']['targetNames'].append('LittleFingerReach')
        for node, rotation in tracks.items():
            document['nodes'][node]['rotation'] = rotation.tolist()
        if path.exists():
            raise FileExistsError(path)
        save(path, document, binary)

        readback = case_data(path)
        expected_doc = deepcopy(control['g'])
        for node, rotation in tracks.items():
            expected_doc['nodes'][node]['rotation'] = rotation.tolist()
        actual_doc = deepcopy(readback['g'])
        actual_mesh = skinned_mesh(actual_doc)
        added = actual_mesh['primitives'][0]['targets'].pop()
        if set(added) != {'POSITION', 'NORMAL'} or actual_mesh['weights'].pop() != 1.:
            raise ValueError('Expected one additive static corrective')
        if actual_mesh['extras']['targetNames'].pop() != 'LittleFingerReach':
            raise ValueError('Unexpected corrective name in readback')
        for k in ('bufferViews', 'accessors'):
            actual_doc[k] = actual_doc[k][:len(expected_doc[k])]
        actual_doc['buffers'] = expected_doc['buffers']
        if actual_doc != expected_doc or not readback['b'].startswith(control['b']):
            raise ValueError('Frozen document content changed')
        preservation(readback['data'], self.data)
        fixed = set(world) - tracks.keys()
        for node in fixed:
            np.testing.assert_array_equal(readback['world'][node], control['world'][node])
        np.testing.assert_array_equal(readback['posed'][~active], control['posed'][~active])
        error = float(np.linalg.norm(readback['posed'] - goal, axis=1).max())
        matrix_error = max(float(np.abs(readback['world'][i] - w).max()) for i, w in world.items())
        if max(error, matrix_error) >= MATRIX_TOLERANCE:
            raise ValueError('Independent export readback differs from the calculated pose')
        stats = measure_case(path, self.grip.scene)
        if not all(stats['contact'][name]['passed'] for name in HELD_CONTACTS):
            raise ValueError('Export lost a preserved contact patch')
        stats['checks'].update(frozen_frame_and_contacts=True, exported_surface_parity=True)
        audit = dict(original_binary_prefix_identical=True, fixed_nodes=len(fixed), unchanged_vertices=int((~active).sum()),
                     max_skin_error_m=error, max_transform_error=matrix_error, minimum_skin_operator_singular_value=float(minimum_singular),
                     max_added_pre_skin_displacement_m=float(np.linalg.norm(position, axis=1).max()))
        return stats, audit


def search(problem, initial, folder):
    start = perf_counter()
    limits = problem.chain.bounds
    grid = list(product(*(np.linspace(lo, hi, 9) for lo, hi in limits)))
    samples, exact_rejections = [], []
    for degrees in range(7):
        flexion = chain(grid, [tuple(initial[:3])]) if degrees == 0 else grid
        rows = [problem.screen(np.r_[angles, float(degrees)]) for angles in flexion]
        inside = [row for row in rows if row['in_mcp_envelope']]
        safe = [row for row in inside if min(row['vertex_plane_clearance_m']) >= SEARCH_CLEARANCE_M - 1e-9]
        patches = [row for row in inside if row['patch_margin'] > 0.]
        candidates = sorted((row for row in safe if row['patch_margin'] > 0.), key=lambda row: -row['patch_margin'])
        head_conflicts = [row for row in patches if row['vertex_plane_clearance_m'][0] < 0 and
                          min(row['vertex_plane_clearance_m'][1:]) >= SEARCH_CLEARANCE_M]
        samples.append(dict(mcp_steering_degrees=degrees, samples=len(rows), inside_mcp_envelope=len(inside),
                            sampled_patches=len(patches), solid_screen_pass=len(safe),
                            patch_and_solid_screen_pass=len(candidates), negative_head_conflict_samples=len(head_conflicts),
                            best_clear_by_patch_margin=max(safe, key=lambda row: row['patch_margin'], default=None)))
        for row in candidates:
            path = folder / 'little-finger.glb'
            stats, audit = problem.export(path, np.asarray(row['angles_degrees']))
            if isolated_pass(stats):
                return row, stats, audit, samples, exact_rejections, perf_counter() - start
            exact_rejections.append(dict(candidate=row, checks=stats['checks'],
                                         little_patch_pass=stats['contact']['little']['passed']))
            path.unlink()
    return None, None, None, samples, exact_rejections, perf_counter() - start


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    if any(digest(CONTROL / name) != expected for name, expected in PINS.items()):
        raise ValueError('The reviewed coupled-grip input changed')
    checkpoint = case_data(CONTROL / 'coupled-dqs.glb')
    grip = CoupledGrip(assemble(), checkpoint)
    held = measure_case(CONTROL / 'coupled-dqs.glb', grip.scene)
    prior = json.loads((CONTROL / 'validation.json').read_bytes())
    row = next(row for row in prior['cases'] if row['id'] == 'coupled-dqs')
    for key in ('contact', 'equipment_world'):
        if held[key] != row[key]:
            raise ValueError('Could not reproduce checkpoint ' + key)
    if any(row['checks'][name] != value for name, value in held['checks'].items()):
        raise ValueError('Could not reproduce checkpoint validation gates')
    problem = LittleFinger(grip, held)
    frame = json.loads((CONTROL / 'grip-frame.json').read_bytes())
    initial = np.r_[frame['solver']['deformation_aware_ik']['selected_degrees'][-3:], 0.]
    world, _ = problem.pose(initial)
    for node in problem.chain.nodes:
        np.testing.assert_allclose(world[node], checkpoint['world'][node], rtol=0, atol=1e-12)
    folder.mkdir()
    print('Screening the little finger at the fixed shaft from the original hinge plane inward.', flush=True)
    selected, fitted, audit, samples, rejections, seconds = search(problem, initial, folder)
    shutil.copyfile(CONTROL / 'coupled-dqs.glb', folder / 'control.glb')
    if digest(folder / 'control.glb') != PINS['coupled-dqs.glb']:
        raise ValueError('The copied control differs from the reviewed fixture')
    shutil.copyfile(CONTROL / 'ATTRIBUTION.md', folder / 'ATTRIBUTION.md')
    shutil.copytree(CONTROL / 'licenses', folder / 'licenses')
    options = [('control', 'Preserved coupled-grip control', 'The little finger stays raised in this checkpoint.', held)]
    comparison_audit = None
    if selected:
        if selected['angles_degrees'][3]:
            comparison = np.array(selected['angles_degrees'])
            comparison[3] = 0.
            comparison_stats, comparison_audit = problem.export(folder / 'hinge-only.glb', comparison)
            options.append(('hinge-only', 'Matching flexion on the original hinge plane',
                            'Diagnostic comparison at zero MCP steering. Review the collision overlay.', comparison_stats))
        options.append(('little-finger', 'Isolated little-finger reach',
                        'Static little-finger contact and head-clearance candidate. The index patch remains a separate gate.', fitted))

    prior_manifest = json.loads((CONTROL / 'manifest.json').read_bytes())
    template = next(row for row in prior_manifest['cases'] if row['id'] == 'coupled-dqs')
    entries, checks = [], []
    for name, title, note, stats in options:
        path = folder / (name + '.glb')
        current = case_data(path)
        file_sha = digest(path)
        current['posed'].astype('<f4').tofile(folder / (name + '-surface.f32'))
        entries.append({**template, 'id': name, 'name': title, 'notes': note, 'glb': path.name,
                        'sha256': file_sha, 'contactDiagnostics': stats.pop('contactDiagnostics'),
                        'expectedPositions': {joint: current['world'][current['clip'].by_name[joint]][:3, 3].tolist()
                                              for joint in template['expectedPositions']}})
        checks.append(dict(id=name, status='PASS' if stats['technical_pass'] else 'PARTIAL', glb_sha256=file_sha,
                           little_finger_pass=isolated_pass(stats), **stats))
    status = 'LITTLE_FINGER_STATIC_PASS' if selected else 'BLOCKED_IN_SAMPLED_DOMAIN'
    manifest = folder / 'manifest.json'
    write_json(manifest, {**prior_manifest, 'cases': entries})
    write_json(folder / 'validation.json', dict(schema='hand-capabilities-validation/1', status=status,
               manifest_sha256=digest(manifest), cases=checks, human_approved=False))
    write_json(folder / 'grip-frame.json', {**frame, 'outcome': status,
               'fit_scope': 'Little-finger flexion and one MCP steering axis. Fixed fixture and four preserved contact patches.'})
    write_json(folder / 'reachability.json', dict(status=status, checkpoint='1da8b12', input_sha256=PINS,
               axis_world=problem.axis_world.tolist(), shaft_transform_world=grip.equipment.tolist(),
               held_patches=problem.held_faces, changed_joints=[checkpoint['g']['nodes'][i]['name'] for i in problem.chain.nodes],
               flexion_limits_degrees=problem.chain.bounds, search_vertex_clearance_m=SEARCH_CLEARANCE_M,
               clinical_range_claimed=False, samples=samples, exact_rejections=rejections, search_seconds=seconds,
               selection=selected, geometry_audit=audit, hinge_only_audit=comparison_audit,
               whole_grip='PASS' if any(m['technical_pass'] for m in checks) else 'BLOCKED',
               human_approval='PENDING', movement='NOT EVALUATED', handhold='BLOCKED', bilateral='BLOCKED'))
    print(status, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
