"""Fit one experimental MPFB weight field to two frozen unmodified solves.

This offline calibration never writes to the athlete or the calibration clips.
The optimizer has a fixed work budget. Only decoded, held-out geometry and the
independent consumers can establish a technical result.
"""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import minimize

from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation
from hand_cycle_validate import prepare_deformation
from heatsy_gltf import save
from motion_clip_rig import ATHLETE_SHA, CanonicalRig, bind_body
from motion_clips import FPS, directory, encoded, pinned_glb, write
from squat_portable import json_record, require


# The clips carry their exact normalized motion, source and retarget hashes.
# The first pass spans each clip at sixths. The second includes changes of
# direction and both ends on the original source clock.
CONTROLS = {
    'jumping-jack': ('c54ee398c74fee7f6c6b172f475fd3a1834b30a07fce9d6a58a5e835592457c1',
                     [0, 2, 4, 6, 7, 8, 9, 10, 12, 15, 18, 21, 24, 27, 30]),
    'push-up': ('8d6db823bd5c6017bd615520abf5e3aa7da83818ef57ec1184e20fc268494092',
                [0, 6, 12, 18, 22, 24, 30, 34, 36, 37]),
}
FIT_SHA = 'b0b4462156e3d65d534403a8b736a5d6528ac95202dde9a45d3ff8340ae90790'
THUMB_SHA = '80efa523c90cd126526ca7400d65016a295325f2fe6c045b53b4b806adeae437'
# The exact same buffers, with the inherited synthetic-motion notice
# replaced and the source asset ID added to the final export header.
LABELED_CONTROLS = {
    'jumping-jack': '8b12483820f7d88ebd40b63773d91fe3ca330b1427b622ddd20f3fe19bfdd85c',
    'push-up': '2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97',
}


def checked_fit(path, key):
    """Only this exact two-clip study may opt in. Never accept arbitrary weight edits."""
    require(key in CONTROLS, 'No wrist study for this variation')
    with path.open('rb') as stream:
        raw = stream.read(256 * 1024)
    require(len(raw) < 256 * 1024 and sha256(raw).hexdigest() in (FIT_SHA, THUMB_SHA),
            'Unexpected wrist fit bytes')
    return json_record(raw)


def fitted_skin(skin, record):
    """Derive the expected decoded skin independently of the exported accessor."""
    digest = sha256(encoded(record) + b'\n').hexdigest()
    require(digest in (FIT_SHA, THUMB_SHA), 'Unregistered wrist fit')
    attrs = skin['attributes']
    weights = attrs['WEIGHTS_0'].copy()
    ids = np.array(record['vertices'])
    weights[ids] = record['weights']
    require(sha256(weights.tobytes()).hexdigest() == record['weights_sha256'], 'Wrong wrist weight field')
    result = dict(skin, attributes=dict(attrs, WEIGHTS_0=weights))
    allowed = np.zeros_like(weights, dtype=bool)
    for side in 'LR':
        before, after = masks(skin, side), masks(result, side)
        require(all(np.array_equal(mask, after[name]) for name, mask in before.items()),
                'Wrist fit changed a measurement region')
        joints = [skin['names'].index(n + '.' + side) for n in ('wrist', 'lowerarm01', 'lowerarm02')]
        allowed |= before['wrist_boundary'][:, None] & np.isin(attrs['JOINTS_0'], joints)
        if digest == THUMB_SHA:
            allowed |= thumb_transfer(skin, side) != 0
    require(np.array_equal(weights[~allowed], attrs['WEIGHTS_0'][~allowed]), 'Unrelated weight changed')
    return result


def apply_fit(document, binary, skin, record, folder):
    """Write only the pinned four-weight accessor in a fresh diagnostic buffer."""
    # Recreate the complete pre-fit GLB, including its source and solve hashes.
    # A later animation under the same variation ID needs a separate study.
    with TemporaryDirectory(dir=folder) as scratch:
        control = Path(scratch) / 'control.glb'
        save(control, document, binary)
        require(sha256(control.read_bytes()).hexdigest() == CONTROLS[folder.name][0],
                'Animation differs from wrist calibration control')
    weights = fitted_skin(skin, record)['attributes']['WEIGHTS_0']
    primitive, = document['meshes'][0]['primitives']
    accessor = document['accessors'][primitive['attributes']['WEIGHTS_0']]
    view = document['bufferViews'][accessor['bufferView']]
    start = view['byteOffset']
    end = start + view['byteLength']
    require(accessor == dict(bufferView=5, componentType=5126, count=len(weights), type='VEC4')
            and 'byteStride' not in view and binary[start:end] == skin['attributes']['WEIGHTS_0'].tobytes(),
            'Expected the original MPFB weight accessor')
    binary[start:end] = weights.tobytes()
    return dict(sha256=sha256(encoded(record) + b'\n').hexdigest(),
                weights_sha256=record['weights_sha256'], vertices=len(record['vertices']),
                control_sha256=CONTROLS[folder.name][0],
                parent_sha256=ATHLETE_SHA, public_ready=False)


def neighbors(triangles):
    """Return pairs of faces sharing a welded edge, including UV seams."""
    edges = {}
    for index, (a, b, c) in enumerate(triangles.T):
        for pair in ((a, b), (b, c), (c, a)):
            edges.setdefault(tuple(sorted(pair)), []).append(index)
    return np.array([pair for pair in edges.values() if len(pair) == 2], dtype=int).reshape(-1, 2).T


def objective(poses, edges, lengths, triangles, rest, mass, fraction,
              edge_band, area_floor, regularization, smoothness, bend_cost=0.):
    """Analytic gradient through linear blend skinning on welded positions.

    x transfers weight from the forearm to the wrist. z splits the remaining
    forearm mass between its two joints. No new influences or pose tracks.
    """
    base, wrist, forearm = poses
    u, v = edges
    a, b, c = triangles
    size = len(mass)

    def normals(points):
        return np.cross(points[..., b, :] - points[..., a, :], points[..., c, :] - points[..., a, :])

    # Penalize reversal relative to each *posed* face. Scale by bind area.
    original = normals(base)
    unit = original / np.linalg.norm(original, axis=2)[:, :, None]
    reference = unit / np.linalg.norm(normals(rest), axis=1)[None, :, None]
    if bend_cost:
        first, second = neighbors(triangles)
        cosine = np.einsum('ijk,ijk->ij', unit[:, first], unit[:, second])
        # A soft penalty on new creases, independent of the hard strain gates.
        threshold = np.clip(cosine, np.cos(np.radians(82)), np.cos(np.radians(33)))

    def accumulate(indices, values):
        return np.array([np.bincount(indices, col, minlength=size) for col in values])

    def edge_gradient(indices, gradient):
        return accumulate(indices, [np.einsum('ijk,ijk->j', gradient, field[:, indices])
                                    for field in (wrist, forearm)])

    def loss(vector):
        x, z = vector.reshape(2, -1)
        y = z * (mass - x) - fraction * x
        delta = wrist * x[None, :, None] + forearm * y[None, :, None]
        points = base + delta
        lines = points[:, v] - points[:, u]
        actual = np.linalg.norm(lines, axis=2)
        ratios = actual / lengths
        error = ratios - np.clip(ratios, *edge_band)
        smooth = (delta[:, v] - delta[:, u]) / lengths[None, :, None]
        value = (error**2).sum() + regularization * (vector @ vector) + smoothness * (smooth**2).sum()
        gradient = (lines * (2 * error / actual / lengths)[:, :, None]
                    + 2 * smoothness * smooth / lengths[None, :, None])
        partials = edge_gradient(v, gradient) - edge_gradient(u, gradient)

        def face_gradient(time, face, normal):
            for start, end, other in ((a, b, c), (b, c, a), (c, a, b)):
                index = start[face]
                gradient = np.cross(points[time, end[face]] - points[time, other[face]], normal)
                partials[:] += accumulate(index, [(gradient * field[time, index]).sum(axis=1)
                                                   for field in (wrist, forearm)])

        normal = normals(points)
        if bend_cost:
            magnitude = np.linalg.norm(normal, axis=2)
            unit = normal / magnitude[:, :, None]
            cos = np.einsum('ijk,ijk->ij', unit[:, first], unit[:, second])
            error = np.minimum(cos - threshold, 0.)
            value += bend_cost * (error**2).sum()
            time, pair = np.where(error < 0)
            for face, neighbor in ((first[pair], second[pair]), (second[pair], first[pair])):
                tangent = unit[time, neighbor] - cos[time, pair, None] * unit[time, face]
                derivative = 2 * bend_cost * error[time, pair] / magnitude[time, face]
                face_gradient(time, face, tangent * derivative[:, None])

        projected = np.einsum('ijk,ijk->ij', normal, reference)
        shortfall = np.minimum(projected - area_floor, 0.)
        value += (shortfall**2).sum()
        if shortfall.min() < 0:
            time, face = np.where(shortfall < 0)
            face_gradient(time, face, 2 * shortfall[time, face, None] * reference[time, face])
        result = np.r_[partials[0] - partials[1] * (z + fraction), partials[1] * (mass - x)]
        return value, result + 2 * regularization * vector

    return loss


def limits(hand, palm, wrist, mass, fraction, adjustable, transfer):
    """Keep original wrist, hand, palm and forearm membership on both sides."""
    low = -np.minimum(transfer, wrist)
    high = np.minimum(transfer, mass)
    for values, cut in ((hand, .02), (hand, .5), (hand, .98), (palm, .5)):
        low = np.maximum(low, np.where(values > cut, np.minimum(0, cut + .00005 - values), -transfer))
        high = np.minimum(high, np.where(values <= cut, np.maximum(0, cut - .00005 - values), transfer))
    low[~adjustable] = high[~adjustable] = 0.
    split = adjustable & (fraction > 0)
    minimum = np.where(split, np.maximum(-fraction, -.28), 0.)
    maximum = np.where(split, np.minimum(1 - fraction, .28), 0.)
    return list(zip(np.r_[low, minimum], np.r_[high, maximum], strict=True))


def fit_side(rig, clips, side):
    skin = rig.skin
    attributes = skin['attributes']
    triangles = skin['tri']
    mask = masks(skin, side)['wrist_boundary']
    # Include every touching edge and face. Fix the neighboring vertices.
    ring = np.unique(triangles[mask[triangles].any(axis=1)])
    edges, _, faces, _ = prepare_deformation(rig.bind.points, triangles, np.isin(np.arange(len(mask)), ring))
    edges = edges[mask[edges].any(axis=1)]
    faces = faces[mask[faces].any(axis=1)]
    points, first, inverse = np.unique(attributes['POSITION'][ring].astype(float), axis=0,
                                       return_index=True, return_inverse=True)
    ids = ring[first]
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        if not np.array_equal(attributes[key][ring], attributes[key][ids[inverse]]):
            raise ValueError('Split bind vertex already has conflicting weights')
    groups = np.full(len(mask), -1)
    groups[ring] = inverse
    u, v = np.unique(np.sort(groups[edges], axis=1), axis=0).T
    rest = rig.bind.points[ids]
    lengths = np.linalg.norm(rest[u] - rest[v], axis=1)
    wrist, far, near = [skin['names'].index(n + '.' + side) for n in ('wrist', 'lowerarm02', 'lowerarm01')]
    joints = attributes['JOINTS_0'][ids]
    weights = attributes['WEIGHTS_0'][ids].astype(float)

    def influence(prefixes):
        selected = np.array([n.endswith('.' + side) and n.startswith(prefixes) for n in skin['names']])
        return np.sum(weights * selected[joints], axis=1)

    proximal = (weights * (joints == near)).sum(axis=1)
    mass = proximal + (weights * (joints == far)).sum(axis=1)
    fraction = proximal / np.maximum(mass, 1e-8)
    direction = (joints == wrist).astype(float) - (joints == far)
    adjustable = mask[ids] & (np.abs(direction).sum(axis=1) == 2)
    subset = dict(skin, attributes={k: value[ids] for k, value in attributes.items()})
    coords = np.c_[points, np.ones(len(points))]

    def sample(clip, time):
        world = clip.world(time)
        matrices = np.array([world[i] for i in skin['joints']]) @ skin['ibm']
        return (posed_vertices(subset, world), coords @ (matrices[wrist] - matrices[far])[:3].T,
                coords @ (matrices[near] - matrices[far])[:3].T)

    def solve(samples, start, budget, transfer, *penalties):
        poses = tuple(map(np.array, zip(*samples, strict=True)))
        loss = objective(poses, (u, v), lengths, groups[faces].T, rest, mass, fraction, *penalties)
        bounds = limits(influence(('wrist.', 'finger', 'metacarpal')), influence(('wrist.', 'metacarpal')),
                        (weights * (joints == wrist)).sum(axis=1), mass, fraction, adjustable, transfer)
        result = minimize(loss, start, method='L-BFGS-B', jac=True, bounds=bounds,
                          options=dict(maxiter=budget, ftol=1e-10, gtol=1e-6))
        print(side, result.message, result.nit, result.fun, flush=True)
        if not np.isfinite(result.fun) or not (result.success or result.nit == budget):
            raise ValueError('Invalid wrist calibration')
        x, z = result.x.reshape(2, -1)
        y = z * (mass - x) - fraction * x
        new = weights + x[:, None] * direction + y[:, None] * ((joints == near).astype(float) - (joints == far))
        return np.maximum(0, new).astype('<f4')

    # Quantize between phases to the same precision as the real accessor.
    coarse = solve((sample(clip, i * clip.duration / 6) for clip in clips.values() for i in range(7)),
                   np.zeros(2 * len(ids)), 600, .27, (.535, 1.965), .165, .003, .00008).astype(float)
    poses = [sample(clip, i / FPS) for key, clip in clips.items() for i in CONTROLS[key][1]]
    refined = coarse
    for budget, bend_cost in ((450, 0.), (400, .00035)):
        start = refined.astype(float)
        x = ((start - weights) * (joints == wrist)).sum(axis=1)
        z = (start * (joints == near)).sum(axis=1) / np.maximum(mass - x, 1e-8) - fraction
        refined = solve(poses, np.r_[x, z], budget, .35, (.515, 1.98), .125, .0002, .000003, bend_cost)
    return ring, refined[inverse]


def thumb_transfer(skin, side):
    """Transfer between existing thumb and adjacent influences only."""
    attrs = skin['attributes']
    joints = attrs['JOINTS_0']
    weights = attrs['WEIGHTS_0']
    middle, palm, arm = [skin['names'].index(n + '.' + side)
                         for n in ('finger1-2', 'metacarpal1', 'lowerarm01')]
    into = (joints == middle) & (weights > 0)
    out = ((joints == palm) | (joints == arm)) & (weights > 0)
    both = into.any(axis=1) & (out.sum(axis=1) == 1)
    return (into.astype(float) - out) * both[:, None]


def refine_thumb(rig, skin, clips, side):
    """Keep the wrist study frozen. Fit a single thumb transfer to both animations."""
    attrs = skin['attributes']
    direction = thumb_transfer(skin, side)
    active = direction.any(axis=1)
    tri = skin['tri']
    faces = tri[active[tri].any(axis=1)]
    ring = np.unique(faces)
    points, first, inverse = np.unique(attrs['POSITION'][ring].astype(float), axis=0,
                                       return_index=True, return_inverse=True)
    ids = ring[first]
    for key in ('JOINTS_0', 'WEIGHTS_0'):
        require(np.array_equal(attrs[key][ring], attrs[key][ids[inverse]]), 'Inconsistent split vertices')
    groups = np.full(len(active), -1)
    groups[ring] = inverse
    edges, _, _, _ = prepare_deformation(rig.bind.points, faces, np.isin(np.arange(len(active)), ring))
    edges = edges[active[edges].any(axis=1)]
    u, v = np.unique(np.sort(groups[edges], axis=1), axis=0).T
    rest = rig.bind.points[ids]
    lengths = np.linalg.norm(rest[u] - rest[v], axis=1)
    weights = attrs['WEIGHTS_0'][ids].astype(float)
    transfer = direction[ids]
    joints = attrs['JOINTS_0'][ids]
    # x is added to the middle thumb joint. Keep every original mask,
    # including wrist membership where a small forearm weight survives.
    low = -np.minimum(.10, (weights * (transfer > 0)).sum(axis=1))
    high = np.minimum(.10, (weights * (transfer < 0)).sum(axis=1))
    for prefixes, cuts in [(('finger1-',), (.02, .5)), (('lowerarm',), (.02, .5)),
                           (('wrist.', 'metacarpal'), (.5,)), (('finger2-', 'metacarpal1.'), (.5,))]:
        mask = np.array([n.endswith('.' + side) and n.startswith(prefixes) for n in skin['names']])[joints]
        values = (mask * weights).sum(axis=1)
        slope = (mask * transfer).sum(axis=1)
        for cut in cuts:
            distance = np.maximum(0., abs(values - cut) - .00005)
            lower = (slope > 0) & (values > cut) | (slope < 0) & (values <= cut)
            upper = (slope < 0) & (values > cut) | (slope > 0) & (values <= cut)
            low[lower] = np.maximum(low[lower], -distance[lower])
            high[upper] = np.minimum(high[upper], distance[upper])
    coords = np.c_[points, np.ones(len(points))]

    def sample(clip, time):
        world = clip.world(time)
        matrices = np.array([world[i] for i in skin['joints']]) @ skin['ibm']
        displacements = np.einsum('nkij,nj->nki', matrices[joints], coords)[:, :, :3]
        return [(displacements * field[:, :, None]).sum(axis=1) for field in (weights, transfer)]

    base, delta = map(np.array, zip(*(sample(clip, i / FPS) for key, clip in clips.items()
                                      for i in CONTROLS[key][1]), strict=True))
    zero = np.zeros(len(ids))
    # Restrict the edit to endpoints outside the calibration band. All
    # neighbors remain in the strain and face measurements.
    ratios = np.linalg.norm(base[:, u] - base[:, v], axis=2) / lengths
    selected = ((ratios < .53) | (ratios > 1.95)).any(axis=0)
    fixed = ~np.isin(np.arange(len(ids)), np.r_[u[selected], v[selected]])
    low[fixed] = high[fixed] = 0.
    loss = objective((base, delta, np.zeros_like(base)), (u, v), lengths, groups[faces].T, rest,
                     zero, zero, (.53, 1.95), .20, .012, .001)

    def evaluate(x):
        value, grad = loss(np.r_[x, zero])
        return value, grad[:len(ids)]

    result = minimize(evaluate, zero, method='L-BFGS-B', jac=True, bounds=list(zip(low, high, strict=True)),
                      options=dict(maxiter=800, ftol=1e-11, gtol=1e-7))
    print(side, result.message, result.nit, result.fun, flush=True)
    require(result.success and np.isfinite(result.fun), 'Thumb calibration failed')
    fitted = (weights + transfer * result.x[:, None]).astype('<f4')
    return ring, fitted[inverse]


def calibrate(baseline, run, wrist=None):
    rig = CanonicalRig(*bind_body())
    clips = {}
    for key, (expected, _) in CONTROLS.items():
        path = directory(baseline) / key / 'diagnostic.glb'
        current = sha256(path.read_bytes()).hexdigest()
        require(current in (expected, LABELED_CONTROLS[key]), 'Unexpected wrist control bytes')
        doc, blob, _ = pinned_glb(path, current)
        preservation(body(doc, blob), rig.skin)
        clips[key] = Clip(doc, blob)
    original = rig.skin['attributes']['WEIGHTS_0']
    skin = rig.skin
    if wrist is not None:
        base = checked_fit(directory(wrist) / 'wrist-fit.json', next(iter(CONTROLS)))
        require(sha256(encoded(base) + b'\n').hexdigest() == FIT_SHA, 'Need the original wrist study')
        skin = fitted_skin(skin, base)
    weights = skin['attributes']['WEIGHTS_0'].copy()
    for side in 'LR':
        if wrist is None:
            ids, values = fit_side(rig, clips, side)
        else:
            ids, values = refine_thumb(rig, skin, clips, side)
        weights[ids] = values
    changed = np.flatnonzero((original != weights).any(axis=1))
    record = dict(schema='fms-wrist-fit/1', athlete_sha256=ATHLETE_SHA, controls=CONTROLS,
                  weights_sha256=sha256(weights.tobytes()).hexdigest(), public_ready=False,
                  vertices=changed.tolist(), weights=weights[changed].tolist())
    if wrist is not None:
        require(np.array_equal(weights[base['vertices']], skin['attributes']['WEIGHTS_0'][base['vertices']]),
                'Thumb fit changed a fitted wrist vertex')
        record.update(schema='fms-wrist-fit/2', base_fit_sha256=FIT_SHA)
    out = directory(run)
    out.mkdir(parents=True)
    write(out / 'wrist-fit.json', record)
    print(out, len(changed), record['weights_sha256'], sha256(encoded(record) + b'\n').hexdigest())
    checked_fit(out / 'wrist-fit.json', next(iter(CONTROLS)))
    fitted_skin(rig.skin, record)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('run')
    parser.add_argument('--refine-thumbs', metavar='WRIST_RUN', help='Freeze this wrist fit and calibrate thumb weights')
    args = parser.parse_args()
    calibrate(args.baseline, args.run, args.refine_thumbs)
