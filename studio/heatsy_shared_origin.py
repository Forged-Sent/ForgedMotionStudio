"""Build one contact-constrained shared pelvic attachment on the thigh-basis control."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from heatsy_sartorius import CONTROL, CONTROL_SHA, PART, SOURCE_SHA, run_folder, write_derivative
from heatsy_shared_collision import TFL, constraints, inputs
from heatsy_thigh_basis import SAMPLE_SHA
from heatsy_validate import sha


def shared_field(source, control, constraints):
    tri = source['triangles']
    ids = source['attrs']['_PART_ID'].ravel()
    selected = np.flatnonzero(np.isin(ids, [PART, TFL]))
    subset = tri[np.isin(tri[:, 0], selected)]
    pelvis = source['names'].index('pelvis')
    cap = selected[source['weights'][selected, pelvis] == 1]
    opposing = np.unique(tri[constraints['standing_opposing_tfl_faces']])
    if (len(cap) != 91 or not len(opposing) or np.any(ids[opposing] != TFL) or
            np.any(source['weights'][opposing, pelvis] <= .5)):
        raise ValueError('Shared frame requires source pelvic support on the entire opposing patch')
    anchors = np.union1d(cap, opposing)
    external = np.unique(tri[constraints['external_contact_faces']])
    rest = source['positions']
    # Keep each distal muscle at the original field, starting at the midpoint
    # of its tendon-free height span. Also keep the observed external contact
    # triangles still wherever their corners are free of the rigid attachment.
    distal = []
    for part in (PART, TFL):
        vertices = selected[ids[selected] == part]
        belly_y = rest[vertices[source['attrs']['_TENDON'][vertices, 0] == 0], 1]
        distal.extend(vertices[rest[vertices, 1] <= (belly_y.min()+belly_y.max())/2])
    protect = np.setdiff1d(np.union1d(external, distal), anchors)
    if not np.isin(protect, selected).all():
        raise ValueError('Contact constraints refer to external vertices')

    # Intersecting faces at bind connect their closest pair of material
    # vertices. These links couple *weight interpolation*, leaving the two
    # distinct anatomical surfaces and their original coordinates intact.
    links = []
    for a, b in constraints['bind_interface_pairs']:
        x, y = tri[a], tri[b]
        distances = np.linalg.norm(rest[x, None] - rest[y], axis=2)
        i, j = np.unravel_index(distances.argmin(), distances.shape)
        links.append([x[i], y[j]])
    edges = np.column_stack((subset.ravel(), np.roll(subset, -1, axis=1).ravel()))
    edges = np.unique(np.sort(np.vstack((edges, links)), axis=1), axis=0)
    a, b = np.searchsorted(selected, edges).T
    # Source grid is 0.1 mm. Coincident seam vertices retain a finite link.
    conductance = 1/np.maximum(np.linalg.norm(rest[edges[:, 0]]-rest[edges[:, 1]], axis=1), .0001)
    graph = sparse.csr_matrix((np.tile(conductance, 2), (np.r_[a,b], np.r_[b,a])),
                              shape=(len(selected), len(selected)))
    laplacian = sparse.diags(np.asarray(graph.sum(axis=1)).ravel()) - graph
    fixed = np.isin(selected, np.union1d(anchors, protect))
    alpha = np.isin(selected, anchors).astype(float)
    free = ~fixed
    alpha[free] = spsolve(laplacian[free][:, free], -(laplacian[free][:, fixed] @ alpha[fixed]))
    if not np.isfinite(alpha).all() or alpha.min() < -1e-10 or alpha.max() > 1+1e-10:
        raise ValueError('Invalid bounded interpolation on the shared contact graph')
    alpha = np.clip(alpha, 0, 1)
    rows = selected[alpha > 0]
    field = control['weights'][rows] * (1-alpha[alpha > 0, None])
    field[:, pelvis] += alpha[alpha > 0]
    if np.count_nonzero(field, axis=1).max() > 4:
        raise ValueError('Shared support exceeds four glTF influences')
    recipe = dict(parts=[PART,TFL], side='left', method=__doc__, parent_sha256=CONTROL_SHA,
                  source_roundtrip_sha256=SOURCE_SHA, cap_vertices=cap.tolist(),
                  opposing_patch_vertices=opposing.tolist(), extra_rigid_vertices=np.setdiff1d(anchors, cap).tolist(),
                  preserved_vertices=protect.tolist(), external_contact_anchor_overlap=np.intersect1d(external, anchors).tolist(),
                  shared_graph_edges=len(set(tuple(sorted(pair)) for pair in links)), changed_region=rows.tolist(),
                  anatomical_approval=False, movement_approved=False)
    return rows, field, recipe


def build(name):
    control, source, tri, ids, local = inputs()
    if sha(CONTROL/'sample-indices.json') != SAMPLE_SHA:
        raise ValueError('Unexpected native sample')
    out = run_folder(name)
    out.mkdir(parents=True, exist_ok=False)
    constraints(out, control, source, tri, ids, local)
    contacts = out/'control-contacts.json'
    rows, field, recipe = shared_field(source, control, json.loads(contacts.read_bytes()))
    recipe.update(contact_sha256=sha(contacts), source_code_sha256={
        name:sha(Path(__file__).with_name(name)) for name in
        ('heatsy_shared_collision.py', 'heatsy_sartorius_crossings.py', 'heatsy_repair_intersections.py',
         'heatsy_sartorius.py')})
    write_derivative(out, control, rows, field, recipe, Path(__file__))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
