"""Export and measure a bind-neutral shoulder-to-elbow support skin on the sealed hold."""

import argparse
from copy import deepcopy
from pathlib import Path
import shutil

import numpy as np
from scipy.spatial.transform import Rotation

from hand_arm_lattice import limit_bending, pose_lattice, proper_rotation
from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data, frame, static_morphed_body
from hand_coupled_grip_ik import skinned_mesh
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_calibration import measure
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges, held_gate
from hand_elbow_surface import PRIOR, SurfaceField, as_set, paired_gaps, read
from hand_elbow_surface_trial import hits
from hand_grip_motion import PARITY_LIMIT_M, parity_samples
from hand_grip_transport import deformation_witnesses
from hand_index_feasibility import write_json
from hand_lab_export import add
from hand_upper_limb_reference import interval_crossings, probe_pairs, support
from hand_upper_limb_support import CHECKPOINT, JOINT_SHA, ROW_SHA, WITNESS_SHA, load_checkpoint
from heatsy_gltf import save


def set_local(node, parent, world):
    local = np.linalg.solve(parent, world)
    scale = np.linalg.norm(local[:3, :3], axis=0)
    node.update(translation=local[:3, 3].tolist(), scale=scale.tolist(),
                rotation=Rotation.from_matrix(proper_rotation(local[:3, :3] / scale)).as_quat().tolist())


def bind_control(case, folder):
    data = case['data']
    doc = deepcopy(case['g'])
    world = dict(case['world'])
    world.update(zip(data['joints'], np.linalg.inv(data['ibm'].astype(float))))
    for node in data['joints']:
        set_local(doc['nodes'][node], world[case['clip'].parent[node]], world[node])
    # Carry the same rigid wrist-to-equipment offset through the neutral pose.
    wrist, dumbbell = (case['clip'].by_name[n] for n in ('wrist.L', 'Dumbbell'))
    set_local(doc['nodes'][dumbbell], np.eye(4),
              world[wrist] @ np.linalg.solve(case['world'][wrist], case['world'][dumbbell]))
    mesh = skinned_mesh(doc)
    mesh['weights'] = [0.] * len(mesh['weights'])
    save(folder/'source-bind.glb', doc, case['b'])
    return case_data(folder/'source-bind.glb')


def export(case, path, mobile, lattice, neutral):
    anchors, rotations, centers, slots, weights, _ = lattice
    data = case['data']
    doc, binary = deepcopy(case['g']), bytearray(case['b'])
    mesh = skinned_mesh(doc)
    skin, = doc['skins']
    original = len(data['joints'])
    attrs = mesh['primitives'][0]['attributes']
    joint_ids = data['attributes']['JOINTS_0'].astype('uint16')
    masses = data['attributes']['WEIGHTS_0'].copy()
    joint_ids[mobile] = original + slots
    masses[mobile] = weights
    joint_ids[mobile[:, None] & (masses == 0)] = 0
    attrs['JOINTS_0'] = add(doc, binary, joint_ids, 'VEC4', 5123)
    attrs['WEIGHTS_0'] = add(doc, binary, masses, 'VEC4')
    inverse = np.tile(np.eye(4), (len(anchors), 1, 1))
    inverse[:, :3, 3] = -anchors
    skin['inverseBindMatrices'] = add(doc, binary, np.concatenate((data['ibm'], inverse))
                                      .transpose(0, 2, 1), 'MAT4')
    parents = [data['names'].index(n) for n in ('clavicle.L', 'upperarm02.L')]
    pivots = np.linalg.inv(data['ibm'][parents].astype(float))[:, :3, 3]
    expected_world = dict(case['world'])
    for k, anchor in enumerate(anchors):
        parent = data['joints'][parents[np.linalg.norm(pivots-anchor, axis=1).argmin()]]
        node = len(doc['nodes'])
        target = np.eye(4)
        target[:3, 3] = anchor if neutral else centers[k]
        if not neutral:
            target[:3, :3] = rotations[k]
        helper = dict(name=f'ArmLattice{k:03d}.L')
        set_local(helper, case['world'][parent], target)
        doc['nodes'].append(helper)
        doc['nodes'][parent].setdefault('children', []).append(node)
        skin['joints'].append(node)
        expected_world[node] = target
    save(path, doc, binary)
    decoded = case_data(path)
    actual = decoded['data']
    if (not decoded['b'].startswith(case['b']) or doc.get('animations')
            or skinned_mesh(decoded['g'])['primitives'][0]['targets'] !=
               skinned_mesh(case['g'])['primitives'][0]['targets']):
        raise ValueError('Static checkpoint data changed')
    np.testing.assert_array_equal(actual['ibm'][:original], data['ibm'])
    for key, array in data['attributes'].items():
        if key in ('WEIGHTS_0', 'JOINTS_0'):
            np.testing.assert_array_equal(actual['attributes'][key][~mobile], array[~mobile])
        else:
            np.testing.assert_array_equal(actual['attributes'][key], array)
    np.testing.assert_array_equal(actual['tri'], data['tri'])
    for i, world in case['world'].items():
        np.testing.assert_array_equal(decoded['world'][i], world)
    # Independent mathematical expectation before quantizing the new skin.
    expected = case['posed'].copy()
    x = static_morphed_body(case['g'], case['b'], data)['attributes']['POSITION'][mobile]
    expected[mobile] = x if neutral else np.einsum(
        'ns,nsd->nd', weights, centers[slots] + np.einsum('nsij,nsj->nsi',
                                                          rotations[slots], x[:, None]-anchors[slots]))
    error = np.linalg.norm(decoded['posed']-expected, axis=1).max()
    if error >= PARITY_LIMIT_M:
        raise ValueError(f'Export readback error {error} m')
    return decoded, expected_world, expected, float(error)


def geometry(field, source, decoded, mobile, distal, witnesses):
    p, q, tri = source['posed'], decoded['posed'], field.tri
    pairs = probe_pairs(field, q, mobile, .00075)
    raw, qualified = hits(q, tri, pairs)
    if raw.tolist() != interval_crossings(q, tri, pairs):
        raise ValueError('Independent proper intersection tests disagree')
    metrics = measure(field.study, decoded, read(PRIOR/'diagnosis.json'))
    incident = tri[mobile[tri].any(axis=1)]
    material = prepare_deformation(source['data']['attributes']['POSITION'], incident, np.ones(len(q), bool))
    local = measure_deformation(q, material)
    hinges = fold_edges(field, mobile)
    before, after = (fold_angles(points, tri, hinges) for points in (p, q))
    folds = after-before
    failures = [dict(faces=hinges[k].tolist(), before_deg=float(before[k]), after_deg=float(after[k]),
                     added_deg=float(folds[k]), touches_pins=bool((~mobile[tri[hinges[k]]]).any()))
                for k in np.flatnonzero(folds > MAX_FOLD_INCREASE_DEG)]
    # Regression faces from the sealed joint checkpoint and the previous
    # rejected reference. Test their clearance even if the broad phase culls them.
    original_pairs = np.array([r['faces'] for r in witnesses['crease_pairs']] + [[80737, 80745]])
    crossings = as_set(raw)
    gaps = paired_gaps(q, tri, original_pairs, np.array([tuple(pair) in crossings for pair in original_pairs]))
    rest = source['data']['attributes']['POSITION'].astype(float)
    edge = [24749, 65336]
    def face_area(points):
        a, b, c = points[tri[75521]]
        return np.linalg.norm(np.cross(b-a, c-a)) / 2
    prior = dict(prior_crease_pairs=original_pairs[:-1].tolist(), prior_crease_gaps_m=gaps[:-1].tolist(),
                 former_entered_pair=original_pairs[-1].tolist(), former_entered_pair_gap_m=float(gaps[-1]),
                 face_75521_area_ratio=float(face_area(q)/face_area(rest)),
                 edge_24749_65336_ratio=float(np.linalg.norm(q[edge[1]]-q[edge[0]]) /
                                              np.linalg.norm(rest[edge[1]]-rest[edge[0]])))
    _, first, inverse = np.unique(field.weld, return_index=True, return_inverse=True)
    seam = float(np.linalg.norm((q-q[first[inverse]])[mobile], axis=1).max())
    contacts = {name: r['patch_faces'] for name, r in metrics['grip']['contacts'].items()}
    np.testing.assert_array_equal(q[~mobile], p[~mobile])
    np.testing.assert_array_equal(q[distal], p[distal])
    protected = np.unique(np.concatenate(list(field.study.contact_ids.values())))
    grip = np.array_equal(q[protected], p[protected]) and contacts == witnesses['six_contact_patches']
    return dict(geometry=metrics, tested_pairs=len(pairs), raw=raw.tolist(), above_margin=qualified.tolist(),
                torso_raw=int(field.torso_face[raw].any(axis=1).sum()), incident_triangles=len(incident),
                local=local, local_witnesses=deformation_witnesses(q, material),
                wider_witnesses=deformation_witnesses(q, field.boundary), seam_m=seam,
                max_added_fold_deg=float(folds.max()), fold_faces=hinges[folds.argmax()].tolist(),
                fold_limit_deg=MAX_FOLD_INCREASE_DEG, checked_hinges=len(hinges), fold_failures=failures,
                previous_witnesses=prior,
                identical_grip=bool(grip), distal_pinned_vertices=int(distal.sum()),
                geometry_pass=held_gate(raw, metrics, local, grip, seam, folds.max()))


def run(run_name, strain_only=False, axillary=False):
    source, _, witnesses = load_checkpoint()
    folder = output_path(run_name)
    folder.mkdir()
    for name in ('ATTRIBUTION.md', 'licenses'):
        src = CHECKPOINT/name
        (shutil.copytree if src.is_dir() else shutil.copyfile)(src, folder/name)
    field = SurfaceField()
    index, _, distal = support(field, source, witnesses)
    mobile = index >= 0
    if axillary:
        from hand_axillary_support import refit_axilla
        lattice, bending = refit_axilla(source, field, mobile)
    else:
        lattice = pose_lattice(source, field, mobile)
        bending = None
        if not strain_only:
            lattice, bending = limit_bending(source, field, mobile, lattice)
    anchors, rotations, centers, slots, weights, spacing = lattice
    mapping = folder/'support-map.npz'
    np.savez_compressed(mapping, vertices=np.flatnonzero(mobile), bind_m=anchors, held_m=centers,
                        held_rotations=rotations, support_slots=slots, weights=weights)
    reference = bind_control(source, folder)
    bind, bind_world, _, bind_error = export(reference, folder/'bind.glb', mobile, lattice, True)
    bind_difference = float(np.linalg.norm(bind['posed']-reference['posed'], axis=1).max())
    ideal_difference = float(np.linalg.norm(bind['posed']-source['data']['attributes']['POSITION'], axis=1).max())
    if max(bind_difference, ideal_difference) >= PARITY_LIMIT_M:
        raise ValueError('Neutral support skin changed original bind anatomy')
    held, held_world, expected, error = export(source, folder/'held.glb', mobile, lattice, False)
    np.save(folder/'held-world-m.npy', held['posed'], allow_pickle=False)
    results = geometry(field, source, held, mobile, distal, witnesses)
    if axillary:
        from hand_axillary_support import decoded_parent_turn
        results['parent_turn'] = decoded_parent_turn(field, mobile, held)
        results['geometry_pass'] = results['geometry_pass'] and results['parent_turn']['failures'] == 0
    manifest = read(CHECKPOINT/'manifest.json')
    template, = manifest['cases']
    manifest['cases'] = []
    samples = []
    for ident, filename, case, world, points in [('control', 'held.glb', held, held_world, expected),
                                                ('bind', 'bind.glb', bind, bind_world, reference['posed'])]:
        hand = frame(case)
        entry = dict(template, id=ident, glb=filename, sha256=digest(folder/filename), handFrame=hand,
                     name='Experimental lattice hold' if ident=='control' else 'Neutral lattice bind',
                     notes='Static rig diagnostic. Human movement, anatomy and release review pending.')
        if ident == 'bind':
            shift = np.array(hand['origin']) - template['handFrame']['origin']
            for key in ('contextFocus', 'wristFocus', 'focus', 'fingerFocus'):
                entry[key] = (shift+entry[key]).tolist()
        manifest['cases'].append(entry)
        parity = parity_samples(folder, entry, [(0., world, points)], field.study.grip)
        parity['samples'][0]['joints'].update({case['g']['nodes'][node]['name']: world[node][:3, 3].tolist()
                                              for node in case['data']['joints'][len(source['data']['joints']):]})
        samples.append(parity)
    write_json(folder/'manifest.json', manifest)
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(folder/'manifest.json'), cases=samples))
    report = dict(checkpoint_sha256=JOINT_SHA, measurement_sha256=ROW_SHA, witnesses_sha256=WITNESS_SHA,
                  lattice_sha256=digest(Path(__file__).with_name('hand_arm_lattice.py')),
                  builder_sha256=digest(Path(__file__)), map_sha256=digest(mapping), spacing_m=spacing,
                  helpers=len(anchors), rebound_vertices=int(mobile.sum()), rebound_welds=len(np.unique(field.weld[mobile])),
                  original_joints=len(source['data']['joints']), bind_error_m=bind_error,
                  bind_vs_original_m=bind_difference, bind_vs_position_m=ideal_difference,
                  held_decode_error_m=error, assets={n:digest(folder/n) for n in
                  ('source-bind.glb','bind.glb','held.glb','held-world-m.npy')},
                  animation_count=0, bending=bending, human_review='pending', **results)
    write_json(folder/'geometry.json', report)
    print('Lattice helpers:', len(anchors), 'neutral difference (m):', bind_difference,
          'raw crossings:', len(results['raw']), 'whole arm:', results['geometry']['swivel_boundary'],
          'added fold:', results['max_added_fold_deg'], flush=True)
    return results['geometry_pass']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, help='Fresh isolated output directory name')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--strain-only', action='store_true', help='Reproduce the initial lattice without bending constraints')
    mode.add_argument('--axillary', action='store_true', help='Refit local skin weights on the pinned 290-joint lattice')
    args = parser.parse_args()
    raise SystemExit(0 if run(args.run, args.strain_only, args.axillary) else 2)
