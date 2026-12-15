"""Append thumb motion and optional local wrist-seam corrections to a pinned GLB."""
import copy

import numpy as np

from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import skin_linear
from hand_reusable_export import sparse
from hand_thumb_opposition import thumb_amount
from heatsy_gltf import accessor, save


def channel_key(channel):
    return channel['target']['node'], channel['target']['path']


def rewrite_tracks(clip, rig, degrees, isolated, *, rotation_keys=None):
    """Freeze a neutral comparison or replace only the three thumb rotations."""
    document, binary = copy.deepcopy(clip.g), bytearray(clip.b)
    animation = document['animations'][0]
    times = np.array([0., 6.]) if isolated else clip.times
    time_id = add(document, binary, times, 'SCALAR')
    if isolated:
        for sampler in animation['samplers']:
            if sampler.get('interpolation', 'LINEAR') not in ('LINEAR', 'STEP'):
                raise ValueError('Cannot freeze a non-linear source sampler')
            count = document['accessors'][sampler['input']]['count']
            output = np.asarray(accessor(clip.g, clip.b, sampler['output'])).reshape(count, -1)[0]
            kind = clip.g['accessors'][sampler['output']]['type']
            values = np.stack([output, output])
            output_id = add(document, binary, values.ravel() if kind == 'SCALAR' else values, kind)
            sampler.update(input=time_id, output=output_id)

    if rotation_keys is not None:
        if isolated or degrees is not None:
            raise ValueError('Supplied thumb keys require the animated source and no angle recipe')
        rotations = np.asarray(rotation_keys, dtype='<f4')
        if rotations.shape != (len(times), len(rig.nodes), 4) or not np.isfinite(rotations).all():
            raise ValueError('Expected a finite quaternion for each thumb joint and time')
    elif degrees is not None:
        amounts = [1. if isolated else thumb_amount(float(t)) for t in times]
        rotations = np.asarray([rig.rotations(degrees, amount) for amount in amounts], dtype='<f4')
    else:
        rotations = None
    if rotations is not None:
        for column, node in enumerate(rig.nodes):
            matches = [channel for channel in animation['channels'] if channel_key(channel) == (node, 'rotation')]
            if len(matches) != 1:
                raise ValueError('Expected one original thumb rotation channel')
            index = matches[0]['sampler']
            if sum(channel['sampler'] == index for channel in animation['channels']) != 1:
                raise ValueError('Thumb rotation sampler is shared')
            values = rotations[:, column].copy()
            for i in range(1, len(values)):
                if values[i] @ values[i-1] < 0.:
                    values[i] *= -1.
            output = add(document, binary, values, 'VEC4')
            animation['samplers'][index] = dict(input=time_id, output=output, interpolation='LINEAR')
    return document, binary, times


def save_new(path, document, binary):
    if path.exists():
        raise FileExistsError(path)
    document['buffers'][0]['byteLength'] = len(binary)
    save(path, document, binary)


def weights_at(clip, time):
    return np.array([np.interp(time, clip.times, column) for column in clip.values.T])


def matrix_at(clip, ids, time):
    data = clip.data
    subset = {**data, 'attributes': {key: array[ids] for key, array in data['attributes'].items()}}
    return skin_linear(subset, clip.clip.world(time))


def wrist_residual(control, raw, ids, time):
    """Restore the old surface only where the existing thumb influences cross the wrist boundary."""
    n = control.data['attributes']['NORMAL'][ids].astype(float)
    skinned_node = next(i for i, node in enumerate(control.g['nodes']) if 'skin' in node)
    meshes = control.g['meshes'][control.g['nodes'][skinned_node]['mesh']]
    targets = meshes['primitives'][0]['targets']
    for amount, target in zip(weights_at(control, time), targets):
        if amount and 'NORMAL' in target:
            n += amount * accessor(control.g, control.b, target['NORMAL'])[ids]
    before = control.posed(time)[ids]
    after = raw.posed(time)[ids]
    old_map, new_map = matrix_at(control, ids, time), matrix_at(raw, ids, time)
    normal_difference = np.einsum('nij,nj->ni', old_map - new_map, n)
    if float(np.linalg.svd(new_map, compute_uv=False).min()) < .05:
        raise ValueError('Ill-conditioned wrist corrective skin transform')
    position = np.linalg.solve(new_map, (before - after)[..., None])[..., 0]
    normal = np.linalg.solve(new_map, normal_difference[..., None])[..., 0]
    return position, normal


def correction_time(amount, amount_at=thumb_amount, bounds=(.6, 2.6)):
    if amount == 0.:
        return 0.
    if amount == 1.:
        return 3.
    low, high = bounds
    for _ in range(48):
        middle = (low + high) * .5
        if amount_at(middle) < amount:
            low = middle
        else:
            high = middle
    return (low + high) * .5


def add_wrist_correction(control, raw, rig, path, isolated, *, amount_at=thumb_amount,
                         bounds=(.6, 2.6), target_prefix='thumb-wrist-seam'):
    """Bake a sparse pose-driven residual without editing any skin weights."""
    groups = np.unique(rig.weld[rig.affected & rig.outside])
    ids = np.flatnonzero(np.isin(rig.weld, groups))
    if not len(ids):
        raise ValueError('No documented thumb influence at the wrist boundary')
    document, binary = copy.deepcopy(raw.g), bytearray(raw.b)
    node = next(i for i, n in enumerate(document['nodes']) if 'skin' in n)
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive = mesh['primitives'][0]
    animation = document['animations'][0]
    channel = next(ch for ch in animation['channels'] if channel_key(ch) == (node, 'weights'))
    sampler = animation['samplers'][channel['sampler']]
    levels = np.array([1.]) if isolated else np.linspace(.125, 1., 8)
    amounts = np.ones(len(raw.times)) if isolated else np.array([amount_at(float(t)) for t in raw.times])
    extra = []
    for level in levels:
        time = correction_time(float(level), amount_at, bounds)
        point, normal = wrist_residual(control, raw, ids, time)
        p = np.zeros_like(rig.rest)
        n = np.zeros_like(rig.rest)
        p[ids], n[ids] = point, normal
        primitive['targets'].append(dict(POSITION=sparse(document, binary, p), NORMAL=sparse(document, binary, n)))
        mesh.setdefault('extras', {}).setdefault('targetNames', []).append(f'{target_prefix}-{level:.3f}')
        curve = amounts if isolated else np.maximum(0., 1. - 8. * np.abs(amounts - level))
        extra.append(curve)
    values = np.column_stack([raw.values, *extra])
    sampler['output'] = add(document, binary, values.ravel(), 'SCALAR')
    mesh['weights'] = values[0].tolist()
    save_new(path, document, binary)
    return dict(wrist_vertices=ids.tolist(), levels=levels.tolist(), weight_changes=0)


def export_pair(rig, source_path, degrees, folder, isolated, *, separate_wrist=False):
    mode = 'isolation' if isolated else 'cycle'
    control_path = folder/(mode+'-original.glb')
    raw_path = folder/(mode+'-skeletal.glb')
    candidate_path = folder/(mode+('-wrist.glb' if separate_wrist else '-native.glb'))
    if isolated:
        document, binary, _ = rewrite_tracks(rig.clip, rig, None, True)
        save_new(control_path, document, binary)
    else:
        with control_path.open('xb') as stream:
            stream.write(source_path.read_bytes())
    document, binary, _ = rewrite_tracks(rig.clip, rig, degrees, isolated)
    save_new(raw_path, document, binary)
    control, raw = LabClip(control_path), LabClip(raw_path)
    correction = add_wrist_correction(control, raw, rig, candidate_path, isolated)
    return control, raw, LabClip(candidate_path), correction
