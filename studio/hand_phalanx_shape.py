"""Closure-shape study that models finger shafts and flexion folds separately."""
import argparse
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from hand_capabilities_validate import sha
from hand_knuckle_creases import bump, frozen_vertices, package_comparison, smooth01, target_from_field
from hand_mcp_web import run_folder
from hand_reusable import smooth_normals


SOURCE_RUN = 'deform-contour-refine-01'
SOURCE_MANIFEST = '9cbd897f5acb1c7963b28688deddaa3c3a8422d70ca1b44c8a78b69159b88844'
REPORT = '../docs/HAND_PHALANX_SHAPE_REVIEW.md'
PRESETS = {'shafts': (.095, 0.), 'fold': (.115, .00065), 'strong': (.17, .00095)}


def inputs():
    folder = run_folder(SOURCE_RUN)
    manifest = folder/'manifest.json'
    if sha(manifest) != SOURCE_MANIFEST:
        raise ValueError('Unexpected contour source manifest')
    return folder, {row['id']: row for row in json.loads(manifest.read_text())['cases']}


def boundary_taper(neutral, diagnostic, frozen, width=.004):
    """Find distance along the welded skin to the frozen neighborhood."""
    weld = diagnostic.weld
    _, first = np.unique(weld, return_index=True)
    faces = weld[diagnostic.faces]
    edges = np.unique(np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0)
    start, end = edges[edges[:, 0] != edges[:, 1]].T
    length = np.linalg.norm(neutral[first[start]] - neutral[first[end]], axis=1)
    valid = length > 1e-10
    start, end, length = start[valid], end[valid], length[valid]
    fixed = frozen[first]
    boundary = np.unique(np.r_[start[fixed[start] & ~fixed[end]], end[~fixed[start] & fixed[end]]])
    if not len(boundary):
        raise ValueError('No frozen hand boundary found')
    graph = coo_matrix((np.r_[length, length], (np.r_[start, end], np.r_[end, start])), shape=(len(first), len(first))).tocsr()
    distance = dijkstra(graph, indices=boundary, min_only=True, limit=width)
    taper = smooth01(np.minimum(distance[weld] / width, 1.))
    taper[frozen] = 0.
    return taper


def shape_field(control, neutral, diagnostic, preset):
    tighten, fold_depth = PRESETS[preset]
    data = control.data
    attrs = data['attributes']
    rest = attrs['POSITION']
    weld = diagnostic.weld
    tri = diagnostic.tri
    closed = control.posed(3.)
    normals = smooth_normals(closed, tri, weld)
    neutral_side = smooth_normals(neutral, tri, weld) @ diagnostic.volar
    frozen = frozen_vertices(diagnostic)
    support = boundary_taper(neutral, diagnostic, frozen)
    binds = np.linalg.inv(data['ibm'])
    amount = np.zeros(len(rest))
    patches = []
    for digit in range(2, 6):
        names = [f'finger{digit}-{k}.L' for k in (1, 2, 3)]
        chain = [data['names'].index(name) for name in names]
        ownership = np.sum(attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], chain), axis=1)
        centers = binds[chain, :3, 3]
        lengths = np.linalg.norm(np.diff(centers, axis=0), axis=1)
        if np.any(lengths < .01):
            raise ValueError(f'Degenerate phalanx length for {names[1]}')
        shrink = np.zeros(len(rest))
        # Work in each phalanx's longitudinal coordinate, independent of its flexion.
        for part, bone in enumerate(chain[:2]):
            inverse = data['ibm'][bone]
            local = rest @ inverse[:3, :3].T + inverse[:3, 3]
            progress = local[:, 1] / lengths[part]
            radius = np.linalg.norm(local[:, [0, 2]], axis=1)
            shaft = bump((progress - .51) / .46)
            dorsal = smooth01((.28 - neutral_side) / .87)
            # Shaft taper includes the exposed sides and leaves the inner pads alone.
            shrink -= tighten * shaft * dorsal * np.minimum(radius, .012) * bump(radius / .025)
        inverse = data['ibm'][chain[1]]
        local = rest @ inverse[:3, :3].T + inverse[:3, 3]
        area = (ownership > .85) & (abs(local[:, 1]) < .006)
        if area.sum() < 20:
            raise ValueError(f'Insufficient fold support for {names[1]}')
        width = float(np.quantile(abs(local[area, 0]), .9))
        if width < .001:
            raise ValueError(f'Degenerate fold width for {names[1]}')
        across = np.clip(local[:, 0] / width, -1.2, 1.2)
        offset = local[:, 1] - (.0013 + .0017 * across**2 - .0005*across)
        crease = fold_depth * smooth01((neutral_side - .18) / .66) * (
            .30*bump((offset - .0048) / .0055) - bump(offset / .0045)) * bump(abs(across)/1.25)
        patch = support * smooth01((ownership - .66) / .29) * (shrink + crease)
        amount += patch
        patches.append(dict(joint=names[1], phalanx_lengths_m=lengths.tolist(), fold_half_width_m=width,
                            support_vertices=int(np.count_nonzero(patch)), minimum_m=float(patch.min()), maximum_m=float(patch.max())))

    welded = np.bincount(weld, weights=amount) / np.bincount(weld)
    delta = welded[weld, None] * normals
    delta[frozen] = 0.
    return closed, delta, frozen, patches


def make_target(control, neutral, diagnostic, preset):
    return target_from_field(control, diagnostic, *shape_field(control, neutral, diagnostic, preset))


def build(run, selected, pilot=False):
    modes = [('full', 'full-native', selected, 'Closed fist')]
    if pilot:
        modes += [(name, 'full-native', name, name.title()) for name in PRESETS if name != selected]
    else:
        modes += [('pip', 'pip-native', None, 'Preserved PIP'), ('pipdip', 'pipdip-native', None, 'Preserved PIP/DIP'),
                  ('cycle', 'cycle-native', selected, 'Open / close cycle')]
    study = dict(title='MPFB finger silhouette and flexion folds',
                 description='The two previous contour passes are the control. This comparison tapers the finger shafts and evaluates a palm-side flexion fold. Experimental anatomy. Handhold and bilateral blocked.',
                 baseline_label='Second contour pass', candidate_label='Finger silhouette candidate',
                 default_pose='full' if pilot else 'cycle', report=REPORT)
    return package_comparison(run, modes, study, inputs, make_target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--preset', choices=PRESETS, default='fold')
    args = parser.parse_args()
    raise SystemExit(0 if build(args.run, args.preset, args.pilot) == 'PASS' else 2)
