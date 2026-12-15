"""Check a frozen elbow derivative against its parent, including nearby unedited faces.

Test the whole mesh against every incident triangle at the source clock
and its midpoints. A change in total count cannot clear a new piercing.
Proper transverse intersections only. Coplanarity, swept contact and
anatomical appearance remain unevaluated.
"""

import argparse
from hashlib import sha256

import numpy as np

from animation_recipe import fingerprint
from hand_capabilities_validate import Clip, body, posed_vertices, preservation
from hand_collision_candidates import incident_pairs
from hand_elbow_diagnostics import crossing_flags
from hand_upper_limb_reference import interval_crossings
from motion_clip_elbow import CONTROLS, checked_elbow, elbow_digest, elbow_patch, elbow_skin
from motion_clip_shapes import Playback, verify_derivative
from motion_clips import FPS, ROOT, candidate, directory, pinned_glb, write
from squat_pelvis_audit import adjacent_hits
from squat_portable import fields, require


def hits(points, tri, welded, groups):
    """Combine two independent transverse tests without voting away a disagreement."""
    require(np.isfinite(points).all(), 'Invalid comparison surface')
    pairs = incident_pairs(points[tri], groups)
    same = welded[pairs[:, 0], :, None] == welded[pairs[:, 1], None, :]
    common = same.sum(axis=(1, 2))
    ordinary = pairs[common == 0]
    proper, deep = crossing_flags(points, tri, ordinary)
    segments = set(map(tuple, ordinary[proper].tolist()))
    intervals = set(map(tuple, interval_crossings(points, tri, ordinary)))
    # A shared corner is expected. Check its opposite edges separately.
    one = common == 1
    corner, margin = adjacent_hits(points, tri, pairs[one], same[one])
    return dict(confirmed=sorted(segments & intervals), segments_only=sorted(segments - intervals),
                intervals_only=sorted(intervals - segments), margin=ordinary[deep].tolist(),
                corner=corner.tolist(), corner_margin=margin.tolist())


def differences(before, after):
    result = {}
    for kind in before:
        old, new = (set(map(tuple, row[kind])) for row in (before, after))
        result[kind] = dict(before=len(old), after=len(new), introduced=sorted(new - old),
                            resolved=sorted(old - new))
    return result


def summarize(rows):
    require(rows, 'Missing intersection samples')
    summary = {}
    for kind in rows[0]['changes']:
        counts = [r['changes'][kind] for r in rows]
        peak = max(range(len(rows)), key=lambda i: counts[i]['after'])
        summary[kind] = dict(before=sum(c['before'] for c in counts), after=sum(c['after'] for c in counts),
                             introduced=sum(len(c['introduced']) for c in counts),
                             resolved=sum(len(c['resolved']) for c in counts),
                             peak_time_s=rows[peak]['time_s'], peak_count=counts[peak]['after'])
    return summary


def compare(run, key, parent, review, expected):
    profile = candidate(key)
    control = directory(parent) / key
    source = directory(review) / key
    dest = directory(run) / key
    require(all(p.resolve() == p for p in (control, source, dest)), 'Unexpected elbow path')
    old = Clip(*pinned_glb(control / 'diagnostic.glb', CONTROLS[key])[:2])
    new = Clip(*pinned_glb(source / 'diagnostic.glb', expected)[:2])
    fit = checked_elbow(source / 'elbow-fit.json')
    verify_derivative(old, new, fit)
    before, after = [body(c.gltf, c.blob) for c in (old, new)]
    preservation(after, elbow_skin(before, fit))
    playback = Playback(new, after, fit)
    for clip, path in ((old, control), (new, source)):
        meta = clip.gltf['asset']['extras']['diagnostic']
        fields(meta, variation=key, source_sha256=profile['source_sha256'],
               movement_approved=False, public_ready=False)
        for file, pin in (('retarget.json', 'retarget_sha256'), ('motion.json', 'motion_sha256'),
                          ('source.json', 'source_receipt_sha256')):
            require(sha256((path / file).read_bytes()).hexdigest() == meta[pin], 'Changed elbow input')
    for name in ('motion.json', 'source.json'):
        require((control / name).read_bytes() == (source / name).read_bytes(), 'Different source motion')
    _, weld, slots = elbow_patch(before, fit)
    tri = before['tri']
    affected = slots.any(axis=1) | playback.active
    faces = np.flatnonzero(affected[tri].any(axis=1))
    x = before['attributes']['POSITION'][tri[faces], 0].mean(axis=1)
    groups = [faces[x < 0], faces[x >= 0]]
    require(all(len(group) for group in groups), 'Expected both elbows')
    tools = [fingerprint(ROOT / 'studio' / name) for name in (
        'motion_clip_intersections.py', 'motion_clip_elbow.py', 'motion_clip_crease.py', 'motion_clip_strain.py',
        'motion_clip_shapes.py', 'motion_clip_corrective.py', 'hand_lab_export.py', 'hand_reusable_export.py',
        'hand_reusable.py', 'heatsy_gltf.py',
        'motion_clips.py', 'hand_capabilities_validate.py', 'hand_collision_candidates.py',
        'hand_elbow_diagnostics.py', 'hand_upper_limb_reference.py', 'head_support_validate.py',
        'squat_pelvis_audit.py')]
    dest.mkdir(parents=True)
    rows = []
    rate = 2 * FPS
    last = round(new.duration * rate)
    require(abs(new.duration - last / rate) < 1e-6 and last % 2 == 0, 'Unexpected action clock')
    for tick in range(last + 1):
        t = tick / rate
        a, b = posed_vertices(before, old.world(t)), playback.posed(new.world(t), t)
        require(np.array_equal(a[~affected], b[~affected]), 'Unexpected displacement outside elbows')
        first, second = (hits(points, tri, weld[tri], groups) for points in (a, b))
        rows.append(dict(time_s=t, before=first, after=second, changes=differences(first, second)))
    summary = summarize(rows)
    for tool in tools:
        fields(fingerprint(ROOT / tool['path']), **tool)
    for path, pin in ((control, CONTROLS[key]), (source, expected)):
        fields(fingerprint(path / 'diagnostic.glb'), sha256=pin)
    report = dict(schema='fms-elbow-crossings/1', variation=key, parent_sha256=CONTROLS[key],
                  glb_sha256=expected, fit_sha256=elbow_digest(fit), incident_faces=len(faces),
                  mesh_faces=len(tri), fps=rate, samples=rows, summary=summary,
                  disagreement=any(summary[k][s] for k in ('segments_only', 'intervals_only')
                                   for s in ('before', 'after')),
                  candidate_hits=any(c['after'] for c in summary.values()),
                  engineering='BLOCKED', public_ready=False, movement_approved=False, tools=tools)
    write(dest / 'intersections.json', report)
    print(key, len(rows), summary, fingerprint(dest / 'intersections.json')['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('key', choices=CONTROLS)
    parser.add_argument('--parent', required=True)
    parser.add_argument('--review', required=True)
    parser.add_argument('--glb-sha256', required=True)
    args = parser.parse_args()
    compare(args.run, args.key, args.parent, args.review, args.glb_sha256)
    raise SystemExit(2)
