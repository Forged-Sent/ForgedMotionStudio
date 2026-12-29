"""Independently check for reversals while a contact point stays in band.

This supplemental diagnostic can veto a rolling fit. It cannot qualify
support, compare pressure, replace the whole-stance test or approve motion.
"""

import argparse
from itertools import combinations

import numpy as np

from add_exercise import folder
from animation_recipe import ROOT, fingerprint, verify_file
from carry_geometry import FLOOR_BAND_M, SLIP_LIMIT_M
from hand_capabilities_validate import Clip, body, posed_vertices
from motion_clip_build import SUBDIVISIONS
from motion_clip_geometry import SLIP_SUBSTEPS, patches
from motion_clip_review import TOOLS, read
from motion_clip_shapes import Playback
from motion_clips import FPS, PROFILES, open_pack, pinned_glb, write
from squat_portable import fields, require


def excursions(ticks, vertices, xz):
    """Separate each material run, then measure entry and all-pairs drift.

    The diagonal of a run's horizontal bounding box is an upper bound.
    Only skip its pair search if that bound cannot exceed the current peak.
    """
    ticks, vertices, xz = map(np.asarray, (ticks, vertices, xz))
    require(ticks.ndim == 1 and ticks.shape == vertices.shape and xz.shape == (len(ticks), 2)
            and ticks.dtype.kind in 'iu' and vertices.dtype.kind in 'iu' and
            np.all(ticks >= 0) and np.all(vertices >= 0) and np.isfinite(xz).all(),
            'Invalid active point samples')
    order = np.lexsort((ticks, vertices))
    t, ids, p = ticks[order], vertices[order], xz[order]
    require(not np.any((ids[1:] == ids[:-1]) & (t[1:] == t[:-1])), 'Repeated point at one tick')
    cuts = np.flatnonzero((ids[1:] != ids[:-1]) | (t[1:] != t[:-1]+1)) + 1
    runs = []
    entry, diameter, travel = None, None, None
    long_paths = 0
    for indices in np.split(np.arange(len(t)), cuts):
        if not len(indices):
            continue
        points = p[indices]
        vertex, start = int(ids[indices[0]]), int(t[indices[0]])
        runs.append((start, vertex, points))
        # Sum every horizontal step before pruning the diameter search.
        # Reversals count twice here. This is sensitive to sample density
        # and noise, so keep it distinct from the displacement threshold.
        length = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())
        long_paths += int(length > SLIP_LIMIT_M)
        if travel is None or length > travel['distance_m']:
            travel = dict(distance_m=length, vertex=vertex, start=start, end=start+len(points)-1)
        distance = np.linalg.norm(points - points[0], axis=1)
        if entry is None or distance.max() > entry['distance_m']:
            entry = dict(distance_m=float(distance.max()), vertex=vertex, start=start,
                         end=start + int(distance.argmax()))
        if diameter and np.linalg.norm(points.max(0)-points.min(0)) <= diameter['distance_m']:
            continue
        for offset in range(0, len(points), 64):
            pairs = np.linalg.norm(points[offset:offset+64, None] - points[None], axis=2)
            if diameter is None or pairs.max() > diameter['distance_m']:
                i, j = np.unravel_index(pairs.argmax(), pairs.shape)
                diameter = dict(distance_m=float(pairs[i, j]), vertex=vertex,
                                start=start + offset + int(i), end=start + int(j))

    # On any overlapping runs, the difference of endpoint displacements
    # cancels every common shift. Half its norm bounds the larger residual.
    # This samples overlap endpoints only, not the strongest possible bound.
    bound = None
    for (a, first, left), (b, second, right) in combinations(runs, 2):
        lo, hi = max(a, b), min(a+len(left), b+len(right)) - 1
        if hi <= lo:
            continue
        delta = (left[hi-a] - left[lo-a]) - (right[hi-b] - right[lo-b])
        value = float(np.linalg.norm(delta) / 2)
        if bound is None or value > bound['lower_bound_m']:
            bound = dict(lower_bound_m=value, vertices=[first, second], start=lo, end=hi)
    return dict(active_rows=len(set(ids.tolist())), active_row_ticks=len(t), runs=len(runs),
                entry=entry, diameter=diameter, translation_bound=bound,
                longest_path=travel, paths_over_slip_distance=long_paths,
                within_limit=diameter is not None and diameter['distance_m'] <= SLIP_LIMIT_M)


def endpoint_step(ids, first, last):
    """A straight restart is a separate experiment, never a new contact run."""
    require(first.shape == last.shape == (len(ids), 3) and np.isfinite(first).all()
            and np.isfinite(last).all(), 'Incomplete endpoint surface')
    common = (abs(first[:, 1]) <= FLOOR_BAND_M) & (abs(last[:, 1]) <= FLOOR_BAND_M)
    steps = np.linalg.norm((last[common] - first[common])[:, [0, 2]], axis=1)
    return dict(shared_vertices=len(steps), above_limit=int((steps > SLIP_LIMIT_M).sum()),
                horizontal_m=float(steps.max()) if len(steps) else None,
                vertex=int(np.asarray(ids)[common][steps.argmax()]) if len(steps) else None)


def measure(clip, skin, areas, rate):
    ids = np.concatenate(list(areas.values()))
    Playback(clip, skin).require_fixed(ids)
    subset = dict(skin, attributes={k: v[ids] for k, v in skin['attributes'].items()})
    count = round(clip.duration * rate) + 1
    active = {name: [] for name in areas}
    first, wrap = {}, {}
    for tick in range(count):
        xyz = posed_vertices(subset, clip.world(tick / rate))
        require(np.isfinite(xyz).all(), 'Nonfinite patch')
        offset = 0
        for name, rows in areas.items():
            local = xyz[offset:offset+len(rows)]
            if tick == 0:
                first[name] = local.copy()
            if tick == count-1:
                wrap[name] = endpoint_step(rows, first[name], local)
            indices = np.flatnonzero(abs(local[:, 1]) <= FLOOR_BAND_M)
            if len(indices):
                active[name].append((np.full(len(indices), tick), rows[indices], local[indices][:, [0, 2]]))
            offset += len(rows)
    result = {}
    for name, samples in active.items():
        require(samples, 'No in-band support on ' + name)
        result[name] = excursions(*(np.concatenate(group) for group in zip(*samples, strict=True)))
        result[name]['hard_restart'] = wrap[name]
    return dict(samples=count, patches=result)


def audit(dest, review, expected_hash):
    profile = PROFILES[review.name]
    tools = [fingerprint(ROOT / path) for path in (*TOOLS, 'studio/motion_clip_excursion.py')]
    target, binary, _ = pinned_glb(review / 'diagnostic.glb', expected_hash)
    fields(target['asset']['extras']['diagnostic'], source_sha256=profile.pack.sha256,
           source_clip=profile.clip, variation=review.name, movement_approved=False, public_ready=False,
           source_receipt_sha256=fingerprint(review / 'source.json')['sha256'],
           retarget_sha256=fingerprint(review / 'retarget.json')['sha256'])
    geometry = read(review / 'geometry.json')
    fields(geometry, glb_sha256=expected_hash, variation=review.name, public_ready=False)
    source = read(review / 'source.json')
    g, b, _ = open_pack(profile.pack)
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    observed = {}
    for lane, clip, skin, reference in (
            ('source', Clip(g, b, profile.clip), body(g, b), source['evidence']),
            ('mpfb', Clip(target, binary), body(target, binary), geometry)):
        areas = patches(skin, profile.contact, lane == 'source')
        record = measure(clip, skin, areas, rate)
        trace = reference['patch_slip']
        fields(trace, rate_hz=rate, samples=record['samples'])
        for name, value in record['patches'].items():
            require(abs(value['entry']['distance_m'] - trace['patches'][name]['peak_m']) < 1e-10,
                    'Contact entry replay differs')
        observed[lane] = record
    for tool in tools:
        verify_file(tool, ROOT)
    fields(fingerprint(review / 'diagnostic.glb'), sha256=expected_hash)
    dest.mkdir(parents=True)
    write(dest / 'excursion.json', dict(schema='fms-contact-excursion/1', variation=review.name,
          glb_sha256=expected_hash, pack=source['source'], animation_sha256=source['animation_sha256'],
          tools=tools, rate_hz=rate, floor_band_m=FLOOR_BAND_M, slip_limit_m=SLIP_LIMIT_M,
          movement_approved=False, public_ready=False, eligible_for_assessment=False, **observed))
    for lane, result in observed.items():
        print(lane, {name: v['diameter'] for name, v in result['patches'].items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--review', required=True)
    parser.add_argument('--glb-sha256', required=True)
    args = parser.parse_args()
    audit(folder(args.run, args.variation), folder(args.review, args.variation), args.glb_sha256)
    raise SystemExit(2)
