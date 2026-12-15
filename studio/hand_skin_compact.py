"""Repack the frozen hand's signed GLB target pairs into fewer portable targets."""

import argparse
from copy import deepcopy
import shutil

import numpy as np

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_hand_surface import MOTIONS, output, verify_build
from hand_capabilities_validate import body, sha
from hand_lab_export import add
from hand_reusable_export import sparse
from hand_skin_basis import json_file
from heatsy_gltf import accessor, load, save


def weights_in_unit_interval(weights):
    """Rewrite one signed scalar channel as an affine map of a unit channel."""
    lower = weights.min(axis=0)
    span = weights.max(axis=0)-lower
    unit = np.divide(weights-lower, span, out=np.zeros_like(weights), where=span > 0.)
    return lower, span, unit


def body_mesh(document):
    node, = [i for i, item in enumerate(document['nodes']) if 'skin' in item]
    mesh = document['meshes'][document['nodes'][node]['mesh']]
    primitive, = mesh['primitives']
    return node, mesh, primitive


def replace_targets(control, candidate):
    """The offset shape is a linear combination of the exact paired deltas."""
    original, blob = control
    paired, source = candidate
    if not source.startswith(blob) or original['nodes'] != paired['nodes']:
        raise ValueError('Expected a paired derivative of this skeletal control')
    document, binary = deepcopy(original), bytearray(blob)
    node, mesh, primitive = body_mesh(document)
    src_node, source_mesh, source_primitive = body_mesh(paired)
    if src_node != node or 'targets' in primitive or 'weights' in paired['nodes'][node]:
        raise ValueError('Expected mesh-level paired hand targets')
    basis = source_mesh['extras']['handPoseBasis']
    pairs = source_primitive['targets']
    names = source_mesh['extras']['targetNames']
    if len(names) != len(pairs) or not len(pairs) or len(pairs) % 2:
        raise ValueError('Incomplete hand target pairs')
    animation, = document['animations']
    src_anim, = paired['animations']
    if animation['channels'] != src_anim['channels'][:-1] or animation['samplers'] != src_anim['samplers'][:-1]:
        raise ValueError('Hand target source changed a skeletal track')
    channel = src_anim['channels'][-1]
    sample = src_anim['samplers'][channel['sampler']]
    if channel['target'] != dict(node=node,path='weights') or sample['interpolation'] != 'LINEAR':
        raise ValueError('Expected one linear hand weights channel')
    times = accessor(paired, source, sample['input'])[:, 0]
    keys = accessor(paired, source, sample['output']).reshape(len(times), len(pairs))
    values = np.vstack((source_mesh['weights'], keys)).astype(float)
    if not np.isfinite(values).all() or values.min() < 0. or values.max() > 1.:
        raise ValueError('Invalid paired hand weights')
    lower, spans, sampled = weights_in_unit_interval(values[:, ::2]-values[:, 1::2])

    before = body(original, blob)
    after = body(paired, source)
    attrs = after['attributes']
    if attrs.keys() != before['attributes'].keys() or any(
            not np.array_equal(attrs[k], before['attributes'][k]) for k in attrs if k != 'WEIGHTS_0'):
        raise ValueError('Hand derivative changed a non-weight body attribute')
    primitive['attributes']['WEIGHTS_0'] = add(document, binary, attrs['WEIGHTS_0'], 'VEC4')

    offset = {key: np.zeros((len(attrs['POSITION']), 3)) for key in ('POSITION','NORMAL')}
    targets, compact_names = [], []
    varied = np.flatnonzero(spans > 0.)
    for i, (positive, negative) in enumerate(zip(pairs[::2], pairs[1::2], strict=True)):
        stem = names[2*i].removesuffix('-positive')
        if (names[2*i] != stem+'-positive' or names[2*i+1] != stem+'-negative' or
                set(positive) - set(offset) or positive.keys() != negative.keys()):
            raise ValueError('Invalid positive and negative hand target pair')
        target = {}
        for key, index in positive.items():
            direction = accessor(paired, source, index).astype(float)
            if not np.array_equal(direction, -accessor(paired, source, negative[key])):
                raise ValueError('Hand target pair is not an exact sign split')
            offset[key] += lower[i]*direction
            if spans[i] > 0.:
                target[key] = sparse(document, binary, spans[i]*direction)
        if spans[i] > 0.:
            targets.append(target)
            compact_names.append(stem)
    sampled = sampled[:, varied]
    if any(np.any(field) for field in offset.values()):
        targets.append({key: sparse(document, binary, field) for key, field in offset.items() if np.any(field)})
        compact_names.append('hand-weight-offset')
        sampled = np.column_stack((sampled, np.ones(len(sampled))))
    primitive['targets'] = targets
    mesh['weights'] = sampled[0].tolist()
    mesh.setdefault('extras', {}).update(targetNames=compact_names, handPoseBasis=basis,
                                        coefficientEncoding='nonnegative weights with fixed offset')
    sampler = len(animation['samplers'])
    animation['samplers'].append(dict(input=add(document,binary,times,'SCALAR'),
                                     output=add(document,binary,sampled[1:].ravel(),'SCALAR'),interpolation='LINEAR'))
    animation['channels'].append(dict(sampler=sampler,target=dict(node=node,path='weights')))
    document['buffers'][0]['byteLength'] = len(binary)
    return document, binary


def compact(source_run, run):
    source_path = output(source_run)
    _, build = verify_build(source_path)
    destination = output(run)
    destination.mkdir(exist_ok=False)
    shutil.copytree(source_path/'licenses', destination/'licenses')
    shutil.copyfile(source_path/'ATTRIBUTION.md', destination/'ATTRIBUTION.md')
    models = {}
    for motion in MOTIONS:
        inputs = build['glbs'][motion]
        control = load(ROOT/inputs['control']['path'])
        original = load(ROOT/inputs['corrected']['path'])
        exported = replace_targets(control, original)
        path = destination/f'{motion}-compact.glb'
        save(path,*exported)
        shapes = len(body_mesh(exported[0])[2]['targets'])
        models[motion] = dict(inputs=inputs, asset=fingerprint(path), targets=shapes,
                              original_targets=len(body_mesh(original[0])[2]['targets']))
        print(motion, shapes, path.stat().st_size, flush=True)
    for model in models.values():
        for record in model['inputs'].values():
            verify_file(record, ROOT)
    json_file(destination/'build.json', dict(schema='fms-unloaded-hand-compact/1',
              source_build_sha256=sha(source_path/'build.json'), source_build=fingerprint(source_path/'build.json'),
              producer=fingerprint(ROOT/'studio/hand_skin_compact.py'), models=models,
              notices=[fingerprint(path) for path in sorted((destination/'licenses').iterdir())] +
                      [fingerprint(destination/'ATTRIBUTION.md')],
              appearance='PENDING', movement='PENDING', public_ready=False))
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_run')
    parser.add_argument('run')
    args = parser.parse_args()
    print(compact(args.source_run,args.run))


if __name__ == '__main__':
    main()
