"""Rule out isolated two-point weight repairs on the frozen elbow field.

Each endpoint can transfer any available mass between its two hinge bones.
All other material points stay fixed. Keep each incident edge that is in
band at a sampled time in band at that time. Ignore area, folds and
collisions, so a rejection is useful but the converse cannot qualify a fit.
"""

import argparse
from itertools import product

import numpy as np

from animation_recipe import fingerprint
from hand_capabilities_validate import Clip, body, posed_vertices
from motion_clip_crease import SPRINT, dot
from motion_clip_elbow import CONTROLS, CREASE_SHA, checked_elbow, elbow_digest, elbow_patch, elbow_skin
from motion_clip_rig import CanonicalRig, bind_body
from motion_clip_strain import failed, norm, surface_edges
from motion_clips import FPS, directory, pinned_glb, write
from squat_portable import require


RATE = FPS * 16


def hull(vectors, changes, bounds):
    """Outer hull of all permissible scalar transfers, including disconnected pieces.

    For an already healthy neighbor, ||v + z d||² in [.25, 4] gives one
    closed interval minus at most one open interval. Keep both roots. A
    large transfer can jump over a forbidden interval and be feasible again.
    Record only the constraints that trim an end of the hull.
    """
    require(vectors.shape == changes.shape and vectors.ndim == 3 and vectors.shape[-1] == 3 and
            np.isfinite(vectors).all() and np.isfinite(changes).all() and
            np.isfinite(bounds).all() and bounds[0] <= 0 <= bounds[1], 'Invalid neighbor motion')
    speed2 = dot(changes, changes)
    use = (speed2 > 1e-14) & ~failed(norm(vectors))
    if not use.any():
        return list(bounds), []
    t, edge = np.where(use)
    a, b, c = speed2[use], dot(vectors, changes)[use], dot(vectors, vectors)[use]
    # Bias the diagnostic outwards. Omitting tiny derivatives and nearly
    # tangent exclusions can only make a rejection harder to obtain.
    pad = 1e-9
    r = np.sqrt(np.maximum(0., b*b - a*(c - 4.)))
    left, right = (-b - r) / a - pad, (-b + r) / a + pad
    disc = b*b - a*(c - .25)
    root = np.sqrt(np.maximum(disc, 0.))
    start, end = (-b - root) / a + pad, (-b + root) / a - pad
    lo, hi = bounds
    evidence = []

    def record(i, kind, value):
        evidence.append(dict(tick=int(t[i]), neighbor=int(edge[i]), limit=kind, transfer=float(value)))
        return value

    if left.max() > lo:
        lo = record(left.argmax(), 'long', left.max())
    if right.min() < hi:
        hi = record(right.argmin(), 'long', right.min())
    for sign in (1, -1):
        value = lo if sign == 1 else hi
        # Walk over overlapping excluded intervals, but never over an
        # allowed singleton between two open intervals.
        while True:
            candidates = np.flatnonzero((start < value) & (value < end))
            if not len(candidates):
                break
            endpoint = end if sign == 1 else start
            i = candidates[np.argmax(sign * endpoint[candidates])]
            value = record(i, 'short', endpoint[i])
        if sign == 1:
            lo = value
        else:
            hi = value
    require(lo <= 0 <= hi, 'Hull excluded the unchanged field')
    return [float(lo), float(hi)], evidence


def upper_bound(vector, da, db, limits):
    """Maximize separately per pose. A convex norm is bounded by its box corners."""
    corners = np.stack([norm(vector + b*db - a*da) for a, b in product(*limits)])
    require(np.isfinite(corners).all(), 'Nonfinite corner bound')
    envelope = corners.max(axis=0)
    index = int(envelope.argmin())
    return index, float(envelope[index]), corners[:, index].tolist()


def analyze(points, delta, prior, rest, edges, bounds, labels):
    """All quantities are in welded material coordinates on one shared bind."""
    u, v = edges.T
    length = norm(rest[v] - rest[u])
    ratios = norm(points[:, v] - points[:, u]) / length
    require(len(labels) == len(ratios) and np.isfinite(ratios).all() and
            np.all(length >= .0005), 'Unexpected edge samples')
    findings = []
    for i in np.flatnonzero((ratios < .5).any(axis=0)):
        a, b = edges[i]
        support, limits = [], []
        for j in (a, b):
            near = np.flatnonzero(((u == j) | (v == j)) & (np.arange(len(u)) != i))
            other = np.where(u[near] == j, v[near], u[near])
            r = (points[:, j, None] - points[:, other]) / length[near, None]
            direction = delta[:, j, None] / length[near, None]
            interval, evidence = hull(r, direction, bounds[j])
            for detail in evidence:
                key, tick = labels[detail['tick']]
                detail.update(clip=key, tick=tick, neighbor=int(other[detail['neighbor']]), vertex=int(j))
            support.extend(evidence)
            limits.append(interval)
        index, bound, values = upper_bound((points[:, b] - points[:, a]) / length[i],
                                           delta[:, a] / length[i], delta[:, b] / length[i], limits)
        old = norm(prior[:, b] - prior[:, a]) / length[i]
        findings.append(dict(pair=edges[i].tolist(), rest_m=float(length[i]), limits=limits,
                             parent_min=float(old.min()), minimum=float(ratios[:, i].min()),
                             bound_clip=labels[index][0], bound_tick=labels[index][1],
                             corners=values, upper_bound=bound, excluded=bound < .5 - 1e-8,
                             supporting_constraints=support))
    return findings


def motion(clip, before, after, prepared, slots, ids):
    def restrict(skin):
        return dict(skin, attributes={k: v[ids] for k, v in skin['attributes'].items()})

    velocity = restrict(prepared)
    velocity['attributes']['WEIGHTS_0'] = slots[ids]
    skins = restrict(after), velocity, restrict(before)
    last = round(clip.duration * RATE)
    require(abs(last / RATE - clip.duration) < 1e-6, 'Unexpected elbow clock')
    samples = []
    for tick in range(last + 1):
        world = clip.world(tick / RATE)
        samples.append([posed_vertices(s, world) for s in skins])
    return np.asarray(samples)


def study(run, parent, sprint, calibration):
    fit = checked_elbow(directory(calibration) / 'elbow-fit.json')
    require(elbow_digest(fit) == CREASE_SHA, 'Expected the crease experiment')
    rest = CanonicalRig(*bind_body()).bind.points
    blocks, labels, records = [], [], []
    for key, pin in {**CONTROLS, 'sprint-control': SPRINT}.items():
        transfer = key == 'sprint-control'
        path = (directory(sprint) / key / 'control.glb' if transfer else
                directory(parent) / key / 'diagnostic.glb')
        g, b, _ = pinned_glb(path, pin)
        clip, before = Clip(g, b), body(g, b)
        after = elbow_skin(before, fit, transfer=transfer)
        prepared, weld, slots = elbow_patch(before, fit)
        active = slots.any(axis=1)
        if not blocks:
            edges, _ = surface_edges(rest, before)
            edges = np.unique(np.sort(weld[edges[active[edges].any(axis=1)]], axis=1), axis=0)
            ids = np.unique(edges)
            local = np.searchsorted(ids, edges)
            weights = after['attributes']['WEIGHTS_0'][ids].astype(float)
            bounds = np.stack([-(weights * (slots[ids] > 0)).sum(axis=1),
                               (weights * (slots[ids] < 0)).sum(axis=1)], axis=1)
            reference = [weld, slots, before['tri'], before['ibm']]
        require(all(np.array_equal(x, y) for x, y in zip(reference, (weld, slots, before['tri'], before['ibm']))),
                'Different crease neighborhood')
        block = motion(clip, before, after, prepared, slots, ids)
        blocks.append(block)
        labels.extend((key, i) for i in range(len(block)))
        records.append(dict(clip=key, sha256=pin, samples=len(block)))
    rows = analyze(*np.concatenate(blocks).transpose(1, 0, 2, 3), rest[ids], local, bounds, labels)
    for row in rows:
        row['pair'] = ids[row['pair']].tolist()
        for item in row['supporting_constraints']:
            for field in ('vertex', 'neighbor'):
                item[field] = int(ids[item[field]])
    folder = directory(run)
    folder.mkdir(parents=True)
    report = dict(schema='fms-crease-limits/1', fit_sha256=CREASE_SHA, parents=records, rate_hz=RATE,
                  mode='fixed-track replay, two scalar transfers, preserve healthy edge-times',
                  edges=len(edges), short=len(rows), ruled_out=sum(r['excluded'] for r in rows),
                  findings=rows, engineering='BLOCKED', public_ready=False, movement_approved=False)
    write(folder / 'limits.json', report)
    print(len(rows), report['ruled_out'], fingerprint(folder / 'limits.json')['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('parent')
    parser.add_argument('sprint')
    parser.add_argument('calibration')
    args = parser.parse_args()
    study(args.run, args.parent, args.sprint, args.calibration)
    raise SystemExit(2)
