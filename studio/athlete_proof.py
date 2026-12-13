"""Install only the measured JSON evidence from the owner-local v11 squat review."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
LANE = ROOT / 'outputs/realistic-athlete'
ARCHIVE = ROOT / 'work/overnight/astra63-apparel-20261212/cycle-008/v11/Review-v11.zip'
ZIP_SHA = 'fcde6f8cd7df45aeb31b6fe1fa0f7a8f16f04d377778c3fd5204aa433e55d62f'
CHECKS = ('v11-native.json', 'geometry.json', 'quality.json', 'screens.json',
          'v11.glb.gltf.json', 'coverage.json', 'openings.json', 'witness.json')


def evidence(raw, model):
    if sha256(raw).hexdigest() != ZIP_SHA:
        raise ValueError('Expected the pinned private v11 review ZIP')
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
    folder = LANE/'apparel-v11-proof'
    files = evidence(ARCHIVE.read_bytes(), LANE/'apparel-v11')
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
    print('Verified local v11 measurement manifest', install())
