"""Export a bind-neutral posterior flexion support on the retained abdominal skin."""
import argparse
from copy import deepcopy
from pathlib import Path
import re
import shutil

import numpy as np

from hand_capabilities_validate import body, load, sha
from hand_lab_export import add
from heatsy_gltf import accessor
from squat_contact_build import dump
from squat_knee_support import ABDOMEN, ABDOMEN_SHA, source
from squat_pelvis_skin import MOTION, smooth, write_skin
from squat_residuals import OUT


SIDES = ('L', 'R')


def add_drivers(doc, binary, data):
    """Each new leaf shares the shin pivot and bind and follows half its relative swing."""
    skin, = doc['skins']
    animation, = doc['animations']
    binds = list(data['ibm'])
    for side in SIDES:
        thigh, shin = (data['names'].index(bone + '.' + side) for bone in ('upperleg02', 'lowerleg01'))
        parent, pivot = (data['joints'][slot] for slot in (thigh, shin))
        if pivot not in doc['nodes'][parent]['children']:
            raise ValueError('The proximal shin must pivot directly on the distal thigh')
        rest = doc['nodes'][pivot]
        driver = len(doc['nodes'])
        node = {key: deepcopy(rest[key]) for key in ('translation', 'rotation', 'scale')}
        node['name'] = 'PosteriorKneeBisector.' + side
        doc['nodes'].append(node)
        doc['nodes'][parent]['children'].append(driver)
        skin['joints'].append(driver)
        binds.append(data['ibm'][shin])
        tracks = [channel for channel in animation['channels'] if channel['target']['node'] == pivot]
        if {ch['target']['path'] for ch in tracks} != {'rotation', 'translation', 'scale'} or len(tracks) != 3:
            raise ValueError('Expected the three authored shin tracks')
        for track in tracks:
            path = track['target']['path']
            index = track['sampler']
            if path == 'rotation':
                sampler = dict(animation['samplers'][index])
                rotations = accessor(doc, binary, sampler['output']).astype(float)
                rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
                neutral = np.array(rest['rotation'])
                neutral /= np.linalg.norm(neutral)
                # The normalized quaternion sum is the exact midpoint of the
                # short great-circle arc. Keep signs continuous across the clip.
                rotations[(rotations @ neutral) < 0] *= -1
                midpoint = neutral + rotations
                midpoint /= np.linalg.norm(midpoint, axis=1, keepdims=True)
                if (sampler['interpolation'] != 'LINEAR' or len(midpoint) != 91
                        or np.any((midpoint[1:] * midpoint[:-1]).sum(1) <= 0)):
                    raise ValueError('Unexpected shin keys or discontinuous half-angle track')
                sampler['output'] = add(doc, binary, midpoint, 'VEC4')
                index = len(animation['samplers'])
                animation['samplers'].append(sampler)
            animation['channels'].append(dict(sampler=index, target=dict(node=driver, path=path)))
    skin['inverseBindMatrices'] = add(doc, binary, np.asarray(binds).transpose(0, 2, 1), 'MAT4')


def posterior_weights(data, strength):
    """Replace part of the two-bone chord with a quadratic blend through its bisector."""
    if not 0 <= strength <= 1:
        raise ValueError('Expected a support strength from zero to one')
    attrs = data['attributes']
    joints, weights = attrs['JOINTS_0'].copy(), attrs['WEIGHTS_0'].astype(float)
    for side_index, side in enumerate(SIDES):
        thigh, shin = (data['names'].index(bone + '.' + side) for bone in ('upperleg02', 'lowerleg01'))
        # Use the whole posterior two-bone interface, including the rows
        # that also carry a third anatomical influence. Taper to zero at
        # the pivot's coronal plane to leave the anterior patella untouched.
        mass = [(weights * (joints == slot)).sum(1) for slot in (thigh, shin)]
        knee_z = np.linalg.inv(data['ibm'][shin].astype(float))[2, 3]
        posterior = smooth((knee_z - attrs['POSITION'][:, 2].astype(float)) / .035)
        rows = np.flatnonzero((mass[0] > 0) & (mass[1] > 0) & (posterior * strength > 0))
        if len(rows) == 0:
            continue
        original = weights[rows].copy()
        empty = original == 0
        if not empty.any(1).all():
            raise ValueError('No free joint slot for the posterior support')
        a, b = (values[rows] for values in mass)
        transfer = strength * posterior[rows] * a * b / (a + b)
        for donor in (thigh, shin):
            slots = ((joints[rows] == donor) & (original > 0))
            if not (slots.sum(1) == 1).all():
                raise ValueError('Ambiguous donor slots')
            weights[rows, slots.argmax(1)] -= transfer
        slot = empty.argmax(1)
        joints[rows, slot] = len(data['joints']) + side_index
        weights[rows, slot] = 2 * transfer
    return joints, weights.astype(attrs['WEIGHTS_0'].dtype)


def export(parent, path, strength):
    doc, packed = load(parent)
    data = body(doc, packed)
    # body() exposes the document's joint list by reference.
    joints, weights = posterior_weights(data, strength)
    binary = bytearray(packed)
    add_drivers(doc, binary, data)
    write_skin(path, doc, binary, joints, weights)


def build(run, strength):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,59}', run) or not 0 < strength <= 1:
        raise ValueError('Expected a fresh run name and positive support strength up to one')
    previous = source()
    folder = OUT / run
    folder.mkdir(parents=True, exist_ok=False)
    model = folder / ABDOMEN.name
    export(ABDOMEN, model, strength)
    for name in (MOTION, 'recipe.json', 'ATTRIBUTION.md'):
        shutil.copyfile(ABDOMEN.with_name(name), folder / name)
    shutil.copytree(ABDOMEN.with_name('licenses'), folder / 'licenses')
    with (folder / 'ATTRIBUTION.md').open('a', encoding='utf-8') as stream:
        stream.write('\nExperimental posterior flexion-bisector support. Movement, anatomy and public use await review.\n')
    dump(folder / 'provenance.json', dict(parent_sha256=ABDOMEN_SHA, glb_sha256=sha(model),
         parent_provenance_sha256=sha(ABDOMEN.with_name('provenance.json')),
         source_sha256=sha(__file__), strength=strength,
         **{key: previous[key] for key in ('motion_sha256', 'recipe_sha256', 'character', 'upstream',
                                            'motion', 'reference')},
         movement_approved=False, appearance_approved=False, public_ready=False))
    print(model, sha(model))
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--strength', type=float, default=1.)
    args = parser.parse_args()
    build(args.run, args.strength)
