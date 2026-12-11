"""Bake the elbow material reference over the sealed right-arm curl."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import DURATION_S, PARITY_TIMES, VARIATION, read, run_folder
from athlete_curl_shoulder import weight_sampler
from athlete_grip_reference import decode_static, fixture, held_document, skin_primitive
from athlete_hand_surface import crossings
from athlete_shoulder_transition import ShoulderTransition
from hand_capabilities import output_path
from hand_capabilities_validate import masks, preservation, sha
from hand_cycle_validate import measure_deformation
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges
from hand_elbow_material import ElbowMaterial
from hand_equipment_grip import proper
from hand_grip_motion import parity_samples
from hand_grip_study import PARTS, bounded_surface_gap, write_json
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_rigid_placement import connected_contact_faces
from hand_shaft_contact import MINIMUM_PATCH_FACES, ShaftWall
from hand_thumb_contact import solid_entry_faces
from heatsy_gltf import accessor, load, save


PARENT = output_path('curl-collar-evening-007')
PINS = {
    'wrist-mounted.glb': 'cf329af4e5f573f147c9daaf5b54fb3186bfc295708b977677a79dc30254094f',
    'geometry.json': '2b27d8a7885cd628a53239ed56f4abb84b6104c554d9a8eff6670c7a97825351',
    'recipe.json': '866393459ee24f50378ac4f935b6f914b9d43050452833e4eba2a3ba4507cff1',
}
ANCHORS = np.linspace(.5, 1., 17)


def material_weights(times):
    """Mirror the keys on the return and hold the unchanged standing surface."""
    lift = np.minimum(times, DURATION_S - times)
    return np.column_stack([np.interp(lift, ANCHORS, weights) for weights in np.eye(len(ANCHORS))[1:]])


def protected_vertices(parent, side):
    """Hold the qualified shoulder collar and the wrist and hand surface."""
    shoulder = ShoulderTransition(parent.clip, parent.data, side)
    protected = shoulder.normal_rows.copy()
    protected[shoulder.triangles[shoulder.mixed_faces].ravel()] = True
    regions = masks(parent.data, side)
    protected |= regions['hand'] | regions['wrist_boundary']
    return protected


class CornerNormals:
    """Read back the exported vertex normals along the moving elbow triangles."""

    def __init__(self, model, faces):
        _, _, primitive = skin_primitive(model.g)
        self.vertices, indices = np.unique(faces, return_inverse=True)
        self.triangles = indices.reshape(faces.shape)
        self.rest = model.data['attributes']['NORMAL'][self.vertices].astype(float)
        self.targets = np.array([accessor(model.g, model.b, item['NORMAL'])[self.vertices]
                                 for item in primitive['targets']])
        self.model = model

    def basis(self, time):
        weights = np.array([np.interp(time, self.model.times, column) for column in self.model.values.T])
        return self.rest + np.einsum('k,kvi->vi', weights, self.targets)

    def opposition(self, time, points, linear):
        corner = np.einsum('vij,vj->vi', linear[self.vertices], self.basis(time))
        tris = points[self.vertices][self.triangles]
        face = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        # Sign comparison does not depend on renormalizing either normal.
        return np.einsum('tvi,ti->tv', corner[self.triangles], face) < 0.


def export(parent, field, motion_sha256):
    document, binary = deepcopy(parent.g), bytearray(parent.b)
    _, mesh, primitive = skin_primitive(document)
    vertices = field.mobile
    basis = CornerNormals(parent, field.tri[field.incident_faces])
    normal_rows = basis.vertices[vertices[basis.vertices]]
    for index, time in enumerate(ANCHORS[1:], start=1):
        world, old = parent.clip.world(time), parent.posed(time)
        reference, activation = field.reference(world, old)
        after = field.relax(reference) if activation else reference
        linear = skin_linear(parent.data, world)
        operator = linear[vertices]
        if np.linalg.svd(operator, compute_uv=False).min() < .05:
            raise ValueError('The elbow uses an ill-conditioned pre-skin operator')
        position, normal = np.zeros_like(old), np.zeros_like(old)
        position[vertices] = np.linalg.solve(operator, (after - old)[vertices, :, None])[..., 0]

        # Blend the decoded shader normals towards the new welded surface
        # across the same collar that pins the unchanged geometry.
        inherited = np.einsum('vij,vj->vi', linear[basis.vertices], basis.basis(time))[vertices[basis.vertices]]
        magnitude = np.linalg.norm(inherited, axis=1)
        target = smooth_normals(after, field.tri, field.weld)[normal_rows] * magnitude[:, None]
        normal_delta = (target - inherited) * (activation * field.surface_blend[normal_rows])[:, None]
        normal[normal_rows] = np.linalg.solve(linear[normal_rows], normal_delta[..., None])[..., 0]
        primitive['targets'].append(dict(POSITION=sparse(document, binary, position),
                                         NORMAL=sparse(document, binary, normal)))
        mesh['extras']['targetNames'].append(f'ElbowMaterial{index:02d}')
    mesh['weights'].extend(material_weights(np.array([0.]))[0].tolist())
    coefficients = np.column_stack((parent.values, material_weights(parent.times)))
    weight_sampler(document)['output'] = add(document, binary, coefficients.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    document['asset']['extras']['diagnostic'].update(motion_sha256=motion_sha256, public_ready=False)
    return document, binary


def check_export(parent, candidate, field):
    custody = preservation(candidate.data, parent.data)
    custody.update({key + '_identical': parent.g.get(key) == candidate.g.get(key)
                    for key in ('nodes', 'skins', 'scenes', 'materials', 'images', 'textures', 'samplers')})
    animation = deepcopy(candidate.g['animations'])
    weight_sampler({'animations': animation})['output'] = weight_sampler(parent.g)['output']
    custody['old_tracks_identical'] = (animation == parent.g['animations']
        and np.array_equal(candidate.times, parent.times)
        and np.array_equal(candidate.values[:, :len(parent.targets)], parent.values))
    custody['old_binary_identical'] = candidate.b.startswith(parent.b)
    _, _, old = skin_primitive(parent.g)
    _, _, new = skin_primitive(candidate.g)
    custody['old_targets_identical'] = new['targets'][:len(old['targets'])] == old['targets']
    for target in new['targets'][len(old['targets']):]:
        for attribute in ('POSITION', 'NORMAL'):
            if np.any(accessor(candidate.g, candidate.b, target[attribute])[~field.mobile] != 0.):
                raise ValueError('A new elbow morph reaches the shoulder, wrist or unrelated body')
    if not all(custody.values()) or not np.array_equal(candidate.values[:, len(parent.targets):],
                                                       material_weights(parent.times).astype('<f4')):
        raise ValueError('The new elbow export changed the sealed curl or its corrective weights')
    return custody


def audit(parent, candidate, field, fx, old_rows, mount):
    """Measure actual triangle strain, collisions and contact at all archived times."""
    wrist, tool = (candidate.clip.by_name[name] for name in (fx.rig.wrist, 'Dumbbell'))
    if candidate.clip.parent[tool] != wrist:
        raise ValueError('The equipment is not attached to the anatomical wrist')
    fx.shaft.check_mesh(candidate.clip, 'Dumbbell')
    wall = ShaftWall.from_grip(fx.shaft)
    faces = field.tri
    active = field.incident_faces
    old_normals, new_normals = (CornerNormals(model, faces[active]) for model in (parent, candidate))
    fold_pairs = fold_edges(field, field.mobile)
    shared = {name: set(ids) for name, ids in fx.regions.pads.items()}
    measurements, parity = [], []
    for old_row in old_rows:
        time = old_row['time_s']
        old = parent.posed(time)
        world = candidate.clip.world(time)
        points = candidate.posed(time)
        if world != parent.clip.world(time) or not np.array_equal(points[~field.mobile], old[~field.mobile]):
            raise ValueError('The elbow changed an archived joint or a pinned surface')
        tool_pose = proper(world[tool])
        seat_error = float(np.max(abs(proper(world[wrist]) @ mount - tool_pose)))
        wrist_local = Rotation.from_quat(candidate.clip.local(wrist, time)[1])
        wrist_error = float((fx.rig.wrist_rest.inv() * wrist_local).magnitude())
        if seat_error >= 1e-5 or wrist_error >= 1e-6:
            raise ValueError('The seat or unloaded wrist calibration changed')
        pads = wall.pads(points, fx.regions, tool_pose)
        for name, pad in pads.items():
            shared[name].intersection_update(pad['patch_faces'])
        local = (points - tool_pose[:3, 3]) @ tool_pose[:3, :3]
        parts = {name: dict(gap_m=bounded_surface_gap(local[faces], part['triangles']),
                            entering=solid_entry_faces(local, faces, part))
                 for name, part in zip(PARTS, fx.shaft.parts, strict=True)}
        heads = {name: parts[name]['gap_m'] for name in (PARTS[0], PARTS[-1])}
        if (any(abs(gap - old_row['head_clearance_m'][name]) > 1e-8 for name, gap in heads.items())
                or abs(parts['shaft']['gap_m'] - old_row['shaft_exact_clearance_m']) > 1e-8):
            raise ValueError('The elbow changed the sealed equipment clearance')
        hand_strain = fx.regions.shape(points)
        arm_strain = {**old_row['arm_strain'], **{
            name: measure_deformation(points, region) for name, region in field.strain.items()}}
        incident = crossings(points, faces, field.weld, [active])
        # A triangle pair remote from the appended morphs is still the exact
        # archived pair. Retain any such crossing instead of hiding it.
        remote = {name: [pair for pair in old_row['body_crossings'][name]
                         if not (field.mobile[faces[pair]].any())] for name in ('proper', 'margin')}
        combined = {name: sorted({tuple(pair) for pair in incident[name] + remote[name]})
                    for name in ('proper', 'margin')}
        combined = {name: [list(pair) for pair in pairs] for name, pairs in combined.items()}
        old_fold, new_fold = (fold_angles(sample, faces, fold_pairs) for sample in (old, points))
        worst_fold = int(new_fold.argmax())
        added_fold = new_fold - old_fold
        worst_added = int(added_fold.argmax())
        linear = skin_linear(candidate.data, world)
        opposed_before = old_normals.opposition(time, old, linear)
        opposed_after = new_normals.opposition(time, points, linear)
        newly_opposed = active[(opposed_after & ~opposed_before).any(axis=1)].tolist()
        shape = dict(maximum_fold_deg=float(new_fold[worst_fold]),
                     maximum_added_fold_deg=float(added_fold[worst_added]),
                     maximum_fold_faces=fold_pairs[worst_fold].tolist(),
                     maximum_added_fold_faces=fold_pairs[worst_added].tolist(),
                     added_fold_pass=bool(added_fold[worst_added] <= MAX_FOLD_INCREASE_DEG),
                     opposed_faces_before=int(opposed_before.any(axis=1).sum()),
                     opposed_faces_after=int(opposed_after.any(axis=1).sum()),
                     newly_opposed_faces=newly_opposed,
                     maximum_delta_m=float(np.linalg.norm(points - old, axis=1).max()))
        equipment_pass = all(value['gap_m'] > 0. and not value['entering'] for value in parts.values())
        row = dict(old_row, arm_strain=arm_strain, hand_strain=hand_strain, pads=pads,
                   equipment_pass=equipment_pass, entering_faces={name: part['entering'] for name, part in parts.items()},
                   patch_pass=all(pad['passed'] for pad in pads.values()), head_clearance_m=heads,
                   wrist_angle_error_rad=wrist_error, mount_error=seat_error, body_crossings=combined,
                   crossings_pass=not combined['proper'], elbow_material=shape,
                   strain_pass=all(region['passed'] for region in (*hand_strain.values(), *arm_strain.values())))
        measurements.append(row)
        if time in PARITY_TIMES:
            parity.append((time, {i: np.asarray(matrix) for i, matrix in world.items()}, points))
        if time in (.5, .640625, 1., 1.5, 2.):
            print(time, 'min', arm_strain['elbow_support']['minimum'], 'pairs', len(combined['proper']),
                  'newly opposed', len(newly_opposed), 'patches', row['patch_pass'], flush=True)
    if not np.array_equal(candidate.posed(0.), candidate.posed(DURATION_S)):
        raise ValueError('The elbow field changed the loop boundary')
    for name, ids in shared.items():
        ids = np.asarray(sorted(ids), dtype=int)
        groups = connected_contact_faces(faces[ids], field.weld, np.ones(len(ids), bool))
        shared[name] = ids[groups[0]].tolist() if groups else []
    return measurements, parity, shared


def build(run):
    pins = [dict(path=(PARENT / name).relative_to(ROOT).as_posix(), sha256=digest) for name, digest in PINS.items()]
    for record in pins:
        verify_file(record, ROOT)
    verify_recipe(read(PARENT / 'recipe.json'), VARIATION)
    parent = LabClip(PARENT / 'wrist-mounted.glb')
    old_geometry = read(PARENT / 'geometry.json')
    if not old_geometry['secondary_shoulder_fold']['passed']:
        raise ValueError('Expected the qualified shoulder parent')
    fx = fixture()
    protected = protected_vertices(parent, fx.rig.side)
    field = ElbowMaterial(parent.clip, parent.data, fx.rig.arm[:3], protected)
    if np.any(field.mobile & protected):
        raise ValueError('The elbow overlaps the pinned shoulder or wrist')

    folder = run_folder(run)
    folder.mkdir()
    motion = read(PARENT / 'motion.json')
    motion['inputs'].extend([*pins, fingerprint(Path(__file__)), fingerprint(Path(__file__).with_name('hand_elbow_material.py'))])
    motion['elbow_material'] = dict(support_welds=len(field.selected), bind_angle_deg=float(np.rad2deg(field.rest_angle)),
                                    half_width_m=field.width, anchors_s=ANCHORS.tolist())
    write_json(folder / 'motion.json', motion)
    path = folder / 'wrist-mounted.glb'
    save(path, *export(parent, field, sha(folder / 'motion.json')))
    candidate = LabClip(path)
    custody = check_export(parent, candidate, field)
    rows, parity, shared = audit(parent, candidate, field, fx, old_geometry['measurements'],
                                 np.asarray(motion['wrist_from_equipment']))
    regions = all(len(ids) >= MINIMUM_PATCH_FACES for ids in shared.values())
    patches = all(row['patch_pass'] for row in rows) and regions
    strain = all(row['strain_pass'] for row in rows)
    clear = all(row['equipment_pass'] for row in rows)
    body_clear = all(row['crossings_pass'] for row in rows)
    normals = not any(row['elbow_material']['newly_opposed_faces'] for row in rows)
    folds = all(row['elbow_material']['added_fold_pass'] for row in rows)
    deformation = strain and body_clear and normals and folds
    geometry = dict(old_geometry, measurements=rows, custody=custody, deformation_pass=deformation,
                    status='BLOCKED', glb_sha256=sha(path), motion_sha256=sha(folder / 'motion.json'),
                    shared_patch_faces=shared, all_six_patches_pass=patches, equipment_clearance_pass=clear,
                    contact_pass=patches and clear and deformation,
                    elbow_material=dict(motion['elbow_material'], strain_pass=strain, crossings_pass=body_clear,
                                        no_new_opposed_corners=normals, added_fold_pass=folds,
                                        added_fold_limit_deg=MAX_FOLD_INCREASE_DEG,
                                        incident_faces=field.incident_faces.tolist()))
    write_json(folder / 'geometry.json', geometry)
    shutil.copytree(PARENT / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(PARENT / name, folder / name)
    save(folder / 'control.glb', held_document(parent, 1., 'Dumbbell'), parent.b)
    manifest = read(PARENT / 'manifest.json')
    control, moving = manifest['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Earlier seated curl at peak',
                   notes='Held peak of the sealed curl before the elbow material field.')
    moving.update(sha256=sha(path), name='Seated full curl with elbow material field',
                  notes='Frozen elbow frames over the existing seated lift and return.')
    manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', manifest)
    frozen, world, points = decode_static(*load(folder / 'control.glb'))
    frozen_samples = [(0., {i: np.asarray(matrix) for i, matrix in world.items()}, points)]
    evidence = SimpleNamespace(base={'data': parent.data}, eq=frozen.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, control, frozen_samples, evidence), parity_samples(folder, moving, parity, evidence)]))
    print(run, 'patches', patches, 'equipment', clear, 'strain', strain,
          'crossings clear', body_clear, 'normals', normals, 'added folds', folds, sha(path), flush=True)
    return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(build(parser.parse_args().run))
