"""Audit a four-weight counterbalance reskin against the pinned export and original face mask."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from hand_capabilities_validate import Clip, body, load, posed_vertices, sha
from hand_collision_candidates import grouped_pairs
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_field import crossing_depth
from hand_elbow_held_reference import fold_angles, fold_edges
from hand_upper_limb_reference import interval_crossings
from head_support_validate import segment_triangle_hits


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'outputs/bodyweight-counterbalance/squat-technical.glb'
PARENT_SHA = 'c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c'
REGIONS = ('trunk', 'upperarm.L', 'upperarm.R', 'upperleg.L', 'upperleg.R', 'lowerarm.L', 'lowerarm.R', 'other')


def frozen_faces(data):
    """Partition only the parent, using its grouped mean influence rule."""
    attrs, tri = data['attributes'], data['tri']
    def label(name):
        if name.startswith(('root', 'spine', 'pelvis', 'breast', 'clavicle', 'shoulder', 'neck')):
            return 0
        for index, region in enumerate(REGIONS[1:-1], 1):
            if name.startswith(region[:-2]) and name.endswith(region[-2:]):
                return index
        return 7
    slots = np.array([label(name) for name in data['names']])[attrs['JOINTS_0']]
    mass = np.stack([((slots == i)*attrs['WEIGHTS_0']).sum(axis=1)[tri].mean(axis=1)
                     for i in range(len(REGIONS))], axis=1)
    faces = np.flatnonzero(mass.argmax(axis=1) != 7)
    if len(faces) != 28162:
        raise ValueError('Expected the original proximal MPFB mask')
    return faces


def check_skin(parent, candidate):
    document, blob = load(parent)
    trial, trial_blob = load(candidate)
    data, other = body(document, blob), body(trial, trial_blob)
    if data['names'] != other['names'] or data['joints'] != other['joints']:
        raise ValueError('Expected the same skeleton')
    for field in ('nodes', 'skins', 'animations'):
        if document[field] != trial[field]:
            raise ValueError('Changed skeletal metadata: ' + field)
    if len(document['meshes']) != 1 or len(trial['meshes']) != 1:
        raise ValueError('Expected one body mesh')
    source_primitive, = document['meshes'][0]['primitives']
    trial_primitive, = trial['meshes'][0]['primitives']
    if ({k:v for k,v in source_primitive.items() if k != 'attributes'} !=
            {k:v for k,v in trial_primitive.items() if k != 'attributes'} or
            data['attributes'].keys() != other['attributes'].keys()):
        raise ValueError('Changed primitive layout')
    for name in ('tri', 'ibm'):
        np.testing.assert_array_equal(data[name], other[name], err_msg=name)
    weights = ('JOINTS_0', 'WEIGHTS_0')
    for name in set(data['attributes']) - set(weights):
        np.testing.assert_array_equal(data['attributes'][name], other['attributes'][name], err_msg=name)
    clip, trial_clip = Clip(document, blob), Clip(trial, trial_blob)
    times = {0.}
    for joint, tracks in clip.tracks.items():
        for kind, (keys, values, mode) in tracks.items():
            other_keys, other_values, other_mode = trial_clip.tracks[joint][kind]
            if mode != other_mode:
                raise ValueError('Changed track interpolation')
            np.testing.assert_array_equal(keys, other_keys)
            np.testing.assert_array_equal(values, other_values)
            times.update(keys)
    keys = np.array(sorted(times))
    _, first, weld = np.unique(data['attributes']['POSITION'], axis=0, return_index=True, return_inverse=True)
    changed = np.zeros(len(weld), dtype=bool)
    for name in weights:
        a, b = data['attributes'][name], other['attributes'][name]
        changed |= (a != b).any(axis=1)
        np.testing.assert_array_equal(b, b[first][weld], err_msg='Split-weld skin')
    return data, other, clip, np.sort(np.r_[keys, (keys[1:] + keys[:-1])/2]), first, weld, changed


def adjacent_hits(points, tri, pairs, same):
    """The only possible strict piercing is by an edge opposite the common corner."""
    found = np.zeros(len(pairs), dtype=bool)
    deep = found.copy()
    for a, b, corners in ((0, 1, same.any(axis=2)), (1, 0, same.any(axis=1))):
        i = corners.argmax(axis=1)
        u, v = (points[tri[pairs[:, a], (i+j)%3]] for j in (1, 2))
        target = points[tri[pairs[:, b]]]
        keep = ((np.minimum(u,v) <= target.max(axis=1)) & (target.min(axis=1) <= np.maximum(u,v))).all(axis=1)
        h, m = segment_triangle_hits(u[keep], v[keep], target[keep], proper=True)
        found[keep] |= h
        deep[keep] |= m
    return pairs[found], pairs[deep]


def intersections(points, tri, weld_tri, faces, cross_boundary=None):
    triangles = points[tri[faces]]
    centers = triangles.mean(axis=1)
    radii = np.linalg.norm(triangles-centers[:, None], axis=2).max(axis=1)
    pairs = faces[grouped_pairs(triangles, centers, radii)]
    if cross_boundary is not None:
        pairs = pairs[cross_boundary[pairs[:, 0]] != cross_boundary[pairs[:, 1]]]
    same = weld_tri[pairs[:, 0], :, None] == weld_tri[pairs[:, 1], None, :]
    common = same.sum(axis=(1, 2))
    ordinary = pairs[common == 0]
    proper, margin = crossing_flags(points, tri, ordinary)
    interval = set(map(tuple, interval_crossings(points, tri, ordinary)))
    if interval != set(map(tuple, ordinary[proper].tolist())):
        raise ValueError('Independent noncoplanar plane-interval test disagreed with edge piercing')
    one = common == 1
    corner, corner_margin = adjacent_hits(points, tri, pairs[one], same[one])
    return [ordinary[proper], ordinary[margin], corner, corner_margin]


def outside_intersections(points, tri, weld_tri, affected, outside):
    """Additional check for collisions between the reskinned faces and previously excluded surfaces."""
    active = points[tri[affected]]
    other_faces = np.flatnonzero(outside)
    other = points[tri[other_faces]]
    lo, hi = active.min(axis=(0,1)), active.max(axis=(0,1))
    possible = ((other.max(axis=1) >= lo) & (other.min(axis=1) <= hi)).all(axis=1)
    if not possible.any():
        return [np.empty((0, 2), dtype=int) for _ in range(4)]
    faces = np.sort(np.r_[affected, other_faces[possible]])
    return intersections(points, tri, weld_tri, faces, cross_boundary=outside)


def prepare_shape(data, first, weld, changed):
    rest, tri = data['attributes']['POSITION'].astype(float), data['tri']
    faces = np.flatnonzero(changed[tri].any(axis=1))
    if not len(faces):
        raise ValueError('No changed skin rows')
    local = weld[tri[faces]]
    edges = np.unique(np.sort(np.vstack([local[:, (i, (i+1)%3)] for i in range(3)]), axis=1), axis=0)
    edges = first[edges]
    lengths = np.linalg.norm(rest[edges[:, 0]]-rest[edges[:, 1]], axis=1)
    ordinary = lengths >= .0005
    areas = doubled_area(rest[tri[faces]])
    eligible = areas > 2e-12
    hinges = fold_edges(SimpleNamespace(weld=weld, tri=tri), changed)
    return (edges[ordinary], lengths[ordinary], faces[eligible], areas[eligible], hinges)


def doubled_area(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b-a, c-a), axis=1)


def shape(points, tri, neighborhood):
    edges, rest_length, faces, rest_area, hinges = neighborhood
    return (np.linalg.norm(points[edges[:, 0]]-points[edges[:, 1]], axis=1)/rest_length,
            doubled_area(points[tri[faces]])/rest_area, fold_angles(points, tri, hinges))


def quality_summary(before, after, neighborhood):
    edges, _, face_ids, _, hinges = neighborhood
    output = {}
    for label, src, dst, ids, threshold, larger in (
            ('edge_under_half', before[0], after[0], edges, .5, False),
            ('edge_over_double', before[0], after[0], edges, 2., True),
            ('area_under_tenth', before[1], after[1], face_ids, .1, False)):
        old = src > threshold if larger else src < threshold
        new = dst > threshold if larger else dst < threshold
        index = int(np.argmax(dst) if larger else np.argmin(dst))
        output[label] = dict(parent=int(old.sum()), candidate=int(new.sum()), incoming=int((new & ~old).sum()),
                             worst=float(dst[index]), parent_at_worst=float(src[index]), witness=ids[index].tolist())
    added = after[2]-before[2]
    index = int(np.argmax(added))
    output['dihedral_change_deg'] = dict(over_10=int((added > 10).sum()), maximum=float(added[index]),
        parent_at_worst=float(before[2][index]), candidate_at_worst=float(after[2][index]), faces=hinges[index].tolist())
    return output


def audit(candidate, out, spots=False):
    if sha(PARENT) != PARENT_SHA:
        raise ValueError('Unexpected control GLB')
    digest, source_hash = sha(candidate), sha(__file__)
    data, other, clip, times, first, weld, changed = check_skin(PARENT, candidate)
    tri, weld_tri = data['tri'], weld[data['tri']]
    faces, neighborhood = frozen_faces(data), prepare_shape(data, first, weld, changed)
    affected = np.flatnonzero(changed[tri].any(axis=1))
    outside = np.ones(len(tri), dtype=bool)
    outside[faces] = False
    if outside[affected].any():
        raise ValueError('Expected the pelvis correction to affect only proximal face IDs')
    out.mkdir(parents=True, exist_ok=False)
    use = [0, 44, 60, 92, len(times)-1] if spots else range(len(times))
    rows, flags = [], []
    primary = ('proper', 'margin', 'corner', 'corner_margin')
    screens = primary + tuple('outside_' + name for name in primary)
    for index in use:
        t = float(times[index])
        world = clip.world(t)
        points = [posed_vertices(d, world) for d in (data, other)]
        np.testing.assert_array_equal(points[0][~changed], points[1][~changed])
        results = [intersections(p, tri, weld_tri, faces) + outside_intersections(p, tri, weld_tri, affected, outside)
                   for p in points]
        row = dict(sample=index, seconds=t, quality=quality_summary(*(shape(p,tri,neighborhood) for p in points),neighborhood))
        for level, name in enumerate(screens):
            a, b = [set(map(tuple, result[level].tolist())) for result in results]
            row[name] = dict(parent=len(a), candidate=len(b), incoming=len(b-a), removed=len(a-b))
            flags.extend((index, level, x, y, int((x,y) in a)+2*int((x,y) in b)) for x,y in sorted(a|b))
        witness = np.array([[84795, 85341], [84439, 85287]])
        row['named_margin_mm'] = [(1000*crossing_depth(p,tri,witness)).tolist() for p in points]
        rows.append(row)
        if index % 30 == 0 or index == 92:
            print(index, row['proper'], row['corner'], row['quality'], flush=True)
    if sha(candidate) != digest or sha(PARENT) != PARENT_SHA or sha(__file__) != source_hash:
        raise ValueError('Input changed during audit')
    pairs = out/'pairs.npz'
    np.savez_compressed(pairs, witnesses=np.array(flags,dtype=np.int32).reshape(-1,5), seconds=times[list(use)],
                        samples=np.array(list(use)), faces=faces)
    peak_incoming = {name:max(row[name]['incoming'] for row in rows) for name in screens}
    result = dict(parent_sha256=PARENT_SHA, candidate_sha256=digest, tool_sha256=source_hash,
        crossing_status='ADDED_CROSSINGS' if any(peak_incoming.values()) else 'NO_ADDED_CROSSINGS',
        peak_incoming=peak_incoming, samples=len(rows), full_key_and_midpoint_series=not spots,
        frozen_proximal_faces=len(faces), changed_rows=int(changed.sum()),
        changed_welds=len(np.unique(weld[changed])), neighborhood=dict(eligible_edges=len(neighborhood[0]),
        eligible_faces=len(neighborhood[2]), shared_edge_hinges=len(neighborhood[4])),
        pairs_sha256=sha(pairs), pair_columns=['sample', 'screen_index', 'face_a', 'face_b', 'mask: parent=1, candidate=2'],
        screen_names=screens, public_ready=False,
        scope='The original proximal face mask is fixed. Separate outside screens cover changed faces against every excluded surface. Grouped enclosing spheres and boxes, strict edge piercing, independent disjoint plane interval. Single-corner pairs test opposite edges. Shape checks include all faces incident to changed rows and their two-face welded hinges. Fold angles are unsigned. Proper intersections exclude coplanarity and containment. All results are sampled.',
        measurements=rows)
    (out/'audit.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('new_directory', type=Path)
    parser.add_argument('--spots', action='store_true')
    args = parser.parse_args()
    audit(args.candidate, args.new_directory, args.spots)
