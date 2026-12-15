"""Repair an observed mixed thumb–index edge only over the failing closure range."""
import copy

import numpy as np

from hand_capabilities_validate import POSITION_TOLERANCE_M
from hand_deformation_lab import strain_corrector
from hand_knuckle_creases import smooth01
from hand_lab_export import add
from hand_lab_validate import LabClip
from hand_reusable import smooth_normals
from hand_reusable_export import sparse
from hand_thumb_export import channel_key, matrix_at, save_new


def make_target(clip, checks, failing):
    rig = checks.rig
    if not failing or any(row['web']['passed'] or not row['wrist']['passed'] or not row['pads_exact'] or not row['frozen_exact']
                          or row['outside_m'] >= POSITION_TOLERANCE_M or row['max_added_seam_m'] >= POSITION_TOLERANCE_M
                          or (row['crossings'] and (row['crossings']['proper'] or row['crossings']['margin'])) for row in failing):
        raise ValueError('Only isolated web deformation is eligible for this corrective')
    times = [min(row['time'], 6. - row['time']) for row in failing]
    edges, lengths, _, _ = rig.edge_prepared
    witness = np.zeros(len(edges), dtype=bool)
    for time in times:
        surface = clip.posed(time)
        ratio = np.linalg.norm(surface[edges[:, 1]] - surface[edges[:, 0]], axis=1) / lengths
        witness |= (ratio < .5) | (ratio > 2.)
    if not witness.any() or not np.all(rig.web[edges[witness]]):
        raise ValueError('Compression is outside the measured thumb web')
    groups = np.unique(rig.weld[edges[witness]])
    selected = np.isin(rig.weld, groups)
    if np.any(selected & (checks.frozen | rig.outside)) or np.any(selected[checks.pads]):
        raise ValueError('Web repair would move a protected surface')
    time = min(failing, key=lambda row: row['hand']['minimum'])['time']
    time = min(time, 6. - time)
    before = clip.posed(time)
    after, info = strain_corrector(rig.data, selected)(before)
    if info['maximum_displacement_m'] > .001:
        raise ValueError('Local web repair exceeded its 1 mm authoring bound')
    np.testing.assert_array_equal(after[~selected], before[~selected])
    delta = after - before
    normal_change = (smooth_normals(after, rig.tri, rig.weld)
                     - smooth_normals(before, rig.tri, rig.weld))
    normal_change[rig.outside] = 0.
    position = np.zeros_like(delta)
    normal = np.zeros_like(delta)
    for target, change in ((position, delta), (normal, normal_change)):
        ids = np.flatnonzero(np.any(change != 0., axis=1))
        matrix = matrix_at(clip, ids, time)
        if not len(ids) or np.linalg.svd(matrix, compute_uv=False).min() < .05:
            raise ValueError('Empty or ill-conditioned web corrective')
        target[ids] = np.linalg.solve(matrix, change[ids, :, None])[..., 0]
    first, last = min(times), max(times)
    envelope = (first-.14, first-.025, last+.035, last+.14)
    evidence = dict(time=time, selected_vertices=np.flatnonzero(selected).tolist(), witness_edges=edges[witness].tolist(),
                    normal_vertices=int(np.count_nonzero(np.any(normal_change, axis=1))),
                    envelope_seconds=list(envelope), **info)
    return position, normal, envelope, evidence


def append_web_repair(clip, checks, failing, path):
    position, normal, envelope, evidence = make_target(clip, checks, failing)
    document, binary = copy.deepcopy(clip.g), bytearray(clip.b)
    node = next(i for i, row in enumerate(document['nodes']) if 'skin' in row)
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive = mesh['primitives'][0]
    animation = document['animations'][0]
    channel = next(ch for ch in animation['channels'] if channel_key(ch) == (node, 'weights'))
    sampler = animation['samplers'][channel['sampler']]
    curve_time = np.minimum(clip.times, 6. - clip.times)
    start, rise, fall, end = envelope
    weight = smooth01((curve_time-start)/(rise-start)) * smooth01((end-curve_time)/(end-fall))
    values = np.column_stack((clip.values, weight))
    sampler['output'] = add(document, binary, values.ravel(), 'SCALAR')
    primitive['targets'].append(dict(POSITION=sparse(document, binary, position), NORMAL=sparse(document, binary, normal)))
    mesh.setdefault('extras', {}).setdefault('targetNames', []).append('thumb-index-web')
    mesh['weights'] = values[0].tolist()
    save_new(path, document, binary)
    return LabClip(path), evidence
