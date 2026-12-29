"""Build independent, non-releasable flank studies from authenticated MPFB parents.

The original diagnostic reader still requires exactly its four elbow targets.
These derivatives use a separate exact replay and never enter an exercise ZIP.
"""

import argparse
from hashlib import sha256

import numpy as np

from hand_capabilities_validate import Clip, body, preservation, sha
from hand_reusable import smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import accessor, load, save
from motion_clip_corrective import operators_at
from motion_clip_crease import unit
from motion_clip_driver import interpolate, rebake
from motion_clip_elbow import CORRECTIVE_SHA, checked_elbow
from motion_clip_flank import NAMES, domain, drive, fit, patch, transport
from motion_clip_rig import ATHLETE_SHA, bind_body
from motion_clip_shapes import Playback
from motion_clip_strain import norm
from motion_clips import ADDON, BASIC, NOTICE_SHA, directory, encoded, open_pack, pinned, pinned_glb, write
from squat_portable import fields, json_record, require


PARENTS = {
    'jumping-jack': '6798b034713cdefaf830d4642f815d84c7e17c201910f8629606fbc279e09d9d',
    'push-up': '1c6b16d6420d9746299c2b84681786ed0a3cc6f42597207a126d728e282a9db1',
    'victory-control': '7038754efc0e453b18dbdacb4cb930a8d486472d67c252ed586f019204f527d8',
    'swim-control': 'c6070d7c9eb57c82ed9b8c3b53ac3f955498c594b1c444f1098caed082fcd70b',
}
INTERVALS = {'jumping-jack': 60, 'push-up': 16}
FIELD_SHA = '6be7f529904038a8e5e461b6dd3097746e5a7eba60266a4ae567e28cf256236c'
FIT_SHA = 'd1c89f51330a942fb0617f4d4c62ae5099436813d33a933aad9ae7fbc7e23bb2'
UNAPPROVED = dict(engineering='BLOCKED', movement_approved=False, public_ready=False,
                  eligible_for_assessment=False)


def control(run, key, elbow):
    """Reject stale or unregistered solves, sources, notices and fits before writing."""
    require(key in PARENTS, 'Unknown flank control')
    return checked_parent(run, key, elbow, PARENTS[key], BASIC if key == 'swim-control' else ADDON)


def checked_parent(run, key, elbow, digest, pack):
    """Verify a registered exercise or unqualified stress control and its original inputs."""
    folder = directory(run) / key
    g, b, _ = pinned_glb(folder / 'diagnostic.glb', digest)
    meta = g['asset']['extras']['diagnostic']
    open_pack(pack)
    fields(meta, variation=key, source_sha256=pack.sha256, movement_approved=False, public_ready=False)
    for name, field in [('motion.json', 'motion_sha256'), ('source.json', 'source_receipt_sha256')]:
        pinned(folder / name, meta[field])
    if key in INTERVALS:
        fields(meta, notice_sha256=NOTICE_SHA, generation_state='diagnostic')
        pinned(folder / 'retarget.json', meta['retarget_sha256'])
        pinned(folder / 'elbow-fit.json', CORRECTIVE_SHA)
    else:
        fields(meta, used_for_calibration=False, contacts='unqualified', generation_state='research-only',
               athlete_sha256=ATHLETE_SHA, elbow_fit_sha256=CORRECTIVE_SHA)
    record = checked_elbow(directory(elbow) / 'elbow-fit.json', corrective=True)
    clip, skin = Clip(g, b), body(g, b)
    bind = body(*bind_body())
    require(skin['joints'] == bind['joints'] and skin['names'] == bind['names']
            and np.array_equal(skin['tri'], bind['tri']) and np.array_equal(skin['ibm'], bind['ibm'])
            and np.array_equal(skin['attributes']['POSITION'], bind['attributes']['POSITION']),
            'Different MPFB parent')
    return clip, Playback(clip, skin, record)


def calibration(jump, push, elbow):
    blocks = []
    for key, run in zip(INTERVALS, (jump, push), strict=True):
        clip, playback = control(run, key, elbow)
        if blocks:
            preservation(playback.skin, skin)
        else:
            skin = playback.skin
        times = np.linspace(0., clip.duration, INTERVALS[key] + 1)
        blocks.append(operators_at(clip, skin, times))
    return skin, np.concatenate(blocks)


def normal_field(skin, side, operators, offsets):
    """Fit changes in posed area normals, pulled back through the local skin matrix.

    Adding a lift field directly to the *unposed* armpit can reverse its
    faces. Compute the normal changes where the modes actually act instead.
    """
    weights = drive(skin, operators, side)
    return posed_normals(skin, domain(skin, side), operators, weights, offsets)


def posed_normals(skin, prepared, operators, weights, offsets):
    """Pull back the posed change and project onto the same modes as position."""
    rows, free, _, faces, *_ = prepared
    center, linear = transport(skin, rows, operators)
    shift = (weights @ offsets).transpose(1, 0, 2)
    revised = center.copy()
    revised[:, free] += np.einsum('tnij,tnj->tni', linear[:, free], shift * 1000.)
    changes = []
    for before, after, transform in zip(center, revised, linear, strict=True):
        inverse = np.linalg.inv(transform[free])

        def pull_back(x):
            normals = smooth_normals(x, faces, np.arange(len(x)))[free]
            return unit(np.einsum('nij,nj->ni', inverse, normals))

        changes.append(pull_back(after) - pull_back(before))
    flat = np.reshape(changes, (len(weights), -1))
    result, _, rank, _ = np.linalg.lstsq(weights, flat, rcond=None)
    require(rank == weights.shape[1] and np.isfinite(result).all(), 'Invalid posed normals')
    return result.reshape(rank, -1, 3).transpose(1, 0, 2).astype('<f4')


def calibrate(run, jump, push, elbow):
    folder = directory(run)
    require(not folder.exists(), 'Expected fresh calibration run')
    skin, ops = calibration(jump, push, elbow)
    record = fit(skin, ops)
    require(sha256(encoded(record) + b'\n').hexdigest() == FIELD_SHA, 'Unregistered displacement field')
    for data in record:
        data['normals'] = normal_field(skin, data['side'], ops, np.array(data['offsets_m'])).tolist()
    result = dict(schema='fms-flank-fit/1', calibration={k: PARENTS[k] for k in INTERVALS},
                  intervals=INTERVALS, field_sha256=FIELD_SHA, fields=record, **UNAPPROVED)
    require(sha256(encoded(result) + b'\n').hexdigest() == FIT_SHA, 'Unregistered flank calibration')
    folder.mkdir(parents=True)
    path = folder / 'flank-fit.json'
    write(path, result)
    print('Flank fit', sha(path), flush=True)


def targets(skin, record):
    count = len(skin['attributes']['POSITION'])
    for side, data in zip('LR', record['fields'], strict=True):
        weld, active = patch(skin, side)
        rows = np.unique(weld[active])
        require(data['side'] == side and np.array_equal(rows, data['rows']), 'Different flank domain')
        values = {}
        for role, key in [('POSITION', 'offsets_m'), ('NORMAL', 'normals')]:
            array = np.array(data[key], dtype='<f4')
            require(array.shape == (len(rows), 3, 3) and np.isfinite(array).all(), 'Invalid flank field')
            expanded = np.zeros((count, 3, 3), dtype='<f4')
            expanded[rows] = array
            values[role] = expanded[weld]
            require(not values[role][~active].any(), 'Flank field outside patch')
        for k in range(3):
            yield {role: v[:, k] for role, v in values.items()}


def refine(times, evaluate, bounds):
    """Bisect only curved intervals of the pose function, preserving every original key."""
    clock = times.astype('<f4')
    require(len(clock) > 1 and clock[0] == 0 and (np.diff(clock) > 0).all(), 'Invalid shape clock')
    values = evaluate(clock.astype(float))
    left = np.arange(len(clock) - 1)
    for _ in range(12):
        lo, hi = clock[left].astype(float), clock[left + 1].astype(float)
        middle = ((lo + hi) * .5).astype('<f4')
        expected = evaluate(middle.astype(float))
        linear = interpolate(clock, values, middle)
        residual = abs(linear - expected) @ bounds
        require(np.isfinite(residual).all(), 'Nonfinite flank driver')
        split = residual > 2e-6
        if not split.any():
            return clock, values.astype('<f4')
        new = middle[split]
        order = np.argsort(np.r_[clock, new])
        clock = np.r_[clock, new][order]
        values = np.vstack((values, expected[split]))[order]
        require(len(clock) <= 32768 and (np.diff(clock) > 0).all(), 'Unrepresentable flank clock')
        index = np.searchsorted(clock, new)
        left = np.sort(np.r_[index - 1, index])
    raise ValueError('Flank driver subdivision unresolved')


def extend(clip, playback, key, record, pin):
    skin = playback.skin
    vectors = list(targets(skin, record))
    affected = np.logical_or.reduce([v['POSITION'].any(axis=1) for v in vectors])
    playback.require_fixed(affected)
    bounds = np.array([norm(v['POSITION'].astype(float)).max() for v in vectors])

    def evaluate(times):
        result = []
        for start in range(0, len(times), 256):
            ops = operators_at(clip, skin, times[start:start+256])
            result.append(np.column_stack([drive(skin, ops, side) for side in 'LR']))
        return np.vstack(result)

    times, weights = refine(playback.times, evaluate, bounds)
    elbow = interpolate(playback.times, playback.values, times).astype('<f4')
    require(np.array_equal(elbow[np.searchsorted(times, playback.times)], playback.values)
            and (weights >= 0).all() and (weights <= 1).all(), 'Changed elbow or invalid flank weights')
    values = np.column_stack((elbow, weights))
    doc, binary = rebake(clip, times, values, PARENTS[key])
    mesh, = doc['meshes']
    primitive, = mesh['primitives']
    for vector in vectors:
        primitive['targets'].append({name: sparse(doc, binary, array) for name, array in vector.items()})
    mesh['weights'].extend([0.] * len(NAMES))
    mesh['extras']['targetNames'].extend(NAMES)
    doc['buffers'][0]['byteLength'] = len(binary)
    meta = doc['asset']['extras']['diagnostic']
    meta.update(flank_fit_sha256=pin, held_out=key not in INTERVALS, **UNAPPROVED)
    return doc, binary, times, values, affected


def verify(model, parent, playback, expected):
    doc, binary, times, values, active = expected
    g, b = model
    require(g == doc and b == binary and Clip(g, b).tracks == parent.tracks, 'Changed flank derivative')
    preservation(body(g, b), playback.skin)
    sampler = g['animations'][0]['samplers'][-1]
    require(np.array_equal(accessor(g, b, sampler['input'])[:, 0], times) and
            np.array_equal(accessor(g, b, sampler['output'])[:, 0], values.ravel()),
            'Changed combined driver')
    targets_ = g['meshes'][0]['primitives'][0]['targets'][-len(NAMES):]
    for target in targets_:
        for index in target.values():
            data = accessor(g, b, index)
            require(not data[~active].any() and np.isfinite(data).all(), 'Changed sparse field')


def replay(key, parent, elbow, field):
    clip, playback = control(parent, key, elbow)
    path = directory(field) / 'flank-fit.json'
    with path.open('rb') as stream:
        raw = stream.read(4 * 1024 * 1024)
    pin = sha256(raw).hexdigest()
    require(pin == FIT_SHA, 'Unregistered flank fit')
    record = json_record(raw)
    fields(record, schema='fms-flank-fit/1', field_sha256=FIELD_SHA, **UNAPPROVED)
    return clip, playback, extend(clip, playback, key, record, pin)


def study_record(key, digest, playback, expected):
    _, _, times, values, active = expected
    return dict(schema='fms-flank-study/1', variation=key, held_out=key not in INTERVALS,
                parent_sha256=PARENTS[key], fit_sha256=FIT_SHA, glb_sha256=digest,
                targets=NAMES, original_keys=len(playback.times), keys=len(times),
                peak_weights=values[:, -len(NAMES):].max(axis=0).tolist(),
                affected_rows=int(active.sum()), rig_joints=len(playback.skin['joints']),
                **UNAPPROVED)


def export(run, key, parent, elbow, field):
    require(key in PARENTS, 'Unknown flank control')
    folder = directory(run) / key
    require(folder.resolve() == folder and not folder.exists(), 'Expected fresh study directory')
    clip, playback, expected = replay(key, parent, elbow, field)
    folder.mkdir(parents=True)
    output = folder / 'diagnostic.glb'
    save(output, *expected[:2])
    verify(load(output), clip, playback, expected)
    receipt = study_record(key, sha(output), playback, expected)
    write(folder / 'study.json', receipt)
    print(key, receipt, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    train = sub.add_parser('calibrate')
    train.add_argument('run')
    train.add_argument('--jump', required=True)
    train.add_argument('--push', required=True)
    apply = sub.add_parser('export')
    apply.add_argument('run')
    apply.add_argument('key', choices=PARENTS)
    apply.add_argument('--parent', required=True)
    apply.add_argument('--field', required=True)
    for command in (train, apply):
        command.add_argument('--elbow', required=True)
    args = vars(parser.parse_args())
    action = args.pop('action')
    (calibrate if action == 'calibrate' else export)(**args)
    raise SystemExit(2)
