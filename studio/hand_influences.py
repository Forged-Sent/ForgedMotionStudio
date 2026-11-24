"""Read-only, hash-bound diagnosis of existing MPFB contact-region influences.

No poses are generated. The sole output is report.json in a fresh bounded run.
Skinning sensitivity identifies which joints can move vertices, not anatomical
quality, a recommended rotation, or a unique cause of deformation.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
from hand_capabilities_validate import (Clip, body, load, masks, posed_vertices,
    preservation, sha, support_surface)
from hand_capabilities import output_path
from head_support_validate import (convex_components, equipment_triangles,
    nearest_surface, surface_gap)

SEEDS = (17123, 56589, 56590)
REFERENCE = ROOT / 'work/reference-media/assets/b191d09c2fd29b5d13da0fbd18b049787cee7d9f79baf93b33b44475a19a21e7.jpg'


def dense_weights(indices, weights, count):
    """Accumulate repeated joint slots rather than silently dropping a weight."""
    indices = np.asarray(indices, int)
    weights = np.asarray(weights, float)
    if (indices.shape != weights.shape or indices.ndim != 2 or not count
            or indices.min() < 0 or indices.max() >= count
            or not np.isfinite(weights).all() or weights.min() < 0):
        raise ValueError('Invalid joint influence arrays')
    dense = np.zeros((len(indices), count))
    np.add.at(dense, (np.arange(len(indices))[:, None], indices), weights)
    return dense


def subtree(root, parents):
    """Descendant closure includes the root; unrelated branches stay excluded."""
    result = {root}
    while True:
        expanded = result | {i for i, parent in parents.items() if parent in result}
        if expanded == result:
            return result
        result = expanded


def neighborhood(rest, triangles, seed, tolerance=1e-8):
    """Include coincident exported seam wedges without welding or editing mesh."""
    rest = np.asarray(rest, float)
    triangles = np.asarray(triangles, int)
    if (seed < 0 or seed >= len(rest) or not np.isfinite(rest).all()
            or tolerance < 0 or not np.isfinite(tolerance)):
        raise ValueError('Invalid neighborhood input')
    aliases = np.flatnonzero(np.max(abs(rest - rest[seed]), axis=1) <= tolerance)
    face_ids = np.flatnonzero(np.isin(triangles, aliases).any(axis=1))
    if not len(face_ids):
        raise ValueError('Contact vertex has no incident triangles')
    faces = triangles[face_ids]
    vertices = np.unique(faces)
    edges = np.unique(np.sort(np.concatenate(
        [faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    return aliases, face_ids, vertices, edges


def edge_measurements(rest, posed, dense, edges, names):
    records = []
    for a, b in edges:
        length = float(np.linalg.norm(rest[b] - rest[a]))
        current = float(np.linalg.norm(posed[b] - posed[a]))
        difference = dense[b] - dense[a]
        records.append(dict(vertices=[int(a), int(b)], rest_length_mm=length*1000,
            posed_length_mm=current*1000, length_ratio=current/length if length > 1e-12 else None,
            ordinary_edge=length >= .0005,
            weight_l1_difference=float(abs(difference).sum()),
            weight_l1_per_rest_mm=float(abs(difference).sum())/(length*1000) if length > 1e-12 else None,
            signed_weight_changes={names[i]: float(x) for i, x in enumerate(difference) if x != 0}))
    return records


def assert_frozen(snapshot):
    changed = [str(path) for path, digest in snapshot.items() if sha(path) != digest]
    if changed:
        raise ValueError('Diagnostic input changed: ' + ', '.join(changed))


def fresh_output(run):
    destination = output_path(run)
    if destination.exists():
        raise FileExistsError('Refusing to overwrite previous diagnostic or baseline evidence')
    return destination


def read_case(run):
    folder = ROOT / 'outputs/hand-capabilities' / run
    manifest_path = folder / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    rows = [row for row in manifest['cases'] if row['id'] == 'one-hand-support']
    if len(rows) != 1 or rows[0]['glb'] != 'one-hand-support.glb' or rows[0].get('supportSurface') != 'shaft':
        raise ValueError('Expected the existing one-hand shaft fixture')
    path = folder / rows[0]['glb']
    if sha(path) != rows[0]['sha256']:
        raise ValueError('Existing fixture does not match its manifest')
    g, b = load(path)
    if any('matrix' in node for node in g['nodes']):
        raise ValueError('Matrix nodes are unsupported by the existing Clip decoder')
    clip = Clip(g, b)
    if clip.duration > 1e-8:
        raise ValueError('Influence investigation requires static fixtures')
    data = body(g, b)
    world = clip.world(0)
    return dict(path=path, manifest_path=manifest_path, manifest=manifest, entry=rows[0],
                g=g, b=b, clip=clip, data=data, world=world, posed=posed_vertices(data, world))


def describe_case(case, dense):
    data, world, clip = case['data'], case['world'], case['clip']
    rest, posed, triangles = data['attributes']['POSITION'], case['posed'], data['tri']
    parts = convex_components(equipment_triangles(case['g'], case['b']))
    matrix = np.asarray(world[clip.by_name['Dumbbell']])
    equipment_local = (np.c_[posed, np.ones(len(posed))] @ np.linalg.inv(matrix).T)[:, :3]
    surface = support_surface(parts, matrix, 'shaft')
    palm = masks(data, 'L')['palm']
    palm_triangles = triangles[np.all(palm[triangles], axis=1)]
    palm_ids = np.unique(palm_triangles)
    distances = nearest_surface(equipment_local[palm_ids], surface)
    records = []
    operators = np.array([world[i] for i in data['joints']]) @ data['ibm']
    names = data['names']
    targets = ([f'finger4-{s}.L' for s in (1, 2, 3)]
        + [f'finger{d}-{s}.L' for d in (2, 3, 5) for s in (2, 3)]
        + [f'metacarpal{d}.L' for d in (1, 2, 3, 4)] + ['finger1-2.L', 'finger1-3.L'])
    all_neighbors = set()
    for seed in SEEDS:
        aliases, face_ids, vertex_ids, edges = neighborhood(rest, triangles, seed)
        all_neighbors.update(vertex_ids.tolist())
        face_rest, face_posed = rest[triangles[face_ids]], posed[triangles[face_ids]]
        def areas(x):
            return np.linalg.norm(np.cross(x[:, 1]-x[:, 0], x[:, 2]-x[:, 0]), axis=1)/2
        rest_areas, posed_areas = areas(face_rest), areas(face_posed)
        active = np.flatnonzero(dense[seed] > 0)
        unblended = np.array([(operators[i] @ np.r_[rest[seed], 1])[:3] for i in active])
        spread = float(np.linalg.norm(unblended[:, None]-unblended[None, :], axis=2).max())
        influences = {}
        for name in targets:
            affected = subtree(clip.by_name[name], clip.parent)
            mass = dense[:, [i in affected for i in data['joints']]].sum(axis=1)
            influences[name] = dict(seed_weight=float(mass[seed]),
                maximum_one_ring_weight=float(mass[vertex_ids].max()),
                one_ring_vertices_with_nonzero_weight=int((mass[vertex_ids] > 0).sum()),
                descendants=[case['g']['nodes'][i]['name'] for i in sorted(affected)])
        records.append(dict(vertex=seed, coincident_seam_vertices=aliases.tolist(),
            rest_position=rest[seed].tolist(), posed_position=posed[seed].tolist(),
            weights={names[i]: float(dense[seed, i]) for i in active},
            maximum_unblended_influence_separation_mm=spread*1000,
            actual_shaft_surface_distance_mm=float(nearest_surface(equipment_local[[seed]], surface)[0]*1000),
            incident_triangle_ids=face_ids.tolist(), one_ring_vertices=vertex_ids.tolist(),
            triangles=[dict(index=int(i), vertices=triangles[i].tolist(), rest_area_mm2=float(a*1e6),
                posed_area_mm2=float(b*1e6), area_ratio=float(b/a) if a > 1e-12 else None)
                for i, a, b in zip(face_ids, rest_areas, posed_areas)],
            edge_gradients=edge_measurements(rest, posed, dense, edges, names),
            joint_subtree_influences=influences))
    return dict(path=case['path'].relative_to(ROOT).as_posix(), sha256=sha(case['path']),
        actual_palm_shaft_surface_gap_mm=surface_gap(equipment_local[palm_triangles], surface)*1000,
        nearest_palm_vertex=int(palm_ids[np.argmin(distances)]), vertices=records,
        recorded_rig_dofs={name: case['manifest']['rig_degrees_of_freedom'].get(name)
            for name in targets + ['finger1-1.L', 'wrist.L']},
        dof_scope='Recorded producer rotation modes/locks/constraints; not physiological ranges or Blender limit evaluation.'), sorted(all_neighbors)


def main(run='closure-influences'):
    destination = fresh_output(run)
    paths = [Path(__file__), ROOT/'studio/hand_capabilities_validate.py',
        ROOT/'studio/hand_capabilities.py', ROOT/'studio/head_support_validate.py', ROOT/'pipeline/qa_glb.py',
        ROOT/'studio/heatsy_gltf.py', REFERENCE,
        ROOT/'outputs/hand-capabilities/thumb-support20/limiter-analysis-verified.json',
        ROOT/'outputs/hand-capabilities/cup-shaft/capture/reviewed/one-hand-support-three-960.png']
    for run in ('thumb-support20', 'cup-shaft'):
        paths.extend(ROOT/'outputs/hand-capabilities'/run/name for name in ('manifest.json', 'one-hand-support.glb'))
    snapshot = {path: sha(path) for path in paths}
    if snapshot[REFERENCE] != 'b191d09c2fd29b5d13da0fbd18b049787cee7d9f79baf93b33b44475a19a21e7':
        raise ValueError('Inspected reference changed')
    cases = [read_case(run) for run in ('thumb-support20', 'cup-shaft')]
    preserved = preservation(cases[1]['data'], cases[0]['data'])
    np.testing.assert_array_equal(equipment_triangles(cases[0]['g'], cases[0]['b']),
                                  equipment_triangles(cases[1]['g'], cases[1]['b']))
    preserved['equipment_triangles_identical'] = True
    data = cases[0]['data']
    dense = dense_weights(data['attributes']['JOINTS_0'], data['attributes']['WEIGHTS_0'], len(data['joints']))
    results = [describe_case(case, dense) for case in cases]
    neighbors = sorted(set(results[0][1]) | set(results[1][1]))
    delta = np.linalg.norm(cases[1]['posed'] - cases[0]['posed'], axis=1)
    report = dict(schema='hand-influences/1', status='DIAGNOSTIC_COMPLETE',
        revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        tool_versions=dict(python=sys.version.split()[0], numpy=np.__version__),
        inputs={path.relative_to(ROOT).as_posix(): value for path, value in snapshot.items()},
        pose_modified=False, preservation=preserved, cases=[r[0] for r in results],
        seed_scope='56589/56590 are inherited coincident envelope-limiter seeds from thumb-support20/limiter-analysis-verified.json; this diagnostic does not independently rediscover an envelope maximum. Actual nearest palm vertex is independently measured for each existing exported equipment transform.',
        comparison=dict(seed_displacement_mm={str(i): float(delta[i]*1000) for i in SEEDS},
            maximum_union_one_ring_displacement_mm=float(delta[neighbors].max()*1000),
            union_one_ring_vertices=neighbors),
        reference_observation=dict(id='ref.eb00db6a14bb',
            inspected_source=REFERENCE.relative_to(ROOT).as_posix(),
            observation='Visible palms lie under lower corners of the upper hex head; fingers follow outer sides. Thumb contact surfaces are obscured.',
            limitation='Two-hand upper-head photo is not a matched one-hand horizontal shaft reference; no hidden contacts or skeletal angles inferred.',
            inspection='Original cached photo and current cup-shaft three-quarter 960 image inspected by assistant on 2026-11-23; rerunning this script does not constitute new visual review.'),
        limits=['Influence zeros establish immobility only under this fixed linear-skinning hierarchy and unchanged upstream joints.',
            'Ring/distal closure may change silhouette and collision or equipment placement indirectly even when contact-region vertices have zero direct influence.',
            'Weight gradients and unblended operator separation are measurements, not anatomy acceptance or proof that weights rather than topology/proportions are defective.',
            'Coincident rest-position aliases are included within 1e-8 m for seam coverage, without welding geometry.',
            'No altered pose, angle sweep, stability/force calculation, or new collision acceptance is performed.'],
        human_approval='PENDING', anatomical_approval=False, bilateral_allowed=False)
    assert_frozen(snapshot)
    destination.mkdir(parents=True, exist_ok=False)
    with (destination/'report.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(status=report['status'], report=str(destination/'report.json'),
                         seed_displacement_mm=report['comparison']['seed_displacement_mm'])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='closure-influences')
    main(parser.parse_args().run)
