"""Private squat derivative of yoke03. Only existing shorts morph rows change."""
import argparse
import json
from pathlib import Path
import re

import numpy as np
import scipy

import athlete_apparel as apparel
import athlete_garments as garments
import athlete_graphite as gray
from animation_recipe import ROOT, fingerprint, verify_file
from athlete_armhole import check_intervals, length
from athlete_fabric import local_normals
from athlete_gusset import fit_key, gusset_patch
from hand_capabilities_validate import Clip, body, posed_vertices
from heatsy_gltf import accessor, load, save


PARENT = gray.LANE/'apparel-yoke03/apparel.glb'
MODEL_SHA = '40d9c556002aa7402fae425127d54289b54dcdc9f8fc86aa9d32292b00131209'
RECORD_SHA = 'c921a1706394c6aab8c2433105918893df5382410b8adf84dffa457507887460'


def update_sparse(doc, blob, index, rows, values):
    """Edit a private copy of the pinned VEC3 payload, retaining the index set."""
    acc = doc['accessors'][index]
    spec = acc['sparse']
    idx, val = spec['indices'], spec['values']
    view = doc['bufferViews'][val['bufferView']]
    if (acc['type'] != 'VEC3' or acc['componentType'] != 5126 or 'bufferView' in acc
            or idx['componentType'] != 5125 or idx.get('byteOffset') or val.get('byteOffset')
            or view['byteLength'] != 12*spec['count']):
        raise ValueError('Expected the original shorts morph layout')
    ids = np.frombuffer(blob, '<u4', count=spec['count'],
                        offset=doc['bufferViews'][idx['bufferView']]['byteOffset'])
    expected = accessor(doc, blob, index)
    if (values.shape != (len(rows), 3) or not np.isfinite(values).all()
            or len(np.unique(rows)) != len(rows) or not np.isin(rows, ids).all()):
        raise ValueError('Changed sparse membership or invalid shorts values')
    expected[rows] = values
    if not np.isfinite(expected).all():
        raise ValueError('Invalid shorts float payload')
    payload = np.frombuffer(blob, '<f4', count=3*len(ids), offset=view['byteOffset'])
    payload.reshape(-1, 3)[np.searchsorted(ids, rows)] = expected[rows]
    acc.update(min=expected.min(axis=0).tolist(), max=expected.max(axis=0).tolist())
    if not np.array_equal(accessor(doc, blob, index), expected):
        raise ValueError('Shorts morph readback failed')


def refit(doc, blob):
    source, raw = load(apparel.SOURCE)
    if blob[:len(raw)] != raw or doc['skins'] != source['skins']:
        raise ValueError('Unexpected graphite source')
    clip = Clip(source, raw)
    data = body(source, raw)
    bind, shell, _, start, _ = garments.cut(data, garments.shorts_field)
    ids, faces, gain, selected = gusset_patch(bind, shell, start)
    part, = doc['meshes'][2]['primitives']
    tri = accessor(doc, blob, part['indices']).reshape(-1, 3)
    attrs = {k:accessor(doc, blob, v) for k, v in part['attributes'].items()}
    # Match the welded exterior by corners, including every UV/normal split.
    corners = tri[selected]
    rows = np.empty(len(ids), dtype=int)
    rows[faces] = corners
    for key in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'):
        if not np.array_equal(attrs[key][rows[faces]], attrs[key][corners]):
            raise ValueError('Broken seam or skin correspondence')
    mapped = np.unique(corners)
    local_ids = np.empty(len(attrs['POSITION']), dtype=int)
    local_ids[corners] = faces
    if not np.array_equal(local_ids[corners], faces):
        raise ValueError('Aliased shorts vertices')
    moving = mapped[gain[local_ids[mapped]] > 0]
    if not np.array_equal(np.flatnonzero(np.isin(tri, moving).any(axis=1)), selected):
        raise ValueError('Incomplete inseam neighbourhood')

    animation, = doc['animations']
    channel, = [c for c in animation['channels'] if c['target']['path'] == 'weights'
                and doc['nodes'][c['target']['node']]['mesh'] == 2]
    track = animation['samplers'][channel['sampler']]
    clock = accessor(doc, blob, track['input']).ravel().astype(float)
    schedule = accessor(doc, blob, track['output']).reshape(len(clock), -1)
    count = len(part['targets'])
    sequence = np.r_[np.arange(count), np.arange(count-2, -1, -1)]
    if (count != 14 or track['interpolation'] != 'LINEAR' or clock[0] != 0
            or clock[count-1] != 2 or clock[-1] != 4 or any(doc['meshes'][2]['weights'])
            or not np.array_equal(schedule, np.eye(count)[sequence])):
        raise ValueError('Unexpected shorts motion')
    joints, weights = attrs['JOINTS_0'], attrs['WEIGHTS_0'].astype(float)

    def skin(t, indices):
        bones = garments.skin_matrices(data, clip, t)
        return np.einsum('nk,nkij->nij', weights[indices], bones[joints[indices]])

    keys, original, fitted = [], [], []
    for time, target in zip(clock[:count], part['targets'], strict=True):
        op = skin(time, slice(None))
        linear = op[:, :3, :3]
        delta = accessor(doc, blob, target['POSITION']).astype(float)
        if not np.array_equal(delta[rows[faces]], delta[corners]):
            raise ValueError('Split seam in source motion')
        xyz = attrs['POSITION']+delta
        world = np.einsum('nij,nj->ni', linear, xyz)+op[:, :3, 3]
        points = world[rows]
        keys.append(op[rows])
        original.append(points)
        if time == 0:
            fitted.append(points)
            continue
        surface = posed_vertices(data, clip.world(time))
        gap = garments.panel_clearance(points[None], [surface], data['tri'])
        shift = .001*fit_key(1000*original[0], 1000*points, faces, gain, 1000*gap)
        correction = np.linalg.solve(linear[rows], shift[..., None])[..., 0]
        delta[moving] += correction[local_ids[moving]]
        update_sparse(doc, blob, target['POSITION'], moving, delta[moving])
        # Fit normals to the *quantized* positions actually read by a player.
        xyz = attrs['POSITION'].astype(float)+accessor(doc, blob, target['POSITION'])
        posed = np.einsum('nij,nj->ni', linear, xyz)+op[:, :3, 3]
        fitted.append(posed[rows])
        normals = local_normals(posed, tri, linear)
        update_sparse(doc, blob, target['NORMAL'], mapped, normals[mapped]-attrs['NORMAL'][mapped])

    original, fitted = np.array(original), np.array(fitted)
    check_intervals(original, fitted, np.array(keys), clock[:count],
                    lambda t: skin(t, rows), faces)
    return dict(mobile=int((gain > 0).sum()), fixed=int((gain == 0).sum()),
                incident_faces=len(selected), position_rows=len(moving), normal_rows=len(mapped),
                maximum_key_shift_mm=float(1000*length(fitted-original).max()))


def build(run, *, verify=False):
    if not re.fullmatch('apparel-gusset[0-9]{2}', run):
        raise ValueError('Use a fresh numbered gusset study')
    out = gray.LANE/run
    if out.resolve() != out or (not verify and out.exists()):
        raise ValueError('Preserve the existing revision')
    receipt = PARENT.with_name('provenance.json')
    if gray.digest(PARENT.read_bytes()) != MODEL_SHA or gray.digest(receipt.read_bytes()) != RECORD_SHA:
        raise ValueError('Changed yoke03 input')
    parent = json.loads(receipt.read_bytes())
    for item in (parent['source'], parent['source_record'], *parent['artwork']):
        verify_file(item, ROOT)
    for item in parent['notices']:
        verify_file(item, PARENT.parent)
    doc, raw = load(PARENT)
    blob = bytearray(raw)
    stats = refit(doc, blob)
    prints = apparel.verify_prints(doc, blob, apparel.atlas())
    if prints != parent['print_readback']:
        raise ValueError('Changed shirt prints')
    model = out/apparel.MODEL
    if not verify:
        out.mkdir()
        (out/'licenses').mkdir()
        save(model, doc, blob)
        for item in parent['notices']:
            with (out/item['path']).open('xb') as stream:
                stream.write((PARENT.parent/item['path']).read_bytes())
    saved, binary = load(model)
    if saved != doc or binary != blob:
        raise ValueError('Gusset export readback failed')
    for item in parent['notices']:
        verify_file(item, out)
    files = ('athlete_gusset_export', 'athlete_gusset', 'athlete_garments', 'athlete_armhole',
             'athlete_fabric', 'athlete_apparel', 'athlete_graphite', 'athlete_prints',
             'hand_capabilities_validate', 'hand_contact_geometry', 'heatsy_gltf', 'animation_recipe')
    record = dict(parent, schema='fms-athlete-apparel/gusset01', parent=fingerprint(PARENT),
                  parent_record=fingerprint(receipt), model=fingerprint(model, out), gusset=stats,
                  shorts_fit=parent['shorts_fit']+' Bounded medial material and stitch projections.',
                  numpy=np.__version__, scipy=scipy.__version__, pillow=apparel.pillow_version,
                  generators=[fingerprint(Path(__file__).with_name(name+'.py')) for name in files],
                  engineering='PARTIAL', **gray.PENDING)
    manifest = out/'provenance.json'
    if not verify:
        with manifest.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write('\n')
    if json.loads(manifest.read_bytes()) != record:
        raise ValueError('Changed gusset provenance')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    print(json.dumps(build(args.run, verify=args.verify), indent=2))
