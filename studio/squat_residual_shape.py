"""Audit the five abdominal boundary edges against the original and pelvis-control skins."""
import argparse
import json
from pathlib import Path

import numpy as np

from hand_capabilities_validate import posed_vertices, sha
from hand_reusable import skin_linear
from squat_pelvis_audit import PARENT, PARENT_SHA, check_skin, prepare_shape, quality_summary, shape
from squat_pelvis_shape import local_skin, parent_crossings, signed_angles
from squat_residual_edges import TARGET_EDGES
from squat_residuals import CONTROL, CONTROL_SHA


CONTROLS = ('counterbalance', 'pelvis')


def edge_lengths(points, edges):
    return np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1)


def opposed_corners(data, world, points, faces):
    """Test the direction of each independently indexed shader corner, including seams."""
    normals = np.einsum('nij,nj->ni', skin_linear(data, world), data['attributes']['NORMAL'])
    vertices = data['tri'][faces]
    a, b, c = points[vertices].transpose(1, 0, 2)
    geometric = np.cross(b - a, c - a)
    if (np.any(np.linalg.norm(geometric, axis=1) <= 2e-12)
            or np.any(np.linalg.norm(normals[vertices], axis=2) <= 1e-12)):
        raise ValueError('Cannot evaluate a collapsed face or zero shader normal')
    return np.einsum('fi,fki->fk', geometric, normals[vertices]) < 0


def bottom_scopes(original, pelvis, trial, world, first, weld, pelvis_rows, current_rows):
    """Identify short edges on two fixed neighborhoods using all three exported surfaces."""
    points = [posed_vertices(data, world) for data in (original, pelvis, trial)]
    scopes = {}
    for name, rows in [('pelvis_patch', pelvis_rows), ('expanded', pelvis_rows | current_rows)]:
        edges, lengths, *_ = prepare_shape(original, first, weld, rows)
        previous, before, after = [edge_lengths(p, edges) / lengths for p in points]
        witnesses = np.flatnonzero((before < .5) | (after < .5))
        scopes[name] = dict(
            eligible_edges=len(edges), pelvis_short=int((before < .5).sum()),
            candidate_short=int((after < .5).sum()),
            incoming=int(((before >= .5) & (after < .5)).sum()),
            short_edges=[dict(vertices=edges[i].tolist(), bind_mm=1000 * lengths[i],
                              counterbalance_ratio=previous[i], pelvis_ratio=before[i],
                              candidate_ratio=after[i]) for i in witnesses])
    target = {tuple(sorted(edge)) for edge in TARGET_EDGES}
    frozen = scopes['pelvis_patch']
    actual = {tuple(sorted(row['vertices'])) for row in frozen['short_edges'] if row['pelvis_ratio'] < .5}
    if frozen['eligible_edges'] != 6718 or actual != target:
        raise ValueError('The frozen pelvis-control region did not reproduce the five boundary edges')
    return scopes


def measure(candidate, expected_sha, destination, *, skin_reader=check_skin):
    candidate, destination = Path(candidate), Path(destination)
    if destination.exists():
        raise ValueError('Expected a fresh shape report path')
    paths = [PARENT, CONTROL, candidate, Path(__file__)]
    fingerprints = [sha(path) for path in paths]
    if fingerprints[:3] != [PARENT_SHA, CONTROL_SHA, expected_sha]:
        raise ValueError('Unexpected original, pelvis control or candidate GLB fingerprint')
    original, pelvis, clip, half_keys, first, weld, previous = skin_reader(PARENT, CONTROL)
    _, trial, _, _, _, _, changed = skin_reader(CONTROL, candidate)
    tri = original['tri']
    region = prepare_shape(pelvis, first, weld, changed)
    edges, lengths, faces, areas, hinges = region
    targets = np.asarray(TARGET_EDGES)
    ids = np.unique(np.r_[edges.ravel(), tri[faces].ravel(), tri[hinges].ravel(), targets.ravel()])
    lookup = np.full(len(weld), -1)
    lookup[ids] = np.arange(len(ids))
    triangles = lookup[tri]
    local = [{**local_skin(data, ids), 'tri': triangles} for data in (original, pelvis, trial)]
    neighborhood = (lookup[edges], lengths, faces, areas, hinges)
    target_bind = edge_lengths(pelvis['attributes']['POSITION'].astype(float), targets)
    shared = (weld[tri[hinges[:, 0]]][:, :, None] == weld[tri[hinges[:, 1]]][:, None, :]).any(axis=2)
    if np.any(shared.sum(axis=1) != 2):
        raise ValueError('Expected two shared corners per welded hinge')
    hinge_edges = triangles[hinges[:, 0]][shared].reshape(-1, 2)
    hinge_faces, hinge_indices = np.unique(hinges, return_inverse=True)
    hinge_indices = hinge_indices.reshape(-1, 2)

    times = np.sort(np.r_[half_keys, (half_keys[:-1] + half_keys[1:]) / 2])
    if len(times) != 365 or not np.isclose(times[184], 46 / 30, atol=1e-7, rtol=0):
        raise ValueError('Expected the original 91-key clip with the bottom pose at frame 46')
    scopes = bottom_scopes(original, pelvis, trial, clip.world(times[184]), first, weld, previous, changed)
    signed = {name: [] for name in CONTROLS}
    samples = []
    for time in times:
        world = clip.world(time)
        points = [posed_vertices(data, world) for data in local]
        geometry = [shape(p, triangles, neighborhood) for p in points]
        opposed = [opposed_corners(data, world, p, faces) for data, p in zip(local, points)]
        metrics = {}
        for i, name in enumerate(CONTROLS):
            angle = signed_angles(points[i], triangles[hinge_faces], hinge_indices, hinge_edges)
            np.testing.assert_allclose(abs(angle), geometry[i][2], atol=1e-6, rtol=0)
            signed[name].append(angle)
            quality = quality_summary(geometry[i], geometry[2], region)
            quality['opposed_shading'] = dict(
                control_corners=int(opposed[i].sum()), candidate_corners=int(opposed[2].sum()),
                incoming_corners=int((opposed[2] & ~opposed[i]).sum()),
                incoming_faces=int((opposed[2].any(axis=1) & ~opposed[i].any(axis=1)).sum()))
            metrics[name] = quality
        displacement = np.linalg.norm(points[2] - points[1], axis=1)
        ratios = edge_lengths(points[2], lookup[targets]) / target_bind
        samples.append(dict(seconds=time, metrics=metrics, target_ratios=ratios.tolist(),
                            max_displacement_from_pelvis_mm=float(1000 * displacement.max())))

    flattenings, summary = {}, {}
    for i, name in enumerate(CONTROLS):
        events = parent_crossings(local[i], local[2], clip, triangles, hinges, hinge_edges,
                                  times, np.asarray(signed[name]))
        flattenings[name] = events
        series = [row['metrics'][name] for row in samples]
        summary[name] = dict(
            peak_incoming={key: max(q[key]['incoming'] for q in series)
                           for key in ('edge_under_half', 'edge_over_double', 'area_under_tenth')},
            peak_new_opposed_corners=max(q['opposed_shading']['incoming_corners'] for q in series),
            peak_new_opposed_faces=max(q['opposed_shading']['incoming_faces'] for q in series),
            max_sampled_added_fold_deg=max(q['dihedral_change_deg']['maximum'] for q in series),
            bracketed_flattenings=len(events),
            max_flattening_added_fold_deg=max((e['added_deg'] for e in events), default=None))
    minimum_ratio = min(min(row['target_ratios']) for row in samples)
    checks = dict(five_edges_clear=minimum_ratio >= .5,
                  original_scope_clear_at_bottom=scopes['pelvis_patch']['candidate_short'] == 0,
                  no_new_expanded_short_edges_at_bottom=scopes['expanded']['incoming'] == 0)
    for name, result in summary.items():
        checks[name + '_strain_and_area'] = not any(result['peak_incoming'].values())
        checks[name + '_corner_normals'] = result['peak_new_opposed_corners'] == 0
        checks[name + '_folds'] = result['max_sampled_added_fold_deg'] <= 10 and all(
            e['added_deg'] <= 10 for e in flattenings[name])
    if [sha(path) for path in paths] != fingerprints:
        raise ValueError('Input or verifier changed during shape measurement')
    passed = all(checks.values())
    report = dict(status='PASS' if passed else 'PARTIAL', checks=checks,
                  original_sha256=PARENT_SHA, pelvis_sha256=CONTROL_SHA, candidate_sha256=expected_sha,
                  tool_sha256=fingerprints[-1], changed_rows=int(changed.sum()),
                  changed_welds=len(np.unique(weld[changed])), edges=len(edges), faces=len(faces),
                  hinges=len(hinges), bottom_scopes=scopes, target_edges=targets.tolist(),
                  minimum_target_ratio=minimum_ratio, max_incremental_displacement_mm=max(
                      row['max_displacement_from_pelvis_mm'] for row in samples),
                  summary=summary, samples=samples, bracketed_flattenings=flattenings,
                  scope='Edges, incident faces and their welded hinge collar. Sampled strain, '
                        'area, per-corner shading direction and unsigned folds at 120 Hz, plus '
                        'acute control hinge sign changes bracketed on the same grid.',
                  appearance_approved=False, movement_approved=False, public_ready=False)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(report['status'], 'minimum target ratio', minimum_ratio, 'checks', checks)
    return 0 if passed else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('expected_sha256')
    parser.add_argument('fresh_report', type=Path)
    args = parser.parse_args()
    try:
        raise SystemExit(measure(args.candidate, args.expected_sha256, args.fresh_report))
    except (AssertionError, ValueError) as exc:
        parser.exit(2, f'{exc}\n')
