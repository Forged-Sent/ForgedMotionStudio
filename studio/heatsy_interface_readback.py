"""Read the separated attachment from its GLB and test the bounded family."""

import argparse
from collections import Counter
from fractions import Fraction
import gzip
import json
from pathlib import Path

import numpy as np

from heatsy_interface_clearance import (
    CAP_TRAVEL_MM, FACES, SARTORIUS, SHARED, SHARED_SHA, TFL, edge_certificate,
)
from heatsy_sartorius import CONTROL, CONTROL_SHA, PART, SOURCE_SHA, WITNESS, run_folder
from heatsy_sartorius_crossings import POSES, crossing_pairs, delta, write_proof
from heatsy_sartorius_measure import areas, lengths, positions
from heatsy_sartorius_verify import LIMIT, PHASES
from heatsy_shared_collision import TFL as TFL_PART, inputs, part_metrics, record
from heatsy_thigh_verify import read
from heatsy_validate import asset, sha


def check_export(out, shared, trial):
    recipe = read(out/'provenance.json')
    adjustment = recipe['interface_adjustment']
    digest = sha(out/'heatsy-squat.glb')
    if (recipe['glb_sha256'] != digest or adjustment['shared_control_sha256'] != SHARED_SHA
            or recipe['attachment_parent_sha256'] != CONTROL_SHA or not trial['b'].startswith(shared['b'])):
        raise ValueError('Unidentified interface fixture')
    for key in ('nodes', 'skins', 'animations', 'materials'):
        if shared['g'][key] != trial['g'][key]:
            raise ValueError(f'Shared {key} changed')
    np.testing.assert_array_equal(trial['triangles'], shared['triangles'])
    for key, values in shared['attrs'].items():
        if key != 'POSITION':
            np.testing.assert_array_equal(trial['attrs'][key], values)
    change = np.any(trial['attrs']['POSITION'] != shared['attrs']['POSITION'], axis=1)
    if np.flatnonzero(change).tolist() != adjustment['changed_position_rows']:
        raise ValueError('Declared rest edits differ from the exported rows')
    for name in ('NOTICE.md', 'LICENSE', 'IMPORTER-NOTICE.md', 'MOTION-CODE-MIT.txt', 'sample-indices.json'):
        if sha(out/name) != sha(SHARED/name):
            raise ValueError(f'Shared fixture identity failed for {name}')
    return digest, change


def geometry(out):
    readback_sha = sha(Path(__file__))
    control, source, tri, parts, local = inputs()
    if sha(SHARED/'heatsy-squat.glb') != SHARED_SHA:
        raise ValueError('Shared attachment control changed')
    shared, trial = (asset(folder/'heatsy-squat.glb') for folder in (SHARED, out))
    digest, changed = check_export(out, shared, trial)
    np.testing.assert_array_equal(tri[list(FACES)], [SARTORIUS, TFL])
    target = np.flatnonzero(local[tri[:, 0]])
    pelvis = source['names'].index('pelvis')
    pins = local & (source['weights'][:, pelvis] == 1)
    if pins.sum() != 91 or not pins[tri[list(FACES)]].all() or not (trial['weights'][pins, pelvis] == 1).all():
        raise ValueError('Missing source pelvic pins')
    surface = {}
    for part in (PART, TFL_PART):
        faces = tri[parts[tri[:, 0]] == part]
        edges = np.unique(np.sort(np.stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()), axis=1)), axis=0)
        surface[part] = lengths(source['positions'], edges), areas(source['positions'], faces), faces, edges
    folder = out/'interface-crossings'
    folder.mkdir(exist_ok=False)
    rows, hashes = [], {}
    for pose, seconds in POSES + [(f'cycle-{i:03d}', i/60) for i in range(181)]:
        raw, world = positions(control, pose, seconds, None)
        original, _ = positions(shared, pose, seconds, None)
        actual, _ = positions(trial, pose, seconds, None)
        # Qualify the center of every test ball against the source pelvic frame.
        operator = world[control['g']['skins'][0]['joints'][pelvis]] @ control['ibm'][pelvis]
        centers = source['hp'][pins] @ operator[:3].T
        np.testing.assert_allclose(original[pins], centers, rtol=0, atol=1e-12)
        np.testing.assert_array_equal(original[~changed], actual[~changed])
        if not np.isfinite(actual).all():
            raise ValueError('Nonfinite trial surface')
        # Use the same source-frame centers both for the proof and for travel.
        source_witness = source['hp'][SARTORIUS + TFL[:2]] @ operator[:3].T
        cert = edge_certificate(source_witness[:3], source_witness[3:])
        screens = [crossing_pairs(points, tri, target, complete=True, include_corners=True)
                   for points in (raw, original, actual)]
        details, metrics = {}, {}
        for metric, baseline in screens[0].items():
            previous, candidate = screens[1][metric], screens[2][metric]
            changes = delta(baseline, candidate)
            added = changes['incoming']
            details[metric] = {key: sorted(value) for key, value in changes.items()}
            details[metric].update(added_to_shared=sorted(candidate - previous),
                                   removed_from_shared=sorted(previous - candidate))
            partners = Counter(tuple(sorted(parts[tri[list(pair), 0]].tolist())) for pair in added)
            metrics[metric] = dict(control=len(baseline), shared=len(previous), trial=len(candidate),
                                   shared_incoming=len(previous - baseline), incoming=len(added),
                                   removed=len(changes['removed']), added_to_shared=len(candidate - previous),
                                   removed_from_shared=len(previous - candidate),
                                   incoming_by_parts={f'{a}/{b}': n for (a,b), n in sorted(partners.items())})
        if FACES not in screens[1]['proper'] or FACES not in screens[2]['proper']:
            raise ValueError('Delivered geometry disagrees with the contact certificate')
        cap_delta = actual[pins] - centers
        row = dict(pose=pose, seconds=seconds, certificate=cert, metrics=metrics,
                   pair_absent_on_thigh=FACES not in screens[0]['proper'],
                   source_cap_maximum_mm=float(np.linalg.norm(cap_delta, axis=1).max()*1000),
                   original_rigid_cap_error_m=float(np.max(np.abs(cap_delta))),
                   maximum_from_thigh_mm=float(np.linalg.norm(actual-raw, axis=1).max()*1000))
        for label, points in [('control', raw), ('shared', original), ('trial', actual)]:
            row[label] = {str(part):part_metrics(points, *values) for part, values in surface.items()}
            row[label]['witness_mm'] = float(np.linalg.norm(points[WITNESS[1]]-points[WITNESS[0]])*1000)
        path = folder/(pose+'.json.gz')
        write_proof(path, details)
        hashes[path.name] = sha(path)
        rows.append(row)
        if len(rows) <= len(POSES) or len(rows) % 30 == 0:
            print(pose, 'incoming proper', metrics['proper']['incoming'], flush=True)
    cycle = rows[len(POSES):]
    radius = min(r['certificate']['radius_mm'] for r in cycle)
    source_cap_travel = max(r['source_cap_maximum_mm'] for r in rows)
    if source_cap_travel >= float(CAP_TRAVEL_MM):
        raise ValueError('Fixture is outside the source-centered travel bound')
    gates = measured_gates(rows)
    record(folder/'report.json', dict(glb_sha256=digest, control_sha256=CONTROL_SHA, shared_sha256=SHARED_SHA,
           source_sha256=SOURCE_SHA, source_cap_vertices=int(pins.sum()), target_faces=len(target), body_faces=len(tri),
           gates=gates, geometry_pass=all(gates.values()), source_cap_travel_mm=source_cap_travel,
           changed_rows=np.flatnonzero(changed).tolist(), incident_faces=int(changed[tri].any(axis=1).sum()),
           poses=rows, pair_files_sha256=hashes, source_sha256_readback=readback_sha,
           cycle_summary={metric:{key:sum(r['metrics'][metric][key] for r in cycle)
                                  for key in ('incoming','shared_incoming','added_to_shared','removed_from_shared')}
                          for metric in rows[0]['metrics']},
           bounded_family=dict(faces=FACES, piercing_edge=TFL[:2], radius_mm=radius,
                               minimum_vertex_travel_to_boundary_mm=radius/2,
                               incoming_frames=[i for i,r in enumerate(cycle) if r['pair_absent_on_thigh']],
                               per_vertex_limit_mm=float(CAP_TRAVEL_MM),
                               reference='Euclidean distance of each posed corner to its original source pelvic transform.')))
    return all(gates.values())


def measured_gates(rows):
    return dict(bind=rows[0]['maximum_from_thigh_mm'] < .01,
                source_centered_cap_travel=max(r['source_cap_maximum_mm'] for r in rows) < float(CAP_TRAVEL_MM),
                original_exact_rigid_caps=max(r['original_rigid_cap_error_m'] for r in rows) < 1e-12,
                collisions=all(m['incoming'] == 0 for r in rows for m in r['metrics'].values()),
                strain=all(r['trial'][str(part)][k] == 0 for r in rows for part in (PART, TFL_PART)
                           for k in ('compressed','stretched','collapsed')))


def verify_pair_evidence(report, folder):
    screens = {'proper','margin_0_1mm','shared_corner','shared_corner_margin_0_1mm'}
    forced_frames = []
    for row in report['poses']:
        name = row['pose'] + '.json.gz'
        path = folder/name
        if sha(path) != report['pair_files_sha256'][name]:
            raise ValueError(f'Changed face-pair evidence at {name}')
        details = json.loads(gzip.decompress(path.read_bytes()))
        if set(details) != screens or set(row['metrics']) != screens:
            raise ValueError(f'Missing collision screen at {name}')
        for metric, groups in details.items():
            added, removed, kept, new, lost = (set(map(tuple, groups[key])) for key in
                ('incoming','removed','persistent','added_to_shared','removed_from_shared'))
            trial = kept | added
            control = kept | removed
            if added & removed or kept & (added | removed) or not new <= trial or lost & trial:
                raise ValueError(f'Inconsistent pair identities at {name} / {metric}')
            shared = (trial - new) | lost
            expected = dict(control=len(control), shared=len(shared), trial=len(trial),
                            shared_incoming=len(shared-control), incoming=len(added), removed=len(removed),
                            added_to_shared=len(new), removed_from_shared=len(lost))
            if any(row['metrics'][metric][k] != v for k,v in expected.items()):
                raise ValueError(f'Pair counts disagree with the geometry at {name} / {metric}')
            if metric == 'proper':
                if FACES not in trial or FACES not in shared or row['pair_absent_on_thigh'] != (FACES not in control):
                    raise ValueError(f'Strict interface witness disagrees at {name}')
                if row['pose'].startswith('cycle-') and FACES in added:
                    forced_frames.append(int(row['pose'].split('-')[1]))
        cert = row['certificate']
        if (Fraction(cert['radius_squared_mm2']) <= (2 * CAP_TRAVEL_MM)**2
                or cert['minimum_parameter'] <= 1e-6 or cert['determinant_floor_m3'] <= 1e-12):
            raise ValueError(f'Invalid bounded-family certificate at {name}')
    if forced_frames != report['bounded_family']['incoming_frames']:
        raise ValueError('Forced cycle frame list disagrees with the actual pair sets')
    gates = measured_gates(report['poses'])
    if gates != report['gates'] or all(gates.values()) != report['geometry_pass']:
        raise ValueError('Geometry gate summary disagrees with the measurements')
    return gates


def decision(out, consumer):
    if Path(consumer).name != consumer or not consumer.startswith('consumer-'):
        raise ValueError('Expected the consumer directory within the selected run')
    report_path = out/'interface-crossings/report.json'
    comparison_path = out/consumer/'comparison.json'
    native_path = out/consumer/'native-whole-surface.json'
    report, web, native, baseline = map(read, (report_path, comparison_path, native_path, CONTROL/'native-whole-surface.json'))
    digest = sha(out/'heatsy-squat.glb')
    schedule = POSES + [(f'cycle-{i:03d}', i/60) for i in range(181)]
    if (any(r['glb_sha256'] != digest for r in (report, web, native))
            or baseline['glb_sha256'] != CONTROL_SHA or report['shared_sha256'] != SHARED_SHA
            or [r['phase'] for r in native['samples']] != PHASES
            or [(r['pose'],r['seconds']) for r in report['poses']] != schedule
            or set(report['pair_files_sha256']) != {name+'.json.gz' for name,_ in schedule}
            or (report['target_faces'], report['body_faces']) != (1700, 149030)
            or web['browser_vertices_by_part'] != {'95':569, '103':281}
            or web['control_sha256'] != CONTROL_SHA):
        raise ValueError('Incomplete interface measurements or consumer identity')
    gates = verify_pair_evidence(report, report_path.parent)
    parity = (native['vertices'] == 79674 and native['tolerance_m'] == web['limit'] == LIMIT
              and native['passed'] and native['maximum_component_m'] < LIMIT
              and native['samples'] == baseline['samples'] and web['gltf_errors'] == 0
              and web['consumer_pass'] and max(web['maximum'].values()) < LIMIT)
    passed = parity and all(gates.values())
    result = dict(status='PASS' if passed else 'PARTIAL', geometry_gates=gates,
                  native_extrema_identical=native['samples'] == baseline['samples'], consumer_parity_pass=parity,
                  native_maximum_m=native['maximum_component_m'], browser_maximum=web['maximum'],
                  gltf_errors=web['gltf_errors'], gltf_warnings=web['gltf_warnings'], glb_sha256=digest,
                  control_sha256=CONTROL_SHA, shared_sha256=SHARED_SHA, source_sha256=SOURCE_SHA,
                  bounded_family=report['bounded_family'], cycle_summary=report['cycle_summary'],
                  movement_approved=False, anatomy_approved=False, public_ready=False,
                  evidence_sha256={p.relative_to(out).as_posix():sha(p)
                                   for p in (report_path, comparison_path, native_path)})
    record(out/'interface-result.json', result)
    print(result['status'], report['gates'], 'consumer parity', parity, flush=True)
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--consumer', help='Combine completed geometry and consumer results')
    args = parser.parse_args()
    folder = run_folder(args.run)
    passed = decision(folder, args.consumer) if args.consumer else geometry(folder)
    raise SystemExit(0 if passed else 2)
