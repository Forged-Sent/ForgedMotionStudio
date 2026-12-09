"""Audit every pair incident to reskinned faces, including both sides of the old proximal mask."""
import argparse
from pathlib import Path
import sys

import numpy as np

from hand_capabilities_validate import body, load, posed_vertices, sha
from squat_contact_build import dump
from squat_pelvis_audit import (PARENT, check_skin, frozen_faces, intersections, outside_intersections,
                                prepare_shape, quality_summary, shape)
from squat_residuals import CONTROL, CONTROL_SHA, read_control

SCREENS = ('proper', 'margin', 'corner', 'corner_margin')


def incident_pairs(points, triangles, welded_triangles, affected, unaffected):
    internal = intersections(points, triangles, welded_triangles, affected)
    external = outside_intersections(points, triangles, welded_triangles, affected, unaffected)
    return [set(map(tuple, a.tolist())) | set(map(tuple, b.tolist())) for a, b in zip(internal, external)]


def audit(model, folder, abdominal_control=False, *, skin_reader=check_skin):
    read_control()
    model_sha = sha(model)
    parent, parent_sha = CONTROL, CONTROL_SHA
    if abdominal_control:
        from squat_knee_support import ABDOMEN, ABDOMEN_SHA, source
        source()
        parent, parent_sha = ABDOMEN, ABDOMEN_SHA
    control, other, clip, times, first, weld, changed = skin_reader(parent, model)
    tri, welded_tri = control['tri'], weld[control['tri']]
    affected = np.flatnonzero(changed[tri].any(axis=1))
    if not len(affected):
        raise ValueError('Missing changed skin')
    unaffected = np.ones(len(tri), dtype=bool)
    unaffected[affected] = False
    region = prepare_shape(control, first, weld, changed)
    frozen = frozen_faces(body(*load(PARENT)))
    inside = np.zeros(len(tri), dtype=bool)
    inside[frozen] = True
    history = CONTROL.parent / 'crossings/pairs.npz'
    history_sha = sha(history)
    if history_sha != '44ca91694be51a5a524ab36b355b75b7dac362fac0d1cb6d4400ea8fd834dc46':
        raise ValueError('Unexpected pelvis crossing history')
    with np.load(history, allow_pickle=False) as prior:
        np.testing.assert_array_equal(prior['faces'], frozen)
        np.testing.assert_array_equal(prior['seconds'], times)
        np.testing.assert_array_equal(prior['samples'], np.arange(183))
        flags = prior['witnesses']
    if abdominal_control:
        # The retained abdominal patch had no incident pair on either mesh at
        # any of the 183 poses. Its frozen history is therefore the pelvis history.
        prior_abdomen = parent.parent / 'crossings/pairs.npz'
        if sha(prior_abdomen) != 'd0ad2423828aeb075eb48b43cdfd3b88b4a9b4281f048af7303e89c618e326a7':
            raise ValueError('Unexpected abdominal crossing evidence')
        with np.load(prior_abdomen, allow_pickle=False) as prior:
            np.testing.assert_array_equal(prior['seconds'], times)
            if prior['witnesses'].shape != (0, 5):
                raise ValueError('Expected the abdominal control to preserve the pelvis pair history')
    flags = flags[(flags[:, 4] & 2) != 0]
    folder.mkdir(parents=True, exist_ok=False)
    rows, observed = [], []
    for i, t in enumerate(times):
        world = clip.world(t)
        points = [posed_vertices(data, world) for data in (control, other)]
        np.testing.assert_array_equal(points[0][~changed], points[1][~changed])
        results = [incident_pairs(p, tri, welded_tri, affected, unaffected) for p in points]
        row = dict(sample=i, time_s=float(t), incident={}, frozen={},
                   quality=quality_summary(*(shape(p, tri, region) for p in points), region),
                   maximum_displacement_mm=1000 * float(np.linalg.norm(points[1] - points[0], axis=1).max()))
        for level, (name, old, new) in enumerate(zip(SCREENS, *results)):
            baseline = set(map(tuple, flags[(flags[:, 0] == i) & (flags[:, 1] == level), 2:4].tolist()))
            old_frozen = {pair for pair in old if inside[pair[0]] and inside[pair[1]]}
            new_frozen = {pair for pair in new if inside[pair[0]] and inside[pair[1]]}
            incident_baseline = {pair for pair in baseline if not (unaffected[pair[0]] and unaffected[pair[1]])}
            if old_frozen != incident_baseline:
                raise ValueError(f'Independent control readback differs from the pelvis audit at {i}, {name}')
            # Both triangles in every remaining historical pair are unchanged
            # down to the exported position at this frame.
            row['frozen'][name] = dict(parent=len(baseline), trial=len(baseline - old_frozen) + len(new_frozen),
                                       incoming=len(new_frozen - old_frozen))
            row['incident'][name] = dict(parent=len(old), trial=len(new), incoming=len(new-old), removed=len(old-new))
            observed.extend((i, level, *pair, int(pair in old) + 2*int(pair in new)) for pair in sorted(old | new))
        rows.append(row)
        if i % 30 == 0 or i == 92:
            print(i, row['frozen']['proper'], row['incident']['proper'], flush=True)
    pairs = folder / 'pairs.npz'
    np.savez_compressed(pairs, witnesses=np.asarray(observed, dtype=np.int32).reshape(-1,5),
                        affected=affected, seconds=times)
    peak = {name:max(row['incident'][name]['incoming'] for row in rows) for name in SCREENS}
    if sha(model) != model_sha or sha(parent) != parent_sha or sha(history) != history_sha:
        raise ValueError('Input changed during audit')
    report = dict(status='ADDED_CROSSINGS' if any(peak.values()) else 'NO_ADDED_CROSSINGS',
                  parent_sha256=parent_sha, candidate_sha256=model_sha, pairs_sha256=sha(pairs),
                  prior_pairs_sha256=history_sha, tool_sha256=sha(__file__), screens=SCREENS,
                  changed_rows=int(changed.sum()), changed_welds=len(np.unique(weld[changed])),
                  incident_faces=len(affected), incident_outside_frozen=int((~inside[affected]).sum()),
                  frozen_faces=len(frozen), peak_incoming=peak, samples=len(rows),
                  pair_columns=['sample', 'screen', 'face_a', 'face_b', 'membership: control=1, trial=2'],
                  scope='Every pair containing an incident face against the entire exported mesh. '
                        'Frozen-mask totals retain exactly the previously verified pairs between unchanged triangles. '
                        'Strict noncoplanar edge piercing, independent interval check and opposite-edge test at one '
                        'shared weld. Coplanarity, containment and between-sample contacts are outside this audit.',
                  measurements=rows)
    dump(folder / 'audit.json', report)
    print(report['status'], peak)
    return not any(peak.values())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('fresh_directory', type=Path)
    parser.add_argument('--abdominal-control', action='store_true')
    args = parser.parse_args()
    sys.exit(0 if audit(args.model, args.fresh_directory, args.abdominal_control) else 2)
