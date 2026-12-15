"""Find a strict posterior-skin piercing over each interval of bisector strength."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from hand_capabilities_validate import Clip, body, load, posed_vertices, sha
from squat_contact_build import dump
from squat_knee_bisector import export, posterior_weights
from squat_knee_bound import bottom_witnesses, determinants, error_bounds, halves, margins
from squat_knee_support import ABDOMEN, ABDOMEN_SHA, source
from squat_pelvis_audit import ROOT
from squat_residuals import CONTROL


def segment_coefficients(points, displacement, faces, error):
    """Each signed barycentric numerator is cubic along an affine skin path."""
    stencils = []
    for left, right in ((0, 1), (1, 0)):
        for i in range(3):
            stencils.append(np.column_stack((faces[:, left, [i, (i+1) % 3]], faces[:, right])))
    ids = np.stack(stencils, axis=1).reshape(-1, 5)
    start, delta = points[ids], displacement[ids]
    tolerance = error_bounds(np.stack((start, start + delta)), error[ids])
    knots = np.linspace(0., 1., 4)
    basis = np.stack(((1-knots)**3, 3*knots*(1-knots)**2, 3*(1-knots)*knots**2, knots**3), axis=1)
    sampled = np.array([margins(determinants(start + strength * delta)) for strength in knots])
    coeff = np.linalg.solve(basis, sampled.reshape(4, -1)).reshape(sampled.shape)
    return coeff, tolerance


def cover_strengths(coefficients, tolerance, pairs, targets):
    leaves, unresolved = [], []

    def visit(values, cell, depth):
        # A Bézier polynomial lies in the convex hull of its coefficients.
        # All six strict margins must have the same nonzero sign throughout.
        low, high = values.min(axis=0), values.max(axis=0)
        margin = np.maximum((low - tolerance).min(1), (-high - tolerance).min(1))
        edge = int(margin.argmax())
        if margin[edge] > 0:
            pair, local_edge = divmod(edge, 6)
            leaves.append(dict(cell=cell, depth=depth, faces=pairs[pair].tolist(),
                               edge_face=local_edge // 3, edge_index=local_edge % 3,
                               lower_margin_m3=float(margin[edge]),
                               kind='retained_target' if pair < targets else 'incoming'))
        elif depth == 12:
            unresolved.append(dict(cell=cell, depth=depth))
        else:
            for half, block in enumerate(halves(values, 0)):
                visit(block, 2 * cell + half, depth + 1)

    visit(coefficients, 0, 0)
    if sum(2.**-row['depth'] for row in leaves + unresolved) != 1.:
        raise ValueError('The strength partition is incomplete')
    return leaves, unresolved


def certify(run, destination):
    if destination.exists():
        raise ValueError('Expected a fresh certificate path')
    source()
    model = run / ABDOMEN.name
    receipt = json.loads((run / 'provenance.json').read_bytes())
    if receipt['strength'] != 1. or receipt['glb_sha256'] != sha(model) or receipt['parent_sha256'] != ABDOMEN_SHA:
        raise ValueError('Expected the full-strength exported bisector and its receipt')
    with tempfile.TemporaryDirectory(prefix='bisector-bound-', dir=ROOT / 'work') as temp:
        repeated = Path(temp) / model.name
        export(ABDOMEN, repeated, 1.)
        if repeated.read_bytes() != model.read_bytes():
            raise ValueError('The endpoint does not reproduce from this material family')
    parent_doc, parent_bin = load(ABDOMEN)
    data = body(parent_doc, parent_bin)
    doc, binary = load(model)
    trial, clip = body(doc, binary), Clip(doc, binary)
    with np.load(CONTROL.parent / 'crossings/pairs.npz', allow_pickle=False) as archive:
        seconds = float(archive['seconds'][92])
    world = clip.world(seconds)
    start, end = (posed_vertices(case, world) for case in (data, trial))
    pairs, target_count, measured = bottom_witnesses(run, data, start)
    if measured != seconds:
        raise ValueError('Bottom timestamps differ')
    faces = data['tri'][pairs]
    _, weld = np.unique(data['attributes']['POSITION'], return_inverse=True, axis=0)
    if np.any(weld[faces[:, 0, :, None]] == weld[faces[:, 1, None, :]]):
        raise ValueError('Expected only disjoint welded faces')
    # Three weights are rounded to float32. At each strength each differs
    # from interpolation of the packed endpoint weights by at most two
    # absolute rounding errors (2^-23 on [0,1]). The pad covers double
    # arithmetic in the transfer, matrix product and evaluated positions.
    operators = np.asarray([world[j] for j in trial['joints']]) @ trial['ibm']
    homogeneous = np.c_[data['attributes']['POSITION'], np.ones(len(weld))]
    weights = trial['attributes']['WEIGHTS_0']
    slots = trial['attributes']['JOINTS_0']
    points = np.einsum('nsij,nj->nsi', operators[slots, :3], homogeneous)
    changed = (slots != data['attributes']['JOINTS_0']).any(1)
    error = np.full(len(weld), 1.e-11)
    error[changed] += np.linalg.norm(points[changed], axis=2).sum(1) * (2.**-23 + 1.e-14)
    if weights.max() > 1 or np.abs(operators).max() > 10 or np.abs(homogeneous).max() > 10:
        raise ValueError('Coordinate or weight range exceeds rounding assumptions')
    displacement = end - start
    tested = []
    for strength in np.linspace(0., 1., 17):
        joints, mass = posterior_weights(data, strength)
        packed = {**trial, 'attributes': {**trial['attributes'], 'JOINTS_0': joints, 'WEIGHTS_0': mass}}
        residual = np.linalg.norm(posed_vertices(packed, world) - (start + strength * displacement), axis=1)
        if np.any(residual > error):
            raise ValueError('Packed skin exceeds the affine interpolation bound')
        tested.append(float(residual.max()))
    coefficients, tolerance = segment_coefficients(start, displacement, faces, error)
    leaves, unresolved = cover_strengths(coefficients, tolerance, pairs, target_count)
    status = 'INCOMPLETE_BOUND' if unresolved else 'BOUNDED_FAMILY_REJECTED'
    dump(destination, dict(status=status, seconds=seconds, parent_sha256=ABDOMEN_SHA, glb_sha256=sha(model),
         builder_sha256=sha(Path(__file__).with_name('squat_knee_bisector.py')), verifier_sha256=sha(__file__),
         pair_evidence_sha256=sha(run / 'crossings/pairs.npz'), strength_domain=[0, 1],
         targets=pairs[:target_count].tolist(), endpoint_incoming=len(pairs)-target_count,
         rounding_bound_m=float(error.max()), worst_packed_residual_m=max(tested),
         closed_dyadic_cells=leaves, unresolved=unresolved,
         scope='This fixed bilateral bisector field. Each cell [cell, cell+1]/2^depth '
               'has a named retained or new noncoplanar proper crossing at depth.'))
    print(status, len(leaves), 'certified intervals,', len(unresolved), 'unresolved')
    return 1 if unresolved else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('fresh_report', type=Path)
    args = parser.parse_args()
    raise SystemExit(certify(args.run, args.fresh_report))
