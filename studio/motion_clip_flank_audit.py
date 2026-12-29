"""Replay a flank study and compare every incident edge and face, including the fixed boundary.

Report new failures at the *same instant* separately from lifetime unions.
This local regression check cannot replace whole-mesh or contact review.
"""

import argparse

import numpy as np

from hand_capabilities_validate import Clip, body, posed_vertices, sha
from hand_cycle_validate import prepare_deformation
from heatsy_gltf import accessor, load
from motion_clip_corrective import operators_at
from motion_clip_driver import interpolate
from motion_clip_flank import transport
from motion_clip_flank_review import PARENTS, UNAPPROVED, replay, study_record, verify
from motion_clip_rig import bind_body
from motion_clip_strain import doubled_areas, failed, ratios
from motion_clips import directory, encoded, write
from squat_portable import require


def incident(active):
    """Select after preparing *all* elements. A free-only mask would hide boundary tears."""
    g, b = bind_body()
    skin = body(g, b)
    bind = posed_vertices(skin, Clip(g, b).world(0.))
    edges, lengths, faces, areas = prepare_deformation(bind, skin['tri'], np.ones(len(bind), bool))
    use = active[edges].any(axis=1)
    touch = active[faces].any(axis=1)
    rows = np.unique(faces[touch])
    require(len(edges) == 178215 and len(faces) == 105776 and use.any() and touch.any(),
            'Unexpected MPFB surface')
    return (rows, np.searchsorted(rows, edges[use]), lengths[use],
            np.searchsorted(rows, faces[touch]), areas[touch])


def compare(before, after, prepared):
    _, edges, lengths, faces, areas = prepared

    def measure(x):
        r = ratios(x, edges, lengths)
        a = doubled_areas(x, faces) * .5
        require(np.isfinite(a).all(), 'Nonfinite face area')
        bad = failed(r)
        low = (areas > 1e-12) & (a < .1 * areas)
        return bad, low, dict(minimum=float(r.min()), maximum=float(r.max()),
                              edges=int(bad.sum()), faces=int(low.sum()))

    e0, f0, old = measure(before)
    e1, f1, new = measure(after)
    return dict(before=old, after=new, new_edges=int((e1 & ~e0).sum()),
                new_faces=int((f1 & ~f0).sum())), e0, e1


def probes(times):
    keys = times.astype(float)
    grid = np.arange(round(keys[-1] * 384) + 1) / 384
    require(abs(grid[-1] - keys[-1]) < 1e-6, 'Unexpected duration')
    random = np.random.default_rng(1534).uniform(0., keys[-1], 65)
    return np.unique(np.r_[grid, keys, (keys[1:] + keys[:-1]) / 2, random])


def scan(clip, playback, expected, *, revised=None):
    g, b, times, values, active = expected
    prepared = incident(active)
    rows, edges, _, faces, _ = prepared
    targets = g['meshes'][0]['primitives'][0]['targets']
    field = np.array([accessor(g, b, t['POSITION'])[rows] for t in targets], float)
    clock = probes(times)
    union = np.zeros((2, len(edges)), bool)
    samples = []
    for start in range(0, len(clock), 32):
        t = clock[start:start+32]
        operators = operators_at(clip, playback.skin, t)
        original = transport(playback.skin, rows, operators)
        modified = original if revised is None else transport(revised, rows, operators)

        def posed(keys, factors, transform):
            center, linear = transform
            delta = np.einsum('ti,inj->tnj', interpolate(keys, factors, t), field[:factors.shape[1]])
            return center * .001 + np.einsum('tnij,tnj->tni', linear, delta)

        old = posed(playback.times, playback.values, original)
        new = posed(times, values, modified)
        for instant, x, y in zip(t, old, new, strict=True):
            r, a, b1 = compare(x, y, prepared)
            union[0] |= a
            union[1] |= b1
            samples.append(dict(time_s=float(instant), **r))
    summary = {}
    for side, spans in zip(('before', 'after'), union, strict=True):
        rows_at_time = [s[side] for s in samples]
        summary[side] = dict(failed_samples=sum(r['edges'] + r['faces'] > 0 for r in rows_at_time),
                             distinct_edges=int(spans.sum()), minimum=min(r['minimum'] for r in rows_at_time),
                             maximum=max(r['maximum'] for r in rows_at_time))
    summary.update(new_edge_events=sum(s['new_edges'] for s in samples),
                   new_face_events=sum(s['new_faces'] for s in samples),
                   introduced_edges=rows[edges[union[1] & ~union[0]]].tolist())
    return dict(edges=len(edges), faces=len(faces), count=len(samples), summary=summary, samples=samples)


def audit(run, key, study, parent, elbow, field):
    require(key in PARENTS, 'Unknown flank study')
    folder = directory(run) / key
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh audit directory')
    original = directory(study) / key
    clip, playback, expected = replay(key, parent, elbow, field)
    model = original / 'diagnostic.glb'
    verify(load(model), clip, playback, expected)
    receipt = study_record(key, sha(model), playback, expected)
    require((original / 'study.json').read_bytes() == encoded(receipt) + b'\n', 'Changed study receipt')
    report = scan(clip, playback, expected)
    folder.mkdir(parents=True)
    write(folder / 'audit.json', dict(schema='fms-flank-audit/1', study=receipt, **report, **UNAPPROVED))
    print(key, report['count'], report['summary'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('key', choices=PARENTS)
    for name in ('study', 'parent', 'elbow', 'field'):
        parser.add_argument('--' + name, required=True)
    audit(**vars(parser.parse_args()))
    raise SystemExit(2)
