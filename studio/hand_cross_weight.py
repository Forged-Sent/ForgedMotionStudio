"""Repair four pinned runtime weights in a separate palm-closure derivative."""
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

import numpy as np

from hand_capabilities_validate import candidate_path, masks, sha
from hand_cycle_validate import measure_deformation, prepare_deformation
from hand_lab_validate import LabClip, self_crossings
from hand_mcp_web import run_folder
from hand_palm_closure import isolation_metrics, write_new


SOURCE_RUN = 'deform-palm-02'
MANIFEST_SHA = 'b1d41ad4ecb3e72cbc040131d54e73925318c93f03332fcffdcd1471a10000a5'
# Exact float32 fingerprints of the four reviewed rows, in source slot order.
ROWS = {
    3247: (0x3f764562, 0x3ced977e, 0x3c09a3ae, 0x3a1d4d59),
    27129: (0x3f6d842d, 0x3d6b1cb4, 0x3c6d977e, 0x399d4d59),
    27150: (0x3f7875d7, 0x3c9eefca, 0x3c1fc03a, 0x399d4d59),
    59399: (0x3f6f62a7, 0x3d617c54, 0x3c1eefca, 0x391d4d59),
}
VERTICES = np.array(list(ROWS))
RIGHT_JOINTS = ('finger2-1.R', 'metacarpal1.R', 'finger2-2.R')
LEAK = 'finger3-1.L'


def corrected_weights(data, *, vertices=VERTICES):
    """Move the stray share into the existing dominant right-index slot."""
    weights = data['attributes']['WEIGHTS_0'][vertices].copy()
    joints = data['attributes']['JOINTS_0'][vertices]
    names = data['names']
    if not np.array_equal(weights.view('<u4'), list(ROWS.values())):
        raise ValueError('Reviewed cross-hand weights differ from source')
    for row, indices in zip(weights, joints):
        assigned = [names[i] for i in indices]
        if (assigned[0] != RIGHT_JOINTS[0] or set(assigned[:3]) != set(RIGHT_JOINTS)
                or assigned[3] != LEAK or row.argmax() != 0):
            raise ValueError('Reviewed cross-hand joint assignment differs from source')
        row[0] += row[3]
        row[3] = 0
    return weights


def repair_weight_buffer(document, binary, data):
    """Apply the same eight-scalar repair to the pinned skin payload."""
    node = next(n for n in document['nodes'] if 'skin' in n)
    primitive = document['meshes'][node['mesh']]['primitives'][0]
    attr = document['accessors'][primitive['attributes']['WEIGHTS_0']]
    view = document['bufferViews'][attr['bufferView']]
    count = len(data['attributes']['POSITION'])
    if (attr != dict(bufferView=5, componentType=5126, count=count, type='VEC4')
            or view != dict(buffer=0, byteOffset=3406032, byteLength=count * 16, target=34962)):
        raise ValueError('Unexpected source weight buffer layout')
    repaired = bytearray(binary)
    rows = corrected_weights(data)
    changes = []
    for vertex, weights in zip(VERTICES, rows):
        offset = view['byteOffset'] + int(vertex) * 16
        for slot in (0, 3):
            value = float(weights[slot])
            struct.pack_into('<f', repaired, offset + slot * 4, value)
            changes.append(dict(vertex=int(vertex), slot=slot,
                                before=float(data['attributes']['WEIGHTS_0'][vertex, slot]), after=value))
    return bytes(repaired), changes


def patch_glb(source, clip, output):
    """Change only eight float32 scalars in the pinned binary layout."""
    original = source.read_bytes()
    bin_start = struct.unpack_from('<I', original, 12)[0] + 28
    if original[bin_start:] != clip.b:
        raise ValueError('Source binary does not match decoded payload')
    repaired, changes = repair_weight_buffer(clip.g, clip.b, clip.data)
    with output.open('xb') as stream:
        stream.write(original[:bin_start])
        stream.write(repaired)
    return changes


def inspect_pair(before, after, original, repaired, row):
    attrs = before.data['attributes']
    regions = masks(before.data, 'L')
    rest = attrs['POSITION']
    triangles = before.data['tri']
    changed = np.zeros(len(rest), dtype=bool)
    changed[VERTICES] = True
    if np.any(changed & regions['hand']):
        raise ValueError('Repair touches the left hand')
    incident = triangles[np.any(changed[triangles], axis=1)]
    patch_region = np.zeros_like(changed)
    patch_region[incident.ravel()] = True
    prepared = prepare_deformation(rest, triangles, patch_region)
    right = masks(before.data, 'R')['hand']
    right_faces = triangles[np.all(right[triangles], axis=1)]
    _, weld = np.unique(np.round(rest, 7), axis=0, return_inverse=True)

    if after.g != before.g:
        raise ValueError('Derivative changed GLB metadata')
    for name, values in attrs.items():
        expected = values.copy() if name == 'WEIGHTS_0' else values
        if name == 'WEIGHTS_0':
            expected[VERTICES] = corrected_weights(before.data)
        np.testing.assert_array_equal(after.data['attributes'][name], expected)

    # Check the previous deformation grid and the denser near-closure grid.
    dense = np.round(np.r_[np.linspace(0, 6, 61), np.linspace(2, 2.8, 81)], 8)
    times = np.unique(np.r_[np.round(np.linspace(0, 6, 361), 8), dense]) if row['animation']['loop'] else [3.]
    maximum_raw = 0.
    maximum_before = 0.
    maximum_after = 0.
    maximum_from_open = 0.
    witnesses = set()
    min_edge = float('inf')
    max_edge = 0.
    patch_pass = True
    isolation_pass = True
    right_collision_cache = {}
    neutral = after.posed(0.)
    max_proper = max_margin = 0
    right_indices = np.unique(right_faces)
    for value in times:
        time = float(value)
        old = before.posed(time)
        new = after.posed(time)
        if not np.array_equal(old[~changed], new[~changed]):
            raise ValueError('Derivative moved an unlisted vertex')
        maximum_raw = max(maximum_raw, float(np.linalg.norm(new[changed] - old[changed], axis=1).max()))
        old_isolation = isolation_metrics(old, original.posed(time), regions)
        new_isolation = isolation_metrics(new, repaired.posed(time), regions)
        witnesses.update(old_isolation['vertices_over_tolerance'])
        maximum_before = max(maximum_before, old_isolation['outside_max_component_m'])
        maximum_after = max(maximum_after, new_isolation['outside_max_component_m'])
        isolation_pass &= new_isolation['passed']
        if row['animation']['loop']:
            from_open = isolation_metrics(new, neutral, regions)
            maximum_from_open = max(maximum_from_open, from_open['outside_max_component_m'])
            isolation_pass &= from_open['passed']
        metrics = measure_deformation(new, prepared)
        min_edge = min(min_edge, metrics['minimum'])
        max_edge = max(max_edge, metrics['maximum'])
        patch_pass &= metrics['passed']
        # Identical right-hand surfaces need only one triangle-intersection test.
        key = hashlib.sha256(new[right_indices].tobytes()).digest()
        if key not in right_collision_cache:
            right_collision_cache[key] = self_crossings(new, right_faces, weld)
        crossings = right_collision_cache[key]
        max_proper = max(max_proper, crossings['proper'])
        max_margin = max(max_margin, crossings['margin'])

    if row['id'] in ('full-native', 'cycle-native') and witnesses != set(ROWS):
        raise ValueError('Expected original isolation failure was not reproduced')
    return dict(id=row['id'], sample_count=len(times), outside_component_before_m=maximum_before,
                outside_component_after_m=maximum_after, outside_from_open_m=maximum_from_open,
                original_vertices_over_tolerance=sorted(witnesses), maximum_patched_displacement_m=maximum_raw,
                unchanged_vertices_exact=True, patch_edge_minimum=min_edge, patch_edge_maximum=max_edge,
                patch_deformation_pass=patch_pass, right_hand_unique_collision_surfaces=len(right_collision_cache),
                right_hand_max_proper_crossings=max_proper, right_hand_max_margin_crossings=max_margin,
                isolation_pass=isolation_pass, passed=bool(patch_pass and isolation_pass and not max_proper and not max_margin))


def build(run):
    source = run_folder(SOURCE_RUN)
    manifest_path = source/'manifest.json'
    if sha(manifest_path) != MANIFEST_SHA:
        raise ValueError('Palm comparison manifest differs from reviewed source')
    manifest = json.loads(manifest_path.read_text())
    old_validation = json.loads((source/'lab-validation.json').read_text())
    old_dense = json.loads((source/'palm-validation.json').read_text())
    old_browser = json.loads((source/'web-browser.json').read_text())
    if any(d['manifest_sha256'] != MANIFEST_SHA for d in (old_validation, old_browser)):
        raise ValueError('Source evidence belongs to a different manifest')
    old_records = {row['id']: row for row in old_validation['cases']}
    dense_records = {row['id']: row for row in old_dense['cases']}
    source_rows = {row['id']: dict(row) for row in manifest['cases']}
    out = run_folder(run)
    out.mkdir(exist_ok=False)
    for row in manifest['cases']:
        path = candidate_path(source, row['glb'])
        if sha(path) != row['sha256']:
            raise ValueError('Source GLB differs from reviewed manifest')

    reports = []
    validation = []
    browser = {}
    for row in manifest['cases']:
        ident = row['id']
        path = source/row['glb']
        before = LabClip(path)
        changes = patch_glb(path, before, out/path.name)
        after = LabClip(out/path.name)
        control_id = ident.split('-')[0]+'-original'
        control = source_rows[control_id]['glb']
        old_control = before if control_id == ident else LabClip(source/control)
        new_control = after if control_id == ident else LabClip(out/control)
        measurements = inspect_pair(before, after, old_control, new_control, row)
        prior = old_records[ident]
        if prior['sha256'] != row['sha256']:
            raise ValueError('Stale local deformation evidence')
        local_pass = prior['local_geometry_pass']
        if row['animation']['loop']:
            dense = dense_records[ident]
            if dense['sha256'] != row['sha256']:
                raise ValueError('Stale left-hand collision evidence')
            local_pass &= dense['local_geometry_pass']
        row['sha256'] = sha(out/path.name)
        passed = bool(local_pass and measurements['passed'])
        reports.append(dict(**measurements, source_sha256=prior['sha256'], sha256=row['sha256'],
                            changes=changes, inherited_left_geometry_pass=local_pass, technical_pass=passed))
        validation.append(dict(id=ident, sha256=row['sha256'], minimum_edge=prior['minimum_edge'],
                               maximum_edge=prior['maximum_edge'], technical_pass=passed))
        ref = old_browser['cases'][ident]
        ids = np.unique(np.r_[ref['indices'], VERTICES])
        browser[ident] = dict(indices=ids.tolist(), samples=[dict(time=s['time'], positions=after.posed(s['time'])[ids].tolist()) for s in ref['samples']])
        print(ident, passed, measurements['outside_component_after_m'], flush=True)

    manifest['diagnostic_study'].update(
        title='Four-weight MPFB isolation repair',
        description='Both clips use the same four-weight repair. The candidate shows finger-specific closure. Experimental anatomy and movement. Handhold and bilateral blocked.',
        baseline_label='Previous closure with repaired weights', candidate_label='Finger-specific closure with repaired weights',
        report='../docs/HAND_CROSS_WEIGHT_REVIEW.md')
    manifest['source_manifest_sha256'] = MANIFEST_SHA
    write_new(out/'manifest.json', manifest)
    identity = sha(out/'manifest.json')
    status = 'PASS' if all(row['technical_pass'] for row in validation) else 'PARTIAL'
    write_new(out/'lab-validation.json', dict(schema='hand-lab-validation/1', manifest_sha256=identity, status=status, cases=validation))
    write_new(out/'web-browser.json', dict(manifest_sha256=identity, cases=browser))
    write_new(out/'cross-weight-validation.json', dict(status=status, manifest_sha256=identity,
              source_manifest_sha256=MANIFEST_SHA, source_script_sha256=sha(Path(__file__)), cases=reports,
              scope='Certified source and binary-only weight derivative. Left deformation and collision evidence carries over through exact preservation at all relevant decoded phases. Patched right-hand surface measured independently. Human approval pending.'))
    shutil.copytree(source/'licenses', out/'licenses')
    shutil.copy2(source/'ATTRIBUTION.md', out/'ATTRIBUTION.md')
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    raise SystemExit(0 if build(parser.parse_args().run) == 'PASS' else 2)
