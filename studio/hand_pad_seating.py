"""Pose-only pad seating experiment on the repaired MPFB skin."""
import argparse
import json
from pathlib import Path

import numpy as np

from hand_capabilities_validate import POSITION_TOLERANCE_M, candidate_path, sha
from hand_cross_weight import VERTICES, repair_weight_buffer
from hand_deformation_lab import unit, worlds
from hand_flexion_contours import append_cycles, build_comparison, profiles
from hand_lab_validate import LabClip, self_crossings
from hand_mcp_web import POSES, run_folder
from hand_mcp_web_metrics import _signed_dihedral
from hand_palm_closure import PalmDiagnostics, distribution, isolation_metrics, target, write_new
from heatsy_gltf import accessor


REPAIRED_RUN = 'deform-cross-weight-01'
REPAIRED_MANIFEST = '967950eabfc8512f3c5b46a819d9fd8c1af6c0c2b69d3b119f8c46d6204ae8bf'
# Components in each neutral MCP frame: flexion, proximal long axis, third axis.
MCP_DELTAS = {2: (.25, 0., 0.), 3: (.8, 2., -1.), 4: (.4, 0., 0.), 5: (.5, 1., -1.)}
CUP_JOINT = 'metacarpal3.L'
CUP_DEGREES = 2.
REPORT = '../docs/HAND_PAD_SEATING_REVIEW.md'


def repaired_state():
    case, data, translations, runtime = profiles()[0]['plane']
    binary, changes = repair_weight_buffer(case['g'], case['b'], runtime)
    weights = accessor(case['g'], binary, 5)
    case = {**case, 'b': binary}
    runtime = {**runtime, 'attributes': {**runtime['attributes'], 'WEIGHTS_0': weights}}
    return (case, data, translations, runtime), changes


def candidate(state, cupping=True):
    case, data, translations, runtime = state
    base = target()
    angles = dict(base)
    axes = dict(case['axes'])
    neutral = worlds(case, {}, translations=translations)
    nodes = case['clip'].by_name
    for digit, (flexion, axial, third) in MCP_DELTAS.items():
        joint = f'finger{digit}-1.L'
        root = neutral[nodes[joint]]
        child = neutral[nodes[f'finger{digit}-2.L']][:3, 3]
        principal = axes[joint]
        along = np.linalg.solve(root[:3, :3], child - root[:3, 3])
        along = unit(along - principal * (along @ principal))
        vector = ((base[joint] + flexion) * principal + axial * along
                  + third * np.cross(principal, along))
        angles[joint] = float(np.linalg.norm(vector))
        axes[joint] = unit(vector)
    if cupping:
        along = neutral[nodes['finger3-1.L']][:3, 3] - neutral[nodes['wrist.L']][:3, 3]
        axes[CUP_JOINT] = unit(np.linalg.solve(neutral[nodes[CUP_JOINT]][:3, :3], along))
        angles[CUP_JOINT] = CUP_DEGREES
    return ({**case, 'axes': axes}, data, translations, runtime), angles


def source_rows():
    folder = run_folder(REPAIRED_RUN)
    manifest = folder/'manifest.json'
    if sha(manifest) != REPAIRED_MANIFEST:
        raise ValueError('Repaired source manifest differs from reviewed input')
    return folder, {row['id']: row for row in json.loads(manifest.read_text())['cases']}


def source_clip(folder, row):
    path = candidate_path(folder, row['glb'])
    if sha(path) != row['sha256']:
        raise ValueError('Repaired source clip differs from reviewed input')
    return LabClip(path)


def build(run):
    baseline, _ = repaired_state()
    adjusted, angles = candidate(baseline)
    mcp, mcp_angles = candidate(baseline, cupping=False)
    pairs = {mode: (('baseline', pose), ('candidate', pose)) for mode, pose in
             [('pip', {'finger3-2.L': 90}), ('pipdip', POSES['pipdip'])]}
    pairs['closure'] = (('baseline', target()), ('mcp', mcp_angles))
    pairs['full'] = (('baseline', target()), ('candidate', angles))
    title = dict(title='MPFB pad seating and joint contours',
                 description='Both sides use the repaired skin. Small knuckle rotations and ring-side cupping bring sampled pads closer. Experimental anatomy. Handhold and bilateral blocked.',
                 baseline_label='Repaired closure baseline', candidate_label='Pose refinement',
                 pose_options=[['pip', 'Preserved PIP'], ['pipdip', 'Preserved PIP/DIP'],
                               ['closure', 'Knuckle rotation only'], ['full', 'Knuckle rotation and cupping']],
                 default_pose='full', report=REPORT)
    build_comparison(run, dict(baseline=baseline, candidate=adjusted, mcp=mcp), pairs, title)
    append_cycles(run, [('original', baseline, target()), ('native', adjusted, angles)])


def contour_witness(control, refined):
    """Measure intrinsic patch changes after removing each joint's rigid motion."""
    rest = control.data['attributes']['POSITION']
    triangles = control.data['tri']
    attrs = control.data['attributes']
    bind = np.linalg.inv(control.data['ibm'])
    before, after = control.posed(3.), refined.posed(3.)
    old_world, new_world = control.clip.world(3.), refined.clip.world(3.)
    _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)
    rows = []
    for digit in range(2, 6):
        names = [f'finger{digit}-{segment}.L' for segment in (1, 2, 3)]
        indices = [control.data['names'].index(name) for name in names]
        for segment, (index, joint) in enumerate(zip(indices, names), start=1):
            chain = indices
            if segment == 1:
                parent = control.clip.parent[control.clip.by_name[joint]]
                chain = [*indices, control.data['joints'].index(parent)]
            mass = np.sum(attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], chain), axis=1)
            inverse = np.linalg.inv(bind[index])
            local = rest @ inverse[:3, :3].T + inverse[:3, 3]
            mask = (mass > .7) & (abs(local[:, 1]) <= .006) & (np.linalg.norm(local[:, [0, 2]], axis=1) < .018)
            faces = np.flatnonzero(np.all(mask[triangles], axis=1))
            ids = np.unique(triangles[faces])
            _, first = np.unique(weld[ids], return_index=True)
            ids = ids[np.sort(first)]
            old_inverse = np.linalg.inv(old_world[control.clip.by_name[joint]])
            new_inverse = np.linalg.inv(new_world[refined.clip.by_name[joint]])
            old_local = before[ids] @ old_inverse[:3, :3].T + old_inverse[:3, 3]
            new_local = after[ids] @ new_inverse[:3, :3].T + new_inverse[:3, 3]
            edges = {}
            for face_id in faces:
                face = triangles[face_id]
                for a, b in zip(face, np.roll(face, -1)):
                    edges.setdefault(tuple(sorted((int(a), int(b)))), []).append(int(face_id))
            changes = []
            witnesses = []
            for edge, adjacent in edges.items():
                if len(adjacent) != 2:
                    continue
                old, _ = _signed_dihedral(before, triangles[adjacent], edge)
                new, _ = _signed_dihedral(after, triangles[adjacent], edge)
                if old is None or new is None:
                    continue
                changes.append(abs((new - old + 180) % 360 - 180))
                witnesses.append(edge)
            rows.append(dict(joint=joint, vertex_ids=ids.tolist(), face_ids=faces.tolist(),
                             local_residual_um=distribution(np.linalg.norm(new_local - old_local, axis=1) * 1e6),
                             world_motion_mm=distribution(np.linalg.norm(after[ids] - before[ids], axis=1) * 1000),
                             dihedral_change_degrees=distribution(changes),
                             maximum_change_edge=witnesses[int(np.argmax(changes))]))
    return rows


def validate(run):
    folder = run_folder(run)
    manifest_path = folder/'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    if manifest['diagnostic_study']['report'] != REPORT:
        raise ValueError('Expected a new pad-seating comparison')
    validation_path = folder/'lab-validation.json'
    validation = json.loads(validation_path.read_text())
    if validation['manifest_sha256'] != sha(manifest_path):
        raise ValueError('Stale comparison validation')
    destination = folder/'pad-validation.json'
    if destination.exists():
        raise FileExistsError(destination)
    source, prior = source_rows()
    baseline, changes = repaired_state()
    diagnostic = PalmDiagnostics(baseline)
    records = {row['id']: row for row in validation['cases']}
    prior_endpoint = source_clip(source, prior['full-native'])
    reference = source_clip(source, prior['cycle-native'])
    control_hash = sha(folder/'cycle-original.glb')
    control = LabClip(folder/'cycle-original.glb')
    before_pads = diagnostic.contact(prior_endpoint.posed(3.))
    reference_skin = prior_endpoint.data
    results, contour = [], []
    for row in manifest['cases']:
        identity = row['id']
        if records[identity]['sha256'] != row['sha256']:
            raise ValueError('Local deformation evidence does not match the clip')
        clip = source_clip(folder, row)
        for key, values in reference_skin['attributes'].items():
            np.testing.assert_array_equal(clip.data['attributes'][key], values)
        for key in ('tri', 'ibm', 'names', 'joints'):
            np.testing.assert_array_equal(clip.data[key], reference_skin[key])
        loop = row['animation']['loop']
        if loop:
            matched = control
            times = np.unique(np.round(np.r_[np.linspace(0, 6, 61), np.linspace(2, 2.8, 81)], 8))
        elif identity.startswith(('pip-', 'pipdip-')):
            matched = source_clip(source, prior[identity])
            times = [3.]
        else:
            matched = prior_endpoint
            times = [3.]
        gaps = diagnostic.contact(clip.posed(3.)) if identity.startswith(('full-', 'closure-')) else None
        samples = []
        pip_control = identity.startswith(('pip-', 'pipdip-'))
        for time in times:
            posed = clip.posed(float(time))
            expected = matched.posed(float(time))
            iso = isolation_metrics(posed, expected, diagnostic.regions)
            if not identity.endswith('-native'):
                np.testing.assert_array_equal(posed, reference.posed(float(time)) if loop else expected)
            pip_error = float(np.max(abs(posed - expected))) if pip_control else None
            if pip_error is not None and pip_error >= POSITION_TOLERANCE_M:
                raise ValueError('PIP control exceeds the existing correspondence limit')
            for name in clip.data['names']:
                if name.startswith('finger1-') or (name.startswith('finger') and name.endswith(('-2.L', '-3.L'))):
                    np.testing.assert_array_equal(clip.clip.local(clip.clip.by_name[name], time)[1],
                                                  matched.clip.local(matched.clip.by_name[name], time)[1])
            crossings = self_crossings(posed, diagnostic.faces, diagnostic.weld)
            samples.append(dict(time=float(time), isolation=iso, crossings=crossings,
                                pip_control_error_m=pip_error))
        passes = all(s['isolation']['passed'] and not s['crossings']['proper'] and not s['crossings']['margin'] for s in samples)
        records[identity]['technical_pass'] &= passes
        if identity in ('closure-native', 'full-native'):
            contour.append(dict(id=identity, patches=contour_witness(prior_endpoint, clip)))
        results.append(dict(id=identity, sha256=row['sha256'], contact=gaps, samples=samples, passed=records[identity]['technical_pass']))
        print(identity, len(times), records[identity]['technical_pass'], flush=True)
    if control_hash != next(r['sha256'] for r in manifest['cases'] if r['id'] == 'cycle-original'):
        raise ValueError('Changed cycle control')
    # Keep the original silhouette controls and the four repaired vertices in browser parity.
    browser_path = folder/'web-browser.json'
    browser = json.loads(browser_path.read_text())
    if browser['manifest_sha256'] != sha(manifest_path):
        raise ValueError('Stale browser evidence')
    for row in manifest['cases']:
        case = browser['cases'][row['id']]
        clip = source_clip(folder, row)
        new_ids = [int(index) for index in VERTICES if index not in case['indices']]
        case['indices'].extend(new_ids)
        for sample in case['samples']:
            sample['positions'].extend(clip.posed(sample['time'])[new_ids].tolist())
    validation['status'] = 'PASS' if all(r['technical_pass'] for r in records.values()) else 'PARTIAL'
    validation_path.write_text(json.dumps(validation, indent=2, allow_nan=False))
    browser_path.write_text(json.dumps(browser, separators=(',', ':'), allow_nan=False))
    write_new(destination, dict(status=validation['status'], source_manifest_sha256=REPAIRED_MANIFEST,
              manifest_sha256=sha(manifest_path), script_sha256=sha(Path(__file__)), weight_repair=changes,
              mcp_rotation_vector_increments=MCP_DELTAS, cupping={CUP_JOINT: CUP_DEGREES},
              pad_regions=diagnostic.regions_record(), baseline_pads=before_pads, contour=contour,
              scope='Fixed pad proxies and bone-local contour diagnostics. Sampling does not cover coplanar intersection, containment or continuous collision. Human approval pending.',
              cases=results))
    return validation['status']


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--validate', action='store_true')
    args = parser.parse_args()
    if args.validate:
        raise SystemExit(0 if validate(args.run) == 'PASS' else 2)
    build(args.run)
