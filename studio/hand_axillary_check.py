"""Read the held arm's entire incident shell, including shared-corner piercings and shader normals."""

import argparse

import numpy as np

from hand_axillary_support import PARENT, PINS, hinge_edges
from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data
from hand_coupled_grip_ik import skinned_mesh
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_held_reference import MAX_FOLD_INCREASE_DEG, fold_angles, fold_edges
from hand_elbow_surface import SurfaceField, read
from hand_grip_motion import PARITY_LIMIT_M
from hand_index_feasibility import write_json
from hand_upper_limb_reference import support
from hand_upper_limb_support import load_checkpoint
from heatsy_gltf import accessor
from squat_pelvis_shape import signed_angles
from squat_residual_audit import SCREENS, incident_pairs
from squat_residual_shape import opposed_corners


# Endpoint with matched neutral/held imports and 320/960 px engineering visual review.
HELD_SHA = '61aed680d5a8dd822d8d4a205b209bc2926d83efc08ac610f252302827113a69'


class ArmShell:
    def __init__(self, field, mask, source, parent, model):
        self.tri = field.tri
        self.welded_tri = field.weld[self.tri]
        self.outside = ~mask[self.tri].any(axis=1)
        self.faces = np.flatnonzero(~self.outside)
        self.material = prepare_deformation(source['data']['attributes']['POSITION'], self.tri[self.faces],
                                            np.ones(len(mask), bool))
        self.hinges = fold_edges(field, mask)
        self.common = hinge_edges(self.tri, field.weld, self.hinges)
        self.original = fold_angles(source['posed'], self.tri, self.hinges)
        self.parent = self.angles(parent['posed'])
        data = model['data']
        mesh = skinned_mesh(model['g'])
        normals = data['attributes']['NORMAL'].astype(float)
        node = next(n for n in model['g']['nodes'] if 'skin' in n)
        for w, target in zip(node.get('weights', mesh['weights']), mesh['primitives'][0]['targets']):
            if w and 'NORMAL' in target:
                normals += w*accessor(model['g'], model['b'], target['NORMAL'])
        self.shading = {**data, 'attributes': {**data['attributes'], 'NORMAL': normals}}

    def angles(self, points):
        return signed_angles(points, self.tri, self.hinges, self.common)

    def measure(self, points, world):
        pairs = incident_pairs(points, self.tri, self.welded_tri, self.faces, self.outside)
        signs = opposed_corners(self.shading, world, points, self.faces)
        normals = np.column_stack((self.faces[np.where(signs)[0]], np.where(signs)[1]))
        angle = self.angles(points)
        added = abs(angle) - self.original
        parent_turn = abs((angle - self.parent + 180) % 360 - 180)
        local = measure_deformation(points, self.material)
        maximum = float(added.max())
        turn = float(parent_turn.max())
        return dict(faces=len(self.faces), hinges=len(angle),
                    crossings={name:[list(pair) for pair in sorted(found)] for name, found in zip(SCREENS, pairs)},
                    opposed_corners=normals.tolist(), strain=local,
                    max_added_fold_deg=maximum, max_added_pair=self.hinges[added.argmax()].tolist(),
                    max_signed_parent_change_deg=turn, max_signed_pair=self.hinges[parent_turn.argmax()].tolist(),
                    passed=bool(not any(pairs) and not len(normals) and local['passed']
                                and max(maximum, turn) <= MAX_FOLD_INCREASE_DEG))


def verified_consumers(folder, filenames=None):
    if filenames is None:
        filenames = {'control':'held.glb', 'bind':'bind.glb'}
    manifest = read(folder/'manifest.json')
    mh, ph = (digest(folder/f) for f in ('manifest.json', 'parity-samples.json'))
    samples = read(folder/'parity-samples.json')
    if (len(samples['cases']) != len(filenames) or len(manifest['cases']) != len(filenames)
            or samples['manifest_sha256'] != mh or {r['id']: r['glb'] for r in samples['cases']} != filenames
            or {r['id']: r['glb'] for r in manifest['cases']} != filenames):
        raise ValueError('Unexpected parity cases')
    cases = {row['id']:digest(folder/row['glb']) for row in manifest['cases']}
    if any(cases[row['id']] != row['sha256'] for row in manifest['cases']):
        raise ValueError('Unexpected manifest asset')
    expected = {r['id']:[s['time'] for s in r['samples']] for r in samples['cases']}
    reports = {}
    for name, field in [('blender-parity.json', 'equipment_center_m'), ('capture/browser.json', 'equipment_matrix_error')]:
        report = read(folder/name)
        if (report['status'] != 'PASS' or report['tolerance_m'] != PARITY_LIMIT_M or
                report['manifest_sha256'] != mh or report['samples_sha256'] != ph or
                {c['id']:c['glb_sha256'] for c in report['cases']} != cases):
            raise ValueError(f'Stale or failing {name}')
        for row in report['cases']:
            if not row['passed'] or not row['samples'] or [r['time'] for r in row['samples']] != expected[row['id']]:
                raise ValueError(f'Missing consumer samples in {name}')
            for sample in row['samples']:
                if not sample['passed'] or any(not 0 <= sample[k] < PARITY_LIMIT_M
                                               for k in ('surface_m', 'joint_m', 'equipment_m', field)):
                    raise ValueError(f'Consumer exceeds tolerance in {name}')
        reports[name] = digest(folder/name)
    files = list(filenames.values())
    if 'bind' in filenames:
        files.append('source-bind.glb')
    for f in files:
        path = folder/(f+'.gltf.json')
        result = read(path)
        if result['issues']['numErrors'] or result['glb_sha256'] != digest(folder/f):
            raise ValueError(f'glTF validation failed for {f}')
        reports[path.name] = digest(path)
    return reports


def record_once(path, report):
    if path.exists():
        if read(path) != report:
            raise FileExistsError(f'Preserving different evidence at {path}')
    else:
        write_json(path, report)


def viewer_record(folder, decisions, evidence):
    rows = [dict(id=item['id'], glb_sha256=item['sha256'], technical_pass=decisions[item['id']][0],
                 status=decisions[item['id']][1]) for item in read(folder/'manifest.json')['cases']]
    record_once(folder/'validation.json', dict(schema='hand-capabilities-validation/1',
                manifest_sha256=digest(folder/'manifest.json'), evidence=evidence, cases=rows))


def qualified(run):
    folder = output_path(run)
    record = read(folder/'held-readback.json')
    if (digest(folder/'held.glb') != HELD_SHA or record['held_sha256'] != HELD_SHA
            or record['status'] != 'PASS' or record['geometry_sha256'] != digest(folder/'geometry.json')
            or record['consumers'] != verified_consumers(folder)):
        raise ValueError('The required held endpoint and its verified consumers must pass first')
    return folder


def check(run):
    folder = output_path(run)
    reports = verified_consumers(folder)
    geometry = read(folder/'geometry.json')
    source, _, witnesses = load_checkpoint()
    if digest(PARENT/'held.glb') != PINS['held.glb'] or geometry['bending']['inputs'] != PINS:
        raise ValueError('Unexpected parent of the axillary correction')
    for name, sha in geometry['assets'].items():
        if digest(folder/name) != sha:
            raise ValueError(f'Unexpected geometry input {name}')
    parent, model = (case_data(path/'held.glb') for path in (PARENT, folder))
    if model['g'] != parent['g']:
        raise ValueError('The lattice glTF structure changed')
    attr = skinned_mesh(model['g'])['primitives'][0]['attributes']['WEIGHTS_0']
    view = model['g']['bufferViews'][model['g']['accessors'][attr]['bufferView']]
    start, size = view['byteOffset'], view['byteLength']
    if parent['b'][:start] != model['b'][:start] or parent['b'][start+size:] != model['b'][start+size:]:
        raise ValueError('Binary changes outside the body skin weights')
    changed = (model['data']['attributes']['WEIGHTS_0'] != parent['data']['attributes']['WEIGHTS_0']).any(axis=1)
    np.testing.assert_array_equal(parent['posed'][~changed], model['posed'][~changed])
    field = SurfaceField()
    support_ids, _, _ = support(field, source, witnesses)
    shell = ArmShell(field, support_ids >= 0, source, parent, model).measure(model['posed'], model['world'])
    displacement = np.linalg.norm(model['posed']-parent['posed'], axis=1)
    bind_pass = all(0 <= geometry[key] < PARITY_LIMIT_M for key in
                    ('bind_error_m', 'bind_vs_original_m', 'bind_vs_position_m'))
    passed = bool(geometry['geometry_pass'] and bind_pass and shell['passed'])
    report = dict(status='PASS' if passed else 'PARTIAL', held_sha256=digest(folder/'held.glb'),
                  geometry_sha256=digest(folder/'geometry.json'), consumers=reports,
                  parent_sha256=PINS['held.glb'], changed_rows=int(changed.sum()),
                  changed_welds=len(np.unique(field.weld[changed])), peak_displacement_mm=float(1000*displacement.max()),
                  peak_vertex=int(displacement.argmax()), shell=shell, human_review='pending')
    record_once(folder/'held-readback.json', report)
    viewer_record(folder, {'control':(passed, 'held arm geometry and parity'),
                           'bind':(bind_pass, 'neutral bind correspondence')},
                  {'held-readback.json':digest(folder/'held-readback.json')})
    print(report['status'], 'changed welds', report['changed_welds'], 'maximum signed change', shell['max_signed_parent_change_deg'])
    return passed


def rejected_probe(run):
    folder = output_path(run)
    if (folder/'swivel.json').is_file():
        name, trial, filename, key = 'swivel.json', 'swivel', 'swivel.glb', 'arc_sha256'
    else:
        name, trial, filename, key = 'peak.json', 'material-peak', 'peak.glb', 'peak_sha256'
    report = read(folder/name)
    if (report['held_sha256'] != HELD_SHA or digest(folder/'held.glb') != HELD_SHA or
            report[key] != digest(folder/filename) or report['geometry_status'] != 'PARTIAL'):
        raise ValueError('Expected the measured, rejected swivel diagnostic')
    evidence = verified_consumers(folder, {'control':'held.glb', trial:filename})
    evidence[name] = digest(folder/name)
    viewer_record(folder, {'control':(True, 'qualified static hold'),
                           trial:(False, 'expanded arm geometry')}, evidence)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--record-rejection', action='store_true', help='Show a measured swivel rejection in the local viewer')
    args = parser.parse_args()
    if args.record_rejection:
        rejected_probe(args.run)
    else:
        raise SystemExit(0 if check(args.run) else 2)
