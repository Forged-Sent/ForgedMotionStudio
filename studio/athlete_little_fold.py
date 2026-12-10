"""Layer a frozen oriented PIP corrective onto the retained MPFB hand basis."""

import argparse
from itertools import product
import json

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_fold_study import inputs, load_basis, output, pinned
from athlete_fold_validate import THRESHOLDS, measure_cases, same_skeletal_tracks
from athlete_hand_surface import PARENT, eased, hand_time, pose
from hand_capabilities_validate import Clip, body, preservation
from hand_fold_basis import append_correctives, fit_field, write_basis
from hand_lab_validate import LabClip
from hand_oriented_skin import OrientedPatch
from hand_skin_basis import FrozenHandBasis, json_file, with_weights
from hand_skin_compact import replace_targets
from hand_skin_export import pose_clip
from heatsy_gltf import load, save


SCHEMA = 'fms-little-finger-fold-study/1'
ARCHIVE = PARENT.parent.parent/'wrist-skin-cycle003-clear'
PRIOR_PINS = {
    'basis/basis.json': 'aab0f091cbf8488bd8c370067fb7919e361bd780e99cddad479b4b118731d333',
    'basis/basis.npz': '054b6494631bb644a32a75f12d9b8f8bd5277f7391a1246536bc4560ce8d8ef2',
}
POSE_REPORT_SHA = '6abf16f1ad45050a2c7a4216623b004ab381fbf125fcc6660f8f599e8f76ed74'
STATIC = ('isolated-little', 'coupled-little')
GRID = ((0., 8., 16., 24.), (0., 8., 16., 20., 22.5, 24., 26.), (0., 7.5, 15.))


def setup():
    base, _ = inputs()
    refs = base + [pinned(ARCHIVE/path, expected) for path, expected in PRIOR_PINS.items()]
    refs.extend(fingerprint(ROOT/'studio'/name) for name in ('athlete_little_fold.py', 'athlete_fold_validate.py',
                'hand_skin_export.py', 'hand_skin_compact.py'))
    clip = Clip(*load(PARENT))
    original = body(clip.gltf, clip.blob)
    prior = FrozenHandBasis(ARCHIVE/'basis', clip, original)
    support = prior.support
    skin = with_weights(original, prior.weights)
    fields = {}
    for side, rim in support.sides.items():
        axes = rim.axes[14:17]
        mcp, pip, dip = (rim.mass[:, rim.joint_slots[original['names'].index(joint)]] for joint, _ in axes)
        movable = rim.projection & (mcp > .03) & (pip > .03) & ((mcp + pip + dip) > .999)
        movable[rim.palm] = False
        movable &= support.whole_welds(movable)[support.weld]
        fields[f'{side}-little-pip'] = (axes, movable, rim.surface)
    return clip, prior, skin, fields, refs


def fit(run):
    clip, prior, skin, fields, refs = setup()
    out = output(run)
    out.mkdir(exist_ok=False)
    rest = skin['attributes']['POSITION'].astype(float)
    grid = np.asarray(list(product(*GRID)))
    results = {}
    for name, (axes, movable, shade) in fields.items():
        side = name[0]
        group, = [row for row in prior.groups[side] if row.columns == [14, 15, 16] and not row.coupled]

        def prior_positions(q):
            query = np.r_[np.zeros(14), q][None]
            weights = group.evaluate(query)[0]
            result = rest.copy()
            result[group.indices] += np.einsum('k,kvd->vd', weights, group.position)
            return result

        patch = OrientedPatch(prior.support, movable, edge_floor=.55, area_floor=.16)
        arrays, measures = fit_field(clip, skin, prior.support, patch, axes, grid, shade, prior_positions=prior_positions)
        results[name] = (axes, grid, arrays, measures)
        print(name, measures, flush=True)
    for ref in refs:
        verify_file(ref, ROOT)
    write_basis(out/'basis', clip, skin, results, refs)
    return out


def held_out(times):
    """Wrist roll and ring motion vary independently of high off-grid PIP bend."""
    patterns = {
        'L': [pose(), pose(wrist_flexion=6.2, wrist_deviation=-4.4, little_mcp=10.1, little_pip=20.8, little_dip=8.1),
              pose(wrist_flexion=-7.6, wrist_deviation=5.1, ring_mcp=7.8, ring_pip=13.9,
                   little_mcp=8.2, little_pip=24.8, little_dip=9.3),
              pose(wrist_flexion=-9.8, little_mcp=7.2, little_pip=22.1, little_dip=4.6), pose()],
        'R': [pose(), pose(wrist_flexion=5.6, wrist_deviation=-3.3, ring_pip=8.4,
                         little_mcp=7.9, little_pip=23.2, little_dip=6.3),
              pose(wrist_flexion=-12.9, wrist_deviation=8.7, ring_mcp=11.3, ring_pip=17.1, ring_dip=4.3,
                   little_mcp=16.7, little_pip=25.4, little_dip=11.8),
              pose(wrist_flexion=9.3, wrist_deviation=-5.2, ring_pip=11.2,
                   little_mcp=12.9, little_pip=21.7, little_dip=5.1), pose()],
    }
    return {side: eased(hand_time(times), knots, np.array(patterns[side])) for side, knots in (
        ('L', [0., .83, 1.84, 2.89, 4.]), ('R', [0., 1.14, 2.22, 3.13, 4.]))}


def export(run):
    clip, prior, skin, fields, refs = setup()
    out = output(run)
    if (out/'build.json').exists():
        raise FileExistsError('Keep the previous little-finger study')
    basis = load_basis(out, clip, skin, fields, refs)
    archive = ARCHIVE/'rejected-poses'
    archived_ref = pinned(archive/'report.json', POSE_REPORT_SHA)
    previous = json.loads((archive/'report.json').read_bytes())['cases']
    cases = {}
    for name in STATIC:
        source = {key: pinned(archive/f'{name}-{file}.glb', previous[name]['glbs'][f'{name}-{file}.glb'])
                  for key, file in (('control', 'control'), ('supported', 'corrected'))}
        cases[name] = dict(**source, samples_s=[0.])
    times = np.linspace(0., clip.duration, 121, dtype='<f4')
    poses = held_out(times)
    motion = out/'held-out-poses.json'
    json_file(motion, dict(keys_s=times.tolist(), angles_deg={side: q.tolist() for side, q in poses.items()}))
    skeletal, paired = pose_clip(clip, prior, poses, times)
    path_control, path_supported = (out/f'held-out-{name}.glb' for name in ('control', 'supported'))
    save(path_control, *skeletal)
    save(path_supported, *replace_targets(skeletal, paired))
    cases['held-out'] = dict(control=fingerprint(path_control), supported=fingerprint(path_supported),
                            samples_s=np.sort(np.r_[times,(times[:-1]+times[1:])/2.]).tolist())
    for name, case in cases.items():
        before = LabClip(ROOT/case['supported']['path'])
        path = out/f'{name}-corrected.glb'
        save(path, *append_correctives(before, basis, before.times))
        case['corrected'] = fingerprint(path)
    json_file(out/'build.json', dict(schema=SCHEMA, sources=refs, archived=archived_ref, poses=fingerprint(motion),
              basis=[fingerprint(out/'basis'/name) for name in ('fold.json','fold.npz')], cases=cases,
              appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED', public_ready=False))
    return out


def isolated(control, supported, corrected, weights, allowed):
    preserve = lambda model: {**model.data, 'attributes': {**model.data['attributes'],
                'WEIGHTS_0': control.data['attributes']['WEIGHTS_0']}}
    for model in (supported, corrected):
        preservation(preserve(model), control.data)
        if not np.array_equal(model.data['attributes']['WEIGHTS_0'], weights):
            raise ValueError('Incompatible original frozen skin weights')
    if not (same_skeletal_tracks(control.clip.tracks, supported.clip.tracks)
            and same_skeletal_tracks(supported.clip.tracks, corrected.clip.tracks)
            and corrected.b.startswith(supported.b) and np.array_equal(supported.times, corrected.times)):
        raise ValueError('Changed little-finger source bones or input track times')
    count = len(supported.targets)
    if (not count or len(corrected.targets) <= count or not np.array_equal(supported.values, corrected.values[:, :count])
            or any(not np.array_equal(a, b) for a, b in zip(supported.targets, corrected.targets[:count], strict=True))):
        raise ValueError('The appended fold altered an inherited hand target')
    moved = np.logical_or.reduce([np.any(target != 0., axis=1) for target in corrected.targets[count:]])
    if not moved.any() or np.any(moved & ~allowed):
        raise ValueError('Changed protected skin outside the little-finger PIP shell')
    return moved


def validate(run):
    out = output(run)
    record = fingerprint(out/'build.json')
    build = json.loads((out/'build.json').read_bytes())
    clip, prior, skin, specs, refs = setup()
    if (build['schema'] != SCHEMA or build['sources'] != refs or set(build['cases']) != {*STATIC, 'held-out'}
            or build['archived'] != pinned(ARCHIVE/'rejected-poses/report.json', POSE_REPORT_SHA)
            or build['basis'] != [fingerprint(out/'basis'/name) for name in ('fold.json', 'fold.npz')]):
        raise ValueError('Changed little-finger fold study evidence')
    load_basis(out, clip, skin, specs, refs)
    allowed = np.logical_or.reduce([move for _, move, _ in specs.values()])
    support = prior.support
    locked = np.unique(np.concatenate([np.r_[rim.distal, rim.palm] for rim in support.sides.values()]))
    names = ('control', 'supported', 'corrected')
    report = {}
    for name, row in build['cases'].items():
        for label in names:
            verify_file(row[label], ROOT)
        models = {label: LabClip(ROOT/row[label]['path']) for label in names}
        moved = isolated(*(models[label] for label in names), skin['attributes']['WEIGHTS_0'], allowed)
        times = np.sort(np.r_[models['supported'].times, (models['supported'].times[1:]+models['supported'].times[:-1])/2.])
        if name in STATIC:
            times = np.array([0.])
        if not np.array_equal(times, row['samples_s']):
            raise ValueError('Changed sampled pose times')
        result = measure_cases(models, times, support, allowed, locked, moved)
        report[name] = dict(models={label: row[label] for label in names}, **result)
        print(name, result['status'], result['checks'], result['measurements'], flush=True)
    for ref in [record, build['poses'], *refs]:
        verify_file(ref, ROOT)
    status = 'PASS' if all(row['status'] == 'PASS' for row in report.values()) else 'PARTIAL'
    json_file(out/'geometry.json', dict(schema='fms-little-finger-fold-geometry/1', status=status, build=record,
              cases=report, thresholds=THRESHOLDS, appearance='PENDING', movement='PENDING', equipment='NOT VERIFIED',
              scope='Two archived poses at their named time and every end, key and midpoint of the new unloaded loop.',
              public_ready=False))
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('fit', 'export', 'validate'))
    parser.add_argument('run')
    args = parser.parse_args()
    if args.command == 'validate':
        raise SystemExit(0 if validate(args.run) == 'PASS' else 2)
    print((fit if args.command == 'fit' else export)(args.run))
