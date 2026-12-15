"""Combine the two-muscle pair identities, fixed-cap bounds and independent consumer evidence."""

import argparse
from collections import Counter
from fractions import Fraction
import gzip
import json
from pathlib import Path

import numpy as np

from heatsy_sartorius import CONTROL, CONTROL_SHA, PART, SOURCE_SHA, run_folder
from heatsy_sartorius_crossings import POSES
from heatsy_sartorius_verify import LIMIT, PHASES
from heatsy_shared_collision import TFL, inputs, record
from heatsy_thigh_verify import read
from heatsy_validate import sha


def exact_rest_hits(points, faces):
    """Certify strict intersections on the stored binary fractions of two rest triangles."""
    vertices = {int(i): np.array([Fraction.from_float(float(x)) for x in points[i]], dtype=object)
                for i in faces.ravel()}
    eps = Fraction(1, 10**6)
    hits = []
    for segment_face, target in (faces, faces[::-1]):
        a, b, c = (vertices[i] for i in target)
        normal = np.cross(b-a, c-a)
        norm_squared = normal @ normal
        for i, j in zip(segment_face, np.roll(segment_face, -1)):
            if i in target or j in target:
                continue
            origin, end = vertices[i]-a, vertices[j]-a
            first, last = origin @ normal, end @ normal
            if abs(first-last) <= Fraction(1, 10**12):
                continue
            t = first/(first-last)
            if min(t, 1-t) <= eps:
                continue
            hit = origin + t*(end-origin)
            u = (np.cross(hit, c-a) @ normal)/norm_squared
            v = (np.cross(b-a, hit) @ normal)/norm_squared
            if min(u, v, 1-u-v) <= eps:
                continue
            margin_squared = min(first**2, last**2)/norm_squared
            hits.append(dict(edge=[int(i),int(j)], target=target.tolist(), t=str(t),
                             barycentric=[str(w) for w in (1-u-v,u,v)],
                             margin_squared_m2=str(margin_squared),
                             over_0_1mm=margin_squared > Fraction(1,10**8)))
    return hits


def decision(name, consumer):
    out = run_folder(name)
    if Path(consumer).name != consumer or not consumer.startswith('consumer-'):
        raise ValueError('Expected the shared consumer directory in the chosen run')
    pair_dir = out/'shared-crossings'
    evidence = out/consumer
    report, web = read(pair_dir/'report.json'), read(evidence/'comparison.json')
    native, parent_native = (read(p/'native-whole-surface.json') for p in (evidence, CONTROL))
    digest = sha(out/'heatsy-squat.glb')
    schedule = POSES + [(f'cycle-{i:03d}', i/60) for i in range(181)]
    if (any(r['glb_sha256'] != digest for r in (report, web, native))
            or report['source_sha256'] != SOURCE_SHA or report['parent_sha256'] != CONTROL_SHA
            or web['control_sha256'] != CONTROL_SHA or parent_native['glb_sha256'] != CONTROL_SHA
            or web['browser_vertices_by_part'] != {'95':569, '103':281}
            or web['limit'] != LIMIT or native['tolerance_m'] != LIMIT or native['vertices'] != 79674
            or [r['phase'] for r in native['samples']] != PHASES
            or [(r['pose'],r['seconds']) for r in report['poses']] != schedule
            or (report['target_faces'],report['body_faces']) != (1700,149030)):
        raise ValueError('Incomplete or mismatched shared-attachment evidence')
    _, source, tri, _, local = inputs()
    pelvis = source['names'].index('pelvis')
    anchored = local & (source['weights'][:, pelvis] == 1)
    fixed_faces = anchored[tri].all(axis=1)
    tendon_faces = (anchored & (source['attrs']['_TENDON'].ravel() == 1))[tri].all(axis=1)
    metrics = ('proper','margin_0_1mm','shared_corner','shared_corner_margin_0_1mm')
    bounds = {m: Counter() for m in metrics}
    incoming_counts = {m: [] for m in metrics}
    peak_fixed_error = 0.
    strain_pass = True
    pair_hashes = {}
    for row in report['poses']:
        pair_file = pair_dir/(row['pose']+'.json.gz')
        details = json.loads(gzip.decompress(pair_file.read_bytes()))
        pair_hashes[pair_file.name] = sha(pair_file)
        error = row['fixed_component_error_m']
        if not np.isfinite(error) or error >= 1e-12:
            raise ValueError('The decoded caps moved relative to the shared pelvic operator')
        peak_fixed_error = max(peak_fixed_error, error)
        strain_pass &= all(row['candidate'][str(part)][k] == 0 for part in (PART,TFL)
                           for k in ('compressed','stretched','collapsed'))
        for metric in metrics:
            info = row['metrics'][metric]
            added, removed, retained = (set(map(tuple, details[metric][key]))
                                        for key in ('incoming','removed','persistent'))
            if (added & removed or retained & (added | removed) or
                    (len(added),len(removed),len(retained)+len(removed),len(retained)+len(added)) !=
                    (info['incoming'],info['removed'],info['control'],info['candidate'])):
                raise ValueError(f'Pair identities and counts disagree at {row["pose"]} / {metric}')
            incoming_counts[metric].append(len(added))
            if row['pose'].startswith('cycle-'):
                bounds[metric].update(pair for pair in added if fixed_faces[list(pair)].all())
    native_unchanged = parent_native['samples'] == native['samples']
    parity = (web['consumer_pass'] is True and native['passed'] is True
              and web['gltf_errors'] == 0 and max(web['maximum'].values()) < LIMIT
              and native['maximum_component_m'] < LIMIT)
    bind_pass = report['poses'][0]['max_surface_change_mm'] < .01
    no_incoming = all(max(seq) == 0 for seq in incoming_counts.values())
    if (no_incoming and strain_pass and bind_pass) != report['geometry_pass']:
        raise ValueError('Geometry decision disagrees with the underlying scope')
    passed = report['geometry_pass'] and parity and native_unchanged
    rest_proof = {}
    for metric, counts in bounds.items():
        for pair in counts:
            label = f'{pair[0]}/{pair[1]}'
            if label not in rest_proof:
                rest_proof[label] = exact_rest_hits(source['attrs']['POSITION'], tri[list(pair)])
            hits = rest_proof[label]
            if not hits or ('margin' in metric and not any(hit['over_0_1mm'] for hit in hits)):
                raise ValueError(f'Rigid attachment witness {pair} lacks its strict rest intersection')
    result = dict(status='PASS' if passed else 'PARTIAL', qualified_geometry=passed,
                  movement_approved=False, anatomy_approved=False, public_ready=False, glb_sha256=digest,
                  parent_sha256=CONTROL_SHA, source_sha256=SOURCE_SHA, poses=len(schedule),
                  full_cycle_samples=181, target_faces=1700, tested_against=149030, scope=(
                      'Noncoplanar edge-interior crossings, zero or one common vertex. Shared corners '
                      'use only opposite edges. Sampled at 60 Hz with named joint challenges.'),
                  bind_pass=bind_pass, strain_pass=strain_pass, parity_pass=parity,
                  native_extrema_identical=native_unchanged, dense_native_component_m=native['maximum_component_m'],
                  maximum_fixed_vertex_component_error_m=peak_fixed_error, browser_maximum=web['maximum'],
                  cycle_incoming={m:dict(min=min(seq[len(POSES):]), max=max(seq[len(POSES):]),
                                       observations=sum(seq[len(POSES):])) for m,seq in incoming_counts.items()},
                  unavoidable_with_both_source_caps={m:[dict(faces=pair, samples=n,
                      full_tendon_corners=bool(tendon_faces[list(pair)].all())) for pair,n in sorted(counts.items())]
                      for m,counts in bounds.items()},
                  rigid_rest_intersection_certificates=rest_proof,
                  named_poses=report['poses'][:len(POSES)], pair_files_sha256=pair_hashes,
                  evidence_sha256={p.relative_to(out).as_posix():sha(p) for p in
                    (pair_dir/'report.json',evidence/'comparison.json',evidence/'native-whole-surface.json')})
    record(out/'shared-result.json', result)
    print(result['status'], 'native extrema identical:', native_unchanged, 'cycle incoming:', result['cycle_incoming'])
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--consumer', required=True)
    args = parser.parse_args()
    raise SystemExit(0 if decision(args.run, args.consumer) else 2)
