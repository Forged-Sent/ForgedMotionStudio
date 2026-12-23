"""Build and replay private, blocked lower-body studies on pinned motion controls.

The original study stress tests a static ankle exchange. With --ankle the
same controls keep their skin weights and test a synthetic rotation fit.
With --knee a second bind-only fit replaces the old single knee mode.
Neither path extrapolates the exercise-fitted flank, knee or hip fields.
No exercise builder, sealed archive or consumer reads these files.
"""

import argparse
from hashlib import sha256

import numpy as np

import motion_clip_ankle as ankle_field
import motion_clip_knee as knee_field
from hand_capabilities_validate import Clip, body, preservation, sha
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load, save
from motion_clip_corrective import operators_at, region
from motion_clip_driver import interpolate, rebake
from motion_clip_flank import NAMES as FLANK_NAMES
from motion_clip_flank_review import (FIELD_SHA, FIT_SHA, INTERVALS, PARENTS, UNAPPROVED, calibration,
                                      checked_parent, control, refine, targets as flank_targets)
from motion_clip_geometry import patches
from motion_clip_leg import MODES, NAMES, ankle_domain, coverage, drive, fit, patch
from motion_clip_shoulder import replace_skin
from motion_clip_strain import norm
from motion_clips import BASIC, directory, encoded, write
from squat_portable import fields, json_record, require


PINS = dict(PARENTS, **{
    'takeoff-control': 'b8401018c418479767e1f77b41524a1b248273f06f2194d2afc1c27889c1c265',
    'land-control': '7cf8c5590616c2c20b4963cb37db2a39ccd87027615bef8523da06e20c94a74d',
    'idle-control': '6a0404b31af6fe9bf22a661bfa5f1a88e122f1917cfc44f55ce7a9c582c700dd',
    'walk-control': '393ca7bf7a3d94e1d85854bed428593b603f9a0e8f2e259c0165d0ae0760a541',
})
LEG_SHA = '7d52d3d8f24bf0d14541a00057e177b2df31d949ab561141b197939a56a170d2'
TRAINING = {k: PARENTS[k] for k in INTERVALS}


def calibrate_joint(run, joint):
    module = {'ankle': ankle_field, 'knee': knee_field}[joint]
    folder = directory(run)
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh joint fit directory')
    record = module.fit()
    require(sha256(encoded(record) + b'\n').hexdigest() == module.FIT_SHA, 'Unregistered joint fit')
    folder.mkdir(parents=True)
    write(folder / (joint + '-fit.json'), record)
    print(joint, 'fit', module.FIT_SHA, flush=True)


def calibrate_ankle(run):
    calibrate_joint(run, 'ankle')


def calibrate(run, jump, push, elbow):
    folder = directory(run)
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh fit directory')
    skin, operators = calibration(jump, push, elbow)
    record = dict(schema='fms-leg-fit/1', calibration=TRAINING, intervals=INTERVALS,
                  flank_sha256=FIT_SHA, **fit(skin, operators), **UNAPPROVED)
    require(sha256(encoded(record) + b'\n').hexdigest() == LEG_SHA, 'Unregistered lower-body fit')
    folder.mkdir(parents=True)
    write(folder / 'leg-fit.json', record)
    print('Leg fit', sha(folder / 'leg-fit.json'), flush=True)


def read_fit(path, pin):
    with path.open('rb') as stream:
        data = stream.read(4 * 1024 * 1024)
        require(not stream.read(1) and sha256(data).hexdigest() == pin, 'Changed study fit')
    return json_record(data)


def ankle_skin(skin, record):
    prepared, _, _ = ankle_domain(skin)
    rows = prepared[0][prepared[1]]
    weld, _ = region(skin)
    attrs = skin['attributes']
    weights = attrs['WEIGHTS_0'].copy()
    require(np.array_equal(rows, record['rows']) and np.array_equal(weights[rows], record['original']),
            'Different ankle parent')
    new = np.asarray(record['weights'], dtype='<f4')
    require(new.shape == weights[rows].shape and np.isfinite(new).all() and (new >= 0).all()
            and np.array_equal(new > 0, weights[rows] > 0)
            and np.max(abs(new.sum(axis=1) - 1.)) <= 2e-7
            and np.max(abs(new - weights[rows])) <= .25, 'Invalid ankle exchange')
    weights[rows] = new
    revised = dict(skin, attributes=dict(attrs, WEIGHTS_0=weights[weld]))
    for policy in ('stance-flight', 'palm-toe-support'):
        prior = patches(skin, policy, False)
        current = patches(revised, policy, False)
        require(all(np.array_equal(ids, current[k]) for k, ids in prior.items()), 'Changed support patch')
    return revised


def leg_targets(skin, record):
    groups = [(part, side) for part in MODES for side in 'LR']
    for (part, side), data in zip(groups, record['fields'], strict=True):
        weld, active = patch(skin, part, side)
        rows = np.unique(weld[active])
        fields(data, part=part, side=side)
        require(np.array_equal(rows, data['rows']), 'Changed leg domain')
        count = len(MODES[part])
        arrays = {}
        for role, name in [('POSITION', 'offsets_m'), ('NORMAL', 'normals')]:
            v = np.array(data[name], dtype='<f4')
            require(v.shape == (len(rows), count, 3) and np.isfinite(v).all(), 'Invalid leg vectors')
            expanded = np.zeros((len(weld), count, 3), dtype='<f4')
            expanded[rows] = v
            arrays[role] = expanded[weld]
            require(not arrays[role][~active].any(), 'Outside leg field')
        for i in range(count):
            yield {role: a[:, i] for role, a in arrays.items()}


def packed_clock(original, refined):
    """Keep all parent knots. Avoid adding closely spaced scalar keys at 24 fps.

    Replace only crowded *new* subdivisions with a uniform grid inside
    their original interval. The continuous driver still needs a separate
    error check. Pre-existing close elbow knots are never discarded.
    """
    index = np.searchsorted(refined, original)
    require(len(original) >= 2 and (np.diff(original) > 0).all() and (np.diff(refined) > 0).all()
            and original[0] == refined[0] == 0 and original[-1] == refined[-1]
            and np.array_equal(refined[index], original), 'Missing parent knot')
    spacing = .0101 / 24.
    result = [original[:1]]
    for i, j in zip(index[:-1], index[1:], strict=True):
        part = refined[i:j+1]
        if j > i + 1 and np.min(np.diff(part)) < spacing:
            lo, hi = float(part[0]), float(part[-1])
            count = max(1, int((hi - lo) / spacing))
            part = np.linspace(lo, hi, count + 1, dtype='<f4')
        result.append(part[1:])
    return np.concatenate(result)


def extend_joint(clip, skin, module, record, times, weights, vectors):
    """Keep the other modes on their existing piecewise-linear curves."""
    additions = list(module.targets(skin, record))
    bounds = np.array([norm(v['POSITION'].astype(float)).max() for v in additions])

    def evaluate(clock):
        ops = operators_at(clip, skin, clock)
        return np.column_stack([module.drive(skin, ops, side) for side in 'LR'])

    refined, values = refine(times, evaluate, bounds)
    # Redistribution for scalar import can remove necessary subdivisions
    # around the onset of flexion. The new study keeps the actual driver
    # knots and independently measures losses in the stock importer.
    clock = refined
    if module is ankle_field:
        clock = packed_clock(times, refined)
        values = evaluate(clock.astype(float)).astype('<f4')
    prior = interpolate(times, weights, clock).astype('<f4')
    require(np.array_equal(prior[np.searchsorted(clock, times)], weights), 'Changed leg key')
    vectors.extend(additions)
    return clock, np.column_stack((prior, values)), len(refined)


def extend_ankles(clip, skin, ankle, times, weights, vectors):
    return extend_joint(clip, skin, ankle_field, ankle, times, weights, vectors)


def build(key, clip, playback, operators, flank, leg, ankle=None, knee=None):
    require(knee is None or ankle is not None, 'Knee study requires directional ankle parent')
    skin = playback.skin
    revised = ankle_skin(skin, leg['ankle']) if ankle is None else skin
    changed = (skin['attributes']['WEIGHTS_0'] != revised['attributes']['WEIGHTS_0']).any(1)
    grid = np.linspace(0., clip.duration, round(clip.duration * 384) + 1)
    probes = np.unique(np.r_[grid, playback.times])
    observed = operators_at(clip, skin, probes)
    reach = coverage(skin, operators, observed)
    enabled = {k: v['covered'] for k, v in reach.items()}
    vectors = [*flank_targets(skin, flank), *leg_targets(skin, leg)]
    bounds = np.array([norm(v['POSITION'].astype(float)).max() for v in vectors])

    def evaluate(times):
        return drive(skin, operators_at(clip, skin, times), enabled)

    refined, _ = refine(playback.times, evaluate, bounds)
    times = packed_clock(playback.times, refined)
    weights = evaluate(times.astype(float)).astype('<f4')
    modes = FLANK_NAMES + NAMES
    if ankle is not None:
        prior_count = len(times)
        times, weights, ankle_count = extend_ankles(clip, skin, ankle, times, weights, vectors)
        modes += ankle_field.NAMES
    if knee is not None:
        # Preserve the entire previous clock, including knots added for the old
        # knee field. Do not stack two corrections on the same crease.
        ankle_keys = len(times)
        for side in 'LR':
            weights[:, modes.index('KneeBend' + side)] = 0.
        times, weights, knee_count = extend_joint(clip, skin, knee_field, knee, times, weights, vectors)
        modes += knee_field.NAMES
    elbow = interpolate(playback.times, playback.values, times).astype('<f4')
    require(np.array_equal(elbow[np.searchsorted(times, playback.times)], playback.values)
            and (weights >= 0).all() and (weights <= 1).all(), 'Changed elbow or invalid leg driver')
    # Store only modes used by the action. The remaining ones are exactly zero.
    used = np.flatnonzero(weights.any(axis=0))
    names = [modes[i] for i in used]
    values = np.column_stack((elbow, weights[:, used]))
    doc, binary = rebake(clip, times, values, PINS[key])
    replace_skin(doc, binary, skin, revised)
    mesh, = doc['meshes']
    primitive, = mesh['primitives']
    affected = changed.copy()
    for i in used:
        vector = vectors[i]
        affected |= vector['POSITION'].any(axis=1)
        primitive['targets'].append({k: sparse(doc, binary, a) for k, a in vector.items()})
    playback.require_fixed(affected)
    mesh['weights'].extend([0.] * len(names))
    mesh['extras']['targetNames'].extend(names)
    doc['buffers'][0]['byteLength'] = len(binary)
    meta = doc['asset']['extras']['diagnostic']
    meta.update(leg_fit_sha256=LEG_SHA, flank_fit_sha256=FIT_SHA, held_out=key not in INTERVALS,
                ankle_extrapolation=not enabled['ankle'], contacts='unqualified', **UNAPPROVED)
    receipt = dict(schema='fms-leg-study/1', variation=key, parent_sha256=PINS[key], leg_fit_sha256=LEG_SHA,
                   flank_fit_sha256=FIT_SHA, held_out=key not in INTERVALS, coverage=reach,
                   coverage_samples=len(probes), ankle_extrapolation=not enabled['ankle'],
                   ankle_rows=int(changed.sum()), affected_rows=int(affected.sum()), targets=names,
                   original_keys=len(playback.times), refined_keys=len(refined), keys=len(times),
                   rig_joints=len(skin['joints']), contacts='unqualified', **UNAPPROVED)
    if ankle is not None:
        envelope = ankle_field.envelope(skin, observed)
        info = dict(ankle_fit_sha256=ankle_field.FIT_SHA, ankle_mode='directional',
                    outside_stress_box=any(row['outside'] for row in envelope.values()))
        meta.update(info)
        receipt.update(info, schema='fms-ankle-study/1', ankle_envelope=envelope,
                       leg_keys=prior_count, ankle_refined_keys=ankle_count)
    if knee is not None:
        envelope = knee_field.envelope(skin, observed)
        info = dict(knee_fit_sha256=knee_field.FIT_SHA, knee_mode='directional',
                    knee_extrapolation=not enabled['knee'],
                    outside_knee_stress_box=any(row['outside'] for row in envelope.values()))
        meta.update(info)
        receipt.update(info, schema='fms-knee-study/1', knee_envelope=envelope,
                       ankle_keys=ankle_keys, knee_refined_keys=knee_count)
    return (doc, binary, times, values, affected), receipt, revised


def replay(key, parent, jump, push, elbow, field, leg, ankle=None, knee=None):
    require(key in PINS, 'Unknown leg control')
    require(knee is None or ankle is not None, 'Knee study requires directional ankle parent')
    knee_fit = (read_fit(directory(knee) / 'knee-fit.json', knee_field.FIT_SHA)
                if knee is not None else None)
    directional = (read_fit(directory(ankle) / 'ankle-fit.json', ankle_field.FIT_SHA)
                   if ankle is not None else None)
    flank = read_fit(directory(field) / 'flank-fit.json', FIT_SHA)
    record = read_fit(directory(leg) / 'leg-fit.json', LEG_SHA)
    fields(flank, schema='fms-flank-fit/1', field_sha256=FIELD_SHA, **UNAPPROVED)
    fields(record, schema='fms-leg-fit/1', calibration=TRAINING, intervals=INTERVALS,
           flank_sha256=FIT_SHA, **UNAPPROVED)
    _, operators = calibration(jump, push, elbow)
    clip, playback = (control(parent, key, elbow) if key in PARENTS else
                      checked_parent(parent, key, elbow, PINS[key], BASIC))
    expected, receipt, revised = build(key, clip, playback, operators, flank, record, directional, knee_fit)
    return clip, playback, expected, receipt, revised


def verify(path, clip, expected, revised):
    doc, binary, times, values, _ = expected
    g, b = load(path)
    require(g == doc and b == binary and Clip(g, b).tracks == clip.tracks, 'Changed leg derivative')
    preservation(body(g, b), revised)
    s = g['animations'][0]['samplers'][-1]
    require(np.array_equal(accessor(g, b, s['input'])[:, 0], times) and
            np.array_equal(accessor(g, b, s['output'])[:, 0], values.ravel()), 'Changed leg clock')


def run(action, run, key, study=None, **options):
    require(key in PINS and ((action == 'export' and study is None) or (action == 'audit' and study)),
            'Expected fresh export or isolated audit')
    folder = directory(run) / key
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh study directory')
    clip, playback, expected, receipt, revised = replay(key, **options)
    source = directory(study) / key if study else folder
    path = source / 'diagnostic.glb'
    if not study:
        folder.mkdir(parents=True)
        save(path, *expected[:2])
    verify(path, clip, expected, revised)
    receipt.update(glb_sha256=sha(path))
    if not study:
        write(folder / 'study.json', receipt)
        print(key, receipt, flush=True)
        return
    require((source / 'study.json').read_bytes() == encoded(receipt) + b'\n', 'Changed leg study receipt')
    from motion_clip_flank_audit import scan
    report = scan(clip, playback, expected, revised=revised)
    folder.mkdir(parents=True)
    schema = receipt['schema'].replace('-study/', '-audit/')
    write(folder / 'audit.json', dict(schema=schema, study=receipt, **report, **UNAPPROVED))
    print(key, report['count'], report['summary'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('calibrate-ankle').add_argument('run')
    sub.add_parser('calibrate-knee').add_argument('run')
    for action in ('calibrate', 'export', 'audit'):
        command = sub.add_parser(action)
        command.add_argument('run')
        for option in ('jump', 'push', 'elbow'):
            command.add_argument('--' + option, required=True)
        if action != 'calibrate':
            command.add_argument('key', choices=PINS)
            command.add_argument('--ankle', help='Use the pinned directional fit with original ankle weights')
            command.add_argument('--knee', help='Replace the knee field on a directional ankle study')
            for option in ('parent', 'field', 'leg'):
                command.add_argument('--' + option, required=True)
        if action == 'audit':
            command.add_argument('--study', required=True)
    args = vars(parser.parse_args())
    if args['action'] in ('calibrate-ankle', 'calibrate-knee'):
        calibrate_joint(args['run'], args['action'].split('-')[1])
    elif args['action'] == 'calibrate':
        args.pop('action')
        calibrate(**args)
    else:
        run(**args)
    raise SystemExit(2)
