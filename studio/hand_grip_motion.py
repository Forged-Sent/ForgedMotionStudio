"""Measure one fixed-shaft MPFB index corridor and an independent rigid control."""

import argparse
from copy import deepcopy
import csv
import json
import math
import shutil
from time import perf_counter

import numpy as np
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path
from hand_capabilities_validate import Clip, posed_vertices
from hand_contact_alignment import case_data, static_morphed_body
from hand_index_feasibility import write_json
from hand_index_pad_corrective import CONTROL, PINS, PadStudy, intact_shape
from hand_index_pad_diagnostics import enters_solid, face_margins
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_transverse_grip import CONTACT_BANDS, assemble, measure_case
from head_support_validate import box_pairs, equipment_triangles, penetration_depth, segment_triangle_hits
from heatsy_gltf import accessor, load, save


CHECKPOINT = '0f2ef3f'
ARCHIVE = output_path('index-pad-corrective-reviewed')
ARCHIVE_PINS = {
    'index-candidate.glb': '8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70',
    'manifest.json': 'd2f371477b0cf9d15a51c823ec4af3bdf26916743ca560e8158ca614565cffab',
    'validation.json': '9d8585aeec3cc0a9475bb1b6999f1dfeac49a9aae7d13cccd93ed0b9db0ad489',
    'robustness.json': '5805b289380c5688a437f7e80851176a0be18da53b8153ab038169733f1af54a',
    'feasibility.json': '1684a8244811c708fe8ec46df723aea811638edfa7413f257aa28978c129a5fa',
}
REGIONS = dict(palm=99, thumb=7, index=4, middle=5, ring=11, little=11)
JOINTS = dict(mcp='finger2-1.L', pip='finger2-2.L', dip='finger2-3.L')
KEYS = np.arange(17) / 8
PARITY_TIMES = (0., .1875, .5, .8125, 1., 1.1875, 1.5, 1.8125, 2.)
SAMPLE_TIMES = sorted(set(np.arange(129) / 64) | {1 + i / 256 for i in (-3, -2, -1, 1, 2, 3)})
RIGID_SHIFT = np.array([.002, .001, 0.])
PARITY_LIMIT_M = 1e-5
PROBES = (
    ('mcp', -.5, 1.), ('mcp', -.25, 1.), ('mcp', .25, 1.), ('mcp', .5, 1.),
    ('pip', -.4, 1.), ('pip', -.25, 1.), ('pip', -.125, 1.), ('pip', .125, 1.), ('pip', .25, 1.),
    ('dip', -.5, 1.), ('dip', -.35, 1.), ('dip', -.25, 1.),
    ('radial', -.10, 1.), ('radial', .10, 1.),
    ('activation', 0., 0.), ('activation', 0., .5), ('activation', 0., .85),
    ('dip', -.25, .95), ('mcp', .25, .95), ('mcp', -.25, .975),
)
DIAGNOSTICS = {
    ('pip', -.25, 1.): ('pip-extension', 'Index PIP extension −0.25°'),
    ('pip', .25, 1.): ('pip-crossing', 'Index PIP flexion +0.25°'),
    ('radial', -.10, 1.): ('radial-toward', 'Shaft displacement 0.10 mm toward pad'),
    ('radial', .10, 1.): ('radial-away', 'Shaft displacement 0.10 mm away from pad'),
    ('activation', 0., 0.): ('corrective-off', 'Localized corrective disabled'),
}


def phase(time):
    progress = np.clip((min(time, 2 - time) - .125) / .875, 0., 1.)
    return float((1 - math.cos(math.pi * progress)) / 2)


def corridor(fraction):
    """This activation rule is defined only inside the measured MCP interval."""
    if not 0. <= fraction <= 1.:
        raise ValueError('Outside the tested index corridor')
    return -.25 * fraction, 1. - .025 * fraction


def crossing_ids(points, tri, equipment):
    """Exact glTF triangle pair IDs under the existing proper-crossing rule."""
    body = points[tri]
    pairs = box_pairs(body, equipment)
    witnesses = []
    for start in range(0, len(pairs), 8192):
        indices = pairs[start:start+8192]
        a, b = body[indices[:, 0]], equipment[indices[:, 1]]
        margin = np.zeros(len(indices), dtype=bool)
        for k in range(3):
            for left, right in ((a, b), (b, a)):
                margin |= segment_triangle_hits(left[:, k], left[:, (k+1) % 3], right, proper=True)[1]
        witnesses.extend((int(i), int(j)) for i, j in indices[margin])
    return witnesses


def missing_patch_faces(result, local, study):
    missing = {}
    for region, retained in result['retained'].items():
        ids = sorted(set(retained['original_faces']) - set(retained['retained_faces']))
        if not ids:
            continue
        vertices = study.tri[ids]
        band = CONTACT_BANDS[region]
        _, _, gap, dot, exposed = face_margins(local[vertices], study.scene.polygon, study.scene.half, band)
        for i, face in enumerate(ids):
            samples = []
            for k in range(4):
                failed = [key for key, flag in (('gap', gap[i,k] > band), ('normal', dot[i,k] > -.5),
                                                ('shaft_exposure', not exposed[i,k])) if flag]
                if failed:
                    samples.append(dict(vertex=int(vertices[i,k]) if k < 3 else None, sample=k,
                                        gap_m=float(gap[i,k]), normal_dot=float(dot[i,k]), failures=failed))
            missing.setdefault(region, []).append(dict(face=face, vertices=vertices[i].tolist(), violations=samples))
    return missing


class GripMotion:
    def __init__(self):
        for folder, pins in ((ARCHIVE, ARCHIVE_PINS), (CONTROL, {'index-experiment.json':PINS['index-experiment.json']})):
            if any(digest(folder / name) != sha for name, sha in pins.items()):
                raise ValueError(f'Pinned grip evidence changed in {folder.name}')
        self.path = ARCHIVE / 'index-candidate.glb'
        self.base = case_data(self.path)
        self.names = self.base['clip'].by_name
        self.eq = self.names['Dumbbell']
        self.skin, node = next((i, n) for i, n in enumerate(self.base['g']['nodes']) if 'skin' in n)
        mesh = self.base['g']['meshes'][node['mesh']]
        if mesh['extras']['targetNames'] != ['CoupledGripReference', 'LittleFingerReach', 'FinalIndexReference', 'LocalizedIndexPad']:
            raise ValueError('Unexpected corrective stack')
        self.target = accessor(self.base['g'], self.base['b'], mesh['primitives'][0]['targets'][-1]['POSITION'])
        self.active = np.linalg.norm(self.target, axis=1) > 0
        self.data = static_morphed_body(self.base['g'], self.base['b'], self.base['data'])
        self.field = json.loads((ARCHIVE/'feasibility.json').read_bytes())['plan']
        self.radial = np.asarray(self.field['world_direction'])
        drivers = np.asarray(json.loads((CONTROL/'index-experiment.json').read_bytes())['rotation_driver_local'])
        self.drivers = {axis:drivers[i, :, i] for i, axis in enumerate(JOINTS)}
        self.archived = next(r for r in json.loads((ARCHIVE/'validation.json').read_bytes())['cases']
                             if r['id'] == 'index-candidate')
        self.study = PadStudy(self.base, assemble(), self.archived)
        self.tri = self.study.tri
        self.control_local = self.study.local(self.base['posed'])
        self.equipment_faces = equipment_triangles(self.base['g'], self.base['b'])
        self.index = np.unique(self.study.tissues['index'])
        dumbbell = self.base['g']['nodes'][self.eq]
        self.equipment_face_ids = [(i, j, v.tolist())
            for i, p in enumerate(self.base['g']['meshes'][dumbbell['mesh']]['primitives'])
            for j, v in enumerate(accessor(self.base['g'], self.base['b'], p['indices']).reshape(-1, 3))]

    def rotation(self, axis, degrees):
        q = self.base['g']['nodes'][self.names[JOINTS[axis]]]['rotation']
        return (Rotation.from_quat(q) * Rotation.from_rotvec(self.drivers[axis] * np.deg2rad(degrees))).as_quat()

    def pose(self, axis='activation', step=0., weight=1.):
        doc = deepcopy(self.base['g'])
        if axis in JOINTS:
            doc['nodes'][self.names[JOINTS[axis]]]['rotation'] = self.rotation(axis, step).tolist()
        if axis == 'radial':
            # The archived vector points from hand to shaft, so a negative
            # equipment displacement along it moves the shaft toward the hand.
            self.shift(doc, [self.eq], step * .001 * self.radial)
        elif axis == 'rigid':
            self.shift(doc, doc['scenes'][doc['scene']]['nodes'], step * RIGID_SHIFT)
        doc['nodes'][self.skin]['weights'] = [1., 1., 1., weight]
        world = {i:np.asarray(mat) for i, mat in Clip(doc, self.base['b']).world(0.).items()}
        data = {**self.data, 'attributes': {**self.data['attributes'],
                 'POSITION': self.data['attributes']['POSITION'] + (weight - 1.) * self.target}}
        return doc, world, posed_vertices(data, world)

    def shift(self, doc, roots, delta):
        for index in roots:
            if index in self.base['clip'].parent:
                raise ValueError('Translation requires a scene root')
            node = doc['nodes'][index]
            node['translation'] = (np.asarray(node.get('translation', [0., 0., 0.])) + delta).tolist()

    def measure(self, points, world, *, radial=False):
        eq = np.asarray(world[self.eq]); local = self.study.local(points, eq)
        displacement = np.linalg.norm(points - self.base['posed'], axis=1)
        active = self.active | (np.linalg.norm(local - self.control_local, axis=1) > 1e-9)
        if radial:
            active[self.index] = True
        row = self.study.evaluate(points, eq, active)
        row['patch_margins'] = {}
        for name, ids in self.study.held_faces.items():
            triangles = local[self.tri[ids]]
            _, _, gap, opposition, _ = face_margins(triangles, self.study.scene.polygon, self.study.scene.half, CONTACT_BANDS[name])
            row['patch_margins'][name] = dict(distance_m=float(CONTACT_BANDS[name] - gap.max()),
                normal_dot=float(-.5 - opposition.max()), exposed_span_m=float(self.study.scene.half - np.abs(triangles[:, :, 0]).max()))
        shape = self.study.shape(points, self.active)
        row['checks']['localized_shape'] = intact_shape(shape)
        row.update(passed=all(row['checks'].values()), shape=shape, peak_index_travel_m=float(displacement[self.index].max()),
                   wrist_forearm_world_change=max(float(abs(world[self.names[name]] - self.base['world'][self.names[name]]).max())
                                                   for name in ('wrist.L', 'lowerarm01.L', 'lowerarm02.L') if name in self.names))
        row['failures'] = dict(lost_patch_faces=missing_patch_faces(row, local, self.study),
                               proper_crossing_pairs=[], penetrating_vertices=[], faces_entering_shaft=[],
                               deformation_regions=[n for n in ('hand', 'wrist_boundary', 'thumb_web') if not row['deformation'][n]['passed']],
                               head_clearance=[n for n,v in row['head_gaps_m'].items() if not v > 0.])
        if row['equipment_crossings']:
            pairs = crossing_ids(local, self.tri, self.equipment_faces)
            if len(pairs) != row['equipment_crossings']:
                raise ValueError('Crossing pair IDs disagree with the inherited count')
            for i, j in pairs:
                prim, f, vertices = self.equipment_face_ids[j]
                row['failures']['proper_crossing_pairs'].append(dict(body_face=i, body_vertices=self.tri[i].tolist(),
                    equipment_face=j, equipment_primitive=prim, equipment_primitive_face=f, equipment_vertices=vertices))
        if row['penetration_m'] > 0.:
            depths = penetration_depth(local, self.study.scene.parts)
            row['failures']['penetrating_vertices'] = [dict(vertex=int(i), depth_m=float(depths[i])) for i in np.flatnonzero(depths > 0.)]
        if row['moved_faces_entering_shaft']:
            shaft = self.study.scene.parts[1]
            row['failures']['faces_entering_shaft'] = [dict(face=int(i), vertices=self.tri[i].tolist())
                for i in np.flatnonzero(active[self.tri].any(axis=1))
                if enters_solid(local[self.tri[i]], shaft['normals'], shaft['offsets'])]
        return row

    def append_motion(self, path):
        baseline_doc, baseline_bin = self.base['g'], self.base['b']
        if baseline_doc.get('animations'):
            raise ValueError('Expected an unanimated control')
        doc, blob = deepcopy(baseline_doc), bytearray(baseline_bin)
        turns, weights = zip(*(corridor(phase(t)) for t in KEYS))
        time = add(doc, blob, KEYS, 'SCALAR')
        rot = add(doc, blob, [self.rotation('mcp', angle) for angle in turns], 'VEC4')
        morph = add(doc, blob, np.array([[1., 1., 1., w] for w in weights]).ravel(), 'SCALAR')
        doc['animations'] = [dict(name='Fixed shaft index extension',
            samplers=[dict(input=time, output=i, interpolation='LINEAR') for i in (rot, morph)],
            channels=[dict(sampler=0, target=dict(node=self.names[JOINTS['mcp']], path='rotation')),
                      dict(sampler=1, target=dict(node=self.skin, path='weights'))])]
        save(path, doc, blob)
        written, binary = load(path)
        written.pop('animations')
        for key in ('accessors', 'bufferViews'):
            written[key] = written[key][:len(baseline_doc[key])]
        written['buffers'] = baseline_doc['buffers']
        if written != baseline_doc or not binary.startswith(baseline_bin):
            raise ValueError('Animation changed preserved geometry, nodes, or skin data')


def counts(row):
    return {name:len(row['contacts'][name]['patch_faces']) for name in REGIONS}


def parity_samples(folder, entry, samples, study):
    rows = []
    for i, (t, world, points) in enumerate(samples):
        path = folder / f'{entry["id"]}-{i}-surface.f32'
        np.asarray(points, dtype='<f4').tofile(path)
        joints = {name:world[idx][:3, 3].tolist() for name, idx in zip(study.base['data']['names'], study.base['data']['joints'])}
        equipment = np.asarray(world[study.eq])
        eq_path = folder / f'{entry["id"]}-{i}-equipment.f32'
        eq_points = np.unique(study.equipment_faces.reshape(-1, 3), axis=0) @ equipment[:3, :3].T + equipment[:3, 3]
        np.asarray(eq_points, dtype='<f4').tofile(eq_path)
        rows.append(dict(time=t, surface=path.name, sha256=digest(path), vertices=len(points), joints=joints,
                         equipment=equipment.tolist(), equipment_surface=eq_path.name, equipment_sha256=digest(eq_path)))
    return dict(id=entry['id'], glb=entry['glb'], glb_sha256=entry['sha256'], samples=rows)


def build(run):
    start = perf_counter()
    study = GripMotion()
    readback = measure_case(study.path, study.study.scene)
    for key in ('contact', 'heads', 'deformation', 'equipment_world'):
        if readback[key] != study.archived[key]:
            raise ValueError('Static geometry did not reproduce ' + key)
    baseline = study.measure(study.base['posed'], study.base['world'])
    _, _, no_delta = study.pose(weight=0.)
    displacement = float(np.linalg.norm(study.base['posed'] - no_delta, axis=1).max())
    if counts(baseline) != REGIONS or not baseline['passed'] or round(displacement * 1000, 3) != 1.198:
        raise ValueError('The pinned six-region control did not reproduce')

    folder = output_path(run)
    folder.mkdir()
    write_json(folder/'static-control.json', dict(checkpoint=CHECKPOINT, source_sha256=ARCHIVE_PINS,
        rotation_calibration_sha256=PINS['index-experiment.json'], corrective_peak_m=displacement, metrics=baseline))
    print('Static control PASS', flush=True)
    shutil.copyfile(study.path, folder/'control.glb')
    shutil.copyfile(ARCHIVE/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copytree(ARCHIVE/'licenses', folder/'licenses')
    registered = [('control', 'Exact six-region static grip', baseline, [(0., study.base['world'], study.base['posed'])])]
    probes = []
    for axis, step, weight in PROBES:
        doc, world, points = study.pose(axis, step, weight)
        metrics = study.measure(points, world, radial=axis == 'radial')
        probes.append(dict(axis=axis, offset=step, unit='mm' if axis == 'radial' else 'deg', weight=weight, **metrics))
        print(axis, step, weight, metrics['passed'], flush=True)
        if (axis, step, weight) in DIAGNOSTICS:
            case_id, title = DIAGNOSTICS[axis, step, weight]
            save(folder/(case_id+'.glb'), doc, study.base['b'])
            registered.append((case_id, title, metrics, [(0., world, points)]))
    write_json(folder/'sensitivity.json', dict(status='PARTIAL', reference='0f2ef3f', poses=probes,
        dip_positive='Unsampled because the archived 42 degree upper bound is already active.'))
    lookup = {(r['axis'], r['offset'], r['weight']):r for r in probes}
    if (lookup['pip', .25, 1.]['equipment_crossings'] != 5 or
        lookup['radial', -.1, 1.]['equipment_crossings'] != 5 or
        len(lookup['radial', -.1, 1.]['failures']['lost_patch_faces'].get('palm', [])) != 2 or
        len(lookup['radial', .1, 1.]['failures']['lost_patch_faces'].get('little', [])) != 2):
        raise ValueError('Archived PIP and shaft-offset failures did not reproduce')
    with (folder/'sensitivity.csv').open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('axis', 'offset', 'unit', 'coefficient', 'pass', *REGIONS, 'index_worst_mm', 'min_head_mm',
                         'penetration_mm', 'crossing_pairs', 'shaft_entry_faces', 'failed_checks'))
        for r in probes:
            writer.writerow((r['axis'], r['offset'], r['unit'], r['weight'], r['passed'], *counts(r).values(),
                1000*r['patch_sampling']['sample_max_m'], 1000*min(r['head_gaps_m'].values()), 1000*r['penetration_m'],
                r['equipment_crossings'], r['moved_faces_entering_shaft'], ', '.join(k for k,v in r['checks'].items() if not v)))

    rigid = []
    for f in np.linspace(0., 1., 5):
        doc, world, points = study.pose('rigid', f)
        relative = study.study.local(points, world[study.eq]) - study.control_local
        metrics = study.measure(points, world)
        error = float(np.linalg.norm(relative, axis=1).max())
        rigid.append(dict(fraction=f, relative_surface_error_m=error, metrics=metrics))
        if error > 1e-9 or not metrics['passed']:
            raise ValueError('Coherent rigid translation did not preserve contact')
    save(folder/'rigid-control.glb', doc, study.base['b'])
    registered.append(('rigid-control', 'Coherent translation of rig and dumbbell', metrics, [(0., world, points)]))
    write_json(folder/'rigid-control.json', dict(status='PASS', scope='Whole scene roots, no wrist or digit articulation or force test.',
                                                vector_world_m=RIGID_SHIFT.tolist(), samples=rigid))
    print('Rigid control PASS', flush=True)

    preflight = []
    for f in np.linspace(0., 1., 17):
        angle, weight = corridor(f)
        _, world, points = study.pose('mcp', angle, weight)
        preflight.append(dict(fraction=f, angle_degrees=angle, weight=weight, **study.measure(points, world)))
    write_json(folder/'corridor-preflight.json', dict(samples=preflight, eligible=all(r['passed'] for r in preflight)))
    if all(r['passed'] for r in preflight):
        motion = folder/'index-motion.glb'
        study.append_motion(motion)
        clip = LabClip(motion)
        path_rows, samples = [], []
        first, last = clip.posed(0.), clip.posed(2.)
        np.testing.assert_array_equal(first, last)
        static_error = float(np.linalg.norm(first - study.base['posed'], axis=1).max())
        if static_error >= PARITY_LIMIT_M:
            raise ValueError('Motion endpoints do not match the frozen static surface')
        frozen = set(study.base['world']) - {study.names[name] for name in JOINTS.values()}
        max_step, previous = 0., first
        evaluated = {}
        index_joint = study.names[JOINTS['mcp']]
        original = Rotation.from_quat(study.base['clip'].local(index_joint, 0.)[1])
        if len(clip.targets) != 4 or not np.all(clip.values[:, :3] == 1.):
            raise ValueError('The three existing correctives were changed')
        for t in SAMPLE_TIMES:
            world = {i:np.asarray(mat) for i, mat in clip.clip.world(t).items()}
            if any(not np.array_equal(world[i], study.base['world'][i]) for i in frozen):
                raise ValueError('An equipment or non-index transform changed')
            quaternion = np.asarray(clip.clip.local(index_joint, t)[1], dtype=float)
            deviation = (original.inv() * Rotation.from_quat(quaternion)).as_rotvec(degrees=True)
            angle = float(deviation @ study.drivers['mcp'])
            if not -.25001 <= angle <= .00001 or np.linalg.norm(deviation - angle * study.drivers['mcp']) > .00001:
                raise ValueError('Decoded joint has left its calibrated extension interval')
            weight = float(np.interp(t, clip.times, clip.values[:, 3]))
            # Returning poses may share a full geometry evaluation only if
            # their decoded joint rotation and corrective weight match exactly.
            key = (*quaternion, weight)
            if key not in evaluated:
                current = clip.posed(t)
                evaluated[key] = current, study.measure(current, world)
            current, metrics = evaluated[key]
            max_step = max(max_step, float(np.linalg.norm(current - previous, axis=1).max()))
            previous = current
            path_rows.append(dict(time=t, angle_degrees=angle, localized_weight=weight, **metrics))
            if t in PARITY_TIMES:
                samples.append((t, world, current))
        passed = all(r['passed'] for r in path_rows)
        write_json(folder/'path.json', dict(status='PASS' if passed else 'FAIL', frames=len(path_rows),
            duration_s=2., keys=len(KEYS), exact_same_endpoints=True, endpoint_static_error_m=static_error,
            peak_step_m=max_step, distinct_decoded_geometries=len(evaluated), samples=path_rows, geometry_seconds=perf_counter()-start))
        if passed:
            registered.append(('index-motion', 'Fixed-shaft index extension', path_rows[-1], samples))
        else:
            motion.rename(folder/'rejected-index-motion.glb')
        print('Decoded motion', 'PASS' if passed else 'FAIL', len(path_rows), flush=True)

    template = next(row for row in json.loads((ARCHIVE/'manifest.json').read_bytes())['cases']
                    if row['id']=='index-candidate')
    entries, parity = [], []
    for case_id, title, metrics, samples in registered:
        filename = case_id+'.glb'
        entry = {key:template[key] for key in ('focus', 'contextFocus', 'contextDistance', 'handFrame', 'fingerFocus', 'wristFocus')}
        entry.update(id=case_id, name=title, glb=filename, sha256=digest(folder/filename), contactDistance=.31,
                     notes='Experimental transverse grip. Exercise and human approval remain pending.')
        if case_id == 'control':
            entry['contactDiagnostics'] = template['contactDiagnostics']
            if entry['sha256'] != ARCHIVE_PINS['index-candidate.glb']:
                raise ValueError('Static control copy changed')
        if case_id == 'index-motion':
            entry.update(animation=dict(duration=2., fps=30), fingerFocus=study.base['posed'][65931].tolist(),
                         notes='Fixed dumbbell. Only the left index MCP is driven through 0.25 degrees of extension and back. Experimental, movement feasibility PARTIAL.')
        parity.append(parity_samples(folder, entry, samples, study))
        entries.append(entry)
    write_json(folder/'manifest.json', dict(schema='hand-capabilities/1', side='L', bilateral_allowed=False, cameraDistance=.52, cases=entries))
    write_json(folder/'parity-samples.json', dict(manifest_sha256=digest(folder/'manifest.json'), cases=parity))
    print('Geometry build seconds', round(perf_counter()-start, 3), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='grip-motion-reviewed')
    build(parser.parse_args().run)
