"""Rule out incompatible source actions before building an MPFB diagnostic.

These are necessary geometric observations, never an exercise matcher.
Penetrated patches count as non-clear only for exclusion. Report them
separately. Endpoint agreement cannot certify a repeat, technique or rights.
"""

import argparse
from collections import Counter
from hashlib import sha256

import numpy as np

from animation_recipe import fingerprint
from carry_geometry import FLOOR_BAND_M
from hand_capabilities_validate import POSITION_TOLERANCE_M, Clip, body, posed_vertices
from locomotion import point
from motion_clip_build import SUBDIVISIONS
from motion_clip_contacts import runs
from motion_clip_events import crossings, patch_reader
from motion_clip_geometry import SLIP_SUBSTEPS, patches, sampled_support
from motion_clips import (ADDON, BASIC, FPS, PROFILES, ROOT, directory, inventory_inputs,
                          open_pack, structure, write)
from squat_portable import fields, json_record, require


def clearance(gaps):
    """Independent patch minima. Never substitute body height or average the two feet."""
    values = np.asarray(gaps)
    require(values.ndim == 2 and values.shape[1] == 2 and len(values) >= 2 and
            values.dtype.kind in 'fi' and np.isfinite(values).all(), 'Invalid bilateral gaps')
    clear = values > FLOOR_BAND_M
    split = clear[:, 0] != clear[:, 1]
    return dict(count=len(values), boundary_clear=bool(clear[[0, -1]].any()),
                unilateral=runs(split), both_clear=runs(clear.all(axis=1)),
                penetrated=runs((values < -FLOOR_BAND_M).any(axis=1)))


def rolling_screen(keys, subframes):
    """A failed key cannot disappear at a finer rate. Flight count needs the finer rate."""
    coarse = clearance(keys)
    if coarse['boundary_clear']:
        return dict(keys=coarse, exclusion='boundary-clear')
    if coarse['unilateral']:
        return dict(keys=coarse, exclusion='unilateral-key')
    gaps = np.asarray(subframes())
    fine = clearance(gaps)
    require(len(gaps) == (len(keys) - 1) * SUBDIVISIONS + 1 and
            np.array_equal(gaps[::SUBDIVISIONS], keys), 'Inconsistent sole clock')
    reason = ('unilateral-subframe' if fine['unilateral'] else
              'flight-count' if len(fine['both_clear']) != 2 else None)
    return dict(keys=coarse, bake=fine, exclusion=reason)


def palm_screen(prone, gaps):
    """Report an upper-height veto and preserve the stricter four-patch evidence."""
    values = np.asarray(gaps)
    require(values.shape == (len(prone), 4) and len(prone) >= 2 and
            np.asarray(prone).dtype.kind == 'b' and np.asarray(prone).ndim == 1 and
            values.dtype.kind in 'fi' and np.isfinite(values).all(), 'Invalid prone samples')
    palms = values[:, :2]
    reason = ('not-prone' if not all(prone) else
              'palm-clear' if (palms > FLOOR_BAND_M).any() else None)
    return dict(exclusion=reason, prone_keys=runs(np.asarray(prone)),
                highest_palm_m=float(palms.max()), highest_palm_frame=int(palms.max(axis=1).argmax()),
                four_in_band=runs((abs(values) <= FLOOR_BAND_M).all(axis=1)),
                penetrated=runs((values < -FLOOR_BAND_M).any(axis=1)))


def endpoint_screen(first, last):
    """Only veto a direct repeat. A new cut or a bridge would be a different motion."""
    require(first.shape == last.shape and first.ndim == 2 and first.shape[1] == 3 and
            len(first) > 0 and np.isfinite(first).all() and np.isfinite(last).all(),
            'Invalid endpoint surfaces')
    distance = np.linalg.norm(last - first, axis=1)
    vertex = int(distance.argmax())
    seam = float(distance[vertex])
    return dict(seam_m=seam, vertex=vertex, strict_limit_m=POSITION_TOLERANCE_M,
                direct_repeat='incompatible' if seam >= POSITION_TOLERANCE_M else 'needs-review')


def flight_clock(clip, skin):
    """Keep split takeoffs and landings visible even between two bilateral ticks."""
    policy = 'stance-flight'
    areas = patches(skin, policy, True)
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    trace = sampled_support(clip, skin, areas, rate, policy)
    events = crossings(trace, patch_reader(clip, skin, areas))
    return dict(rate_hz=rate, samples=trace['samples'], phases=trace['phases'],
                slip=trace['patches'], tick_pass=trace['passed'],
                clearance_crossings=[e for e in events if e['boundary'] == 'clear'])


def sample(clip, skin, count):
    areas = {**patches(skin, 'stance-flight', True), **patches(skin, 'palm-toe-support', True)}
    ids = [areas[name] for name in ('sole.L', 'sole.R', 'palm.L', 'palm.R', 'toe.L', 'toe.R')]
    starts = np.cumsum([0] + [len(group) for group in ids[:-1]])

    def reader(groups):
        rows = np.concatenate(groups)
        region = dict(skin, attributes={k: a[rows] for k, a in skin['attributes'].items()})
        return lambda world: np.minimum.reduceat(posed_vertices(region, world)[:, 1], starts[:len(groups)])

    measure = reader(ids)
    gaps, prone = [], []
    for frame in range(count):
        world = clip.world(frame / FPS)
        gaps.append(measure(world))
        head, pelvis, left, right = [point(world, clip.by_name[k])[2]
                                      for k in ('head', 'pelvis', 'foot_l', 'foot_r')]
        require(np.isfinite([head, pelvis, left, right]).all(), 'Invalid source landmark')
        prone.append(head > pelvis > max(left, right))
    gaps = np.stack(gaps)

    def between():
        feet = reader(ids[:2])
        rate = FPS * SUBDIVISIONS
        return [feet(clip.world(i / rate)) for i in range((count - 1) * SUBDIVISIONS + 1)]

    rolling = rolling_screen(gaps[:, :2], between)
    planted = palm_screen(prone, gaps[:, 2:])
    # Keep single-play eligibility separate from an incompatible repeat.
    # Only spend the dense decode on survivors of the cheap exclusions.
    survivors = [r for r in (rolling, planted) if r['exclusion'] is None]
    if survivors:
        endpoints = endpoint_screen(*(posed_vertices(skin, clip.world(t)) for t in (0., clip.duration)))
        for row in survivors:
            row['source_endpoints'] = endpoints
    if rolling['exclusion'] is None:
        rolling['flight_clock'] = flight_clock(clip, skin)
    return {'stance-flight': rolling, 'palm-toe-support': planted}


def screen(run, inventory, expected):
    path = directory(inventory) / 'inventory.json'
    assets = [p.asset for p in PROFILES.values()]
    inventory_inputs(inventory, expected, assets)
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, 'Changed inventory')
    record = json_record(raw)
    dest = directory(run)
    dest.mkdir(parents=True)
    rows = []
    tools = [fingerprint(ROOT / 'studio' / name) for name in
             ('motion_clip_screen.py', 'motion_clip_build.py', 'motion_clip_geometry.py',
              'motion_clip_contacts.py', 'motion_clip_events.py', 'hand_capabilities_validate.py', 'carry_geometry.py',
              'locomotion.py')]
    for pack, group in zip((ADDON, BASIC), record['packs'], strict=True):
        g, b, _ = open_pack(pack)
        skin = body(g, b)
        for i, (action, entry) in enumerate(zip(g['animations'], group['clips'], strict=True)):
            row = dict(pack_sha256=pack.sha256, index=i, clip=action['name'], asset=entry['asset'],
                       animation_sha256=entry['animation_sha256'], generation_state=entry['generation_state'])
            rows.append(row)
            try:
                info = structure(g, b, action)
            except ValueError as error:
                fields(entry, status='BLOCKED', reason=str(error))
                row.update(blocked=str(error))
                continue
            count = round(info['duration_s'] * FPS) + 1
            fields(entry, status='PASS', frames=count, **info)
            row.update(frames=count, observations=sample(Clip(g, b, i), skin, count))
    summary = {}
    for policy in ('stance-flight', 'palm-toe-support'):
        reasons = Counter(row['observations'][policy]['exclusion'] or 'needs-review'
                          for row in rows if 'observations' in row)
        summary[policy] = dict(reasons)
    inventory_inputs(inventory, expected, assets)
    for pin in tools:
        fields(fingerprint(ROOT / pin['path']), **pin)
    report = dict(schema='fms-source-screen/1', inventory_sha256=expected, fps=FPS,
                  bake_fps=FPS * SUBDIVISIONS, band_m=FLOOR_BAND_M, clips=rows,
                  summary=summary, tools=tools, movement_approved=False, public_ready=False,
                  scope='Exclusion only. No registration, contact qualification or rights decision.')
    write(dest / 'screen.json', report)
    print(dest, summary, fingerprint(dest / 'screen.json')['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--inventory', required=True)
    parser.add_argument('--inventory-sha256', required=True)
    args = parser.parse_args()
    screen(args.run, args.inventory, args.inventory_sha256)
    raise SystemExit(2)
