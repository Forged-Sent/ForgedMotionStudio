"""Bound one welded posed-space elbow target against entering surfaces and inherited gates."""

import argparse
from pathlib import Path
import shutil

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, eye, hstack, kron, vstack
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path
from hand_contact_alignment import case_data
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_calibration import measure
from hand_elbow_diagnostics import crossing_flags
from hand_elbow_field import crossing_depth
from hand_elbow_surface import DEFAULT, PRIOR, SurfaceField, as_set, candidate_pairs, read, unit_normals
from hand_elbow_surface_trial import hits
from hand_elbow_surface_weights import nearest_axis
from hand_elbow_weights import separating_axes
from hand_grip_transport import deformation_witnesses
from hand_index_feasibility import write_json

JOINT_SHA = '10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92'
ROW_SHA = '51404caabdd4b082d7769f236c6b2060b9569ab7ab994c14359460f8e3b0fdf9'
# Engineering guard on additional fold angle along each changed welded edge.
MAX_FOLD_INCREASE_DEG = 10.


def identities(before, after):
    before, after = as_set(before), as_set(after)
    return dict(entered=sorted(after-before), persisted=sorted(before&after), cleared=sorted(before-after))


def held_gate(raw, geometry, local, grip_identical, weld_error_m, fold_increase_deg):
    return bool(not len(raw) and geometry['full_pass'] and geometry['swivel_boundary']['passed']
                and local['passed'] and grip_identical and weld_error_m == 0.
                and fold_increase_deg <= MAX_FOLD_INCREASE_DEG)


def support_box(weld, tri, crossings):
    """Independent XYZ in mm per weld. Smoothstep envelope reaches zero at ring five."""
    wt = weld[tri]
    reached = np.unique(wt[crossings])
    radius = np.zeros(weld.max()+1)
    for ring in range(5):
        t = 1-ring/5
        radius[reached] = np.maximum(radius[reached], 4*t*t*(3-2*t))
        reached = np.unique(wt[np.isin(wt, reached).any(axis=1)])
    return radius


def jacobian(index, vertices, vectors, columns):
    """Scalar inequality gradients for displacements of the named GLB corners."""
    slots = index[vertices]
    row, corner = np.where(slots >= 0)
    axes = np.arange(3)
    return coo_matrix((vectors[row, corner].ravel(),
                       (np.repeat(row, 3), (3*slots[row, corner, None]+axes).ravel())),
                      shape=(len(vertices), columns)).tocsr()


def crease_planes(s, p, pairs, raw, degrees):
    a, b = (p[s.tri[pairs[:, i]]] for i in (0, 1))
    gap, axes = separating_axes(a, b)
    flat = (~raw) & (gap < 1e-9)
    if flat.any():
        axes[flat] = nearest_axis(a[flat], b[flat])
    # Retain the previous experiment's side-of-sheet choice on the frozen
    # combined skin, rotated into the joint hold. Project actual joint corners.
    ordered, directions = s.field.planes(pairs[raw])
    normals = Rotation.from_rotvec(np.deg2rad(degrees)*s.axis).apply(directions)
    by_pair = dict(zip(map(tuple, ordered), normals))
    for i in np.flatnonzero(raw):
        axes[i] = by_pair.get(tuple(pairs[i]), axes[i])
    return axes


def pair_constraints(s, p, radius, index, columns, row):
    """All nine corner inequalities on a sheet-separating plane for every reachable pair."""
    extent = np.repeat(radius[:, None]/1000, 3, axis=1)
    pairs = candidate_pairs(p, s.tri, s.weld, extent+1e-9, extent+1e-9,
                            (radius > 0)[s.tri], np.zeros(len(s.tri), bool))
    raw, _ = crossing_flags(p, s.tri, pairs)
    if as_set(pairs[raw]) != as_set(row['expanded']['raw']):
        raise ValueError('Sweep does not reproduce the checkpoint')
    axes = crease_planes(s, p, pairs, raw, row['detail']['degrees'])
    if not np.allclose(np.linalg.norm(axes, axis=1), 1):
        raise ValueError('Undefined plane direction')
    left, right = [s.tri[pairs[:, i]] for i in (0, 1)]
    l, r = np.broadcast_arrays(left[:, :, None], right[:, None, :])
    gap = np.einsum('nijk,nk->nij', p[r]-p[l], axes)*1000
    worst = gap.min(axis=(1, 2))
    if (worst[~raw] < -1e-6).any():
        raise ValueError('A separated pair has no supporting plane')
    # A disjoint pair must retain a positive fraction of its initial plane gap.
    # Only the already-piercing pairs participate in the diagnostic progress variable.
    base = np.where(raw, worst, np.minimum(.12, .5*worst))
    gain = np.where(raw, .12-worst, 0.)
    reach = (radius[l]+radius[r])*np.abs(axes).sum(axis=1)[:, None, None]
    keep = gap-reach < (base+gain)[:, None, None]+1e-8
    i, j, k = np.where(keep)
    vertices = np.column_stack((l[i, j, k], r[i, j, k]))
    matrix = jacobian(index, vertices, np.stack((axes[i], -axes[i]), axis=1), columns)
    return pairs, matrix, gap[i, j, k]-base[i], gain[i], np.column_stack((i, j, k))


def geometry_constraints(prepared, p, index, columns):
    edges, lengths, faces, areas = prepared
    a, b = p[edges].transpose(1, 0, 2)
    diff = b-a
    size = np.linalg.norm(diff, axis=1)
    n = diff/size[:, None]
    edge = jacobian(index, edges, np.stack((-n, n), axis=1), columns)
    t = p[faces]
    normal = unit_normals(t)
    area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2
    valid = areas > 1e-12
    scale = np.sqrt(areas[valid])
    grad = np.stack([np.cross(t[:, (i+1)%3]-t[:, (i+2)%3], normal)*.5
                     for i in range(3)], axis=1)
    area_rows = jacobian(index, faces[valid], grad[valid]/scale[:, None, None], columns)
    # These are generator tangents. Exact nonlinear lengths, areas and normals
    # decide whether any generated raw array can be retained.
    return (vstack((-edge, edge, -area_rows)),
            1000*np.r_[size-.5*lengths, 2*lengths-size, (area[valid]-.1*areas[valid])/scale])


def smoothness(weld, tri, index, p, columns):
    """One-ring displacement Laplacian, including the pinned collar."""
    edges = np.concatenate([tri[:, [i, (i+1)%3]] for i in range(3)])
    order = np.argsort(weld[edges], axis=1)
    edges = np.take_along_axis(edges, order, axis=1)
    _, first = np.unique(weld[edges], axis=0, return_index=True)
    edges = edges[first]
    a, b = np.vstack((edges, edges[:, ::-1])).T
    ids, inv = np.unique(weld[a], return_inverse=True)
    deg = np.bincount(inv)
    scale = np.bincount(inv, weights=1000*np.linalg.norm(p[a]-p[b], axis=1))/deg
    valid = scale[inv] > 1e-9
    weights = 1/(deg[inv[valid]]*scale[inv[valid]])
    rows = np.tile(inv[valid], 2)
    cols = np.r_[index[a[valid]], index[b[valid]]]
    keep = cols >= 0
    lap = coo_matrix((np.r_[weights, -weights][keep], (rows[keep], cols[keep])),
                     shape=(len(ids), columns//3)).tocsr()
    return kron(lap, eye(3), format='csr')


def fit(s, case, row, radius):
    p = case['posed']
    mobile = np.flatnonzero(radius)
    lookup = np.full(len(radius), -1)
    lookup[mobile] = np.arange(len(mobile))
    index = lookup[s.weld]
    columns = 3*len(mobile)
    unit_radius = radius[s.weld]
    pairs, plane, prhs, gain, corner_rows = pair_constraints(s, p, unit_radius, index, columns, row)
    incident = s.tri[(index[s.tri] >= 0).any(axis=1)]
    prepared = prepare_deformation(case['data']['attributes']['POSITION'], incident, np.ones(len(p), bool))
    geom, grhs = geometry_constraints(prepared, p, index, columns)
    lap = smoothness(s.weld, s.tri, index, p, columns)
    # Lexicographic: maximize common clearance progress, then minimize maximum
    # normalized curvature of the displacement at the attained clearance.
    matrix = vstack((hstack((plane, gain[:, None], np.zeros((len(prhs), 1)))),
                     hstack((geom, coo_matrix((len(grhs), 2)))),
                     hstack((lap, coo_matrix((lap.shape[0], 1)), -np.ones((lap.shape[0], 1)))),
                     hstack((-lap, coo_matrix((lap.shape[0], 1)), -np.ones((lap.shape[0], 1)))))).tocsr()
    bounds = [(-v, v) for v in radius[mobile].repeat(3)] + [(0., 1.), (0., .15)]
    rhs = np.r_[prhs, grhs, np.zeros(2*lap.shape[0])]
    goal = np.zeros(columns+2)
    goal[-2] = -1
    result = linprog(goal, A_ub=matrix, b_ub=rhs, bounds=bounds, method='highs')
    if not result.success:
        raise ValueError(result.message)
    progress = result.x[-2]
    # Preserve the dual of the maximum-progress stage. Its upper bound applies
    # only to this plane choice, support and tangent model, not arbitrary elbows.
    prices = result.ineqlin.marginals
    lower, upper = np.asarray(bounds).T
    dual_bound = -(rhs @ prices + lower @ result.lower.marginals + upper @ result.upper.marginals)
    if abs(dual_bound-progress) > 1e-6:
        raise ValueError('Primal/dual progress mismatch')
    strongest = np.flatnonzero(abs(prices[:len(prhs)]) > 1e-8)
    strongest = strongest[np.argsort(prices[strongest], kind='stable')[:12]]
    limiting = []
    for k in strongest:
        pair_id, left_corner, right_corner = corner_rows[k]
        limiting.append(dict(faces=pairs[pair_id].tolist(), corners=[int(left_corner), int(right_corner)],
                             preexisting_crossing=bool(gain[k] > 0), progress_per_mm=float(-prices[k])))
    bounds[-2] = (progress, progress)
    goal[-2:] = [0, 1]
    result = linprog(goal, A_ub=matrix, b_ub=rhs, bounds=bounds, method='highs')
    if not result.success:
        raise ValueError(result.message)
    delta = np.zeros((len(radius), 3))
    delta[mobile] = result.x[:columns].reshape(-1, 3)/1000
    return delta[s.weld], pairs, prepared, dict(movable_welds=len(mobile), swept_pairs=len(pairs),
        reachable_corner_rows=len(corner_rows), progress=float(progress), dual_bound=float(dual_bound),
        price_ranked_plane_rows=limiting, laplacian=float(result.x[-1]),
        strict_plane_target_mm=.12, max_component_mm=4, taper_zero_ring=5)


def fold_edges(s, moved):
    """All two-face welded edges touching a changed face, including the fixed collar."""
    wt = s.weld[s.tri]
    edges = np.vstack([np.sort(wt[:, [i, (i+1)%3]], axis=1) for i in range(3)])
    face = np.tile(np.arange(len(wt)), 3)
    order = np.lexsort(edges.T)
    edges, face = edges[order], face[order]
    _, first, counts = np.unique(edges, axis=0, return_index=True, return_counts=True)
    ix = first[counts == 2]
    pair = np.column_stack((face[ix], face[ix+1]))
    active = moved[s.tri].any(axis=1)
    return pair[active[pair].any(axis=1)]


def fold_angles(p, tri, pairs):
    a, b = (unit_normals(p[tri[pairs[:, i]]]) for i in (0, 1))
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), (a*b).sum(axis=1)))


def run(run_name):
    folder = output_path(run_name)
    folder.mkdir()
    source = output_path(DEFAULT)
    if digest(source/'joint.glb') != JOINT_SHA or digest(source/'joint-measurement.json') != ROW_SHA:
        raise ValueError('Joint hold or measurement changed')
    case, row = case_data(source/'joint.glb'), read(source/'joint-measurement.json')
    shutil.copyfile(source/'ATTRIBUTION.md', folder/'ATTRIBUTION.md')
    shutil.copytree(source/'licenses', folder/'licenses')
    s = SurfaceField()
    p = case['posed']
    raw = np.asarray(row['expanded']['raw'])
    radius = support_box(s.weld, s.tri, raw)
    delta, pairs, prepared, fit_info = fit(s, case, row, radius)
    moved = radius[s.weld] > 0
    hinges = fold_edges(s, moved)
    old_angles = fold_angles(p, s.tri, hinges)
    wider = row['boundary_witnesses']
    failures = np.array(wider['compressed']+wider['stretched'])
    locked = failures[~moved[failures].any(axis=1)]
    print('Pinned failing wider edges:', len(locked), 'Local LP:', fit_info, flush=True)
    # Bounded line search along one fitted displacement, with no refits.
    steps = []
    selected = None
    for fraction in (1., .75, .5, .25, .125, 0.):
        q = p+fraction*delta
        r, d = hits(q, s.tri, pairs)
        local = measure_deformation(q, prepared)
        increase = fold_angles(q, s.tri, hinges)-old_angles
        witness = int(np.argmax(increase))
        entry = identities(raw, r)['entered']
        deep_entry = identities(row['expanded']['margin'], d)['entered']
        steps.append(dict(fraction=fraction, raw=len(r), qualified=len(d), entered=entry,
            worst_straddle_mm=float(1000*crossing_depth(q, s.tri, r).max(initial=0)),
            entered_qualified=deep_entry, local=local, max_fold_increase_deg=float(increase[witness]),
            fold_face_pair=hinges[witness].tolist()))
        if not entry and not deep_entry and local['passed'] and increase[witness] <= MAX_FOLD_INCREASE_DEG:
            if selected is None or (len(r),len(d)) < selected[0]:
                selected = ((len(r),len(d)),fraction,q,r,d)
    if selected is None:
        raise ValueError('No locally strain- and ridge-admissible diagnostic')
    _, fraction, q, r, d = selected
    # Rebuild broad phase, including formerly rigid faces now moving independently.
    zero = np.full_like(q, 1e-8)
    endpoint = candidate_pairs(q, s.tri, s.weld, zero, zero, moved[s.tri], np.zeros(len(s.tri), bool))
    all_pairs = np.array(sorted(as_set(endpoint)|as_set(s.pairs)|s.main|s.extra))
    actual, qualified = hits(q, s.tri, all_pairs)
    if as_set(actual) != as_set(r) or as_set(qualified) != as_set(d):
        raise ValueError('Independent endpoint disagrees with swept support')
    exact = measure(s.study, {**case, 'posed':q}, read(PRIOR/'diagnosis.json'))
    fixed_ids = np.unique(np.concatenate(list(s.study.contact_ids.values())))
    grip_same = (np.array_equal(p[fixed_ids], q[fixed_ids]) and all(
        c['patch_faces'] == row['geometry']['grip']['contacts'][k]['patch_faces']
        for k, c in exact['grip']['contacts'].items()))
    if not grip_same or not exact['grip_pass']:
        raise ValueError('Contact or attachment failed')
    witness = deformation_witnesses(q, s.boundary)
    fold_delta = fold_angles(q, s.tri, hinges)-old_angles
    _, first, group = np.unique(s.weld, return_index=True, return_inverse=True)
    seam_error = float(np.linalg.norm((q-q[first[group]])[moved], axis=1).max())
    local = measure_deformation(q, prepared)
    path = folder/'raw-world-m.npy'
    with path.open('xb') as f:
        np.save(f, q, allow_pickle=False)
    result = dict(source_sha256=JOINT_SHA, measurement_sha256=ROW_SHA, raw_world_sha256=digest(path),
        fit=fit_info, steps=steps, fraction=fraction, pinned_failing_wider_edges=locked.tolist(),
        raw_changes=identities(raw, actual), margin_changes=identities(row['expanded']['margin'], qualified),
        worst_straddle_mm=float(crossing_depth(q, s.tri, actual).max(initial=0)*1000),
        max_displacement_mm=float(np.linalg.norm(q-p, axis=1).max()*1000),
        script_sha256=digest(Path(__file__)), moved_vertex_count=int(np.any(q != p, axis=1).sum()),
        max_mobile_weld_seam_m=seam_error, historical_swivel_swept_pairs=len(s.pairs),
        independently_rebuilt_endpoint_pairs=len(all_pairs), torso_raw=int(s.torso_face[actual].any(axis=1).sum()),
        hinges=len(hinges), fold_limit_deg=MAX_FOLD_INCREASE_DEG, fold_increase_deg=float(fold_delta.max()),
        local=local,
        grip_identical=grip_same, wrist_frame_changed=False, equipment_frame_changed=False,
        wider_witnesses=witness, geometry=exact,
        raw_gate_pass=held_gate(actual, exact, local, grip_same, seam_error, fold_delta.max()))
    write_json(folder/'reference.json', result)
    print('Selected fraction:', fraction, 'remaining raw:', len(actual), 'held gate:', result['raw_gate_pass'])
    return result['raw_gate_pass']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='elbow-held-reference')
    raise SystemExit(0 if run(parser.parse_args().run) else 2)
