"""Measure proper crossings of the exported left sartorius against every mesh triangle.

Run in Blender. The BVH supplies candidate pairs. The same strict interior and
0.1 mm plane-margin tests as the repair milestone determine the two pair sets.
"""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from heatsy_gltf import accessor, load
from heatsy_repair_intersections import crosses
from heatsy_squat import sample
from heatsy_validate import asset, sha


CONTROL = ROOT / 'outputs/heatsy-thigh-basis/dense/heatsy-squat.glb'
CONTROL_SHA = '80c5e7fe05594e542033c906b8cf0bde8fa1a057e31668245b6539d289845893'
PART = 95
WITNESS = (62895, 63075)
POSES = [('bind', 0.), ('isolated-knees', 1.5), ('isolated-hips', 1.5),
         ('standing', 0.), ('descent', .75), ('bottom', 1.5)]


def topology(doc, blob):
    primitive, = doc['meshes'][0]['primitives']
    tri = accessor(doc, blob, primitive['indices']).reshape(-1, 3).astype(int)
    ids = accessor(doc, blob, primitive['attributes']['_PART_ID']).ravel()
    if not np.isfinite(ids).all() or np.any(ids != ids.astype(int)):
        raise ValueError('Invalid part IDs')
    ids = ids.astype(int)
    if not np.all(ids[tri] == ids[tri[:, :1]]) or np.any(ids[list(WITNESS)] != PART):
        raise ValueError('Expected unambiguous anatomical faces and original witness')
    return tri, ids


def pose_positions(doc, blob, name, seconds):
    if name == 'bind':
        doc = {**doc, 'animations': []}
    elif name.startswith('isolated-'):
        bone = {'isolated-knees': 'shin', 'isolated-hips': 'thigh'}[name]
        joints = {i for i, node in enumerate(doc['nodes'])
                  if node['name'] in (bone + '.L', bone + '.R')}
        animation, = doc['animations']
        channels = [ch for ch in animation['channels'] if ch['target']['node'] in joints]
        if len(joints) != 2 or {ch['target']['node'] for ch in channels} != joints:
            raise ValueError(f'Incomplete bilateral {bone} tracks')
        doc = {**doc, 'animations': [{**animation, 'channels': channels}]}
    y, _ = sample(doc, blob, seconds)
    if not np.isfinite(y).all():
        raise ValueError(f'Nonfinite pose at {name} / {seconds} s')
    return y


def box_candidates(points, tri, part_faces):
    """Enumerate overlapping FLOAT64 face boxes incident to the selected surface.

    A triangle BVH's overlap result can discard a shallow piercing before the
    interior test runs. Each split here culls only disjoint axis-aligned boxes.
    """
    corners = points[tri]
    lo, hi = corners.min(axis=1), corners.max(axis=1)
    center = (lo+hi)/2
    chunks = []

    def visit(target, candidates):
        low, high = lo[target].min(axis=0), hi[target].max(axis=0)
        candidates = candidates[((lo[candidates] <= high) & (hi[candidates] >= low)).all(axis=1)]
        if not len(candidates):
            return
        if len(target) > 16:
            axis = np.ptp(center[target], axis=0).argmax()
            ordered = target[np.argsort(center[target, axis], kind='stable')]
            left, right = np.array_split(ordered, 2)
            visit(left, candidates)
            visit(right, candidates)
            return
        overlap = ((lo[target, None] <= hi[candidates]) &
                   (hi[target, None] >= lo[candidates])).all(axis=2)
        a, b = np.nonzero(overlap)
        chunks.append(np.column_stack((target[a], candidates[b])))

    if len(part_faces):
        visit(part_faces, np.arange(len(tri)))
    return np.concatenate(chunks) if chunks else np.empty((0, 2), dtype=int)


def crossing_pairs(points, tri, part_faces, *, complete=False, include_corners=False):
    if complete:
        pairs = box_candidates(points, tri, part_faces)
    else:
        from mathutils.bvhtree import BVHTree

        vertices = points.tolist()
        body = BVHTree.FromPolygons(vertices, tri.tolist(), all_triangles=True)
        muscle = BVHTree.FromPolygons(vertices, tri[part_faces].tolist(), all_triangles=True)
        pairs = np.asarray(muscle.overlap(body), dtype=int).reshape(-1, 2)
        pairs[:, 0] = part_faces[pairs[:, 0]]
    pairs = np.unique(np.sort(pairs, axis=1), axis=0)
    # Exclude self and shared edges. The historical proper metric also
    # excludes single shared corners. Audit those separately when requested.
    left, right = tri[pairs[:, 0]], tri[pairs[:, 1]]
    same = left[:, :, None] == right[:, None, :]
    shared = same.any(axis=2).sum(axis=1)
    keep = shared <= int(include_corners)
    pairs, shared = pairs[keep], shared[keep]
    a, b = points[tri[pairs[:, 0]]], points[tri[pairs[:, 1]]]
    hit = np.zeros(len(pairs), dtype=bool)
    deep = hit.copy()
    for origin, target, common in ((a, b, same[keep].any(axis=2)), (b, a, same[keep].any(axis=1))):
        for j in range(3):
            raw, margin = crosses(origin[:, j], origin[:, (j + 1) % 3],
                                  target[:, 0], target[:, 1], target[:, 2])
            opposite = ~(common[:, j] | common[:, (j+1) % 3])
            hit |= raw & opposite
            deep |= margin & opposite
    masks = {'proper': hit & (shared == 0), 'margin_0_1mm': deep & (shared == 0)}
    if include_corners:
        masks.update(shared_corner=hit & (shared == 1), shared_corner_margin_0_1mm=deep & (shared == 1))
    return {name: {tuple(pair) for pair in pairs[mask].tolist()} for name, mask in masks.items()}


def partner_part(pair, face_ids):
    a, b = face_ids[list(pair)]
    return int(b if a == PART else a)


def counts(pairs, face_ids):
    return dict(sorted(Counter(partner_part(p, face_ids) for p in pairs).items()))


def delta(before, after):
    return {'incoming': after - before, 'removed': before - after, 'persistent': before & after}


def write_proof(path, values):
    data = json.dumps(values, separators=(',', ':'), allow_nan=False).encode('utf-8')
    path.write_bytes(gzip.compress(data, mtime=0))


def fixed_cap_proof(run_name):
    """Counterfactual with no bridge field: only fully pinned tip vs fixed external faces."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}', run_name):
        raise ValueError('Expected local derivative run name')
    folder = ROOT / 'outputs/heatsy-sartorius' / run_name
    path = folder / 'heatsy-squat.glb'
    source_path = ROOT / 'outputs/heatsy-probe/compatibility/roundtrip.glb'
    source_sha = 'fb093c017518b139ec8ee77c9e912977499d6466e75367c11f82bb999c125933'
    if sha(CONTROL) != CONTROL_SHA or sha(source_path) != source_sha:
        raise ValueError('Unexpected source for pinned-cap proof')
    source, control, candidate = (asset(p) for p in (source_path, CONTROL, path))
    tri, ids = topology(control['g'], control['b'])
    for model in (source, candidate):
        for field in ('POSITION', '_PART_ID', '_TENDON'):
            np.testing.assert_array_equal(model['attrs'][field], control['attrs'][field])
        np.testing.assert_array_equal(model['triangles'], tri)
        if model['names'] != control['names']:
            raise ValueError('Skin palette changed')
    pelvis = control['names'].index('pelvis')
    cap = (ids == PART) & (source['weights'][:, pelvis] == 1) & (source['attrs']['_TENDON'][:, 0] == 1)
    faces = np.flatnonzero(cap[tri].all(axis=1))
    if cap.sum() != 62 or not len(faces) or np.any(candidate['weights'][cap, pelvis] != 1):
        raise ValueError('Candidate does not implement the hypothesized source pelvis anchors')
    y, world = sample(control['g'], control['b'], 0)
    actual, _ = sample(candidate['g'], candidate['b'], 0)
    pinned = y.copy()
    bone = control['g']['skins'][0]['joints'][pelvis]
    operator = world[bone] @ control['ibm'][pelvis]
    pinned[cap] = (control['hp'][cap] @ operator.T)[:, :3]
    # The complete inputs to each cross-part triangle test are either a
    # pinned tip vertex or an external vertex. The rest of the muscle can vary.
    fixed = cap | (ids != PART)
    position_error = float(np.max(abs(pinned[fixed] - actual[fixed])))
    if not np.isfinite(position_error) or position_error >= 1e-12:
        raise ValueError('Counterfactual and exported fixed vertices differ')
    def external_pairs(points):
        return {metric: {pair for pair in pairs if ids[tri[pair[0], 0]] != ids[tri[pair[1], 0]]}
                for metric, pairs in crossing_pairs(points, tri, faces).items()}
    before, after, exported = (external_pairs(points) for points in (y, pinned, actual))
    if after != exported:
        raise ValueError('Exported cap does not reproduce the counterfactual crossings')
    report = dict(control_sha256=CONTROL_SHA, source_sha256=source_sha, candidate_sha256=sha(path),
                  code_sha256=sha(Path(__file__)), seconds=0, cap_vertices=np.flatnonzero(cap).tolist(),
                  fully_pinned_faces=faces.tolist(), external_faces=int(np.sum(ids[tri[:, 0]] != PART)),
                  fixed_position_component_error_m=position_error,
                  assumptions='Fixed original rest mesh, 62 rigid original pelvis-anchor vertices, fixed control pose on every other anatomical part.')
    for metric, measured in after.items():
        incoming = sorted(measured - before[metric])
        report[metric] = dict(control=len(before[metric]), pinned=len(measured),
                              incoming=[dict(faces=pair, parts=ids[tri[list(pair), 0]].tolist(),
                                             vertices=tri[list(pair)].tolist()) for pair in incoming])
    with (folder / 'fixed-cap-proof.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print('Standing forced incoming proper / margin:',
          len(report['proper']['incoming']), len(report['margin_0_1mm']['incoming']))


def run(run_name, dense):
    if sha(CONTROL) != CONTROL_SHA:
        raise ValueError('Unexpected thigh-basis control')
    if run_name and not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}', run_name):
        raise ValueError('Expected local derivative run name')
    paths = {'control': CONTROL}
    if run_name:
        fixture = ROOT / 'outputs/heatsy-sartorius' / run_name
        paths['candidate'] = fixture / 'heatsy-squat.glb'
    else:
        fixture = ROOT / 'work/astra4-crossings'
    artifacts = {name: load(path) for name, path in paths.items()}
    tri, ids = topology(*artifacts['control'])
    if 'candidate' in artifacts:
        candidate_tri, candidate_ids = topology(*artifacts['candidate'])
        if not np.array_equal(tri, candidate_tri) or not np.array_equal(ids, candidate_ids):
            raise ValueError('Face identity comparison requires identical topology and anatomical IDs')
    face_ids = ids[tri[:, 0]]
    part_faces = np.flatnonzero(face_ids == PART)
    if len(tri) != 149030 or len(part_faces) != 1142:
        raise ValueError('Unexpected collision scope')
    folder = fixture / ('crossings-60hz' if dense else 'crossings')
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(glb_sha256={name: sha(p) for name, p in paths.items()},
                  code_sha256=sha(Path(__file__)), witness_vertices=WITNESS,
                  part_id=PART, part_faces=len(part_faces), body_faces=len(tri),
                  method=__doc__, poses=[])
    schedule = POSES.copy()
    if dense:
        schedule.extend((f'cycle-{k:03d}', k / 60) for k in range(181))
    bind = {}
    for pose, seconds in schedule:
        results = {}
        for name, (doc, blob) in artifacts.items():
            y = pose_positions(doc, blob, pose, seconds)
            results[name] = crossing_pairs(y, tri, part_faces)
        if pose == 'bind':
            bind = results
        row = dict(pose=pose, seconds=seconds, control={}, difference={})
        detail = {'columns': ['triangle_A', 'triangle_B', 'part_A', 'part_B'], 'pairs': {}}
        for metric in ('proper', 'margin_0_1mm'):
            # In comparison mode the three disjoint sets reconstruct *both*
            # measured sets; no pair can be lost to cancelling totals.
            control = results['control'][metric]
            row['control'][metric] = len(control)
            if 'candidate' in results:
                candidate = results['candidate'][metric]
                row.setdefault('candidate', {})[metric] = len(candidate)
                sets = delta(control, candidate)
            else:
                sets = {'control': control}
            detail['pairs'][metric] = {key: [list(pair) + face_ids[list(pair)].tolist()
                                             for pair in sorted(pairs)] for key, pairs in sets.items()}
            row['difference'][metric] = {key: {'count': len(pairs), 'partner_parts': counts(pairs, face_ids)}
                                         for key, pairs in sets.items()}
        row['compared_to_own_bind'] = {
            name: {metric: {key: len(pairs) for key, pairs in delta(bind[name][metric], measured).items()}
                   for metric, measured in metrics.items()} for name, metrics in results.items()}
        row['pair_file'] = f'{pose}.json.gz'
        write_proof(folder / row['pair_file'], detail)
        report['poses'].append(row)
        print(pose, 'control', row['control'], 'candidate', row.get('candidate'),
              'incoming', row['difference']['proper'].get('incoming', {}).get('count'), flush=True)
    if 'candidate' in artifacts:
        report['no_incoming_proper_pairs_at_checked_poses'] = all(
            p['difference']['proper']['incoming']['count'] == 0 for p in report['poses'])
        report['no_incoming_margin_pairs_at_checked_poses'] = all(
            p['difference']['margin_0_1mm']['incoming']['count'] == 0 for p in report['poses'])
    with (folder / 'report.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    runs = parser.add_mutually_exclusive_group(required=True)
    runs.add_argument('--control-only', action='store_true')
    runs.add_argument('--run')
    parser.add_argument('--dense', action='store_true', help='Also compare all 181 poses sampled at 60 Hz')
    parser.add_argument('--fixed-cap-proof', action='store_true',
                        help='Independently test the rigid cap against fixed external surfaces at standing')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.fixed_cap_proof:
        if not args.run or args.dense:
            parser.error('--fixed-cap-proof requires --run and evaluates the standing pose')
        fixed_cap_proof(args.run)
    else:
        print(run(args.run, args.dense))
