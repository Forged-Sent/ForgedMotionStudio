"""Export a local, squat-only, independently skinned MPFB tee and shorts."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, __version__ as pillow_version
import scipy

import athlete_graphite as gray
import athlete_insets as insets
from animation_recipe import ROOT, fingerprint
from athlete_fabric import angular_normals, local_normals, split_folds
from athlete_garments import garment, skin_matrices
from athlete_prints import FABRIC, PRINTS, SIZE, panels, verify_prints
from hand_capabilities_validate import Clip, body
from hand_lab_export import add
from hand_reusable_export import sparse
from heatsy_gltf import load, save


SOURCE = gray.OUT / gray.MODEL
SOURCE_SHA = 'f32405d1fdfcfea2a80015f0e34ba4b38667914a4bd1e1953edc792116cdd52d'
ART = ROOT / 'work/overnight/astra63-apparel-20261212/source-art'
ARTWORK = {
    'chest': ('6bea6fa2d5aec3aa357a08bea0ef8ae0f2d2beb4d0381840a95c0354c59a25fc', (128,80)),
    'back': ('9bf7ce7eca7868682b782820951e345748599b7e863573152407c6600f91d38e', (160,156)),
}
RIGHTS = ('User-contributed Forged & Sent mockup graphics, all rights reserved by the owner. '
          'Prototype for private local review only. No redistribution permission. '
          'The artwork is excluded from the CC0 and MIT grants. Final print artwork pending.')
MODEL = 'apparel.glb'


def atlas(fabric_color=FABRIC):
    fabric = Image.new('RGB', SIZE, fabric_color)
    for name, (sha, size) in ARTWORK.items():
        raw = (ART / (name + '.png')).read_bytes()
        if gray.digest(raw) != sha:
            raise ValueError(f'Unverified owner artwork: {name}')
        art = Image.open(BytesIO(raw))
        if art.format != 'PNG' or art.size != size or 'transparency' not in art.info:
            raise ValueError('Expected the supplied alpha-masked PNG')
        art = art.convert('RGBA')
        center, target, _, _ = PRINTS[name]
        if target != size:
            art = art.resize(target, Image.Resampling.LANCZOS)
        fabric.paste(art, (center[0]-art.width//2, center[1]-art.height//2), art)
    result = BytesIO()
    fabric.save(result, format='PNG')
    return result.getvalue()


def shorts_fabric():
    # Low-contrast interlock knit and a darker return with a fine welt.
    y,x = np.indices((1024,1024))
    value = 43 + 2*((x+y)%4<2) - 2*((x-y)%4<2)
    for start in (.75,.87):
        v = y/1024-start
        value[(v>.025)&(v<.09)] -= 6
        value[(v>.015)&(v<.018)] += 9
    result = BytesIO()
    Image.fromarray(np.stack((value,value+1,value+4),axis=2).astype('uint8')).save(result,format='PNG')
    return result.getvalue()


def append_garment(doc, blob, data, shirt):
    name = 'Training tee' if shirt else 'Gym shorts'
    clip = Clip(doc,blob)
    poses, times, faces, joints, weights, rim_count, edge, corners = garment(data, shirt, clip)
    # A facing follows nearby body triangles, but its sewn edge inherits
    # the rim weights. Inverting the standing skin therefore does not give
    # the neutral cut. Fit the same rows on the actual default node TRS.
    # Keep the squat triangulation (including the shortened diagonals),
    # print layout and all fitted motion keys common to both states.
    reference = Clip({**doc, 'animations': []}, blob)
    (points,), _, _, bind_joints, bind_weights, rim, distance, _ = garment(
        data, shirt, reference, bind_only=True)
    if (rim != rim_count or not np.array_equal(distance, edge)
            or not np.array_equal(joints, bind_joints) or not np.array_equal(weights, bind_weights)):
        raise ValueError('Changed bind cut or skin correspondence')
    # glTF reserves index zero for unused influence slots. Clear padding
    # after fitting, without touching any active weights or body accessors.
    joints[weights.astype('<f4') == 0] = 0
    operators = [np.einsum('nk,nkij->nij', weights, skin_matrices(data, clip, t)[joints]) for t in times]
    frames = [np.einsum('nij,nj->ni', op[:, :3, :3], pose) + op[:, :3, 3]
              for pose, op in zip(poses, operators, strict=True)]
    pbr = dict(roughnessFactor=.82, metallicFactor=0)
    attrs = {}
    if shirt:
        texture = gray.append_png(doc, blob, 'Private prototype - ' + RIGHTS, atlas())
        corners = panels(frames[0], faces, corners)
    else:
        texture = gray.append_png(doc, blob, 'Gym shorts knit', shorts_fabric())
    # Split UV islands first, then make a fixed set of smoothing fans.
    values = np.column_stack((faces.ravel(),corners.reshape(-1,2).astype('<f4')))
    table, indices = np.unique(values, axis=0, return_inverse=True)
    rows, uv = table[:,0].astype(int), table[:,1:]
    indices = indices.reshape(-1,3)
    if not (np.all((uv>=0)&(uv<=1)) and np.all(np.linalg.det(uv[indices[:,1:]]-uv[indices[:,:1]])<0)):
        raise ValueError(f'Invalid, reversed or collapsed UV on {name}')
    split, indices, creases = split_folds(indices, [p[rows] for p in [points, *frames]])
    rows, uv = rows[split], uv[split]
    if not np.array_equal(rows[indices], faces):
        raise ValueError('Changed fabric triangle correspondence')
    # Before any mixer runs, both attributes must describe the A-pose.
    normal, face = angular_normals(points[rows], indices)
    if not np.all(np.einsum('ijk,ik->ij', normal[indices], face) > 0):
        raise ValueError('Inward garment shading in bind pose')
    samples = [local_normals(frame[rows], indices, op[rows, :3, :3])
               for frame, op in zip(frames, operators, strict=True)]
    pbr['baseColorTexture'] = dict(index=texture)
    attrs['TEXCOORD_0'] = add(doc, blob, uv, 'VEC2')
    # Ribbed trim follows each cut, including the two separate leg hems.
    trim = 1 - .52 * np.clip((.017-edge)/.007,0,1)
    if not shirt:
        # Tonal side panels follow the outer thigh down to the folded cuff.
        x,y,z = poses[0].T
        side = np.clip((abs(x)-.12)/.04,0,1)
        trim *= 1 - .40*side*np.clip((.046-abs(z-.013-.08*(1-y)))/.022,0,1)
    attrs['NORMAL'] = add(doc, blob, normal, 'VEC3')
    for key, array, kind in (('POSITION', points, 'VEC3'),
                            ('JOINTS_0', joints, 'VEC4'), ('WEIGHTS_0', weights, 'VEC4'),
                            ('COLOR_0', np.repeat(trim[:,None],3,axis=1), 'VEC3')):
        attrs[key] = add(doc,blob,array[rows],kind,5123 if key == 'JOINTS_0' else 5126)
    for index in attrs.values():
        doc['bufferViews'][doc['accessors'][index]['bufferView']]['target'] = 34962
    element = add(doc,blob,indices.ravel(),'SCALAR',5123)
    doc['bufferViews'][doc['accessors'][element]['bufferView']]['target'] = 34963
    primitive = dict(attributes=attrs, indices=element, material=len(doc['materials']))
    doc['materials'].append(dict(name=name, doubleSided=True, pbrMetallicRoughness=pbr))
    doc['scenes'][doc['scene']]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name=name, skin=0, mesh=len(doc['meshes'])))
    targets = [dict(POSITION=sparse(doc,blob,(pose-points)[rows]), NORMAL=sparse(doc,blob,n-normal))
               for pose,n in zip(poses,samples,strict=True)]
    primitive['targets'] = targets
    doc['meshes'].append(dict(name=name, primitives=[primitive], weights=[0.]*len(targets)))
    animation, = doc['animations']
    sequence = np.r_[np.arange(len(times)),np.arange(len(times)-2,-1,-1)]
    values = np.eye(len(times))[sequence]
    keys = times + [4.-t for t in reversed(times[:-1])]
    animation['channels'].append(dict(sampler=len(animation['samplers']),
        target=dict(node=len(doc['nodes'])-1,path='weights')))
    animation['samplers'].append(dict(input=add(doc,blob,keys,'SCALAR'),
                                       output=add(doc,blob,values.ravel(),'SCALAR'), interpolation='LINEAR'))
    return dict(name=name, vertices=len(rows), welded=len(points), triangles=len(faces),
                crease_edges=creases, split_rows=len(rows)-len(table), normal_keys=len(samples),
                rim_vertices=rim_count, open_loops=4 if shirt else 3)


def build(run, *, verify=False):
    if not re.fullmatch('apparel-[a-z0-9]+(?:-[a-z0-9]+)*',run):
        raise ValueError('Use a fresh apparel-* revision')
    out = gray.LANE / run
    reserved = {f'apparel-v{i}' for i in range(1,16)} | {'apparel-arc01'}
    if run in reserved or (out.exists() and not verify) or out.resolve() != out:
        raise ValueError('Preserve the existing revision')
    debug = insets.build('graphite-v3',verify=True)
    if debug['parent']['sha256'] != SOURCE_SHA:
        raise ValueError('Wrong graphite benchmark')
    debug_model = gray.LANE/'graphite-v3'/gray.MODEL
    parent, original = load(SOURCE)
    doc, blob = load(SOURCE)
    blob = bytearray(blob)
    data = body(doc, blob)
    doc['asset']['copyright'] += ' ' + RIGHTS
    garments = [append_garment(doc, blob, data, shirt) for shirt in (True,False)]
    # Keep the same order as the previous clothed GLB for both readers.
    # Compare the complete insert payload with the verified debug skin.
    start = len(blob)
    eyes = insets.append(doc,blob)
    if eyes != debug['inserts'] or blob[start:] != load(debug_model)[1][len(original):]:
        raise ValueError('Changed graphite eye inserts')
    model = out / MODEL
    if not verify:
        out.mkdir()
        (out/'licenses').mkdir()
        save(model, doc, blob)
    saved, binary = load(model)
    if (saved != doc or binary != blob + bytes(-len(blob) % 4)
            or binary[:len(original)] != original or saved['skins'] != parent['skins']
            or any(saved['animations'][0][k][:len(v)] != v for k,v in parent['animations'][0].items()
                   if k in ('channels','samplers')) or any(
                saved[key][:len(parent[key])] != parent[key] for key in
                ('nodes','meshes','materials','images','textures','accessors','bufferViews'))):
        raise ValueError('Changed body, skin, joints, source material or motion')
    review, _ = gray.inputs()
    notices = gray.notices(out, review, '\nGraphite luma skin and two locally generated garments '
                           'derived from the CC0 MPFB bind mesh. Neutral procedural eye inserts '
                           'match graphite-v3.\n\n' + RIGHTS + '\n', not verify)
    record = dict(schema='fms-athlete-apparel/9', variation='air-squat', duration_s=4,
                  reference='Unanimated node TRS, zero garment weights. Standing is key zero.',
                  shorts_fit='Support-weighted panels, sliding front lip and shared tangents on the compressed outer thigh.',
                  model=fingerprint(model,out), source=fingerprint(SOURCE), source_binary_sha256=gray.digest(original),
                  parent=fingerprint(debug_model), parent_record=fingerprint(debug_model.with_name('provenance.json')),
                  inserts=eyes,
                  source_record=fingerprint(gray.OUT/'provenance.json'), notices=notices,
                  generators=[fingerprint(ROOT/s) for s in
                              ('studio/athlete_apparel.py','studio/athlete_garments.py','studio/athlete_prints.py',
                               'studio/athlete_fabric.py','studio/hand_contact_geometry.py',
                               'studio/athlete_insets.py','studio/hand_lab_export.py',
                               'studio/hand_reusable_export.py','studio/hand_capabilities_validate.py',
                               'pipeline/qa_glb.py','studio/heatsy_gltf.py')],
                  numpy=np.__version__, scipy=scipy.__version__, pillow=pillow_version, garments=garments,
                  atlas_sha256=gray.digest(gray.image_bytes(saved,binary,3)), rights=RIGHTS,
                  print_readback=verify_prints(saved,binary,atlas()),
                  shorts_fabric_sha256=gray.digest(gray.image_bytes(saved,binary,4)),
                  artwork=[fingerprint(ART/(name+'.png')) for name in ARTWORK],
                  art_quality='PARTIAL', engineering='PARTIAL', **gray.PENDING)
    manifest = out/'provenance.json'
    if not verify:
        with manifest.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(record,stream,indent=2)
            stream.write('\n')
    if json.loads(manifest.read_bytes()) != record:
        raise ValueError('Changed apparel provenance')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--verify',action='store_true',help='Recompute the export without writing')
    args = parser.parse_args()
    print(json.dumps(build(args.run,verify=args.verify),indent=2))
