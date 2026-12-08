"""Read back the source-defined attachment, the ordinary edges and the collision decision."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from heatsy_sartorius import CONTROL, CONTROL_SHA, PART, SOURCE_SHA, WITNESS, run_folder
from heatsy_squat import BASE, sample
from heatsy_thigh_verify import read
from heatsy_validate import asset, sha


def lengths(points, edges):
    i, j = edges.T
    return np.linalg.norm(points[j] - points[i], axis=1)


def areas(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b-a, c-a), axis=1) / 2


def positions(model, pose, time, indices):
    doc = model['g']
    if pose == 'bind':
        doc = dict(doc, animations=[])
    elif pose.startswith('isolated-'):
        prefix = {'isolated-hips':'thigh', 'isolated-knees':'shin'}[pose]
        names = {prefix+'.L', prefix+'.R'}
        anim, = doc['animations']
        channels = [ch for ch in anim['channels'] if doc['nodes'][ch['target']['node']]['name'] in names]
        if len(channels) != 2 or any(ch['target']['path'] != 'rotation' for ch in channels):
            raise ValueError('Expected the original isolated bilateral rotations')
        doc = dict(doc, animations=[dict(anim, channels=channels)])
    return sample(doc, model['b'], time, indices=indices)


def check_fixed_cap_pairs(standing, pairs, proof):
    for metric in ('proper', 'margin_0_1mm'):
        incoming_ids = {tuple(pair[:2]) for pair in pairs[metric]['incoming']}
        forced_ids = {tuple(pair['faces']) for pair in proof[metric]['incoming']}
        if (len(incoming_ids) != standing['difference'][metric]['incoming']['count'] or
                not forced_ids.issubset(incoming_ids)):
            raise ValueError('Standing pair identities disagree with the independent rigid-cap proof')


def measure(name, consumer):
    out = run_folder(name)
    if not consumer.startswith('consumer-') or Path(consumer).name != consumer:
        raise ValueError('Expected the consumer evidence directory inside the derivative')
    control_path, path = (folder/'heatsy-squat.glb' for folder in (CONTROL, out))
    digest = sha(path)
    if sha(control_path) != CONTROL_SHA or sha(BASE/'roundtrip.glb') != SOURCE_SHA:
        raise ValueError('Parent or static source differs from recorded identity')
    comparison = read(out/consumer/'comparison.json')
    collisions = read(out/'crossings-60hz/report.json')
    proof = read(out/'fixed-cap-proof.json')
    schedule = [('bind', 0), ('isolated-knees', 1.5), ('isolated-hips', 1.5),
                ('standing', 0), ('descent', .75), ('bottom', 1.5)]
    schedule += [(f'cycle-{i:03d}', i/60) for i in range(181)]
    if (comparison['glb_sha256'] != digest or comparison['control_sha256'] != CONTROL_SHA or
            comparison['limit'] != 1e-5 or proof['source_sha256'] != SOURCE_SHA or
            (proof['control_sha256'], proof['candidate_sha256']) != (CONTROL_SHA, digest) or
            collisions['glb_sha256'] != dict(control=CONTROL_SHA, candidate=digest) or
            [(row['pose'], row['seconds']) for row in collisions['poses']] != schedule):
        raise ValueError('Identity or schedule disagreement in the consumer or surface checks')
    standing = next(row for row in collisions['poses'] if row['pose'] == 'standing')
    pairs = json.loads(gzip.decompress((out/'crossings-60hz/standing.json.gz').read_bytes()))['pairs']
    check_fixed_cap_pairs(standing, pairs, proof)

    control, candidate, source = (asset(p) for p in (control_path, path, BASE/'roundtrip.glb'))
    vertices = np.flatnonzero(source['attrs']['_PART_ID'][:, 0] == PART)
    pelvis = source['names'].index('pelvis')
    cap = (source['weights'][vertices, pelvis] == 1) & (source['attrs']['_TENDON'][vertices, 0] == 1)
    if cap.sum() != 62 or vertices[cap].tolist() != proof['cap_vertices']:
        raise ValueError('The independent fixed-cap proof tested a different attachment')
    selected = np.isin(source['triangles'], vertices)
    if not np.array_equal(selected.all(axis=1), selected.any(axis=1)):
        raise ValueError('Mixed anatomical face')
    faces = np.searchsorted(vertices, source['triangles'][selected.all(axis=1)])
    edges = np.unique(np.sort(np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel())),
                              axis=1), axis=0)
    witness, = np.flatnonzero(np.all(vertices[edges] == WITNESS, axis=1))
    rest = source['positions'][vertices]
    rest_lengths, rest_areas = lengths(rest, edges), areas(rest, faces)
    eligible = rest_lengths >= .001
    rows = []
    for pose, time in schedule:
        row = dict(pose=pose, seconds=time)
        curves = []
        for label, model in [('control', control), ('candidate', candidate)]:
            points, world = positions(model, pose, time, vertices)
            curves.append(points)
            pelvis_matrix = world[model['g']['skins'][0]['joints'][pelvis]] @ model['ibm'][pelvis]
            anchored = model['hp'][vertices[cap]] @ pelvis_matrix[:3].T
            length = lengths(points, edges)
            ratios = length[eligible] / rest_lengths[eligible]
            local_areas = areas(points, faces)
            row[label] = dict(witness_mm=float(length[witness]*1000),
                              witness_ratio=float(length[witness]/rest_lengths[witness]),
                              minimum_ratio=float(ratios.min()), maximum_ratio=float(ratios.max()),
                              compressed=int((ratios < .5).sum()), stretched=int((ratios > 2).sum()),
                              collapsed=int(((rest_areas > 1e-10) & (local_areas < .1*rest_areas)).sum()),
                              maximum_cap_slip_mm=float(np.linalg.norm(points[cap]-anchored, axis=1).max()*1000))
        row['maximum_part_displacement_mm'] = float(np.linalg.norm(curves[1]-curves[0], axis=1).max()*1000)
        rows.append(row)
    if not np.isfinite([v for row in rows for label in ('candidate','control') for v in row[label].values()]).all():
        raise ValueError('Nonfinite skin measurement')
    incoming = {key:max(row['difference'][key]['incoming']['count'] for row in collisions['poses'])
                for key in ('proper', 'margin_0_1mm')}
    # A zero collision count alone cannot establish acceptable tissue shape.
    local_pass = all(row['candidate']['compressed'] == row['candidate']['stretched'] ==
                     row['candidate']['collapsed'] == 0 for row in rows)
    pinned = max(row['candidate']['maximum_cap_slip_mm'] for row in rows) < .01
    bind_pass = rows[0]['maximum_part_displacement_mm'] < .01
    technical_pass = (comparison['consumer_pass'] is True and local_pass and pinned and bind_pass
                      and not any(incoming.values()) and not proof['proper']['incoming']
                      and not proof['margin_0_1mm']['incoming'])
    report = dict(status='PASS' if technical_pass else 'PARTIAL', technical_pass=technical_pass,
                  anatomy_approved=False, movement_approved=False, public_ready=False,
                  parent_sha256=CONTROL_SHA, glb_sha256=digest, source_sha256=SOURCE_SHA,
                  part_id=PART, vertices=len(vertices), faces=len(faces), ordinary_edges=int(eligible.sum()),
                  witness=WITNESS, rest_witness_mm=float(rest_lengths[witness]*1000),
                  cap_vertices=int(cap.sum()), changed_skin_rows=int(np.any(
                      control['weights'] != candidate['weights'], axis=1).sum()),
                  consumer_pass=comparison['consumer_pass'], strain_pass=local_pass,
                  source_cap_pass=pinned, bind_pass=bind_pass,
                  max_incoming_pairs=incoming, forced_standing_incoming=len(proof['proper']['incoming']),
                  evidence_sha256={str(p.relative_to(out).as_posix()):sha(p) for p in
                      (out/consumer/'comparison.json', out/'crossings-60hz/report.json', out/'fixed-cap-proof.json')},
                  samples=rows)
    with (out/'attachment-measurements.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(report['status'], 'maximum incoming pairs', incoming, 'bottom', rows[5], flush=True)
    return technical_pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--consumer', required=True)
    args = parser.parse_args()
    raise SystemExit(0 if measure(args.run, args.consumer) else 2)
