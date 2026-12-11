"""Measure a shoulder-only corrective on the sealed full-range right curl."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import ATHLETE, VARIATION, arc_weights, read, run_folder
from athlete_curl_rep import KEY_TIMES, STATION, CurlRep, audit, check_asset
from athlete_grip_reference import (CONTACT_FIT, decode_static, fixture, held_document, skin_primitive,
                                     verify as verify_station)
from athlete_shoulder_transition import ShoulderTransition
from hand_capabilities import output_path
from hand_capabilities_validate import Clip, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges
from hand_grip_motion import parity_samples
from hand_grip_study import write_json
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load, save


PARENT = output_path('curl-full-arc-evening-003')
PARENT_RECIPE = '567d0c5d1069c5002603d2b054d4ce73a1de68d5c26cd4dfd69d43c4bace2703'
PARENT_GLB = '247ee09efa703802525a29e0a8e60270fbac29982967523f78ec933282746819'
ANCHORS = np.array((0., .5625, 1.))


def weights(times):
    phase = arc_weights(np.asarray(times, dtype=float))
    landmarks = arc_weights(ANCHORS)
    return np.column_stack([np.interp(phase, landmarks, column) for column in np.eye(len(landmarks))])


def shape_offsets(model, field, time):
    world, before = model.clip.world(time), model.posed(time)
    position = field.displacement(world)
    normal = smooth_normals(before + position, field.triangles, field.weld)
    normal -= smooth_normals(before, field.triangles, field.weld)
    # Pull both world-space offsets back through the original skin operator.
    region = field.normal_rows
    linear = skin_linear(model.data, world)[region]
    if np.linalg.svd(linear, compute_uv=False).min() < .05:
        raise ValueError('The shoulder corrective uses an ill-conditioned skin operator')
    channels = dict(POSITION=np.zeros_like(position), NORMAL=np.zeros_like(normal))
    channels['POSITION'][region] = np.linalg.solve(linear, position[region, :, None])[..., 0]
    channels['NORMAL'][region] = np.linalg.solve(linear, normal[region, :, None])[..., 0]
    return channels


def weight_sampler(document):
    animation, = document['animations']
    channel, = [row for row in animation['channels'] if row['target']['path'] == 'weights']
    return animation['samplers'][channel['sampler']]


def export(parent, field, motion_sha256):
    document, binary = deepcopy(parent.g), bytearray(parent.b)
    _, mesh, primitive = skin_primitive(document)
    for number, time in enumerate(ANCHORS):
        offsets = shape_offsets(parent, field, time)
        primitive['targets'].append({key: sparse(document, binary, delta) for key, delta in offsets.items()})
        mesh['extras']['targetNames'].append(f'ShoulderTransition{number:02d}')
    mesh['weights'].extend(weights([0.])[0].tolist())
    coefficients = np.column_stack((parent.values, weights(parent.times)))
    weight_sampler(document)['output'] = add(document, binary, coefficients.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    document['asset']['extras']['diagnostic'].update(motion_sha256=motion_sha256, public_ready=False)
    return document, binary


def check_supplement(parent, candidate, field):
    custody = preservation(candidate.data, parent.data)
    custody.update({key + '_identical': parent.g.get(key) == candidate.g.get(key)
                    for key in ('nodes', 'skins', 'scenes', 'materials', 'images', 'textures', 'samplers')})
    animation = deepcopy(candidate.g['animations'])
    weight_sampler({'animations': animation})['output'] = weight_sampler(parent.g)['output']
    custody['old_tracks_identical'] = (animation == parent.g['animations'] and np.array_equal(candidate.times, parent.times)
                                       and np.array_equal(candidate.values[:, :len(parent.targets)], parent.values))
    custody['old_bytes_identical'] = candidate.b.startswith(parent.b)
    _, _, old = skin_primitive(parent.g)
    _, _, new = skin_primitive(candidate.g)
    custody['old_targets_identical'] = new['targets'][:len(old['targets'])] == old['targets']
    if not all(custody.values()) or not np.array_equal(candidate.values[:, len(parent.targets):],
                                                       weights(parent.times).astype('<f4')):
        raise ValueError('The shoulder export changed the sealed curl or its original corrective coefficients')
    for target in new['targets'][len(old['targets']):]:
        for attribute, allowed in (('POSITION', field.mobile), ('NORMAL', field.normal_rows)):
            if np.any(accessor(candidate.g, candidate.b, target[attribute])[~allowed] != 0.):
                raise ValueError('A shoulder corrective target escaped its welded collar')
    return custody


def measure_field(parent, candidate, field, rows, reference_rows):
    """Compare the new triangles with the unchanged distal body and historical curl."""
    faces = np.union1d(field.incident_faces, field.mixed_faces)
    tri, weld = field.triangles, field.weld
    strain = prepare_deformation(field.rest, tri[faces], np.ones(len(field.rest), dtype=bool))
    hinges = fold_edges(SimpleNamespace(tri=tri, weld=weld), field.mobile)
    shoulder_faces = set(faces.tolist())
    measurements = []
    for row, reference in zip(rows, reference_rows, strict=True):
        time = row['time_s']
        if time != reference['time_s'] or row['pads'] != reference['pads']:
            raise ValueError('The archived right grip witnesses did not survive the shoulder change')
        before, after = parent.posed(time), candidate.posed(time)
        if not np.array_equal(before[~field.mobile], after[~field.mobile]):
            raise ValueError('Corrected positions changed outside the shoulder collar')
        delta = after - before
        folds = fold_angles(after, tri, hinges) - fold_angles(before, tri, hinges)
        worst = int(np.argmax(folds))
        inherited = {tuple(sorted(pair)) for pair in reference['body_crossings']['proper']}
        actual = {tuple(sorted(pair)) for pair in row['body_crossings']['proper']}
        shoulder_crossings = [list(pair) for pair in sorted(actual) if shoulder_faces.intersection(pair)]
        detail = dict(time_s=time, strain_before=measure_deformation(before, strain),
                      strain=measure_deformation(after, strain), crossing_pairs=shoulder_crossings,
                      new_body_pairs=[list(pair) for pair in sorted(actual - inherited)],
                      retained_body_pairs=len(actual & inherited), maximum_displacement_m=float(np.linalg.norm(delta, axis=1).max()),
                      maximum_added_fold_deg=float(folds[worst]), fold_faces=hinges[worst].tolist(),
                      fold_increases_over_limit=int(np.sum(folds > MAX_FOLD_INCREASE_DEG)))
        # Reconstruct the unbaked reference at each evaluated angle, including holdouts.
        expected = field.displacement(parent.clip.world(time))
        detail['corrective_error_m'] = float(np.linalg.norm(delta - expected, axis=1).max())
        # The parent implements its own off-grid DQS check. This derivative measures
        # the shoulder just against its own exact reference and the decoded parent.
        row.pop('off_grid_arm_field_error_m', None)
        measurements.append(detail)
    return measurements


def build(run):
    parent_recipe = PARENT / 'recipe.json'
    verify_file(dict(path=parent_recipe.relative_to(ROOT).as_posix(), sha256=PARENT_RECIPE), ROOT)
    recipe = read(parent_recipe)
    verify_recipe(recipe, VARIATION)
    if recipe['outputs']['glb']['sha256'] != PARENT_GLB or verify_station(STATION) != 0:
        raise ValueError('Expected the sealed full curl and registered hold')
    parent_path = ROOT / recipe['outputs']['glb']['path']
    parent = LabClip(parent_path)
    motion = read(ROOT / recipe['motion']['source']['path'])
    for item in motion['inputs']:
        verify_file(item, ROOT)
    fx = fixture()
    held, _, points = decode_static(*load(STATION / 'supinated.glb'))
    fit = read(STATION / CONTACT_FIT)['holds']['supinated']['fit']
    study = CurlRep(fx, held, points, Clip(*load(ATHLETE)), fit)
    check_asset(parent, study, fx)
    field = ShoulderTransition(parent.clip, parent.data, fx.rig.side)
    study.affected |= field.mobile
    folder = run_folder(run)
    folder.mkdir()
    sources = [parent_recipe, parent_path, ROOT / recipe['motion']['source']['path'], Path(__file__),
               ROOT / 'studio/athlete_shoulder_transition.py', ROOT / 'studio/hand_elbow_held_reference.py']
    motion['inputs'].extend(fingerprint(path) for path in sources)
    motion['shoulder_transition'] = dict(field.details, frozen_times_s=ANCHORS.tolist(),
                                         phase=arc_weights(ANCHORS).tolist())
    write_json(folder / 'motion.json', motion)
    motion_sha = sha(folder / 'motion.json')
    path = folder / 'wrist-mounted.glb'
    save(path, *export(parent, field, motion_sha))
    candidate = LabClip(path)
    custody = check_supplement(parent, candidate, field)
    rows, parity, shared = audit(candidate, study, fx, fit['expected_patch_faces'])
    old = read(ROOT / recipe['equipment_contact']['evidence']['geometry']['path'])
    shoulder = measure_field(parent, candidate, field, rows, old['measurements'])
    if (shared != old['shared_patch_faces'] or not all(row['patch_pass'] and row['equipment_pass'] for row in rows)):
        raise ValueError('The sealed grip or equipment clearance no longer passes')
    strain_pass = all(item['strain']['passed'] for item in shoulder)
    crossing_pass = all(not item['crossing_pairs'] and not item['new_body_pairs'] for item in shoulder)
    fold_pass = all(item['fold_increases_over_limit'] == 0 for item in shoulder)
    report = dict(old, custody=custody, glb_sha256=sha(path), motion_sha256=motion_sha,
                  shoulder_transition=dict(strain_pass=strain_pass, crossing_pass=crossing_pass,
                                           fold_pass=fold_pass, fold_limit_deg=MAX_FOLD_INCREASE_DEG,
                                           measurements=shoulder), measurements=rows)
    write_json(folder / 'geometry.json', report)
    shutil.copytree(PARENT / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(PARENT / name, folder / name)
    control_doc = held_document(parent, 1., 'Dumbbell')
    save(folder / 'control.glb', control_doc, parent.b)
    manifest = read(PARENT / 'manifest.json')
    control, moving = manifest['cases']
    control.update(sha256=sha(folder / 'control.glb'), name='Earlier full-range curl at peak',
                   notes='Peak of the archived full-range curl before local shoulder correction.')
    moving.update(sha256=sha(path), name='Full-range curl with shoulder transition',
                  notes='Shoulder deformation diagnostic with the seated right grip. Review the measured elbow and collar gates.')
    manifest['geometry_sha256'] = sha(folder / 'geometry.json')
    write_json(folder / 'manifest.json', manifest)
    frozen, world, points = decode_static(*load(folder / 'control.glb'))
    samples = [(0., {i: np.asarray(m) for i, m in world.items()}, points)]
    base = SimpleNamespace(base={'data': parent.data}, eq=frozen.by_name['Dumbbell'], equipment_faces=fx.shaft.faces)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=[
        parity_samples(folder, control, samples, base), parity_samples(folder, moving, parity, base)]))
    print(f'{run}: {len(shoulder)} samples; shoulder strain={strain_pass}, crossings={crossing_pass}, '
          f'fold={fold_pass}. Six grip patches retained. Full exercise BLOCKED.', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    return build(parser.parse_args().run)


if __name__ == '__main__':
    raise SystemExit(main())
