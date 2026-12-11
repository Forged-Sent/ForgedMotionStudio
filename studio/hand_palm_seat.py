"""Seat one measured palm patch on a frozen grip using an offline skin field."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
import shutil

import numpy as np

from animation_recipe import fingerprint
from athlete_grip_reference import (CASE_IDS, CONTACT_FIT, POSITION_TOLERANCE, capture_case, clear_targets,
                                     decode_static, fixture, read, skin_primitive, verify, verify_hold)
from hand_capabilities import output_path
from hand_capabilities_validate import body, sha
from hand_grip_study import write_json
from hand_hinge_skin import bake_hinge_surface
from hand_loaded_pad import distance_from, full_welds, smooth01
from hand_mounted_grip import fixed_shape
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load


PALM_GAP_M = .0008
SUPPORT_RADIUS_M = .015
MAX_TRAVEL_M = .001


def seat_palm(points, equipment, support, regions, shaft, measured):
    """Move a bounded geodesic neighborhood along the exact shaft witness normal."""
    pads = measured['pads']
    wrist = support.sides[regions.rig.side]
    witness = pads['palm']['lateral_witness']
    travel = witness['gap_m'] - PALM_GAP_M
    if (not pads['palm']['passed'] or witness['hand_face_index'] not in pads['palm']['patch_faces'] or
            not 0. < travel <= MAX_TRAVEL_M or witness['normal_dot'] > -.5):
        raise ValueError('Expected a qualified opposed palm witness within the seating range')
    origin = support.tri[witness['hand_face_index']]
    dist = distance_from(support, origin, SUPPORT_RADIUS_M)
    selected = full_welds(support, wrist.surface & (dist < SUPPORT_RADIUS_M))
    pinned = np.unique(support.tri[np.concatenate([pad['patch_faces'] for name, pad in pads.items() if name != 'palm'])])
    if not selected[origin].all() or selected[pinned].any():
        raise ValueError('Palm seating reaches a retained digit or leaves the calibrated wrist')
    direction = equipment[:3, :3] @ (-np.asarray(witness['equipment_normal']))
    blend = smooth01(1. - dist[selected] / SUPPORT_RADIUS_M)
    target = points.copy()
    target[selected] += travel * blend[:, None] * direction
    retained = {name: pad['patch_faces'] for name, pad in pads.items()}
    exact = shaft.inspect(target, regions, equipment, retained, selected)
    gap = exact['pads']['palm']['lateral_witness']['gap_m']
    if not exact['contact_pass'] or not 0. < gap <= PALM_GAP_M + 1e-6:
        raise ValueError('The palm support failed clearance, pad retention or deformation')
    return target, selected, dict(witness=witness, travel_m=travel, support_radius_m=SUPPORT_RADIUS_M,
                                  affected_vertices=int(selected.sum()), measured_palm_gap_m=gap)


def combine_shape(held, skin, world, before, after, support):
    """Keep the original locked pose and bake the palm delta into its support."""
    original = fixed_shape(held)
    document = deepcopy(held.gltf)
    names = skin_primitive(document)[1]['extras']['targetNames'].copy()
    clear_targets(document)
    document, binary, stats = bake_hinge_surface(document, held.blob, skin, world, before, after, support)
    _, mesh, primitive = skin_primitive(document)
    added, = primitive['targets']
    primitive['targets'] = [{name: sparse(document, binary, array + accessor(document, binary, added[name]))
                             for name, array in original.items()}]
    mesh['extras']['targetNames'] = names
    document['buffers'][0]['byteLength'] = len(binary)
    return document, binary, stats


def build(source, folder):
    if verify(source) != 0:
        raise ValueError('Expected a sealed grip with two passing holds')
    fx = fixture()
    geometry, manifest = (read(source / name) for name in (CONTACT_FIT, 'manifest.json'))
    if tuple(row['id'] for row in manifest['cases']) != CASE_IDS:
        raise ValueError('Unexpected source control/hold pairs')
    folder.mkdir()
    shutil.copytree(source / 'licenses', folder / 'licenses')
    for name in ('ATTRIBUTION.md', 'solver-input.json', 'solver-output.json', 'motion.json',
                 'rig-calibration.json', 'poses.json'):
        shutil.copyfile(source / name, folder / name)
    samples = []
    for i in range(0, len(CASE_IDS), 2):
        control, existing = manifest['cases'][i:i+2]
        name = existing['id']
        entry = geometry['holds'][name]
        control_asset, _, control_points = decode_static(*load(source / control['glb']))
        control_case, row = capture_case(folder, control['id'], control['name'], control['preset'],
                                         control_asset.gltf, control_asset.blob, fx, control_points)
        manifest['cases'][i] = control_case
        samples.append(row)
        held_file = source / existing['glb']
        held, world, points = decode_static(*load(held_file))
        equipment = np.asarray(world[held.by_name['Dumbbell']])
        target, selected, seat = seat_palm(points, equipment, fx.support, fx.regions, fx.shaft, entry['exact']['measure'])
        skin = body(held.gltf, held.blob)
        document, blob, bake = combine_shape(held, skin, world, points, target, fx.support)
        document['asset']['extras']['registered_grip']['palm_support'] = fingerprint(held_file)
        row, parity = capture_case(folder, name, name.capitalize() + ' hold with seated palm', existing['preset'],
                                   document, blob, fx, target)
        manifest['cases'][i+1] = row
        samples.append(parity)
        entry['fit']['palm_seating'] = dict(**seat, bake=bake, primary_hold=fingerprint(held_file))
        active = selected | (np.linalg.norm(target - control_points, axis=1) > 1e-9)
        result = verify_hold(control_asset, load(folder / row['glb']), fx, target, active, entry['fit'])
        if not result['contact_pass'] or result['measure']['pads']['palm']['lateral_witness']['gap_m'] > PALM_GAP_M + 1e-6:
            raise ValueError('Palm seating did not survive exact GLB readback')
        if np.linalg.norm(target[~selected] - points[~selected], axis=1).max() >= POSITION_TOLERANCE:
            raise ValueError('Palm support changed the held digits')
        entry.update(glb_sha256=row['sha256'], control_sha256=control_case['sha256'], exact=result)
        print(name, 'PASS', result['measure']['pads']['palm']['lateral_witness']['gap_m'] * 1000., 'mm', flush=True)
    for file in (Path(__file__), source / CONTACT_FIT, source / 'manifest.json', source / 'validation.json',
                 source / 'neutral.glb', source / 'supinated.glb'):
        record = fingerprint(file)
        geometry['sources'][record['path']] = record
    manifest['inputs'] = list(geometry['sources'].values())
    manifest['scope'] = 'Two static right-hand holds with bounded palm support'
    write_json(folder / CONTACT_FIT, geometry)
    manifest['measure_sha256'] = sha(folder / CONTACT_FIT)
    write_json(folder / 'manifest.json', manifest)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=sha(folder / 'manifest.json'), cases=samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('run')
    args = parser.parse_args()
    if not all(re.fullmatch(r'registered-grip-[a-z0-9]+(?:-[a-z0-9]+)*', run) for run in (args.source, args.run)):
        parser.error('Expected registered-grip-* run names')
    build(output_path(args.source), output_path(args.run))


if __name__ == '__main__':
    main()
