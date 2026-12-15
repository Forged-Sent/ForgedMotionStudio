"""Independent posterior thigh and calf support on the retained abdominal derivative."""
import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np

from hand_capabilities_validate import body, load, sha
from squat_contact_build import dump
from squat_pelvis_skin import MOTION, write_skin
from squat_residuals import CONTROL, CONTROL_SHA, OUT, ROOT, read_control


ABDOMEN = OUT / 'abdominal-boundary' / CONTROL.name
ABDOMEN_SHA = '24abf1389335753906928507ccbd14063c9c23da99a1c87f3e4e5506222d615a'


def source():
    read_control()
    receipt = ABDOMEN.with_name('provenance.json')
    provenance = json.loads(receipt.read_bytes())
    if (sha(receipt) != '9080eb4cddb66c52a4f8ae5dd6fc749061e1674be4143e12adf45af41c053505'
            or sha(ABDOMEN.with_name('ATTRIBUTION.md')) != '19c9e04dd7b837d9c0da1a710465da373af54ea0be8ce0345c5c5e3ea741428f'
            or sha(ABDOMEN) != ABDOMEN_SHA or provenance['glb_sha256'] != ABDOMEN_SHA
            or provenance['parent_sha256'] != CONTROL_SHA
            or any(sha(ABDOMEN.with_name(name)) != sha(CONTROL.with_name(name))
                   for name in (MOTION, 'recipe.json'))):
        raise ValueError('Expected the retained abdomen on the exact pelvis control and motion')
    licenses = ABDOMEN.with_name('licenses')
    names = {'OPENGYM-MIT.txt', 'MPFB-ASSETS-CC0.md', 'MPFB-LICENSE.md', 'MPFB-CODE-GPL3.md', 'THREE-LICENSE.txt'}
    if {p.name for p in licenses.iterdir()} != names:
        raise ValueError('Incomplete or unexpected abdominal license set')
    for name in names:
        original = ROOT / 'LICENSE' if name == 'OPENGYM-MIT.txt' else ROOT / 'studio/licenses' / name
        if (licenses / name).read_bytes().splitlines() != original.read_bytes().splitlines():
            raise ValueError('License differs from its component notice: ' + name)
    return provenance


def support_fields(data):
    """Two compact material fields. Each transfers mass only within its own limb segment."""
    attrs = data['attributes']
    rest, first, weld = np.unique(attrs['POSITION'].astype(float), axis=0,
                                  return_index=True, return_inverse=True)
    joints, weights = (attrs[name][first] for name in ('JOINTS_0', 'WEIGHTS_0'))
    bind = np.linalg.inv(data['ibm'])
    fields = []
    for side, outward in [('R', -1), ('L', 1)]:
        thigh, shin, hamstring, calf = [data['names'].index(name + '.' + side)
                                       for name in ('upperleg02', 'lowerleg01', 'upperleg01', 'lowerleg02')]
        offset = rest - bind[shin, :3, 3]
        offset[:, 0] *= outward
        # Near the lateral crease both sheets originally follow the same distal
        # femur and proximal tibia. Support their material at different heights.
        # The anterior knee and the outer ends of both fields stay pinned.
        eligible = ((((joints == thigh) | (joints == shin) | (weights == 0)).all(1))
                    & ((weights > 0).sum(1) == 2))
        for region, bone, support, height in [('thigh', thigh, hamstring, .026),
                                             ('calf', shin, calf, .001)]:
            radius2 = np.sum(((offset - [.018, height, -.052]) / [.042, .037, .040])**2, axis=1)
            ids = np.flatnonzero(eligible & (radius2 < 1))
            if not len(ids) or np.any(weights[ids, 2:]):
                raise ValueError('Expected two empty support slots on the posterior knee skin')
            original = (joints[ids] == bone).argmax(1)
            mass = weights[ids, original] * (1 - radius2[ids])**3
            fields.append((region, ids, original, support, mass))
    return joints, weights, weld, fields


def skin(data, thigh, calf):
    factors = {'thigh': thigh, 'calf': calf}
    if not all(0 <= value <= 1 for value in factors.values()):
        raise ValueError('Support fractions must lie between zero and one')
    original, base, weld, fields = support_fields(data)
    joints, weights = original.copy(), base.copy()
    for region, ids, donor, support, mass in fields:
        slot = 2 if region == 'thigh' else 3
        transfer = (mass * factors[region]).astype(weights.dtype)
        mobile = transfer > 0
        rows, donors = ids[mobile], donor[mobile]
        weights[rows, donors] -= transfer[mobile]
        joints[rows, slot] = support
        weights[rows, slot] = transfer[mobile]
    return joints[weld], weights[weld]


def build(run, thigh, calf):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,59}', run):
        raise ValueError('Expected a fresh local run name')
    previous = source()
    doc, binary = load(ABDOMEN)
    joints, weights = skin(body(doc, binary), thigh, calf)
    folder = OUT / run
    folder.mkdir(parents=True, exist_ok=False)
    model = folder / ABDOMEN.name
    write_skin(model, doc, binary, joints, weights)
    for name in (MOTION, 'recipe.json', 'ATTRIBUTION.md'):
        shutil.copyfile(ABDOMEN.with_name(name), folder / name)
    shutil.copytree(ABDOMEN.with_name('licenses'), folder / 'licenses')
    with (folder / 'ATTRIBUTION.md').open('a', encoding='utf-8') as stream:
        stream.write('\nExperimental posterior knee support on the abdominal derivative. '
                     'Movement, anatomy and public use await review.\n')
    dump(folder / 'provenance.json', dict(parent_sha256=ABDOMEN_SHA,
         parent_provenance_sha256=sha(ABDOMEN.with_name('provenance.json')),
         glb_sha256=sha(model), source_sha256=sha(__file__),
         thigh_fraction=thigh, calf_fraction=calf,
         **{key: previous[key] for key in ('motion_sha256', 'recipe_sha256', 'character',
                                           'upstream', 'motion', 'reference')},
         movement_approved=False, appearance_approved=False, public_ready=False))
    print(model, sha(model))
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--thigh', type=float, required=True)
    parser.add_argument('--calf', type=float, required=True)
    args = parser.parse_args()
    build(args.run, args.thigh, args.calf)
