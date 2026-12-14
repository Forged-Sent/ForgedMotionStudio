"""Install measured JSON or reproduce an exact, owner-local squat review ZIP."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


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

# Same independent trust roots as the browser. Replay can start from the
# installed proof and loose files even if the original ZIP is unavailable.
MANIFESTS = {
    'apparel-v11': 'a553ee4aef51444509fa6cd83ae238efb87ed1f1406ef72a5d68894f16e6ff9c',
    'apparel-v13': '9ca63c96d32e899a48bd97857f5041db3cd0eb046b33fc82557ea474502e0907',
    'apparel-v14': '331548be9710cb4488c66241ebe07e71a91b4d0a3b69b2b061b3231fcc873867',
    'apparel-v15': 'd89e65ab4ceac7361b35ec6e0ba058fc36a4c6ab3ab097bd7d3bafdbabf47e4d',
    'apparel-v16': 'ada5ab7fd52da3c3395fc4f547147debead1102a97d99c040c22a6dedc128d3f',
}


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


def members_for(manifest, revision, checks):
    # Never interpret paths from a caller-supplied or self-signed inventory.
    if sha256(manifest).hexdigest() != MANIFESTS[revision]:
        raise ValueError('Changed private review manifest')
    members = json.loads(manifest)['members']
    if {n for n in members if n.startswith('checks/')} != {'checks/'+n for n in checks}:
        raise ValueError('Incomplete apparel measurement inventory')
    return members


def checked(data, name, entry):
    if len(data) != entry['bytes'] or sha256(data).hexdigest() != entry['sha256']:
        raise ValueError(f'Changed apparel evidence or model file {name}')
    return data


def evidence(raw, model, *, fit=False):
    revision, _, pin, checks = study(fit)
    if sha256(raw).hexdigest() != pin:
        raise ValueError('Expected the pinned private review ZIP for this revision')
    with ZipFile(BytesIO(raw)) as archive:
        manifest = archive.read('manifest.json')
        members = members_for(manifest, revision, checks)
        if archive.namelist() != sorted(members) + ['manifest.json']:
            raise ValueError('Unexpected review ZIP inventory or order')
        files = {}
        for name, entry in members.items():
            data = checked(archive.read(name), name, entry)
            if name.startswith('checks/'):
                files[name.removeprefix('checks/')] = data
            elif not name.startswith(('stills/', 'video/')):
                checked((model/name).read_bytes(), name, entry)
    # Only the records leave the private archive. Install the manifest last.
    return {**files, 'manifest.json': manifest}


def replay(destination, *, fit=False, media=None):
    """Rebuild from loose, authenticated inputs. Never read or copy the sealed ZIP.

    An optional take replaces ALL phase stills and movies. Independent native
    stills, neutral poses and garment close-ups stay with the measured study.
    No changed take may issue a new manifest or replace an installed proof.
    """
    revision, archive, pin, checks = study(fit)
    model = LANE/revision
    proof = LANE/(revision+'-proof')
    manifest = (proof/'manifest.json').read_bytes()
    members = members_for(manifest, revision, checks)
    original = archive.parent
    take = original if media is None else media

    def source(name):
        kind, _, file = name.partition('/')
        if kind == 'checks':
            return proof/file
        if kind == 'video':
            return take/file
        if kind == 'stills':
            if file.startswith('clothed-'):
                return take/('loop' if revision == 'apparel-v11' else 'review')/file
            if file.startswith('imported-'):
                return original/'shading'/file
            # Neutral garment crops and neutral full-body views are distinct.
            if '-neutral-' in file and '-tee-' not in file and '-shorts-' not in file:
                return original/'standalone'/file
            return original/'closeups'/file
        return model/name

    # Fixed Windows ZipInfo metadata, original member order, deflate levels
    # and exact manifest bytes. Even a valid alternative encoding fails closed.
    buffer = BytesIO()
    with ZipFile(buffer, 'w') as out:
        for name in sorted(members) + ['manifest.json']:
            info = ZipInfo(name)
            info.create_system = 0
            if name == 'manifest.json':
                out.writestr(info, manifest, compress_type=ZIP_DEFLATED)
            else:
                data = checked(source(name).read_bytes(), name, members[name])
                out.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=3)
    raw = buffer.getvalue()
    if sha256(raw).hexdigest() != pin:
        raise ValueError('Rebuilt ZIP differs from the pinned archive despite matching members')
    with destination.open('xb') as stream:
        stream.write(raw)
    if sha256(destination.read_bytes()).hexdigest() != pin:
        raise ValueError('Changed replay on disk')
    return pin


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
    parser.add_argument('--replay', type=Path, metavar='NEW_ZIP',
                        help='Rebuild the pinned archive from the installed proof and loose files')
    parser.add_argument('--media', type=Path, help='Check a replacement take during replay')
    args = parser.parse_args()
    if args.replay:
        print('Verified exact local ZIP', replay(args.replay, fit=args.fit, media=args.media))
    elif args.media:
        parser.error('--media requires --replay')
    else:
        print('Verified local measurement manifest', install(fit=args.fit))
