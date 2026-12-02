"""Create an isolated, camera-matched comparison with the preserved MPFB hand."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from hand_capabilities_validate import LANE, POSITION_TOLERANCE_M, sha
from hand_collision_candidates import grouped_pairs
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_lab_validate import LabClip, self_crossings
from hand_palm_closure import distribution, write_new
from head_support_validate import nearest_surface
from heatsy_gltf import accessor, load, save
from libhand_fist_source import CACHE, REVISION, ROOT


BASE = LANE / 'deform-opposition-close-cycle-02'
BASE_MANIFEST = '69433ea8055f70cade4d9b4c69f2e8647f9af62d65e600395b16427f785250cd'
BASE_GLB = '2942b3d395bce596edfc784894841725c5ce7301017f3d43619122631537ce31'
BASE_DENSE = '64360fea793c19d34180eb7ca00184b017eaf5714b5c4af1d17119b6592b4b79'
BLENDER = ROOT / 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
PHASES = {'open': (0., 'Open'), 'relaxed': (0., 'Relaxed control'),
          'half': (1.6, 'Half closure'), 'closed': (3., 'Full fist')}
DIGITS = {'thumb': 5, 'index': 4, 'middle': 3, 'ring': 2, 'little': 1}


def pinned_baseline():
    paths = {BASE / 'manifest.json': BASE_MANIFEST, BASE / 'cycle-native.glb': BASE_GLB,
             BASE / 'opposition-dense.json': BASE_DENSE}
    if any(sha(path) != digest for path, digest in paths.items()):
        raise ValueError('The preserved MPFB checkpoint files must match the reviewed identities')
    manifest = json.loads((BASE / 'manifest.json').read_bytes())
    row = next(row for row in manifest['cases'] if row['id'] == 'cycle-native')
    dense = json.loads((BASE / 'opposition-dense.json').read_bytes())
    if row['sha256'] != BASE_GLB or not dense['passed'] or dense['samples'] != 5761:
        raise ValueError('The MPFB reference requires the passing dense comparison result')
    return row, dense


def export_static(path, xyz, normals, faces, pose):
    """Write the exact evaluated surface, retaining source triangle order."""
    if path.exists():
        raise FileExistsError(path)
    xyz = np.asarray(xyz, dtype='<f4')
    normals = np.asarray(normals, dtype='<f4')
    indices = np.asarray(faces, dtype='<u4').reshape(-1)
    if (xyz.shape != normals.shape or not np.isfinite(xyz).all() or not np.isfinite(normals).all()
            or np.any(indices >= len(xyz))):
        raise ValueError('Invalid static comparison surface')
    document = dict(asset=dict(version='2.0', generator='Forged Motion Studio hand comparison',
                               copyright='LibHand model by Marin Saric, CC BY 3.0 Unported',
                               extras=dict(source_revision=REVISION, pose=pose)),
                    scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name='LibHand')])
    document['meshes'] = [dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), indices=2)])]
    document['bufferViews'] = []
    document['accessors'] = []
    offset, arrays = 0, (xyz, normals, indices)
    for index, (array, component, kind, target) in enumerate(zip(
            arrays, (5126, 5126, 5125), ('VEC3', 'VEC3', 'SCALAR'), (34962, 34962, 34963))):
        document['bufferViews'].append(dict(buffer=0, byteOffset=offset, byteLength=array.nbytes, target=target))
        document['accessors'].append(dict(bufferView=index, componentType=component, count=len(array), type=kind))
        offset += array.nbytes
    document['accessors'][0].update(min=xyz.min(0).tolist(), max=xyz.max(0).tolist())
    save(path, document, b''.join(array.tobytes() for array in arrays))


def static_geometry(path, faces, expected_points, expected_normals):
    document, binary = load(path)
    if 'skins' in document or 'animations' in document or len(document['meshes']) != 1:
        raise ValueError('Expected one static evaluated hand')
    (primitive,) = document['meshes'][0]['primitives']
    xyz = accessor(document, binary, primitive['attributes']['POSITION'])
    normals = accessor(document, binary, primitive['attributes']['NORMAL'])
    np.testing.assert_array_equal(accessor(document, binary, primitive['indices']).reshape(-1, 3), faces)
    error = float(np.linalg.norm(xyz - expected_points, axis=1).max())
    normal_error = float(np.linalg.norm(normals - expected_normals, axis=1).max())
    if error >= POSITION_TOLERANCE_M or normal_error >= 1e-5:
        raise ValueError('The GLB differs from the native surface')
    return xyz, dict(position_error_m=error, normal_error=normal_error, topology_and_winding_exact=True)


def contact_regions(rest, normals, faces, weights, names, heads, frame, wrist, palm_span):
    palm = weights[:, [names.index(name) for name in names if name.startswith(('Bone', 'metacarpals'))]].sum(1) > .5
    palm &= (rest - wrist) @ frame[:, 1] > .18 * palm_span
    thumb_mass = weights[:, [names.index(f'finger5joint{joint}') for joint in (1, 2, 3)]].sum(1)
    thumb_web = (thumb_mass > .02) & (thumb_mass < .98)
    thumb_web[np.unique(faces[np.any(thumb_web[faces], axis=1)])] = True
    pads, triangles = {}, {'palm': faces[np.all(palm[faces], axis=1)]}
    for label, digit in DIGITS.items():
        proximal, middle, distal = [names.index(f'finger{digit}joint{joint}') for joint in (1, 2, 3)]
        own = weights[:, [proximal, middle, distal]].sum(1) > .95
        triangles[label] = faces[np.all(own[faces], axis=1)]
        dense = np.flatnonzero(weights[:, distal] > .90)
        span = rest[dense].mean(0) - heads[distal]
        span /= np.linalg.norm(span)
        along = (rest[dense] - heads[distal]) @ span
        hint = frame[:, 2] if label != 'thumb' else .7 * frame[:, 2] - frame[:, 0]
        hint = hint - span * np.dot(span, hint)
        bounds = np.quantile(along, [.30, .85])
        selected = (along >= bounds[0]) & (along <= bounds[1]) & (normals[dense] @ hint > .5*np.linalg.norm(hint))
        _, unique = np.unique(np.round(rest[dense[selected]], 7), axis=0, return_index=True)
        pads[label] = dense[selected][unique]
    if any(len(group) < 10 for group in (*pads.values(), *triangles.values())):
        raise ValueError('Incomplete comparison pad or surface regions')
    return pads, triangles, thumb_web


def run_blender(action, folder):
    subprocess.run([str(BLENDER), '--background', '--factory-startup', '--disable-autoexec',
                    '--python-exit-code', '1', '--python', str(ROOT / 'studio/libhand_fist_native.py'),
                    '--', action, str(folder)], cwd=ROOT, check=True)


def build(run):
    if not re.fullmatch(r'deform-fist-comparison-[a-z0-9]+(?:-[a-z0-9]+)*', run):
        raise ValueError('Expected a fresh deform-fist-comparison run name')
    row, dense = pinned_baseline()
    clip = LabClip(BASE / 'cycle-native.glb')
    world = clip.clip.world(0.)
    wrist, middle = [np.asarray(world[clip.clip.by_name[name]])[:3, 3] for name in ('wrist.L', 'finger3-1.L')]
    palm_frame = np.column_stack([row['handFrame'][name] for name in ('across', 'longitudinal', 'normal')])
    palm_span = float(np.linalg.norm(middle - wrist))
    folder = LANE / run
    folder.mkdir(exist_ok=False)
    write_new(folder / 'input.json', dict(wrist=wrist.tolist(), palm_frame=palm_frame.tolist(),
              palm_span_m=palm_span, parity_tolerance_m=POSITION_TOLERANCE_M, mpfb_sha256=BASE_GLB))
    run_blender('evaluate', folder)
    native = json.loads((folder / 'native.json').read_bytes())
    static_results, browser_cases = {}, {}
    with np.load(folder / 'native-surfaces.npz', allow_pickle=False) as data:
        faces, rest, normals = data['faces'], data['relaxed'], data['relaxed_normals']
        weights, names = data['weights'], data['names'].tolist()
        pads, triangles, web_mask = contact_regions(rest, normals, faces, weights, names,
                                                     data['rest_bone_heads'], palm_frame, wrist, palm_span)
        all_vertices = np.ones(len(rest), bool)
        forearm = weights[:, [names.index('root'), names.index('carpals')]].sum(1) > .999
        if not np.any(forearm):
            raise ValueError('No fixed forearm witnesses')
        _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)
        hand = prepare_deformation(rest, faces, all_vertices)
        web = prepare_deformation(rest, faces, web_mask)
        from_open = prepare_deformation(data['open'], faces, all_vertices)
        for phase, (mpfb_time, _) in PHASES.items():
            path = folder / f'libhand-{phase}.glb'
            export_static(path, data[phase], data[phase + '_normals'], faces, phase)
            decoded, parity = static_geometry(path, faces, data[phase], data[phase + '_normals'])
            strain = measure_deformation(decoded, hand)
            web_strain = measure_deformation(decoded, web)
            collisions = self_crossings(decoded, faces, weld, broad_phase=grouped_pairs)
            forearm_shift = float(np.linalg.norm(decoded[forearm] - rest[forearm], axis=1).max())
            edges, lengths, _, _ = hand
            ratios = np.linalg.norm(decoded[edges[:, 1]] - decoded[edges[:, 0]], axis=1) / lengths
            extreme = edges[np.argmin(ratios)]
            gaps = {}
            for digit, surface in [('thumb', 'index'), ('thumb', 'middle'),
                                   *[(d, 'palm') for d in DIGITS if d != 'thumb']]:
                distance = nearest_surface(decoded[pads[digit]], decoded[triangles[surface]])
                gaps[digit + '_to_' + surface] = distribution(distance)
            passed = bool(strain['passed'] and web_strain['passed'] and collisions['proper'] == 0
                          and collisions['margin'] == 0 and forearm_shift < POSITION_TOLERANCE_M)
            static_results[phase] = dict(file=path.name, sha256=sha(path), hand=strain, web=web_strain,
                                         from_open=measure_deformation(decoded, from_open), collisions=collisions,
                                         fixed_forearm_shift_m=forearm_shift, surface_parity=parity, pad_gaps_m=gaps,
                                         minimum_edge_dominant_bones=[names[i] for i in weights[extreme].argmax(1)],
                                         technical_pass=passed)
            # The browser reads the exported indices and compares positions, including pad/wrist vertices.
            ids = np.unique(np.r_[np.linspace(0, len(decoded)-1, 2400, dtype=int), *pads.values()])
            left = clip.posed(mpfb_time)
            left_ids = np.linspace(0, len(left)-1, 2400, dtype=int)
            browser_cases[phase] = [dict(indices=left_ids.tolist(), positions=left[left_ids].tolist()),
                                    dict(indices=ids.tolist(), positions=decoded[ids].tolist())]
            print(phase, 'PASS' if passed else 'FAIL', 'edge', strain['minimum'],
                  'crossings', collisions['proper'], flush=True)

    run_blender('import', folder)
    reimport = json.loads((folder / 'blender-import.json').read_bytes())['symmetric_vertex_error_m']
    if any(not np.isfinite(error) or error >= POSITION_TOLERANCE_M for error in reimport.values()):
        raise ValueError('Blender failed the existing position correspondence limit')
    pinned_baseline()
    shutil.copyfile(BASE / 'cycle-native.glb', folder / 'mpfb-checkpoint.glb')
    if sha(folder / 'mpfb-checkpoint.glb') != BASE_GLB:
        raise ValueError('The MPFB comparison copy is not byte-identical')

    comparison = dict(schema='hand-capabilities/1', web_study=True, cases=[], bilateral_allowed=False,
                      human_approval='PENDING', diagnostic_study=dict(
                          independent_fist=True, title='MPFB and LibHand fist comparison', default_pose='closed',
                          pose_options=[(phase, label) for phase, (_, label) in PHASES.items()],
                          baseline_label='MPFB checkpoint', candidate_label='LibHand authored pose',
                          description='Matched wrist, scale and cameras. Select a pose, load it, and drag either view to rotate both.',
                          report='../docs/HAND_INDEPENDENT_FIST_REVIEW.md'))
    numerical = []
    shared = {key: row[key] for key in ('focus', 'handFrame', 'oppositionViews')}
    for phase, (time, _) in PHASES.items():
        case = static_results[phase]
        comparison['cases'].extend([dict(shared, id=phase+'-original', glb='mpfb-checkpoint.glb',
                                        sha256=BASE_GLB, static_time=time),
                                    dict(shared, id=phase+'-native', glb=case['file'],
                                         sha256=case['sha256'], static_surface=True)])
        numerical.extend([dict(id=phase+'-original', sha256=BASE_GLB, technical_pass=True,
                               minimum_edge=dense['minimum_edge']),
                          dict(id=phase+'-native', sha256=case['sha256'], technical_pass=case['technical_pass'],
                               minimum_edge=case['hand']['minimum'])])
    pending = folder / '.manifest.pending'
    write_new(pending, comparison)
    manifest_sha = sha(pending)
    result_status = 'PASS' if all(case['technical_pass'] for case in static_results.values()) else 'PARTIAL'
    write_new(folder / 'lab-validation.json', dict(schema='hand-lab-validation/1', status=result_status,
              manifest_sha256=manifest_sha, cases=numerical))
    write_new(folder / 'comparison-validation.json', dict(status=result_status, scope='four static poses',
              manifest_sha256=manifest_sha, mpfb_source_sha256=BASE_GLB, cases=static_results,
              blender_import_error_m=reimport, human_approval='PENDING', handhold='BLOCKED', bilateral='BLOCKED'))
    write_new(folder / 'comparison-browser.json', dict(manifest_sha256=manifest_sha, cases=browser_cases))
    shutil.copyfile(CACHE / 'hand_model/hand_model_license.txt', folder / 'LICENSE-LIBHAND-MODEL.txt')
    shutil.copyfile(CACHE / 'license.txt', folder / 'LICENSE-LIBHAND-SOURCE.txt')
    (folder / 'ATTRIBUTION.md').write_text(
        'LibHand model by Marin Šarić, [CC BY 3.0 Unported](https://creativecommons.org/licenses/by/3.0/).\n'
        f'Original model and pose source from [LibHand](https://github.com/libhand/libhand/tree/{REVISION}).\n'
        'Changes include pose evaluation, open-wrist lock, derived midpoint, uniform scale, mirroring, and neutral display.\n'
        'See the included model and source license notices for terms and academic citation.\n', encoding='utf-8')
    pending.rename(folder / 'manifest.json')
    return result_status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    raise SystemExit(0 if build(parser.parse_args().run) == 'PASS' else 2)
