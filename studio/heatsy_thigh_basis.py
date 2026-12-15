"""Isolated, compensated change of joint coordinates on the pinned Heatsy repair."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil

import numpy as np
from heatsy_gltf import accessor, load, save
from heatsy_squat import ROOT, sample
from heatsy_validate import sha


PARENT = ROOT / 'outputs/heatsy-repair'
PARENT_SHA = '0d493881425b70291727909709f0e2234d32f80b8e6af31b9587255c79b0124b'
SAMPLE_SHA = '84165b5046d907023924ded43b84655db33a569c92c8782af39e593e136ed1f8'
TIMING_SHA = '056dbecb2112e150db0a83781a1185ca3b1dd3523d391ff2173e6fe721f46a95'
THIGHS = ('thigh.L', 'thigh.R')
# Exact signed permutation. Both the thigh relative to the pelvis and the shin
# relative to the thigh now have transverse native edit-bone directions.
QUARTER_TURN = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])


def folder_for(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}', name):
        raise ValueError('Expected an isolated run name')
    return ROOT/'outputs/heatsy-thigh-basis'/name


def local_track(values, kind, parent_basis, basis):
    if kind == 'translation':
        return values @ parent_basis
    if kind == 'scale':
        return values @ abs(basis)
    if kind == 'rotation':
        from scipy.spatial.transform import Rotation

        # Quaternion multiplication on either side preserves SLERP and the
        # signs of adjacent keys. No resampling or Euler conversion.
        return (Rotation.from_matrix(parent_basis.T) * Rotation.from_quat(values) *
                Rotation.from_matrix(basis)).as_quat()
    raise ValueError(f'Unexpected affected channel {kind}')


def rebase(g, b):
    from hand_lab_export import add

    doc, binary = deepcopy(g), bytearray(b)
    identity = np.eye(3)
    nodes = doc['nodes']
    basis = {i:QUARTER_TURN for i, node in enumerate(nodes) if node['name'] in THIGHS}
    if len(basis) != 2:
        raise ValueError('Pinned bilateral thigh mapping missing')
    parent = {child:i for i, node in enumerate(nodes) for child in node.get('children', [])}
    affected = {}
    for i, node in enumerate(nodes):
        if i not in basis and parent.get(i) not in basis:
            continue
        axes = basis.get(parent.get(i), identity), basis.get(i, identity)
        affected[i] = axes
        for kind, default in [('rotation', [0, 0, 0, 1]), ('translation', [0, 0, 0]), ('scale', [1, 1, 1])]:
            node[kind] = local_track(np.array(node.get(kind, default)), kind, *axes).tolist()
    skin, = doc['skins']
    ibm = accessor(g, b, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    for i, axes in basis.items():
        k = skin['joints'].index(i)
        ibm[k, :3] = axes.T @ ibm[k, :3]
    skin['inverseBindMatrices'] = add(doc, binary, ibm.transpose(0, 2, 1), 'MAT4')
    changed = []
    animation, = doc['animations']
    for channel in animation['channels']:
        i, kind = channel['target']['node'], channel['target']['path']
        if i not in affected:
            continue
        sampler = animation['samplers'][channel['sampler']]
        if (sampler['interpolation'] != 'LINEAR' or
                sum(c['sampler']==channel['sampler'] for c in animation['channels']) != 1):
            raise ValueError('Unexpected shared or nonlinear sampler on pinned fixture')
        old = sampler['output']
        values = local_track(accessor(g, b, old), kind, *affected[i])
        sampler['output'] = add(doc, binary, values, g['accessors'][old]['type'])
        changed.append(dict(node=nodes[i]['name'], path=kind, previous=old, output=sampler['output']))
    return doc, binary, changed


def build(name):
    src = PARENT/'heatsy-squat.glb'
    if (sha(src) != PARENT_SHA or sha(PARENT/'sample-indices.json') != SAMPLE_SHA
            or sha(PARENT/'retarget.json') != TIMING_SHA):
        raise ValueError('Expected the recorded 35 mm repair')
    out = folder_for(name)
    out.mkdir(parents=True, exist_ok=False)
    for f in ('NOTICE.md', 'LICENSE', 'IMPORTER-NOTICE.md', 'sample-indices.json'):
        shutil.copyfile(PARENT/f, out/f)
    original, blob = load(src)
    doc, binary, changed = rebase(original, blob)
    path = out/'heatsy-squat.glb'
    save(path, doc, binary)
    g, b = load(path)
    if not b.startswith(blob) or g['meshes'] != original['meshes'] or g['materials'] != original['materials']:
        raise ValueError('Mesh data, skin weights or anatomical attributes changed')
    timing = json.loads((PARENT/'retarget.json').read_bytes())
    timing.update(glb_sha256=sha(path), basis_parent_sha256=PARENT_SHA)
    (out/'retarget.json').write_text(json.dumps(timing, indent=2))
    provenance = json.loads((PARENT/'provenance.json').read_bytes())
    provenance.update(glb_sha256=sha(path), basis_parent_sha256=PARENT_SHA,
                      basis_change='Local +90 degree X basis on the two thighs, compensated in children, tracks and inverse binds.',
                      basis_code_sha256=sha(Path(__file__)), movement_approved=False, anatomy_approved=False,
                      public_ready=False)
    (out/'provenance.json').write_text(json.dumps(provenance, indent=2))
    # Exact exported control at every key and halfway between keys. Compare all
    # vertices and normal directions, not just the existing native sample.
    position = normal = 0.
    times = np.linspace(0, timing['duration'], 2*timing['source_frames']-1)
    for t in times:
        old, n0, _ = sample(original, blob, t, normals=True)
        new, n1, _ = sample(g, b, t, normals=True)
        dp, dn = float(np.max(abs(new-old))), float(np.max(abs(n1-n0)))
        if not np.isfinite([dp, dn]).all():
            raise ValueError(f'Nonfinite motion equivalence at {t} s')
        position = max(position, dp)
        normal = max(normal, dn)
    report = dict(parent_sha256=PARENT_SHA, glb_sha256=sha(path), tracks=changed, skin_joints=len(g['skins'][0]['joints']),
                  vertices=len(new), samples=len(times), position_component_m=position, normal_component=normal,
                  preserved_original_binary_prefix=True, geometry_pass=position < 1e-5 and normal < 1e-5,
                  deformation_resolved=False, human_review='pending')
    (out/'equivalence.json').write_text(json.dumps(report, indent=2))
    if not report['geometry_pass']:
        raise ValueError('Coordinate change altered the decoded motion')
    print('Parent equivalence:', report, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    build(parser.parse_args().run)
