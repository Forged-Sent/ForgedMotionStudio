"""Reference-only middle-MCP coupling slice and local projection feasibility."""
import argparse
from pathlib import Path

import numpy as np

from hand_capabilities_validate import sha
from hand_cycle_validate import measure_deformation
from hand_deformation_lab import strain_corrector
from hand_flexion_contours import closed_target
from hand_knuckle_creases import frozen_vertices
from hand_lab_validate import self_crossings
from hand_mcp_web import run_folder
from hand_pad_seating import repaired_state
from hand_palm_closure import PalmDiagnostics, isolation_metrics, write_new
from hand_reference_contours import hybrid


MIDDLE = 'finger3-1.L'
INDEX = 'finger2-1.L'


def compare_coupling(state, diagnostic):
    """Keep the middle joint at the same angle while varying neighboring motion."""
    coupled = closed_target()
    if coupled[MIDDLE] != 74.:
        raise ValueError('Expected the reviewed 74° MCP control')
    rows = {}
    for label, angles in (('isolated', {MIDDLE: 74.}), ('coupled', coupled),
                          ('index_reset', {**coupled, INDEX: 0.})):
        posed = reference_surface(state, angles)
        rows[label] = dict(angles=angles, **measure_deformation(posed, diagnostic.prepared))
    return rows


def reference_surface(state, angles):
    case, data, translations, runtime = state
    return hybrid(case, data, translations, angles, runtime)


def affected_region(diagnostic, endpoints, rings):
    frozen = frozen_vertices(diagnostic)
    edges, lengths, _, _ = diagnostic.prepared
    bad = np.zeros(len(edges), dtype=bool)
    for posed in endpoints:
        ratios = np.linalg.norm(posed[edges[:, 1]] - posed[edges[:, 0]], axis=1) / lengths
        bad |= (ratios < .5) | (ratios > 2.)
    groups = np.unique(diagnostic.weld[edges[bad]])
    faces = diagnostic.weld[diagnostic.faces]
    for _ in range(rings):
        groups = np.unique(faces[np.any(np.isin(faces, groups), axis=1)])
    return np.isin(diagnostic.weld, groups) & ~frozen


def probe(output):
    state, _ = repaired_state()
    diagnostic = PalmDiagnostics(state)
    controls = compare_coupling(state, diagnostic)
    if controls['isolated']['passed'] or not controls['coupled']['passed'] or controls['index_reset']['passed']:
        raise ValueError('Known coupled-pose counterexample changed')
    coupled = closed_target()
    sweep = []
    for angle in np.linspace(0., coupled[INDEX], 70):
        p = reference_surface(state, {**coupled, INDEX: float(angle)})
        sweep.append(dict(index_degrees=float(angle), **measure_deformation(p, diagnostic.prepared)))

    keys = np.linspace(0., 74., 75)
    poses = [reference_surface(state, {MIDDLE: float(a)}) for a in keys]
    frozen = frozen_vertices(diagnostic)
    reports = []
    for rings in (0, 1, 2, 3):
        selected = affected_region(diagnostic, poses[-16:], rings)
        if not selected.any():
            continue
        project = strain_corrector(state[1], selected)
        track = []
        for angle, before in zip(keys, poses):
            failed = not measure_deformation(before, diagnostic.prepared)['passed']
            after, projection = project(before) if failed else (before, None)
            edge = measure_deformation(after, diagnostic.prepared)
            np.testing.assert_array_equal(after[frozen], before[frozen])
            isolation = isolation_metrics(after, before, diagnostic.regions)
            cross = self_crossings(after, diagnostic.faces, diagnostic.weld) if failed or angle % 10 == 0 or angle == 74 else None
            track.append(dict(middle_mcp_degrees=float(angle), edge=edge, projection=projection, crossings=cross,
                              isolation_pass=isolation['passed'],
                              passed=bool(edge['passed'] and isolation['passed'] and (cross is None or not cross['proper'] and not cross['margin']))))
        row = dict(rings=rings, vertices=int(selected.sum()), pose_count=len(track), poses=track,
                   passed=all(item['passed'] for item in track))
        reports.append(row)
        print(f'{rings} rings: {row["vertices"]} vertices, {sum(not r["passed"] for r in track)} failing phases', flush=True)
    write_new(output, dict(schema='hand-mcp-isolation-probe/1', source_sha256=sha(Path(__file__)), controls=controls,
                           index_sweep=sweep, variants=reports, motion_approval='PENDING', production_allowed=False,
                           scope='Reference-only integer-degree slices. Projection activates only on existing failing samples. No continuous path, edited weights, animation, arbitrary pose certification or approval.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.parse_args()
    folder = run_folder('deform-01').parents[1]/'hand-reliability'
    folder.mkdir(exist_ok=True)
    output = folder/'middle-mcp-coupling.json'
    if output.exists():
        raise FileExistsError(output)
    probe(output)
