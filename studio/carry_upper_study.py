"""Append one held corrective to a freshly authenticated Walk leg derivative."""

import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
from types import SimpleNamespace

from animation_recipe import ROOT, fingerprint, verify_file
from athlete_carry import PACKET, VARIATION, run_folder
from athlete_grip_reference import read, skin_primitive
from carry_grip_stride import BLOCKS
import carry_leg_study as legs
import carry_upper
from hand_capabilities_validate import body, sha
from hand_reusable_export import sparse
from heatsy_gltf import save
from motion_clip_leg_review import read_fit
from motion_clips import encoded, write
from squat_portable import require


# Regenerated with the current flank solver fingerprint. The older leg study
# receipts are deliberately not accepted by the existing leg verifier.
PARENTS = {
    'standard': '9a62ce87bc3f1a4e503d53867f137f9d41060814181f6f32f80700fb027b9f85',
    'short': '84e4ca6e63886b71fbea090fae35b7839e188f293b9cbfdc8b7a97c22d1ccef8',
}
FIT_SHA = 'e0e95468b7b446ae0d7d48fcb13d385a1960bec5e59a3e728640be2c7f57f6c5'
PROFILE = 'fms-carry-upper-study/1'


def directory(run):
    path = run_folder(run)
    require(run.startswith('carry-upper-') and path.resolve() == path, 'Expected a local carry-upper-* run')
    return path


def parent(run, leg_fit, lane):
    grip, clip, data = legs.open_export(run, PARENTS[lane], leg_fit)
    require(grip.context.lane == lane, 'Different stride')
    folder = legs.directory(run)
    return SimpleNamespace(folder=folder, context=grip.context, clip=clip, data=data, grip=grip,
                           skin=body(clip.gltf, clip.blob), digest=sha(folder / 'carry.glb'))


def calibration(source):
    require(source.context.lane == 'standard', 'Calibration requires the longer stride')
    field = carry_upper.fit(source.clip, source.skin)
    record = dict(schema='fms-carry-upper-fit/1', leg_study_sha256=PARENTS['standard'], field=field, **BLOCKS)
    require(sha256(encoded(record) + b'\n').hexdigest() == FIT_SHA, 'Unregistered held correction')
    return record


def derivative(source, field):
    target = carry_upper.target(source.clip, source.skin, field)
    doc, blob = deepcopy(source.clip.gltf), bytearray(source.clip.blob)
    _, mesh, primitive = skin_primitive(doc)
    primitive['targets'].append({k: sparse(doc, blob, v) for k, v in target.items()})
    mesh['extras']['targetNames'].append('HeldUpperBody')
    mesh['weights'].append(1.)
    doc['buffers'][0]['byteLength'] = len(blob)
    doc['asset']['extras']['diagnostic'].update(profile=PROFILE, upper_fit_sha256=FIT_SHA,
                                              leg_glb_sha256=source.digest, **BLOCKS)
    return doc, blob, source.skin


def receipt(source, folder):
    lane = source.context.lane
    tools = [Path(__file__), PACKET, *(ROOT / 'studio' / name for name in (
        'carry_upper.py', 'carry_leg_study.py', 'motion_clip_flank.py', 'motion_clip_surface.py',
        'motion_clip_corrective.py', 'hand_reusable.py', 'hand_reusable_export.py'))]
    return dict(schema=PROFILE, lane=lane, variation=VARIATION, held_out=lane == 'short',
                parent_sha256=source.digest, leg_study_sha256=PARENTS[lane], fit_sha256=FIT_SHA,
                tools=[fingerprint(t) for t in tools], rights=source.context.rights,
                files=[fingerprint(folder / name, folder) for name in
                       ('carry.glb', 'capture-plan.json', 'parity-samples.json')], **BLOCKS)


def expected(source, fit):
    return derivative(source, read_fit(directory(fit) / 'fit.json', FIT_SHA)['field'])


def export(folder, source, fit):
    model = expected(source, fit)
    folder.mkdir()
    for name, pin in source.context.rights.items():
        verify_file(dict(path=name, sha256=pin), source.folder)
        (folder / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source.folder / name, folder / name)
    path = folder / 'carry.glb'
    save(path, *model[:2])
    clip, data = legs.verify(path, model)
    legs.capture(source, folder, clip, data)
    write(folder / 'study.json', receipt(source, folder))
    print(folder.name, 'BLOCKED', sha(path), 'study', sha(folder / 'study.json'))


def open_export(run, digest, leg, leg_fit, fit):
    folder = directory(run)
    verify_file(dict(path='study.json', sha256=digest), folder)
    source = parent(leg, leg_fit, read(folder / 'study.json')['lane'])
    clip, data = legs.verify(folder / 'carry.glb', expected(source, fit))
    require(encoded(receipt(source, folder)) + b'\n' == (folder / 'study.json').read_bytes(),
            'Changed upper study')
    for name, pin in source.context.rights.items():
        verify_file(dict(path=name, sha256=pin), folder)
    return source, clip, data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    build = commands.add_parser('export')
    for cmd in (commands.add_parser('calibrate'), build):
        cmd.add_argument('run')
        cmd.add_argument('--leg', required=True)
        cmd.add_argument('--leg-fit', required=True)
    build.add_argument('lane', choices=PARENTS)
    build.add_argument('--fit', required=True)
    args = parser.parse_args()
    output = directory(args.run)
    require(not output.exists(), 'Expected fresh study directory')
    if args.action == 'calibrate':
        result = calibration(parent(args.leg, args.leg_fit, 'standard'))
        output.mkdir()
        write(output / 'fit.json', result)
        print(args.run, 'BLOCKED', FIT_SHA)
    else:
        export(output, parent(args.leg, args.leg_fit, args.lane), args.fit)
    raise SystemExit(2)
