"""Check the elbow bake against the pose function, separately from consumer parity.

Rebake only the LINEAR morph sampler where opposing modes cross. Preserve
every old sample, all targets, the TRS clock and all source and rig bytes.
This independent diagnostic cannot be substituted for a sealed batch.
"""

import argparse
from copy import deepcopy
from hashlib import sha256

import numpy as np

from carry_geometry import expected_pose
from hand_capabilities_validate import Clip, body, posed_vertices, preservation, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_lab_export import add
from heatsy_gltf import accessor, load, save
from motion_clip_corrective import drive, operators_at
from motion_clip_elbow import CORRECTIVE_SHA, checked_elbow, elbow_digest
from motion_clip_shapes import Playback
from motion_clip_strain import norm
from motion_clips import FPS, directory, pinned_glb, write
from squat_portable import require


def switches(times, values):
    """Subdivide a sign-changing hinge interval once for both arms."""
    require(values.shape == (len(times), 4) and np.isfinite(values).all() and
            (np.diff(times) > 0).all() and (values >= 0).all() and (values <= 1).all() and
            not (values[:, ::2] * values[:, 1::2]).any(), 'Unexpected signed driver')
    signed = values[:, ::2] - values[:, 1::2]
    return np.flatnonzero((signed[:-1] * signed[1:] < 0).any(axis=1))


def refine(clip, playback):
    old, values = playback.times, playback.values
    intervals = switches(old, values)
    if not len(intervals):
        return old, values, intervals
    # Sixteen subintervals match the existing slip clock for a bake interval.
    mid = np.concatenate([np.linspace(float(old[i]), float(old[i+1]), 17)[1:-1] for i in intervals])
    times = np.sort(np.r_[old, mid.astype('<f4')])
    require((np.diff(times) > 0).all(), 'Unrepresentable sub-key')
    weights = drive(playback.skin, operators_at(clip, playback.skin, times.astype(float))).astype('<f4')
    require(np.array_equal(weights[np.searchsorted(times, old)], values), 'Changed original weight key')
    return times, weights, intervals


def rebake(clip, times, values, parent):
    doc, blob = deepcopy(clip.gltf), clip.blob
    animation, = doc['animations']
    channel, = [c for c in animation['channels'] if c['target']['path'] == 'weights']
    sampler = animation['samplers'][channel['sampler']]
    # The old weight vector must be the only owner of the trailing accessor.
    index = sampler['output']
    view = doc['accessors'][index]['bufferView']
    tail = doc['bufferViews'][view]
    require(index == len(doc['accessors']) - 1 and view == len(doc['bufferViews']) - 1 and
            tail['byteOffset'] + tail['byteLength'] == len(blob) and
            sum(s['output'] == index for s in animation['samplers']) == 1, 'Unexpected driver payload')
    doc['accessors'].pop()
    doc['bufferViews'].pop()
    binary = bytearray(blob[:tail['byteOffset']])
    sampler.update(input=add(doc, binary, times, 'SCALAR'), output=add(doc, binary, values.ravel(), 'SCALAR'))
    doc['buffers'][0]['byteLength'] = len(binary)
    meta = doc['asset']['extras']['diagnostic']
    meta.update(parent_sha256=parent, refined_driver_sha256=sha256(values.tobytes()).hexdigest(),
                generation_state='research-only', engineering='BLOCKED', public_ready=False, movement_approved=False)
    if 'retarget_sha256' in meta:
        meta['parent_retarget_sha256'] = meta.pop('retarget_sha256')
    if 'corrective' in meta:
        meta['parent_corrective'] = meta.pop('corrective')
    return doc, binary


def interpolate(times, values, clock):
    return np.column_stack([np.interp(clock, times, v) for v in values.T])


def compare(clip, playback, clock, curves):
    """Compare in metres after applying the full weighted skin operator."""
    active = np.flatnonzero(playback.active)
    skin = playback.skin
    attrs = skin['attributes']
    joints = attrs['JOINTS_0'][active]
    weights = attrs['WEIGHTS_0'][active].astype(float)
    errors = {key: dict(peak_m=-1., above_10um=0) for key in curves}
    for start in range(0, len(clock), 32):
        t = clock[start:start+32]
        operators = operators_at(clip, skin, t)
        expected = drive(skin, operators)
        linear = sum(operators[:, j, :3, :3] * w[None, :, None, None] for j, w in zip(joints.T, weights.T))
        for label, curve in curves.items():
            error = interpolate(*curve, t) - expected
            delta = np.einsum('ti,inj->tnj', error, playback.delta)
            distances = norm(np.einsum('tnij,tnj->tni', linear, delta))
            require(np.isfinite(distances).all(), 'Invalid skinned residual')
            row = errors[label]
            row['above_10um'] += int((distances.max(axis=1) >= 1e-5).sum())
            i, j = np.unravel_index(distances.argmax(), distances.shape)
            if distances[i, j] > row['peak_m']:
                row.update(peak_m=float(distances[i, j]), vertex=int(active[j]), time_s=float(t[i]))
    return errors


def audit(run, review, key, expected, fit):
    require(key in ('jumping-jack', 'push-up', 'idle-control', 'sprint-control', 'swim-control',
                    'walk-control', 'meditate-control'), 'Unexpected diagnostic')
    source = directory(review) / key / 'diagnostic.glb'
    g, b, _ = pinned_glb(source, expected)
    meta = g['asset']['extras']['diagnostic']
    require(meta['variation'] == key and meta['public_ready'] is False and meta['movement_approved'] is False,
            'Wrong diagnostic identity')
    record = checked_elbow(directory(fit) / 'elbow-fit.json')
    require(elbow_digest(record) == CORRECTIVE_SHA, 'Expected pose corrective')
    clip = Clip(g, b)
    skin = body(g, b)
    playback = Playback(clip, skin, record)
    times, values, intervals = refine(clip, playback)
    original = playback.times, playback.values
    rate = FPS * 128
    last = round(clip.duration * rate)
    require(abs(last / rate - clip.duration) < 1e-6, 'Unexpected source clock')
    clock = np.unique(np.r_[np.arange(last+1) / rate, times, (times[1:].astype(float) + times[:-1]) / 2])
    folder = directory(run) / key
    folder.mkdir(parents=True)
    curves = dict(original=original)
    report = dict(schema='fms-elbow-bake/1', parent_sha256=expected, variation=key, rate_hz=rate,
                  parent_keys=len(playback.times), keys=len(times), intervals=intervals.tolist(),
                  fit_sha256=CORRECTIVE_SHA, samples=len(clock), movement_approved=False,
                  public_ready=False, engineering='BLOCKED', eligible_for_assessment=False)
    if len(intervals):
        doc, binary = rebake(clip, times, values, expected)
        path = folder / 'diagnostic.glb'
        save(path, doc, binary)
        model = Clip(*load(path))
        preservation(body(model.gltf, model.blob), skin)
        require(model.gltf == doc and model.blob == binary and model.tracks == clip.tracks,
                'Reopened controls differ')
        sampler = model.gltf['animations'][0]['samplers'][-1]
        rt = accessor(model.gltf, model.blob, sampler['input'])[:, 0]
        rv = accessor(model.gltf, model.blob, sampler['output']).reshape(len(rt), 4)
        require(np.array_equal(rt, times) and np.array_equal(rv, values), 'Changed driver samples')
        curves['refined'] = rt, rv
        report.update(glb_sha256=sha(path))
    errors = compare(clip, playback, clock, curves)
    if len(intervals):
        probes = {0., clip.duration, *(r['time_s'] for r in errors.values())}
        for i in intervals:
            probes.update(np.linspace(*map(float, playback.times[i:i+2]), 9)[1:-1])
        samples, strain = [], []
        attrs = skin['attributes']
        prepared = prepare_deformation(attrs['POSITION'].astype(float), skin['tri'], playback.active)
        for i, t in enumerate(sorted(probes)):
            weights = interpolate(rt, rv, [t])[0]
            p = attrs['POSITION'].astype(float)
            p[playback.active] += np.einsum('i,ijk->jk', weights, playback.delta)
            world = model.world(t)
            xyz = posed_vertices(dict(skin, attributes=dict(attrs, POSITION=p)), world)
            strain.append(dict(time_s=float(t), **measure_deformation(xyz, prepared)))
            samples.append(expected_pose(folder, 'sample', i, float(t), xyz, model, world, [], None))
        write(folder / 'parity-samples.json', dict(glb=path.name, sha256=sha(path), variation=key,
              duration_s=clip.duration, fps=FPS, samples=samples, contact_views={}))
        report.update(local_strain=strain)
    require(sha(source) == expected, 'Changed bake parent')
    write(folder / 'driver.json', dict(report, errors=errors))
    print(key, report['parent_keys'], len(times), errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'review', 'key', 'glb_sha256', 'fit'):
        parser.add_argument(name)
    args = parser.parse_args()
    audit(args.run, args.review, args.key, args.glb_sha256, args.fit)
    raise SystemExit(2)
