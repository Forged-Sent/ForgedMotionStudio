"""Build the presentation-only MPFB athlete v1 from the four-second catalog control."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image, __version__ as pillow_version

from heatsy_gltf import load, save
from setup import PACKAGES
from squat_timing import ARM_PATHS, COUNTERBALANCE, MODEL, build_id, recipe_for

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'outputs/realistic-athlete/v1'
RECIPE = recipe_for(4, COUNTERBALANCE)
SOURCE = ROOT / 'outputs/squat-builds' / build_id(RECIPE) / MODEL
SOURCE_SHA = ARM_PATHS[COUNTERBALANCE]['timed'][4]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def skin_maps(archive):
    """Paint the original UV layout using the bundled CC0 region masks."""
    size = (1024, 1024)
    rng = np.random.default_rng(74219)
    albedo = np.full((*size, 3), [176., 126., 101.])
    roughness = np.full(size, 160.)
    hashes = {}
    # RGB values are authored in sRGB. Roughness is a linear glTF data channel.
    for region, tint, finish in (
        ('face', (179, 127, 104), 149), ('ears', (179, 119, 96), 162),
        ('eyelids', (158, 104, 88), 148), ('lips', (152, 90, 82), 124),
        ('inside-mouth', (82, 44, 42), 122), ('aureolae', (146, 94, 78), 159),
        ('fingernails', (189, 141, 126), 105), ('toenails', (186, 143, 127), 117),
    ):
        member = f'data/textures/mpfb_{region}.jpg'
        data = archive.read(member)
        hashes[member] = digest(data)
        mask = np.asarray(Image.open(BytesIO(data)).convert('L').resize(size, Image.Resampling.LANCZOS)) / 255.
        albedo += mask[:, :, None] * (tint - albedo)
        roughness += mask * (finish - roughness)

    # Low-contrast pigment and roughness variation follows the source UVs through motion.
    mottling = np.zeros(size)
    for resolution, strength in ((32, 1.1), (128, .9), (1024, .65)):
        noise = rng.normal(0, 1, (resolution, resolution)).astype('float32')
        mottling += np.asarray(Image.fromarray(noise).resize(size, Image.Resampling.BICUBIC)) * strength
    albedo += mottling[:, :, None] * [1.7, 1.2, 1.]
    packed = np.zeros((*size, 3), dtype=np.uint8)
    packed[:, :, 0] = 255
    packed[:, :, 1] = np.clip(roughness + mottling * 2., 0, 255).round().astype(np.uint8)
    return (np.clip(albedo, 0, 255).round().astype(np.uint8), packed), hashes


def build(destination):
    if digest(SOURCE.read_bytes()) != SOURCE_SHA:
        raise ValueError('Expected the qualified four-second Counterbalance GLB.')
    package = next(row for row in PACKAGES if row[0] == 'mpfb-2.0.16.zip')
    archive_bytes = (ROOT / 'work/toolchain' / package[0]).read_bytes()
    if digest(archive_bytes) != package[2]:
        raise ValueError('MPFB package SHA-256 mismatch.')
    with ZipFile(BytesIO(archive_bytes)) as archive:
        maps, hashes = skin_maps(archive)

    doc, original = load(SOURCE)
    binary = bytearray(original)
    doc['images'], doc['textures'] = [], []
    for name, pixels in zip(('Skin albedo', 'Skin roughness and metalness'), maps):
        image = BytesIO()
        Image.fromarray(pixels).save(image, format='PNG')
        data = image.getvalue()
        binary.extend(bytes(-len(binary) % 4))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=len(data)))
        binary.extend(data)
        doc['textures'].append(dict(source=len(doc['images'])))
        doc['images'].append(dict(name=name, bufferView=view, mimeType='image/png'))

    primitive, = doc['meshes'][0]['primitives']
    # Keep the painted data and all accessor indices, separate from glTF's albedo multiplier.
    primitive['attributes']['_MUSCLE_HEAT'] = primitive['attributes'].pop('COLOR_0')
    material, = doc['materials']
    material.update(name='MPFB athlete skin v1', pbrMetallicRoughness=dict(
        baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1),
        metallicFactor=0, roughnessFactor=1))
    doc['asset']['copyright'] = 'MPFB 2.0.16 bundled assets (MakeHuman Team, CC0). Synthetic motion and preset: repository MIT license.'
    model = destination / 'athlete.glb'
    save(model, doc, binary)
    exported, blob = load(model)
    source_doc, _ = load(SOURCE)
    if (blob[:len(original)] != original or exported['bufferViews'][:-2] != source_doc['bufferViews']
            or any(exported[k] != source_doc[k] for k in ('accessors', 'skins', 'animations', 'nodes', 'scenes'))):
        raise ValueError('The material export changed the catalog rig, animation or accessor data.')
    provenance = dict(schema='fms-athlete-presentation/1', variation='air-squat', recipe=RECIPE,
        source=SOURCE.relative_to(ROOT).as_posix(), source_sha256=SOURCE_SHA, source_binary_sha256=digest(original),
        model_sha256=digest(model.read_bytes()), rig_joints=len(doc['skins'][0]['joints']),
        mpfb_zip_sha256=package[2], cc0_masks=hashes, numpy=np.__version__, pillow=pillow_version,
        generator_sha256=digest(Path(__file__).read_bytes()), appearance='pending', movement='pending',
        human_review='pending', public_ready=False)
    (destination / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf8')


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        stage = Path(tmp) / 'v1'
        stage.mkdir()
        build(stage)
        shutil.copyfile(SOURCE.parent / 'ATTRIBUTION.md', stage / 'ATTRIBUTION.md')
        with (stage / 'ATTRIBUTION.md').open('a', encoding='utf8') as out:
            out.write('\nAthlete v1 uses CC0 MPFB 2.0.16 bundled region masks and original procedural skin colors. See provenance.json for the texture inputs.\n')
        shutil.copytree(SOURCE.parent / 'licenses', stage / 'licenses')
        if OUTPUT.exists():
            for path in stage.rglob('*'):
                if path.is_file() and (OUTPUT / path.relative_to(stage)).read_bytes() != path.read_bytes():
                    raise ValueError(f'Existing v1 differs at {path.name}. Preserve it and use a new revision.')
        else:
            stage.rename(OUTPUT)
    print(f'{OUTPUT / "athlete.glb"}  {digest((OUTPUT / "athlete.glb").read_bytes())}')


if __name__ == '__main__':
    main()
