"""Compose a denser web field with disjoint finger support on the same pose track."""

import argparse
from itertools import product
import json

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_fold_study import apply_weights, inputs, load_basis, output, web_setup
from athlete_fold_validate import LIMIT_M, THRESHOLDS, Measurement, empty_metrics, same_skeletal_tracks
from athlete_hand_surface import crossings
from athlete_little_fold import setup
from hand_capabilities_validate import preservation
from hand_fold_basis import MAX_PROJECTION_M, append_correctives, fit_field, write_basis
from hand_lab_validate import LabClip
from hand_oriented_skin import OrientedPatch
from hand_skin_basis import json_file, with_weights
from heatsy_gltf import save


SCHEMA = 'fms-athlete-composed-fold/1'
GRID = ((0., 8., 10., 12., 13., 14., 15., 16., 17., 18., 19.), (0., 1.5, 3., 4.5, 6., 7.5, 9.))


def disjoint_finger_weights(skin, support, prior):
    """Reuse prior blends on own-digit rows beyond the complete incident web."""
    fields = skin['attributes']
    weights, joints = fields['WEIGHTS_0'], fields['JOINTS_0']
    tri = support.tri
    web = np.logical_or.reduce([rim.regions['thumb_web'] for rim in support.sides.values()])
    protected = np.zeros(len(weights), dtype=bool)
    protected[tri[web[tri].any(axis=1)].ravel()] = True
    use = np.zeros_like(protected)
    for side, rim in support.sides.items():
        slots = np.array([name.startswith(('finger2-', 'finger3-', 'finger4-', 'finger5-'))
                          and name.endswith('.'+side) for name in skin['names']])
        mass = np.sum(weights*slots[joints], axis=1)
        eligible = (mass > .999) & rim.blend & ~protected
        use |= support.whole_welds(eligible)[support.weld]
    result = weights.copy()
    result[use] = prior[use]
    changed = np.any(result != weights, axis=1)
    if (not changed.any() or not np.array_equal(result > 0., weights > 0.) or np.any(changed & protected)
            or np.max(np.abs(result.sum(axis=1) - 1.)) > 2e-7):
        raise ValueError('The digit blend changes a protected web or influence slot')
    return result, changed


def shared():
    clip, skin, support, specs, _ = web_setup()
    _, prior, _, _, refs = setup()
    refs.append(fingerprint(ROOT/'studio/athlete_fold_composite.py'))
    dense = {name: (axes[:2], allow, shading) for name, (axes, allow, shading) in specs.items()}
    return clip, skin, support, dense, prior, refs


def build(run, web_run):
    out = output(run)
    out.mkdir(exist_ok=False)
    clip, skin, support, dense, prior, refs = shared()
    grid = np.asarray(list(product(*GRID)))
    fields = {}
    for name, (axes, allow, shading) in dense.items():
        plan = OrientedPatch(support, allow, edge_floor=.55, area_floor=.16)
        arrays, measures = fit_field(clip, skin, support, plan, axes, grid, shading)
        fields[name] = (axes, grid, arrays, measures)
        print(name, measures, flush=True)
    write_basis(out/'basis', clip, skin, fields, refs)
    basis = load_basis(out, clip, skin, dense, refs)
    source = output(web_run)/'build.json'
    original = json.loads(source.read_bytes())['cases']['asynchronous']
    for ref in original.values():
        verify_file(ref, ROOT)
    supported = LabClip(ROOT/original['supported']['path'])
    pose = json.loads((ROOT/original['poses']['path']).read_bytes())
    document, binary = append_correctives(supported, basis, pose['keys_s'])
    weights, changed = disjoint_finger_weights(skin, support, prior.weights)
    path = out/'asynchronous-corrected.glb'
    save(path, *apply_weights(document, binary, with_weights(skin, weights)))
    json_file(out/'build.json', dict(schema=SCHEMA, sources=refs, parent=fingerprint(source),
              basis=[fingerprint(out/'basis'/name) for name in ('fold.json','fold.npz')],
              cases={'asynchronous': {**original, 'corrected': fingerprint(path)}},
              previous_corrected=original['corrected'], digit_blend_rows=int(changed.sum()),
              appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED', public_ready=False))
    return out


def verify(run):
    out = output(run)
    record = fingerprint(out/'build.json')
    build = json.loads((out/'build.json').read_bytes())
    clip, skin, support, dense, prior, refs = shared()
    if (build['schema'] != SCHEMA or build['sources'] != refs or set(build['cases']) != {'asynchronous'}
            or build['basis'] != [fingerprint(out/'basis'/name) for name in ('fold.json', 'fold.npz')]):
        raise ValueError('Changed composition inputs')
    load_basis(out, clip, skin, dense, refs)
    case = build['cases']['asynchronous']
    for ref in [record, build['parent'], build['previous_corrected'], *case.values(), *refs]:
        verify_file(ref, ROOT)
    before, after = (LabClip(ROOT/case[label]['path']) for label in ('supported', 'corrected'))
    if (not after.b.startswith(before.b) or not same_skeletal_tracks(before.clip.tracks, after.clip.tracks)
            or any(before.g.get(key) != after.g.get(key) for key in ('nodes','skins','materials','images','scenes'))):
        raise ValueError('Composition changed the inherited skeleton or mesh bind')
    preservation({**after.data,'attributes':{**after.data['attributes'],
                 'WEIGHTS_0': before.data['attributes']['WEIGHTS_0']}}, before.data)
    weights, changed = disjoint_finger_weights(skin, support, prior.weights)
    if (not np.array_equal(after.data['attributes']['WEIGHTS_0'], weights)
            or not np.array_equal(before.data['attributes']['WEIGHTS_0'], skin['attributes']['WEIGHTS_0'])
            or build['digit_blend_rows'] != int(changed.sum())):
        raise ValueError('Composition has unrelated weight changes')
    movable = np.logical_or.reduce([row[1] for row in dense.values()])
    morph = np.logical_or.reduce([np.any(target != 0.,axis=1) for target in after.targets])
    if np.any(morph & (~movable | changed)):
        raise ValueError('The local corrective and digit blends are not disjoint')
    tri = support.tri
    incident = np.zeros(len(changed), bool)
    incident[tri[(changed | morph)[tri].any(axis=1)].ravel()] = True
    masks = {'incident': incident}
    patches = []
    pinned = []
    for side, rim in support.sides.items():
        masks.update({f'{side}.wrist': rim.regions['wrist_boundary'], f'{side}.web': rim.regions['thumb_web'],
                      f'{side}.hand': rim.surface})
        patches.append(np.flatnonzero(rim.surface[tri].any(axis=1)))
        pinned.extend(np.r_[rim.palm, rim.distal])
    plan = {key: Measurement(support, mask) for key, mask in masks.items()}
    metrics = {key: empty_metrics() for key in masks}
    keys = after.times
    schedule = json.loads((ROOT/case['poses']['path']).read_bytes())['keys_s']
    if not np.array_equal(keys, schedule):
        raise ValueError('Composition changed the stress pose times')
    times = np.sort(np.r_[keys,(keys[:-1]+keys[1:])/2.])
    hits = []
    outside = pads = seam = max_morph = 0.
    first = after.posed(0.)
    for i, t in enumerate(times):
        current, previous = after.posed(t), before.posed(t)
        for key, measure in plan.items():
            measure.sample(current, t, metrics[key])
        found = crossings(current, tri, support.weld, patches)
        if found['proper'] or found['margin']:
            hits.append(dict(seconds=float(t), **found))
        delta = current - previous
        distance = np.linalg.norm(delta,axis=1)
        outside = max(outside, float(distance[~(movable | changed)].max()))
        pads = max(pads, float(distance[pinned].max()))
        seam = max(seam, float(np.linalg.norm(delta - delta[support.first][support.weld],axis=1).max()))
        max_morph = max(max_morph, float(distance[movable].max()))
        if i % 60 == 0:
            print('Decoded composed pose', i, 'of', len(times), flush=True)
    loop = float(np.linalg.norm(current - first,axis=1).max())
    passed = (not any(row['failed_samples'] for row in metrics.values()) and not hits
              and max(outside, pads, seam, loop) < LIMIT_M and max_morph <= MAX_PROJECTION_M)
    for ref in [record, *case.values(), *refs]:
        verify_file(ref, ROOT)
    json_file(out/'geometry.json', dict(schema=SCHEMA, build=record, model=case['corrected'], samples=len(times),
              deformation=metrics, collisions=hits, outside_m=outside, palm_and_pads_m=pads, added_seam_m=seam,
              maximum_morph_m=max_morph, loop_m=loop, thresholds=THRESHOLDS, status='PASS' if passed else 'BLOCKED',
              scope='Decoded regression keys and midpoints with hand-incident proper crossings against the complete skin.',
              appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED', public_ready=False))
    return 0 if passed else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--web-run', default='wrist-fold-cycle008-web')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        raise SystemExit(verify(args.run))
    print(build(args.run, args.web_run))
