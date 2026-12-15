"""Bake a shallower elbow profile on the measured seated-grip curl."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import fingerprint, verify_recipe
from athlete_curl_diagnostic import POSE_TOLERANCE, VARIATION, read, run_folder
from athlete_curl_fold import PARENT, check_between_keys, check_seams, move_normals, pinned_inputs
from athlete_curl_material import CornerNormals, audit, protected_vertices
from athlete_curl_shoulder import weight_sampler
from athlete_grip_reference import decode_static, fixture, held_document, skin_primitive
from hand_capabilities import output_path
from hand_capabilities_validate import preservation, sha
from hand_elbow_material import ElbowMaterial
from hand_elbow_profile import ElbowProfile
from hand_grip_motion import parity_samples
from hand_grip_study import write_json
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load, save


SEED = output_path('curl-fold-evening-011-repro')
SEED_SHA256 = '0957918b4fd85ba8f24e7d64619b195cdbfd5c2a7b108652c45e9d62f0ac8869'
SOURCE_ZIP_SHA256 = 'f7b17548e9d475396b3ad4205946ea6a44e4f6bffedff2794d49cb2445f5ef68'
KEYS = np.arange(21, 33) / 32.
FIT_TIMES = np.linspace(KEYS[0], KEYS[-1], 4 * (len(KEYS) - 1) + 1)[1:]


def weights(times):
    times = np.asarray(times, dtype=float)
    phase = np.minimum(times, 2. - times)
    return np.column_stack([np.interp(phase, KEYS, column) for column in np.eye(len(KEYS))[:, 1:].T])


def fit(model, reference, profile):
    """Fit the independent shape objective at anchors and within their actual GLB blend."""
    solver = profile.solver
    selected = solver.first[solver.mobile]
    values, records, operators = [], [], []
    for time in KEYS[1:]:
        prior = model.posed(time)
        world = model.clip.world(time)
        goal = profile.goal(world)
        sample, info = profile.fit(reference.posed(time), prior, goal)
        values.append(sample)
        operator = skin_linear(model.data, world)[selected]
        if np.linalg.svd(operator, compute_uv=False).min() < .05:
            raise ValueError('The profile is outside the calibrated LBS operator range')
        operators.append(operator)
        records.append(dict(time_s=float(time), requested_max_delta_m=float(np.linalg.norm(goal, axis=1).max()), **info))
    inverse = np.linalg.inv(operators)

    frames = []
    for time, coefficients in zip(FIT_TIMES, weights(FIT_TIMES), strict=True):
        world = model.clip.world(time)
        points, limit = solver.coordinates(reference.posed(time), model.posed(time))
        operator = skin_linear(model.data, world)[selected]
        keys = np.flatnonzero(coefficients)
        maps = (operator @ inverse[keys]) * coefficients[keys, None, None, None]
        frames.append((points, limit, profile.goal(world) / solver.scale, keys, maps))
    offsets, trajectory = profile.fit_trajectory(np.asarray(values), frames)
    print('Profile trajectory', trajectory, 'over', len(frames), 'poses', flush=True)
    return offsets, records, trajectory


def export(model, reference, field, profile, motion_hash):
    delta, anchors, trajectory = fit(model, reference, profile)
    document, binary = deepcopy(model.g), bytearray(model.b)
    _, mesh, primitive = skin_primitive(document)
    basis = CornerNormals(model, field.tri[field.incident_faces])
    selected = basis.vertices[field.mobile[basis.vertices]]
    remap = np.searchsorted(field.selected, field.weld[selected])
    for index, (time, offsets) in enumerate(zip(KEYS[1:], delta, strict=True)):
        world, before = model.clip.world(time), model.posed(time)
        after = before.copy()
        after[selected] += offsets[remap]
        linear = skin_linear(model.data, world)[selected]
        stored_normals = basis.basis(time)[field.mobile[basis.vertices]]
        inherited = np.einsum('vij,vj->vi', linear, stored_normals)
        old, new = (smooth_normals(points, field.tri, field.weld)[selected] for points in (before, after))
        normal_delta = move_normals(inherited, old, new) - inherited
        targets = {}
        for key, posed in (('POSITION', after[selected] - before[selected]), ('NORMAL', normal_delta)):
            values = np.zeros_like(before)
            values[selected] = np.linalg.solve(linear, posed[..., None])[..., 0]
            targets[key] = sparse(document, binary, values)
        primitive['targets'].append(targets)
        mesh['extras']['targetNames'].append(f'ElbowProfile{index:02d}')
        anchors[index]['baked_max_delta_m'] = float(np.linalg.norm(offsets, axis=1).max())
    mesh['weights'].extend(weights([0.])[0].tolist())
    coefficients = np.column_stack((model.values, weights(model.times)))
    weight_sampler(document)['output'] = add(document, binary, coefficients.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    document['asset']['extras']['diagnostic']['motion_sha256'] = motion_hash
    return document, binary, anchors, trajectory


def check_export(model, candidate, field):
    custody = preservation(candidate.data, model.data)
    keys = ('nodes', 'skins', 'scenes', 'materials', 'images', 'textures', 'samplers')
    custody.update({key + '_identical': candidate.g.get(key) == model.g.get(key) for key in keys})
    animation = deepcopy(candidate.g['animations'])
    weight_sampler({'animations': animation})['output'] = weight_sampler(model.g)['output']
    custody['original_animation_identical'] = animation == model.g['animations']
    custody['source_payload_identical'] = candidate.b.startswith(model.b)
    prior_count = len(model.targets)
    _, _, prior = skin_primitive(model.g)
    _, _, updated = skin_primitive(candidate.g)
    custody['source_targets_identical'] = updated['targets'][:prior_count] == prior['targets']
    for target in updated['targets'][prior_count:]:
        for attribute in ('POSITION', 'NORMAL'):
            if np.any(accessor(candidate.g, candidate.b, target[attribute])[~field.mobile]):
                raise ValueError('The profile reached pinned skin')
    if (not all(custody.values()) or not np.array_equal(candidate.times, model.times) or
            not np.array_equal(candidate.values[:, :prior_count], model.values) or
            not np.array_equal(candidate.values[:, prior_count:], weights(model.times).astype('<f4'))):
        raise ValueError('The profile changed source mesh, animation or corrective data')
    return custody


def build(run):
    source_pins = pinned_inputs()
    recipe_path = SEED / 'recipe.json'
    verify_recipe(read(recipe_path), VARIATION)
    source = read(SEED / 'geometry.json')
    model_path = SEED / 'wrist-mounted.glb'
    if (sha(model_path) != SEED_SHA256 or sha(SEED / 'review.zip') != SOURCE_ZIP_SHA256 or
            source['deformation_pass'] is not True or source['all_six_patches_pass'] is not True):
        raise ValueError('Expected the sealed curl with qualified sampled contact and deformation')
    model, reference = LabClip(model_path), LabClip(PARENT / 'wrist-mounted.glb')
    fx = fixture()
    field = ElbowMaterial(reference.clip, reference.data, fx.rig.arm[:3], protected_vertices(reference, fx.rig.side))
    profile = ElbowProfile(field, reference.data['attributes']['POSITION'])
    folder = run_folder(run)
    folder.mkdir()
    motion = read(SEED / 'motion.json')
    motion['inputs'].extend([*source_pins, *(fingerprint(path) for path in (
        recipe_path, model_path, SEED / 'review.zip', Path(__file__), Path(__file__).with_name('hand_elbow_profile.py')))])
    motion['elbow_profile'] = dict(anchors_s=KEYS[1:].tolist(), fit_times_s=FIT_TIMES.tolist(),
                                   affected_welds=int(profile.solver.mobile.sum()),
                                   central_profile_welds=int(profile.central.sum()),
                                   scope='Seated full curl with fixed wrist, grip, elbow angles and torso')
    write_json(folder / 'motion.json', motion)
    motion_hash = sha(folder / 'motion.json')
    path = folder / 'wrist-mounted.glb'
    document, binary, fits, trajectory = export(model, reference, field, profile, motion_hash)
    save(path, document, binary)
    candidate = LabClip(path)
    custody = check_export(model, candidate, field)
    rows, parity, shared = audit(reference, candidate, field, fx, source['measurements'],
                                 np.asarray(motion['wrist_from_equipment']))
    held_grip = (shared == source['shared_patch_faces'] and all(
        row['equipment_pass'] and row['patch_pass'] and row['pads'] == old['pads']
        for row, old in zip(rows, source['measurements'], strict=True)))
    if not held_grip or not np.array_equal(candidate.posed(0.), candidate.posed(2.)):
        raise ValueError('The profile changed a sealed grip patch, clearance or loop endpoint')
    folds = all(row['elbow_material']['added_fold_pass'] for row in rows)
    normals = not any(row['elbow_material']['newly_opposed_faces'] for row in rows)
    strain = all(row['strain_pass'] for row in rows)
    clear = all(row['crossings_pass'] for row in rows)
    seam = check_seams(candidate, field, rows)
    between = check_between_keys(reference, candidate, field, profile.solver, rows)
    deformation = folds and normals and strain and clear and seam < POSE_TOLERANCE and between['passed']
    geometry = dict(source, glb_sha256=sha(path), motion_sha256=motion_hash, custody=custody,
                    measurements=rows, deformation_pass=deformation, contact_pass=deformation and held_grip,
                    elbow_material=dict(source['elbow_material'], added_fold_pass=folds, crossings_pass=clear,
                                        no_new_opposed_corners=normals, strain_pass=strain),
                    elbow_fold_relaxation=dict(source['elbow_fold_relaxation'], added_seam_m=seam,
                                               seam_pass=seam < POSE_TOLERANCE, between_keys=between),
                    elbow_profile=dict(motion['elbow_profile'], anchors=fits, trajectory=trajectory))
    write_json(folder / 'geometry.json', geometry)
    shutil.copytree(SEED / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(SEED / name, folder / name)
    save(folder / 'control.glb', held_document(model, 1., 'Dumbbell'), model.b)
    manifest = read(SEED / 'manifest.json')
    control, moving = manifest['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Sealed curl at peak before profile correction')
    moving.update(sha256=sha(path), name='Seated full curl with elbow profile correction',
                  notes='Sampled elbow profile study with the exact seated grip and wrist.')
    moving['animation']['geometryPassed'] = deformation
    manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', manifest)
    static, world, posed = decode_static(*load(folder / 'control.glb'))
    cases = [(control, [(0., {i: np.asarray(matrix) for i, matrix in world.items()}, posed)]), (moving, parity)]
    base = SimpleNamespace(base={'data': model.data}, eq=static.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, entry, samples, base) for entry, samples in cases]))
    print(f'{run}: folds={folds}, between keys={between["passed"]}, strain={strain}, '
          f'clear={clear}, normals={normals}, grip={held_grip}, GLB {sha(path)}. Exercise BLOCKED.', flush=True)
    return 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(build(parser.parse_args().run))
