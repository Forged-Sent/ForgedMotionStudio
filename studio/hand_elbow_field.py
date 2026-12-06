"""Map posed elbow folds and separate local bone contraction from weight gradients."""

import argparse
from collections import defaultdict
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from hand_capabilities import digest, output_path
from hand_elbow_diagnostics import UPPER, arm_crossing_pairs, bind_frames, read_previous, vertex_influences
from hand_elbow_recovery import local_skin_support
from hand_grip_transport import ELBOW, TransportStudy
from hand_index_feasibility import write_json
from head_support_validate import segment_triangle_hits


DEFAULT = 'elbow-calibration-reviewed'
PREVIOUS = output_path('mpfb-elbow-recovery-reviewed')
ARCHIVE = {'diagnosis.json':'f3b3b57a121d5c9eb0b0735fc66e2a5e2a452fa4bff6b50b478731e23e9575c9',
           'gate-a.json':'6ab7fee8b4e25bed51b0c7bcf48351f07b391d764a6f1288d9e0ebdef3409f1e'}


def fold_clusters(tri, weld, pairs):
    """Join implicated faces by a welded edge or an observed crossing."""
    ids = np.unique(pairs)
    index = {int(v):i for i,v in enumerate(ids)}
    links = [(index[a], index[b]) for a,b in pairs]
    owners = {}
    for face in ids:
        corners = weld[tri[face]]
        for a,b in zip(corners, np.roll(corners, -1)):
            key = tuple(sorted((a,b)))
            i = index[face]
            links.append((i, owners.setdefault(key, i)))
    rows, cols = np.array(links).T
    graph = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(ids),len(ids)))
    _, labels = connected_components(graph, directed=False)
    groups = defaultdict(list)
    for i,(a,b) in enumerate(pairs):
        groups[labels[index[a]]].append(i)
    return sorted(groups.values(), key=lambda group:(-len(group),group[0]))


def crossing_depth(points, tri, pairs):
    """Maximum smaller endpoint-plane distance among actual piercing edges (metres)."""
    a,b = (points[tri[pairs[:,i]]] for i in (0,1))
    depth = np.zeros(len(pairs))
    for source, target in ((a,b),(b,a)):
        normal = np.cross(target[:,1]-target[:,0], target[:,2]-target[:,0])
        normal /= np.maximum(1e-30,np.linalg.norm(normal,axis=1))[:,None]
        distance = abs(np.einsum('nvc,nc->nv',source-target[:,:1],normal))
        for i in range(3):
            j = (i+1)%3
            hit,_ = segment_triangle_hits(source[:,i],source[:,j],target,proper=True)
            depth = np.maximum(depth, hit*np.minimum(distance[:,i],distance[:,j]))
    return depth


def audit(study):
    for name, sha in ARCHIVE.items():
        if digest(PREVIOUS/name) != sha:
            raise ValueError(f'Prior elbow evidence changed: {name}')
    old = json.loads((PREVIOUS/'diagnosis.json').read_bytes())
    history = read_previous(study)
    case, tri, weld = study.base, study.tri, study.grip.study.weld
    data = case['data']
    attrs = data['attributes']
    raw, held = attrs['POSITION'].astype(float), case['posed']
    proper,pairs = arm_crossing_pairs(held,tri,weld,study.groups)
    np.testing.assert_array_equal(pairs,[r['faces'] for r in old['crossing_pairs'] if r['held']])
    support = local_skin_support(study,data)
    depth = crossing_depth(held,tri,pairs)
    groups = []
    for group in fold_clusters(tri,weld,pairs):
        hits = pairs[group]
        corners = tri[np.unique(hits)]
        xyz = held[corners].reshape(-1,3)
        regions = {str(f):sorted({name for i in tri[f] for name,_ in vertex_influences(data,i)}) for f in np.unique(hits)}
        groups.append(dict(pairs=hits.tolist(),faces=regions, vertices=np.unique(corners).tolist(),
            centroid_m=xyz.mean(axis=0).tolist(),bounds_m=[xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()],
            max_straddle_m=float(depth[group].max()), immutable_pairs_on_mixed_support=hits[~support[tri[hits]].any(axis=(1,2))].tolist()))
    slots = [data['names'].index(n) for n in (UPPER, ELBOW)]
    joint_ids = [data['joints'][i] for i in slots]
    matrices = [case['world'][i] @ data['ibm'][slot] for i,slot in zip(joint_ids,slots)]
    A,B = matrices
    w = ((attrs['JOINTS_0']==slots[1])*attrs['WEIGHTS_0']).sum(axis=1).astype(float)
    edge_rows = []
    for ends in study.reference_witness['elbow']['compressed']:
        i,j = ends
        if not support[ends].all():
            raise ValueError('Unexpected witness outside the exclusive two-bone transition')
        delta = raw[j]-raw[i]
        rest = np.linalg.norm(delta)
        mid = np.r_[(raw[j]+raw[i])/2,1.]
        mean = (w[i]+w[j])/2
        op = ((1-mean)*A+mean*B)[:3,:3]
        constant = op @ delta
        gradient = (w[j]-w[i])*((B-A)@mid)[:3]
        actual = held[j]-held[i]
        np.testing.assert_allclose(constant+gradient,actual,rtol=0,atol=3e-7)
        edge_rows.append(dict(vertices=ends,weights_lower=w[ends].tolist(),rest_m=float(rest),
            weight_difference_per_m=float((w[j]-w[i])/rest), joint_ids=joint_ids,
            singular_values=np.linalg.svd(op,compute_uv=False).tolist(),
            uniform_blend_ratio=float(np.linalg.norm(constant)/rest), actual_ratio=float(np.linalg.norm(actual)/rest),
            gradient_vector_m=gradient.tolist(), uniform_vector_m=constant.tolist()))
    bind = bind_frames(study)
    return dict(checkpoint='9bdf652', source_sha256=digest(PREVIOUS/'control.glb'), archive_sha256=ARCHIVE,
        proper_before_margin=proper, qualified_pairs=len(pairs), support_vertices=int(support.sum()),
        clusters=groups, edge_terms=edge_rows, bind_reconstruction_m=old['bind_vertex_reconstruction_error_m'],
        joints={name:dict(node=i,skin_slot=slot,bind_world=bind[i].tolist(),inverse_bind=data['ibm'][slot].tolist(),
            held_world=case['world'][i].tolist(), skin_operator=m.tolist())
            for name,i,slot,m in zip((UPPER,ELBOW),joint_ids,slots,matrices)},
        angle_history=[dict(flexion_deg=r['elbow_flexion_deg'],crossings=r['arm_self_crossings']['margin'],
            compressed=r['elbow_deformation']['below_half'],min_edge=r['elbow_deformation']['minimum'])
            for r in history['samples']])


def main(run):
    out = output_path(run)
    out.mkdir()
    result = audit(TransportStudy())
    write_json(out/'diagnosis.json',result)
    print('Fold cluster sizes:',[len(g['pairs']) for g in result['clusters']])
    print('Pairs outside mixed support:',sum(len(g['immutable_pairs_on_mixed_support']) for g in result['clusters']))
    ratios = [e['uniform_blend_ratio'] for e in result['edge_terms']]
    print('Uniform-weight edge ratio range:',min(ratios),max(ratios))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default=DEFAULT)
    main(parser.parse_args().run)
