"""Second isolated MPFB contour pass on the previous passing crease clip."""
import argparse
import json
from pathlib import Path

import numpy as np

from hand_capabilities_validate import sha
from hand_knuckle_creases import bump, frozen_vertices, package_comparison, smooth01, target_from_field
from hand_mcp_web import run_folder
from hand_palm_closure import distribution
from hand_reusable import smooth_normals


SOURCE_RUN = 'deform-knuckle-crease-01'
SOURCE_MANIFEST = '8a85b6b92ec09002ac3302bb1e9124aaf7c949ca238c9d5c2d3a933577dc05ad'
REPORT = '../docs/HAND_CONTOUR_REFINEMENT_REVIEW.md'
PRESETS = {'balanced': (.00115, .00062), 'pronounced': (.0018, .0010)}


def inputs():
    folder = run_folder(SOURCE_RUN)
    manifest = folder/'manifest.json'
    if sha(manifest) != SOURCE_MANIFEST:
        raise ValueError('Unexpected first-pass contour manifest')
    return folder, {row['id']: row for row in json.loads(manifest.read_text())['cases']}


def refinement_field(control, neutral, diagnostic, preset):
    """Shape a wider crown and lower shoulders in neutral PIP frames."""
    height, crease = PRESETS[preset]
    attrs = control.data['attributes']
    rest = attrs['POSITION']
    weld = diagnostic.weld
    triangles = diagnostic.tri
    frozen = frozen_vertices(diagnostic)
    closed = control.posed(3.)
    neutral_side = smooth_normals(neutral, triangles, weld) @ diagnostic.volar
    dorsal = smooth01((-neutral_side - .24) / .56)
    palmar = smooth01((neutral_side - .23) / .55)
    amount = np.zeros(len(rest))
    patches = []

    for digit in range(2, 6):
        joint = f'finger{digit}-2.L'
        chain = [control.data['names'].index(f'finger{digit}-{k}.L') for k in (1, 2, 3)]
        ownership = np.sum(attrs['WEIGHTS_0'] * np.isin(attrs['JOINTS_0'], chain), axis=1)
        inverse = control.data['ibm'][chain[1]]
        local = rest @ inverse[:3, :3].T + inverse[:3, 3]
        axial = local[:, 1]
        circle = (ownership > .8) & (abs(axial) < .007)
        if np.count_nonzero(circle) < 20:
            raise ValueError(f'Insufficient neutral support for {joint}')
        width = float(np.quantile(abs(local[circle, 0]), .9))
        if width <= 0.:
            raise ValueError(f'Degenerate neutral support for {joint}')
        across = np.clip(local[:, 0] / width, -1.25, 1.25)
        taper = smooth01((ownership - .60) / .35) * bump(np.linalg.norm(local[:, [0, 2]], axis=1) / .023)

        # Low, broad crown, with relief taken out of the neighboring shafts.
        crown = smooth01((.008 - abs(axial + .001)) / .0055)
        proximal = bump((axial + .009) / .0065)
        distal = bump((axial - .008) / .0065)
        outer = dorsal * height * (.65*crown - .48*proximal - .63*distal)
        # A curved fold with a lower lip toward the fingertip. Retain the
        # geometric estimate as a design parameter, not a measured skin crease.
        fold_center = .0005 + .00125*across**2 + .00055*across
        fold_location = axial - fold_center
        inner = palmar * crease * (.27*bump((fold_location - .0036) / .0048)
                                   - bump(fold_location / .0043))
        patch = taper * (outer + inner)
        patch[frozen] = 0.
        amount += patch
        dorsal_support = (dorsal > .40) & (ownership > .8) & ~frozen
        palmar_support = (palmar > .40) & (ownership > .8) & ~frozen
        sections = {
            'crown': dorsal_support & (abs(axial + .001) < .0025),
            'proximal_shoulder': dorsal_support & (abs(axial + .009) < .0025),
            'distal_shoulder': dorsal_support & (abs(axial - .008) < .0025),
            'fold': palmar_support & (abs(fold_location) < .0018),
        }
        sections_mm = {name: dict(vertices=int(mask.sum()), offsets=distribution(patch[mask]*1000))
                       if np.any(mask) else dict(vertices=0, offsets=None) for name, mask in sections.items()}
        patches.append(dict(joint=joint, neutral_half_width_m=width, sections_mm=sections_mm,
                            minimum_m=float(patch.min()), maximum_m=float(patch.max()), vertices=int(np.count_nonzero(patch))))

    welded = np.bincount(weld, weights=amount) / np.bincount(weld)
    delta = welded[weld, None] * smooth_normals(closed, triangles, weld)
    delta[frozen] = 0.
    return closed, delta, frozen, patches


def make_target(control, neutral, diagnostic, preset):
    return target_from_field(control, diagnostic, *refinement_field(control, neutral, diagnostic, preset))


def build(run, pilot=False):
    modes = [('full', 'full-native', 'balanced', 'Balanced crown and fold')]
    if pilot:
        modes.append(('pronounced', 'full-native', 'pronounced', 'Pronounced crown and fold'))
    else:
        modes += [('pip', 'pip-native', None, 'Preserved PIP'),
                  ('pipdip', 'pipdip-native', None, 'Preserved PIP/DIP'),
                  ('cycle', 'cycle-native', 'balanced', 'Open / close cycle')]
    study = dict(title='MPFB knuckle shoulders and curved creases',
                 description='The previous correction is the control. The second pass shapes the knuckle shoulders and curves the fold on the palm side. Experimental anatomy. Handhold and bilateral blocked.',
                 baseline_label='First contour correction', candidate_label='Second contour correction',
                 default_pose='full' if pilot else 'cycle', report=REPORT)
    return package_comparison(run, modes, study, inputs, make_target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    raise SystemExit(0 if build(args.run, args.pilot) == 'PASS' else 2)
