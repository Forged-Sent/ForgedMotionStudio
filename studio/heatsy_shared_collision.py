"""Audit both exported left pelvic-origin muscles against the full Heatsy surface."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from heatsy_sartorius import CONTROL, CONTROL_SHA, SOURCE_SHA, PART, run_folder
from heatsy_sartorius_crossings import POSES, crossing_pairs, delta, topology, write_proof
from heatsy_sartorius_measure import areas, lengths, positions
from heatsy_squat import BASE
from heatsy_validate import asset, sha

TFL = 103


def record(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def inputs():
    parent, static = CONTROL/'heatsy-squat.glb', BASE/'roundtrip.glb'
    if sha(parent) != CONTROL_SHA or sha(static) != SOURCE_SHA:
        raise ValueError('Unexpected Heatsy source or thigh control')
    control, source = asset(parent), asset(static)
    tri, ids = topology(control['g'], control['b'])
    for attr in ('POSITION', '_FIBER', '_TENDON', '_PART_ID'):
        np.testing.assert_array_equal(source['attrs'][attr], control['attrs'][attr])
    np.testing.assert_array_equal(source['triangles'], tri)
    if source['names'] != control['names']:
        raise ValueError('Skin palette mismatch')
    face_parts = ids[tri[:, 0]]
    local = np.isin(ids, [PART, TFL])
    if (len(tri), int((face_parts == PART).sum()), int((face_parts == TFL).sum())) != (149030, 1142, 558):
        raise ValueError('Unexpected two-muscle collision neighborhood')
    return control, source, tri, ids, local


def constraints(out, control, source, tri, ids, local):
    faces = np.flatnonzero(local[tri[:, 0]])
    touched, interface, rows = set(), set(), []
    pelvis = source['names'].index('pelvis')
    sartorius_cap = (ids == PART) & (source['weights'][:, pelvis] == 1)
    tips = np.flatnonzero(sartorius_cap[tri].all(axis=1))
    for pose, seconds in POSES:
        y, world = positions(control, pose, seconds, None)
        pairs = crossing_pairs(y, tri, faces, complete=True)['proper']
        remote, internal = set(), set()
        for a, b in pairs:
            if local[tri[a, 0]] != local[tri[b, 0]]:
                remote.add(a if local[tri[a, 0]] else b)
            elif ids[tri[a, 0]] != ids[tri[b, 0]]:
                internal.add((a, b))
        touched.update(remote)
        if pose == 'bind':
            interface = internal
        if pose == 'standing':
            unilateral = y.copy()
            operator = world[control['g']['skins'][0]['joints'][pelvis]] @ control['ibm'][pelvis]
            unilateral[sartorius_cap] = source['hp'][sartorius_cap] @ operator[:3].T
            previous = crossing_pairs(unilateral, tri, tips, complete=True)['proper'] - pairs
            tfl_support = sorted({face for pair in previous for face in pair if ids[tri[face, 0]] == TFL})
        rows.append(dict(pose=pose, seconds=seconds, external_contact_faces=sorted(remote)))
    record(out/'control-contacts.json', dict(parent_sha256=CONTROL_SHA, source_sha256=SOURCE_SHA,
           external_contact_faces=sorted(touched), bind_interface_pairs=sorted(interface),
           standing_opposing_tfl_faces=tfl_support, poses=rows))


def part_metrics(points, rest_lengths, rest_areas, faces, edges):
    eligible = rest_lengths >= .001
    ratio = lengths(points, edges)[eligible] / rest_lengths[eligible]
    return dict(compressed=int((ratio < .5).sum()), stretched=int((ratio > 2).sum()),
                collapsed=int(((rest_areas > 1e-10) & (areas(points, faces) < .1*rest_areas)).sum()),
                minimum_ratio=float(ratio.min()), maximum_ratio=float(ratio.max()))


def audit(out):
    control, source, tri, ids, local = inputs()
    path = out/'heatsy-squat.glb'
    digest = sha(path)
    cand = asset(path)
    np.testing.assert_array_equal(tri, cand['triangles'])
    np.testing.assert_array_equal(ids, cand['attrs']['_PART_ID'].ravel())
    provenance = json.loads((out/'provenance.json').read_bytes())
    recipe = provenance['sartorius_recipe']
    if (provenance['glb_sha256'] != digest or recipe.get('parts') != [PART, TFL]
            or recipe['contact_sha256'] != sha(out/'control-contacts.json')):
        raise ValueError('Expected the identified shared attachment')
    face_parts = ids[tri[:, 0]]
    target = np.flatnonzero(local[tri[:, 0]])
    pelvis = source['names'].index('pelvis')
    cap = local & (source['weights'][:, pelvis] == 1)
    if (cap.sum() != 91 or np.any(cand['weights'][cap, pelvis] != 1) or
            recipe['cap_vertices'] != np.flatnonzero(cap).tolist()):
        raise ValueError('Missing original pure pelvic attachment')
    fixed = cap | ~local
    fixed_faces = fixed[tri].all(axis=1)
    tips = np.flatnonzero((cap & (ids == PART))[tri].all(axis=1))
    geo = {}
    for part in (PART, TFL):
        faces = tri[face_parts == part]
        edges = np.unique(np.sort(np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel())), axis=1), axis=0)
        geo[part] = (lengths(source['positions'], edges), areas(source['positions'], faces), faces, edges)
    schedule = POSES + [(f'cycle-{k:03d}', k/60) for k in range(181)]
    folder = out/'shared-crossings'
    folder.mkdir(exist_ok=False)
    rows = []
    for pose, seconds in schedule:
        raw, world = positions(control, pose, seconds, None)
        actual, _ = positions(cand, pose, seconds, None)
        pinned = raw.copy()
        operator = world[control['g']['skins'][0]['joints'][pelvis]] @ control['ibm'][pelvis]
        pinned[cap] = source['hp'][cap] @ operator[:3].T
        fixed_error = float(np.max(abs(actual[fixed] - pinned[fixed])))
        if not np.isfinite(fixed_error) or fixed_error >= 1e-12:
            raise ValueError('Decoded fixed vertices differ from rigid source caps or remote control')
        before, after = (crossing_pairs(y, tri, target, complete=True, include_corners=True) for y in (raw, actual))
        row = dict(pose=pose, seconds=seconds, fixed_component_error_m=fixed_error,
                   max_surface_change_mm=float(np.linalg.norm(actual-raw, axis=1).max()*1000), metrics={})
        details = {}
        for metric, old in before.items():
            sets = delta(old, after[metric])
            incoming = sorted(sets['incoming'])
            forced = [pair for pair in incoming if fixed_faces[list(pair)].all()]
            counts = Counter(tuple(sorted(face_parts[list(pair)].tolist())) for pair in incoming)
            row['metrics'][metric] = dict(control=len(old), candidate=len(after[metric]),
                 incoming=len(incoming), removed=len(sets['removed']), fixed_incoming=forced,
                 incoming_by_parts={f'{a}/{b}': count for (a,b), count in sorted(counts.items())})
            details[metric] = {label:sorted(group) for label, group in sets.items()}
        for label, points in [('control',raw), ('candidate',actual)]:
            row[label] = {str(part):part_metrics(points, *geo[part]) for part in geo}
            row[label]['witness_mm'] = float(np.linalg.norm(points[62895]-points[63075])*1000)
        if pose == 'standing':
            # Reconstruct the earlier *one-sided* fixed-tip test from the control.
            unilateral = raw.copy()
            unilateral[cap & (ids == PART)] = pinned[cap & (ids == PART)]
            for metric, pairs in crossing_pairs(unilateral, tri, tips, complete=True).items():
                previous = {p for p in pairs - before[metric] if PART != face_parts[p[0]] or PART != face_parts[p[1]]}
                row['metrics'][metric].update(previous_one_sided=sorted(previous),
                    previous_still_incoming=sorted(previous & after[metric]))
        if not np.isfinite(row['max_surface_change_mm']):
            raise ValueError('Nonfinite decoded geometry')
        write_proof(folder/f'{pose}.json.gz', details)
        rows.append(row)
        if pose in dict(POSES) or len(rows)%30 == 0:
            print(pose, 'incoming proper', row['metrics']['proper']['incoming'], flush=True)
    geometry_pass = all(not m['incoming'] for r in rows for m in r['metrics'].values()) and all(
        r['candidate'][part][key] == 0 for r in rows for part in ('95','103')
        for key in ('compressed','stretched','collapsed')) and rows[0]['max_surface_change_mm'] < .01
    record(folder/'report.json', dict(parent_sha256=CONTROL_SHA, source_sha256=SOURCE_SHA, glb_sha256=digest,
           geometry_pass=geometry_pass, anatomy_approved=False, body_faces=len(tri), target_faces=len(target),
           cap_vertices=int(cap.sum()), fully_anchored_faces=int(cap[tri].all(axis=1).sum()), poses=rows))
    return geometry_pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    raise SystemExit(0 if audit(run_folder(args.run)) else 2)
