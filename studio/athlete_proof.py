"""Install only the measured JSON evidence from the owner-local v9 squat review."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
LANE = ROOT / 'outputs/realistic-athlete'
ARCHIVE = ROOT / 'work/overnight/astra63-apparel-20261212/cycle-007/v9/Review-v9.zip'
ZIP_SHA = 'e9083c152384f71867c87e4bee22f391fd4fa225a72768624ed03f9f3bfaa50b'
CHECKS = ('v9-native.json', 'geometry.json', 'quality.json', 'screens.json', 'v9.glb.gltf.json', 'coverage.json')


def evidence(raw, model):
    if sha256(raw).hexdigest() != ZIP_SHA:
        raise ValueError('Expected the pinned private v9 review ZIP')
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
    folder = LANE/'apparel-v9-proof'
    files = evidence(ARCHIVE.read_bytes(), LANE/'apparel-v9')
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
    print('Verified local v9 measurement manifest', install())
