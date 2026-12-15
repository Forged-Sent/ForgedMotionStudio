"""Offline four-influence MPFB shoulder study. No Studio dispatch or approval.

Freeze both wrist-fitted animations. Redistribute joint mass on a welded
upper-body patch, then fit its decoded lengths on both actions together.
The optimizer does not consume the shared failing edge list.
"""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

from hand_capabilities_validate import Clip, body, masks, preservation
from hand_cycle_validate import prepare_deformation
from heatsy_gltf import save
from motion_clip_rig import ATHLETE_SHA, bind_body
from motion_clip_wrist_fit import THUMB_SHA, checked_fit, fitted_skin
from motion_clips import directory, encoded, pinned_glb, write
from squat_portable import json_record, require


CONTROLS = {
    'jumping-jack': '02339e913f6d5f3c344ecab82f44b771809b018f928ac5c8a4dfeabf1e08e624',
    'push-up': '2365ff2fe523dded0a4deea42198da579f269836893a935695101d07da204466',
}
INTERVALS = {'jumping-jack': 8, 'push-up': 4}
STEPS = 250
FIT_SHA = 'c5f5039a56070164322efe443c674f797aad9d3fb49d4303e5ac4e6a1e8c982b'


def control(folder):
    g, b, _ = pinned_glb(folder / 'diagnostic.glb', CONTROLS[folder.name])
    skin = body(g, b)
    wrist = checked_fit(folder / 'wrist-fit.json', folder.name)
    preservation(skin, fitted_skin(body(*bind_body()), wrist))
    return Clip(g, b), skin


def patch(skin):
    """Weld UV splits for fitting only. Leave the one-ring boundary fixed."""
    a = skin['attributes']
    pos, j, w = a['POSITION'].astype(float), a['JOINTS_0'], a['WEIGHTS_0']
    points, first, inverse = np.unique(pos, axis=0, return_index=True, return_inverse=True)
    require(all(np.array_equal(x[first[inverse]], x) for x in (j, w)), 'Split skin at UV seam')
    # These children have no independent rotation in the two frozen solves.
    # Group by rigid transport before selecting the four available slots.
    idx = skin['names'].index
    group = np.arange(len(skin['names']))
    for parent, children in (
        ('spine02', ('spine03', 'spine04', 'breast.R', 'breast.L')),
        ('neck01', ('neck02', 'neck03')), ('head', ('jaw',)),
        ('upperarm01.L', ('upperarm02.L',)), ('upperarm01.R', ('upperarm02.R',)),
    ):
        group[[idx(name) for name in children]] = idx(parent)
    ids = [idx(k) for k in ('spine01', 'spine02', 'neck01', 'head')]
    ids += [idx(k + '.' + side) for side in 'LR' for k in ('upperarm01', 'shoulder01', 'clavicle')]
    allowed = np.all(np.isin(group[j], ids) | (w == 0), axis=1)
    active = allowed[first] & (points[:, 1] > 1.18) & (points[:, 1] < 1.58)
    edges, *_ = prepare_deformation(pos, skin['tri'], np.ones(len(pos), bool))
    edges = np.unique(np.sort(inverse[edges], axis=1), axis=0)
    edges = edges[active[edges].any(axis=1)]
    local = np.unique(edges)
    rows = first[local]
    mass = np.array([((group[j[rows]] == k) * w[rows]).sum(axis=1, dtype=float) for k in ids]).T
    return rows, first[inverse], active[local], np.searchsorted(local, edges), np.array(ids), mass


def seed(points, active, edges, ids, mass):
    """Screened Laplacian on bind edges with a 10 mm length scale."""
    u, v = edges.T
    lengths = np.linalg.norm(points[v] - points[u], axis=1)
    conductance = (.01 / lengths)**2
    adjacency = coo_matrix((np.tile(conductance, 2), (np.r_[u, v], np.r_[v, u])),
                           shape=(len(points),) * 2).tocsc()
    system = diags(1 + np.ravel(adjacency.sum(axis=1)), format='csc') - adjacency
    rhs = mass[active] - system[active][:, ~active] @ mass[~active]
    field = spsolve(system[active][:, active], rhs)
    for start, sign in ((4, 1), (7, -1)):
        field[points[active, 0] * sign <= 0, start:start+3] = 0
    field[field < .001] = 0
    # The shoulder follows more than the clavicle, the chest less. Seed
    # between them to free a slot for the underarm transition.
    for start in (4, 7):
        field[:, 0] += field[:, start+2] * .5
        field[:, start+1] += field[:, start+2] * .5
        field[:, start+2] = 0
    indices = np.argsort(-field, axis=1)[:, :4]
    weights = np.take_along_axis(field, indices, axis=1)
    require(np.all(weights.sum(axis=1) > 0), 'Unbound shoulder row')
    return np.where(weights > 0, ids[indices], 0), weights / weights.sum(axis=1, keepdims=True)


def objective(field, initial, original, edges, lengths, active):
    """Differentiate normalized skin weights through positions and edge lengths."""
    u, v = edges.T
    center = np.einsum('tnkj,nk->tnj', field, initial)
    diff = field - center[:, :, None]
    count = len(initial)
    backward = coo_matrix((np.r_[-1 / lengths, 1 / lengths],
                           (np.r_[u, v], np.tile(np.arange(len(lengths)), 2))),
                          shape=(count, len(lengths))).tocsr()
    prior = np.linalg.norm(original[:, v] - original[:, u], axis=2) / lengths
    bad = (prior < .5) | (prior > 2)
    cost = np.where(bad, 1 + 7 * bad.mean(axis=0)**2, 6.)
    reference = (center[:, v] - center[:, u]) / lengths[None, :, None]
    # Precondition by lever arm and incident inverse lengths.
    scale = np.sqrt(np.mean(np.sum(diff**2, axis=3), axis=0) + .002**2)
    scale *= np.sqrt(np.asarray(backward.multiply(backward).sum(axis=1)))
    scale = np.maximum(scale, 1.)
    fixed = ~active[:, None] | (initial == 0)

    def decode(vector):
        raw = vector.reshape(initial.shape) / scale
        total = raw.sum(axis=1, keepdims=True)
        return raw / total, total

    def loss(vector):
        weights, total = decode(vector)
        points = center + np.einsum('tnkj,nk->tnj', diff, weights)
        vec = (points[:, v] - points[:, u]) / lengths[None, :, None]
        length = np.sqrt(np.einsum('tij,tij->ti', vec, vec) + 1e-14)
        # Interior training band. The original evaluator and all holdouts
        # still apply their exact independent gates to the written GLB.
        error = length - np.clip(length, .60, 1.78)
        change = vec - reference
        shift = points - original
        value = (cost * error**2 + .002 * (length - 1)**2).sum()
        value += .002 * np.sum(change**2) + 10 * np.sum(shift**2)
        grad = vec * ((cost * error + .002 * (length - 1)) / length)[:, :, None] + .002 * change
        grad = backward @ grad.transpose(1, 0, 2).reshape(len(lengths), -1)
        grad = grad.reshape(count, -1, 3).transpose(1, 0, 2) + 10 * shift
        grad = np.einsum('tnkj,tnj->nk', diff, grad)
        return value, (2 * (grad - (weights * grad).sum(axis=1, keepdims=True)) / total / scale).ravel()

    low = np.where(fixed, initial, initial * .05) * scale
    high = np.where(fixed, initial, 1.) * scale
    return loss, decode, (initial * scale).ravel(), list(zip(low.ravel(), high.ravel()))


def fit(skin, operators):
    rows, weld, active, edges, ids, mass = patch(skin)
    a = skin['attributes']
    points = a['POSITION'][rows].astype(float)
    j, w = a['JOINTS_0'].copy(), a['WEIGHTS_0'].copy()
    u, v = edges.T
    lengths = np.linalg.norm(points[v] - points[u], axis=1)
    x = np.c_[points, np.ones(len(points))]

    def transformed(indices):
        return np.einsum('tnij,nj->tni', operators[:, indices, :3], x)

    original = sum(transformed(j[rows, k]) * w[rows, k, None] for k in range(4))
    j[rows[active]], w[rows[active]] = seed(points, active, edges, ids, mass)
    field = np.stack([transformed(j[rows, k]) for k in range(4)], axis=2)
    loss, decode, start, bounds = objective(field, w[rows].astype(float), original, edges, lengths, active)
    result = minimize(loss, start, method='L-BFGS-B', jac=True, bounds=bounds,
                      options=dict(maxiter=STEPS, maxcor=8))
    require(np.isfinite(result.fun) and result.fun < loss(start)[0] and
            (result.success or result.nit == STEPS), 'Unusable shoulder fit')
    print(result.message, result.nit, loss(start)[0], result.fun, flush=True)
    w[rows[active]] = decode(result.x)[0][active]
    return j[weld], w[weld]


def calibrate(run):
    folder = directory(run)
    folder.mkdir(parents=True)
    operators = []
    for key, intervals in INTERVALS.items():
        clip, skin = control(directory('final-proof') / key)
        for time in np.linspace(0, clip.duration, intervals + 1):
            world = clip.world(time)
            operators.append(np.array([world[i] for i in skin['joints']]) @ skin['ibm'])
    joints, weights = fit(skin, np.stack(operators))
    before = skin['attributes']
    rows = np.flatnonzero(((joints != before['JOINTS_0']) | (weights != before['WEIGHTS_0'])).any(axis=1))
    record = dict(schema='fms-shoulder-fit/1', athlete_sha256=ATHLETE_SHA, wrist_sha256=THUMB_SHA,
                  controls=CONTROLS, intervals=INTERVALS, iterations=STEPS, public_ready=False,
                  joints_sha256=sha256(joints.tobytes()).hexdigest(), weights_sha256=sha256(weights.tobytes()).hexdigest(),
                  vertices=rows.tolist(), joints=joints[rows].tolist(), weights=weights[rows].tolist())
    write(folder / 'shoulder-fit.json', record)
    print(folder, len(rows), sha256(encoded(record) + b'\n').hexdigest(), flush=True)
    checked_shoulder(folder / 'shoulder-fit.json')


def checked_shoulder(path):
    with path.open('rb') as stream:
        raw = stream.read(2**20)
    require(len(raw) < 2**20 and sha256(raw).hexdigest() == FIT_SHA, 'Unregistered shoulder fit')
    return json_record(raw)


def shoulder_skin(skin, record):
    """Replay a pinned sparse edit, keeping seam copies and distal regions identical."""
    require(sha256(encoded(record) + b'\n').hexdigest() == FIT_SHA, 'Unregistered shoulder fit')
    attrs = dict(skin['attributes'])
    rows = np.array(record['vertices'])
    local, weld, active, *_ = patch(skin)
    require(np.isin(weld[rows], local[active]).all(), 'Edit outside upper-body patch')
    for name, key in (('JOINTS_0', 'joints'), ('WEIGHTS_0', 'weights')):
        current = attrs[name].copy()
        current[rows] = record[key]
        require(sha256(current.tobytes()).hexdigest() == record[key + '_sha256'] and
                np.array_equal(current[weld], current), 'Unexpected shoulder skin or open seam')
        attrs[name] = current
    result = dict(skin, attributes=attrs)
    for side in 'LR':
        before, after = masks(skin, side), masks(result, side)
        require(all(np.array_equal(before[k], after[k]) for k in before), 'Changed hand membership')
    return result


def check_parent(document, binary, folder, controls):
    """A later solve with the same name must not silently inherit a fit."""
    with TemporaryDirectory(dir=folder) as scratch:
        path = Path(scratch) / 'control.glb'
        save(path, document, binary)
        require(folder.name in controls and sha256(path.read_bytes()).hexdigest() == controls[folder.name],
                'Expected the exact fitted control')


def replace_skin(document, binary, skin, result):
    for name, slot, component in (('JOINTS_0', 4, 5121), ('WEIGHTS_0', 5, 5126)):
        original = skin['attributes'][name]
        view = document['bufferViews'][slot]
        start = view['byteOffset']
        end = start + view['byteLength']
        require(document['accessors'][slot] == dict(bufferView=slot, componentType=component,
                                                   count=len(original), type='VEC4') and
                'byteStride' not in view and binary[start:end] == original.tobytes(), 'Changed control accessor')
        if not np.array_equal(original, result['attributes'][name]):
            binary[start:end] = result['attributes'][name].tobytes()


def apply_shoulder(document, binary, skin, record, folder):
    check_parent(document, binary, folder, CONTROLS)
    result = shoulder_skin(skin, record)
    replace_skin(document, binary, skin, result)
    return dict(sha256=FIT_SHA, control_sha256=CONTROLS[folder.name], vertices=len(record['vertices']),
                joints_sha256=record['joints_sha256'], weights_sha256=record['weights_sha256'], public_ready=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    calibrate(parser.parse_args().run)
