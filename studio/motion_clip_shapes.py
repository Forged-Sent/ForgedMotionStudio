"""Portable elbow corrective playback. All original bind and TRS data stay intact."""

from copy import deepcopy

import numpy as np

from hand_capabilities_validate import Clip, body, posed_vertices, preservation
from hand_lab_export import add
from hand_reusable import smooth_normals
from hand_reusable_export import sparse
from heatsy_gltf import accessor
from motion_clip_corrective import NAMES, drive, operators_at, region
from motion_clip_crease import unit
from motion_clip_elbow import CORRECTIVE_SHA, digest, elbow_digest, elbow_skin
from motion_clip_shoulder import replace_skin
from motion_clip_strain import fixed_tracks
from squat_portable import require


def targets(skin, record):
    """Expand the frozen two-vector field by side, preserving seam copies."""
    require(elbow_digest(record) == CORRECTIVE_SHA, 'Expected the registered pose corrective')
    weld, active = region(skin)
    pos = skin['attributes']['POSITION'].astype(float)
    normals = skin['attributes']['NORMAL'].astype(float)
    offsets = np.zeros((len(pos), 2, 3))
    offsets[active] = record['offsets_m']
    require(np.array_equal(offsets, offsets[weld]) and np.max(abs(offsets)) <= .004001,
            'Split or unbounded corrective')
    original = smooth_normals(pos, skin['tri'], weld)
    for sign in (1, -1):
        side = active & (pos[:, 0] * sign > 0)
        for field in offsets.transpose(1, 0, 2):
            delta = np.where(side[:, None], field, 0.)
            after = smooth_normals(pos + delta, skin['tri'], weld)
            shading = np.zeros_like(delta)
            shading[side] = unit(normals[side] + after[side] - original[side]) - normals[side]
            yield dict(POSITION=delta.astype('<f4'), NORMAL=shading.astype('<f4'))


def driver(clip, skin):
    animation, = clip.gltf['animations']
    clocks = {s['input'] for s in animation['samplers']}
    require(len(clocks) == 1, 'Expected one authored clock')
    index, = clocks
    times = accessor(clip.gltf, clip.blob, index)[:, 0]
    require(times[0] == 0 and (np.diff(times) > 0).all() and times[-1] == clip.duration,
            'Unexpected corrective clock')
    values = drive(skin, operators_at(clip, skin, times.astype(float))).astype('<f4')
    require(np.isfinite(values).all(), 'Invalid corrective driver')
    return index, times, values


def append_shapes(document, binary, skin, record):
    mesh, = document['meshes']
    primitive, = mesh['primitives']
    animation, = document['animations']
    node, = [i for i, n in enumerate(document['nodes']) if 'skin' in n]
    require(not any(k in mesh for k in ('weights', 'extras')) and 'targets' not in primitive
            and 'weights' not in document['nodes'][node]
            and all(c['target']['path'] in ('rotation', 'translation', 'scale') for c in animation['channels']),
            'Existing morph or unexpected motion channel')
    clock, times, values = driver(Clip(document, binary), skin)
    primitive['targets'] = [{key: sparse(document, binary, array) for key, array in target.items()}
                            for target in targets(skin, record)]
    mesh.update(weights=[0.] * len(NAMES), extras=dict(targetNames=NAMES))
    animation['channels'].append(dict(sampler=len(animation['samplers']), target=dict(node=node, path='weights')))
    animation['samplers'].append(dict(input=clock, interpolation='LINEAR',
                                      output=add(document, binary, values.ravel(), 'SCALAR')))
    document['buffers'][0]['byteLength'] = len(binary)
    return dict(targets=NAMES, samples=len(times), driver_sha256=digest(values),
                rows=int(region(skin)[1].sum()), channels=1)


def verify_derivative(before, after, record, *, transfer=False):
    """Replay the exact extension on a copy. Never ignore a changed base track."""
    if record is None or elbow_digest(record) != CORRECTIVE_SHA:
        fixed_tracks(before, after)
        return
    doc, binary = deepcopy(before.gltf), bytearray(before.blob)
    skin = body(doc, binary)
    revised = elbow_skin(skin, record, transfer=transfer)
    replace_skin(doc, binary, skin, revised)
    fixed_tracks(before, Clip(doc, binary))
    append_shapes(doc, binary, revised, record)
    # The new receipt is checked by the caller. Compare every other field.
    doc['asset']['extras'] = after.gltf['asset']['extras']
    require(doc == after.gltf and binary == after.blob, 'Changed pose corrective or control')


class Playback:
    """Read the actual sparse targets and interpolate their exported weights."""

    def __init__(self, clip, skin, record=None):
        g, b = clip.gltf, clip.blob
        self.skin = skin
        self.active = np.zeros(len(skin['attributes']['POSITION']), bool)
        self.values = None
        mesh, = g['meshes']
        primitive, = mesh['primitives']
        tracks = [(a, c) for a in g['animations'] for c in a['channels'] if c['target']['path'] == 'weights']
        expected = record is not None and elbow_digest(record) == CORRECTIVE_SHA
        if not tracks and 'targets' not in primitive:
            require(not expected, 'Missing corrective track')
            return
        require(len(tracks) == 1 and mesh.get('weights') == [0.] * len(NAMES)
                and mesh.get('extras', {}).get('targetNames') == NAMES
                and len(primitive.get('targets', [])) == len(NAMES), 'Unknown corrective targets')
        (animation, channel), = tracks
        node = g['nodes'][channel['target']['node']]
        sampler = animation['samplers'][channel['sampler']]
        require('skin' in node and node.get('mesh') == 0 and 'weights' not in node
                and sampler['interpolation'] == 'LINEAR', 'Unexpected corrective binding')
        self.times = accessor(g, b, sampler['input'])[:, 0]
        self.values = accessor(g, b, sampler['output']).reshape(len(self.times), len(NAMES))
        index, times, weights = driver(clip, skin)
        require(sampler['input'] == index and np.array_equal(self.times, times)
                and np.array_equal(self.values, weights), 'Changed elbow driver')
        _, self.active = region(skin)
        decoded = [{k: accessor(g, b, i) for k, i in target.items()} for target in primitive['targets']]
        require(all(set(t) == {'POSITION', 'NORMAL'} and
                    all(np.isfinite(a).all() and not a[~self.active].any() for a in t.values())
                    for t in decoded), 'Unexpected morph outside elbow')
        if expected:
            preservation(skin, body(g, b))
            for actual, frozen in zip(decoded, targets(skin, record), strict=True):
                require(all(np.array_equal(actual[k], frozen[k]) for k in frozen), 'Changed elbow field')
        self.delta = np.stack([t['POSITION'][self.active] for t in decoded]).astype(float)

    def posed(self, world, time):
        if self.values is None:
            return posed_vertices(self.skin, world)
        factors = np.array([np.interp(time, self.times, channel) for channel in self.values.T])
        attrs = self.skin['attributes']
        pos = attrs['POSITION'].astype(float)
        pos[self.active] += np.einsum('i,ijk->jk', factors, self.delta)
        return posed_vertices(dict(self.skin, attributes=dict(attrs, POSITION=pos)), world)

    def require_fixed(self, ids):
        require(not self.active[ids].any(), 'Corrective overlaps fixed witnesses')
