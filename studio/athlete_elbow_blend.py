"""Smooth the original MPFB elbow blend in the retained relaxed-athlete clip."""
import argparse
import json
from pathlib import Path

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_wrist_build import directory
from hand_capabilities_validate import Clip, body, masks, posed_vertices, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_elbow_diagnostics import crossing_flags
from hand_index_pad_corrective import unique_edges
from head_support_validate import box_pairs
from heatsy_gltf import load, save


SOURCE = directory('wrist-cycle001')/'open-relaxed.glb'
SOURCE_SHA = '57304739e08b0af931eb1a13f3cf25d2654965ebcd394a4d8af8ef4bee79814e'
STRENGTH = .60


def smooth_elbows(skin, strength=STRENGTH):
    """Take a single welded-neighborhood step on each existing two-bone blend."""
    if not 0. <= strength <= 1.:
        raise ValueError('Expected a unit elbow smoothing strength')
    attrs = skin['attributes']
    j, weights = attrs['JOINTS_0'], attrs['WEIGHTS_0']
    _, first, weld = np.unique(np.round(attrs['POSITION'], 7), axis=0, return_index=True, return_inverse=True)
    edges = unique_edges(weld[skin['tri']])
    left, right = edges[edges[:, 0] != edges[:, 1]].T
    result, report = weights.copy(), {}
    for side in ('L', 'R'):
        upper, lower = [skin['names'].index(f'{joint}.{side}') for joint in ('upperarm02', 'lowerarm01')]
        upper_mass = np.sum(weights * (j == upper), axis=1)
        lower_mass = np.sum(weights * (j == lower), axis=1)
        pair_only = np.all((weights == 0) | (j == upper) | (j == lower), axis=1)
        active = pair_only & (upper_mass > 0) & (lower_mass > 0)
        if not np.any(active):
            raise ValueError('The expected MPFB elbow blend is missing on ' + side)
        if (not np.array_equal(pair_only, pair_only[first][weld]) or
                not np.array_equal(active, active[first][weld]) or
                not np.array_equal(lower_mass[active], lower_mass[first][weld[active]])):
            raise ValueError('Inconsistent matched skin weights across welded seams on ' + side)
        allowed = pair_only[first] & (upper_mass[first] + lower_mass[first] > .999999)
        valid = allowed[left] & allowed[right]
        vertices = np.r_[left[valid], right[valid]]
        neighbors = np.r_[right[valid], left[valid]]
        values = lower_mass[first].astype(float)
        count = np.bincount(vertices, minlength=len(first))
        total = np.bincount(vertices, values[neighbors], minlength=len(first))
        updated = (1. - strength) * values + strength * np.divide(total, count, out=values.copy(), where=count > 0)
        rows = np.flatnonzero(active & (count[weld] > 0))
        low = updated[weld[rows]].astype(weights.dtype)
        moved = low != lower_mass[rows]
        up = upper_mass[rows] + lower_mass[rows] - low
        for slot, mass in ((upper, up), (lower, low)):
            row, column = np.where((j[rows] == slot) & (weights[rows] > 0.))
            np.testing.assert_array_equal(row, np.arange(len(rows)))
            result[rows[moved], column[moved]] = mass[moved]
        report[side] = dict(welds=len(np.unique(weld[rows])), vertices=len(rows),
                            maximum_weight_delta=float(np.abs(result[rows] - weights[rows]).max()))
    np.testing.assert_array_equal(weights > 0, result > 0)
    return result, weld, report


def weighted_binary(document, blob, data, weights):
    """Replace precisely the contiguous float32 WEIGHTS_0 view of the source."""
    node, = [n for n in document['nodes'] if 'skin' in n]
    primitive, = document['meshes'][node['mesh']]['primitives']
    i = primitive['attributes']['WEIGHTS_0']
    accessor = document['accessors'][i]
    view = document['bufferViews'][accessor['bufferView']]
    start = view.get('byteOffset', 0)
    before = data['attributes']['WEIGHTS_0'].astype('<f4').tobytes()
    end = start + len(before)
    if (accessor.get('byteOffset', 0) or accessor.get('sparse') or accessor.get('normalized') or
            accessor['type'] != 'VEC4' or accessor['componentType'] != 5126 or view['buffer'] != 0 or
            view.get('byteStride', 16) != 16 or view['byteLength'] != len(before) or blob[start:end] != before or
            sum(a.get('bufferView') == accessor['bufferView'] for a in document['accessors']) != 1):
        raise ValueError('Expected exclusive contiguous MPFB four-weight skin payload')
    return blob[:start] + weights.astype('<f4').tobytes() + blob[end:]


def changed_crossings(points, tri, weld, changed_faces):
    triangles = points[tri]
    patch = triangles[changed_faces]
    lower, upper = patch.min(axis=(0, 1)), patch.max(axis=(0, 1))
    nearby = np.flatnonzero(((triangles.max(axis=1) >= lower) & (triangles.min(axis=1) <= upper)).all(axis=1))
    matches = box_pairs(patch, triangles[nearby])
    pairs = np.unique(np.sort(np.column_stack((changed_faces[matches[:, 0]], nearby[matches[:, 1]])), axis=1), axis=0)
    first, second = weld[tri[pairs[:, 0]]], weld[tri[pairs[:, 1]]]
    pairs = pairs[~np.any(first[:, :, None] == second[:, None, :], axis=(1, 2))]
    proper, gated = crossing_flags(points, tri, pairs)
    return set(map(tuple, pairs[proper].tolist())), set(map(tuple, pairs[gated].tolist()))


def audit(clip, original, revised, weld):
    rest, tri = original['attributes']['POSITION'], original['tri']
    changed = np.any(original['attributes']['WEIGHTS_0'] != revised['attributes']['WEIGHTS_0'], axis=1)
    incident = np.flatnonzero(changed[tri].any(axis=1))
    positive = rest[tri[incident], 0].mean(axis=1) >= 0
    face_groups = (incident[positive], incident[~positive])
    active = np.zeros(len(rest), dtype=bool)
    active[tri[incident].ravel()] = True
    regions = {'incident': active}
    for side in ('L', 'R'):
        neutral, adjusted = masks(original, side), masks(revised, side)
        if np.any(changed & (neutral['hand'] | neutral['wrist_boundary'])):
            raise ValueError('Elbow weighting moved a wrist or hand vertex')
        regions['forearm.' + side] = neutral['forearm'] | adjusted['forearm']
    prepared = {name: prepare_deformation(rest, tri, region) for name, region in regions.items()}
    keys = np.asarray(clip.tracks[clip.by_name['wrist.L']]['rotation'][0])
    times = np.sort(np.r_[keys, (keys[:-1] + keys[1:]) / 2])
    reports = {label: {n: dict(minimum=10., maximum=0., failed_samples=0, collapsed_faces=0) for n in regions}
               for label in ('source', 'smoothed')}
    max_delta, max_outside, first = 0., 0., None
    proper, gated, added_proper, added_gated = 0, 0, 0, 0
    samples_with_added = []
    for time in times:
        world = clip.world(time)
        control, candidate = (posed_vertices(s, world) for s in (original, revised))
        delta = np.linalg.norm(candidate - control, axis=1)
        max_delta, max_outside = max(max_delta, float(delta.max())), max(max_outside, float(delta[~changed].max()))
        for label, points in (('source', control), ('smoothed', candidate)):
            for name, region in prepared.items():
                result = measure_deformation(points, region)
                row = reports[label][name]
                row['minimum'] = min(row['minimum'], result['minimum'])
                row['failed_samples'] += int(not result['passed'])
                row['collapsed_faces'] = max(row['collapsed_faces'], result['triangles_below_tenth_area'])
                if result['maximum'] > row['maximum']:
                    edges, lengths = region[:2]
                    i = np.argmax(np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1) / lengths)
                    row.update(maximum=result['maximum'], maximum_time_s=float(time), maximum_edge=edges[i].tolist())
        old = [set(), set()]
        new = [set(), set()]
        for group in face_groups:
            for destination, points in ((old, control), (new, candidate)):
                hits, at_margin = changed_crossings(points, tri, weld, group)
                destination[0].update(hits)
                destination[1].update(at_margin)
        proper, gated = max(proper, len(new[0])), max(gated, len(new[1]))
        diff = new[0] - old[0], new[1] - old[1]
        added_proper, added_gated = max(added_proper, len(diff[0])), max(added_gated, len(diff[1]))
        if diff[0] or diff[1]:
            samples_with_added.append(dict(seconds=float(time), proper=sorted(diff[0]), gated=sorted(diff[1])))
        if first is None:
            first = candidate
    seam = float(np.linalg.norm(first - candidate, axis=1).max())
    checks = dict(skin_isolated=max_outside == 0., seam=seam < 1e-5, proper_crossings=proper == 0,
                  deformation=all(row['failed_samples'] == 0 for row in reports['smoothed'].values()))
    return dict(status='PASS' if all(checks.values()) else 'PARTIAL', checks=checks, samples=len(times),
                changed_vertices=int(changed.sum()), changed_faces=len(incident), deformation=reports,
                max_displacement_m=max_delta, max_outside_m=max_outside, loop_error_m=seam,
                crossings=dict(maximum_proper_pairs=proper, maximum_pairs_at_margin=gated,
                               maximum_new_proper_pairs=added_proper, maximum_new_pairs_at_margin=added_gated,
                               samples_with_added=samples_with_added,
                               scope='Every changing face versus nearby body. Weld-adjacent, coplanar and containment cases excluded.'))


def build(run):
    if sha(SOURCE) != SOURCE_SHA:
        raise ValueError('Expected the pinned Cycle 1 relaxed athlete')
    out = directory(run)
    g, b = load(SOURCE)
    original = body(g, b)
    weights, weld, summary = smooth_elbows(original)
    binary = weighted_binary(g, b, original, weights)
    out.mkdir()
    path = out/'elbow-blend.glb'
    save(path, g, binary)
    output, bits = load(path)
    if output != g or bits != binary:
        raise ValueError('Elbow derivative did not preserve the exact GLB document and payload')
    revised = body(output, bits)
    for name, value in original['attributes'].items():
        np.testing.assert_array_equal(revised['attributes'][name], weights if name == 'WEIGHTS_0' else value)
    result = audit(Clip(output, bits), original, revised, weld)
    inputs = [fingerprint(SOURCE), fingerprint(Path(__file__)), fingerprint(SOURCE.parent/'geometry-review.json')]
    (out/'licenses').mkdir()
    notices = []
    for name in ('MPFB-LICENSE.md', 'MPFB-ASSETS-CC0.md', 'MPFB-CODE-GPL3.md', 'OPENGYM-MIT.txt', 'THREE-LICENSE.txt'):
        source = SOURCE.parent/'licenses'/name
        canonical = ROOT/'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT/'studio/licenses'/name
        data = source.read_bytes()
        if data != canonical.read_bytes():
            raise ValueError('Expected original athlete license ' + name)
        copied = out/'licenses'/name
        copied.write_bytes(data)
        notices.append(fingerprint(copied))
    (out/'ATTRIBUTION.md').write_bytes((SOURCE.parent/'ATTRIBUTION.md').read_bytes() +
        b'\nThis derivative smooths the existing MPFB upper arm and proximal forearm weights.\n')
    result.update(schema='fms-athlete-elbow-blend/1', asset=fingerprint(path), inputs=inputs, notices=notices,
                  blend=summary, smoothing_strength=STRENGTH, appearance='PENDING', movement='PENDING', public_ready=False)
    for row in inputs + notices:
        verify_file(row, ROOT)
    (out/'geometry-review.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    result = build(parser.parse_args().run)
    print(result['status'], result['checks'], result['deformation'], result['crossings']['maximum_new_proper_pairs'])
    raise SystemExit(0 if result['status'] == 'PASS' else 2)
