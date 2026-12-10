"""Measure folded skin from the exported GLB at pose keys and midpoints."""

import argparse
import json

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_fold_study import SCHEMA, WEB_POSE_FILES, ARCHIVED, inputs, load_basis, output, pinned, web_setup
from athlete_hand_surface import crossings
from hand_capabilities_validate import preservation
from hand_cycle_validate import prepare_deformation
from hand_fold_basis import MAX_PROJECTION_M
from hand_lab_validate import LabClip
from hand_skin_basis import json_file


LIMIT_M = 1e-5
THRESHOLDS = dict(edge_floor=.5, edge_ceiling=2., face_area_floor=.1, minimum_rest_edge_m=.0005,
                  position_m=LIMIT_M, corrective_displacement_m=MAX_PROJECTION_M)


def verify_build(out):
    build = json.loads((out/'build.json').read_bytes())
    refs, notices = inputs()
    if (build['schema'] != SCHEMA or build['sources'] != refs or set(build['cases']) != {'archived', 'asynchronous'}
            or build['basis'] != [fingerprint(out/'basis'/name) for name in ('fold.json', 'fold.npz')]
            or build['notices'] != [fingerprint(out/'licenses'/name) for name in notices]
                + [fingerprint(out/'ATTRIBUTION.md')]):
        raise ValueError('Incomplete fold build or changed evidence')
    named = ('control', 'supported', 'poses')
    for key, file in zip(named, ('control.glb', 'supported.glb', 'angles.json'), strict=True):
        if build['cases']['archived'][key] != pinned(ARCHIVED/file, WEB_POSE_FILES[file]):
            raise ValueError('Unexpected archived holdout')
    for row in build['cases'].values():
        if set(row) != set(named) | {'corrected'}:
            raise ValueError('Expected original, supported and corrected evidence')
        for ref in row.values():
            verify_file(ref, ROOT)
    return build


def same_skeletal_tracks(a, b):
    return a.keys() == b.keys() and all(
        tracks.keys() == b[node].keys() and all(
            mode == b[node][target][2] and np.array_equal(keys, b[node][target][0])
            and np.array_equal(values, b[node][target][1])
            for target, (keys, values, mode) in tracks.items()) for node, tracks in a.items())


def isolated(control, supported, corrected, weights, movable, pinned):
    """Verify topology, skin, morph support and exact skeletal track identity."""
    for model in (supported, corrected):
        for key in ('nodes', 'skins', 'materials', 'textures', 'images', 'scenes', 'scene'):
            if model.g.get(key) != control.g.get(key):
                raise ValueError(f'Fold candidate changes inherited {key}')
        attributes = model.data['attributes']
        if not np.array_equal(attributes['WEIGHTS_0'], weights):
            raise ValueError('Unexpected supported weights')
        original = {**attributes, 'WEIGHTS_0': control.data['attributes']['WEIGHTS_0']}
        preservation({**model.data, 'attributes': original}, control.data)
    s, f = (model.g['animations'][0] for model in (supported, corrected))
    if (not same_skeletal_tracks(control.clip.tracks, supported.clip.tracks)
            or s['channels'] != f['channels'][:-1] or s['samplers'] != f['samplers'][:-1]
            or f['channels'][-1]['target']['path'] != 'weights' or not corrected.b.startswith(supported.b)
            or control.targets or supported.targets or not corrected.targets):
        raise ValueError('Fold export changed a skeletal track')
    moved = np.logical_or.reduce([np.any(target != 0., axis=1) for target in corrected.targets])
    changed_weights = np.any(control.data['attributes']['WEIGHTS_0'] != weights, axis=1)
    if not moved.any() or np.any(moved & ~movable) or np.any((moved | changed_weights)[pinned]):
        raise ValueError('Fold correction escaped its movable shell or altered palm/pad weights')
    return moved


class Measurement:
    def __init__(self, support, mask):
        self.edges, self.lengths, self.faces, areas = prepare_deformation(support.rest, support.tri, mask)
        eligible = areas > 1e-12
        self.faces, self.areas = self.faces[eligible], areas[eligible]
        if not len(self.faces) or not len(self.edges):
            raise ValueError('Empty strain measurement')

    def sample(self, points, time, stats):
        i, j = self.edges.T
        length = np.linalg.norm(points[j] - points[i], axis=1) / self.lengths
        x = points[self.faces]
        area = np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1) / (2*self.areas)
        if not np.isfinite(length).all() or not np.isfinite(area).all():
            raise ValueError('Nonfinite exported strain')
        minimum, maximum, smallest = float(length.min()), float(length.max()), float(area.min())
        if minimum < stats['minimum_edge']:
            stats.update(minimum_edge=minimum, minimum_edge_at_s=float(time), edge=self.edges[length.argmin()].tolist())
        if smallest < stats['minimum_area']:
            stats.update(minimum_area=smallest, minimum_area_at_s=float(time), face=self.faces[area.argmin()].tolist())
        stats['maximum_edge'] = max(stats['maximum_edge'], maximum)
        stats['failed_samples'] += int(minimum < .5 or maximum > 2. or smallest < .1)
        stats['maximum_collapsed_faces'] = max(stats['maximum_collapsed_faces'], int(np.count_nonzero(area < .1)))


def empty_metrics():
    return dict(minimum_edge=10., maximum_edge=0., minimum_area=10., failed_samples=0, maximum_collapsed_faces=0)


def verify_case(row, support, specs, skin):
    names = ('control', 'supported', 'corrected')
    models = {name: LabClip(ROOT/row[name]['path']) for name in names}
    keys = np.asarray(json.loads((ROOT/row['poses']['path']).read_bytes())['keys_s'], dtype='<f4')
    if not np.array_equal(keys, models['corrected'].times) or not np.isfinite(keys).all() or np.any(np.diff(keys) <= 0.):
        raise ValueError('Mismatched or invalid fold pose times')
    times = np.sort(np.r_[keys, (keys[:-1] + keys[1:])/2.])
    allowed = np.logical_or.reduce([move for _, move, _ in specs.values()])
    pinned = np.unique(np.concatenate([np.r_[rim.distal, rim.palm] for rim in support.sides.values()]))
    moved = isolated(*(models[name] for name in names), skin['attributes']['WEIGHTS_0'], allowed, pinned)
    return dict(models={name: row[name] for name in names}, **measure_cases(models, times, support, allowed, pinned, moved))


def measure_cases(models, times, support, allowed, pinned, moved):
    names = ('control', 'supported', 'corrected')
    tri = support.tri
    incident = tri[moved[tri].any(axis=1)]
    guard = np.zeros(len(support.rest), dtype=bool)
    guard[incident.ravel()] = True
    regions = {'incident': guard}
    patches = []
    for side, rim in support.sides.items():
        for name, mask in (('wrist', rim.regions['wrist_boundary']), ('thumb_web', rim.regions['thumb_web']),
                           ('palm_and_fingers', rim.surface)):
            regions[f'{side}.{name}'] = mask
        patches.append(np.flatnonzero(rim.surface[tri].any(axis=1)))
    plans = {name: Measurement(support, mask) for name, mask in regions.items()}
    metrics = {name: {region: empty_metrics() for region in regions} for name in names}
    hits = {name: [] for name in names}
    change = dict(outside_m=0., palm_and_pads_m=0., maximum_m=0., added_seam_m=0., loop_m=0.)
    first = None
    for time in times:
        surfaces = {name: model.posed(float(time)) for name, model in models.items()}
        for name, points in surfaces.items():
            for region, plan in plans.items():
                plan.sample(points, time, metrics[name][region])
            found = crossings(points, tri, support.weld, patches)
            if found['proper'] or found['margin']:
                hits[name].append(dict(seconds=float(time), **found))
        points = surfaces['corrected']
        if first is None:
            first = points
        delta = points - surfaces['supported']
        dist = np.linalg.norm(delta, axis=1)
        seam = np.linalg.norm(delta - delta[support.first][support.weld], axis=1)
        for key, values in (('maximum_m', dist), ('outside_m', dist[~allowed]),
                            ('palm_and_pads_m', dist[pinned]), ('added_seam_m', seam)):
            change[key] = max(change[key], float(values.max()))
    if len(times) > 1:
        change['loop_m'] = float(np.linalg.norm(points - first, axis=1).max())
    checks = dict(strain=all(not m['failed_samples'] for m in metrics['corrected'].values()), crossings=not hits['corrected'],
                  bounded=change['maximum_m'] <= MAX_PROJECTION_M,
                  isolation=max(value for key, value in change.items() if key != 'maximum_m') < LIMIT_M)
    return dict(samples=len(times), deformation=metrics, crossings=hits,
                checks=checks, measurements=change, morph_rows=int(moved.sum()), pinned_rows=len(pinned),
                status='PASS' if all(checks.values()) else 'BLOCKED')


def validate(run):
    out = output(run)
    report = out/'geometry.json'
    if report.exists():
        raise FileExistsError('Keep the previous fold geometry report')
    record = fingerprint(out/'build.json')
    build = verify_build(out)
    clip, skin, support, specs, _ = web_setup()
    load_basis(out, clip, skin, specs, build['sources'])
    cases = {}
    for name, row in build['cases'].items():
        cases[name] = verify_case(row, support, specs, skin)
        print(name, cases[name]['status'], cases[name]['checks'], cases[name]['measurements'], flush=True)
    verify_file(record, ROOT)
    verify_build(out)
    status = 'PASS' if all(row['status'] == 'PASS' for row in cases.values()) else 'PARTIAL'
    json_file(report, dict(schema='fms-athlete-fold-geometry/1', status=status, build=record, cases=cases,
              thresholds=THRESHOLDS,
              scope='Decoded GLB at every hand key and midpoint. Hand-incident proper crossings and the existing margin '
                    'against the complete skin. Weld-adjacent pairs, coplanar overlap and containment are outside this screen.',
              appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED', public_ready=False))
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    raise SystemExit(0 if validate(parser.parse_args().run) == 'PASS' else 2)
