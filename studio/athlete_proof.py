"""Install only the measured JSON evidence from a pinned owner-local squat review."""
import argparse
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
FIT_ARCHIVE = ROOT / 'work/overnight/astra63-apparel-fit-20261214/cycle-001/Review-v13.zip'
FIT_SHA = 'f041da8b9f595df0a70ed5ecff62a4047b3e06352f8655041031ae45abeb64a7'
FIT_CHECKS = ('native.json', 'geometry.json', 'quality.json', 'screens.json',
              'v13.glb.gltf.json', 'coverage.json', 'openings.json', 'witness.json',
              'bind-v13.json', 'prints.json')
PANEL_ARCHIVE = ROOT / 'work/overnight/astra63-apparel-fit-20261214/cycle-002/Review-v14.zip'
PANEL_SHA = '1f8f12761b1e9ab9c4dbbd446b6f695eafe2742079d036a29997a2a6a36b667f'
PANEL_CHECKS = ('native.json', 'geometry.json', 'quality.json', 'screens.json',
                'v14.glb.gltf.json', 'coverage.json', 'openings.json', 'witness.json',
                'bind-v14.json', 'prints.json', 'panel.json', 'corners.json')
CUFF_ARCHIVE = ROOT / 'work/overnight/astra63-apparel-fit-20261214/cycle-003/Review-v15.zip'
CUFF_SHA = '3d0e8a50965b39f6b1117d9fd5afb3ea7abd248cfc279ceb9d447b55c7a066cf'
CUFF_CHECKS = ('native.json', 'geometry.json', 'quality.json', 'screens.json',
               'v15.glb.gltf.json', 'coverage.json', 'openings.json', 'witness.json',
               'bind-v15.json', 'prints.json', 'paired.json', 'corners.json')
SLIDE_ARCHIVE = ROOT / 'work/overnight/astra63-apparel-fit-20261214/cycle-004/Review-v16.zip'
SLIDE_SHA = 'c22a2b942448f37f8fd75e7b797ac9de90613e69bf98d345b041553042444795'
SLIDE_CHECKS = ('native.json', 'geometry.json', 'quality.json', 'screens.json',
                'v16.glb.gltf.json', 'coverage.json', 'openings.json', 'witness.json',
                'bind-v16.json', 'prints.json', 'profile.json', 'corners.json')


def study(fit):
    if fit is False:
        return 'apparel-v11', ARCHIVE, ZIP_SHA, CHECKS
    if fit is True or fit=='v13':
        return 'apparel-v13', FIT_ARCHIVE, FIT_SHA, FIT_CHECKS
    if fit=='v14':
        return 'apparel-v14', PANEL_ARCHIVE, PANEL_SHA, PANEL_CHECKS
    if fit=='v15':
        return 'apparel-v15', CUFF_ARCHIVE, CUFF_SHA, CUFF_CHECKS
    if fit=='v16':
        return 'apparel-v16', SLIDE_ARCHIVE, SLIDE_SHA, SLIDE_CHECKS
    raise ValueError('Unknown apparel comparison')


def evidence(raw, model, *, fit=False):
    _, _, pin, checks = study(fit)
    if sha256(raw).hexdigest() != pin:
        raise ValueError('Expected the pinned private review ZIP for this revision')
    with ZipFile(BytesIO(raw)) as archive:
        manifest = archive.read('manifest.json')
        members = json.loads(manifest)['members']
        files = {name: archive.read('checks/' + name) for name in checks}
    for name, entry in members.items():
        if name.startswith(('stills/', 'video/')):
            continue
        data = files[name.removeprefix('checks/')] if name.startswith('checks/') else (model/name).read_bytes()
        if len(data) != entry['bytes'] or sha256(data).hexdigest() != entry['sha256']:
            raise ValueError(f'Changed apparel evidence or model file {name}')
    # Only the records leave the private archive. Install the manifest last.
    return {**files, 'manifest.json': manifest}


def install(*, fit=False):
    revision, archive, _, _ = study(fit)
    folder = LANE/(revision+'-proof')
    files = evidence(archive.read_bytes(), LANE/revision, fit=fit)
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit',nargs='?',const='v13',default=False,choices=('v13','v14','v15','v16'),
                        help='Install an optional comparison. Bare --fit retains v13.')
    args = parser.parse_args()
    print('Verified local measurement manifest', install(fit=args.fit))
