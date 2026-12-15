"""Trace every elbow transition failure back to the protected MPFB skin."""

import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial.transform import Rotation

from hand_capabilities import digest, output_path, unit
from hand_capabilities_validate import posed_vertices
from hand_grip_transport import ELBOW, PRIOR, TransportStudy, rigid_frame
from hand_index_feasibility import write_json
from hand_index_pad_corrective import unique_edges
from head_support_validate import box_pairs, segment_triangle_hits


CHECKPOINT = '6e82b87'
PREVIOUS = output_path('grip-articulated-transport')
PRIOR_PINS = {
    'attachment.json': '73c5c9a260db474cb50d5d34d9d054616eee1d22efe09ee8da5d7964c5c44b7b',
    'transport-validation.json': 'd435d01c05ed1007c30a14695a6992a3083756b3edd4c5eb7a27d8b7e714c043',
    'consumer-validation.json': '27711e6bd79012cc14704930fe0422635d0f07bf9f26a3422ea6714864b44c1b',
    'preservation.json': '7bd58570231fa3b9197f356eac9697f8fc5f757fad261b0058c65088a45021a5',
}
UPPER = 'upperarm02.L'
DISTAL = 'lowerarm02.L'


def crossing_flags(points, faces, pairs):
    """Use the inherited noncoplanar paired triangle tests and 0.1 mm margin."""
    found, margin = np.zeros(len(pairs), dtype=bool), np.zeros(len(pairs), dtype=bool)
    for start in range(0, len(pairs), 8192):
        block = slice(start, start+8192)
        a = points[faces[pairs[block, 0]]]
        b = points[faces[pairs[block, 1]]]
        for i in range(3):
            for left, right in ((a, b), (b, a)):
                hit, deep = segment_triangle_hits(left[:, i], left[:, (i+1)%3], right, proper=True)
                found[block] |= hit
                margin[block] |= deep
    return found, margin


def arm_crossing_pairs(points, faces, weld, groups):
    """Return exact face IDs for the same groups and weld exclusions as transport."""
    triangles = points[faces]
    work = []
    for i, j in ((0, 1), (0, 2), (1, 2), (2, 2)):
        a, b = groups[i], groups[j]
        pairs = box_pairs(triangles[a], triangles[b])
        if i == j:
            pairs = pairs[pairs[:, 0] < pairs[:, 1]]
        work.append(np.column_stack((a[pairs[:, 0]], b[pairs[:, 1]])))
    pairs = np.sort(np.concatenate(work), axis=1)
    a, b = weld[faces[pairs[:, 0]]], weld[faces[pairs[:, 1]]]
    pairs = pairs[~np.any(a[:, :, None] == b[:, None, :], axis=(1, 2))]
    any_hit, gated = crossing_flags(points, faces, pairs)
    return int(any_hit.sum()), np.asarray(sorted(map(tuple, pairs[gated])), dtype=int).reshape(-1, 2)


def read_previous(study):
    if any(digest(PREVIOUS/name) != sha for name, sha in PRIOR_PINS.items()):
        raise ValueError('Archived articulated evidence changed')
    sealed = json.loads((PRIOR/'validation.json').read_bytes())
    static = next(row for row in sealed['cases'] if row['id'] == 'control')
    if (not static['technical_pass'] or not all(digest(PRIOR/name)==sha for name, sha in sealed['evidence_sha256'].items()) or
            static['glb_sha256'] != digest(PRIOR/'control.glb')):
        raise ValueError('The static grip seal did not verify')
    attachment = json.loads((PREVIOUS/'attachment.json').read_bytes())
    recovered = study.record_attachment()
    for key in ('wrist_from_palm', 'palm_from_equipment'):
        np.testing.assert_array_equal(attachment[key], recovered[key])
    validated = json.loads((PREVIOUS/'transport-validation.json').read_bytes())
    consumers = json.loads((PREVIOUS/'consumer-validation.json').read_bytes())
    if [(r['offset_degrees'], r['export_sha256']) for r in validated['samples']] != [
            (r['offset_deg'], r['glb_sha256']) for r in consumers['pose_gltf']]:
        raise ValueError('Prior transport and import records describe different assets')
    return validated


def vertex_influences(data, idx):
    attrs = data['attributes']
    names = data['names']
    return sorted(((names[j], float(w)) for j, w in zip(attrs['JOINTS_0'][idx].astype(int), attrs['WEIGHTS_0'][idx]) if w > 0.),
                  key=lambda pair: (-pair[1], pair[0]))


def bind_frames(study):
    return {index:matrix for index, matrix in zip(study.base['data']['joints'], np.linalg.inv(study.base['data']['ibm']))}


def swing(source, target):
    """Shortest proper rotation between stable segment directions."""
    return Rotation.align_vectors([unit(target)], [unit(source)])[0]


def joint_audit(study, bind, old_flex):
    base = study.base
    out = {}
    for name in ('upperarm01.L', UPPER, ELBOW, DISTAL, 'wrist.L'):
        index = study.names[name]
        parent = base['clip'].parent[index]
        row = {}
        for key, frames in (('bind', bind), ('held', base['world']), ('archived_plus20', old_flex['world'])):
            world = np.asarray(frames[index])
            local = np.linalg.solve(frames[parent], world)
            row[key] = dict(world=world.tolist(), local=local.tolist(),
                            local_segment_m=float(np.linalg.norm(local[:3, 3])),
                            local_rotation_xyzw=Rotation.from_matrix(local[:3,:3]).as_quat().tolist())
        out[name] = row
    ids = [study.names[name] for name in (UPPER, ELBOW, DISTAL)]
    a, b = [study.segments(w) for w in (bind, base['world'])]
    rotations = [[Rotation.from_matrix(rigid_frame(w[i])[:3,:3]) for i in ids] for w in (bind, base['world'])]
    bind_upper, bind_lower, _ = rotations[0]
    held_upper, held_lower, _ = rotations[1]
    nominal = held_upper * bind_upper.inv() * bind_lower
    untwisted_lower = swing(nominal.apply(bind_lower.inv().apply(unit(a[1]))), b[1]) * nominal
    relative = held_lower * untwisted_lower.inv()
    roll = float(np.dot(relative.as_rotvec(degrees=True), unit(b[1])))
    return dict(joints=out, proximal_roll_relative_to_bind_swing_deg=roll,
                upper_and_forearm_axis_world=[unit(v).tolist() for v in b])


def source_graph(points, faces, weld):
    _, first = np.unique(weld, return_index=True)
    edges = unique_edges(weld[faces]); a, b = edges.T
    d = np.linalg.norm(points[first[a]]-points[first[b]], axis=1)
    return coo_matrix((d, (a, b)), shape=(len(first), len(first))).tocsr()


def diagnose(study, prior_flex, old_report):
    tri, weld = study.tri, study.grip.study.weld
    data = study.base['data']
    bind = bind_frames(study)
    raw = data['attributes']['POSITION'].astype(float)
    corrected_bind = posed_vertices(study.grip.data, bind)
    bind_reconstruction = float(np.linalg.norm(posed_vertices(data, bind)-raw, axis=1).max())
    held, flexed = study.base['posed'], prior_flex['posed']
    surfaces = {'source_bind':raw, 'corrected_bind':corrected_bind, 'held':held, 'archived_plus20':flexed}
    scans = {name:arm_crossing_pairs(p, tri, weld, study.groups) for name, p in surfaces.items()}
    for key, prior in (('held', old_report['samples'][0]), ('archived_plus20', old_report['samples'][-1])):
        expected = prior['arm_self_crossings']
        if (scans[key][0], len(scans[key][1])) != (expected['proper'], expected['margin']):
            raise ValueError('Tangential witness scan disagrees with baseline crossing gate')
    elbow_id = study.names[ELBOW]
    radial = raw[study.mixed_weights] - bind[elbow_id][:3,3]
    axis = unit(study.segments(bind)[1])
    radius = np.linalg.norm(radial - (radial @ axis)[:,None]*axis, axis=1)
    local_distance = 2.*float(np.quantile(radius, .90))
    graph = source_graph(raw, tri, weld)
    _, labels = connected_components(graph, directed=False)
    pairs = np.array(sorted(set(map(tuple, scans['held'][1])) | set(map(tuple, scans['archived_plus20'][1]))))
    present = {name:set(map(tuple, pair_ids)) for name, (_, pair_ids) in scans.items()}
    bind_hits, _ = crossing_flags(raw, tri, pairs)
    corrected_bind_hits, _ = crossing_flags(corrected_bind, tri, pairs)
    pair_rows = []
    for i, (a, b) in enumerate(pairs):
        ends = weld[tri[[a,b]]]
        dist = dijkstra(graph, directed=False, indices=ends[0], limit=local_distance)[:,ends[1]].min()
        if bind_hits[i]:
            kind = 'source_surface_intersection'
        elif corrected_bind_hits[i]:
            kind = 'pre_skin_corrective_intersection'
        elif np.isfinite(dist):
            kind = 'local_skin_fold_under_pose'
        else:
            kind = 'pose_induced_surface_proximity'
        pair_rows.append(dict(faces=[int(a), int(b)], vertex_ids=tri[[a,b]].tolist(), classification=kind,
            same_welded_shell=bool(labels[ends[0,0]] == labels[ends[1,0]]),
            bound_surface_path_m=float(dist) if np.isfinite(dist) else None,
            bind_proper_crossing=bool(bind_hits[i]), corrected_bind_proper_crossing=bool(corrected_bind_hits[i]),
            held=(a,b) in present['held'], archived_plus20=(a,b) in present['archived_plus20'],
            held_face_centroids_m=held[tri[[a,b]]].mean(axis=1).tolist()))

    edges, rest_length, _, _ = study.transition
    angles = (('held', held), ('archived_plus20', flexed))
    ratios = {name:np.linalg.norm(p[edges[:,1]]-p[edges[:,0]], axis=1)/rest_length for name, p in angles}
    mask = (ratios['held'] < .5) | (ratios['archived_plus20'] < .5)
    if (int((ratios['held']<.5).sum()), int((ratios['archived_plus20']<.5).sum())) != (21, 39):
        raise ValueError('Compressed-edge witnesses did not reproduce the archived geometry')
    operators = {name:study.base['world'][study.names[name]] @ data['ibm'][data['names'].index(name)] for name in (UPPER, ELBOW)}
    edge_rows = []
    for k in np.flatnonzero(mask):
        ids = edges[k]
        single_bone = {}
        for name, transform in operators.items():
            difference = raw[ids[1]] - raw[ids[0]]
            single_bone[name] = float(np.linalg.norm(transform[:3,:3] @ difference)/rest_length[k])
        edge_rows.append(dict(vertices=ids.tolist(), rest_m=float(rest_length[k]),
            held_ratio=float(ratios['held'][k]), plus20_ratio=float(ratios['archived_plus20'][k]),
            held=bool(ratios['held'][k]<.5), archived_plus20=bool(ratios['archived_plus20'][k]<.5),
            single_operator_held_ratios=single_bone, classification='two_bone_skin_blend_compression'))
    involved = sorted({idx for row in pair_rows for face in row['vertex_ids'] for idx in face} |
                      {idx for row in edge_rows for idx in row['vertices']})
    witnesses = {str(i):dict(influences=vertex_influences(data,i), source_m=raw[i].tolist(), held_m=held[i].tolist(),
                             plus20_m=flexed[i].tolist()) for i in involved}
    summary = {name:dict(proper=proper, margin=len(p)) for name,(proper,p) in scans.items()}
    summary['held']['classes'] = dict(Counter(r['classification'] for r in pair_rows if r['held']))
    summary['archived_plus20']['classes'] = dict(Counter(r['classification'] for r in pair_rows if r['archived_plus20']))
    summary['archived_plus20']['new_pairs'] = len(present['archived_plus20'] - present['held'])
    summary['archived_plus20']['cleared_pairs'] = len(present['held'] - present['archived_plus20'])
    return dict(schema='mpfb-elbow-diagnostics/1', checkpoint=CHECKPOINT, prior_evidence_sha256=PRIOR_PINS,
        bind_vertex_reconstruction_error_m=bind_reconstruction, max_prior_corrective_on_witnesses_m=float(
            np.linalg.norm(study.grip.data['attributes']['POSITION'][involved]-raw[involved],axis=1).max()),
        topology_local_path_limit_m=local_distance,
        classification_rule='Check corresponding source and corrected bind triangles for proper crossings first. A remaining posed crossing is a local skin fold when the original faces share a welded surface path within the measured elbow diameter. Other relations retain a separate label.',
        joint_audit=joint_audit(study, bind, prior_flex), crossing_counts=summary, crossing_pairs=pair_rows,
        compression_edges=edge_rows, witness_vertices=witnesses)


def build(run):
    study = TransportStudy()
    prior = read_previous(study)
    out = output_path(run)
    out.mkdir(exist_ok=True)
    if (out/'diagnosis.json').exists():
        raise FileExistsError('Use a fresh diagnosis output')
    with TemporaryDirectory(dir=out) as name:
        temporary = Path(name).resolve()
        if temporary.parent != out.resolve():
            raise ValueError('Unexpected diagnostic directory')
        path = temporary/'archived-plus20.glb'
        prior_flex = study.export_sample(path, 20.)
        if digest(path) != prior['samples'][-1]['export_sha256']:
            raise ValueError('Historical 20-degree GLB reconstruction changed')
        result = diagnose(study, prior_flex, prior)
    write_json(out/'diagnosis.json', result)
    print(json.dumps(result['crossing_counts'], indent=2), flush=True)
    print('Proximal roll vs bind swing', result['joint_audit']['proximal_roll_relative_to_bind_swing_deg'], flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='mpfb-elbow-recovery-reviewed')
    build(parser.parse_args().run)
