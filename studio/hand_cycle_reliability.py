"""Audit a published hand comparison at every stored key and intervening midpoint."""
import argparse
import json
from pathlib import Path
import re
import time

import numpy as np

from hand_capabilities_validate import sha
from hand_cycle_validate import measure_deformation
from hand_knuckle_creases import frozen_vertices, verify_carryover
from hand_lab_validate import self_crossings
from hand_mcp_web import run_folder
from hand_pad_seating import repaired_state, source_clip
from hand_palm_closure import PalmDiagnostics, isolation_metrics, write_new


def key_and_midpoint_times(keys):
    keys = np.asarray(keys, dtype=float)
    if keys.ndim != 1 or len(keys) < 2 or not np.isfinite(keys).all() or np.any(np.diff(keys) <= 0):
        raise ValueError('Expected finite, strictly increasing animation keys')
    midpoints = keys[:-1] + np.diff(keys) / 2
    if np.any((midpoints <= keys[:-1]) | (midpoints >= keys[1:])):
        raise ValueError('An animation interval has no representable midpoint')
    return np.sort(np.concatenate((keys, midpoints)))


def audit(run, output):
    folder = run_folder(run)
    manifest_path = folder/'manifest.json'
    manifest_hash = sha(manifest_path)
    manifest = json.loads(manifest_path.read_text())
    if manifest['bilateral_allowed'] or manifest['human_approval'] != 'PENDING':
        raise ValueError('Expected the experimental one-hand comparison')
    rows = {row['id']: row for row in manifest['cases']}
    baseline, refined = (source_clip(folder, rows[f'cycle-{variant}']) for variant in ('original', 'native'))
    verify_carryover(baseline, refined)
    expected = json.loads((folder/'lab-validation.json').read_text())
    if expected['manifest_sha256'] != manifest_hash:
        raise ValueError('Source validation belongs to a different manifest')
    evidence = {row['id']: row for row in expected['cases']}
    for name in ('cycle-original', 'cycle-native', 'pip-native', 'pipdip-native'):
        if evidence[name]['sha256'] != rows[name]['sha256'] or not evidence[name]['technical_pass']:
            raise ValueError(f'Expected passing input evidence for {name}')

    diagnostic = PalmDiagnostics(repaired_state()[0])
    frozen = frozen_vertices(diagnostic)
    samples = key_and_midpoint_times(refined.times)
    start = time.perf_counter()
    minimum = (float('inf'), 0.)
    maximum = (0., 0.)
    failures = []
    for index, value in enumerate(samples):
        t = float(value)
        before, after = baseline.posed(t), refined.posed(t)
        geometry = measure_deformation(after, diagnostic.prepared)
        isolation = isolation_metrics(after, before, diagnostic.regions)
        crossings = self_crossings(after, diagnostic.faces, diagnostic.weld)
        fixed = bool(np.array_equal(after[frozen], before[frozen]))
        if not (geometry['passed'] and isolation['passed'] and fixed and not crossings['proper'] and not crossings['margin']):
            failures.append(dict(time=t, geometry=geometry, isolation=isolation,
                                 frozen_exact=fixed, crossings=crossings))
        minimum = min(minimum, (geometry['minimum'], t))
        maximum = max(maximum, (geometry['maximum'], t))
        if index % 60 == 0 or index == len(samples) - 1:
            print(f'{index+1}/{len(samples)} samples · {len(failures)} failures · {time.perf_counter()-start:.1f}s', flush=True)

    contact_times = np.linspace(samples[0], samples[-1], 25)
    contact_failures = [float(t) for t in contact_times
                        if diagnostic.contact(refined.posed(t)) != diagnostic.contact(baseline.posed(t))]
    loop_exact = bool(np.array_equal(refined.posed(samples[0]), refined.posed(samples[-1])))
    if sha(manifest_path) != manifest_hash or any(sha(folder/rows[n]['glb']) != rows[n]['sha256']
                                                for n in ('cycle-original', 'cycle-native', 'pip-native', 'pipdip-native')):
        raise ValueError('An audit input changed during measurement')
    status = 'PASS' if not failures and not contact_failures and loop_exact else 'PARTIAL'
    write_new(output, dict(schema='hand-cycle-reliability/1', status=status, run=run, manifest_sha256=manifest_hash,
                           source_sha256=sha(Path(__file__)),
                           glb_sha256={k: rows[k]['sha256'] for k in ('cycle-native', 'cycle-original', 'pip-native', 'pipdip-native')},
                           keys=len(refined.times), samples=len(samples), frozen_vertices=int(frozen.sum()),
                           minimum_edge=dict(ratio=minimum[0], time=minimum[1]), maximum_edge=dict(ratio=maximum[0], time=maximum[1]),
                           contact_samples=len(contact_times), failures=failures, contact_failures=contact_failures,
                           loop_exact=loop_exact, seconds=time.perf_counter()-start,
                           scope='One baked motion. Discrete key/midpoint samples of deformation, isolation and proper intersections. No continuous collision, coplanar, containment or arbitrary-pose claim.'))
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', args.name):
        parser.error('Use a lowercase output name with optional hyphens')
    folder = run_folder(args.run).parents[1]/'hand-reliability'
    folder.mkdir(exist_ok=True)
    output = folder/(args.name+'.json')
    if output.exists():
        raise FileExistsError(output)
    raise SystemExit(0 if audit(args.run, output) == 'PASS' else 2)
