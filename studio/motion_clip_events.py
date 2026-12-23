"""Probe crossings between support ticks on both decoded skins.

The brackets cover sign changes, not tangencies or even numbers of crossings
inside a tick. Never infer pressure, movement approval or a continuous pass.
"""

import argparse
from functools import lru_cache

import numpy as np

from add_exercise import folder
from animation_recipe import ROOT, fingerprint, verify_file
from hand_capabilities_validate import Clip, body, posed_vertices
from motion_clip_build import SUBDIVISIONS
from motion_clip_geometry import FLOOR_BAND_M, SLIP_SUBSTEPS, patches, sampled_support
from motion_clip_review import TOOLS, check_source, read
from motion_clips import FPS, PROFILES, open_pack, pinned_glb, write
from squat_portable import fields, require


def state(gap):
    if not np.isfinite(gap):
        raise ValueError('Nonfinite patch height')
    return 'below' if gap < -FLOOR_BAND_M else 'clear' if gap > FLOOR_BAND_M else 'in_band'


def crossings(trace, evaluate):
    """Bisect a sign-changing bracket on the actual decoded patch minimum.

    The controlling vertex can switch. Re-skin the whole patch on each call.
    Keep the two sides instead of reporting a rounded time as exact.
    """
    rate = trace['rate_hz']
    events = []
    for patch, values in trace['gaps_m'].items():
        gaps = np.asarray(values)
        require(gaps.shape == (trace['samples'],) and np.isfinite(gaps).all(), 'Incomplete height trace')
        for side, boundary in [('below', -FLOOR_BAND_M), ('clear', FLOOR_BAND_M)]:
            outside = gaps < boundary if side == 'below' else gaps > boundary
            for index in np.flatnonzero(np.diff(outside)):
                tick = int(index)
                a, b = tick / rate, (tick + 1) / rate
                for i, t in ((tick, a), (tick+1, b)):
                    require(evaluate(t)[patch] == values[i], 'Patch and contact clock disagree')
                for _ in range(16):
                    mid = (a + b) / 2
                    if (state(evaluate(mid)[patch]) == side) == outside[tick]:
                        a = mid
                    else:
                        b = mid
                events.append(dict(patch=patch, tick=tick, boundary=side, entering=bool(outside[tick+1]),
                                   before_s=a, after_s=b, before_m=evaluate(a)[patch], after_m=evaluate(b)[patch]))
    return sorted(events, key=lambda row: row['before_s'])


def probe_intervals(events, evaluate):
    """Use the same interior query for both rigs, including asymmetric phases."""
    rows = []
    for tick in sorted({ev['tick'] for ev in events}):
        at_tick = sorted((ev for ev in events if ev['tick'] == tick), key=lambda row: row['before_s'])
        for left, right in zip(at_tick, at_tick[1:]):
            if left['after_s'] >= right['before_s']:
                continue
            t = (left['after_s'] + right['before_s']) / 2
            gaps = {name: sample(t) for name, sample in evaluate.items()}
            states = {name: {k: state(v) for k, v in values.items()} for name, values in gaps.items()}
            require(states['source'].keys() == states['mpfb'].keys(), 'Different support patches')
            clear = {name: sorted(k for k, v in values.items() if v == 'clear') for name, values in states.items()}
            rows.append(dict(tick=tick, time_s=t, gaps_m=gaps, states=states, clear_mismatch=clear['source'] != clear['mpfb'],
                             split={name: 0 < len(keys) < len(states[name]) for name, keys in clear.items()}))
    return rows


def patch_reader(clip, skin, areas):
    ids = np.concatenate(list(areas.values()))
    subset = dict(skin, attributes={k: a[ids] for k, a in skin['attributes'].items()})
    starts = np.cumsum([0] + [len(ids) for ids in areas.values()])[:-1]

    @lru_cache(maxsize=1024)
    def evaluate(t):
        y = posed_vertices(subset, clip.world(t))[:, 1]
        return dict(zip(areas, np.minimum.reduceat(y, starts).tolist(), strict=True))

    return evaluate


def audit(dest, review, expected_hash):
    key = review.name
    profile = PROFILES[key]
    tools = [fingerprint(ROOT / path) for path in (*TOOLS, 'studio/motion_clip_events.py')]
    target, binary, _ = pinned_glb(review / 'diagnostic.glb', expected_hash)
    meta = target['asset']['extras']['diagnostic']
    source = read(review / 'source.json')
    check_source(source, profile)
    fields(meta, variation=key, source_clip=profile.clip, source_sha256=profile.pack.sha256,
           source_receipt_sha256=fingerprint(review / 'source.json')['sha256'],
           retarget_sha256=fingerprint(review / 'retarget.json')['sha256'],
           motion_sha256=source['normalized']['sha256'], movement_approved=False, public_ready=False)
    verify_file(source['normalized'], review)
    scale = read(review / 'retarget.json')['solve']['scale']
    g, b, _ = open_pack(profile.pack)
    original = dict(g, animations=[g['animations'][source['index']]])
    rate = FPS * SUBDIVISIONS * SLIP_SUBSTEPS
    results, evaluate = {}, {}
    for name, model in [('source', (original, b)), ('mpfb', (target, binary))]:
        clip, skin = Clip(*model), body(*model)
        areas = patches(skin, profile.contact, name == 'source')
        reference = source['evidence']['patch_slip']['gaps_m'] if name == 'mpfb' else None
        trace = sampled_support(clip, skin, areas, rate, profile.contact, reference, scale if reference else 1.)
        if name == 'source':
            fields(source['evidence'], patch_slip=trace)
        evaluate[name] = patch_reader(clip, skin, areas)
        results[name] = dict(events=crossings(trace, evaluate[name]), phases=trace['phases'],
                             patches=trace['patches'], samples=trace['samples'], tick_pass=trace['passed'])
    probes = probe_intervals(results['source']['events'] + results['mpfb']['events'], evaluate)
    for ref in tools:
        verify_file(ref, ROOT)
    model = fingerprint(review / 'diagnostic.glb')
    fields(model, sha256=expected_hash)
    report = dict(schema='fms-support-events/1', variation=key, glb=model, pack=source['source'],
                  animation_sha256=source['animation_sha256'], tools=tools, rate_hz=rate, probes=probes,
                  floor_band_m=FLOOR_BAND_M, movement_approved=False, public_ready=False,
                  eligible_for_assessment=False, **results)
    dest.mkdir(parents=True)
    write(dest / 'support-events.json', report)
    print(key, 'interior probes', len(probes), 'clearance state mismatches',
          sum(p['clear_mismatch'] for p in probes), 'tick pass', {k: v['tick_pass'] for k, v in results.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('variation', choices=PROFILES)
    parser.add_argument('--review', required=True)
    parser.add_argument('--glb-sha256', required=True)
    args = parser.parse_args()
    audit(folder(args.run, args.variation), folder(args.review, args.variation), args.glb_sha256)
    raise SystemExit(2)
