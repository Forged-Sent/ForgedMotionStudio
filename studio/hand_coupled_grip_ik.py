"""One static four-finger IK solve on the preserved transverse dumbbell fixture."""

import argparse
from copy import deepcopy
from itertools import combinations
import json
import shutil
from time import perf_counter

import numpy as np

from hand_capabilities import digest, output_path
from hand_capabilities_validate import masks, posed_vertices, preservation
from hand_contact_alignment import case_data
from hand_cycle_validate import prepare_deformation
from hand_index_feasibility import write_json
from hand_pad_seating import repaired_state
from hand_reference_contours import surface
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_rigid_placement import patch_samples, triangle_normals
from hand_transverse_grip import (CONTACT_BANDS, FINGERS, POSE_LIMITS, ChainFit, assemble,
                                  measure_case, solve_bounded)
from heatsy_gltf import save


CHECKPOINT = output_path('transverse-grip-proof')
PINS = {
    'coupled-refinement.glb': '7ad5a6ab3c93e0fa928fb78016d5f0d5eec81a4388c6db29bba45947dca0247d',
    'grip-frame.json': '02044a48a0efe21b53878f303ad0b91d17952d9b6b417a95e2624a611bcd26c5',
    'manifest.json': '2cf11540046e0094f360ebdf0ea703295bc98fbbb53a1eb20bc54e6d2b294770',
}
MATRIX_TOLERANCE = 1e-5


def connected_triplets(faces, weld):
    """All minimal three-face patches connected by real welded edges."""
    owners = {}
    for i, face in enumerate(weld[faces]):
        for left, right in zip(face, np.roll(face, 1)):
            if left != right:
                owners.setdefault(tuple(sorted((left, right))), set()).add(i)
    neighbors = [set() for _ in faces]
    for indices in owners.values():
        for i in indices:
            neighbors[i].update(indices - {i})
    return np.asarray(sorted({tuple(sorted((i, j, k))) for i, near in enumerate(neighbors)
                              for j, k in combinations(sorted(near), 2)}), dtype=int).reshape(-1, 3)


def patch_fit(faces, groups, polygon, half, band):
    normals, _ = triangle_normals(faces)
    gap, opposition, _ = patch_samples(faces, normals, polygon, half)
    overhang = (np.abs(faces[:, :, 0]).max(axis=1) - half) * 1000
    # Aim inside the existing contact band, using all corners and the centroid.
    gap_mm = gap * 1000
    face_loss = (np.maximum(gap_mm - 1., 0.)**2 +
                 (8 * np.maximum(opposition + .57, 0.))**2).max(axis=1) + np.maximum(overhang, 0.)**2
    face_margin = np.minimum.reduce(((band * 1000 - gap_mm.max(axis=1)) / 10,
                                     -.5 - opposition.max(axis=1), -overhang / 10))
    return float(face_loss[groups].mean(axis=1).min()), float(face_margin[groups].min(axis=1).max())


def subset_body(data, indices):
    skin_attributes = ('POSITION', 'JOINTS_0', 'WEIGHTS_0')
    return {**data, 'attributes': {name: data['attributes'][name][indices] for name in skin_attributes}}


class CoupledGrip:
    def __init__(self, scene, frozen):
        self.scene, self.frozen = scene, frozen
        self.data = frozen['data']
        (authoring, self.reference, _, repaired), _ = repaired_state()
        preservation(self.data, repaired)
        for name in ('POSITION', 'NORMAL'):
            np.testing.assert_array_equal(self.data['attributes'][name], self.reference['attributes'][name])
        for name in ('ibm', 'joints', 'names', 'tri'):
            np.testing.assert_array_equal(self.data[name], self.reference[name])
        self.regions = masks(self.data, 'L')
        self.selection = masks(authoring['data'], 'L')['nonthumb_core']
        np.testing.assert_array_equal(self.selection, self.regions['nonthumb_core'])
        self.chains = [ChainFit(scene, frozen['world'], name) for name in FINGERS]
        self.nodes = tuple(node for chain in self.chains for node in chain.nodes)
        for chain in self.chains:
            for node, next_node in zip(chain.nodes, [[chain.nodes[1]], [chain.nodes[2]], []]):
                if frozen['g']['nodes'][node].get('children', []) != next_node:
                    raise ValueError('Unexpected finger descendants in the frozen fixture')
        self.equipment = frozen['world'][frozen['clip'].by_name['Dumbbell']]
        np.testing.assert_allclose(self.equipment, scene.matrix, rtol=0, atol=1e-9)
        self.bounds = [bound for chain in self.chains for bound in chain.bounds]

        attrs, tri = self.data['attributes'], self.data['tri']
        slots = [self.data['joints'].index(node) for node in self.nodes]
        moving = self.selection | np.any(np.isin(attrs['JOINTS_0'], slots) & (attrs['WEIGHTS_0'] > 0), axis=1)
        immutable = self.regions['forearm'] | self.regions['thumb'] | self.regions['wrist_boundary']
        if (moving & immutable).any():
            raise ValueError('A movable input reaches frozen forearm, wrist, or thumb vertices')
        geometry = [prepare_deformation(attrs['POSITION'], tri, self.regions[name])
                    for name in ('hand', 'wrist_boundary', 'thumb_web')]
        edges, lengths, faces, areas = [], [], [], []
        for edge, length, face, area in geometry:
            changed_edge = moving[edge].any(axis=1)
            changed_face = moving[face].any(axis=1) & (area > 1e-12)
            edges.append(edge[changed_edge])
            lengths.append(length[changed_edge])
            faces.append(face[changed_face])
            areas.append(area[changed_face])
        edges, faces = np.concatenate(edges), np.concatenate(faces)
        self.lengths, self.areas = np.concatenate(lengths), np.concatenate(areas)
        contact_faces = {name: tri[ids] for name, ids in scene.face_ids.items()}
        self.ids = np.unique(np.concatenate((np.flatnonzero(moving), edges.ravel(), faces.ravel(),
                                             *[patch.ravel() for patch in contact_faces.values()])))
        self.edges, self.faces = (np.searchsorted(self.ids, array) for array in (edges, faces))
        self.moving = moving[self.ids]
        self.sample_runtime = subset_body(self.data, self.ids)
        self.sample_reference = subset_body(self.reference, self.ids)
        self.sample_selection = self.selection[self.ids]
        self.patches = {}
        for name, patch in contact_faces.items():
            groups = connected_triplets(patch, scene.thumb_rig.weld)
            if not len(groups):
                raise ValueError('Empty three-face contact domain for ' + name)
            self.patches[name] = (np.searchsorted(self.ids, patch), groups)
        self.parts = [(part['normals'], part['offsets']) for part in scene.parts]
        self.last = None
        self.evaluations = 0

    def transforms(self, angles):
        world, tracks = dict(self.frozen['world']), {}
        for chain, values in zip(self.chains, angles.reshape(4, 3)):
            matrices, rotations = chain.transforms(values)
            world.update(zip(chain.nodes, matrices))
            tracks.update(zip(chain.nodes, rotations))
        return world, tracks

    def scores(self, posed):
        points = (posed - self.equipment[:3, 3]) @ self.equipment[:3, :3]
        contacts = {name: patch_fit(points[faces], groups, self.scene.polygon, self.scene.half, CONTACT_BANDS[name])
                    for name, (faces, groups) in self.patches.items()}
        ratios = np.linalg.norm(points[self.edges[:, 1]] - points[self.edges[:, 0]], axis=1) / self.lengths
        a, b, c = points[self.faces].transpose(1, 0, 2)
        area_ratios = np.linalg.norm(np.cross(b - a, c - a), axis=1) / (2 * self.areas)
        clearance = [(points[self.moving] @ normal.T - offset).max(axis=1).min()
                     for normal, offset in self.parts]
        lower, upper, area = POSE_LIMITS
        # Small numerical guards are optimizer margins. Acceptance still uses
        # the established full-mesh edge, patch and crossing checks after export.
        constraints = np.array([ratios.min() - lower - 2e-5, upper - ratios.max() - 2e-5,
                                area_ratios.min() - area - 2e-5,
                                *[(distance - .0002) * 100 for distance in clearance],
                                contacts['palm'][1], contacts['thumb'][1]])
        return float(np.mean([contacts[name][0] for name in FINGERS])), constraints

    def score(self, angles):
        if self.last is None or not np.array_equal(self.last[0], angles):
            world, _ = self.transforms(angles)
            posed = surface(self.sample_reference, world, self.sample_runtime, self.sample_selection)
            self.last = (angles.copy(), *self.scores(posed))
            self.evaluations += 1
        return self.last[1:]

    def solve(self, initial):
        world, _ = self.transforms(initial)
        for node in self.nodes:
            np.testing.assert_allclose(world[node], self.frozen['world'][node], atol=1e-12, rtol=0)
        lbs_cost, lbs_margins = self.scores(self.frozen['posed'][self.ids])
        initial_cost, initial_margins = self.score(initial)
        start = perf_counter()
        chosen, record = solve_bounded(self.score, initial, self.bounds, maxiter=100)
        final_cost, _ = self.score(chosen)
        record.update(evaluation_seconds=perf_counter() - start, surface_evaluations=self.evaluations,
                      surface_vertices_per_evaluation=len(self.ids), dqs_vertices=int(self.selection.sum()),
                      fingers_in_order=FINGERS, initial_lbs_cost=lbs_cost, initial_surface_cost=initial_cost,
                      selected_surface_cost=final_cost, initial_lbs_margins=lbs_margins.tolist(),
                      initial_surface_margins=initial_margins.tolist(),
                      constraint_order=['minimum edge ratio', 'maximum edge ratio', 'minimum area ratio',
                                        'negative head vertex clearance', 'shaft vertex clearance',
                                        'positive head vertex clearance', 'palm patch', 'thumb patch'])
        return chosen, record


def skinned_mesh(document):
    return document['meshes'][next(n['mesh'] for n in document['nodes'] if 'skin' in n)]


def export_candidate(path, frozen, tracks, world, goal=None, linear=None, selection=None, weld=None):
    document, binary = deepcopy(frozen['g']), bytearray(frozen['b'])
    for node, rotation in tracks.items():
        document['nodes'][node]['rotation'] = rotation.tolist()
    details = None
    if goal is not None:
        data = frozen['data']
        stack = skin_linear(subset_body(data, selection), world)
        conditioning = np.linalg.svd(stack, compute_uv=False).min()
        if conditioning < .05:
            raise ValueError('Ill-conditioned pre-skin correction')
        pos = np.zeros_like(goal)
        pos[selection] = np.linalg.solve(stack, (goal - linear)[selection, :, None])[..., 0]
        normal = np.zeros_like(goal)
        desired = smooth_normals(goal, data['tri'], weld)[selection]
        normal[selection] = (np.linalg.solve(stack, desired[..., None])[..., 0] -
                             data['attributes']['NORMAL'][selection])
        mesh = skinned_mesh(document)
        mesh['primitives'][0]['targets'] = [dict(POSITION=sparse(document, binary, pos),
                                                 NORMAL=sparse(document, binary, normal))]
        mesh['weights'] = [1.]
        mesh.setdefault('extras', {})['targetNames'] = ['CoupledGripReference']
        details = dict(minimum_skin_operator_singular_value=float(conditioning),
                       maximum_pre_skin_delta_m=float(np.linalg.norm(pos, axis=1).max()),
                       maximum_posed_delta_m=float(np.linalg.norm(goal - linear, axis=1).max()),
                       moving_morph_vertices=int(np.count_nonzero(np.linalg.norm(pos, axis=1))))
    save(path, document, binary)
    return details


def check_export(case, frozen, expected, world, tracks, corrected):
    data = case['data']
    preserved = preservation(data, frozen['data'])
    expected_doc, actual_doc = deepcopy(frozen['g']), deepcopy(case['g'])
    for node, rotation in tracks.items():
        expected_doc['nodes'][node]['rotation'] = rotation.tolist()
    if corrected:
        mesh = skinned_mesh(actual_doc)
        mesh['primitives'][0].pop('targets')
        mesh.pop('weights')
        mesh['extras'].pop('targetNames')
        if not mesh['extras'] and 'extras' not in skinned_mesh(expected_doc):
            mesh.pop('extras')
        for key in ('bufferViews', 'accessors'):
            actual_doc[key] = actual_doc[key][:len(expected_doc[key])]
        actual_doc['buffers'] = expected_doc['buffers']
    if actual_doc != expected_doc or not case['b'].startswith(frozen['b']):
        raise ValueError('A frozen document field or binary buffer changed')
    frozen_nodes = set(frozen['world']) - tracks.keys()
    for node in frozen_nodes:
        np.testing.assert_array_equal(case['world'][node], frozen['world'][node])
    regions = masks(data, 'L')
    immutable = regions['forearm'] | regions['thumb'] | regions['wrist_boundary']
    np.testing.assert_array_equal(case['posed'][immutable], frozen['posed'][immutable])
    skin_error = float(np.linalg.norm(expected - case['posed'], axis=1).max())
    joint_error = max(float(np.abs(case['world'][node] - matrix).max()) for node, matrix in world.items())
    if max(skin_error, joint_error) >= MATRIX_TOLERANCE:
        raise ValueError('Export differs from the evaluated surface or transforms')
    return dict(**preserved, unchanged_nodes=len(frozen_nodes), original_binary_prefix_identical=True,
                shaft_transform_identical=True, unchanged_thumb_forearm_and_wrist_boundary_vertices=int(immutable.sum()),
                max_skin_error_m=skin_error, max_node_error=joint_error)


def build(run):
    folder = output_path(run)
    if folder.exists():
        raise FileExistsError(folder)
    if any(digest(CHECKPOINT / name) != sha for name, sha in PINS.items()):
        raise ValueError('Changed transverse grip input')
    frame = json.loads((CHECKPOINT / 'grip-frame.json').read_bytes())
    manifest = json.loads((CHECKPOINT / 'manifest.json').read_bytes())
    template = next(row for row in manifest['cases'] if row['id'] == 'coupled-refinement')
    initial = np.array(frame['solver']['coupled_refinement']['selected_degrees'])
    control = case_data(CHECKPOINT / 'coupled-refinement.glb')
    scene = assemble()
    problem = CoupledGrip(scene, control)
    print('Solving four finger chains against the existing hybrid DQS surface.', flush=True)
    angles, record = problem.solve(initial)
    world, tracks = problem.transforms(angles)
    linear = posed_vertices(control['data'], world)
    goal = surface(problem.reference, world, control['data'], problem.selection)
    subset_goal = surface(problem.sample_reference, world, problem.sample_runtime, problem.sample_selection)
    np.testing.assert_array_equal(goal[problem.ids], subset_goal)
    folder.mkdir()
    shutil.copyfile(CHECKPOINT / 'coupled-refinement.glb', folder / 'control.glb')
    shutil.copyfile(CHECKPOINT / 'ATTRIBUTION.md', folder / 'ATTRIBUTION.md')
    shutil.copytree(CHECKPOINT / 'licenses', folder / 'licenses')
    correction = export_candidate(folder / 'coupled-dqs.glb', control, tracks, world, goal, linear,
                                  problem.selection, scene.thumb_rig.weld)
    export_candidate(folder / 'same-angles-lbs.glb', control, tracks, world)
    entries, checks, exact = [], [], {}
    options = (
        ('control', '5bf5530 transverse control', 'Original fixed-shaft comparison.', control['posed'], control['world'], {}),
        ('coupled-dqs', 'Deformation-aware coupled IK', 'One joint solve evaluated on the existing hybrid DQS skin.', goal, world, tracks),
        ('same-angles-lbs', 'Same angles with linear skinning', 'Selected joint angles with the corrective disabled.', linear, world, tracks),
    )
    for name, title, note, expected, matrices, rotations in options:
        path = folder / (name + '.glb')
        readback = case_data(path)
        exact[name] = check_export(readback, control, expected, matrices, rotations, name == 'coupled-dqs')
        if name == 'control' and digest(path) != PINS['coupled-refinement.glb']:
            raise ValueError('Frozen control copy differs')
        stats = measure_case(path, scene)
        stats['checks'].update(exported_surface_parity=True, frozen_frame_and_arm=True)
        np.asarray(readback['posed'], dtype='<f4').tofile(folder / (name + '-surface.f32'))
        entries.append({**template, 'id': name, 'name': title, 'notes': note, 'glb': path.name,
                        'sha256': digest(path), 'contactDiagnostics': stats.pop('contactDiagnostics'),
                        'expectedPositions': {joint: readback['world'][readback['clip'].by_name[joint]][:3, 3].tolist()
                                              for joint in template['expectedPositions']}})
        stats.update(id=name, glb_sha256=digest(path), status='PASS' if stats['technical_pass'] else 'PARTIAL',
                     scope='Static fixture with unchanged transverse equipment and arm frames.')
        checks.append(stats)
        print(name, stats['checks'], flush=True)
    status = 'STATIC_GEOMETRY_PASS' if checks[1]['technical_pass'] else 'BLOCKED'
    manifest_path = folder / 'manifest.json'
    write_json(manifest_path, {**manifest, 'cases': entries})
    write_json(folder / 'validation.json', dict(schema='hand-capabilities-validation/1', status=status,
               cases=checks, human_approved=False, manifest_sha256=digest(manifest_path)))
    write_json(folder / 'grip-frame.json', {**frame, 'outcome': status, 'fit_scope': 'One bounded 12-DOF static fit. Existing hybrid DQS per trial; one corrective at the selected pose.',
               'shaft_transform_world': problem.equipment.tolist(), 'human_approval': 'PENDING',
               'solver': {**frame['solver'], 'deformation_aware_ik': record}})
    write_json(folder / 'geometry-audit.json', dict(checkpoint='5bf5530', input_sha256=PINS,
               decoded_exports=exact, corrective=correction, movement='NOT EVALUATED', bilateral='BLOCKED',
               handhold='BLOCKED'))
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    print(build(parser.parse_args().run), flush=True)
