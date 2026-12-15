"""Isolated position/normal corrective for the repaired MPFB closure path."""
import argparse
import copy
import inspect
import json
import shutil
from pathlib import Path

import numpy as np

from hand_capabilities_validate import sha
from hand_cross_weight import VERTICES
from hand_cycle import blend
from hand_cycle_validate import measure_deformation
from hand_flexion_cycle import reference_errors
from hand_lab_export import add
from hand_lab_validate import LabClip, self_crossings
from hand_mcp_web import run_folder
from hand_pad_seating import contour_witness, repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics, isolation_metrics, write_new
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import accessor, save


SOURCE_RUN = 'deform-pad-seating-01'
SOURCE_MANIFEST = '6f46882b5791ccedf1c9ccd6dddd9ef138ec86621e6fddd765b990506b782e78'
REPORT = '../docs/HAND_KNUCKLE_CREASES_REVIEW.md'
PRESETS = {'subtle': (.00065, .00035), 'defined': (.00100, .00065), 'stress': (.0018, .0012)}


def smooth01(x):
    x = np.clip(x, 0., 1.)
    return x * x * x * (x * (x * 6 - 15) + 10)


def bump(x):
    """Compact kernel with matching first and second derivatives at its edge."""
    return np.maximum(1 - x*x, 0.) ** 3


def active_weight(time):
    onset = .55
    return float(np.clip(smooth01((blend(time) - onset) / (1. - onset)), 0., 1.))


def inputs():
    folder = run_folder(SOURCE_RUN)
    manifest = folder/'manifest.json'
    if sha(manifest) != SOURCE_MANIFEST:
        raise ValueError('Unexpected pad-seating source manifest')
    return folder, {row['id']: row for row in json.loads(manifest.read_text())['cases']}


def frozen_vertices(diagnostic):
    """Freeze contact witnesses, their normals' one-ring and entire weld groups."""
    regions = diagnostic.regions
    frozen = ~regions['nonthumb_core'] | regions['palm'] | regions['thumb']
    for sets in (diagnostic.pads, diagnostic.tips):
        for ids in sets.values():
            frozen[ids] = True
    frozen[np.unique(diagnostic.tri[np.any(frozen[diagnostic.tri], axis=1)])] = True
    return np.isin(diagnostic.weld, np.unique(diagnostic.weld[frozen]))


def shape_field(control, neutral, diagnostic, preset):
    """Author small geometric knuckle and crease shapes in the closed surface."""
    dorsal_height, crease_depth = PRESETS[preset]
    rest = control.data['attributes']['POSITION']
    triangles = control.data['tri']
    attrs = control.data['attributes']
    weld = diagnostic.weld
    frozen = frozen_vertices(diagnostic)
    closed = control.posed(3.)
    neutral_normals = smooth_normals(neutral, triangles, weld)
    closed_normals = smooth_normals(closed, triangles, weld)
    side = neutral_normals @ diagnostic.volar
    amount = np.zeros(len(rest), dtype=float)
    patches = []
    for digit in range(2, 6):
        names = [f'finger{digit}-{segment}.L' for segment in (1, 2, 3)]
        indices = [control.data['names'].index(name) for name in names]
        parent = control.clip.parent[control.clip.by_name[names[0]]]
        metacarpal = control.data['joints'].index(parent)
        for segment in (0, 1):
            joint = indices[segment]
            chain = [*indices, metacarpal] if segment == 0 else indices
            ownership = np.sum(attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], chain), axis=1)
            ownership = smooth01((ownership - .60) / .35)
            inverse = control.data['ibm'][joint]
            local = rest @ inverse[:3, :3].T + inverse[:3, 3]
            longitudinal = local[:, 1]
            if segment == 0:
                face = smooth01((-side - .15) / .65)
                field = face * dorsal_height * bump((longitudinal - .0005) / .009)
            else:
                palmar = smooth01((side - .25) / .55)
                dorsal = smooth01((-side - .2) / .6)
                groove = bump((longitudinal - .0004) / .0045)
                lip = bump((longitudinal - .0042) / .0045)
                crown = bump((longitudinal + .0008) / .0065)
                distal_taper = bump((longitudinal - .005) / .0055)
                field = palmar * crease_depth * (.42 * lip - groove)
                field += dorsal * dorsal_height * (.77 * crown - .14 * distal_taper)
            patch = ownership * field * bump(np.linalg.norm(local[:, [0, 2]], axis=1) / .023)
            patch[frozen] = 0.
            amount += patch
            patches.append(dict(joint=names[segment], vertices=int(np.count_nonzero(patch)),
                                minimum_m=float(patch.min()), maximum_m=float(patch.max())))
    # All split copies of one rest vertex receive the same world-space delta.
    amount = np.bincount(weld, weights=amount) / np.bincount(weld)
    delta = amount[weld, None] * closed_normals
    delta[frozen] = 0.
    return closed, delta, frozen, patches


def make_target(control, neutral, diagnostic, preset):
    return target_from_field(control, diagnostic, *shape_field(control, neutral, diagnostic, preset))


def target_from_field(control, diagnostic, closed, delta, frozen, patches):
    """Convert a closed-pose displacement into a sparse additive skin-space target."""
    normals = smooth_normals(closed + delta, diagnostic.tri, diagnostic.weld)
    normal_delta = normals - smooth_normals(closed, diagnostic.tri, diagnostic.weld)
    # The PIP/DIP control files and the pinned bind pose are carried through unchanged.
    normal_delta[frozen] = 0.
    linear = skin_linear(control.data, control.clip.world(3.))
    moved = np.any(delta != 0, axis=1)
    normal_ids = np.any(normal_delta != 0, axis=1)
    if not moved.any() or not normal_ids.any():
        raise ValueError('Empty contour corrective')
    if np.linalg.svd(linear[moved | normal_ids], compute_uv=False).min() < .05:
        raise ValueError('Ill-conditioned contour corrective skin transform')
    position = np.zeros_like(delta)
    normal = np.zeros_like(delta)
    position[moved] = np.linalg.solve(linear[moved], delta[moved, :, None])[..., 0]
    normal[normal_ids] = np.linalg.solve(linear[normal_ids], normal_delta[normal_ids, :, None])[..., 0]
    if not np.isfinite(position).all() or not np.isfinite(normal).all():
        raise ValueError('Nonfinite contour corrective')
    return position, normal, delta, frozen, patches


def export_corrective(clip, position, normal, loop, path):
    if path.exists():
        raise FileExistsError(path)
    document, binary = copy.deepcopy(clip.g), bytearray(clip.b)
    node = next(i for i, n in enumerate(document['nodes']) if 'skin' in n)
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive = mesh['primitives'][0]
    channel = next(c for c in document['animations'][0]['channels'] if c['target'] == dict(node=node, path='weights'))
    sampler = document['animations'][0]['samplers'][channel['sampler']]
    if sampler.get('interpolation', 'LINEAR') != 'LINEAR' or len(primitive['targets']) != clip.values.shape[1]:
        raise ValueError('Unexpected morph track layout')
    curve = [active_weight(float(t)) if loop else 1. for t in clip.times]
    values = np.column_stack((clip.values, curve))
    sampler['output'] = add(document, binary, values.ravel(), 'SCALAR')
    primitive['targets'].append(dict(POSITION=sparse(document, binary, position), NORMAL=sparse(document, binary, normal)))
    mesh['weights'].append(curve[0])
    mesh.setdefault('extras', {}).setdefault('targetNames', []).append('closure-contour-corrective')
    save(path, document, binary)


def probe():
    source, rows = inputs()
    control = source_clip(source, rows['full-native'])
    cycle = source_clip(source, rows['cycle-native'])
    diagnostic = PalmDiagnostics(repaired_state()[0])
    for preset in PRESETS:
        closed, delta, frozen, patches = shape_field(control, cycle.posed(0.), diagnostic, preset)
        posed = closed + delta
        print(json.dumps(dict(preset=preset, patches=patches, frozen=int(frozen.sum()),
            maximum_motion_m=float(np.linalg.norm(delta, axis=1).max()),
            deformation=measure_deformation(posed, diagnostic.prepared),
            crossings=self_crossings(posed, diagnostic.faces, diagnostic.weld)), allow_nan=False), flush=True)


def verify_carryover(old, new):
    """Prove that the source rig, skin and prior morph samples were copied."""
    if new.b[:len(old.b)] != old.b or new.g['nodes'] != old.g['nodes']:
        raise ValueError('Source payload or skeleton changed')
    for key in ('skins', 'materials'):
        if new.g[key] != old.g[key]:
            raise ValueError(f'Source {key} changed')
    before = old.g['animations'][0]
    after = new.g['animations'][0]
    if before['channels'] != after['channels']:
        raise ValueError('Animation channels changed')
    for channel in before['channels']:
        index = channel['sampler']
        if channel['target']['path'] != 'weights' and before['samplers'][index] != after['samplers'][index]:
            raise ValueError('Source joint track changed')
    np.testing.assert_array_equal(old.times, new.times)
    np.testing.assert_array_equal(old.values, new.values[:, :-1])
    for a, b in zip(old.targets, new.targets[:-1], strict=True):
        np.testing.assert_array_equal(a, b)


def normal_probe(old, new, support, diagnostic):
    """Decode the existing and added normals independently of the producer."""
    node = next(n for n in old.g['nodes'] if 'skin' in n)
    previous = old.g['meshes'][node['mesh']]['primitives'][0]['targets']
    refined = new.g['meshes'][node['mesh']]['primitives'][0]['targets']
    index = np.flatnonzero(support)
    base = old.data['attributes']['NORMAL'][index]
    morphs = np.stack([accessor(new.g, new.b, row['NORMAL'])[index] for row in refined])
    if previous != refined[:-1] or not np.isfinite(morphs).all():
        raise ValueError('Unexpected normal morph payload')
    skin = {**old.data, 'attributes': {k: v[index] for k, v in old.data['attributes'].items()}}
    samples = []
    for t in (0., 1.9375, 2.254166666666667, 2.4291666666666667, 3., 3.8541666666666665, 6.):
        weights = np.array([np.interp(t, new.times, column) for column in new.values.T])
        maps = skin_linear(skin, old.clip.world(t))
        a = np.einsum('nij,nj->ni', maps, base + np.einsum('k,kni->ni', weights[:-1], morphs[:-1]))
        b = a + weights[-1] * np.einsum('nij,nj->ni', maps, morphs[-1])
        norm_a = np.linalg.norm(a, axis=1)
        norm_b = np.linalg.norm(b, axis=1)
        if not np.isfinite(b).all() or min(norm_a.min(), norm_b.min()) <= 1e-12:
            raise ValueError('Invalid decoded normal on the contour support')
        agreement = np.sum(a*b, axis=1) / (norm_a*norm_b)
        geometric = smooth_normals(new.posed(t), diagnostic.tri, diagnostic.weld)[index]
        dot_geometric = np.sum(b * geometric, axis=1) / norm_b
        samples.append(dict(time=t, minimum_length=float(norm_b.min()),
                            minimum_carried_normal_dot=float(agreement.min()),
                            minimum_geometric_normal_dot=float(dot_geometric.min())))
    return samples


def compare_motion(old, new, position, normal, frozen, diagnostic, loop):
    """Validate the actual decoded derivative against the pinned source motion."""
    moved = np.flatnonzero(np.any(position != 0, axis=1))
    skin = {**old.data, 'attributes': {k: v[moved] for k, v in old.data['attributes'].items()}}
    if loop:
        dense = np.unique(np.round(np.r_[np.linspace(0, 6, 61), np.linspace(2, 2.8, 81)], 8))
        deformation_times = np.round(np.linspace(0, 6, 361), 8)
        half_keys = (np.linspace(0, 719, 37, dtype=int) + .5) / 120
        times = np.unique(np.r_[dense, deformation_times, half_keys])
    else:
        dense = deformation_times = times = [3.]
    measurements, crossings = [], []
    maximum_error = 0.
    maximum_motion = 0.
    min_face_dot = 1.
    changed_faces = diagnostic.tri[np.any(np.isin(diagnostic.tri, moved), axis=1)]
    for time in times:
        value = float(time)
        before, after = old.posed(value), new.posed(value)
        np.testing.assert_array_equal(after[frozen], before[frozen])
        iso = isolation_metrics(after, before, diagnostic.regions)
        if not iso['passed']:
            raise ValueError('Contour motion escaped its isolation mask')
        strength = active_weight(value) if loop else 1.
        expected = before.copy()
        if strength:
            maps = skin_linear(skin, old.clip.world(value))
            expected[moved] += strength * np.einsum('nij,nj->ni', maps, position[moved])
        maximum_error = max(maximum_error, float(reference_errors(after, expected).max()))
        maximum_motion = max(maximum_motion, float(reference_errors(after, before).max()))
        if value in deformation_times:
            measurements.append(measure_deformation(after, diagnostic.prepared))
            a, b = before[changed_faces], after[changed_faces]
            n1 = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
            n2 = np.cross(b[:, 1] - b[:, 0], b[:, 2] - b[:, 0])
            areas = np.linalg.norm(n1, axis=1) * np.linalg.norm(n2, axis=1)
            usable = areas > 1e-24
            min_face_dot = min(min_face_dot, float(np.min(np.sum(n1[usable]*n2[usable], axis=1) / areas[usable])))
        if value in dense:
            crossings.append(dict(time=value, **self_crossings(after, diagnostic.faces, diagnostic.weld)))
    phases = (0., 1.95, 2.1, 2.3, 3., 3.7, 4.05, 6.) if loop else (3.,)
    for time in phases:
        if diagnostic.contact(old.posed(time)) != diagnostic.contact(new.posed(time)):
            raise ValueError('Frozen pad/palm contact measurements changed')
    loop_error = float(reference_errors(new.posed(0.), new.posed(6.)).max()) if loop else 0.
    normals = normal_probe(old, new, np.any(normal != 0, axis=1), diagnostic)
    passed = (all(m['passed'] for m in measurements) and all(not c['proper'] and not c['margin'] for c in crossings)
              and min_face_dot > 0 and all(n['minimum_carried_normal_dot'] > 0 for n in normals))
    return dict(technical_pass=bool(passed and maximum_error <= 1e-5 and loop_error <= 1e-5),
                deformation_samples=len(measurements), frozen_samples=len(times), collision_samples=crossings,
                minimum_edge=min(m['minimum'] for m in measurements), maximum_edge=max(m['maximum'] for m in measurements),
                maximum_approximation_m=maximum_error, maximum_intended_motion_m=maximum_motion,
                loop_error_m=loop_error, pad_checks=list(phases), pad_metrics_unchanged=True,
                frozen_vertices_exact=True, outside_and_thumb_max_m=0.,
                minimum_affected_face_normal_dot=min_face_dot, normal_probes=normals)


def package(run, preset, pilot=False):
    modes = [('full', 'full-native', preset, 'Closed knuckles and creases')]
    if pilot:
        modes.append(('stress', 'full-native', 'stress', 'Stronger contour trial'))
    else:
        modes += [('pip', 'pip-native', None, 'Preserved PIP'),
                  ('pipdip', 'pipdip-native', None, 'Preserved PIP/DIP'),
                  ('cycle', 'cycle-native', preset, 'Open / close cycle')]
    study = dict(title='MPFB knuckle and crease test',
                 description='Same pose and repaired skin on both sides. A localized surface correction adds knuckle definition and joint creases. Experimental anatomy. Handhold and bilateral blocked.',
                 baseline_label='Pad-seating baseline', candidate_label='Localized surface correction',
                 default_pose='full' if pilot else 'cycle', report=REPORT)
    return package_comparison(run, modes, study, inputs, make_target)


def package_comparison(run, modes, study, load_inputs, build_target):
    """Build and validate paired exports from a pinned contour-study source."""
    source, source_rows = load_inputs()
    source_manifest = source/'manifest.json'
    source_validation = source/'lab-validation.json'
    script = Path(__file__)
    builder = Path(inspect.getfile(build_target))
    input_hashes = {path: sha(path) for path in (source_manifest, source_validation, script, builder)}
    source_manifest_sha = input_hashes[source_manifest]
    full = source_clip(source, source_rows['full-native'])
    cycle = source_clip(source, source_rows['cycle-native'])
    diagnostic = PalmDiagnostics(repaired_state()[0])
    neutral = cycle.posed(0.)
    prior_validation = json.loads(source_validation.read_text())
    if prior_validation['manifest_sha256'] != source_manifest_sha:
        raise ValueError('Stale source validation')
    evidence = {row['id']: row for row in prior_validation['cases']}
    result = run_folder(run)
    result.mkdir(exist_ok=False)
    records, validation, browser, manifest_rows = [], [], {}, []
    ids = np.unique(np.r_[np.flatnonzero(diagnostic.regions['hand']),
                         np.linspace(0, len(neutral) - 1, 2048, dtype=int), VERTICES])
    for mode, source_id, strength, _ in modes:
        row = source_rows[source_id]
        report = evidence[source_id]
        if report['sha256'] != row['sha256'] or not report['technical_pass']:
            raise ValueError('Source clip lacks matching technical evidence')
        old = cycle if mode == 'cycle' else full if source_id == 'full-native' else source_clip(source, row)
        if strength:
            position, normal, _, frozen, patches = build_target(full, neutral, diagnostic, strength)
        for variant in ('original', 'native'):
            identity = f'{mode}-{variant}'
            path = result/(identity+'.glb')
            changed = variant == 'native' and strength is not None
            if changed:
                export_corrective(old, position, normal, mode == 'cycle', path)
                clip = LabClip(path)
                verify_carryover(old, clip)
                measured = compare_motion(old, clip, position, normal, frozen, diagnostic, mode == 'cycle')
                measured.update(preset=strength, patches=patches, position_vertices=int(np.count_nonzero(np.any(position, axis=1))),
                                normal_vertices=int(np.count_nonzero(np.any(normal, axis=1))))
                if mode != 'cycle':
                    measured['contour'] = contour_witness(old, clip)
            else:
                shutil.copyfile(source/row['glb'], path)
                if sha(path) != row['sha256']:
                    raise ValueError('Copied control differs from pinned source')
                clip = old
                measured = dict(technical_pass=True, minimum_edge=report['minimum_edge'], maximum_edge=report['maximum_edge'],
                                byte_identical_source=True)
            digest = sha(path)
            records.append(dict(id=identity, sha256=digest, source_sha256=row['sha256'], **measured))
            validation.append(dict(id=identity, sha256=digest, **{k: measured[k] for k in ('technical_pass', 'minimum_edge', 'maximum_edge')}))
            manifest_rows.append(dict(row, id=identity, glb=path.name, sha256=digest))
            times = (0., .37, .95, 1.5, 2.37, 3., 3.63, 4.5, 5.05, 5.63, 6.) if mode == 'cycle' else (0., 3., 6.)
            browser[identity] = dict(indices=ids.tolist(), samples=[dict(time=t, positions=clip.posed(t)[ids].tolist()) for t in times])
            print(identity, measured['technical_pass'], flush=True)

    study = dict(study, pose_options=[[mode, label] for mode, _, _, label in modes])
    # The viewer treats the manifest as the entry point. Expose it only once
    # the associated evidence and provenance are complete.
    manifest = result/'.manifest.pending'
    write_new(manifest, dict(schema='hand-capabilities/1', cases=manifest_rows, web_study=True,
              bilateral_allowed=False, human_approval='PENDING', diagnostic_study=study))
    identity = sha(manifest)
    status = 'PASS' if all(row['technical_pass'] for row in records) else 'PARTIAL'
    write_new(result/'lab-validation.json', dict(schema='hand-lab-validation/1', status=status, manifest_sha256=identity, cases=validation))
    write_new(result/'web-browser.json', dict(manifest_sha256=identity, cases=browser))
    shutil.copytree(source/'licenses', result/'licenses')
    shutil.copy2(source/'ATTRIBUTION.md', result/'ATTRIBUTION.md')
    for path, digest in input_hashes.items():
        if not path.is_file() or sha(path) != digest:
            raise ValueError(f'Comparison input changed during build: {path.name}')
    write_new(result/'crease-validation.json', dict(status=status, manifest_sha256=identity,
              source_manifest_sha256=source_manifest_sha, script_sha256=input_hashes[script],
              target_builder=build_target.__name__, target_builder_sha256=input_hashes[builder],
              scope='Sampled position, deformation, collision and contact preservation. Finite non-coplanar intersection screen. Human review pending.', cases=records))
    manifest.rename(result/'manifest.json')
    return status


def audit(run):
    """Verify serialized coefficients and inspect the whole normal/seam boundary."""
    folder = run_folder(run)
    manifest = folder/'manifest.json'
    prior = json.loads((folder/'crease-validation.json').read_text())
    if prior['manifest_sha256'] != sha(manifest):
        raise ValueError('Stale contour result')
    rows = {r['id']: r for r in json.loads(manifest.read_text())['cases']}
    diagnostic = PalmDiagnostics(repaired_state()[0])
    cases = []
    for mode in ('full', 'cycle'):
        old = source_clip(folder, rows[mode+'-original'])
        new = source_clip(folder, rows[mode+'-native'])
        expected = np.array([active_weight(float(t)) if mode == 'cycle' else 1. for t in new.times], dtype='<f4')
        np.testing.assert_array_equal(new.values[:, -1], expected)
        moved = np.any(new.targets[-1] != 0, axis=1)
        halo = moved.copy()
        halo[np.unique(diagnostic.tri[np.any(moved[diagnostic.tri], axis=1)])] = True
        halo = np.isin(diagnostic.weld, np.unique(diagnostic.weld[halo]))
        samples = normal_probe(old, new, halo, diagnostic)
        groups, counts = np.unique(diagnostic.weld, return_counts=True)
        groups = np.intersect1d(groups[counts > 1], diagnostic.weld[moved])
        copies = [np.flatnonzero(diagnostic.weld == group) for group in groups]
        for sample in samples:
            t = sample['time']
            offset = new.posed(t) - old.posed(t)
            sample['max_added_seam_gap_m'] = max((float(np.abs(offset[ids] - offset[ids[0]]).max()) for ids in copies), default=0.)
        passed = all(s['minimum_geometric_normal_dot'] > 0 and s['max_added_seam_gap_m'] < 1e-5 for s in samples)
        cases.append(dict(id=mode, sha256=rows[mode+'-native']['sha256'], vertices=int(halo.sum()),
                          moved_weld_groups=len(copies), stored_activation_exact=True, samples=samples, passed=passed))
    status = 'PASS' if all(r['passed'] for r in cases) else 'PARTIAL'
    write_new(folder/'crease-boundary-audit.json', dict(status=status, manifest_sha256=sha(manifest),
              audit_source_sha256=sha(Path(__file__)), cases=cases,
              scope='CPU decoded normals over the position support halo and sampled added seam separation. Does not establish engine normal parity.'))
    print(status, flush=True)
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe', action='store_true')
    mode.add_argument('--run')
    mode.add_argument('--audit-run')
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--preset', choices=PRESETS, default='defined')
    args = parser.parse_args()
    if args.probe:
        probe()
    elif args.audit_run:
        raise SystemExit(0 if audit(args.audit_run) == 'PASS' else 2)
    else:
        raise SystemExit(0 if package(args.run, args.preset, args.pilot) == 'PASS' else 2)
