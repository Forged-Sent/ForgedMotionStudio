"""Build the next scoped grip candidate on the sealed right-arm lift and return."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file, verify_recipe
from athlete_curl_diagnostic import (
    PARITY_TIMES, POSE_TOLERANCE, VARIATION, contact_summary, read, run_folder, seal, setup,
)
from athlete_curl_ring import static_control
from hand_capabilities_validate import Clip, preservation, sha
from hand_contact_alignment import static_morphed_body
from hand_grip_motion import parity_samples
from hand_grip_study import PARTS, SkinRegions, write_json
from hand_hinge_skin import bake_hinge_surface
from hand_index_feasibility import pad_witness
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_loaded_pad import held_pad
from hand_skin_support import HandSkinSupport
from hand_thumb_contact import check_contacts
from head_support_validate import convex_components, equipment_triangles
from heatsy_gltf import save


PARENT = run_folder('curl-elbow-morning-verify')
RECIPE_SHA = '01d1d93ed3f803e5d7c38390d27222b0999a6872be54210afc5da374af8f0f16'
# Measured held fit for this right MPFB wrist, fixed shaft, and elbow clip.
INDEX_DEGREES = (27.08785474195198, 44.53032443789322, 32.044512798798706)


def skin_mesh(document):
    node, = [entry for entry in document['nodes'] if 'skin' in entry]
    return document['meshes'][node['mesh']]


def fixed_target(source, rotations, world, before, after, support):
    """Append one full-strength shape to the original morph and skeletal tracks."""
    document = deepcopy(source.g)
    for node, rotation in rotations.items():
        if node in source.clip.tracks:
            raise ValueError('A fixed held pad cannot replace a moving digit')
        document['nodes'][node]['rotation'] = rotation.tolist()

    mesh = skin_mesh(document)
    primitive, = mesh['primitives']
    labels = mesh['extras']['targetNames'].copy()
    targets = primitive.pop('targets')
    weights = mesh.pop('weights')
    if len(targets) != len(labels) or len(targets) != len(weights) or not np.array_equal(weights, source.values[0]):
        raise ValueError('Expected the same parent mesh at the default pose and the first key')
    document, binary, bake = bake_hinge_surface(document, source.b, source.data, world, before, after, support)
    mesh = skin_mesh(document)
    primitive, = mesh['primitives']
    primitive['targets'] = targets + primitive['targets']
    mesh['weights'] = weights + [1.]
    mesh['extras']['targetNames'] = labels + ['HeldIndexPadSupport']
    animation, = document['animations']
    channel, = [ch for ch in animation['channels'] if ch['target']['path'] == 'weights']
    sampler = animation['samplers'][channel['sampler']]
    values = np.column_stack((source.values, np.ones(len(source.times))))
    sampler['output'] = add(document, binary, values.ravel(), 'SCALAR')
    document['buffers'][0]['byteLength'] = len(binary)
    return document, binary, bake


def audit(candidate, source, support, regions, parts, half, required, times, geometry):
    """Read back each sampled pose against decoded shaft and head triangles."""
    clip = candidate.clip
    tool = clip.by_name['Dumbbell']
    wrist = clip.by_name[regions.rig.wrist]
    chain = [clip.by_name[name] for name in regions.rig.chains['index']]
    if (clip.parent[tool] != wrist or len(candidate.targets) != len(source.targets) + 1 or
            not np.array_equal(candidate.targets[:-1], source.targets) or
            not np.array_equal(candidate.times, source.times) or
            not np.array_equal(candidate.values[:, :-1], source.values) or
            np.any(candidate.values[:, -1] != 1.)):
        raise ValueError('The held pad changed the wrist mount or an inherited shape')
    equipment = equipment_triangles(candidate.g, candidate.b)
    np.testing.assert_array_equal(equipment, equipment_triangles(source.g, source.b))
    shaft = parts[1]['triangles']
    triangle_ids = {triangle.tobytes(): i for i, triangle in enumerate(equipment)}
    shaft_ids = [triangle_ids[face.tobytes()] for face in shaft]
    attrs = candidate.data['attributes']
    slots = np.asarray(candidate.data['joints'])[attrs['JOINTS_0']]
    driven = (np.isin(slots, chain) & (attrs['WEIGHTS_0'] > 0.)).any(axis=1)
    corrected = np.any(candidate.targets[-1] != 0., axis=1)
    if not corrected.any() or np.any(corrected & ~driven):
        raise ValueError('The corrective exceeds its digit influence')
    fixed_nodes = set(range(len(clip.nodes))) - set(chain)
    if clip.tracks != source.clip.tracks or clip.duration != source.clip.duration:
        raise ValueError('The held digit changed an animation track')

    relative = np.linalg.solve(np.asarray(clip.world(0.)[wrist]), clip.world(0.)[tool])
    rows, parity, cached = [], [], {}
    for time in times:
        reference = source.clip.world(time)
        output = clip.world(time)
        points = candidate.posed(time)
        baseline = source.posed(time)
        if any(output[node] != reference[node] for node in fixed_nodes) or not np.array_equal(points[~driven], baseline[~driven]):
            raise ValueError('The held pad changed an unrelated body transform or surface')
        mount = np.asarray(output[tool])
        mount_error = float(abs(np.asarray(output[wrist]) @ relative - mount).max())
        delta = points - baseline
        seam = float(np.linalg.norm(delta - delta[support.first][support.weld], axis=1).max())
        if mount_error >= POSE_TOLERANCE or seam >= POSE_TOLERANCE:
            raise ValueError('Held pad transport broke a seam or the rigid wrist mount')
        # Symmetric lift and return poses share the same transforms and weights.
        key = (tuple(clip.local(node, time) for node in clip.tracks),
               tuple(np.interp(time, candidate.times, values) for values in candidate.values.T))
        if key not in cached:
            result = check_contacts(points, regions, mount, parts, half, required, driven)
            if not result['thumb_refinement_pass'] or not result['pads']['index']['passed']:
                raise ValueError(f'Exported index pad lost acceptance at {time}: {result["checks"]}')
            if not set(required['index']).issubset(result['pads']['index']['patch_faces']):
                raise ValueError(f'Exported index pad lost an original face at {time}')
            local = (points - mount[:3, 3]) @ mount[:3, :3]
            witness = {name: pad_witness(local, support.tri, regions.pads[name], shaft, shaft_ids)
                       for name in ('index', 'middle')}
            head_gaps = {name: result['equipment'][name]['shaft_or_head_surface_gap_m']
                         for name in (PARTS[0], PARTS[-1])}
            if min(head_gaps.values()) <= 0.:
                raise ValueError(f'Exported dumbbell head lost clearance at {time}')
            cached[key] = dict(contact=contact_summary(result), witnesses=witness, head_gaps_m=head_gaps,
                               solid_entry_faces={name: result['equipment'][name]['entering_face_ids']
                                                  for name in PARTS},
                               index_worst_patch_gap_m=result['pads']['index']['patch_maximum_m'],
                               index_pad_area_m2=result['pads']['index']['patch_area_m2'])
        rows.append(dict(time_s=time, dumbbell_m=mount[:3, 3].tolist(), mount_matrix_max_error=mount_error,
                         maximum_added_seam_m=seam, **cached[key]))
        if time in PARITY_TIMES:
            parity.append((time, {i: np.asarray(m) for i, m in output.items()}, points))
    if not np.array_equal(candidate.posed(0.), candidate.posed(clip.duration)):
        raise ValueError('The new pad changed the loop endpoint')
    return dict(**{name: geometry[name] for name in ('start_flexion_deg', 'peak_flexion_deg', 'peak_excursion_m')},
                samples=len(rows), exact_geometry_evaluations=len(cached),
                deformation_pass=True, contact_pass=False, five_contacts_pass=True, wrist_mount_pass=True,
                status='BLOCKED', fixed_body=True, loop_equal=True, measurements=rows,
                movement='pending', appearance='pending', public_ready=False), parity


def build(run):
    folder = run_folder(run)
    recipe_path = PARENT / 'recipe.json'
    if sha(recipe_path) != RECIPE_SHA:
        raise ValueError('Expected the sealed expanded curl revision')
    recipe = read(recipe_path)
    verify_recipe(recipe, VARIATION)
    motion = read(PARENT / 'motion.json')
    for item in motion['inputs']:
        verify_file(item, ROOT)
    guide = setup()
    parent_geometry = read(PARENT / 'geometry.json')
    if parent_geometry['four_contacts_pass'] is not True or parent_geometry['deformation_pass'] is not True:
        raise ValueError('The starting four contacts and elbow geometry did not qualify')
    source_path = PARENT / 'wrist-mounted.glb'
    source = LabClip(source_path)
    if not np.array_equal(equipment_triangles(source.g, source.b), guide.geometry):
        raise ValueError('The exposed shaft and head geometry differ from the calibrated implement')
    held = Clip(static_control(source.clip, 0.), source.b)
    skin = static_morphed_body(held.gltf, held.blob, source.data)
    support = HandSkinSupport(guide.source, source.data)
    regions = SkinRegions(source.data, guide.rig)
    parts = sorted(convex_components(guide.geometry), key=lambda part: part['center'][0])
    half = guide.grip_pose['placement']['exposed_half_m']
    required = motion['ring_contact']['patch_faces']
    rotations, world, before, after, proof = held_pad(
        held, skin, regions, support, 'Dumbbell', parts, half, required, 'index', INDEX_DEGREES)
    required = {**required, 'index': proof['pad']['patch_faces']}
    document, binary, bake = fixed_target(source, rotations, world, before, after, support)
    folder.mkdir(exist_ok=False)
    shutil.copytree(PARENT / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'rig-calibration.json'):
        shutil.copyfile(PARENT / name, folder / name)
    motion.update(scope='Expanded right-arm diagnostic with five measured shaft patches',
                  loaded_index=dict(flexion_deg=INDEX_DEGREES, joints=guide.rig.chains['index'],
                                    pose_scope='fixed wrist-relative hold', skin=bake, **proof))
    motion['inputs'] += [fingerprint(path) for path in (
        Path(__file__), ROOT / 'studio/hand_loaded_pad.py', recipe_path, source_path, PARENT / 'geometry.json')]
    motion_file = folder / 'motion.json'
    write_json(motion_file, motion)
    document['asset']['extras']['diagnostic']['motion_sha256'] = sha(motion_file)
    path = folder / 'wrist-mounted.glb'
    save(path, document, binary)
    candidate = LabClip(path)
    custody = preservation(candidate.data, source.data)
    pose_error = float(np.linalg.norm(candidate.posed(0.) - after, axis=1).max())
    if pose_error >= POSE_TOLERANCE:
        raise ValueError('The fixed corrective changed at export')
    times = sorted({row['time_s'] for row in parent_geometry['measurements']} |
                   {i / 29. for i in range(1, 58, 2)})
    geometry, parity = audit(candidate, source, support, regions, parts, half, required, times, parent_geometry)
    geometry_file = folder / 'geometry.json'
    write_json(geometry_file, dict(schema='fms-wrist-mounted-dumbbell-geometry/1', variation=VARIATION,
                                   glb_sha256=sha(path), motion_sha256=sha(motion_file), custody=custody,
                                   preserved_faces=required, held_export_error_m=pose_error, **geometry))

    control_path = folder / 'control.glb'
    frame = static_control(source.clip, 1.)
    skin_mesh(frame)['weights'] = [float(np.interp(1., source.times, col)) for col in source.values.T]
    save(control_path, frame, source.b)
    manifest = read(PARENT / 'manifest.json')
    control, review = manifest['cases']
    control.update(sha256=sha(control_path), name='Prior four-contact peak',
                   notes='The archived peak with the earlier index and middle pose.')
    review.update(sha256=sha(path), name='Right lift with the seated index pad',
                  notes='Five shaft patches measured. The middle finger and full curl remain blocked.')
    manifest['geometry_sha256'] = sha(geometry_file)
    manifest_path = folder / 'manifest.json'
    write_json(manifest_path, manifest)
    cases = ((control, [(0., {i: np.asarray(m) for i, m in source.clip.world(1.).items()}, source.posed(1.))]),
             (review, parity))
    study = SimpleNamespace(base={'data': source.data}, eq=source.clip.by_name['Dumbbell'],
                            equipment_faces=guide.geometry)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(manifest_path), cases=[
        parity_samples(folder, entry, frames, study) for entry, frames in cases]))
    print(f'{run}: {len(times)} probes, five persistent shaft patches; full curl BLOCKED', flush=True)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--seal', action='store_true')
    args = parser.parse_args()
    if not args.seal:
        return build(args.run)
    folder = run_folder(args.run)
    geometry = read(folder / 'geometry.json')
    if (read(folder / 'manifest.json')['geometry_sha256'] != sha(folder / 'geometry.json') or
            geometry['five_contacts_pass'] is not True or geometry['deformation_pass'] is not True):
        raise ValueError('The five-contact geometry evidence did not verify')
    return seal(args.run)


if __name__ == '__main__':
    raise SystemExit(main())
