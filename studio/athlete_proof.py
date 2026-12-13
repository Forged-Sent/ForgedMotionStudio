"""Install only the measured JSON evidence from the owner-local v5 squat review."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
LANE = ROOT / 'outputs/realistic-athlete'
ARCHIVE = ROOT / 'work/overnight/astra63-apparel-20261212/cycle-004/Review-v5.zip'
ZIP_SHA = '04a4e9e0b7d9f950a67989bcec229299f7cd038c853b84aa348dbde9d556573b'
CHECKS = ('v5-native.json', 'geometry.json', 'quality.json', 'screens.json', 'v5.glb.gltf.json')


def evidence(raw, model):
    if sha256(raw).hexdigest() != ZIP_SHA:
        raise ValueError('Expected the pinned private v5 review ZIP')
    with ZipFile(BytesIO(raw)) as archive:
        manifest = archive.read('manifest.json')
        members = json.loads(manifest)['members']
        files = {name: archive.read('checks/' + name) for name in CHECKS}
    for name, entry in members.items():
        if name.startswith(('stills/', 'video/')):
            continue
        data = files[name.removeprefix('checks/')] if name.startswith('checks/') else (model/name).read_bytes()
        if len(data) != entry['bytes'] or sha256(data).hexdigest() != entry['sha256']:
            raise ValueError(f'Changed apparel evidence or model file {name}')
    # Only the records leave the private archive. Install the manifest last.
    return {**files, 'manifest.json': manifest}


def install():
    folder = LANE/'apparel-v5-proof'
    files = evidence(ARCHIVE.read_bytes(), LANE/'apparel-v5')
    if folder.resolve() != folder:
        raise ValueError('Expected a local proof directory')
    if not folder.exists():
        folder.mkdir()
        for name, data in files.items():
            with (folder/name).open('xb') as out:
                out.write(data)
    for name, data in files.items():
        path = folder/name
        if path.resolve() != path or path.read_bytes() != data:
            raise ValueError(f'Preserve and inspect changed proof file {name}')
    return sha256(files['manifest.json']).hexdigest()


if __name__ == '__main__':
    print('Verified local v5 measurement manifest', install())
