"""Compare proper proximal skin crossings on two phase-matched MPFB squat exports in Blender."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from hand_capabilities_validate import Clip, body, load, posed_vertices, sha
from head_support_validate import segment_triangle_hits
from squat_timing import PARENT_SHA

CONTROL = ROOT / 'outputs/bodyweight-contact/squat-technical.glb'
REGIONS = ('trunk', 'upperarm.L', 'upperarm.R', 'upperleg.L', 'upperleg.R',
           'lowerarm.L', 'lowerarm.R', 'other')


def rig_region(name):
    if name.startswith(('root', 'spine', 'pelvis', 'breast', 'clavicle', 'shoulder', 'neck')):
        return 'trunk'
    for limb in ('upperarm', 'upperleg', 'lowerarm'):
        if name.startswith(limb):
            return limb + name[-2:]
    return 'other'


def surface(path):
    document, blob = load(path)
    primitive, = document['meshes'][0]['primitives']
    if (len(document['meshes']) != 1 or len(document['animations']) != 1 or
            primitive.get('targets') or 'WEIGHTS_1' in primitive['attributes'] or
            any('matrix' in node for node in document['nodes'])):
        raise ValueError('Expected the single MPFB body with one four-weight skeletal clip')
    data = body(document, blob)
    clip = Clip(document, blob)
    keys = {0.}
    for tracks in clip.tracks.values():
        for times, _, mode in tracks.values():
            if (mode not in ('STEP', 'LINEAR') or not np.isfinite(times).all() or
                    times[0] < 0 or np.any(np.diff(times) <= 0)):
                raise ValueError('Unexpected motion sampler')
            keys.update(times)
    if len(keys) < 3:
        raise ValueError('Missing keyed motion')
    return data, clip, keys


def partition(data):
    attrs, tri = data['attributes'], data['tri']
    joint_regions = np.array([REGIONS.index(rig_region(n)) for n in data['names']])
    weights = attrs['WEIGHTS_0']
    regions = joint_regions[attrs['JOINTS_0']]
    mass = np.stack([((regions == i) * weights).sum(axis=1)[tri].mean(axis=1)
                     for i in range(len(REGIONS))], axis=1)
    labels = mass.argmax(axis=1)
    if len(np.unique(labels)) != len(REGIONS):
        raise ValueError('Missing anatomical region')
    # UV/normal splits in this export have identical rest positions and
    # influences. Only these true seam neighbors may share a welded corner.
    _, first, weld = np.unique(attrs['POSITION'], axis=0, return_index=True, return_inverse=True)
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        np.testing.assert_array_equal(attrs[key], attrs[key][first][weld])
    return labels, weld[tri]


def hits(points, tri, faces, polygons, weld):
    tree = BVHTree.FromPolygons(points.tolist(), polygons, all_triangles=True, epsilon=1e-6)
    local = np.asarray(tree.overlap(tree), dtype=int).reshape(-1, 2)
    pairs = faces[local[local[:, 0] < local[:, 1]]]
    a, b = weld[pairs[:, 0]], weld[pairs[:, 1]]
    pairs = pairs[~(a[:, :, None] == b[:, None, :]).any(axis=(1, 2))]
    a, b = points[tri[pairs[:, 0]]], points[tri[pairs[:, 1]]]
    proper = np.zeros(len(pairs), dtype=bool)
    deep = proper.copy()
    for p, q in ((a, b), (b, a)):
        for i in range(3):
            found, margin = segment_triangle_hits(p[:, i], p[:, (i + 1) % 3], q, proper=True)
            proper |= found
            deep |= margin
    return tuple({tuple(pair) for pair in pairs[mask].tolist()} for mask in (proper, deep))


def compare(candidate, folder):
    if sha(CONTROL) != PARENT_SHA:
        raise ValueError('Expected the pinned low-arm contact control')
    digest = sha(candidate)
    before, after = (surface(path) for path in (CONTROL, candidate))
    data, control_clip, keys = before
    other, candidate_clip, other_keys = after
    if data['names'] != other['names'] or control_clip.duration != candidate_clip.duration:
        raise ValueError('Expected the same rig and timeline')
    np.testing.assert_array_equal(data['tri'], other['tri'])
    labels, weld = partition(data)
    candidate_labels, candidate_weld = partition(other)
    np.testing.assert_array_equal(labels, candidate_labels)
    # A single constant floor offset is compatible with the face IDs. Check
    # all skin indices, weights and centered rest positions for correspondence.
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        np.testing.assert_array_equal(data['attributes'][key], other['attributes'][key])
    positions = data['attributes']['POSITION'].astype(float)
    difference = other['attributes']['POSITION'].astype(float) - positions
    np.testing.assert_allclose(difference - difference[0], 0., rtol=0., atol=1e-6)
    if not np.array_equal(weld, candidate_weld):
        raise ValueError('Weld identity changed')
    tri = data['tri']
    faces = np.flatnonzero(labels != REGIONS.index('other'))
    polygons = tri[faces].tolist()
    ordered = np.array(sorted(keys | other_keys))
    times = np.sort(np.r_[ordered, (ordered[1:] + ordered[:-1]) / 2])
    rows, witnesses = [], []
    for index, seconds in enumerate(times):
        sets = [hits(posed_vertices(d, clip.world(seconds)), tri, faces, polygons, weld)
                for d, clip, _ in (before, after)]
        row = {}
        flags = Counter()
        for level, name in enumerate(('proper', 'margin_0_1mm')):
            parent, trial = (s[level] for s in sets)
            row[name] = dict(parent=len(parent), candidate=len(trial), incoming=len(trial-parent),
                             removed=len(parent-trial), persistent=len(parent & trial))
            for bit, selected in enumerate((parent, trial)):
                for pair in selected:
                    flags[pair] += 1 << (2 * level + bit)
        witnesses.extend((index, a, b, flags[(a, b)]) for a, b in sorted(flags))
        rows.append(dict(seconds=float(seconds), **row))
    if sha(CONTROL) != PARENT_SHA or sha(candidate) != digest:
        raise ValueError('Input changed during the comparison')
    folder.mkdir(parents=True, exist_ok=False)
    evidence = folder / 'face-pairs.npz'
    np.savez_compressed(evidence, pairs=np.array(witnesses, dtype=np.int32).reshape(-1, 4),
                        face_region=labels.astype(np.int8), seconds=times)
    added = any(row[key]['incoming'] for row in rows for key in ('proper', 'margin_0_1mm'))
    report = dict(status='ADDED_CROSSINGS' if added else 'NO_ADDED_CROSSINGS',
                  parent_sha256=PARENT_SHA, glb_sha256=digest, blender=bpy.app.version_string,
                  tool_sha256=sha(__file__), pair_file_sha256=sha(evidence), samples=len(times),
                  regions=REGIONS, face_counts=np.bincount(labels).tolist(),
                  sample_rule='All key times and interval midpoints from both clips, including zero.',
                  face_rule='Largest grouped mean influence per triangle. All disjoint region pairs and within-region pairs among trunk, both thighs, upper arms and forearms. Shared welded corners excluded.',
                  pair_columns=['sample_index', 'face_a', 'face_b', 'flags'],
                  flag_bits=['parent proper', 'candidate proper', 'parent >0.1 mm', 'candidate >0.1 mm'],
                  limits='Proper noncoplanar edge crossings at sampled poses. Plane margin measures piercing edge endpoints. Coplanar contacts, containment, intervening times and faces labeled other are outside this screen.',
                  candidate_intersection_free=all(row['proper']['candidate'] == 0 for row in rows),
                  measurements=rows)
    (folder / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(report['status'], len(times), 'samples', 'peak incoming',
          max(row['proper']['incoming'] for row in rows), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('new_report_directory', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    result = compare(args.candidate, args.new_report_directory)
    if result['status'] == 'ADDED_CROSSINGS':
        raise SystemExit(2)
