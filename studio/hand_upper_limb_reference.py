"""One bounded, welded gradient-domain reference from the shoulder girdle to the elbow."""

import argparse
from pathlib import Path
import platform
import shutil

import numpy as np
import scipy
from scipy.optimize import minimize
from scipy.sparse import coo_matrix

from hand_capabilities import digest, output_path
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_calibration import descendants, measure
from hand_elbow_held_diagnose import ring_distances
from hand_elbow_held_reference import (crease_planes, fold_angles, fold_edges, held_gate,
                                       identities, jacobian)
from hand_elbow_surface import PRIOR, SurfaceField, as_set, candidate_pairs, paired_gaps, read, unit_normals
from hand_elbow_surface_trial import hits
from hand_grip_transport import deformation_witnesses
from hand_index_feasibility import write_json
from hand_upper_limb_support import (CHAIN, CHECKPOINT, JOINT_SHA, ROW_SHA, WITNESS_SHA,
                                     fixed_distal_support, load_checkpoint)


def support(s, case, witnesses):
    attrs = case['data']['attributes']
    slots = attrs['JOINTS_0']
    weights = attrs['WEIGHTS_0']
    names = case['data']['names']
    upper = np.isin(slots, [names.index(n) for n in CHAIN[2:5]])
    seeds = np.r_[np.flatnonzero((weights*upper).sum(axis=1) >= .5),
                  [v['id'] for v in witnesses['vertices']]]
    rings = ring_distances(s.weld[s.tri], np.unique(s.weld[seeds]))
    # All seam copies share a displacement and a pin, including the distal collar.
    distal_nodes = descendants(s.study, CHAIN[-1])
    nodes = np.array(case['data']['joints'])[slots]
    distal = ((weights > 0) & np.isin(nodes, list(distal_nodes))).any(axis=1)
    taper = np.clip((12-rings)/6, 0, 1)
    radius = 18*taper*taper*(3-2*taper)  # millimetres per component
    radius[s.weld[distal]] = 0
    mobile = np.flatnonzero(radius)
    index = np.full(len(radius), -1)
    index[mobile] = np.arange(len(mobile))
    return index[s.weld], radius[mobile], distal


def probe_pairs(s, p, mobile, padding):
    extent = np.full_like(p, padding/2+1e-9)
    pairs = candidate_pairs(p, s.tri, s.weld, extent, extent, mobile[s.tri],
                            np.zeros(len(s.tri), dtype=bool))
    return np.array(sorted(as_set(pairs) | as_set(s.pairs)), dtype=int)


def interval_crossings(p, tri, pairs):
    """Independent proper intersection witness: overlap along the two planes' line."""
    found = []
    for start in range(0, len(pairs), 4096):
        batch = pairs[start:start+4096]
        a, b = (p[tri[batch[:, k]]] for k in (0, 1))
        na, nb = unit_normals(a), unit_normals(b)
        line = np.cross(na, nb)
        length = np.linalg.norm(line, axis=1)
        line /= np.maximum(length, 1e-30)[:, None]
        lo = np.full(len(batch), -np.inf)
        hi = np.full(len(batch), np.inf)
        valid = length > 1e-10
        for t, q, normal in ((a, b, nb), (b, a, na)):
            d = np.einsum('nvc,nc->nv', t-q[:, :1], normal)
            valid &= (d.min(axis=1) < -1e-10) & (d.max(axis=1) > 1e-10)
            end = np.roll(d, -1, axis=1)
            u = np.divide(d, d-end, out=np.zeros_like(d), where=d!=end)
            cut = t + u[..., None]*(np.roll(t, -1, axis=1)-t)
            projected = np.einsum('nvc,nc->nv', cut-a[:, :1], line)
            on_edge = (d*end <= 0) & (d != end)
            lo = np.maximum(lo, np.where(on_edge, projected, np.inf).min(axis=1))
            hi = np.minimum(hi, np.where(on_edge, projected, -np.inf).max(axis=1))
        found.extend(batch[valid & (hi-lo > 1e-10)].tolist())
    return found


def reference_edges(bind, held, faces, index, size):
    """Project each held triangle's differential to its closest proper bind isometry."""
    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    rest = 1000*(bind[b]-bind[a]).reshape(-1, 3, 3)
    now = 1000*(held[b]-held[a]).reshape(-1, 3, 3)
    u, _, vh = np.linalg.svd(rest.transpose(0, 2, 1) @ now)
    u[:, :, -1] *= np.sign(np.linalg.det(u @ vh))[:, None]
    target = (rest @ (u @ vh) - now).reshape(-1, 3)
    scale = 1/np.sqrt(np.maximum(.5, np.linalg.norm(rest.reshape(-1, 3), axis=1)))
    cols = index[np.column_stack((a, b))]
    row, side = np.where(cols >= 0)
    values = scale[row]*np.where(side == 0, -1., 1.)
    matrix = coo_matrix((values, (row, cols[row, side])), shape=(len(a), size)).tocsr()
    return matrix, target*scale[:, None]


def fit(s, case, row, index, radius, pairs, raw, gaps):
    p = case['posed']
    faces = s.tri[(index[s.tri] >= 0).any(axis=1)]
    material, target = reference_edges(case['data']['attributes']['POSITION'].astype(float),
                                       p, faces, index, len(radius))
    # Include both sheets of nearby disjoint triangles. Plane inequalities are
    # a generator penalty; fresh endpoint triangle tests establish the verdict.
    selected = (gaps < .00075) & (index[s.tri[pairs]] >= 0).any(axis=(1, 2))
    pairs, raw = pairs[selected], raw[selected]
    axes = crease_planes(s, p, pairs, raw, row['detail']['degrees'])
    a, b = np.broadcast_arrays(s.tri[pairs[:, 0], :, None], s.tri[pairs[:, 1], None, :])
    gap = 1000*np.einsum('nijk,nk->nij', p[b]-p[a], axes)
    lowest = gap.min(axis=(1, 2))
    floor = np.where(raw, .12, np.clip(.5*lowest, 0., .12))
    n = np.broadcast_to(axes[:, None, None], (*a.shape, 3)).reshape(-1, 3)
    plane = jacobian(index, np.column_stack((a.ravel(), b.ravel())),
                     np.stack((-n, n), axis=1), 3*len(radius))
    rhs = (floor[:, None, None]-gap).ravel()
    def objective(flat):
        delta = flat.reshape(-1, 3)
        error = material @ delta - target
        penetration = np.minimum(plane @ flat-rhs, 0.)
        energy = np.sum(error**2) + 4*(penetration@penetration) + .0025*(flat@flat)
        grad = (material.T @ error).ravel() + 4*(plane.T @ penetration) + .0025*flat
        return .5*energy, grad

    bound = radius.repeat(3)
    result = minimize(objective, np.zeros(len(bound)), jac=True, method='L-BFGS-B',
                      bounds=np.column_stack((-bound, bound)),
                      options=dict(maxiter=240, ftol=1e-10, gtol=1e-6))
    if not np.isfinite(result.fun) or not np.isfinite(result.x).all():
        raise ValueError(result.message)
    q = p.copy()
    mobile = index >= 0
    q[mobile] += result.x.reshape(-1, 3)[index[mobile]]/1000
    return q, dict(moving_welds=len(radius), incident_triangles=len(faces),
                   near_clear_planes=int((~raw).sum()), near_crossed_planes=int(raw.sum()),
                   initial_energy=float(objective(np.zeros_like(bound))[0]), final_energy=float(result.fun),
                   iterations=result.nit, optimizer_status=result.message, converged=bool(result.success))


def nearest_neighbors(s, p, pairs, gaps, proper, witnesses):
    groups = {f"crease-{g['id']}": g['one_ring_faces'] for g in witnesses['connected_crease_clusters']}
    for kind in ('compressed', 'stretched'):
        welds = [v for e in witnesses['wider_failing_edges'] if e['violation']==kind for v in e['welds']]
        groups[kind] = np.flatnonzero(np.isin(s.weld[s.tri], welds).any(axis=1))
    summary = {}
    for name, faces in groups.items():
        ids = np.flatnonzero(np.isin(pairs, faces).any(axis=1) & ~proper)
        k = ids[gaps[ids].argmin()]
        summary[name] = dict(faces=pairs[k].tolist(), gap_mm=float(1000*gaps[k]),
                             checked_disjoint=len(ids))
    return summary


def run(run_name):
    folder = output_path(run_name)
    folder.mkdir()
    case, row, witnesses = load_checkpoint()
    s = SurfaceField()
    p, tri = case['posed'], s.tri
    index, radius, distal = support(s, case, witnesses)
    mobile = index >= 0
    strategy_a = fixed_distal_support(case, witnesses)
    # Cheap necessary travel check for B before constructing a target.
    budget = np.zeros(len(p))
    budget[mobile] = radius[index[mobile]]
    ratios = []
    for edge in strategy_a['wider_edges']:
        d = 1000*edge['minimum_total_endpoint_travel_m']
        ratios.append(budget[edge['vertices']].sum()/d)
    if min(ratios) < 1 or not mobile[np.array([v['id'] for v in witnesses['vertices']])].all():
        raise ValueError('Reference support does not reach the combined witness set')
    write_json(folder/'support.json', dict(strategy_a=strategy_a, strategy_b=dict(
        minimum_wider_inscribed_ball_travel_over_deficit=float(min(ratios)),
        max_component_mm=float(radius.max()), distal_pinned_vertices=int(distal.sum()))))
    for name in ('ATTRIBUTION.md', 'licenses'):
        src = CHECKPOINT/name
        (shutil.copytree if src.is_dir() else shutil.copyfile)(src, folder/name)
    field = probe_pairs(s, p, mobile, .00075)
    initial, initial_deep = hits(p, tri, field)
    old = as_set(initial)
    proper = np.array([tuple(pair) in old for pair in field])
    gap = paired_gaps(p, tri, field, proper)
    baseline_neighbors = nearest_neighbors(s, p, field, gap, proper, witnesses)
    q, fit_info = fit(s, case, row, index, radius, field, proper, gap)
    np.testing.assert_array_equal(p[~mobile], q[~mobile])
    actual_field = probe_pairs(s, q, mobile, .00075)
    actual, deep = hits(q, tri, actual_field)
    result_ids = as_set(actual)
    flags = np.array([tuple(pair) in result_ids for pair in actual_field])
    new_gap = paired_gaps(q, tri, actual_field, flags)
    prepared = prepare_deformation(case['data']['attributes']['POSITION'], tri[mobile[tri].any(axis=1)],
                                   np.ones(len(p), bool))
    hinges = fold_edges(s, mobile)
    angles = fold_angles(q, tri, hinges)-fold_angles(p, tri, hinges)
    _, first, inverse = np.unique(s.weld, return_index=True, return_inverse=True)
    seam = float(np.linalg.norm((q-q[first[inverse]])[mobile], axis=1).max())
    geometry = measure(s.study, dict(case, posed=q), read(PRIOR/'diagnosis.json'))
    patches = {name: m['patch_faces'] for name, m in geometry['grip']['contacts'].items()}
    grip_ids = np.unique(np.concatenate(list(s.study.contact_ids.values())))
    grip_same = (np.array_equal(q[grip_ids], p[grip_ids]) and patches == witnesses['six_contact_patches'])
    local = measure_deformation(q, prepared)
    independent = interval_crossings(q, tri, actual_field)
    raw_gate = held_gate(actual, geometry, local, grip_same, seam, angles.max())
    path = folder/'raw-world-m.npy'
    with path.open('xb') as target:
        np.save(target, q, allow_pickle=False)
    result = dict(checkpoint_sha256=JOINT_SHA, measurement_sha256=ROW_SHA, witness_sha256=WITNESS_SHA,
                  support_sha256=digest(folder/'support.json'), raw_world_sha256=digest(path),
                  script_sha256=digest(Path(__file__)), python=platform.python_version(),
                  numpy=np.__version__, scipy=scipy.__version__, fit=fit_info,
                  baseline_pairs=len(field), endpoint_pairs=len(actual_field),
                  historical_raw=row['expanded']['raw'], baseline_raw=initial.tolist(), endpoint_raw=actual.tolist(),
                  baseline_independent=interval_crossings(p, tri, field), endpoint_independent=independent,
                  raw_changes=identities(initial, actual), qualified_changes=identities(initial_deep, deep),
                  baseline_neighbors=baseline_neighbors,
                  endpoint_neighbors=nearest_neighbors(s, q, actual_field, new_gap, flags, witnesses),
                  local_before=measure_deformation(p, prepared), local=local,
                  wider_witnesses=deformation_witnesses(q, s.boundary), geometry=geometry,
                  torso_raw=int(s.torso_face[actual].any(axis=1).sum()),
                  max_displacement_mm=float(1000*np.linalg.norm(q-p, axis=1).max()), seam_error_m=seam,
                  fold_increase_deg=float(angles.max()), fold_faces=hinges[angles.argmax()].tolist(),
                  fixed_distal_vertex_count=int(distal.sum()), grip_identical=grip_same,
                  geometric_gate=bool(raw_gate and not independent), human_review='pending')
    write_json(folder/'endpoint.json', result)
    print('Held geometry:', result['geometric_gate'], 'raw:', len(initial), '->', len(actual),
          'wider:', geometry['swivel_boundary'], 'fit:', fit_info, flush=True)
    return result['geometric_gate']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, help='Fresh directory name in the ignored hand-capabilities lane')
    raise SystemExit(0 if run(parser.parse_args().run) else 2)
