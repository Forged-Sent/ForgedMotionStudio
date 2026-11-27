"""Fixed-skin, finger-specific MCP closure; no grasp solver or anatomy approval.

All contact regions are neutral-geometry proxies, fixed before evaluating poses.
The endpoint is a bounded research candidate, not an object-independent grip.
"""
import argparse
import json
import time
import numpy as np
from hand_flexion_contours import profiles, closed_target, build_comparison, append_cycles
from hand_mcp_web import POSES, run_folder
from hand_deformation_lab import SOURCE, worlds, unit, masks, sha
from hand_reference_contours import hybrid
from hand_cycle_validate import prepare_deformation, measure_deformation
from hand_lab_validate import self_crossings, LabClip
from head_support_validate import point_triangle_distances, nearest_surface
from hand_capabilities_validate import POSITION_TOLERANCE_M


MCP_INCREMENTS = {2: 0., 3: 6., 4: 2., 5: 2.5}


def target():
    result = closed_target()
    for digit, increment in MCP_INCREMENTS.items():
        result[f'finger{digit}-1.L'] += increment
    return result


def distribution(values):
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
        raise ValueError('Expected nonempty finite diagnostic samples')
    return dict(minimum=float(values.min()), median=float(np.median(values)),
                p90=float(np.quantile(values, .9)), maximum=float(values.max()))


def isolation_metrics(posed, baseline, regions):
    if posed.shape != baseline.shape or not np.isfinite(posed).all() or not np.isfinite(baseline).all():
        raise ValueError('Invalid isolation correspondence')
    delta = posed - baseline
    outside = ~regions['hand']
    component = np.max(abs(delta), axis=1)
    maximum = float(component[outside].max())
    thumb = float(component[regions['thumb']].max())
    return dict(outside_max_component_m=maximum,
                outside_max_euclidean_m=float(np.linalg.norm(delta[outside], axis=1).max()),
                vertices_over_tolerance=np.flatnonzero(outside & (component >= POSITION_TOLERANCE_M)).tolist(),
                thumb_max_component_m=thumb, tolerance_m=POSITION_TOLERANCE_M,
                passed=bool(maximum < POSITION_TOLERANCE_M and thumb == 0),
                scope='Existing unaffected-surface componentwise <10um gate; comparison at identical phase. Thumb additionally requires exact equality.')


class PalmDiagnostics:
    """Fixed, seam-deduplicated proxy patches, not anatomical contact labels."""
    def __init__(self, state):
        self.state = state
        case, data, translations, runtime = state
        self.rest = data['attributes']['POSITION']
        self.tri = data['tri']
        _, self.weld = np.unique(np.round(self.rest, 7), axis=0, return_inverse=True)
        self.regions = masks(case['data'], 'L')
        self.faces = self.tri[np.all(self.regions['hand'][self.tri], axis=1)]
        self.prepared = prepare_deformation(self.rest, self.tri, self.regions['hand'])
        neutral = hybrid(case, data, translations, {}, runtime)
        world = worlds(case, {}, translations=translations)
        nodes = case['clip'].by_name
        root = world[nodes['finger3-1.L']]
        along = unit(world[nodes['finger3-2.L']][:3, 3] - root[:3, 3])
        self.volar = unit(np.cross(root[:3, :3] @ case['axes']['finger3-1.L'], along))
        vn, fn = self.normals(neutral)
        palm = np.all(self.regions['palm'][self.tri], axis=1)
        self.palm_all = np.flatnonzero(palm)
        self.palm_faces = np.flatnonzero(palm & (fn @ self.volar > .35))
        self.pads, self.tips = {}, {}
        attrs = data['attributes']; bind = np.linalg.inv(data['ibm'])
        for digit in range(2, 6):
            joint = data['names'].index(f'finger{digit}-3.L')
            mass = np.sum(attrs['WEIGHTS_0'] * (attrs['JOINTS_0'] == joint), axis=1)
            owned = mass > .99
            longitudinal = (self.rest - bind[joint, :3, 3]) @ bind[joint, :3, 1]
            span = np.ptp(longitudinal[owned])
            if span < 1e-8: raise ValueError('Degenerate distal segment')
            fraction = (longitudinal - longitudinal[owned].min()) / span
            pad = owned & (fraction >= .35) & (fraction <= .90) & (vn @ self.volar > .35)
            ids = np.flatnonzero(pad)
            _, first = np.unique(self.weld[ids], return_index=True)
            self.pads[digit] = ids[np.sort(first)]
            # Keep the prior exported-sample metric exactly for historical comparison.
            self.tips[digit] = np.flatnonzero(owned & (longitudinal >= np.quantile(longitudinal[owned], .95)))
        if not len(self.palm_faces) or any(not len(ids) for ids in self.pads.values()):
            raise ValueError('Empty proxy contact region')

    def normals(self, posed):
        posed = np.asarray(posed)
        if posed.shape != self.rest.shape or not np.isfinite(posed).all():
            raise ValueError('Invalid diagnostic surface')
        triangles = posed[self.tri]
        face = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        vertex = np.zeros((self.weld.max() + 1, 3))
        for corner in range(3): np.add.at(vertex, self.weld[self.tri[:, corner]], face)
        vertex /= np.maximum(np.linalg.norm(vertex, axis=1)[:, None], 1e-30)
        face /= np.maximum(np.linalg.norm(face, axis=1)[:, None], 1e-30)
        return vertex[self.weld], face

    def regions_record(self):
        return dict(pad_vertices={d: ids.tolist() for d, ids in self.pads.items()},
                    terminal_vertices={d: ids.tolist() for d, ids in self.tips.items()},
                    palm_face_ids=self.palm_faces.tolist(), neutral_volar=self.volar.tolist(),
                    scope='Neutral geometry proxies. Pads: distal ownership>0.99, longitudinal35..90%, normal dot>0.35; welded duplicates removed. Palm: majority-palm faces, normal dot>0.35. Not anatomical segmentation.')

    def contact(self, posed):
        vertex_normals, face_normals = self.normals(posed)
        palm_triangles = posed[self.tri[self.palm_faces]]
        result = {}
        for digit, ids in self.pads.items():
            distances = point_triangle_distances(posed[ids], palm_triangles)
            nearest = distances.argmin(axis=1)
            face_ids = self.palm_faces[nearest]
            gaps = distances[np.arange(len(ids)), nearest]
            dots = np.sum(vertex_normals[ids] * face_normals[face_ids], axis=1)
            signed = np.sum((posed[ids] - posed[self.tri[face_ids, 0]]) * face_normals[face_ids], axis=1)
            result[digit] = dict(
                terminal_mm=distribution(nearest_surface(posed[self.tips[digit]], posed[self.tri[self.palm_all]]) * 1000),
                pad_mm=distribution(gaps * 1000), pad_samples=len(ids),
                nearest_face_ids=face_ids.tolist(), opposing_normal_dot=distribution(dots),
                signed_nearest_plane_mm=distribution(signed * 1000),
                fraction_within_5mm=float(np.mean(gaps <= .005)),
                fraction_opposed=float(np.mean(dots < -.5)))
        return result

    def evaluate(self, angles):
        posed = hybrid(*self.state[:3], angles, self.state[3])
        baseline = hybrid(*self.state[:3], closed_target(), self.state[3])
        deformation = measure_deformation(posed, self.prepared)
        crossing = self_crossings(posed, self.faces, self.weld)
        isolation = isolation_metrics(posed, baseline, self.regions)
        local = bool(deformation['passed'] and crossing['proper'] == 0 and crossing['margin'] == 0)
        return dict(angles=angles, deformation=deformation, crossings=crossing,
                    contact=self.contact(posed), isolation=isolation,
                    geometric_screen_pass=local, technical_pass=local and isolation['passed'])


def write_new(path, value):
    # Exclusive creation preserves previous experiments and failed evidence.
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def build(run):
    state = profiles()[0]['plane']
    pairs = {mode: (('baseline', angles), ('candidate', angles)) for mode, angles in
             [('open', {}), ('pip', {'finger3-2.L': 90}), ('pipdip', POSES['pipdip'])]}
    pairs['full'] = (('baseline', closed_target()), ('candidate', target()))
    study = dict(title='Finger-specific palm closure',
                 description='Closure-only candidate: opposite-hand skin influence causes an isolation failure. PIP/DIP, thumb, mesh and weights stay fixed. Candidate is not promoted; Handhold and bilateral blocked.',
                 baseline_label='Previous coupled closure', candidate_label='Finger-specific MCP candidate',
                 pose_options=[['open', 'Preserved open hand'], ['pip', 'Preserved PIP'],
                               ['pipdip', 'Preserved PIP/DIP'], ['full', 'Finger-specific closure']],
                 default_pose='full', report='../docs/HAND_PALM_CLOSURE_REVIEW.md')
    build_comparison(run, dict(baseline=state, candidate=state), pairs, study)
    publish_isolation(run)


def probe(run):
    out = run_folder(run)
    diagnostic = PalmDiagnostics(profiles()[0]['plane'])
    rows = []
    for digit in range(2, 6):
        for increment in (0, 1, 2, 3, 4, 5, 6, 8):
            angles = closed_target(); angles[f'finger{digit}-1.L'] += increment
            row = diagnostic.evaluate(angles)
            rows.append(dict(digit=digit, increment=increment, **row))
            print(digit, increment, row['geometric_screen_pass'], flush=True)
    endpoint = diagnostic.evaluate(target())
    write_new(out/'palm-probe.json', dict(schema='hand-palm-probe/1', source_sha256=sha(SOURCE),
              script_sha256=sha(__file__), regions=diagnostic.regions_record(), probes=rows,
              baseline=diagnostic.evaluate(closed_target()), candidate=endpoint,
              status='PASS' if endpoint['technical_pass'] else 'PARTIAL',
              scope='Endpoint selection screen only; unsigned patch distances and signed nearest-face planes are not contact/penetration acceptance. No human approval.'))


def cycles(run):
    state = profiles()[0]['plane']
    append_cycles(run, [('original', state, closed_target()), ('native', state, target())])
    publish_isolation(run)


def publish_isolation(run):
    """Add whole-surface results to this new run's viewer-bound validation.

    Called during construction, once after statics and again after appending the
    cycles. Prior runs are not inputs to this writer. Local bake reports retain
    their narrower geometry/parity scope.
    """
    out = run_folder(run)
    validation = json.loads((out/'lab-validation.json').read_text())
    manifest = json.loads((out/'manifest.json').read_text())
    if validation['manifest_sha256'] != sha(out/'manifest.json'):
        raise ValueError('Stale isolation input manifest')
    if manifest['diagnostic_study']['report'] != '../docs/HAND_PALM_CLOSURE_REVIEW.md':
        raise ValueError('Isolation results require a palm-closure run')
    regions = PalmDiagnostics(profiles()[0]['plane']).regions
    records = []
    for row in manifest['cases']:
        path = out/row['glb']
        if sha(path) != row['sha256']: raise ValueError('Changed isolation input')
        baseline_row = next(r for r in manifest['cases'] if r['id'] == row['id'].split('-')[0]+'-original')
        baseline_path = out/baseline_row['glb']
        if sha(baseline_path) != baseline_row['sha256']: raise ValueError('Changed isolation baseline')
        clip, baseline = LabClip(path), LabClip(baseline_path)
        times = (0., 1.5, 3., 4.5, 6.) if row['animation']['loop'] else (3.,)
        samples = [dict(time=t, **isolation_metrics(clip.posed(t), baseline.posed(t), regions)) for t in times]
        passed = all(s['passed'] for s in samples)
        record = next(r for r in validation['cases'] if r['id'] == row['id'])
        record.setdefault('local_geometry_pass', record['technical_pass'])
        record['isolation_pass'] = passed
        record['technical_pass'] = record['local_geometry_pass'] and passed
        record['scope'] = 'Local deformation plus unchanged unaffected-surface gate; dense collisions are reported separately.'
        records.append(dict(id=row['id'], sha256=row['sha256'], baseline_sha256=baseline_row['sha256'], samples=samples, passed=passed))
    validation['status'] = 'PASS' if all(r['technical_pass'] for r in validation['cases']) else 'PARTIAL'
    # Update only the newly constructed run's manifest-bound validation record.
    (out/'lab-validation.json').write_text(json.dumps(validation, indent=2, allow_nan=False))
    (out/'isolation-validation.json').write_text(json.dumps(dict(status=validation['status'],
        cases=records, script_sha256=sha(__file__), manifest_sha256=sha(out/'manifest.json')), indent=2, allow_nan=False))


def validate(run):
    """Additional decoded collision screen across closure, denser near contact."""
    out = run_folder(run); diagnostic = PalmDiagnostics(profiles()[0]['plane'])
    report = dict(schema='hand-palm-validation/1', status='PARTIAL', cases=[],
                  regions=diagnostic.regions_record(), script_sha256=sha(__file__),
                  scope='61 times across the cycle plus81 closing times from2.0..2.8s. Proper AND0.1mm-margin counts retained. Finite sampling excludes continuous collision/containment/coplanar guarantees.')
    times = np.unique(np.round(np.r_[np.linspace(0, 6, 61), np.linspace(2, 2.8, 81)], 8))
    for variant in ('original', 'native'):
        path = out/f'cycle-{variant}.glb'; clip = LabClip(path); start = time.perf_counter()
        baseline = LabClip(out/'cycle-original.glb')
        collisions = []; failed = []; isolation = []
        for value in times:
            posed = clip.posed(float(value)); crossings = self_crossings(posed, diagnostic.faces, diagnostic.weld)
            deformation = measure_deformation(posed, diagnostic.prepared)
            isolation.append(dict(time=float(value), **isolation_metrics(posed, baseline.posed(float(value)), diagnostic.regions)))
            collisions.append(dict(time=float(value), **crossings))
            if not deformation['passed']: failed.append(dict(time=float(value), **deformation))
        local = not failed and all(c['proper'] == 0 and c['margin'] == 0 for c in collisions)
        unaffected = all(r['passed'] for r in isolation)
        report['cases'].append(dict(id=path.stem, sha256=sha(path), samples=len(times),
            collisions=collisions, deformation_failures=failed,
            endpoint_contact=diagnostic.contact(clip.posed(3)), isolation=isolation,
            local_geometry_pass=local, unaffected_pass=unaffected, passed=local and unaffected,
            seconds=time.perf_counter()-start))
        print(path.stem, local, unaffected, len(times), flush=True)
    report['status'] = 'PASS' if all(row['passed'] for row in report['cases']) else 'PARTIAL'
    write_new(out/'palm-validation.json', report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--run', required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--probe', action='store_true'); mode.add_argument('--cycles', action='store_true')
    mode.add_argument('--validate', action='store_true'); args = parser.parse_args()
    (probe if args.probe else cycles if args.cycles else validate if args.validate else build)(args.run)
