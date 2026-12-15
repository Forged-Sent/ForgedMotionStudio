"""Freeze and export local orientation-preserving MPFB skin correctives."""

from copy import deepcopy
import json

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import body, posed_vertices, sha
from hand_lab_export import add
from hand_reusable import skin_linear, smooth_normals
from hand_reusable_export import sparse
from hand_skin_basis import CorrectiveGroup, compress, json_file, neutral_rotations, skin_identity
from hand_skin_support import posed_world, rotations


SCHEMA = 'fms-oriented-hand-fold-basis/1'
MAX_PROJECTION_M = .001
AXIS_TOLERANCE_RAD = 1e-5


def fit_field(clip, skin, support, patch, axes, samples, normal_mask, *, prior_positions=None):
    """Sample signed folds at construction angles only and reuse the RBF/SVD basis."""
    faces = support.tri[np.isin(support.tri, patch.selected).any(axis=1)]
    mask = normal_mask & np.isin(support.weld, support.weld[faces].ravel())
    ids = np.union1d(patch.selected, np.flatnonzero(mask))
    position, normal = np.zeros((2, len(samples), len(ids), 3))
    maximum = 0.
    for i, q in enumerate(samples):
        world = posed_world(clip, rotations(clip, axes, q, 0.), 0.)
        data = skin
        if prior_positions is not None:
            data = {**skin, 'attributes': {**skin['attributes'], 'POSITION': prior_positions(q)}}
        posed = posed_vertices(data, world)
        linear = skin_linear(skin, world)
        corrected, info = patch.project(posed, linear)
        maximum = max(maximum, info['maximum_displacement_m'])
        if maximum > MAX_PROJECTION_M or info['remaining_projection_error_m'] > 1e-5:
            raise ValueError(f'Signed fold projection outside its authoring bound at {q.tolist()}: {info}')
        if info['maximum_displacement_m'] == 0.:
            continue
        old = smooth_normals(posed, support.tri, support.weld)
        new = smooth_normals(corrected, support.tri, support.weld)
        transform = linear[ids]
        if np.linalg.svd(transform, compute_uv=False).min() < .05:
            raise ValueError('Ill-conditioned MPFB fold transform')
        position[i] = np.linalg.solve(transform, (corrected - posed)[ids, :, None])[..., 0]
        normal[i] = np.linalg.solve(transform, ((new - old) * mask[:, None])[ids, :, None])[..., 0]
    used, p, n, coefficients, error = compress(position, normal)
    return dict(indices=ids[used], position=p, normal=n, coefficients=coefficients), dict(
        maximum_projection_m=maximum, maximum_construction_error_m=error, rank=len(p),
        edges=len(patch.edges), faces=len(patch.faces), edge_floor=patch.edge_floor, area_floor=patch.area_floor)


def write_basis(folder, clip, skin, fields, provenance):
    """Bind fields, calibrated local axes and input notices before evaluation."""
    folder.mkdir(exist_ok=False)
    records, archive = {}, {}
    for name, (axes, samples, arrays, measures) in fields.items():
        neutral = neutral_rotations(clip, axes)
        records[name] = dict(axes={joint: dict(axis=axis.tolist(), neutral=neutral[joint]) for joint, axis in axes},
                             samples=samples.tolist(), construction=measures)
        archive.update({f'{name}_{key}': value for key, value in arrays.items()})
    arrays_path = folder/'fold.npz'
    np.savez_compressed(arrays_path, **archive)
    json_file(folder/'fold.json', dict(schema=SCHEMA, skin_sha256=skin_identity(skin),
              arrays_sha256=sha(arrays_path), fields=records, inputs=provenance))


class FoldBasis:
    """Read a frozen field and drive it from a clip's actual bone rotations."""

    def __init__(self, folder, clip, skin, supports):
        self.manifest_path = folder/'fold.json'
        self.meta = json.loads(self.manifest_path.read_bytes())
        arrays_path = folder/'fold.npz'
        if (self.meta['schema'] != SCHEMA or self.meta['skin_sha256'] != skin_identity(skin)
                or self.meta['arrays_sha256'] != sha(arrays_path) or set(self.meta['fields']) != set(supports)):
            raise ValueError('Changed fold basis or incompatible MPFB skin')
        self.groups = {}
        with np.load(arrays_path, allow_pickle=False) as arrays:
            for name, (axes, allowed, shading) in supports.items():
                record = self.meta['fields'][name]
                neutral = neutral_rotations(clip, axes)
                if list(record['axes']) != [joint for joint, _ in axes]:
                    raise ValueError(f'Changed fold driver joints for {name}')
                for joint, axis in axes:
                    saved = record['axes'][joint]
                    error = Rotation.from_quat(saved['neutral']).inv() * Rotation.from_quat(neutral[joint])
                    if error.magnitude() > AXIS_TOLERANCE_RAD or not np.allclose(saved['axis'], axis, rtol=0., atol=1e-8):
                        raise ValueError(f'Incompatible local fold axis for {joint}')
                ids = arrays[f'{name}_indices']
                position = arrays[f'{name}_position']
                normal = arrays[f'{name}_normal']
                coefficients = arrays[f'{name}_coefficients']
                grid = np.asarray(record['samples'], dtype=float)
                rank = record['construction']['rank']
                if (ids.ndim != 1 or ids.dtype.kind not in 'ui' or np.any(np.diff(ids.astype(int)) <= 0)
                        or np.any(ids < 0) or np.any(ids >= len(allowed)) or rank <= 0
                        or grid.shape != (len(coefficients), len(axes)) or coefficients.shape != (len(grid), rank)
                        or position.shape != (rank, len(ids), 3) or normal.shape != position.shape
                        or not all(np.isfinite(v).all() for v in (grid, normal, position, coefficients))
                        or np.any(~allowed[ids[np.any(position != 0., axis=(0, 2))]])
                        or np.any(~shading[ids[np.any(normal != 0., axis=(0, 2))]])):
                    raise ValueError(f'Invalid frozen fold support for {name}')
                lower, upper = grid.min(axis=0), grid.max(axis=0)
                scale = upper - lower
                if np.any(scale <= 0.):
                    raise ValueError(f'Empty fold angle domain for {name}')
                group = CorrectiveGroup(list(range(len(axes))), False, position, normal, ids, lower, upper, scale,
                                        RBFInterpolator(grid/scale, coefficients, kernel='cubic', degree=1))
                self.groups[name] = (axes, neutral, group)

    def channels(self, clip, times):
        """Fail on a rotated axis or outside the calibrated construction domain."""
        for name, (axes, neutral, group) in self.groups.items():
            columns = []
            for joint, axis in axes:
                # SLERP of same-axis increments stays on that axis; read the
                # baked float transforms and tolerate only representation noise.
                actual = Rotation.from_quat([clip.local(clip.by_name[joint], float(t))[1] for t in times])
                vector = (Rotation.from_quat(neutral[joint]).inv() * actual).as_rotvec()
                angle = vector @ axis
                if np.linalg.norm(vector - angle[:, None]*axis, axis=1).max() > AXIS_TOLERANCE_RAD:
                    raise ValueError(f'Off-axis rotation for fold driver {joint}')
                columns.append(np.rad2deg(angle))
            query = np.column_stack(columns)
            limit = np.rad2deg(AXIS_TOLERANCE_RAD)
            if np.any(query < group.lower - limit) or np.any(query > group.upper + limit):
                raise ValueError(f'Fold angle outside construction bounds for {name}')
            yield name, group, group.evaluate(np.clip(query, group.lower, group.upper))


def append_correctives(source, basis, times):
    """Append local sparse shapes without changing any skeletal channel or skin weight."""
    times = np.asarray(times, dtype='<f4')
    if (times.ndim != 1 or len(times) < 2 or times[0] != 0. or times[-1] != source.clip.duration
            or not np.isfinite(times).all() or np.any(np.diff(times) <= 0.)):
        raise ValueError('Invalid fold key times')
    if skin_identity(source.data) != basis.meta['skin_sha256']:
        raise ValueError('Cannot apply fold coefficients to this skin')
    document, blob = deepcopy(source.g), bytearray(source.b)
    (node,) = [i for i, entry in enumerate(document['nodes']) if 'skin' in entry]
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive, = mesh['primitives']
    (animation,) = document['animations']
    channels = [ch for ch in animation['channels'] if ch['target']['path'] == 'weights']
    if 'weights' in document['nodes'][node] or len(channels) != bool(source.targets):
        raise ValueError('Expected one mesh-level weights track')
    targets = primitive.setdefault('targets', [])
    names = mesh.setdefault('extras', {}).setdefault('targetNames', [])
    weights = mesh.get('weights', [])
    if not len(weights) == len(names) == len(targets) == len(source.targets):
        raise ValueError('Unexpected input morph fields')
    if channels and (channels[0]['target']['node'] != node or np.setdiff1d(source.times, times).size):
        raise ValueError('The fold track must preserve all inherited morph key times')

    count = len(source.data['attributes']['POSITION'])
    offset = np.zeros((2, count, 3))
    base = np.array([np.interp(times, source.times, row) for row in source.values.T]).T if channels else np.empty((len(times), 0))
    sampled, defaults = [base], list(weights)
    for name, group, values in basis.channels(source.clip, times):
        for index, (p, n, weight) in enumerate(zip(group.position, group.normal, values.T, strict=True)):
            lower, upper = min(0., weight.min()), max(0., weight.max())
            span = upper - lower
            if span <= 1e-12:
                continue
            offset[:, group.indices] += lower * np.stack((p, n))
            directions = np.zeros_like(offset)
            directions[:, group.indices] = span * np.stack((p, n))
            entry = dict(POSITION=sparse(document, blob, directions[0]))
            if np.any(n):
                entry['NORMAL'] = sparse(document, blob, directions[1])
            targets.append(entry)
            names.append(f'{name}-fold-{index}')
            sampled.append(((weight - lower)/span)[:, None])
            defaults.append(float(-lower/span))
    if np.any(offset):
        entry = dict(POSITION=sparse(document, blob, offset[0]))
        if np.any(offset[1]):
            entry['NORMAL'] = sparse(document, blob, offset[1])
        targets.append(entry)
        names.append('fold-offset')
        sampled.append(np.ones((len(times), 1)))
        defaults.append(1.)
    if len(targets) == len(source.targets):
        raise ValueError('The clip has no active corrective coefficients')
    values = np.concatenate(sampled, axis=1)
    if not np.isfinite(values).all() or np.any(values < 0.) or np.any(values > 1.):
        raise ValueError('Fold coefficient outside the portable weight range')
    mesh['weights'] = defaults
    mesh['extras']['handFoldBasis'] = dict(manifest_sha256=sha(basis.manifest_path), arrays_sha256=basis.meta['arrays_sha256'])
    sampler = dict(input=add(document, blob, times, 'SCALAR'), output=add(document, blob, values.ravel(), 'SCALAR'),
                   interpolation='LINEAR')
    if channels:
        index = channels[0]['sampler']
        if sum(ch['sampler'] == index for ch in animation['channels']) != 1:
            raise ValueError('Unexpected shared morph sampler')
        animation['samplers'][index] = sampler
    else:
        animation['channels'].append(dict(sampler=len(animation['samplers']), target=dict(node=node, path='weights')))
        animation['samplers'].append(sampler)
    document['buffers'][0]['byteLength'] = len(blob)
    return document, blob
