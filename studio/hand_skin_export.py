"""Bake a frozen hand basis as sparse, pre-skin glTF targets and keyframes."""

from copy import deepcopy

import numpy as np

from hand_cycle import append_tracks
from hand_lab_export import add
from hand_reusable_export import positive_weights, sparse
from hand_skin_support import rotations
from hand_capabilities_validate import sha


def skeletal_clip(clip, basis, poses, times):
    if (not poses or set(poses) - basis.support.sides.keys() or times[0] != 0. or
            times[-1] != clip.duration or any(len(q) != len(times) for q in poses.values())):
        raise ValueError('Expected hand samples over the complete input clip')
    tracks = {}
    for side, q in sorted(poses.items()):
        axes = basis.support.sides[side].axes
        samples = [rotations(clip, axes, vector, time) for time, vector in zip(times, q, strict=True)]
        for joint in sorted({joint for joint, _ in axes}):
            node = clip.by_name[joint]
            tracks[joint] = [sample[node] for sample in samples]
    return append_tracks(clip.gltf, clip.blob, tracks, times, 'Unloaded MPFB hand deformation',
                         allowed={joint for side in poses for joint, _ in basis.support.sides[side].axes})


def corrective_clip(document, blob, basis, poses, times):
    """Keep matches to the skeletal control, including its exact bone tracks."""
    result, binary = deepcopy(document), bytearray(blob)
    (node,) = [i for i, entry in enumerate(result['nodes']) if 'skin' in entry]
    mesh = result['meshes'][result['nodes'][node]['mesh']]
    primitive, = mesh['primitives']
    if 'targets' in primitive or 'weights' in mesh or 'weights' in result['nodes'][node]:
        raise ValueError('Expected original MPFB skin before adding the frozen hand basis')
    primitive['attributes']['WEIGHTS_0'] = add(result, binary, basis.weights, 'VEC4')
    targets, names, sampled = [], [], []
    for side, q in sorted(poses.items()):
        groups, coefficients = basis.groups[side], basis.channels(side, q)
        for index, (group, values) in enumerate(zip(groups, coefficients, strict=True)):
            for i, (position, normal) in enumerate(zip(group.position, group.normal, strict=True)):
                if not np.any(abs(values[:, i]) > 1e-12):
                    continue
                sampled.append(values[:, i])
                for sign, direction in (('positive', 1.), ('negative', -1.)):
                    p = np.zeros_like(basis.support.rest)
                    n = np.zeros_like(p)
                    p[group.indices], n[group.indices] = direction * position, direction * normal
                    target = dict(POSITION=sparse(result, binary, p))
                    if np.any(n):
                        target['NORMAL'] = sparse(result, binary, n)
                    targets.append(target)
                    names.append(f'{side}-{index}-{i}-{sign}')
    if sampled:
        # The first column is reserved for the older library's neutral target.
        # This basis has an exact zero origin, so the neutral column is discarded.
        weights = positive_weights(np.column_stack((np.zeros(len(times)), *sampled)))[:, 1:]
        mesh['weights'] = weights[0].tolist()
        mesh.setdefault('extras', {}).update(targetNames=names, handPoseBasis=dict(
            manifest_sha256=sha(basis.manifest_path), arrays_sha256=basis.meta['basis_sha256']))
        primitive['targets'] = targets
        animation, = result['animations']
        sampler = len(animation['samplers'])
        animation['samplers'].append(dict(input=add(result, binary, times, 'SCALAR'),
                                         output=add(result, binary, weights.ravel(), 'SCALAR'),
                                         interpolation='LINEAR'))
        animation['channels'].append(dict(sampler=sampler, target=dict(node=node, path='weights')))
    result['buffers'][0]['byteLength'] = len(binary)
    return result, binary


def pose_clip(clip, basis, poses, times):
    """Create a matched skeletal control and weight-plus-morph candidate."""
    times = np.asarray(times, dtype='<f4')
    if basis.clip is not clip:
        raise ValueError('Load the frozen hand basis against this input clip before baking')
    if (times.ndim != 1 or len(times) < 2 or not np.isfinite(times).all() or
            np.any(np.diff(times) <= 0.)):
        raise ValueError('Expected strictly increasing source key times')
    angles = {side: np.asarray(q, dtype=float) for side, q in poses.items()}
    control = skeletal_clip(clip, basis, angles, times)
    return control, corrective_clip(*control, basis, angles, times)
