"""Build a reversible bare-hand opposition experiment from the validated cycle."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from hand_capabilities_validate import sha
from hand_cycle_reliability import interval_times
from hand_mcp_web import run_folder
from hand_opposition_validate import OppositionChecks, compare_reference, screen, verify_tracks
from hand_pad_seating import source_clip
from hand_palm_closure import write_new
from hand_thumb_export import export_pair
from hand_thumb_opposition import REVIEW_TIMES, SOURCE_MANIFEST, ThumbRig, source, unit
from hand_thumb_web import append_web_repair


# Engineering pose selected after screening the isolated, open-finger fixture.
DEFAULT_ANGLES = (-9., 26.893, 22.335, 27.015, 30.735)
REPORT = '../docs/HAND_THUMB_OPPOSITION_REVIEW.md'


def review_views(rig, candidate):
    across, long, normal = rig.axis_frame
    posed = candidate.posed(3.)
    thumb_mid = posed[rig.pad].mean(axis=0)
    palm_centre = np.mean(posed[[*rig.diagnostic.pads[2], *rig.diagnostic.pads[3]]], axis=0)
    web = rig.world[0, :3, 3] + .025*long + .009*normal
    focus = rig.origin + .091*long + .021*normal

    def view(target, direction, distance):
        return dict(target=target.tolist(), direction=unit(direction).tolist(), distance=distance)

    return dict(palm=view(focus, normal, .48), dorsal=view(focus, -normal, .48),
                front=view(focus, .62*normal + .78*long, .47),
                side=view(focus, across, .48), three=view(focus, .8*normal + .6*across + .2*long, .48),
                thumb=view(.55*thumb_mid + .45*palm_centre, .83*normal + .65*across + .12*long, .235),
                **{'thumb-web': view(web, .85*normal + .70*across, .248)},
                pads=view(palm_centre-.006*long, .82*normal - .58*across + .2*long, .245),
                forearm=view(rig.origin + .023*long, .90*normal + .44*across, .69))


def prior_isolation(run, angles):
    folder = run_folder(run)
    evidence = json.loads((folder/'opposition-validation.json').read_bytes())
    manifest = json.loads((folder/'manifest.json').read_bytes())
    if (evidence['status'] != 'PASS' or not evidence['isolated'] or evidence['angles_degrees'] != list(angles)
            or evidence['source_manifest_sha256'] != SOURCE_MANIFEST
            or evidence['manifest_sha256'] != sha(folder/'manifest.json')):
        raise ValueError('Combined cycle requires the matching technically passing isolated thumb pose')
    for row in manifest['cases']:
        if sha(folder/row['glb']) != row['sha256']:
            raise ValueError('Isolated comparison export changed')
    return dict(run=run, manifest_sha256=evidence['manifest_sha256'])


def copy_finger_controls(folder, source_dir, rows, checks):
    cases, options = [], []
    for name, label in (('pip', 'Preserved PIP'), ('pipdip', 'Preserved PIP / DIP')):
        options.append((name, label))
        original = rows[f'{name}-native']
        clip = source_clip(source_dir, original)
        posed = clip.posed(3.)
        prior = checks.geometry(posed, posed, True)
        for side in ('original', 'native'):
            identity = f'{name}-{side}'
            target = folder/(identity+'.glb')
            shutil.copyfile(source_dir/original['glb'], target)
            if sha(target) != original['sha256']:
                raise ValueError('An independent finger control changed')
            cases.append((identity, clip, prior['passed'], prior['hand']['minimum'], prior['hand']['maximum']))
    return cases, options


def write_comparison(folder, source_dir, base, rig, cases, views, study, status, report, *, extra_phases=()):
    manifest_rows, measurements, browser = [], [], {}
    ids = np.unique(np.r_[np.flatnonzero(rig.regions['hand']), rig.ids,
                          np.linspace(0, len(rig.rest)-1, 2048, dtype=int)])
    for identity, item, passed, minimum, maximum in cases:
        loop = identity.startswith('cycle-')
        file = identity + '.glb'
        digest = sha(folder/file)
        manifest_rows.append(dict(base, id=identity, glb=file, sha256=digest, oppositionViews=views,
                                  animation=dict(duration=6., loop=loop)))
        measurements.append(dict(id=identity, sha256=digest, technical_pass=passed,
                                 minimum_edge=minimum, maximum_edge=maximum))
        times = (*REVIEW_TIMES, 1.916666666666667, 3.648, 4.083333333333333, 4.3, 5.35, 6., *extra_phases) if loop else (0., 3., 6.)
        times = sorted(set(times))
        browser[identity] = dict(indices=ids.tolist(), samples=[dict(time=t, positions=item.posed(t)[ids].tolist()) for t in times])

    draft = folder/'.manifest.pending'
    write_new(draft, dict(schema='hand-capabilities/1', cases=manifest_rows, web_study=True, diagnostic_study=study,
                         bilateral_allowed=False, human_approval='PENDING'))
    identity = sha(draft)
    write_new(folder/'lab-validation.json', dict(schema='hand-lab-validation/1', status=status,
              manifest_sha256=identity, cases=measurements))
    write_new(folder/'web-browser.json', dict(manifest_sha256=identity, cases=browser))
    write_new(folder/'opposition-validation.json', dict(report, manifest_sha256=identity))
    shutil.copytree(source_dir/'licenses', folder/'licenses')
    shutil.copy2(source_dir/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    draft.rename(folder/'manifest.json')


def build(run, angles, isolate, isolation_run=None, repair_web=False):
    source_dir, rows, clip = source()
    rig = ThumbRig(clip, rows['cycle-native'])
    mode = 'isolation' if isolate else 'cycle'
    prerequisite = None if isolate else prior_isolation(isolation_run, angles)
    folder = run_folder(run)
    folder.mkdir(exist_ok=False)
    control, raw, candidate, correction = export_pair(rig, source_dir/rows['cycle-native']['glb'], angles, folder, isolate,
                                                       separate_wrist=repair_web)
    if not isolate and sha(folder/'cycle-original.glb') != rows['cycle-native']['sha256']:
        raise ValueError('The animated comparison control was not copied byte-for-byte')
    checks = OppositionChecks(rig, correction['wrist_vertices'])
    reference = compare_reference(raw, rig, angles, isolate)
    raw_endpoint = checks.geometry(control.posed(3.), raw.posed(3.), True)
    print('Skeletal endpoint', 'PASS' if raw_endpoint['passed'] else 'PARTIAL',
          'outside displacement (um)', raw_endpoint['outside_m']*1e6, flush=True)
    geometry = screen(control, candidate, checks, isolate)
    wrist_geometry = geometry if repair_web else None
    if repair_web:
        if geometry['passed']:
            shutil.copyfile(folder/'cycle-wrist.glb', folder/'cycle-native.glb')
        else:
            print('Wrist-only cycle failed', len(geometry['failures']), 'samples. Diagnosing web strain.', flush=True)
            if geometry['proper_crossings'] or geometry['margin_crossings']:
                raise ValueError('Resolve thumb collisions in pose space before attempting web repair')
            candidate, correction['web'] = append_web_repair(candidate, checks, geometry['failures'], folder/'cycle-native.glb')
            geometry = screen(control, candidate, checks, isolate)
    preserved = verify_tracks(control, raw, candidate, rig)
    phases = [3.] if isolate else REVIEW_TIMES
    diagnostics, normals = [], []
    for time in phases:
        earlier, next_pose = control.posed(time), candidate.posed(time)
        diagnostics.append(dict(time=time, control=checks.contacts(earlier), candidate=checks.contacts(next_pose)))
        normals.append(dict(time=time, control=checks.normals(control, earlier, time),
                            candidate=checks.normals(candidate, next_pose, time)))
    # Only newly inverted normal witnesses implicate the opposition derivative.
    normals_pass = all(not (set(row['candidate']['reversed_vertices']) - set(row['control']['reversed_vertices']))
                       for row in normals)
    open_exact = bool(np.array_equal(control.posed(0.), candidate.posed(0.))) if not isolate else None
    status = 'PASS' if geometry['passed'] and reference['passed'] and normals_pass and open_exact is not False else 'PARTIAL'
    print(mode, status, 'edge', geometry['minimum_edge'], geometry['maximum_edge'],
          'failures', len(geometry['failures']), 'normal check', normals_pass, flush=True)

    options = [(mode, 'Isolated thumb opposition' if isolate else 'Open / close cycle')]
    if isolate:
        points = control.posed(0.)
        neutral = checks.geometry(points, points, True)
        control_status, control_edges = neutral['passed'], neutral['hand']
        control_min, control_max = control_edges['minimum'], control_edges['maximum']
    else:
        pinned_validation = json.loads((source_dir/'lab-validation.json').read_bytes())
        source_case = next(case for case in pinned_validation['cases'] if case['id'] == 'cycle-native')
        control_status = source_case['technical_pass']
        control_min, control_max = source_case['minimum_edge'], source_case['maximum_edge']
    cases = [(mode+'-original', control, control_status, control_min, control_max),
             (mode+'-native', candidate, status == 'PASS', geometry['minimum_edge'], geometry['maximum_edge'])]
    if not isolate:
        finger_cases, finger_options = copy_finger_controls(folder, source_dir, rows, checks)
        cases.extend(finger_cases)
        options.extend(finger_options)
    base = rows['cycle-native']
    study = dict(title='MPFB natural closure and thumb opposition', default_pose=mode, pose_options=options,
                 baseline_label='Rounded-knuckle control', candidate_label='Thumb-opposition derivative',
                 description='Bare hand with isolated thumb joints and a local wrist seam correction. Anatomy review pending. Handhold and bilateral blocked.',
                 report=REPORT, opposition_review=True)
    report = dict(schema='hand-opposition-validation/1', status=status,
              source_manifest_sha256=SOURCE_MANIFEST, source_cycle_sha256=base['sha256'],
              script_sha256=sha(Path(__file__)), isolated=isolate, isolation_prerequisite=prerequisite,
              angles_degrees=list(angles), angle_order=['CMC inward sweep', 'CMC volar lift', 'CMC axial rotation', 'MCP flexion', 'IP flexion'],
              actual_thumb_joint_chain=['wrist.L', *[clip.g['nodes'][node]['name'] for node in rig.nodes]],
              thumb_axes_local=[axis.tolist() for axis in rig.axes], correction=correction,
              uncorrected_endpoint=raw_endpoint, wrist_only_deformation=wrist_geometry, deformation=geometry, held_joint_and_surface_proof=preserved,
              reference=reference, normal_witnesses=normals, normal_pass=normals_pass, open_exact=open_exact,
              phase_contacts=diagnostics, visual='PENDING', human='PENDING', bilateral='BLOCKED', handhold='BLOCKED')
    write_comparison(folder, source_dir, base, rig, cases, review_views(rig, candidate), study, status, report)
    return status


def dense(run):
    folder = run_folder(run)
    report = json.loads((folder/'opposition-validation.json').read_bytes())
    manifest = folder/'manifest.json'
    if report['status'] != 'PASS' or report['isolated'] or report['manifest_sha256'] != sha(manifest):
        raise ValueError('Dense sample audit requires a passing preliminary animated comparison')
    rows = {row['id']: row for row in json.loads(manifest.read_bytes())['cases']}
    _, source_rows, clip = source()
    rig = ThumbRig(clip, source_rows['cycle-native'])
    control, candidate = (source_clip(folder, rows[f'cycle-{side}']) for side in ('original', 'native'))
    checks = OppositionChecks(rig, report['correction']['wrist_vertices'])
    output = folder/'opposition-dense.json'
    if output.exists():
        raise FileExistsError(output)
    result = screen(control, candidate, checks, False, dense_times=interval_times(candidate.times, 8))
    if sha(manifest) != report['manifest_sha256'] or any(sha(folder/rows[f'cycle-{side}']['glb']) != rows[f'cycle-{side}']['sha256']
                                                     for side in ('original', 'native')):
        raise ValueError('Dense validation inputs changed during the audit')
    write_new(output, dict(manifest_sha256=sha(manifest), candidate_sha256=rows['cycle-native']['sha256'], **result))
    return 'PASS' if result['passed'] else 'PARTIAL'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--angles', type=float, nargs=5, default=DEFAULT_ANGLES)
    parser.add_argument('--repair-web', action='store_true')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--isolate', action='store_true')
    action.add_argument('--from-isolation')
    action.add_argument('--dense', action='store_true')
    args = parser.parse_args()
    if args.repair_web and not args.from_isolation:
        parser.error('--repair-web requires a combined cycle from a passing isolated pose')
    status = dense(args.run) if args.dense else build(args.run, args.angles, args.isolate, args.from_isolation, args.repair_web)
    raise SystemExit(0 if status == 'PASS' else 2)
