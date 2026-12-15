"""Rebuild the sealed MPFB held checkpoint and map its crease and wider-arm witnesses."""

import argparse
from copy import copy
from pathlib import Path
import platform
import shutil

import numpy as np
import scipy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from hand_capabilities import ROOT, digest, output_path
from hand_contact_alignment import case_data, static_morphed_body
from hand_elbow_diagnostics import vertex_influences
from hand_elbow_field import crossing_depth, fold_clusters
from hand_elbow_surface import DEFAULT, PRIOR, SEED_SHA, SurfaceField, read
from hand_elbow_surface_trial import hits
from hand_elbow_surface_weights import run_joint
from hand_elbow_weights import separating_axes
from hand_grip_motion import parity_samples
from hand_index_feasibility import write_json


SOURCE = output_path(DEFAULT)
SEAL_SHA = '1911be0e50ac94241fe868ebfa2bb1cad1a74cd5b4c9c971379286b333971c99'
MEASUREMENTS = ('placement-measurement.json', 'weights-measurement.json')


def checked_seal():
    if digest(SOURCE / 'validation.json') != SEAL_SHA:
        raise ValueError('Full-surface checkpoint seal changed')
    return read(SOURCE / 'validation.json')['evidence_sha256']


def verify(folder, expected, names):
    for name in names:
        if digest(folder / name) != expected[name]:
            raise ValueError(f'Checkpoint fingerprint mismatch for {folder.name}/{name}')


def ring_distances(welded_tri, roots):
    n = int(welded_tri.max()) + 1
    start = welded_tri.ravel()
    end = np.roll(welded_tri, -1, axis=1).ravel()
    graph = coo_matrix((np.ones(len(start)), (start, end)), shape=(n, n)).tocsr()
    return dijkstra(graph, directed=False, unweighted=True, min_only=True, indices=roots)


def wider_rows(points, prepared, weld, rings, witnesses):
    edges, rest, _, _ = prepared
    posed = np.linalg.norm(points[edges[:, 1]] - points[edges[:, 0]], axis=1)
    ratios = posed / rest
    rows = []
    for name, limit, mask in [('compressed', .5, ratios < .5), ('stretched', 2., ratios > 2.)]:
        np.testing.assert_array_equal(edges[mask], witnesses[name])
        for edge_id in np.flatnonzero(mask):
            edge = edges[edge_id]
            weld_ids = weld[edge]
            # Reverse triangle inequality bounds how much the endpoints must move in total.
            deficit = abs(posed[edge_id] - limit * rest[edge_id])
            rows.append(dict(violation=name, eligible_edge_index=int(edge_id), vertices=edge.tolist(),
                             welds=weld_ids.tolist(), rings_from_crease=rings[weld_ids].astype(int).tolist(),
                             bind_length_m=float(rest[edge_id]), held_length_m=float(posed[edge_id]),
                             ratio=float(ratios[edge_id]), minimum_total_endpoint_travel_m=float(deficit)))
    return rows


def crease_rows(study, case, pairs, qualified):
    field = copy(study.field)
    tri, weld = study.tri, study.weld
    points = case['posed']
    data = case['data']
    attrs = data['attributes']
    field.raw = static_morphed_body(case['g'], case['b'], data)['attributes']['POSITION']
    field.operators = [case['world'][data['joints'][i]] @ data['ibm'][i] for i in field.slots]
    field.w = ((attrs['JOINTS_0'] == field.slots[1]) * attrs['WEIGHTS_0']).sum(axis=1)
    ordered, axes = field.planes(pairs)
    bend_axis = dict(zip(map(tuple, ordered), axes))
    a, b = (points[tri[pairs[:, i]]] for i in (0, 1))
    gaps, near_axes = separating_axes(a, b)
    depths = crossing_depth(points, tri, pairs)
    rows = []
    groups = []
    welded_tri = weld[tri]
    for cluster_id, members in enumerate(fold_clusters(tri, weld, pairs)):
        faces = np.unique(pairs[members])
        core = np.unique(welded_tri[faces])
        one_ring = np.flatnonzero(np.isin(welded_tri, core).any(axis=1))
        groups.append(dict(id=cluster_id, faces=faces.tolist(), welds=core.tolist(),
                           one_ring_faces=one_ring.tolist(), pair_count=len(members)))
        for i in members:
            key = tuple(pairs[i])
            n = bend_axis.get(key)
            rows.append(dict(faces=pairs[i].tolist(), cluster=cluster_id, above_margin=key in qualified,
                             corners=tri[pairs[i]].tolist(), welds=welded_tri[pairs[i]].tolist(),
                             straddle_m=float(depths[i]), nearest_world_axis=near_axes[i].tolist(),
                             nearest_signed_gap_m=float(gaps[i]),
                             bend_ordered_world_axis=None if n is None else n.tolist(),
                             bend_ordered_signed_gap_m=None if n is None else float((b[i] @ n).min() - (a[i] @ n).max())))
    return sorted(rows, key=lambda row: row['faces']), groups


def skin_operators(case, ids, weld):
    data = case['data']
    attrs = data['attributes']
    raw = attrs['POSITION']
    x = static_morphed_body(case['g'], case['b'], data)['attributes']['POSITION']
    slots = attrs['JOINTS_0'][ids].astype(int)
    weights = attrs['WEIGHTS_0'][ids]
    world = np.asarray([case['world'][i] for i in data['joints']])
    inverse_bind = data['ibm']
    operators = world @ inverse_bind
    blended = np.einsum('ns,nsij->nij', weights, operators[slots])
    recovered = np.einsum('nij,nj->ni', blended[:, :3], np.c_[x[ids], np.ones(len(ids))])
    np.testing.assert_allclose(case['posed'][ids], recovered, rtol=0., atol=2e-12)
    singular = np.linalg.svd(blended[:, :3, :3], compute_uv=False)
    vertices = []
    for i, idx in enumerate(ids):
        vertices.append(dict(id=int(idx), weld=int(weld[idx]), bind_m=raw[idx].tolist(), preskin_m=x[idx].tolist(),
                             held_world_m=case['posed'][idx].tolist(), influences=vertex_influences(data, idx),
                             world_linear_singular_values=singular[i].tolist()))
    joints = []
    for slot in np.unique(slots[weights > 0]):
        joints.append(dict(slot=int(slot), node=int(data['joints'][slot]), name=data['names'][slot],
                           bind_world=np.linalg.inv(inverse_bind[slot]).tolist(),
                           inverse_bind=inverse_bind[slot].tolist(), held_world=world[slot].tolist(),
                           skin_operator=operators[slot].tolist()))
    return vertices, joints


def diagnose(folder, study):
    expected = checked_seal()
    verify(folder, expected, (*MEASUREMENTS, 'joint.glb', 'joint-measurement.json'))
    verify(SOURCE, expected, ('neighborhood.npz',))
    with np.load(SOURCE / 'neighborhood.npz') as archive:
        np.testing.assert_array_equal(archive['pairs'], study.pairs)
    row = read(folder / 'joint-measurement.json')
    case = case_data(folder / 'joint.glb')
    points = case['posed']
    # The existing static consumer harness opens the case named "control".
    # Keep the original GLB filename and hash in the one-case manifest.
    manifest = read(SOURCE / 'manifest.json')
    if digest(SOURCE / 'manifest.json') != read(SOURCE / 'validation.json')['manifest_sha256']:
        raise ValueError('Checkpoint manifest changed')
    entry = next(c.copy() for c in manifest['cases'] if c['id'] == 'joint')
    entry.update(id='control', name='Reproduced held joint checkpoint')
    manifest['cases'] = [entry]
    write_json(folder / 'manifest.json', manifest)
    reference = parity_samples(folder, entry, [(0., case['world'], points)], study.study.grip)
    write_json(folder / 'parity-samples.json', dict(manifest_sha256=digest(folder / 'manifest.json'),
                                                   cases=[reference]))
    pairs, margin = hits(points, study.tri, study.pairs)
    np.testing.assert_array_equal(pairs, row['expanded']['raw'])
    np.testing.assert_array_equal(margin, row['expanded']['margin'])
    crease, clusters = crease_rows(study, case, pairs, set(map(tuple, margin)))
    core_ids = np.unique(study.tri[pairs])
    rings = ring_distances(study.weld[study.tri], np.unique(study.weld[core_ids]))
    wider = wider_rows(points, study.boundary, study.weld, rings, row['boundary_witnesses'])
    ids = np.union1d(core_ids, [i for edge in wider for i in edge['vertices']])
    vertices, joints = skin_operators(case, ids, study.weld)
    grip = row['geometry']['grip']['contacts']
    patch_ids = {name: patch['patch_faces'] for name, patch in grip.items()}
    protected = ('ATTRIBUTION.md', *(p.relative_to(SOURCE).as_posix() for p in sorted((SOURCE/'licenses').iterdir())))
    for name in protected:
        target = folder / name
        target.parent.mkdir(exist_ok=True)
        with (SOURCE / name).open('rb') as source, target.open('xb') as dest:
            shutil.copyfileobj(source, dest)
    write_json(folder / 'witnesses.json', dict(
        source_commit='825298b', source_model= str((PRIOR/'combined.glb').relative_to(ROOT).as_posix()),
        source_model_sha256=SEED_SHA, source_seal_sha256=SEAL_SHA,
        inputs={name: expected[name] for name in (*MEASUREMENTS, 'neighborhood.npz')},
        reproduced={name: expected[name] for name in ('joint.glb', 'joint-measurement.json')},
        attribution={name: digest(folder / name) for name in protected},
        tools=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                   diagnostic_sha256=digest(Path(__file__))),
        scopes=dict(raw=len(pairs), margin=len(margin), original_raw=row['expanded']['historical_original_raw'],
                    supplemental_only_raw=row['expanded']['historical_supplemental_raw'],
                    torso_raw=row['expanded']['torso_raw'], wider=row['geometry']['swivel_boundary']),
        connected_crease_clusters=clusters, crease_pairs=crease, wider_failing_edges=wider,
        vertices=vertices, joints=joints, six_contact_patches=patch_ids,
        scope='Skin operators join through vertex influences by joint name. Each matrix maps a column '
              'vector from effective pre-skin position to world space. Cluster links are shared welded '
              'edges or a measured crossing. Ring counts are shortest welded edge paths. A larger '
              'signed axis gap means greater separation of the two projected triangles. Neither axis '
              'establishes a jointly feasible displacement. Endpoint travel is a necessary length bound.'))
    print('Verified joint checkpoint. Crease clusters:', [g['pair_count'] for g in clusters])
    print('Crossings, wider strain edges, contact patch counts:', len(pairs), len(wider),
          {name: len(faces) for name, faces in patch_ids.items()})


def main(run):
    expected = checked_seal()
    verify(SOURCE, expected, MEASUREMENTS)
    folder = output_path(run)
    folder.mkdir()
    study = SurfaceField()
    for name in MEASUREMENTS:
        shutil.copyfile(SOURCE / name, folder / name)
    run_joint(folder, study)
    diagnose(folder, study)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='elbow-held-diagnosis', help='A new output run name')
    main(parser.parse_args().run)
