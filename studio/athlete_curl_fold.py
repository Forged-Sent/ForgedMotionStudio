"""Export a guarded elbow-fold diagnostic on the sealed right-arm MPFB curl."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import POSE_TOLERANCE, VARIATION, read, run_folder
from athlete_curl_material import (ANCHORS, PARENT, PINS, CornerNormals, audit, check_export,
                                   material_weights, protected_vertices)
from athlete_curl_shoulder import weight_sampler
from athlete_grip_reference import decode_static, fixture, held_document, skin_primitive
from hand_capabilities import output_path
from hand_capabilities_validate import posed_vertices, sha
from hand_elbow_fold import FOLD_RESERVE_DEG, ElbowFoldRelaxation
from hand_cycle_validate import measure_deformation
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles
from hand_elbow_material import ElbowMaterial
from hand_grip_motion import parity_samples
from hand_grip_study import write_json
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import load, save


SEED = output_path('curl-material-final-evening-008')
SEED_PINS = {
    'wrist-mounted.glb': '62ff1590d8d98ab083afc1df11a4adc6f9188b98c36e50c7d5571e79c3ffd110',
    'geometry.json': '222cd29902ac447143bec56fc076dc53ac1c2af4f55242184e33ad7f6e726104',
    'motion.json': '7b6750de7d748db69c3f9a5142635d0fa6e9edfa4ced43a7621df2cf337c87eb',
    'recipe.json': '51a3c702189cf1680a69ee85be50be7d17e480d660be230f3e349239b324d1b4',
}
FIT_SUBKEYS = np.linspace(ANCHORS[0], ANCHORS[-1], 4 * (len(ANCHORS) - 1) + 1)[1:]
FIT_SUBKEYS = FIT_SUBKEYS[~np.isin(FIT_SUBKEYS, ANCHORS)]


def move_normals(vectors, old, new):
    """Carry each decoded shader normal by the turn of its welded surface."""
    axis = np.cross(old, new)
    dot = np.einsum('ij,ij->i', old, new)
    if np.any(dot <= -.999):
        raise ValueError('The relaxed surface reverses a welded elbow normal')
    cross = np.cross(axis, vectors)
    return vectors + cross + np.cross(axis, cross) / (1. + dot)[:, None]


def anchor_displacements(seed, reference, solver):
    """Fit the anchors, then evaluate their rest-space blend at subkeys."""
    anchors = ANCHORS[1:]
    vertices = solver.first[solver.mobile]
    initial, fits, inverse = [], [], []
    for time in anchors:
        before = seed.posed(time)
        after, result = solver.fit(reference.posed(time), before)
        operator = skin_linear(seed.data, seed.clip.world(time))[vertices]
        if np.linalg.svd(operator, compute_uv=False).min() < .05:
            raise ValueError('The elbow uses an ill-conditioned trajectory operator')
        initial.append((after[vertices] - before[vertices]) / solver.scale)
        inverse.append(np.linalg.inv(operator))
        fits.append(dict(time_s=float(time), **result))
    inverse = np.asarray(inverse)
    frames = []
    times = np.sort(np.r_[anchors, FIT_SUBKEYS])
    for time, coefficients in zip(times, material_weights(times), strict=True):
        initial_vertices, limits = solver.coordinates(reference.posed(time), seed.posed(time))
        operator = skin_linear(seed.data, seed.clip.world(time))[vertices]
        keys = np.flatnonzero(coefficients)
        maps = (operator @ inverse[keys]) * coefficients[keys, None, None, None]
        frames.append((initial_vertices, limits, keys, maps))
    trajectory, result = solver.fit_trajectory(np.asarray(initial), frames)
    return trajectory * solver.scale, fits, result


def export(seed, reference, field, solver, motion_sha256):
    document, binary = deepcopy(seed.g), bytearray(seed.b)
    _, mesh, primitive = skin_primitive(document)
    basis = CornerNormals(seed, field.tri[field.incident_faces])
    vertices = np.flatnonzero(field.mobile)
    if not np.array_equal(basis.vertices[field.mobile[basis.vertices]], vertices):
        raise ValueError('A mobile elbow row has no incident surface')
    active = field.mobile[basis.vertices]
    moving_welds = solver.welds[solver.mobile]
    if not np.array_equal(moving_welds, field.selected):
        raise ValueError('The fold solve does not cover the complete material support')
    weld_index = np.searchsorted(moving_welds, field.weld[vertices])
    trajectory, fits, result = anchor_displacements(seed, reference, solver)
    for index, (time, offsets) in enumerate(zip(ANCHORS[1:], trajectory, strict=True), start=1):
        world, before = seed.clip.world(time), seed.posed(time)
        delta = offsets[weld_index]
        after = before.copy()
        after[vertices] += delta
        fits[index - 1]['maximum_delta_m'] = float(np.linalg.norm(delta, axis=1).max())
        operator = skin_linear(seed.data, world)[vertices]
        if np.linalg.svd(operator, compute_uv=False).min() < .05:
            raise ValueError('The elbow uses an ill-conditioned pre-skin operator')
        position, normal = np.zeros_like(before), np.zeros_like(before)
        position[vertices] = np.linalg.solve(operator, delta[..., None])[..., 0]
        if np.any(delta):
            old, new = (smooth_normals(points, field.tri, field.weld)[vertices] for points in (before, after))
            inherited = np.einsum('vij,vj->vi', operator, basis.basis(time)[active])
            difference = move_normals(inherited, old, new) - inherited
            normal[vertices] = np.linalg.solve(operator, difference[..., None])[..., 0]
        primitive['targets'].append(dict(POSITION=sparse(document, binary, position),
                                         NORMAL=sparse(document, binary, normal)))
        mesh['extras']['targetNames'].append(f'ElbowFold{index:02d}')
    mesh['weights'].extend(material_weights(np.array([0.]))[0].tolist())
    coefficients = np.column_stack((seed.values, material_weights(seed.times)))
    weight_sampler(document)['output'] = add(document, binary, coefficients.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    document['asset']['extras']['diagnostic'].update(motion_sha256=motion_sha256, public_ready=False)
    return document, binary, fits, result


def pinned_inputs():
    records = [dict(path=(folder / name).relative_to(ROOT).as_posix(), sha256=digest)
               for folder, pins in ((PARENT, PINS), (SEED, SEED_PINS)) for name, digest in pins.items()]
    for record in records:
        verify_file(record, ROOT)
    for folder in (PARENT, SEED):
        verify_recipe(read(folder / 'recipe.json'), VARIATION)
    return records


def check_seams(candidate, field, rows):
    """Grade correction displacement at split vertices against uncorrected skin."""
    representative = field.first[field.weld]
    copies = np.flatnonzero(representative != np.arange(len(representative)))
    paired = representative[copies]
    maximum = 0.
    for row in rows:
        time = row['time_s']
        uncorrected = posed_vertices(candidate.data, candidate.clip.world(time))
        delta = candidate.posed(time) - uncorrected
        seam = float(np.linalg.norm(delta[copies] - delta[paired], axis=1).max(initial=0.))
        row['added_seam_m'] = seam
        if 'off_grid_arm_field_error_m' in row:
            row['source_off_grid_arm_field_error_m'] = row.pop('off_grid_arm_field_error_m')
        maximum = max(maximum, seam)
    return maximum


def check_between_keys(reference, candidate, field, solver, rows):
    """Check the moving collar on a finer grid after decoding the GLB."""
    measured = {row['time_s'] for row in rows}
    training = set(FIT_SUBKEYS) | set(2. - FIT_SUBKEYS)
    readings = []
    for time in np.linspace(0., 2., 513):
        if time in measured:
            continue
        old, new = reference.posed(time), candidate.posed(time)
        if not np.array_equal(old[~field.mobile], new[~field.mobile]):
            raise ValueError('The elbow changed pinned skin between keys')
        before, after = (fold_angles(points, field.tri, solver.fold_pairs) for points in (old, new))
        added = after - before
        witness = int(added.argmax())
        strain = measure_deformation(new, field.strain['elbow_support'])
        readings.append(dict(time_s=float(time), trained=bool(time in training), added_deg=float(added[witness]),
                             faces=solver.fold_pairs[witness].tolist(), minimum_edge_ratio=strain['minimum'],
                             strain_pass=strain['passed']))
    failed = [row for row in readings if row['added_deg'] > MAX_FOLD_INCREASE_DEG or not row['strain_pass']]
    return dict(samples=len(readings), held_out=sum(not row['trained'] for row in readings),
                failures=len(failed), passed=not failed, worst_fold=max(readings, key=lambda row: row['added_deg']),
                readings=readings)


def build(run):
    inputs = pinned_inputs()
    fx = fixture()
    shoulder, seed = (LabClip(folder / 'wrist-mounted.glb') for folder in (PARENT, SEED))
    source = read(SEED / 'geometry.json')
    if (not source['secondary_shoulder_fold']['passed'] or not source['all_six_patches_pass']
            or not source['equipment_clearance_pass'] or not source['elbow_material']['crossings_pass']):
        raise ValueError('Expected the qualified shoulder and the separated, seated elbow seed')
    pinned = protected_vertices(shoulder, fx.rig.side)
    field = ElbowMaterial(shoulder.clip, shoulder.data, fx.rig.arm[:3], pinned)
    if np.any(field.mobile & pinned):
        raise ValueError('The relaxed surface reaches the protected shoulder, wrist or hand')
    solver = ElbowFoldRelaxation(field, shoulder.data['attributes']['POSITION'])
    folder = run_folder(run)
    folder.mkdir()
    motion = read(SEED / 'motion.json')
    motion['inputs'].extend([*inputs, fingerprint(Path(__file__)),
                             fingerprint(Path(__file__).with_name('hand_elbow_fold.py'))])
    motion['elbow_fold_relaxation'] = dict(welds=len(field.selected), fit_anchors_s=ANCHORS[1:].tolist(),
                                          fit_subkeys_s=FIT_SUBKEYS.tolist(),
                                          export_limit_deg=MAX_FOLD_INCREASE_DEG,
                                          fit_reserve_deg=FOLD_RESERVE_DEG)
    write_json(folder / 'motion.json', motion)
    path = folder / 'wrist-mounted.glb'
    document, binary, fits, trajectory = export(seed, shoulder, field, solver, sha(folder / 'motion.json'))
    save(path, document, binary)
    candidate = LabClip(path)
    custody = check_export(seed, candidate, field)
    rows, parity, shared = audit(shoulder, candidate, field, fx, source['measurements'],
                                 np.asarray(motion['wrist_from_equipment']))
    # Reusing the sealed grip requires the same connected face IDs at each time,
    # independent of the arm grade. A dropout invalidates the entire derivative.
    if (shared != source['shared_patch_faces'] or any(
            not row['equipment_pass'] or not row['patch_pass'] or any(
                pad['patch_faces'] != old['pads'][name]['patch_faces'] for name, pad in row['pads'].items())
            for row, old in zip(rows, source['measurements'], strict=True))):
        raise ValueError('The elbow diagnostic changed the sealed grip')
    strain = all(row['strain_pass'] for row in rows)
    clear = all(row['crossings_pass'] for row in rows)
    normals = not any(row['elbow_material']['newly_opposed_faces'] for row in rows)
    folds = all(row['elbow_material']['added_fold_pass'] for row in rows)
    seam = check_seams(candidate, field, rows)
    seam_pass = seam < POSE_TOLERANCE
    between_keys = check_between_keys(shoulder, candidate, field, solver, rows)
    deformation = strain and clear and normals and folds and seam_pass and between_keys['passed']
    geometry = dict(source, custody=custody, measurements=rows, deformation_pass=deformation,
                    contact_pass=deformation, glb_sha256=sha(path), motion_sha256=sha(folder / 'motion.json'),
                    elbow_material=dict(source['elbow_material'], strain_pass=strain, crossings_pass=clear,
                                        no_new_opposed_corners=normals, added_fold_pass=folds),
                    elbow_fold_relaxation=dict(motion['elbow_fold_relaxation'], fits=fits, trajectory=trajectory,
                                               added_seam_m=seam, seam_pass=seam_pass,
                                               between_keys=between_keys))
    write_json(folder / 'geometry.json', geometry)
    shutil.copytree(SEED / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(SEED / name, folder / name)
    save(folder / 'control.glb', held_document(seed, 1., 'Dumbbell'), seed.b)
    manifest = read(SEED / 'manifest.json')
    control, moving = manifest['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Sealed MPFB curl at peak',
                   notes='Exact held peak of the separated elbow before fold relaxation.')
    moving.update(sha256=sha(path), name='Seated full curl with elbow fold relaxation',
                  notes='Diagnostic elbow candidate with the exact seated hand and arm motion.')
    moving['animation']['geometryPassed'] = deformation
    manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', manifest)
    static, world, points = decode_static(*load(folder / 'control.glb'))
    held = [(0., {i: np.asarray(matrix) for i, matrix in world.items()}, points)]
    evidence = SimpleNamespace(base={'data': seed.data}, eq=static.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, control, held, evidence), parity_samples(folder, moving, parity, evidence)]))
    print(f'{run}: folds={folds}, between keys={between_keys["passed"]}, strain={strain}, '
          f'crossings clear={clear}, normals={normals}, seams={seam_pass}; '
          f'six patches and equipment preserved; diagnostic GLB {sha(path)}', flush=True)
    return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(build(parser.parse_args().run))
