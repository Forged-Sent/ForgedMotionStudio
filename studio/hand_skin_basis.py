"""Build and reuse a frozen pose-space basis on the named unloaded MPFB rig."""

from dataclasses import dataclass
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial.transform import Rotation

from hand_capabilities_validate import posed_vertices, sha
from hand_deformation_lab import strain_corrector
from hand_reusable import NORMAL_SCALE, skin_linear, smooth_normals
from hand_skin_support import COORDINATES, HandSkinSupport, posed_world, rotations


WRIST_GRID = ((-32., -16., 0., 14., 25., 33., 38.), (-18., -9., 0., 9., 18.))
THUMB_GRID = ((0., 8., 16., 21., 25., 28.), (0., 7., 14.), (0., 7., 14.))
FINGER_GRID = ((0., 8., 16., 24.), (0., 8., 16., 22., 27.), (0., 7.5, 15.))
LITTLE_GRID = (FINGER_GRID[0], (0., 7., 13., 18., 21., 23., 26., 27.), FINGER_GRID[2])
ADJACENT_MCP_GRID = ((0., 4., 8., 12., 16., 20., 24.),) * 2
GROUPS = (([0, 1], WRIST_GRID, False), ([2, 3, 4], THUMB_GRID, False),
          ([5, 6, 7], FINGER_GRID, False), ([8, 9, 10], FINGER_GRID, False),
          ([11, 12, 13], FINGER_GRID, False), ([14, 15, 16], LITTLE_GRID, False),
          ([8, 11], ADJACENT_MCP_GRID, True), ([11, 14], ADJACENT_MCP_GRID, True))
RANK = 8
AUTHORING_EDGE_FLOOR = .60
SCHEMA = 'fms-unloaded-hand-pose-basis/1'


def skin_identity(data):
    """Bind frozen shapes to split vertices, topology, influences and bind matrices."""
    h = hashlib.sha256(json.dumps(data['names'], separators=(',', ':')).encode())
    attrs = data['attributes']
    for field in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0'):
        dtype = '<u2' if field == 'JOINTS_0' else '<f4'
        h.update(attrs[field].astype(dtype).tobytes())
    h.update(data['ibm'].astype('<f4').tobytes())
    h.update(data['tri'].astype('<u4').tobytes())
    return h.hexdigest()


def neutral_rotations(clip, axes):
    """Accept reuse with another body clip in the same unloaded local hand rest."""
    neutral = {}
    for joint in sorted({joint for joint, _ in axes}):
        node = clip.by_name[joint]
        expected = Rotation.from_quat(clip.local(node, 0.)[1])
        times, values, mode = clip.tracks[node]['rotation']
        if (mode not in ('LINEAR', 'STEP') or times[0] != 0. or times[-1] != clip.duration or
                np.any(np.diff(times) <= 0) or not np.isfinite(values).all() or
                np.max((expected.inv() * Rotation.from_quat(values)).magnitude()) >= 1e-5):
            raise ValueError(f'Corrective basis requires a constant unloaded input for {joint}')
        neutral[joint] = expected.as_quat().tolist()
    return neutral


def json_file(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as file:
        json.dump(value, file, indent=2, allow_nan=False)
        file.write('\n')


def reference_delta(clip, data, support, side, project, angles):
    """Pull an exact welded surface correction back through actual LBS."""
    region = support.sides[side]
    world = posed_world(clip, rotations(clip, region.axes, angles, 0.), 0.)
    before = posed_vertices(data, world)
    after, info = project(before)
    delta = after - before
    position = np.zeros_like(delta)
    normal = np.zeros_like(delta)
    active = np.linalg.norm(delta, axis=1) > 1e-10
    if active.any():
        normal_delta = (smooth_normals(after, support.tri, support.weld)
                        - smooth_normals(before, support.tri, support.weld))
        surface = region.surface & (np.linalg.norm(normal_delta, axis=1) > 1e-8)
        linear = skin_linear(data, world)
        if np.linalg.svd(linear[active | surface], compute_uv=False).min() < .05:
            raise ValueError('Ill-conditioned MPFB pre-skin correction')
        position[active] = np.linalg.solve(linear[active], delta[active, :, None])[..., 0]
        normal[surface] = np.linalg.solve(linear[surface], normal_delta[surface, :, None])[..., 0]
    if (np.any(active & ~region.projection) or np.any(active[region.distal]) or
            info['maximum_displacement_m'] > .001):
        raise ValueError(f'Projection exceeds its anchored unloaded support on {side}: {info}')
    return position, normal, info['maximum_displacement_m']


def compress(positions, normals):
    """SVD on joint position/normal residuals with deterministic target signs."""
    support = np.any(positions != 0., axis=(0, 2)) | np.any(normals != 0., axis=(0, 2))
    ids = np.flatnonzero(support)
    split = 3 * len(ids)
    count = len(positions)
    matrix = np.column_stack((positions[:, ids].reshape(count, split),
                              NORMAL_SCALE * normals[:, ids].reshape(count, split)))
    u, s, vectors = np.linalg.svd(matrix, full_matrices=False)
    rank = min(RANK, int(np.count_nonzero(s > 1e-10)))
    basis = vectors[:rank].copy()
    # Numerical SVD fill in a zero column can turn a pinned position into
    # a sparse morph entry when that vertex participates only in normals.
    basis[:, ~np.any(matrix != 0., axis=0)] = 0.
    weights = u[:, :rank] * s[:rank]
    for i, row in enumerate(basis):
        if row[np.argmax(abs(row))] < 0:
            basis[i] *= -1
            weights[:, i] *= -1
    position = basis[:, :split].reshape(rank, len(ids), 3)
    normal = basis[:, split:].reshape(rank, len(ids), 3) / NORMAL_SCALE
    error = (matrix[:, :split] - weights @ basis[:, :split]).reshape(count, len(ids), 3)
    return ids, position.astype('<f4'), normal.astype('<f4'), weights, float(np.linalg.norm(error, axis=2).max(initial=0.))


def fit(folder, clip, data):
    """Fit once at fixed construction angles, before reading any review motion."""
    folder = Path(folder)
    folder.mkdir(exist_ok=False)
    support = HandSkinSupport(clip, data)
    weights, calibration = support.smoothed_weights()
    revised = with_weights(data, weights)
    arrays = {'skin_weights': weights}
    manifest = dict(schema=SCHEMA, skin_sha256=skin_identity(data), coordinates=list(COORDINATES),
                    calibration=calibration, authoring_edge_floor=AUTHORING_EDGE_FLOOR, sides={})
    for side, region in support.sides.items():
        projector = strain_corrector(revised, region.projection, edge_floor=AUTHORING_EDGE_FLOOR)
        groups = []
        side_record = dict(neutral=neutral_rotations(clip, region.axes),
                           axes={name: dict(joint=joint, local_axis=axis.tolist())
                                 for name, (joint, axis) in zip(COORDINATES, region.axes, strict=True)},
                           groups=groups)
        manifest['sides'][side] = side_record
        singles = {}
        for index, (columns, grid, coupled) in enumerate(GROUPS):
            samples = np.asarray(list(itertools.product(*grid)))
            prefix = f'{side}{index}'
            positions, normals = [], []
            largest = 0.
            for point in samples:
                q = np.zeros(len(COORDINATES))
                q[columns] = point
                if coupled and not np.all(point):
                    positions.append(np.zeros_like(support.rest, dtype=float))
                    normals.append(np.zeros_like(support.rest, dtype=float))
                    continue
                p, n, moved = reference_delta(clip, revised, support, side, projector, q)
                if coupled:
                    # This field restores the shared-skin interaction beyond
                    # the sum of the two independent digit corrections.
                    for column, angle in zip(columns, point, strict=True):
                        key = column, angle
                        if key not in singles:
                            alone = np.zeros(len(COORDINATES))
                            alone[column] = angle
                            singles[key] = reference_delta(clip, revised, support, side, projector, alone)[:2]
                        single_p, single_n = singles[key]
                        p -= single_p
                        n -= single_n
                positions.append(p)
                normals.append(n)
                largest = max(largest, moved)
            ids, p, n, coefficients, error = compress(np.asarray(positions), np.asarray(normals))
            coefficients[np.all(samples == 0., axis=1)] = 0.
            arrays.update({f'{prefix}_indices': ids, f'{prefix}_position': p, f'{prefix}_normal': n,
                           f'{prefix}_coefficients': coefficients})
            groups.append(dict(id=prefix, columns=columns, coupled=coupled, samples=samples.tolist(),
                               rank=len(p), affected_vertices=len(ids), maximum_projection_m=largest,
                               maximum_construction_error_m=error))
            print(side, [COORDINATES[col] for col in columns], len(samples), 'rank', len(p),
                  'projection and compression (mm)', round(largest * 1000., 4), round(error * 1000., 4),
                  flush=True)
    np.savez_compressed(folder/'basis.npz', **arrays)
    manifest['basis_sha256'] = sha(folder/'basis.npz')
    json_file(folder/'basis.json', manifest)


def with_weights(data, weights):
    return {**data, 'attributes': {**data['attributes'], 'WEIGHTS_0': weights}}


@dataclass
class CorrectiveGroup:
    columns: list
    coupled: bool
    position: np.ndarray
    normal: np.ndarray
    indices: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    scale: np.ndarray
    interpolator: RBFInterpolator | None

    def evaluate(self, pose):
        query = pose[:, self.columns]
        if np.any(query < self.lower) or np.any(query > self.upper):
            raise ValueError('Unloaded hand angles outside corrective construction domain')
        if self.interpolator is None:
            return np.empty((len(query), 0))
        values = self.interpolator(query / self.scale)
        zero = np.any(query == 0., axis=1) if self.coupled else np.all(query == 0., axis=1)
        values[zero] = 0.
        return values


class FrozenHandBasis:
    """Read verified coefficients and bake weights at arbitrary clip timings."""

    def __init__(self, folder, clip, data):
        folder = Path(folder)
        self.clip = clip
        self.manifest_path = folder/'basis.json'
        self.meta = meta = json.loads(self.manifest_path.read_bytes())
        self.arrays_path = folder/'basis.npz'
        if (meta['schema'] != SCHEMA or meta['coordinates'] != list(COORDINATES) or
                meta['skin_sha256'] != skin_identity(data) or meta['basis_sha256'] != sha(self.arrays_path)):
            raise ValueError('Changed hand basis or incompatible MPFB skin')
        self.support = HandSkinSupport(clip, data)
        self.groups = {}
        with np.load(self.arrays_path, allow_pickle=False) as arrays:
            self.weights = arrays['skin_weights']
            self.validate_weights()
            for side, supported in self.support.sides.items():
                record = meta['sides'][side]
                self.validate_axes(clip, supported.axes, record)
                self.groups[side] = [self.load_group(group, arrays, supported) for group in record['groups']]
                independent = [i for group in self.groups[side] if not group.coupled for i in group.columns]
                if independent != list(range(len(COORDINATES))):
                    raise ValueError('Hand basis coordinates changed')

    def validate_weights(self):
        source = self.support.weights
        if (not np.array_equal(source > 0, self.weights > 0) or not np.isfinite(self.weights).all() or
                np.any(self.weights < 0.) or
                np.max(abs(self.weights.sum(axis=1) - 1.)) > 2e-7 or
                np.max(abs(self.weights - source)) > .21):
            raise ValueError('Invalid frozen skin weights')
        changed = np.any(self.weights != source, axis=1)
        if np.any(changed & ~np.logical_or.reduce([s.blend for s in self.support.sides.values()])):
            raise ValueError('Frozen weights changed a pinned vertex')

    @staticmethod
    def validate_axes(clip, axes, entry):
        current = neutral_rotations(clip, axes)
        if current.keys() != entry['neutral'].keys():
            raise ValueError('Incompatible MPFB neutral rotation channels')
        for joint, q in current.items():
            if (Rotation.from_quat(q).inv() * Rotation.from_quat(entry['neutral'][joint])).magnitude() >= 1e-5:
                raise ValueError(f'Incompatible neutral angle for {joint}')
        for name, (joint, axis) in zip(COORDINATES, axes, strict=True):
            row = entry['axes'][name]
            if row['joint'] != joint or not np.allclose(axis, row['local_axis'], rtol=0., atol=1e-8):
                raise ValueError(f'Incompatible MPFB axis for {joint}')

    def load_group(self, row, archive, supported):
        name = row['id']
        position = archive[f'{name}_position']
        normal = archive[f'{name}_normal']
        ids = archive[f'{name}_indices']
        coefficients = archive[f'{name}_coefficients']
        grid = np.asarray(row['samples'], dtype=float)
        lower, upper = grid.min(axis=0), grid.max(axis=0)
        scale = upper - lower
        rank = row['rank']
        if (ids.ndim != 1 or ids.dtype.kind not in 'ui' or np.any(np.diff(ids) <= 0) or
                np.any(ids < 0) or np.any(ids >= len(self.support.rest)) or
                position.shape != (rank, len(ids), 3) or normal.shape != position.shape or
                grid.shape != (len(coefficients), len(row['columns'])) or
                coefficients.shape != (len(grid), rank) or np.any(scale <= 0) or
                not all(np.isfinite(v).all() for v in (position, normal, coefficients, grid))):
            raise ValueError(f'Invalid corrective field {name}')
        if (np.any(~supported.projection[ids[np.any(position != 0., axis=(0, 2))]]) or
                np.any(~supported.surface[ids[np.any(normal != 0., axis=(0, 2))]])):
            raise ValueError(f'Corrective field {name} affects a pinned region')
        interpolator = RBFInterpolator(grid / scale, coefficients, kernel='cubic', degree=1) if rank else None
        return CorrectiveGroup(row['columns'], row.get('coupled', False), position, normal, ids, lower, upper, scale,
                               interpolator)

    def channels(self, side, poses):
        """Evaluate the compact signed weights for this side's authoring samples."""
        poses = np.asarray(poses, dtype=float)
        if poses.ndim != 2 or poses.shape[1] != len(COORDINATES) or not np.isfinite(poses).all():
            raise ValueError('Expected the named finite hand angle vector for each sample')
        return [group.evaluate(poses) for group in self.groups[side]]
