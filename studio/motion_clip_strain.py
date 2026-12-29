"""Reopen actual skins and localize cross-clip edge failures to joint transports.

Use the unanimated MPFB POSITION accessor for the historical edge identities.
The standard geometry audit still uses its own reconstructed bind and faces.
This is a separate diagnostic. Neither comparison can qualify an exercise.
"""

import argparse
from hashlib import sha256

import numpy as np

from hand_capabilities_validate import Clip, body, masks, posed_vertices, preservation, sha
from hand_cycle_validate import prepare_deformation
from motion_clip_shoulder import CONTROLS, checked_shoulder, control, shoulder_skin
from motion_clips import PROFILES, directory, encoded, open_pack, pinned, pinned_glb, write
from squat_portable import json_record, require


GEOMETRY = {
    'jumping-jack': '71bab5b657f011c78ebd3f991917df406ed98c95cd356752b37abe93ea2a7a8c',
    'push-up': '2811a69db44ca0846bb89a41f685ddbc029fea9a81aea7445ef5f07ecc441e55',
}
SHARED_SHA = '265b4ca07380be3c9dbfbeca4e7c3ca48227a6f06dc544d71089b79db79e4917'


def norm(x):
    return np.linalg.norm(x, axis=-1)


def ratios(points, edges, lengths):
    return norm(points[edges[:, 1]] - points[edges[:, 0]]) / lengths


def failed(values):
    require(np.isfinite(values).all(), 'Nonfinite edge strain')
    return (values < .5) | (values > 2.)


def fixed_tracks(before, after):
    """Reject any confounder outside the two skin accessors and receipt."""
    for clip in (before, after):
        primitive, = clip.gltf['meshes'][0]['primitives']
        require(not primitive.get('targets') and len(clip.gltf['animations']) == 1 and
                all(c['target']['path'] in ('translation', 'rotation', 'scale')
                    for c in clip.gltf['animations'][0]['channels']), 'Unexpected morph or animation')
    for key in ('nodes', 'skins', 'animations', 'meshes', 'materials', 'accessors', 'bufferViews'):
        require(before.gltf[key] == after.gltf[key], 'Changed control ' + key)
    for i, view in enumerate(before.gltf['bufferViews']):
        if i not in (4, 5):
            start = view.get('byteOffset', 0)
            end = start + view['byteLength']
            require(before.blob[start:end] == after.blob[start:end], 'Changed control buffer')


def surface_edges(points, skin):
    return prepare_deformation(points, skin['tri'], np.ones(len(points), bool))[:2]


def bounds(points, edges, lengths, counts):
    r = ratios(points, edges, lengths)
    bad = failed(r)
    counts += bad
    return bad, dict(minimum=float(r.min()), maximum=float(r.max()),
                     worst_edge=edges[r.argmax()].tolist(), failed_edges=int(bad.sum()))


def doubled_areas(points, triangles):
    a, b, c = points[triangles].transpose(1, 0, 2)
    return norm(np.cross(b - a, c - a))


def scan(clip, skin, candidate, times, source_clip, source_skin, *, playback=None):
    """Independent POSITION denominators for MPFB, native bind for the other topology."""
    attrs = skin['attributes']
    pos = attrs['POSITION'].astype(float)
    edges, lengths = surface_edges(pos, skin)
    bind = Clip(dict(clip.gltf, animations=[]), clip.blob).world(0.)
    rest = posed_vertices(skin, bind)
    other = posed_vertices(candidate, bind)
    error = max(norm(rest - pos).max(), norm(other - pos).max())
    require(error < 1e-5 and len(edges) == 178215, 'Unexpected MPFB bind or eligible set')
    original = Clip(dict(source_clip.gltf, animations=[]), source_clip.blob).world(0.)
    source_bind = posed_vertices(source_skin, original)
    se, sl = surface_edges(source_bind, source_skin)
    source_counts = np.zeros(len(se), int)
    counts = np.zeros((2, len(edges)), int)
    changed = np.logical_or.reduce([(candidate['attributes'][k] != attrs[k]).any(axis=1)
                                    for k in ('JOINTS_0', 'WEIGHTS_0')])
    if playback is not None:
        changed |= playback.active
    hands = np.logical_or.reduce([masks(skin, side)[name] for name in ('hand', 'wrist_boundary')
                                  for side in 'LR'])
    feet = np.isin(attrs['JOINTS_0'], [i for i, n in enumerate(skin['names'])
                                     if n.startswith(('foot.', 'toe'))]).any(axis=1)
    require(not np.any(changed & (hands | feet)), 'Distal row edited')
    face_ids = np.flatnonzero(changed[skin['tri']].any(axis=1))
    faces = skin['tri'][face_ids]
    area0 = doubled_areas(rest, faces)
    collapses = np.zeros((2, len(faces)), int)
    rows, operators = [], []
    for time in times:
        world = clip.world(time)
        operators.append(np.array([world[i] for i in skin['joints']]) @ skin['ibm'])
        a = posed_vertices(skin, world)
        b = posed_vertices(candidate, world) if playback is None else playback.posed(world, time)
        source = posed_vertices(source_skin, source_clip.world(time))
        _, src = bounds(source, se, sl, source_counts)
        old, before = bounds(a, edges, lengths, counts[0])
        new, after = bounds(b, edges, lengths, counts[1])
        areas = np.stack([doubled_areas(x, faces) for x in (a, b)])
        collapsed = (area0 > 2e-12) & (areas < .1 * area0)
        collapses += collapsed
        introduced = np.flatnonzero(collapsed[1] & ~collapsed[0])
        witness = None
        if len(introduced):
            i = introduced[np.argmin(areas[1, introduced] / area0[introduced])]
            witness = dict(face=int(face_ids[i]), vertices=faces[i].tolist(), bind_area_m2=float(area0[i] / 2),
                           before=float(areas[0, i] / area0[i]), after=float(areas[1, i] / area0[i]))
        delta = norm(a - b)
        require(not np.any(delta[~changed]), 'Untouched vertex moved')
        rows.append(dict(time_s=time, source=src, before=before, after=after,
                         introduced=int((new & ~old).sum()), resolved=int((old & ~new).sum()),
                         new_collapses=len(introduced), worst_new_collapse=witness,
                         max_displacement_m=float(delta.max()), vertex=int(delta.argmax()),
                         hand_wrist_delta_m=float(delta[hands].max()), foot_delta_m=float(delta[feet].max())))
    persistent = [edges[c == len(rows)] for c in counts]
    report = dict(samples=len(rows), bind_max_error_m=float(error), eligible=len(edges),
                  changed_vertices=int(changed.sum()), source_eligible=len(se),
                  source_ever=int((source_counts > 0).sum()), source_always=int((source_counts == len(rows)).sum()),
                  persistent_before=persistent[0].tolist(), persistent_after=persistent[1].tolist(),
                  ever_before=int((counts[0] > 0).sum()), ever_after=int((counts[1] > 0).sum()),
                  newly_failing_edges=int(((counts[0] == 0) & (counts[1] > 0)).sum()),
                  affected_faces=len(faces), affected_collapse_events=collapses.sum(axis=1).tolist(),
                  newly_collapsed_faces=face_ids[(collapses[0] == 0) & (collapses[1] > 0)].tolist(),
                  frames=rows)
    return report, np.stack(operators)


def split_edge(clip, skin, operators, pair):
    """Exact midpoint product rule for affine linear blend skinning.

    b' - a' = mean(w) * R * (b-a) + delta(w) * M * midpoint.
    Telescope the second term along the hierarchy. An ancestor carries
    the weight difference of its full subtree. The residual root mass
    term preserves even the small float32 normalization differences.
    """
    attrs = skin['attributes']
    a, b = attrs['POSITION'][pair].astype(float)
    center = np.r_[(a + b) / 2, 1.]
    joints = skin['joints']
    weights = np.zeros((2, len(joints)))
    for i, vertex in enumerate(pair):
        np.add.at(weights[i], attrs['JOINTS_0'][vertex], attrs['WEIGHTS_0'][vertex])
    mean, delta = weights.mean(axis=0), weights[1] - weights[0]
    ids = np.flatnonzero(mean)
    rigid = np.einsum('j,tjik,k->ti', mean[ids], operators[:, ids, :3, :3], b-a)
    # Direct endpoint calculation checks the telescoped attribution.
    direct = sum(sign * np.einsum('j,tjik,k->ti', w[ids], operators[:, ids, :3], np.r_[x, 1.])
                 for x, w, sign in ((a, weights[0], -1), (b, weights[1], 1)))
    mass = np.zeros(len(joints))
    for i in ids:
        node = joints[i]
        while node in joints:
            mass[joints.index(node)] += delta[i]
            node = clip.parent.get(node)
    terms = {}
    for i in np.flatnonzero(mass):
        parent = clip.parent.get(joints[i])
        transform = operators[:, i, :3]
        name = skin['names'][i]
        if parent in joints:
            transform = transform - operators[:, joints.index(parent), :3]
        else:
            name += ' (weight sum residual)'
        terms[name] = (float(mass[i]), mass[i] * (transform @ center))
    require(np.max(norm(direct - rigid - sum(x for _, x in terms.values()))) < 1e-10,
            'Unexplained edge transport')
    return direct, rigid, terms


def trace(clip, skin, operators, pairs, times):
    attrs = skin['attributes']
    vertices = {}
    for vertex in np.unique(pairs):
        vertices[str(vertex)] = dict(position_m=attrs['POSITION'][vertex].tolist(),
                                     joints=[skin['names'][i] for i in attrs['JOINTS_0'][vertex]],
                                     weights=attrs['WEIGHTS_0'][vertex].tolist())
    edges = []
    for pair in pairs:
        a, b = attrs['POSITION'][pair].astype(float)
        edge, same, terms = split_edge(clip, skin, operators, pair)
        ratio, equal = norm(edge) / norm(b-a), norm(same) / norm(b-a)
        peak = int(np.argmax(np.abs(np.log(np.maximum(ratio, 1e-30)))))
        ranked = sorted(terms.items(), key=lambda item: -norm(item[1][1][peak]))
        edges.append(dict(pair=pair, rest_length_m=float(norm(b-a)), ratios=ratio.tolist(),
                          equal_weights_ratios=equal.tolist(), failed=int(failed(ratio).sum()),
                          peak_time_s=times[peak], peak_ratio=float(ratio[peak]),
                          peak_vector_m=edge[peak].tolist(), mean_weight_vector_m=same[peak].tolist(),
                          transports=[dict(joint=name, subtree_weight_change=mass,
                                           peak_vector_m=vector[peak].tolist(), magnitude_m=norm(vector).tolist())
                                      for name, (mass, vector) in ranked]))
    return dict(vertices=vertices, edges=edges)


def shared_pairs(persistent):
    pairs = [list(e) for e in sorted(set.intersection(*persistent))]
    require(len(pairs) == 50 and sha256(encoded(pairs)).hexdigest() == SHARED_SHA, 'Changed shared identities')
    return pairs


def compare(run, out):
    folder = directory(out)
    folder.mkdir(parents=True)
    datasets = {}
    for key, digest in CONTROLS.items():
        old, new = directory('final-proof') / key, directory(run) / key
        clip, skin = control(old)
        model = new / 'diagnostic.glb'
        model_sha = sha(model)
        g, b, _ = pinned_glb(model, model_sha)
        header = g['asset']['extras']['diagnostic']
        original = clip.gltf['asset']['extras']['diagnostic']
        require(header == dict(original, retarget_sha256=sha(new / 'retarget.json')) and
                sha(new / 'motion.json') == header['motion_sha256'] and
                sha(new / 'source.json') == header['source_receipt_sha256'], 'Wrong candidate identity')
        edited = body(g, b)
        fixed_tracks(clip, Clip(g, b))
        expected = shoulder_skin(skin, checked_shoulder(new / 'shoulder-fit.json'))
        if (new / 'surface-fit.json').exists():
            from motion_clip_surface import checked_surface, surface_skin
            expected = surface_skin(expected, checked_surface(new / 'surface-fit.json'))
        preservation(edited, expected)
        path = old / 'geometry.json'
        pinned(path, GEOMETRY[key])
        geo = json_record(path.read_bytes())
        times = sorted(r['time_s'] for r in geo['samples'] + geo['holdouts'])
        profile = PROFILES[key]
        source_g, source_b, _ = open_pack(profile.pack)
        report, operators = scan(clip, skin, edited, times, Clip(source_g, source_b, profile.clip),
                                 body(source_g, source_b))
        require((len(times), len(report['persistent_before'])) ==
                {'jumping-jack': (498, 183), 'push-up': (602, 102)}[key], 'Frozen failures not reproduced')
        pinned(model, model_sha)
        report.update(control_sha256=digest, candidate_sha256=model_sha,
                      source_sha256=profile.pack.sha256, clip=profile.clip, morph_targets=0,
                      joints=len(skin['joints']), channels=len(clip.gltf['animations'][0]['channels']),
                      public_ready=False, engineering='BLOCKED')
        write(folder / (key + '.json'), report)
        persistent = set(map(tuple, report['persistent_before']))
        datasets[key] = (persistent, clip, skin, edited, times, operators)
        print(key, len(persistent), len(report['persistent_after']), report['ever_after'], flush=True)
    pairs = shared_pairs([r[0] for r in datasets.values()])
    for key, (_, clip, skin, edited, times, operators) in datasets.items():
        before = trace(clip, skin, operators, pairs, times)
        after = trace(clip, edited, operators, pairs, times)
        write(folder / (key + '-edges.json'), dict(pairs_sha256=SHARED_SHA, times_s=times, before=before,
                                                    after=after, public_ready=False))
        print(key, 'shared failed edge-samples', *(sum(e['failed'] for e in r['edges'])
                                                   for r in (before, after)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate')
    parser.add_argument('out')
    args = parser.parse_args()
    compare(args.candidate, args.out)
    raise SystemExit(2)
