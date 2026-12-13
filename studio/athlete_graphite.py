"""Append a neutral PBR albedo to the reviewed unloaded MPFB wrist benchmark."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, __version__ as pillow_version

from animation_recipe import ROOT, fingerprint, verify_file
from heatsy_gltf import load, save


LANE = ROOT / 'outputs/realistic-athlete'
PARENT = LANE / 'wrist-distal-cycle011/wrist-supported.glb'
PARENT_SHA = '60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c'
REVIEW_SHA = '08517f32aeb79c82412551df9e288bf2b1b30f018035e35083f29b2ccb40fdc9'
OUT = LANE / 'graphite-v1'
MODEL = 'graphite.glb'
PENDING = dict(appearance='pending', movement='pending', human_review='pending', public_ready=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    receipt = PARENT.with_name('review.json')
    data = receipt.read_bytes()
    if digest(data) != REVIEW_SHA or digest(PARENT.read_bytes()) != PARENT_SHA:
        raise ValueError('Expected the pinned wrist support GLB and review')
    review = json.loads(data)
    if (review['model'] != fingerprint(PARENT) or review['variation'] != 'air-squat'
            or review['duration_s'] != 4 or review['wrist_geometry'] != 'PASS'
            or review['engineering'] != 'PARTIAL' or any(review[k] != v for k, v in PENDING.items())):
        raise ValueError('Wrong wrist support scope')
    for ref in review['references']:
        verify_file(ref, ROOT)
    return review, fingerprint(receipt)


def image_bytes(doc, blob, texture):
    image = doc['images'][doc['textures'][texture]['source']]
    view = doc['bufferViews'][image['bufferView']]
    start = view['byteOffset']
    return blob[start:start + view['byteLength']]


def append_view(doc, blob, data):
    blob.extend(bytes(-len(blob) % 4))
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)))
    blob.extend(data)
    return len(doc['bufferViews']) - 1


def append_png(doc, blob, name, data):
    view = append_view(doc, blob, data)
    doc['textures'].append(dict(source=len(doc['images'])))
    doc['images'].append(dict(name=name, bufferView=view, mimeType='image/png'))
    return len(doc['textures']) - 1


def graphite():
    doc, original = load(PARENT)
    blob = bytearray(original)
    material, = doc['materials']
    pbr = material['pbrMetallicRoughness']
    # Retain both source PNGs, the muscle channel and the complete wrist BIN.
    color = image_bytes(doc, original, pbr['baseColorTexture']['index'])
    gray = Image.open(BytesIO(color)).convert('L').convert('RGB')
    png = BytesIO()
    gray.save(png, format='PNG')
    pbr['baseColorTexture']['index'] = append_png(doc, blob, 'Graphite albedo', png.getvalue())
    material['name'] = 'MPFB graphite v1'
    doc['buffers'][0]['byteLength'] = len(blob)
    return doc, blob


def notices(out, review, suffix, write):
    records = []
    for ref in review['references']:
        source = ROOT / ref['path']
        if source.parent == PARENT.parent / 'licenses':
            target = out / 'licenses' / source.name
            content = source.read_bytes()
        elif source == PARENT.with_name('ATTRIBUTION.md'):
            target = out / source.name
            content = source.read_bytes() + suffix.encode('utf8')
        else:
            continue
        if write:
            with target.open('xb') as stream:
                stream.write(content)
        if target.read_bytes() != content:
            raise ValueError(f'Changed notice {target.name}')
        records.append(fingerprint(target, out))
    if len(records) != 6:
        raise ValueError('Incomplete athlete notices')
    return records


def build(out=OUT, *, verify=False):
    review, receipt = inputs()
    doc, blob = graphite()
    model = out / MODEL
    if not verify:
        out.mkdir(exist_ok=False)
        (out / 'licenses').mkdir()
        save(model, doc, blob)
    exported, binary = load(model)
    if exported != doc or binary != blob + bytes(-len(blob) % 4):
        raise ValueError('Graphite GLB differs from the exact material-only derivative')
    files = notices(out, review, '\nGraphite v1 uses the luma of the CC0-based athlete skin. '
                    'Regional roughness and the unloaded distal wrist correction are unchanged.\n', not verify)
    parent_doc, original = load(PARENT)
    if (binary[:len(original)] != original or
            any(exported[k] != parent_doc[k] for k in parent_doc
                if k not in ('buffers', 'bufferViews', 'textures', 'images', 'materials'))):
        raise ValueError('Changed source bytes, rig, body or animation')
    record = dict(schema='fms-graphite/1', variation='air-squat', duration_s=4,
                  source=review['model'], review=receipt, source_binary_sha256=digest(original),
                  source_binary_bytes=len(original), inherited_engineering=review['engineering'],
                  model=fingerprint(model, out), notices=files, generator=fingerprint(Path(__file__)),
                  pillow=pillow_version, vertices=doc['accessors'][0]['count'],
                  joints=len(doc['skins'][0]['joints']), channels=len(doc['animations'][0]['channels']),
                  textures={t['name']: digest(image_bytes(doc, binary, i)) for i, t in enumerate(doc['images'])},
                  **PENDING)
    manifest = out / 'provenance.json'
    if not verify:
        with manifest.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(record, stream, indent=2)
            stream.write('\n')
    if json.loads(manifest.read_bytes()) != record:
        raise ValueError('Graphite provenance does not match this export')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Check the existing artifact without writing')
    print(json.dumps(build(verify=parser.parse_args().verify), indent=2))
