"""Measure fixed-distal pose and skin support on the sealed MPFB held fixture."""

from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from hand_capabilities import digest, output_path, unit
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_held_reference import JOINT_SHA, ROW_SHA
from hand_elbow_surface import read


CHECKPOINT = output_path('elbow-held-checkpoint-reviewed')
WITNESS_SHA = 'c5ab58ffb1cb042188cdef10242042b0dd3ceabc469d7bbc56227b1a1188daf8'
CHAIN = ('clavicle.L', 'shoulder01.L', 'upperarm01.L', 'upperarm02.L',
         'lowerarm01.L', 'lowerarm02.L')
ROTATIONS = (*CHAIN, 'breast.L')
WEIGHT_BIASES = (*CHAIN[:-1], 'breast.L', 'spine01', 'spine02', 'neck01', 'neck02')


def load_checkpoint():
    for filename, expected in [('joint.glb', JOINT_SHA), ('joint-measurement.json', ROW_SHA),
                               ('witnesses.json', WITNESS_SHA)]:
        if digest(CHECKPOINT / filename) != expected:
            raise ValueError(f'Changed checkpoint input {filename}')
    return (case_data(CHECKPOINT / 'joint.glb'), read(CHECKPOINT / 'joint-measurement.json'),
            read(CHECKPOINT / 'witnesses.json'))


def fixed_distal_support(case, witnesses):
    """One necessary-condition tangent LP, with six actual distal-frame constraints."""
    p = case['posed']
    data = case['data']
    attrs = data['attributes']
    world = case['world']
    lookup = case['clip'].by_name
    edges = np.array([r['vertices'] for r in witnesses['wider_failing_edges']])
    crease = witnesses['crease_pairs']
    corners = np.array([r['corners'] for r in crease])
    ids = np.unique(np.r_[edges.ravel(), corners.ravel()])
    names = data['names']
    slots = attrs['JOINTS_0'][ids].astype(int)
    weights = attrs['WEIGHTS_0'][ids].astype(float)
    x = static_morphed_body(case['g'], case['b'], data)['attributes']['POSITION'][ids]
    operators = np.array([world[i] for i in data['joints']]) @ data['ibm']
    per_bone = np.einsum('nsij,nj->nsi', operators[slots, :3], np.c_[x, np.ones(len(x))])
    np.testing.assert_allclose((weights[..., None]*per_bone).sum(axis=1), p[ids], atol=2e-12, rtol=0)
    linear = np.einsum('ns,nsij->nij', weights, operators[slots, :3, :3])
    i, j = np.searchsorted(ids, edges).T
    # Product difference for affine LBS at the edge midpoint.
    shared = np.einsum('nij,nj->ni', (linear[i]+linear[j])/2, x[j]-x[i])
    edge_vector = p[edges[:, 1]]-p[edges[:, 0]]
    gradient = edge_vector-shared
    distances = np.linalg.norm(per_bone[:, :, None]-per_bone[:, None, :], axis=3)
    present = weights > 0
    diameter = np.where(present[:, :, None] & present[:, None, :], distances, 0).max(axis=(1, 2))
    edge_rows = []
    for k, original in enumerate(witnesses['wider_failing_edges']):
        # Redistributing at most 0.12 total mass among the same live slots.
        cap = .12*(diameter[i[k]]+diameter[j[k]])
        edge_rows.append(dict(**original, shared_operator_vector_m=shared[k].tolist(),
                              weight_gradient_vector_m=gradient[k].tolist(),
                              active_slot_travel_bound_m=float(cap),
                              outside_weight_travel=bool(cap < original['minimum_total_endpoint_travel_m'])))

    axes = np.eye(3)
    pivot = world[lookup[CHAIN[-1]]][:3, 3]
    jac = np.zeros((len(ids), 3, 3*len(ROTATIONS)+len(WEIGHT_BIASES)))
    lock = np.zeros((6, jac.shape[-1]))
    finite_modes = []
    for k, name in enumerate(ROTATIONS):
        node = lookup[name]
        descendants = {node}
        todo = [node]
        while todo:
            children = case['g']['nodes'][todo.pop()].get('children', [])
            descendants.update(children)
            todo.extend(children)
        offset = world[node][:3, 3]
        active = np.isin(np.array(data['joints'])[slots], list(descendants))
        radial = ((per_bone-offset)*(weights*active)[..., None]).sum(axis=1)
        block = slice(3*k, 3*k+3)
        jac[:, :, block] = np.cross(axes, radial[:, None, :]).transpose(0, 2, 1)
        if name in CHAIN:
            lock[:3, block] = np.cross(axes, pivot-offset).T
            lock[3:, block] = axes
        if name in CHAIN[:-1]:
            # Finite exact mechanism: co-rotate the subchain about this chord,
            # counterrotate the distal frame. No Cartesian end-effector translation.
            axis = unit(pivot-offset)
            tip = world[lookup['lowerarm01.L']][:3, 3]-offset
            finite_modes.append(dict(root=name, end=CHAIN[-1], axis_world=axis.tolist(),
                                     pivot_world_m=offset.tolist(),
                                     elbow_travel_at_6deg_mm=float(2000*np.sin(np.deg2rad(3))*
                                                                  np.linalg.norm(np.cross(axis, tip)))))
    jac[:, :, :3*len(ROTATIONS)] *= np.deg2rad(6)
    lock *= np.deg2rad(6)
    for k, name in enumerate(WEIGHT_BIASES, 3*len(ROTATIONS)):
        w = weights*(slots == names.index(name))
        centered = per_bone-p[ids, None]/weights.sum(axis=1)[:, None, None]
        jac[:, :, k] = np.log(1.5)*(w[..., None]*centered).sum(axis=1)
    # Maximize a shared fraction of all signed length and nine-corner gap deficits.
    # This optimistic LP omits neighbor inequalities, nonlinearities and angle coupling.
    direction = edge_vector/np.linalg.norm(edge_vector, axis=1)[:, None]
    sign = np.array([1 if r['violation']=='compressed' else -1 for r in edge_rows])
    length_rate = sign[:, None]*np.einsum('ni,nij->nj', direction, jac[j]-jac[i])
    need = np.array([r['minimum_total_endpoint_travel_m'] for r in edge_rows])
    length_rows = np.column_stack((-1000*length_rate, 1000*need))
    faces = np.searchsorted(ids, corners)
    left, right = faces[:, 0, :, None], faces[:, 1, None, :]
    normal = np.array([r['nearest_world_axis'] for r in crease])
    gap = np.einsum('nijk,nk->nij', p[ids[right]]-p[ids[left]], normal)
    gap_rate = np.einsum('nijkd,nk->nijd', jac[right]-jac[left], normal)
    worst = gap.min(axis=(1, 2))
    gain = np.broadcast_to((.00012-worst)[:, None, None], gap.shape)
    crease_rows = np.column_stack((-1000*gap_rate.reshape(-1, jac.shape[-1]), 1000*gain.ravel()))
    inequalities = np.vstack((length_rows, crease_rows))
    rhs = np.r_[np.zeros(len(edges)), 1000*(gap-worst[:, None, None]).ravel()]
    progress = {}
    for label, sel in [('wider', slice(0, len(edges))), ('crease', slice(len(edges), None)),
                       ('both', slice(None))]:
        result = linprog(np.r_[np.zeros(jac.shape[-1]), -1.], A_ub=inequalities[sel], b_ub=rhs[sel],
                         A_eq=np.column_stack((lock, np.zeros(6))), b_eq=np.zeros(6),
                         bounds=[(-1., 1.)]*jac.shape[-1]+[(0., 1.)], method='highs')
        if not result.success:
            raise ValueError(result.message)
        progress[label] = float(result.x[-1])
    return dict(script_sha256=digest(Path(__file__)), finite_distal_chords=finite_modes,
                fixed_frame=CHAIN[-1], distal_constraint_rank=int(np.linalg.matrix_rank(lock)),
                arm_rotation_nullity=3*len(CHAIN)-int(np.linalg.matrix_rank(lock)),
                rotations=ROTATIONS, regional_log_weight_biases=WEIGHT_BIASES,
                tangent_common_progress=progress, wider_edges=edge_rows)
