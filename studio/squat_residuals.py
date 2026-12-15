"""Build isolated posterior-knee and abdominal skin studies from the verified pelvis GLB."""
import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np

from hand_capabilities_validate import body, load, sha
from squat_contact_build import dump
from squat_pelvis_audit import PARENT, PARENT_SHA, ROOT
from squat_pelvis_skin import MOTION, smooth, write_skin


CONTROL = ROOT / 'outputs/bodyweight-pelvis/crease/squat-technical.glb'
CONTROL_SHA = '94e86226d6aa26f339242e4ac6a42dd8c7dc694a03f422cd3d2afaddea9428a3'
OUT = ROOT / 'outputs/bodyweight-residuals'


def read_control():
    source = CONTROL.parent
    provenance = json.loads((source / 'provenance.json').read_bytes())
    if (sha(CONTROL) != CONTROL_SHA or sha(PARENT) != PARENT_SHA
            or sha(source / 'provenance.json') != '7ff633a54f939c4c83e1bfb05f3d4aa82d6660e41dcce786a54cb78a366bf6c0'
            or provenance['parent_sha256'] != PARENT_SHA or provenance['glb_sha256'] != CONTROL_SHA
            or any(sha(source / name) != provenance[key] or sha(PARENT.parent / name) != provenance[key]
                   for name, key in [(MOTION, 'motion_sha256'), ('recipe.json', 'recipe_sha256')])):
        raise ValueError('Expected the verified pelvis control and its exact counterbalance sources')
    return provenance


def posterior_trial(data):
    """Distribute flexion over the back of the knee using the two existing joint slots."""
    attrs = data['attributes']
    rest, first, weld = np.unique(attrs['POSITION'].astype(float), axis=0,
                                  return_index=True, return_inverse=True)
    joints = attrs['JOINTS_0'][first]
    weights = attrs['WEIGHTS_0'][first].copy()
    bind = np.linalg.inv(data['ibm'])
    for side in ('L', 'R'):
        thigh, shin = [data['names'].index(bone + '.' + side) for bone in ('upperleg02', 'lowerleg01')]
        _, height, front = (rest - bind[shin, :3, 3]).T
        # The posterior gradient widens toward the crease and tapers out
        # before the patella. Use only vertices already shared by these bones.
        envelope = smooth(1 - ((height - .004) / .102)**2) * smooth((-front - .008) / .035)
        eligible = ((joints == shin) | (joints == thigh) | (weights == 0)).all(axis=1)
        rows = np.flatnonzero(eligible & ((weights > 0).sum(axis=1) == 2) & (envelope > 1e-7))
        if not len(rows) or not np.all((weights[rows, :2] > 0) & (weights[rows, 2:] == 0)):
            raise ValueError('Unexpected posterior knee weight layout')
        old = ((joints[rows] == shin) * weights[rows]).sum(axis=1)
        target = np.clip(.48 - 3 * height[rows], 0, 1)
        new = old + envelope[rows] * (target - old)
        weights[rows, :2] = np.where(joints[rows, :2] == shin, new[:, None], 1 - new[:, None])
    return weights[weld], {'method': 'Bilateral posterior two-bone flexion gradient',
                           'scope': 'Rejected experimental knee family. Inspect the complete changed-face audit.'}


def build(region, run):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,59}', run):
        raise ValueError('Expected a fresh local run name')
    previous = read_control()
    doc, blob = load(CONTROL)
    data = body(doc, blob)
    sources = [Path(__file__), ROOT / 'studio/squat_pelvis_skin.py']
    if region == 'knee':
        weights, fit = posterior_trial(data)
    elif region == 'abdomen':
        from squat_residual_edges import relieve_abdominal_edges
        attrs = data['attributes']
        weights, fit = relieve_abdominal_edges(data, attrs['JOINTS_0'], attrs['WEIGHTS_0'])
        sources.append(ROOT / 'studio/squat_residual_edges.py')
    else:
        raise ValueError('Unknown skin study')
    folder = OUT / run
    folder.mkdir(parents=True, exist_ok=False)
    model = folder / CONTROL.name
    write_skin(model, doc, blob, data['attributes']['JOINTS_0'], weights)
    for name in (MOTION, 'recipe.json', 'ATTRIBUTION.md'):
        shutil.copyfile(CONTROL.parent / name, folder / name)
    shutil.copytree(CONTROL.parent / 'licenses', folder / 'licenses')
    with (folder / 'ATTRIBUTION.md').open('a', encoding='utf-8') as stream:
        stream.write(f'\nThis experimental {region} skin study derives from the identified pelvis control. '
                     'Movement, appearance and public use await review.\n')
    dump(folder / 'provenance.json', dict(parent_sha256=CONTROL_SHA, glb_sha256=sha(model),
         parent_provenance_sha256=sha(CONTROL.parent / 'provenance.json'),
         source_sha256={p.name: sha(p) for p in sources}, fit=fit,
         **{k: previous[k] for k in ('motion_sha256', 'recipe_sha256', 'character', 'upstream', 'motion', 'reference')},
         movement_approved=False, appearance_approved=False, public_ready=False))
    print(model, sha(model))
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('region', choices=['knee', 'abdomen'])
    parser.add_argument('--run', required=True)
    args = parser.parse_args()
    build(args.region, args.run)
